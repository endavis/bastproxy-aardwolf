"""Tests for the Aardwolf quest plugin, with a stubbed API."""

import re
from collections.abc import Callable, Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any
from unittest.mock import MagicMock

import pytest
from event_keys import assert_raised_described
from statdb_support import make_db

import aardwolf
from aardwolf.quest.libs import EVENTS as SUFFIX_EVENTS
from aardwolf.quest.libs import MAPPER_APIS

if TYPE_CHECKING:
    from aardwolf.quest.plugin._quest import QuestPlugin

PLUGIN_ID = "plugins.aardwolf.quest"
EVENTS = {f"ev_{PLUGIN_ID}_{suffix}": info for suffix, info in SUFFIX_EVENTS.items()}
VIEW_CHANGED = f"ev_{PLUGIN_ID}_view_changed"
NOW = 1000.0
START = {"action": "start", "targ": "a rat", "area": "Sewers", "room": "Dark Hall", "timer": 30}
WHOIS = {"name": "Bast", "level": 50, "totallevels": 50, "remorts": 1, "classes": []}
COMP = {"action": "comp", "qp": 20, "totqp": 25, "tp": 5, "gold": 300}
GMCP: dict[str, Any] = {
    "char.status.level": 50,
    "char.base.remorts": 2,
    "char.base.tier": 1,
    "char.base.redos": 0,
}


class FakeApi:
    """A stand-in for the bastproxy API."""

    def __init__(self) -> None:
        self.gmcp: dict[str, Any] = dict(GMCP)
        self.events_added: list[tuple[str, str]] = []
        self.raised: list[tuple[str, dict[str, Any]]] = []
        self.record: dict[str, Any] = {}
        self.providers: dict[
            str, tuple[Callable[[], Any], list[dict[str, str]] | None, str, Any]
        ] = {}
        self.provider_changes: list[tuple[str, str]] = []
        # the view_changed events, kept apart so exact ``raised`` assertions stay
        self.view_changes: list[str] = []
        # the published values, the calls that made them, and the names core refuses
        self.state: dict[str, Any] = {}
        self.state_sets: list[tuple[str, Any]] = []
        self.state_removes: list[str] = []
        self.state_refused: set[str] = set()
        # the core mapper: its rooms, areas and the room the character is in
        self.mapper_present = False
        self.areas: dict[str, dict[str, Any]] = {}
        self.rooms: dict[str, dict[str, Any]] = {}
        self.current: str | None = None
        self.mapper_calls: list[str] = []

    def add_room(self, uid: str, name: str, area: str, area_name: str) -> None:
        """Add a room, and its area, to the fake mapper."""
        self.areas[area] = {"uid": area, "name": area_name}
        self.rooms[uid] = {"uid": uid, "name": name, "area": area}

    def _state_set(self, name: str, value: object) -> bool:
        self.state_sets.append((name, value))
        if name in self.state_refused:
            return False
        self.state[name] = value
        return True

    def _state_remove(self, name: str) -> bool:
        self.state_removes.append(name)
        return self.state.pop(name, None) is not None

    def _mapper(self, name: str, result: Callable[..., Any]) -> Callable[..., Any]:
        def call(*args: object, **kwargs: object) -> object:
            self.mapper_calls.append(name)
            return result(*args, **kwargs)

        return call

    def _room_list(self, name: str | None = None, area: str | None = None) -> list[dict[str, Any]]:
        return [
            r
            for r in self.rooms.values()
            if (area is None or r["area"] == area)
            and (name is None or name.lower() in r["name"].lower())
        ]

    def __call__(self, name: str) -> Callable[..., Any]:
        """Return the fake for an API name."""
        table: dict[str, Callable[..., Any]] = {
            "plugins.core.events:event.add": self._event_add,
            "plugins.core.events:event.raise": self._event_raise,
            "plugins.core.events:event.current.record.get": lambda: self.record,
            "libs.net.protocols:gmcp.value.get": self.gmcp.get,
            "plugins.core.web:web.provider.add": self._provider_add,
            "plugins.core.web:web.provider.changed.raise": self._provider_changed,
            "plugins.core.colors:colorcode.to.spans": self._to_spans,
            "plugins.core.colors:colorcode.strip": lambda text: re.sub(r"@[A-Za-z]", "", text),
            "libs.state:state.value.set": self._state_set,
            "libs.state:state.value.remove": self._state_remove,
            "libs.api:api.exists": lambda api: self.mapper_present and api in MAPPER_APIS,
            "plugins.client.mapper:area.list": self._mapper(
                "area.list", lambda: list(self.areas.values())
            ),
            "plugins.client.mapper:area.get": self._mapper(
                "area.get", lambda uid: self.areas.get(uid)
            ),
            "plugins.client.mapper:room.list": self._mapper("room.list", self._room_list),
            "plugins.client.mapper:room.get": self._mapper(
                "room.get", lambda uid: self.rooms.get(uid)
            ),
            "plugins.client.mapper:room.current.get": self._mapper(
                "room.current.get", lambda: self.current
            ),
        }
        return table[name]

    @staticmethod
    def _to_spans(text: str) -> list[dict[str, Any]]:
        """A converter that gives one default span for the text."""
        return [{"text": text, "fg": None, "bg": None, "bold": False}]

    def _provider_add(
        self,
        owner: str,
        name: str,
        snapshot: Callable[[], Any],
        columns: list[dict[str, str]] | None = None,
        kind: str = "json",
        event: str | None = None,
        title: str | None = None,
        hints: dict[str, Any] | None = None,
    ) -> str | None:
        """Record a web.provider.add call; return the topic."""
        self.providers[name] = (snapshot, columns, kind, event)
        return f"{owner}.{name}"

    def _provider_changed(self, owner: str, name: str) -> bool:
        """Record a web.provider.changed.raise call."""
        self.provider_changes.append((owner, name))
        return True

    def _event_add(self, name: str, created_by: str, **kwargs: object) -> None:
        self.events_added.append((name, created_by))

    def _event_raise(self, name: str, event_args: dict[str, Any] | None = None) -> None:
        if name == VIEW_CHANGED:
            self.view_changes.append(name)
            return
        self.raised.append((name, {} if event_args is None else event_args))


