"""Load every aardwolf plugin through the real bastproxy plugin loader (#393).

The other tests build plugins against fake APIs, which accept calls the core
refuses (#392: ``hunt`` registered a ``functools.partial`` the real API rejects).
This test starts the real core in a child process, with a temporary
``BASTPROXY_HOME``, default settings, no listeners, no event loop and no MUD,
then loads and unloads each plugin through ``plugin.load`` and ``plugin.unload``.
A bad plugin, a failed unload or an ERROR log record fails the test.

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
from typing import Any
from unittest.mock import patch

import aardwolf

RESULT_PREFIX = "RESULT "
PLUGIN_ID_PREFIX = "plugins.aardwolf."
LOADER = "libs.plugins.loader"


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


def _child(plugin_ids: list[str]) -> None:
    """Start the core, load and unload each plugin, print one RESULT line."""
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
    failures: dict[str, str] = {}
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
        problems.extend(f"ERROR log: {text}" for text in capture.errors)
        if problems:
            failures[pid] = "\n".join(problems)

    payload: dict[str, Any] = {
        "home": str(API.BASEHOMEPATH),
        "known": known,
        "failures": failures,
    }
    print(RESULT_PREFIX + json.dumps(payload), flush=True)
    os._exit(0)


def test_every_plugin_loads_and_unloads(tmp_path: Path) -> None:
    """Each aardwolf plugin loads through the real core and unloads cleanly."""
    home = tmp_path / "home"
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
    result = json.loads(lines[-1][len(RESULT_PREFIX) :])

    assert result["home"] == str(home.resolve()), "the child did not use the temporary home"
    assert result["known"] == ids, "the loader does not list the plugins found on disk"
    assert not result["failures"], "plugins failed to load:\n" + "\n".join(
        f"{pid}: {text}" for pid, text in result["failures"].items()
    )


if __name__ == "__main__":
    _child(json.loads(sys.argv[1]))
