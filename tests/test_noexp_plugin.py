"""Tests for the Aardwolf noexp plugin, with a stubbed API that drives its triggers."""

import ast
import json
import re
from collections.abc import Callable, Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any
from unittest.mock import MagicMock

import pytest
from event_keys import assert_raised_described

import aardwolf
from aardwolf.noexp.libs import EVENTS as SUFFIX_EVENTS

if TYPE_CHECKING:
    from bastproxy.libs.records import NetworkData

    from aardwolf.noexp.plugin._noexp import NoexpPlugin

PLUGIN_ID = "plugins.aardwolf.noexp"
EVENT_CHANGED = f"ev_{PLUGIN_ID}_changed"
EVENTS = {f"ev_{PLUGIN_ID}_{suffix}": info for suffix, info in SUFFIX_EVENTS.items()}
ON_MSG = "You will no longer receive experience. Happy questing!"
ON_SET = "You have set your character to receive no experience points!"
OFF_MSG = "You will now receive experience. Happy leveling!"


class FakeApi:
    """A stand-in for the bastproxy API that records the calls and drives the triggers."""

    def __init__(self, add_ok: bool = True) -> None:
        self.add_ok = add_ok
        self.active = True
        self.settings: dict[str, Any] = {}
        self.triggers: dict[str, str] = {}
        self.callbacks: dict[str, Callable[..., Any]] = {}
        self.events_added: dict[str, dict[str, Any]] = {}
        self.raised: list[tuple[str, dict[str, Any]]] = []
        self.record: dict[str, Any] = {}
        self.table: dict[str, Callable[..., Any]] = {
            "plugins.core.events:event.add": self._event_add,
            "plugins.core.events:event.raise": self._event_raise,
            "plugins.core.events:event.current.record.get": lambda: self.record,
            "plugins.core.settings:setting.add": self._setting_add,
            "plugins.core.settings:setting.get": lambda plugin_id, name: self.settings[name],
            "plugins.core.triggers:trigger.add": self._trigger_add,
            "plugins.core.triggers:trigger.register": self._trigger_register,
            "libs.api:character.is.active": lambda: self.active,
        }

    def __call__(self, name: str) -> Callable[..., Any]:
        """Return the fake for an API name."""
        return self.table[name]

    def _event_add(self, name: str, created_by: str, **kwargs: object) -> None:
        self.events_added[name] = dict(kwargs)

    def _event_raise(self, name: str, event_args: dict[str, Any] | None = None) -> None:
        self.raised.append((name, dict(event_args or {})))

    def _setting_add(
        self, plugin_id: str, name: str, default: object, stype: type, help_text: str
    ) -> None:
        assert stype is bool
        self.settings.setdefault(name, default)

    def _trigger_add(self, name: str, regex: str, **kwargs: object) -> SimpleNamespace:
        if not self.add_ok:
            return SimpleNamespace(success=False)
        self.triggers[name] = regex
        return SimpleNamespace(success=True, trigger=SimpleNamespace(trigger_id=name))

    def _trigger_register(self, trigger_id: str, func: Callable[..., Any]) -> bool:
        self.callbacks[trigger_id] = func
        return True

    def feed(self, *lines: str) -> None:
        """Run lines through the triggers."""
        for line in lines:
            for name, regex in self.triggers.items():
                if re.match(regex, line) and name in self.callbacks:
                    self.callbacks[name]()

    def changes(self) -> list[Any]:
        """Return the noexp value of each changed event raised."""
        return [payload["noexp"] for name, payload in self.raised if name == EVENT_CHANGED]


class Env:
    """The plugin under test with its fake API and what it sent."""

    def __init__(self, plugin: "NoexpPlugin", fake: FakeApi, mud: list[str], home: Path) -> None:
        self.plugin = plugin
        self.fake = fake
        self.mud = mud
        self.home = home

    def level(self, kind: str = "level") -> None:
        """A level gain event."""
        self.fake.record = {"type": kind}
        self.plugin._eventcb_level_gain()

    def campaign(self) -> None:
        """The cp plugin raises the start of a campaign."""
        self.plugin._eventcb_campaign_start()


def build(
    monkeypatch: pytest.MonkeyPatch,
    home: Path,
    fake: FakeApi,
    mud: list[str],
) -> "NoexpPlugin":
    """Build and load a plugin on a data directory, with a fake send."""
    monkeypatch.setenv("BASTPROXY_HOME", str(home))
    from aardwolf.noexp.plugin import _noexp

    class FakeSend:
        def __init__(self, message: "NetworkData") -> None:
            self.message = message

        def __call__(self) -> None:
            mud.extend(str(item.line) for item in self.message)

    monkeypatch.setattr(_noexp, "SendDataDirectlyToMud", FakeSend)
    plugin = _noexp.NoexpPlugin.__new__(_noexp.NoexpPlugin)
    plugin.plugin_id = PLUGIN_ID
    plugin.plugin_info = SimpleNamespace(data_directory=home)  # type: ignore[assignment]
    plugin.api = MagicMock(side_effect=fake)
    plugin._phook_init_plugin()
    plugin._phook_initialize()
    return plugin


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Env]:
    """A loaded plugin with the auto setting on."""
    fake = FakeApi()
    fake.settings["auto"] = True
    mud: list[str] = []
    result = Env(build(monkeypatch, tmp_path, fake, mud), fake, mud, tmp_path)
    yield result
    assert_raised_described(fake.raised, EVENTS)