class Env:
    """The plugin under test with its fake API."""

    def __init__(self, plugin: "QuestPlugin", fake: FakeApi, home: Path) -> None:
        self.plugin = plugin
        self.fake = fake
        self.home = home

    def send(self, data: object) -> None:
        """The MUD sends a Comm.Quest message."""
        self.fake.record = {"package": "Comm.Quest", "data": data}
        self.plugin._eventcb_quest()


def build(home: Path, fake: FakeApi) -> "QuestPlugin":
    """Build and load a plugin on a data directory."""
    from aardwolf.quest.plugin import _quest

    plugin = _quest.QuestPlugin.__new__(_quest.QuestPlugin)
    plugin.plugin_id = PLUGIN_ID
    plugin.plugin_info = SimpleNamespace(data_directory=home)  # type: ignore[assignment]
    plugin.api = MagicMock(side_effect=fake)
    plugin._phook_init_plugin()
    plugin._phook_initialize()
    return plugin


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Env]:
    """Build a QuestPlugin with a fake API and load it."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    fake = FakeApi()
    plugin = build(tmp_path, fake)
    monkeypatch.setattr(type(plugin), "_now", staticmethod(lambda: NOW))
    yield Env(plugin, fake, tmp_path)


def test_plugin_is_discovered(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The loader's discovery finds the plugin without errors."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from bastproxy.libs.plugins.imputils import find_packages_and_plugins

    result = find_packages_and_plugins(Path(aardwolf.__file__).resolve().parent, "aardwolf.")
    assert not result.errors
    assert "aardwolf.quest" in {p["plugin_id"] for p in result.plugins}


def test_dependencies() -> None:
    """The plugin depends on events and connect."""
    from aardwolf import quest

    assert "plugins.aardwolf.connect" in quest.PLUGIN_DEPENDENCIES
    assert "plugins.core.events" in quest.PLUGIN_DEPENDENCIES
    assert "plugins.core.web" in quest.PLUGIN_DEPENDENCIES


def test_after_load_adds_all_events(env: Env) -> None:
    """All nine events are added by the plugin."""
    assert len(env.fake.events_added) == 9
    assert {created for _, created in env.fake.events_added} == {PLUGIN_ID}
    assert all(n.startswith("ev_plugins.aardwolf.quest_") for n, _ in env.fake.events_added)


@pytest.mark.parametrize("action", ["ready", "reset"])
def test_ready_and_reset_raise_empty(env: Env, action: str) -> None:
    """Ready and reset raise their event with no data."""
    env.send({"action": action})
    assert env.fake.raised == [(f"ev_plugins.aardwolf.quest_{action}", {})]


def test_start_resets_state(env: Env) -> None:
    """Start clears the old state and raises the new one."""
    env.plugin.quest["qp"] = 99
    env.send(START)
    name, payload = env.fake.raised[0]
    assert name == "ev_plugins.aardwolf.quest_start"
    assert "qp" not in payload
    assert "qp" not in env.plugin.quest
    assert payload["mobname"] == "a rat"
    assert payload["mobarea"] == "Sewers"
    assert payload["mobroom"] == "Dark Hall"
    assert payload["stimer"] == 30
    assert payload["starttime"] == NOW
    assert payload["finishtime"] == payload["killedtime"] == -1
    assert payload["failed"] == 0
    assert payload["level"] == (1 + 0) * 1407 + (2 - 1) * 201 + 50


def test_start_with_missing_gmcp(env: Env) -> None:
    """Start still raises when the char data is missing."""
    env.fake.gmcp.clear()
    env.send(START)
    assert env.fake.raised[0][0] == "ev_plugins.aardwolf.quest_start"
    assert isinstance(env.fake.raised[0][1]["level"], int)


def test_killed(env: Env) -> None:
    """Killed sets killedtime and keeps the start fields."""
    env.send(START)
    env.send({"action": "killed"})
    name, payload = env.fake.raised[1]
    assert name == "ev_plugins.aardwolf.quest_killed"
    assert payload["killedtime"] == NOW
    assert payload["mobname"] == "a rat"


def test_comp(env: Env) -> None:
    """Comp sets finishtime and merges the message."""
    env.send(START)
    env.send(COMP)
    name, payload = env.fake.raised[1]
    assert name == "ev_plugins.aardwolf.quest_comp"
    assert payload["finishtime"] == NOW
    assert payload["qp"] == 20
    assert payload["totqp"] == 25
    assert payload["tp"] == 5
    assert payload["gold"] == 300
    assert payload["failed"] == 0


@pytest.mark.parametrize("action", ["fail", "timeout"])
def test_fail_and_timeout(env: Env, action: str) -> None:
    """Fail and timeout raise quest_failed."""
    env.send(START)
    env.send({"action": action})
    name, payload = env.fake.raised[1]
    assert name == "ev_plugins.aardwolf.quest_failed"
    assert payload["finishtime"] == NOW
    assert payload["failed"] == 1


def test_status_leaves_state(env: Env) -> None:
    """Status raises the message and does not change the state."""
    env.send(START)
    before = dict(env.plugin.quest)
    message = {"action": "status", "id": 3, "targ": "x"}
    env.send(message)
    assert env.fake.raised[1] == ("ev_plugins.aardwolf.quest_status", message)
    assert dict(env.plugin.quest) == before


@pytest.mark.parametrize(
    "data",
    [{"action": "bogus"}, {"targ": "x"}, None, "start", ["start"], {"action": ["start"]}],
)
def test_bad_input_raises_nothing(env: Env, data: object) -> None:
    """Unknown, missing and non-dict input raises nothing."""
    env.send(data)
    assert env.fake.raised == []


def test_payloads_are_plain_copies(env: Env) -> None:
    """Payloads are dicts and changing one leaves the state alone."""
    env.send(START)
    payload = env.fake.raised[0][1]
    assert type(payload) is dict
    payload["mobname"] = "changed"
    assert env.plugin.quest["mobname"] == "a rat"


def test_state_is_persisted(env: Env) -> None:
    """The state is on disk, survives a new plugin, and the save hook syncs."""
    from bastproxy.libs.persistentdict import PersistentDict

    env.send(START)
    assert PersistentDict(PLUGIN_ID, env.home / "quest.txt", "c")["mobname"] == "a rat"
    again = build(env.home, FakeApi())
    assert again.quest["mobname"] == "a rat"
    env.plugin.quest["extra"] = 1
    env.plugin._phook_save()
    assert PersistentDict(PLUGIN_ID, env.home / "quest.txt", "c")["extra"] == 1


def test_comp_payload_is_saved_by_statdb(env: Env, tmp_path: Path) -> None:
    """The quest_comp payload feeds statdb's save_quest."""
    from aardwolf.statdb.libs import StatStore

    env.send(START)
    env.send(COMP)
    database = make_db(tmp_path / "db")
    try:
        store = StatStore(database)
        store.save_whois(WHOIS)
        store.save_quest(env.fake.raised[1][1])
        row = database.select("SELECT * FROM quests")[0]
        assert row["mobname"] == "a rat"
        assert row["level"] == 1407 + 201 + 50
        assert row["starttime"] == NOW
        assert row["finishtime"] == NOW
        assert row["qp"] == 20
        assert row["totqp"] == 25
        assert row["tp"] == 5
        stat = database.select("SELECT questscomplete FROM stats WHERE milestone = 'current'")
        assert stat[0]["questscomplete"] == 1
    finally:
        database.close()


