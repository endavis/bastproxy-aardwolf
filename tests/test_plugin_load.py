"""Load every aardwolf plugin through the real bastproxy plugin loader (#393).

The other tests build plugins against fake APIs, which accept calls the core
refuses (#392: ``hunt`` registered a ``functools.partial`` the real API rejects).
This test starts the real core in a child process, with a temporary
``BASTPROXY_HOME``, default settings, no listeners, no event loop and no MUD,
then loads and unloads each plugin through ``plugin.load`` and ``plugin.unload``.
A bad plugin, a failed unload or an ERROR log record fails the test.

An unload must also leave no callback of the plugin on any event, and a reloaded
plugin must act once on one line (#435). The one child checks all of it.

The child is a separate process because bastproxy keeps its state in class
attributes and reads ``BASTPROXY_HOME`` at import time. The file runs itself as
the child: ``python tests/test_plugin_load.py '<json list of plugin ids>'``.
bastproxy is never imported at module level, as collection runs before the
fixture that sets the home.
"""

from __future__ import annotations

import json
import logging
import os
import pkgutil
import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any
from unittest.mock import patch

import pytest

import aardwolf
from aardwolf.hunt.libs import TRIGGERS as HUNT_TRIGGERS

if TYPE_CHECKING:
    from bastproxy.libs.api import API
    from bastproxy.plugins.core.events.plugin._events import EventsPlugin

RESULT_PREFIX = "RESULT "
PLUGIN_ID_PREFIX = "plugins.aardwolf."
LOADER = "libs.plugins.loader"
MOBK = f"{PLUGIN_ID_PREFIX}mobk"
NOEXP = f"{PLUGIN_ID_PREFIX}noexp"
HUNT = f"{PLUGIN_ID_PREFIX}hunt"
HUNT_EVENTS = [f"event_t_{HUNT}_{spec.name}" for spec in HUNT_TRIGGERS]
# made-up lines: one per finisher, then the two noexp states in turn
FINISHER_LINES = {
    "slit": "You sneak behind a made-up foe and slit its throat.",
    "disintegrate": "You have disintegrated a made-up foe!",
    "banish": "You look at a made-up foe very strangely.",
}
NOEXP_LINES = {
    "noexp on": "You will no longer receive experience. Happy questing!",
    "noexp off": "You will now receive experience. Happy leveling!",
}


def _plugin_ids() -> list[str]:
    """Return the id of every plugin package under ``aardwolf``."""
    return sorted(
        f"{PLUGIN_ID_PREFIX}{m.name}"
        for m in pkgutil.iter_modules(aardwolf.__path__)
        if m.ispkg and not m.name.startswith("_")
    )


class _ErrorCapture(logging.Handler):
    """Collect the message and traceback of every ERROR record."""

    def __init__(self) -> None:
        super().__init__(level=logging.ERROR)
        self.errors: list[str] = []
        self.setFormatter(logging.Formatter())

    def emit(self, record: logging.LogRecord) -> None:
        text = record.getMessage()
        if record.exc_info:
            text += "\n" + self.formatter.formatException(record.exc_info)  # type: ignore[union-attr]
        self.errors.append(text)


def _callbacks(events: EventsPlugin) -> list[tuple[str, str, str]]:
    """Return the event, owner and name of every registered callback."""
    return [
        (name, callback.owner_id, callback.name)
        for name, event in events.events.items()
        for callbacks in event.priority_dictionary.values()
        for callback in callbacks
    ]


def _raised(events: EventsPlugin, event_name: str, text: str) -> int:
    """Feed one line from the MUD and return how often the event was raised for it."""
    from bastproxy.libs.records import NetworkData, NetworkDataLine, ProcessDataToClient
    from bastproxy.libs.records.enums import Originated

    before = events.events[event_name].raised_count
    line = NetworkDataLine(text, originated=Originated.MUD, had_line_endings=True)
    ProcessDataToClient(NetworkData([line], owner_id="mud_read"))()
    return int(events.events[event_name].raised_count - before)


def _reloads(api: API, events: EventsPlugin) -> list[dict[str, Any]]:
    """Return what each line and the hunt triggers do, fresh and after each of two reloads."""
    plugins = [MOBK, NOEXP, HUNT]
    api(f"{LOADER}:plugin.load")(plugins)
    rounds: list[dict[str, Any]] = []
    for reloads in range(3):
        reloaded = [api(f"{LOADER}:plugin.reload")(pid) for pid in plugins] if reloads else []
        raised = {
            key: _raised(events, f"ev_{MOBK}_kill", text) for key, text in FINISHER_LINES.items()
        }
        raised.update(
            (key, _raised(events, f"ev_{NOEXP}_changed", text)) for key, text in NOEXP_LINES.items()
        )
        names = [event for event, _owner, _name in _callbacks(events)]
        rounds.append(
            {
                "reloaded": all(reloaded),
                "raised": raised,
                "hunt": {event: names.count(event) for event in HUNT_EVENTS},
            }
        )
    return rounds


