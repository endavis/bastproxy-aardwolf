"""Tests for the Aardwolf daily plugin, with a stubbed API that drives its triggers."""

import ast
import logging
import re
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any, cast
from unittest.mock import MagicMock

import pytest
from event_keys import assert_raised_described

import aardwolf
from aardwolf.daily.libs import (
    ALL_LINES_ID,
    BLESSING_WAIT,
    TIMER_NAME,
    TRIGGERS,
)
from aardwolf.daily.libs import EVENTS as SUFFIX_EVENTS

if TYPE_CHECKING:
    from bastproxy.libs.records import NetworkData

    from aardwolf.daily.plugin._daily import DailyPlugin

PLUGIN_ID = "plugins.aardwolf.daily"
EVENT_AVAILABLE = f"ev_{PLUGIN_ID}_available"
EVENT_RECEIVED = f"ev_{PLUGIN_ID}_received"
EVENTS = {f"ev_{PLUGIN_ID}_{suffix}": info for suffix, info in SUFFIX_EVENTS.items()}
WAIT = "You can receive a new daily blessing in 1 hour, 2 minutes and 3 seconds."
WAIT_SHORT = "You can receive a new daily blessing in 5 seconds."
WAIT_ZERO = "You can receive a new daily blessing in 0 seconds."
READY = "You are ready to receive a new daily blessing."
TOOK = "You bow your head to Ayla and receive your daily blessing."


class FakeApi:
    """A stand-in for the bastproxy API that records the calls and drives the triggers."""

    def __init__(self) -> None:
        self.events_added: dict[str, dict[str, Any]] = {}
        self.raised: list[tuple[str, dict[str, Any] | None]] = []
        self.triggers: dict[str, str] = {}
        self.trigger_cbs: dict[str, list[Callable[..., Any]]] = {}
        self.add_ok = True
        self.record: dict[str, Any] = {}
        self.active = False
        self.state: object = 3
        self.timers: dict[str, tuple[Callable[..., Any], float, dict[str, object]]] = {}
        self.removed: list[str] = []
        self.settings: dict[str, Any] = {}
        self.validators: dict[str, Callable[..., Any]] = {}
        self.table: dict[str, Callable[..., Any]] = {
            "plugins.core.settings:setting.add": self._setting_add,
            "plugins.core.settings:setting.get": lambda pid, name: self.settings[name],
            "plugins.core.events:event.add": self._event_add,
            "plugins.core.events:event.raise": self._event_raise,
            "plugins.core.events:event.current.record.get": lambda: self.record,
            "plugins.core.triggers:trigger.add": self._trigger_add,
            "plugins.core.triggers:trigger.register": self._trigger_register,
            "plugins.core.triggers:trigger.unregister": self._trigger_unregister,
            "plugins.core.timers:timer.add": self._timer_add,
            "plugins.core.timers:timer.exists": lambda name: name in self.timers,
            "plugins.core.timers:timer.remove": self._timer_remove,
            "libs.api:character.is.active": lambda: self.active,
            "libs.net.protocols:gmcp.value.get": lambda path: self.state,
        }

    def __call__(self, name: str) -> Callable[..., Any]:
        """Return the fake for an API name; an unknown name is a KeyError."""
        return self.table[name]

    def _setting_add(self, pid: str, name: str, default: object, *a: object, **kw: object) -> None:
        self.settings.setdefault(name, default)
        if "validator" in kw:
            self.validators[name] = cast("Callable[..., Any]", kw["validator"])

    def _event_add(self, name: str, created_by: str, **kwargs: object) -> None:
        self.events_added[name] = kwargs

    def _event_raise(self, name: str, event_args: dict[str, Any] | None = None) -> None:
        self.raised.append((name, event_args))

    def _trigger_add(self, name: str, regex: str, **kwargs: object) -> SimpleNamespace:
        self.triggers[name] = regex
        self.trigger_cbs.setdefault(name, [])
        return SimpleNamespace(success=self.add_ok, trigger=SimpleNamespace(trigger_id=name))

    def _trigger_register(self, trigger_id: str, func: Callable[..., Any]) -> bool:
        self.trigger_cbs.setdefault(trigger_id, []).append(func)
        return True

    def _trigger_unregister(self, trigger_id: str, func: Callable[..., Any]) -> bool:
        self.trigger_cbs[trigger_id].remove(func)
        return True

    def _timer_add(
        self, name: str, func: Callable[..., Any], seconds: float, **kwargs: object
    ) -> None:
        self.timers[name] = (func, seconds, kwargs)

    def _timer_remove(self, name: str) -> None:
        self.removed.append(name)
        del self.timers[name]

    def feed(self, *lines: str, prompt: bool = False) -> None:
        """Run each line through the triggers the way the core matcher does.

        The all-lines callbacks run after the named triggers, with the line in the record.
        """
        for line in lines:
            for name, regex in list(self.triggers.items()):
                match = re.match(regex, line)
                if not match:
                    continue
                self.record = {"matches": match.groupdict()}
                for func in list(self.trigger_cbs[name]):
                    func()
            self.record = {"line": SimpleNamespace(noansi=line, is_prompt=prompt)}
            for func in list(self.trigger_cbs.get(ALL_LINES_ID, [])):
                func()