def test_failed_payload_is_saved_by_statdb(env: Env, tmp_path: Path) -> None:
    """The quest_failed payload feeds statdb's save_quest."""
    from aardwolf.statdb.libs import StatStore

    env.send(START)
    env.send({"action": "fail"})
    database = make_db(tmp_path / "db")
    try:
        store = StatStore(database)
        store.save_whois(WHOIS)
        store.save_quest(env.fake.raised[1][1])
        row = database.select("SELECT * FROM quests")[0]
        assert row["failed"] == 1
        stat = database.select("SELECT questsfailed FROM stats WHERE milestone = 'current'")
        assert stat[0]["questsfailed"] == 1
    finally:
        database.close()


def test_raised_keys_are_all_described(env: Env) -> None:
    """Every action raises only keys its event describes in arg_descriptions (#43)."""
    env.send({"action": "ready"})
    env.send(START)
    env.send({"action": "killed"})
    env.send(COMP)
    env.send(START)
    env.send({"action": "fail"})
    env.send({"action": "status", "status": "ready"})
    env.send({"action": "reset"})
    assert len(env.fake.raised) == 8
    assert_raised_described(env.fake.raised, EVENTS)


def test_live_comp_keys_are_described(env: Env) -> None:
    """The comp message from Aardwolf also carries completed and wait (#50)."""
    env.send(START)
    env.send({**COMP, "completed": 1, "wait": 30})
    name, payload = env.fake.raised[1]
    assert name == "ev_plugins.aardwolf.quest_comp"
    assert (payload["completed"], payload["wait"]) == (1, 30)
    assert_raised_described(env.fake.raised, EVENTS)


def test_live_status_keys_are_described(env: Env) -> None:
    """The status message from Aardwolf can carry wait (#164)."""
    env.send({"action": "status", "wait": 5})
    env.send({"action": "status", "status": "ready"})
    assert [name for name, _ in env.fake.raised] == ["ev_plugins.aardwolf.quest_status"] * 2
    assert env.fake.raised[0][1]["wait"] == 5
    assert_raised_described(env.fake.raised, EVENTS)


def test_live_status_during_quest_keys_are_described(env: Env) -> None:
    """The status message during a quest carries targ, room, area, time, timer and target (#244)."""
    env.send(
        {
            "action": "status",
            "status": "active",
            "targ": "a rat",
            "room": "Dark Hall",
            "area": "Sewers",
            "time": 12,
            "timer": 30,
            "target": "killed",
        }
    )
    assert [name for name, _ in env.fake.raised] == ["ev_plugins.aardwolf.quest_status"]
    assert env.fake.raised[0][1]["targ"] == "a rat"
    assert_raised_described(env.fake.raised, EVENTS)


CHANGED = [VIEW_CHANGED]