def _child(plugin_ids: list[str]) -> None:
    """Start the core, run every check, print one RESULT line."""
    import bastproxy
    from bastproxy.libs.api import API

    capture = _ErrorCapture()

    with (
        patch("bastproxy.libs.net.listeners.Listeners.create_listeners"),
        patch("bastproxy.run_asynch"),
    ):
        bastproxy.MudProxy().run({"port": -1, "IPv4_address": "", "no_gc_freeze": True})

    # Core replaces the root handlers while it starts, so attach ours afterwards.
    logging.getLogger().addHandler(capture)
    api = API(owner_id="test_plugin_load")
    known = sorted(
        pid for pid in api(f"{LOADER}:plugin.list")() if pid.startswith(PLUGIN_ID_PREFIX)
    )
    events = api(f"{LOADER}:plugin.instance.get")("plugins.core.events")
    failures: dict[str, str] = {}
    leftovers: dict[str, list[tuple[str, str, str]]] = {}
    for pid in plugin_ids:
        capture.errors.clear()
        problems: list[str] = []
        result = api(f"{LOADER}:plugin.load")([pid])
        if result.get("bad_plugins"):
            problems.append(f"bad plugins: {result['bad_plugins']}")
        if not api(f"{LOADER}:plugin.is.loaded")(pid):
            problems.append("not loaded after plugin.load")
        for loaded in reversed(result.get("loaded_plugins", [])):
            if not api(f"{LOADER}:plugin.unload")(loaded):
                problems.append(f"unload of {loaded} failed")
            left = [c for c in _callbacks(events) if c[1] in ("unknown", loaded)]
            if left:
                leftovers.setdefault(pid, []).extend(left)
        problems.extend(f"ERROR log: {text}" for text in capture.errors)
        if problems:
            failures[pid] = "\n".join(problems)

    payload: dict[str, Any] = {
        "home": str(API.BASEHOMEPATH),
        "known": known,
        "failures": failures,
        "leftovers": leftovers,
        "reloads": _reloads(api, events),
    }
    print(RESULT_PREFIX + json.dumps(payload), flush=True)
    os._exit(0)


@pytest.fixture(scope="module")
def child(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, dict[str, Any]]:
    """Run the child process once; return its temporary home and its result."""
    home = tmp_path_factory.mktemp("plugin_load") / "home"
    home.mkdir()
    ids = _plugin_ids()
    assert ids, "no plugin packages found under aardwolf"

    env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    env["BASTPROXY_HOME"] = str(home)
    proc = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), json.dumps(ids)],
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    lines = [ln for ln in proc.stdout.splitlines() if ln.startswith(RESULT_PREFIX)]
    assert lines, f"child printed no result (exit {proc.returncode})\n{proc.stdout}\n{proc.stderr}"
    return home, json.loads(lines[-1][len(RESULT_PREFIX) :])


def test_every_plugin_loads_and_unloads(child: tuple[Path, dict[str, Any]]) -> None:
    """Each aardwolf plugin loads through the real core and unloads cleanly."""
    home, result = child
    ids = _plugin_ids()

    assert result["home"] == str(home.resolve()), "the child did not use the temporary home"
    assert result["known"] == ids, "the loader does not list the plugins found on disk"
    assert not result["failures"], "plugins failed to load:\n" + "\n".join(
        f"{pid}: {text}" for pid, text in result["failures"].items()
    )


def test_an_unload_leaves_no_callback(child: tuple[Path, dict[str, Any]]) -> None:
    """After a plugin is unloaded no event holds a callback of it, or of no known owner."""
    _home, result = child
    assert not result["leftovers"], f"callbacks left after an unload: {result['leftovers']}"


def test_a_reloaded_plugin_acts_once(child: tuple[Path, dict[str, Any]]) -> None:
    """One line raises one event, and each hunt trigger has one callback, after reloads too."""
    _home, result = child
    once = {
        "reloaded": True,
        "raised": dict.fromkeys([*FINISHER_LINES, *NOEXP_LINES], 1),
        "hunt": dict.fromkeys(HUNT_EVENTS, 1),
    }
    # the first entry is the fresh load, where nothing was reloaded yet
    assert result["reloads"] == [once, once, once]


if __name__ == "__main__":
    _child(json.loads(sys.argv[1]))