class Env:
    """The plugin under test with its fake API and the lines sent to the mud."""

    def __init__(self, plugin: "DailyPlugin", fake: FakeApi, mud: list[str]) -> None:
        self.plugin = plugin
        self.fake = fake
        self.mud = mud

    def next_text(self) -> str:
        """Return the output of the next command."""
        result = self.plugin._command_next()
        assert result.success
        return str(result.message[0])


def build(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, fake: FakeApi, load: bool = True) -> Env:
    """Build a plugin with a fake API and a fake send, and load it."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from aardwolf.daily.plugin import _daily

    mud: list[str] = []

    class FakeSend:
        def __init__(self, message: "NetworkData") -> None:
            self.message = message

        def __call__(self) -> None:
            mud.extend(str(item.line) for item in self.message)

    monkeypatch.setattr(_daily, "SendDataDirectlyToMud", FakeSend)
    plugin = _daily.DailyPlugin.__new__(_daily.DailyPlugin)
    plugin.plugin_id = PLUGIN_ID
    plugin.api = MagicMock(side_effect=fake)
    plugin._phook_init_plugin()
    if load:
        plugin._phook_initialize()
    return Env(plugin, fake, mud)


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Env]:
    """A loaded plugin with an inactive character."""
    fake = FakeApi()
    yield build(monkeypatch, tmp_path, fake)
    assert_raised_described(fake.raised, EVENTS)


def test_plugin_is_discovered(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The loader's discovery finds the plugin without errors."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from bastproxy.libs.plugins.imputils import find_packages_and_plugins

    result = find_packages_and_plugins(Path(aardwolf.__file__).resolve().parent, "aardwolf.")
    assert not result.errors
    assert "aardwolf.daily" in {p["plugin_id"] for p in result.plugins}


def test_plugin_imports_no_other_plugin() -> None:
    """A plugin reaches another through its API: only aardwolf._libs and its own package."""
    root = Path(aardwolf.__file__).resolve().parent / "daily"
    own = ("aardwolf._libs", "aardwolf.daily")
    for path in root.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                if node.module.startswith("aardwolf."):
                    assert node.module.startswith(own), path
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    assert not alias.name.startswith("aardwolf.") or alias.name.startswith(own), (
                        path
                    )


def test_metadata() -> None:
    """The plugin is optional and depends on the core plugins it uses and connect."""
    from aardwolf import daily

    assert daily.PLUGIN_REQUIRED is False
    assert set(daily.PLUGIN_DEPENDENCIES) == {
        "plugins.core.events",
        "plugins.core.triggers",
        "plugins.core.timers",
        "plugins.core.commands",
        "plugins.aardwolf.connect",
    }


def test_after_load_adds_event_and_triggers(env: Env) -> None:
    """The event and the three triggers are added, with a callback each."""
    fake = env.fake
    assert set(fake.events_added) == set(EVENTS)
    assert all(kw["description"] for kw in fake.events_added.values())
    assert set(fake.triggers) == {spec.name for spec in TRIGGERS}
    assert all(len(cbs) == 1 for cbs in fake.trigger_cbs.values())
    assert env.mud == []


def test_trigger_add_failure_logs_and_continues(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """A trigger that cannot be added is logged and skipped."""
    fake = FakeApi()
    fake.add_ok = False
    with caplog.at_level(logging.ERROR):
        build(monkeypatch, tmp_path, fake)
    assert all(not cbs for cbs in fake.trigger_cbs.values())
    for spec in TRIGGERS:
        assert f"could not add the {spec.name} trigger" in caplog.text


def test_wait_line_arms_a_one_time_timer(env: Env) -> None:
    """A wait line sets the next time and arms a one-time timer for the wait."""
    env.fake.feed(WAIT)
    func, seconds, kwargs = env.fake.timers[TIMER_NAME]
    assert seconds == 3723
    assert kwargs == {"onetime": True}
    assert func == env.plugin._timer_available
    assert env.next_text().startswith("Your next daily is at: ")
    assert env.fake.raised == []


def test_timer_fire_raises_once_and_clears(env: Env) -> None:
    """The timer raises the event, the next time is cleared and next says ready."""
    env.fake.feed(WAIT_SHORT)
    env.fake.timers[TIMER_NAME][0]()
    assert env.fake.raised == [(EVENT_AVAILABLE, None)]
    assert env.next_text() == "Your daily blessing is ready"
    assert TIMER_NAME not in env.fake.timers


def test_zero_second_wait_raises_without_a_timer(env: Env) -> None:
    """A wait the timer core would refuse raises the event at once."""
    env.fake.feed(WAIT_ZERO)
    assert env.fake.raised == [(EVENT_AVAILABLE, None)]
    assert env.fake.timers == {}


def test_bad_wait_does_nothing(env: Env) -> None:
    """A wait that cannot be read changes nothing."""
    env.fake.record = {"matches": {"wait": "soon"}}
    env.plugin._trigger_wait()
    env.fake.record = {}
    env.plugin._trigger_wait()
    assert env.fake.timers == {}
    assert env.fake.raised == []
    assert env.next_text() == "Please type daily to update plugin"


def test_ready_line_raises_and_removes_a_timer(env: Env) -> None:
    """The ready line raises the event and removes a timer that exists."""
    env.fake.feed(WAIT)
    env.fake.feed(READY)
    assert env.fake.raised == [(EVENT_AVAILABLE, None)]
    assert env.fake.removed == [TIMER_NAME]
    assert env.fake.timers == {}


def test_ready_line_without_a_timer_does_not_remove(env: Env) -> None:
    """With no timer there is no remove call, and the event is raised on every ready line."""
    env.fake.feed(READY, READY)
    assert env.fake.raised == [(EVENT_AVAILABLE, None)] * 2
    assert env.fake.removed == []


def test_took_line_arms_23_hours(env: Env) -> None:
    """The took line arms the blessing wait and replaces an earlier timer."""
    env.fake.feed(READY)
    env.fake.feed(TOOK)
    assert env.fake.timers[TIMER_NAME][1] == BLESSING_WAIT
    assert env.next_text().startswith("Your next daily is at: ")


def test_second_wait_replaces_the_timer(env: Env) -> None:
    """A new wait line removes the old timer and arms a new one."""
    env.fake.feed(WAIT, WAIT_SHORT)
    assert env.fake.removed == [TIMER_NAME]
    assert env.fake.timers[TIMER_NAME][1] == 5


def test_next_before_anything_is_known(env: Env) -> None:
    """Before any line the command asks for the daily."""
    assert env.next_text() == "Please type daily to update plugin"


@pytest.mark.parametrize(
    ("record", "state", "sent"),
    [
        ({"is_character_active": True}, 3, ["daily"]),
        ({"is_character_active": True}, 8, []),
        ({"is_character_active": True}, None, []),
        ({"is_character_active": False}, 3, []),
        ({}, 3, []),
    ],
)
def test_character_active_sends_daily(
    env: Env, record: dict[str, Any], state: object, sent: list[str]
) -> None:
    """daily is sent only for an active character in state 3."""
    env.fake.state = state
    env.fake.record = record
    env.plugin._eventcb_character_active()
    assert env.mud == sent


def test_character_active_sends_nothing_when_known(env: Env) -> None:
    """With a next time or an available daily nothing is sent."""
    env.fake.record = {"is_character_active": True}
    env.fake.feed(WAIT)
    env.fake.record = {"is_character_active": True}
    env.plugin._eventcb_character_active()
    env.fake.feed(READY)
    env.fake.record = {"is_character_active": True}
    env.plugin._eventcb_character_active()
    assert env.mud == []


def test_load_with_active_character_sends(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """A plugin loaded while the character is active sends daily."""
    fake = FakeApi()
    fake.active = True
    assert build(monkeypatch, tmp_path, fake).mud == ["daily"]


def test_load_with_inactive_character_sends_nothing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A plugin loaded before the character is active sends nothing."""
    fake = FakeApi()
    assert build(monkeypatch, tmp_path, fake).mud == []