def test_no_web_provider_is_registered(env: Env) -> None:
    """The plugin offers no provider and tells the web plugin nothing; the view is an API."""
    assert env.fake.providers == {}
    assert not env.fake.provider_changes
    assert env.plugin._api_view_get() is None


def view_spans(view: dict[str, Any]) -> list[dict[str, Any]]:
    """Every span of the text lines of a view."""
    return [span for line in view["body"][0]["lines"] for span in line["spans"]]


def view_text(view: dict[str, Any]) -> str:
    """The text of every span of a view, joined."""
    return " ".join(span["text"] for span in view_spans(view))


def test_web_snapshot_follows_the_quest(env: Env) -> None:
    """The view is a view with the target after the start, then the kill, then the wait."""
    from bastproxy.libs.webview import validate_view

    env.send(START)
    current = env.plugin._api_view_get()
    validate_view(current)
    text = " ".join(span["text"] for span in view_spans(current))
    assert "a rat" in text
    assert "Sewers" in text
    assert "Dark Hall" in text
    assert "Quest Complete - Hand it in" not in text
    countdowns = [span for span in view_spans(current) if "countdown" in span]
    assert [span["countdown"] for span in countdowns] == [NOW + 30 * 60]
    env.send({"action": "killed"})
    killed = env.plugin._api_view_get()
    validate_view(killed)
    assert "Quest Complete - Hand it in" in " ".join(span["text"] for span in view_spans(killed))
    env.send(COMP)
    assert "Next quest:" in view_text(env.plugin._api_view_get())


@pytest.mark.parametrize(
    "data",
    [
        START,
        {"action": "killed"},
        COMP,
        {"action": "fail"},
        {"action": "timeout"},
        {"action": "status", "status": "ready"},
        {"action": "ready"},
        {"action": "reset"},
    ],
)
def test_each_handled_action_raises_a_change(env: Env, data: dict[str, Any]) -> None:
    """Every action the plugin handles tells the web plugin once."""
    env.send(data)
    assert env.fake.view_changes == CHANGED


def test_a_failed_quest_is_reported(env: Env) -> None:
    """A fail makes the quest not active and failed, and the view shows the wait."""
    env.send(START)
    env.send({"action": "fail"})
    assert "Next quest:" in view_text(env.plugin._api_view_get())


@pytest.mark.parametrize(
    "data",
    [{**COMP, "wait": 30}, {"action": "fail", "wait": 30}, {"action": "timeout", "wait": 30}],
)
def test_a_quest_end_shows_the_next_quest_wait(env: Env, data: dict[str, Any]) -> None:
    """A completed, failed or timed out quest shows the wait for the next quest."""
    env.send(START)
    assert env.plugin._api_view_get() is not None
    env.send(data)
    current = env.plugin._api_view_get()
    assert "Next quest:" in view_text(current)
    countdowns = [span["countdown"] for span in view_spans(current) if "countdown" in span]
    assert countdowns == [NOW + 30 * 60]


def test_a_new_quest_after_a_completed_one_gives_a_snapshot(env: Env) -> None:
    """The snapshot comes back when another quest starts."""
    env.send(START)
    env.send(COMP)
    assert "Next quest:" in view_text(env.plugin._api_view_get())
    env.send(START)
    current = env.plugin._api_view_get()
    from bastproxy.libs.webview import validate_view

    validate_view(current)
    text = " ".join(span["text"] for span in view_spans(current))
    assert "a rat" in text
    assert "Sewers" in text
    assert "Dark Hall" in text
    countdowns = [span for span in view_spans(current) if "countdown" in span]
    assert [span["countdown"] for span in countdowns] == [NOW + 30 * 60]


@pytest.mark.parametrize("data", ["text", None, {"action": "bogus"}, {"action": 5}, {}])
def test_unhandled_messages_raise_nothing(env: Env, data: object) -> None:
    """A message that is not a known action changes nothing."""
    env.send(data)
    assert env.fake.view_changes == []


def test_a_quest_action_never_calls_the_web_plugin(env: Env) -> None:
    """An action raises a view change event and registers or changes no web provider."""
    env.send(START)
    assert env.fake.view_changes == CHANGED
    assert env.fake.providers == {}
    assert not env.fake.provider_changes


def _view_lines(env: Env) -> str:
    """The text of the current view's lines, joined."""
    snapshot = env.plugin._api_view_get()
    assert snapshot is not None
    return str(snapshot)


def test_status_syncs_an_unknown_quest(env: Env) -> None:
    """A status message with a target and a timer saves the quest and shows the countdown."""
    before = len(env.fake.view_changes)
    env.send({"action": "status", "status": "active", "targ": "a bat", "timer": 20, "room": "Cave"})
    assert env.plugin.quest["mobname"] == "a bat"
    assert env.plugin.quest["starttime"] == NOW
    assert env.plugin.quest["stimer"] == 20
    assert len(env.fake.view_changes) == before + 1
    assert [name for name, _ in env.fake.raised] == ["ev_plugins.aardwolf.quest_status"]
    text = _view_lines(env)
    assert "a bat" in text
    assert "countdown" in text


def test_status_ready_ends_the_quest_and_shows_available(env: Env) -> None:
    """The ready status ends the saved quest, shows available and raises only quest_status."""
    env.send(START)
    env.send({"action": "status", "status": "ready"})
    assert [name for name, _ in env.fake.raised] == [
        "ev_plugins.aardwolf.quest_start",
        "ev_plugins.aardwolf.quest_status",
    ]
    assert env.plugin.quest["outcome_unknown"] == 1
    assert env.plugin.quest["finishtime"] == NOW
    assert env.plugin.quest["failed"] == 0
    assert "You can quest again!" in view_text(env.plugin._api_view_get())