def test_plugin_is_discovered(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The loader's discovery finds the plugin without errors."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from bastproxy.libs.plugins.imputils import find_packages_and_plugins

    result = find_packages_and_plugins(Path(aardwolf.__file__).resolve().parent, "aardwolf.")
    assert not result.errors
    assert "aardwolf.noexp" in {p["plugin_id"] for p in result.plugins}


def test_dependencies() -> None:
    """The plugin needs events, settings and triggers, and is not required."""
    from aardwolf import noexp

    assert set(noexp.PLUGIN_DEPENDENCIES) == {
        "plugins.core.events",
        "plugins.core.settings",
        "plugins.core.triggers",
    }
    assert noexp.PLUGIN_REQUIRED is False


def test_imports_no_other_plugin() -> None:
    """The plugin never imports another plugin."""
    root = Path(aardwolf.__file__).resolve().parent / "noexp"
    for path in root.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                names = [node.module]
            for name in names:
                assert not name.startswith("aardwolf.") or name.startswith(
                    ("aardwolf._libs", "aardwolf.noexp")
                )
                assert not name.startswith("bastproxy.plugins.") or name in (
                    "bastproxy.plugins._baseplugin",
                    "bastproxy.plugins.core.events",
                )


def test_after_load_adds_event_setting_and_triggers(env: Env) -> None:
    """The event, the auto setting and the three triggers are added."""
    assert set(env.fake.events_added) == {EVENT_CHANGED}
    assert env.fake.settings == {"auto": True}
    assert set(env.fake.triggers) == {"noexp_on_msg", "noexp_on_set", "noexp_off"}
    assert set(env.fake.callbacks) == set(env.fake.triggers)


def test_the_auto_setting_defaults_to_off(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """With nothing set, auto is off."""
    fake = FakeApi()
    plugin = build(monkeypatch, tmp_path, fake, [])
    assert plugin._api_auto_get() is False


def test_failed_trigger_add_is_logged_and_skipped(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A trigger that cannot be added does not stop the load."""
    fake = FakeApi(add_ok=False)
    build(monkeypatch, tmp_path, fake, [])
    assert fake.triggers == {}
    assert fake.callbacks == {}


@pytest.mark.parametrize(("line", "value"), [(ON_MSG, True), (ON_SET, True), (OFF_MSG, False)])
def test_a_line_sets_the_state_and_raises_once(env: Env, line: str, value: bool) -> None:
    """Each MUD line sets the state, available through the API, and raises one event."""
    assert env.plugin._api_state_get() is None
    env.fake.feed(line)
    assert env.plugin._api_state_get() is value
    assert env.fake.changes() == [value]


def test_a_repeated_line_raises_nothing(env: Env) -> None:
    """The same state again raises no event; a different one does."""
    env.fake.feed(ON_MSG, ON_SET)
    assert env.fake.changes() == [True]
    env.fake.feed(OFF_MSG, OFF_MSG)
    assert env.fake.changes() == [True, False]


def test_level_with_auto_on_and_noexp_off_sends_one(env: Env) -> None:
    """A level with auto on and noexp known off sends exactly one noexp."""
    env.fake.feed(OFF_MSG)
    env.level()
    assert env.mud == ["noexp"]


def test_a_second_level_before_the_reply_sends_nothing(env: Env) -> None:
    """While the first send waits for its reply, another level sends nothing."""
    env.fake.feed(OFF_MSG)
    env.level()
    env.level()
    assert env.mud == ["noexp"]
    env.fake.feed(ON_MSG)
    env.level()
    assert env.mud == ["noexp"]


@pytest.mark.parametrize("line", [ON_MSG, ON_SET, None])
def test_level_with_noexp_on_or_unknown_sends_nothing(env: Env, line: str | None) -> None:
    """The command is a toggle, so it is never sent unless noexp is known off."""
    if line:
        env.fake.feed(line)
    env.level()
    assert env.mud == []


def test_level_with_auto_off_sends_nothing(env: Env) -> None:
    """With auto off a level sends nothing."""
    env.fake.settings["auto"] = False
    env.fake.feed(OFF_MSG)
    env.level()
    assert env.mud == []


def test_a_powerup_sends_nothing(env: Env) -> None:
    """A powerup grants no campaign."""
    env.fake.feed(OFF_MSG)
    env.level("pup")
    assert env.mud == []


def test_campaign_after_auto_turned_noexp_on_sends_one(env: Env) -> None:
    """A campaign start after auto turned noexp on sends one noexp."""
    env.fake.feed(OFF_MSG)
    env.level()
    env.fake.feed(ON_MSG)
    env.mud.clear()
    env.campaign()
    assert env.mud == ["noexp"]
    env.campaign()
    assert env.mud == ["noexp"]
    env.fake.feed(OFF_MSG)
    env.campaign()
    assert env.mud == ["noexp"]


def test_campaign_after_manual_noexp_sends_nothing(env: Env) -> None:
    """Noexp turned on by the player is left on."""
    env.fake.feed(ON_MSG)
    env.campaign()
    assert env.mud == []


def test_campaign_with_auto_off_sends_nothing(env: Env) -> None:
    """Auto off sends nothing."""
    env.fake.feed(OFF_MSG)
    env.level()
    env.fake.feed(ON_MSG)
    env.mud.clear()
    env.fake.settings["auto"] = False
    env.campaign()
    assert env.mud == []


def test_campaign_with_unknown_state_sends_nothing(env: Env) -> None:
    """An unknown state sends nothing."""
    env.campaign()
    assert env.mud == []


def test_the_off_line_clears_the_auto_flag(env: Env) -> None:
    """After the player turns experience back on, a campaign sends nothing."""
    env.fake.feed(OFF_MSG)
    env.level()
    env.fake.feed(ON_MSG, OFF_MSG, ON_SET)
    env.mud.clear()
    env.campaign()
    assert env.mud == []


def test_disconnect_keeps_the_state_and_the_auto_flag(env: Env) -> None:
    """A disconnect keeps the state and byauto, raises nothing, and a campaign still sends."""
    env.fake.feed(OFF_MSG)
    env.level()
    env.fake.feed(ON_MSG)
    env.mud.clear()
    env.plugin._eventcb_disconnect()
    assert env.plugin._api_state_get() is True
    assert env.plugin.state.get("byauto") is True
    assert env.fake.changes() == [False, True]
    env.campaign()
    assert env.mud == ["noexp"]


def test_disconnect_while_pending_clears_only_the_pending_flag(env: Env) -> None:
    """The lost reply no longer blocks a send; the state and byauto stay."""
    env.fake.feed(OFF_MSG)
    env.level()
    assert env.mud == ["noexp"]
    env.plugin._eventcb_disconnect()
    assert env.plugin._pending is False
    assert env.plugin._api_state_get() is False
    assert env.plugin.state.get("byauto") is True
    assert env.fake.changes() == [False]
    env.level()
    assert env.mud == ["noexp", "noexp"]


def test_the_off_line_after_a_disconnect_still_clears_the_auto_flag(env: Env) -> None:
    """A line after a disconnect corrects the kept state."""
    env.fake.feed(OFF_MSG)
    env.level()
    env.fake.feed(ON_MSG)
    env.plugin._eventcb_disconnect()
    env.fake.feed(OFF_MSG)
    assert env.plugin.state.get("byauto") is False
    env.mud.clear()
    env.campaign()
    assert env.mud == []


def test_disconnect_when_already_unknown_raises_nothing(env: Env) -> None:
    """An unknown state stays unknown without an event."""
    env.plugin._eventcb_disconnect()
    assert env.fake.changes() == []


def test_state_survives_a_rebuild_when_the_character_is_active(
    env: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The saved state and auto flag load again."""
    env.fake.feed(OFF_MSG)
    env.level()
    env.fake.feed(ON_MSG)
    fake = FakeApi()
    fake.settings["auto"] = True
    mud: list[str] = []
    again = build(monkeypatch, env.home, fake, mud)
    assert again._api_state_get() is True
    again.api = MagicMock(side_effect=fake)
    again._eventcb_campaign_start()
    assert mud == ["noexp"]


def test_state_is_kept_on_load_when_the_character_is_not_active(
    env: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A load while no character is active keeps the saved state and raises nothing."""
    env.fake.feed(ON_MSG)
    fake = FakeApi()
    fake.active = False
    again = build(monkeypatch, env.home, fake, [])
    assert again._api_state_get() is True
    assert fake.changes() == []


def test_apis(env: Env) -> None:
    """The state and auto APIs return plain values."""
    assert env.plugin._api_state_get() is None
    assert env.plugin._api_auto_get() is True
    env.fake.settings["auto"] = False
    assert env.plugin._api_auto_get() is False


def test_events_are_registered_by_name() -> None:
    """The plugin listens to the level, campaign and disconnect events."""
    from aardwolf.noexp.plugin import _noexp

    def names(func: Callable[..., Any]) -> set[str]:
        return {reg["event_name"] for reg in func.event_registration}  # type: ignore[attr-defined]

    assert names(_noexp.NoexpPlugin._eventcb_level_gain) == {"ev_plugins.aardwolf.level_gain"}
    assert names(_noexp.NoexpPlugin._eventcb_campaign_start) == {"ev_plugins.aardwolf.cp_mobsorig"}
    assert names(_noexp.NoexpPlugin._eventcb_disconnect) == {"ev_libs.net.mud_muddisconnect"}


def test_save_hook_syncs(env: Env) -> None:
    """The save hook writes the state."""
    env.fake.feed(ON_MSG)
    env.plugin._phook_save()
    assert json.loads((env.home / "noexp.txt").read_text()) == {"noexp": True}