def test_timeformat_setting_is_added_with_the_default(env: Env) -> None:
    """The timeformat setting defaults to the old format and refuses a bad pattern."""
    from aardwolf.daily.libs import TIME_FORMAT

    assert env.fake.settings["timeformat"] == TIME_FORMAT
    assert env.fake.validators["timeformat"]("%H") is None
    assert env.fake.validators["timeformat"]("plain") is not None


def test_timeformat_setting_changes_the_next_output(env: Env) -> None:
    """The next command reads the setting each time, so a change needs no reload."""
    import time

    env.plugin._next_time = 86400.0
    default = env.next_text()
    env.fake.settings["timeformat"] = "AT %H %d"
    changed = env.next_text()
    assert changed == "Your next daily is at: " + time.strftime("AT %H %d", time.localtime(86400.0))
    assert changed != default


TABLE_LINES = (
    "You have the following daily blessings active:",
    "Blessing                                                       Time Left",
    "-------------------------------------------------------------- ----------------",
    "Next 65 mobs killed will reward double experience              18:00:00",
    "Next 3 quests completed will reward double quest points        18:00:00",
    "Next 66 mobs killed will reward bonus gold                     18:00:00",
    "2 instant levels or powerups. Type 'level up' to use.          18:00:00",
)
REWARD_LINES = (
    "Ayla blesses you with 420,000 additional gold.",
    "Ayla blesses you with a free point of instinct in scorpion strike.",
)