def test_status_same_target_keeps_start_and_level(env: Env) -> None:
    """A status for the saved target keeps the start and the level."""
    env.send(START)
    level = env.plugin.quest["level"]
    env.send({"action": "status", "targ": "a rat", "timer": 10})
    assert env.plugin.quest["starttime"] == NOW
    assert env.plugin.quest["level"] == level
    assert env.plugin.quest["mobarea"] == "Sewers"


def test_status_killed_shows_target_killed(env: Env) -> None:
    """A killed status sets killedtime and the view says the quest is complete."""
    env.send(START)
    env.send({"action": "status", "target": "killed", "time": 8, "targ": "a rat"})
    assert env.plugin.quest["killedtime"] == NOW
    assert "Quest Complete - Hand it in" in _view_lines(env)


def test_status_missing_target_keeps_the_target(env: Env) -> None:
    """A missing target keeps the saved quest."""
    env.send(START)
    env.send({"action": "status", "targ": "missing", "timer": 10})
    assert env.plugin.quest["mobname"] == "a rat"


def test_status_raises_one_view_change_each(env: Env) -> None:
    """Every status message raises one view change, changed or not."""
    for data in (
        {"action": "status", "targ": "a bat", "timer": 5},
        {"action": "status", "targ": "a bat"},
        {"action": "status", "status": "ready"},
        {"action": "status", "status": "ready"},
    ):
        before = len(env.fake.view_changes)
        env.send(data)
        assert len(env.fake.view_changes) == before + 1


def test_status_events_are_described() -> None:
    """The status event describes its keys and cites the GMCP page."""
    info = SUFFIX_EVENTS["status"]
    assert any("Clients/GMCP" in line for line in info["description"])
    assert {"timer", "time", "target", "targ", "status"} <= set(info["arg_descriptions"])


def test_status_state_persists(env: Env) -> None:
    """The state a status message saves is read back by a new plugin."""
    env.send({"action": "status", "targ": "a bat", "timer": 20})
    env.plugin._phook_save()
    other = build(env.home, FakeApi())
    assert other.quest["mobname"] == "a bat"
    assert other.quest["stimer"] == 20


def test_warning_raises_described_event(env: Env) -> None:
    """A warning raises quest_warning with action and time, all described."""
    env.send(START)
    env.send({"action": "warning", "time": 5})
    assert env.fake.raised[-1] == (
        "ev_plugins.aardwolf.quest_warning",
        {"action": "warning", "time": 5},
    )
    assert_raised_described(env.fake.raised, EVENTS)


def test_warning_refreshes_the_end(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    """After the clock moved, the saved end and the view countdown are now plus the minutes."""
    env.send(START)
    later = NOW + 600
    monkeypatch.setattr(type(env.plugin), "_now", staticmethod(lambda: later))
    env.send({"action": "warning", "time": 5})
    quest = env.plugin.quest
    assert quest["starttime"] + quest["stimer"] * 60 == later + 5 * 60
    assert quest["killedtime"] == -1
    assert "outcome_unknown" not in quest
    current = env.plugin._api_view_get()
    countdowns = [span["countdown"] for span in view_spans(current) if "countdown" in span]
    assert countdowns == [later + 5 * 60]


def test_warning_without_a_quest_changes_nothing(env: Env) -> None:
    """With no active quest the event is raised and the saved state stays empty."""
    env.send({"action": "warning", "time": 5})
    assert [name for name, _ in env.fake.raised] == ["ev_plugins.aardwolf.quest_warning"]
    assert dict(env.plugin.quest) == {}


def test_warning_raises_one_view_change_each(env: Env) -> None:
    """Every warning raises one view change, with or without a quest."""
    for data in (START, {"action": "warning", "time": 5}, {"action": "warning"}):
        before = len(env.fake.view_changes)
        env.send(data)
        assert len(env.fake.view_changes) == before + 1
    env.send({"action": "fail"})
    before = len(env.fake.view_changes)
    env.send({"action": "warning", "time": 1})
    assert len(env.fake.view_changes) == before + 1


def current_view(env: Env) -> dict[str, Any] | None:
    """The view the provider gives now."""
    view: dict[str, Any] | None = env.plugin._api_view_get()
    return view


def test_a_full_cycle_waits_then_is_available_then_starts(env: Env) -> None:
    """Start, comp (wait), ready (available), start: each step shows its view."""
    env.send(START)
    env.send({**COMP, "wait": 10})
    assert env.plugin.quest["between"] == "waiting"
    assert env.plugin.quest["nextquest"] == NOW + 600
    view = current_view(env)
    assert view is not None
    assert "Next quest:" in view_text(view)
    env.send({"action": "ready"})
    assert env.plugin.quest["between"] == "available"
    view = current_view(env)
    assert view is not None
    assert "You can quest again!" in view_text(view)
    env.send(START)
    assert "between" not in env.plugin.quest
    assert "nextquest" not in env.plugin.quest
    view = current_view(env)
    assert view is not None
    assert "a rat" in view_text(view)


def test_payloads_never_carry_the_between_keys(env: Env) -> None:
    """No raised payload has the between keys, though the saved state does."""
    env.send(START)
    env.send({"action": "killed"})
    env.send({**COMP, "wait": 10})
    env.send(START)
    env.send({"action": "fail", "wait": 5})
    env.send({"action": "ready"})
    env.send({"action": "status", "wait": 5})
    env.send({"action": "warning", "time": 3})
    env.send({"action": "reset"})
    for _, payload in env.fake.raised:
        assert "between" not in payload
        assert "nextquest" not in payload


def test_ready_on_an_empty_state_is_available(env: Env) -> None:
    """Ready with no saved quest shows available."""
    env.send({"action": "ready"})
    assert env.plugin.quest["between"] == "available"
    view = current_view(env)
    assert view is not None
    assert "You can quest again!" in view_text(view)


def test_ready_ends_a_stale_active_quest(env: Env) -> None:
    """Ready while a quest is saved as active ends it as outcome unknown, then available."""
    env.send(START)
    env.send({"action": "ready"})
    assert env.plugin.quest["outcome_unknown"] == 1
    assert env.plugin.quest["finishtime"] == NOW
    assert env.plugin.quest["between"] == "available"
    assert env.fake.raised[-1] == ("ev_plugins.aardwolf.quest_ready", {})


def test_status_wait_shows_the_wait(env: Env) -> None:
    """A status with a wait shows the wait on an empty state and after a start."""
    env.send({"action": "status", "wait": 7})
    assert env.plugin.quest["nextquest"] == NOW + 7 * 60
    env.send(START)
    env.send({"action": "status", "wait": 7})
    assert env.plugin.quest["between"] == "waiting"
    assert env.plugin.quest["outcome_unknown"] == 1
    view = current_view(env)
    assert view is not None
    assert "Next quest:" in view_text(view)


def test_status_ready_while_waiting_shows_available(env: Env) -> None:
    """A ready status after a wait switches the view to available."""
    env.send({**COMP, "wait": 10})
    env.send({"action": "status", "status": "ready"})
    assert env.plugin.quest["between"] == "available"
    assert "nextquest" not in env.plugin.quest


def test_status_quest_replaces_the_wait(env: Env) -> None:
    """A status with a running quest replaces the waiting view."""
    env.send({**COMP, "wait": 10})
    env.send({"action": "status", "targ": "a bat", "timer": 20, "room": "Cave"})
    assert "between" not in env.plugin.quest
    view = current_view(env)
    assert view is not None
    assert "a bat" in view_text(view)


def test_between_state_is_persisted(env: Env) -> None:
    """The wait and available states are read back by a rebuilt plugin."""
    env.send({**COMP, "wait": 10})
    env.plugin._phook_save()
    other = build(env.home, FakeApi())
    assert other.quest["between"] == "waiting"
    assert other.quest["nextquest"] == NOW + 600
    env.send({"action": "ready"})
    env.plugin._phook_save()
    again = build(env.home, FakeApi())
    assert again.quest["between"] == "available"


def test_a_status_after_a_restart_syncs_the_state(env: Env) -> None:
    """An old saved state shows nothing until the status reply of the connect syncs it."""
    env.plugin.quest["mobname"] = "a rat"
    env.plugin.quest["finishtime"] = NOW
    assert current_view(env) is None
    env.send({"action": "status", "status": "ready"})
    view = current_view(env)
    assert view is not None
    assert "You can quest again!" in view_text(view)


def test_a_warning_while_waiting_changes_nothing(env: Env) -> None:
    """A warning with no active quest leaves the wait as it is."""
    env.send({**COMP, "wait": 10})
    before = dict(env.plugin.quest)
    env.send({"action": "warning", "time": 3})
    assert dict(env.plugin.quest) == before


NS = "aardwolf.quest."


def mapped(env: Env) -> None:
    """Give the fake mapper a hall in the sewers and a second hall of the same name elsewhere."""
    env.fake.mapper_present = True
    env.fake.add_room("10", "Dark Hall", "sewers", "Sewers")
    env.fake.add_room("11", "Lit Hall", "sewers", "Sewers")


def test_load_publishes_no_quest(env: Env) -> None:
    """With no quest, the state is none and in_target_room is false; no target is published."""
    assert env.fake.state == {f"{NS}state": "none", f"{NS}in_target_room": False}


def test_start_publishes_active_and_the_target(env: Env) -> None:
    """A start with exactly one matching room publishes its uid."""
    mapped(env)
    env.send(START)
    assert env.fake.state == {
        f"{NS}state": "active",
        f"{NS}target_room": "10",
        f"{NS}in_target_room": False,
    }


def test_colours_in_the_target_names_are_stripped(env: Env) -> None:
    """The MUD's colour codes do not stop the target from resolving."""
    mapped(env)
    env.send({**START, "room": "@RDark Hall@w", "area": "@GSewers@w"})
    assert env.fake.state[f"{NS}target_room"] == "10"


def test_arriving_and_leaving_toggles_in_target_room(env: Env) -> None:
    """The arrival event publishes in_target_room for the target and back for another room."""
    mapped(env)
    env.send(START)
    env.fake.current = "10"
    env.plugin._eventcb_room_arrived()
    assert env.fake.state[f"{NS}in_target_room"] is True
    env.fake.current = "11"
    env.plugin._eventcb_room_arrived()
    assert env.fake.state[f"{NS}in_target_room"] is False


def test_arriving_again_sets_nothing(env: Env) -> None:
    """A repeat arrival makes no new set call."""
    mapped(env)
    env.send(START)
    env.fake.current = "10"
    env.plugin._eventcb_room_arrived()
    env.fake.state_sets.clear()
    env.plugin._eventcb_room_arrived()
    assert env.fake.state_sets == []


def test_ambiguous_target_is_not_published_and_the_names_decide(env: Env) -> None:
    """Two rooms of that name in the area: no target_room, in_target_room uses the names."""
    mapped(env)
    env.fake.add_room("12", "Dark Hall", "sewers", "Sewers")
    env.send(START)
    assert f"{NS}target_room" not in env.fake.state
    env.fake.current = "12"
    env.plugin._eventcb_room_arrived()
    assert env.fake.state[f"{NS}in_target_room"] is True
    env.fake.current = "11"
    env.plugin._eventcb_room_arrived()
    assert env.fake.state[f"{NS}in_target_room"] is False


def test_unknown_target_is_not_published(env: Env) -> None:
    """No room of that name: no target_room and in_target_room stays false."""
    mapped(env)
    env.send({**START, "room": "Nowhere"})
    env.fake.current = "10"
    env.plugin._eventcb_room_arrived()
    assert env.fake.state == {
        f"{NS}state": "active",
        f"{NS}in_target_room": False,
    }


def test_the_target_is_looked_up_on_arrival_while_unresolved(env: Env) -> None:
    """A room learned after the start resolves the target on the next arrival."""
    mapped(env)
    env.fake.rooms.pop("10")
    env.send(START)
    assert f"{NS}target_room" not in env.fake.state
    env.fake.add_room("10", "Dark Hall", "sewers", "Sewers")
    env.fake.current = "10"
    env.plugin._eventcb_room_arrived()
    assert env.fake.state[f"{NS}target_room"] == "10"
    assert env.fake.state[f"{NS}in_target_room"] is True


def test_comp_publishes_completed_and_keeps_the_target(env: Env) -> None:
    """The comp message makes the state completed; the old target room still counts."""
    mapped(env)
    env.send(START)
    env.fake.current = "10"
    env.send(COMP)
    assert env.fake.state == {
        f"{NS}state": "completed",
        f"{NS}target_room": "10",
        f"{NS}in_target_room": True,
    }


def test_active_to_killed_to_completed(env: Env) -> None:
    """The kill moves the state to killed, the comp message to completed."""
    mapped(env)
    env.send(START)
    assert env.fake.state[f"{NS}state"] == "active"
    env.send({"action": "killed"})
    assert env.fake.state[f"{NS}state"] == "killed"
    assert env.fake.state[f"{NS}target_room"] == "10"
    env.send(COMP)
    assert env.fake.state[f"{NS}state"] == "completed"


@pytest.mark.parametrize("action", ["fail", "timeout"])
def test_killed_then_fail_or_timeout_is_none(env: Env, action: str) -> None:
    """A quest that fails or times out after the kill is none and drops the target."""
    mapped(env)
    env.send(START)
    env.send({"action": "killed"})
    env.send({"action": action})
    assert env.fake.state == {f"{NS}state": "none", f"{NS}in_target_room": False}


def test_status_after_a_kill_stays_killed(env: Env) -> None:
    """Repeated status messages of the same quest keep killed, with or without the kill flag."""
    mapped(env)
    env.send(START)
    env.send({"action": "killed"})
    env.send({"action": "status", "targ": "a rat", "timer": 20})
    assert env.fake.state[f"{NS}state"] == "killed"
    env.send({"action": "status", "targ": "a rat", "target": "killed", "time": 15})
    assert env.fake.state[f"{NS}state"] == "killed"
    env.send({"action": "status", "timer": 10})
    assert env.fake.state[f"{NS}state"] == "killed"


def test_a_start_after_a_kill_is_active(env: Env) -> None:
    """A start begins a new quest, so a killed state does not carry over."""
    mapped(env)
    env.send(START)
    env.send({"action": "killed"})
    env.send({**START, "targ": "a bat"})
    assert env.fake.state[f"{NS}state"] == "active"


def test_a_killed_quest_keeps_the_target_room(env: Env) -> None:
    """Killed counts like active for the target room and in_target_room."""
    mapped(env)
    env.fake.current = "10"
    env.send(START)
    env.send({"action": "killed"})
    assert env.fake.state[f"{NS}target_room"] == "10"
    assert env.fake.state[f"{NS}in_target_room"] is True


def test_the_documented_action_conditions_hold_together(env: Env) -> None:
    """state=killed and is_questor=true both hold only after the kill, in a questor room."""
    from aardwolf._libs.stateu import own_values
    from aardwolf.mapper.libs import room_values

    mapped(env)

    def holds(room: dict[str, Any]) -> bool:
        published = {
            **env.fake.state,
            **own_values("plugins.aardwolf.mapper", room_values(room)),
        }
        return (
            published.get("aardwolf.quest.state") == "killed"
            and published.get("aardwolf.mapper.room.is_questor") is True
        )

    plain = {"uid": "10", "details": {"details": "shop"}, "flags": []}
    questor = {"uid": "12", "details": {"details": "questor"}, "flags": []}
    env.send(START)
    assert not holds(questor)
    env.send({"action": "killed"})
    assert not holds(plain)
    assert holds(questor)
    env.send(COMP)
    assert not holds(questor)


@pytest.mark.parametrize("action", ["fail", "timeout"])
def test_a_failed_quest_publishes_none(env: Env, action: str) -> None:
    """A failed or timed out quest gives none and drops the target."""
    mapped(env)
    env.fake.current = "10"
    env.send(START)
    env.send({"action": action})
    assert env.fake.state == {f"{NS}state": "none", f"{NS}in_target_room": False}
    assert f"{NS}target_room" not in env.fake.state
    assert f"{NS}target_room" in [name for name, _ in env.fake.state_sets]
    assert f"{NS}target_room" in env.fake.state_removes


def test_without_a_mapper_no_mapper_api_is_called(env: Env) -> None:
    """With the mapper absent the state is published and no mapper API is touched."""
    env.send(START)
    env.plugin._eventcb_room_arrived()
    assert env.fake.state == {f"{NS}state": "active", f"{NS}in_target_room": False}
    assert env.fake.mapper_calls == []


def test_a_refused_value_is_set_again_on_the_next_change(env: Env) -> None:
    """A value core refuses is retried, not assumed published."""
    env.fake.state_refused.add(f"{NS}state")
    env.send(START)
    assert env.fake.state[f"{NS}state"] == "none"
    env.fake.state_refused.clear()
    env.plugin._eventcb_room_arrived()
    assert env.fake.state[f"{NS}state"] == "active"


def test_a_saved_completed_quest_is_published_on_load(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """After a restart the saved quest is published again, with its target."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    first = FakeApi()
    plugin = build(tmp_path, first)
    monkeypatch.setattr(type(plugin), "_now", staticmethod(lambda: NOW))
    first.mapper_present = True
    first.add_room("10", "Dark Hall", "sewers", "Sewers")
    first.record = {"data": START}
    plugin._eventcb_quest()
    first.record = {"data": COMP}
    plugin._eventcb_quest()
    second = FakeApi()
    second.mapper_present = True
    second.add_room("10", "Dark Hall", "sewers", "Sewers")
    second.current = "10"
    build(tmp_path, second)
    assert second.state == {
        f"{NS}state": "completed",
        f"{NS}target_room": "10",
        f"{NS}in_target_room": True,
    }


def test_api_target_get_is_empty_without_a_quest(env: Env) -> None:
    """With no quest the API returns an empty dict."""
    assert env.plugin._api_target_get() == {}


def test_api_target_get_resolves_the_room_with_the_mapper(env: Env) -> None:
    """After a start with the mapper, the dict holds the names and the room uid."""
    mapped(env)
    env.send(START)
    assert env.plugin._api_target_get() == {
        "state": "active",
        "mob": "a rat",
        "area": "Sewers",
        "room": "Dark Hall",
        "room_uid": "10",
    }


def test_api_target_get_has_no_room_uid_without_the_mapper(env: Env) -> None:
    """Without the mapper the names are there and room_uid is None."""
    env.send({**START, "targ": "@Ra rat@w", "room": "@RDark Hall@w"})
    target = env.plugin._api_target_get()
    assert target["room_uid"] is None
    assert (target["mob"], target["room"]) == ("a rat", "Dark Hall")


def test_api_target_get_follows_killed_completed_and_failed(env: Env) -> None:
    """The state follows the quest; a failed quest gives an empty dict."""
    mapped(env)
    env.send(START)
    env.send({"action": "killed"})
    assert env.plugin._api_target_get()["state"] == "killed"
    env.send(COMP)
    done = env.plugin._api_target_get()
    assert (done["state"], done["room_uid"]) == ("completed", "10")
    env.send(START)
    env.send({"action": "fail"})
    assert env.plugin._api_target_get() == {}


def test_api_target_get_is_a_copy(env: Env) -> None:
    """Changing the result does not change the next one."""
    mapped(env)
    env.send(START)
    first = env.plugin._api_target_get()
    first["mob"] = "changed"
    first.clear()
    assert env.plugin._api_target_get()["mob"] == "a rat"


def test_view_get_defaults_and_the_available_colour(env: Env) -> None:
    """The available line uses the default colours, or the available_colour given."""
    env.send({"action": "ready"})
    assert "@x000@z001You can quest again!" in view_text(env.plugin._api_view_get())
    given = env.plugin._api_view_get(available_colour="@G")
    assert "@GYou can quest again!" in view_text(given)
    assert "@x000" not in view_text(given)


def test_view_get_available_colour_does_not_touch_the_quest_view(env: Env) -> None:
    """The colour only applies to the available line."""
    env.send(START)
    assert env.plugin._api_view_get() == env.plugin._api_view_get(available_colour="@G")


def test_view_changed_event_is_described_and_raised(env: Env) -> None:
    """The event is added with a description, and an action raises it with no payload."""
    assert VIEW_CHANGED in {name for name, _ in env.fake.events_added}
    assert EVENTS[VIEW_CHANGED]["description"]
    assert EVENTS[VIEW_CHANGED]["arg_descriptions"] == {}
    env.send(START)
    assert env.fake.view_changes == [VIEW_CHANGED]
    assert VIEW_CHANGED not in [name for name, _ in env.fake.raised]


@pytest.mark.parametrize(
    ("steps", "expected"),
    [
        ([], {"status": "none", "nextquest": None}),
        ([START], {"status": "active", "nextquest": None}),
        ([START, {"action": "killed"}], {"status": "killed", "nextquest": None}),
        ([START, {"action": "ready"}], {"status": "available", "nextquest": None}),
        ([START, {**COMP, "wait": 10}], {"status": "waiting", "nextquest": NOW + 600}),
        ([START, {"action": "fail"}], {"status": "waiting", "nextquest": None}),
    ],
)
def test_status_get_reports_each_status(
    env: Env, steps: list[dict[str, Any]], expected: dict[str, Any]
) -> None:
    """The status API gives the status and the time of the next quest."""
    for data in steps:
        env.send(data)
    assert env.plugin._api_status_get() == expected