def blessings_text(env: Env) -> list[str]:
    """Return the output of the blessings command."""
    result = env.plugin._command_blessings()
    assert result.success
    return [str(line) for line in result.message]


def receive(env: Env) -> None:
    """Feed the receive line, the table, the rewards and the blank line that ends them."""
    env.fake.feed(TOOK, *TABLE_LINES, *REWARD_LINES, "")


def test_receive_raises_the_event_once_with_rows_and_rewards(env: Env) -> None:
    """The took line, the table and the rewards raise one event with what they hold."""
    before = time.time()
    receive(env)
    assert [name for name, _ in env.fake.raised] == [EVENT_RECEIVED]
    payload = env.fake.raised[0][1] or {}
    assert before - 1 <= payload["time"] <= time.time()
    assert [(r["kind"], r["count"], r["left"]) for r in payload["rows"]] == [
        ("expkills", 65, 64800),
        ("quests", 3, 64800),
        ("goldkills", 66, 64800),
        ("instantlevel", 2, 64800),
    ]
    assert payload["rewards"] == [
        {"kind": "gold", "text": "420,000 additional gold", "amount": 420000},
        {"kind": "instinct", "text": "scorpion strike", "amount": 1},
    ]
    assert env.fake.timers[TIMER_NAME][1] == BLESSING_WAIT
    assert env.fake.trigger_cbs[ALL_LINES_ID] == []


def test_blessings_command_shows_rows_and_rewards(env: Env) -> None:
    """The command lists the active blessings with counts and the last rewards."""
    assert blessings_text(env) == ["No daily blessing is active"]
    receive(env)
    lines = blessings_text(env)
    assert lines[0] == "Active daily blessings:"
    assert lines[1].startswith("  Double experience kills: 65 (")
    assert "(17:59:" in lines[1] or "(18:00:00 left)" in lines[1]
    assert "  Instant levels or powerups: 2 (" in lines[4]
    assert lines[5:] == [
        "The last blessing also gave:",
        "  420,000 gold",
        "  a free point of instinct in scorpion strike",
    ]


def test_daily_reply_refreshes_without_raising(env: Env) -> None:
    """The table of a ``daily`` reply replaces the rows and raises no event."""
    receive(env)
    env.fake.raised.clear()
    env.fake.feed(
        *TABLE_LINES[:3],
        "Next 10 mobs killed will reward double experience              12:00:00",
        "You received your last daily blessing at 26 Nov 2026 16:33:38.",
    )
    assert env.fake.raised == []
    lines = blessings_text(env)
    assert lines[1].startswith("  Double experience kills: 10 (")
    assert len(lines) == 2 + 3
    assert env.fake.trigger_cbs[ALL_LINES_ID] == []


def test_daily_reply_with_no_table_rows_clears_the_rows(env: Env) -> None:
    """A table with no rows empties the active blessings."""
    receive(env)
    env.fake.feed(TABLE_LINES[0])
    env.fake.feed("<prompt>", prompt=True)
    assert not env.plugin._active


def test_stale_took_line_is_not_a_receive(env: Env) -> None:
    """A table that starts long after the took line is a refresh."""
    env.fake.feed(TOOK)
    env.plugin._took_at = time.time() - 60
    env.fake.feed(*TABLE_LINES, "")
    assert env.fake.raised == []
    assert env.plugin._active


def test_took_line_is_used_once(env: Env) -> None:
    """A second table after a receive is a refresh."""
    receive(env)
    env.fake.raised.clear()
    env.fake.feed(*TABLE_LINES, "")
    assert env.fake.raised == []


def test_prompt_ends_the_table(env: Env) -> None:
    """A prompt ends a receive with no blank line."""
    env.fake.feed(TOOK, *TABLE_LINES)
    env.fake.feed("<prompt>", prompt=True)
    assert [name for name, _ in env.fake.raised] == [EVENT_RECEIVED]


def test_remaining_lines_update_the_counts(env: Env) -> None:
    """The remaining lines set the counts; zero removes the row."""
    receive(env)
    env.fake.feed("You have 40 daily blessing bonus experience kills remaining.")
    env.fake.feed("Daily bonus exp not used. You have 40 bonus experience kills remaining.")
    env.fake.feed("You have 12 daily blessing bonus gold kills remaining.")
    env.fake.feed("You have 1 daily blessing bonus quest remaining.")
    counts = {row["kind"]: row["count"] for row in env.plugin._active}
    assert counts == {"expkills": 40, "quests": 1, "goldkills": 12, "instantlevel": 2}
    env.fake.feed("You have no daily blessing bonus quests remaining.")
    assert "quests" not in {row["kind"] for row in env.plugin._active}


def test_remaining_line_without_a_row_changes_nothing(env: Env) -> None:
    """A remaining line before any table is ignored."""
    env.fake.feed("You have 5 daily blessing bonus experience kills remaining.")
    assert env.plugin._active == []


def test_other_player_lines_change_nothing(env: Env) -> None:
    """Lines of other players' blessings start no read and change no count."""
    receive(env)
    before = [dict(row) for row in env.plugin._active]
    env.fake.feed(
        "Someone bows his head towards Ayla and receives his daily blessing.",
        "Double experience for 10 minutes courtesy of Someone's daily blessing.",
        "You don't receive 40 bonus experience points in honor of Someone reaching superhero.",
        "INFO: Bonus experience has now expired.",
    )
    assert env.plugin._active == before
    assert env.fake.trigger_cbs[ALL_LINES_ID] == []
    assert len(env.fake.raised) == 1


def test_free_level_lowers_the_instant_level_row(env: Env) -> None:
    """Each use lowers the count and the last one removes the row."""
    receive(env)
    env.fake.feed("You have used your daily blessing free level.")
    counts = {row["kind"]: row["count"] for row in env.plugin._active}
    assert counts["instantlevel"] == 1
    env.fake.feed("You have used your daily blessing free level.")
    assert "instantlevel" not in {row["kind"] for row in env.plugin._active}
    env.fake.feed("You have used your daily blessing free level.")


def test_disconnect_drops_the_read_and_the_blessings(env: Env) -> None:
    """A disconnect in the middle of a table unregisters the all-lines callback."""
    env.fake.feed(TOOK, *TABLE_LINES[:4])
    assert len(env.fake.trigger_cbs[ALL_LINES_ID]) == 1
    env.plugin._eventcb_disconnect()
    assert env.fake.trigger_cbs[ALL_LINES_ID] == []
    assert env.plugin._active == []
    env.fake.feed("")
    assert env.fake.raised == []


def test_bad_left_match_is_ignored(env: Env) -> None:
    """A remaining match that cannot be read changes nothing."""
    receive(env)
    env.fake.record = {"matches": {"count": "x", "what": "quest"}}
    env.plugin._trigger_left()
    env.fake.record = {}
    env.plugin._trigger_left()
    assert len(env.plugin._active) == 4
