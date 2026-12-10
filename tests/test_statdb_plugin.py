"""Tests for the statdb plugin, with a stubbed API and a real database."""

import copy
import datetime
import inspect
import sqlite3
from collections.abc import Awaitable, Callable, Iterable, Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any, cast
from unittest.mock import MagicMock

import pytest
from backup_timer_support import NOW, add_with_core
from statdb_old_db import build_old_database
from statdb_support import make_db

import aardwolf

if TYPE_CHECKING:
    from bastproxy.libs.records import NetworkData
    from bastproxy.plugins.core.timers.plugin._timers import Timer
    from bastproxy.plugins.core.web.libs._http import Response

    from aardwolf.statdb.libs import StatStore, TablePage, TableParams, TableResult
    from aardwolf.statdb.plugin._statdb import StatdbPlugin

PLUGIN_ID = "plugins.aardwolf.statdb"
PREFIX = "ev_plugins.aardwolf."


class FakeApi:
    """A stand-in for the bastproxy API that records what the plugin calls."""

    def __init__(self, directory: Path) -> None:
        self.directory = directory
        self.db_error: Exception | None = None
        self.database_add_kwargs: dict[str, object] = {}
        self.settings_added: list[tuple[str, str, object, object]] = []
        self.setting_values: dict[str, object] = {"backupstart": "0300", "backupinterval": 14400}
        self.validators: dict[str, Callable[..., Any]] = {}
        self.trigger_adds: list[tuple[str, str]] = []
        self.trigger_regs: list[tuple[str, Callable[..., Any]]] = []
        self.trigger_ok = True
        self.timers: list[tuple[str, Callable[..., Any], float, dict[str, object]]] = []
        self.timers_removed: list[str] = []
        self.record: dict[str, Any] = {}
        self.gmcp: dict[str, Any] = {}
        self.args: dict[str, Any] = {}
        self.routes: list[
            tuple[str, str, Callable[..., Any], str, list[dict[str, str]] | None]
        ] = []
        self.route_paths: bool = True
        self.provider_ok = True
        self.provider_titles: dict[str, str | None] = {}
        self.providers: dict[
            str, tuple[Callable[..., Any], list[dict[str, str]] | None, str, str | None]
        ] = {}
        self.provider_changes: list[tuple[str, str]] = []
        self.unlisted: set[str] = set()
        self.mapper_rooms: dict[str, dict[str, Any]] | None = None
        self.mapper_areas: dict[str, dict[str, Any]] = {}
        # the answer of plugin.is.loaded for the mapper plugin
        self.mapper_loaded = False
        # every table.format call: (title, the rows, the columns)
        self.tables: list[tuple[str, list[dict[str, str]], list[dict[str, str]]]] = []

    def __call__(self, name: str) -> Callable[..., Any]:
        """Return the fake for an API name."""
        table: dict[str, Callable[..., Any]] = {
            "plugins.core.settings:setting.add": self._setting_add,
            "plugins.core.settings:setting.get": lambda _plugin, key: self.setting_values[key],
            "plugins.core.sqldb:database.add": self._database_add,
            "plugins.core.triggers:trigger.add": self._trigger_add,
            "plugins.core.triggers:trigger.register": self._trigger_register,
            "plugins.core.timers:timer.add": self._timer_add,
            "plugins.core.timers:timer.remove": self._timer_remove,
            "plugins.core.timers:timer.exists": self._timer_exists,
            "plugins.core.events:event.current.record.get": lambda: self.record,
            "libs.net.protocols:gmcp.value.get": self.gmcp.get,
            "plugins.core.commands:command.current.args.get": lambda: self.args,
            "plugins.core.utils:timelength.format": lambda seconds: f"{int(seconds)}s",
            "plugins.core.utils:number.to.readable": lambda number: f"<{number}>",
            "plugins.core.proxy:line.length.get": lambda: 40,
            "plugins.core.utils:table.format": self._table_format,
            "plugins.core.web:web.route.add": self._route_add,
            "plugins.core.web:web.provider.add": self._provider_add,
            "plugins.core.web:web.provider.changed.raise": self._provider_changed,
            "libs.api:api.exists": self._api_exists,
            "libs.plugins.loader:plugin.is.loaded": lambda plugin_id: (
                self.mapper_loaded and plugin_id == "plugins.client.mapper"
            ),
            "plugins.client.mapper:room.get": lambda uid: (self.mapper_rooms or {}).get(uid),
            "plugins.client.mapper:area.get": lambda uid: self.mapper_areas.get(uid),
        }
        return table[name]

    def _table_format(
        self, title: str, data: Iterable[dict[str, str]], columns: list[dict[str, str]]
    ) -> list[str]:
        """Record a table.format call and return the title as its only line."""
        self.tables.append((title, list(data), columns))
        return [title]

    def _route_add(
        self,
        owner: str,
        subpath: str,
        handler: Callable[..., Any],
        title: str,
        columns: list[dict[str, str]] | None = None,
        *,
        listed: bool = True,
    ) -> str | None:
        self.routes.append((owner, subpath, handler, title, columns))
        if not listed:
            self.unlisted.add(subpath)
        if not self.route_paths:
            return None
        return f"/aardwolf/statdb/{subpath}".rstrip("/")

    def _provider_add(
        self,
        owner: str,
        name: str,
        snapshot: Callable[[], Any],
        columns: list[dict[str, str]] | None = None,
        kind: str = "json",
        event: str | None = None,
        title: str | None = None,
    ) -> str | None:
        """Record a web.provider.add call; return the topic, or None when refused."""
        if not self.provider_ok:
            return None
        self.providers[name] = (snapshot, columns, kind, event)
        self.provider_titles[name] = title
        return f"{owner}.{name}"

    def _provider_changed(self, owner: str, name: str) -> bool:
        """Record a web.provider.changed.raise call."""
        self.provider_changes.append((owner, name))
        return True

    def _api_exists(self, name: str) -> bool:
        return self.mapper_rooms is not None or not name.startswith("plugins.client.mapper:")

    def _setting_add(
        self,
        plugin_id: str,
        name: str,
        default: object,
        stype: object,
        help: str,
        **kwargs: object,
    ) -> None:
        self.settings_added.append((plugin_id, name, default, stype))
        self.setting_values.setdefault(name, default)
        if "validator" in kwargs:
            self.validators[name] = cast("Callable[..., Any]", kwargs["validator"])

    def _database_add(self, owner_id: str, name: str, tables: object, **kwargs: object) -> object:
        if self.db_error is not None:
            raise self.db_error
        self.database_add_kwargs = kwargs
        journal_mode = kwargs.get("journal_mode")
        assert journal_mode is None or isinstance(journal_mode, str)
        return make_db(self.directory, journal_mode=journal_mode)

    def _trigger_add(self, name: str, regex: str) -> SimpleNamespace:
        self.trigger_adds.append((name, regex))
        return SimpleNamespace(success=self.trigger_ok, trigger=SimpleNamespace(trigger_id="tid"))

    def _timer_exists(self, name: str) -> bool:
        return any(timer[0] == name for timer in self.timers)

    def _timer_remove(self, name: str) -> None:
        if not self._timer_exists(name):
            raise AssertionError(f"removed a timer that does not exist: {name}")
        self.timers_removed.append(name)
        self.timers = [timer for timer in self.timers if timer[0] != name]

    def _trigger_register(self, trigger_id: str, func: Callable[..., Any]) -> bool:
        self.trigger_regs.append((trigger_id, func))
        return True

    def _timer_add(
        self, name: str, func: Callable[..., Any], seconds: float, **kwargs: object
    ) -> None:
        self.timers = [timer for timer in self.timers if timer[0] != name]
        self.timers.append((name, func, seconds, kwargs))


class Env:
    """The plugin under test with its fake API."""

    def __init__(self, plugin: "StatdbPlugin", fake: FakeApi) -> None:
        self.plugin = plugin
        self.fake = fake

    @property
    def store(self) -> "StatStore":
        """The plugin's store."""
        assert self.plugin.statdb is not None
        return self.plugin.statdb

    def select(self, sql: str) -> list[dict[str, Any]]:
        """Run a select against the plugin's database."""
        return list(self.store.db.select(sql))


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Env]:
    """Build a StatdbPlugin with a fake API and load it."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("BASTPROXY_HOME", str(home))
    from aardwolf.statdb.plugin import _statdb

    fake = FakeApi(tmp_path / "db")
    plugin = _statdb.StatdbPlugin.__new__(_statdb.StatdbPlugin)
    plugin.plugin_id = PLUGIN_ID
    plugin.api = MagicMock(side_effect=fake)
    plugin._phook_init_plugin()
    plugin._phook_initialize()
    yield Env(plugin, fake)
    if plugin.statdb is not None:
        plugin.statdb.db.close()  # type: ignore[attr-defined]


WHOIS: dict[str, Any] = {
    "name": "Tester",
    "level": 10,
    "totallevels": 10,
    "remorts": 1,
    "classes": [{"remort": 1, "class": "mag"}],
}


def _send(env: Env, method: str, record: dict[str, Any]) -> dict[str, Any]:
    """Call an event callback with a record and return a copy of it from before the call."""
    env.fake.record = record
    before = copy.deepcopy(record)
    getattr(env.plugin, method)()
    return before


def _start(env: Env) -> None:
    """Give the plugin a current stats row."""
    _send(env, "_eventcb_whois", dict(WHOIS))


def test_plugin_is_discovered(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The loader's discovery finds the plugin without errors."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from bastproxy.libs.plugins.imputils import find_packages_and_plugins

    result = find_packages_and_plugins(Path(aardwolf.__file__).resolve().parent, "aardwolf.")
    assert not result.errors
    found = {p["plugin_id"]: p for p in result.plugins}
    assert "aardwolf.statdb" in found
    assert not [d for d in found["aardwolf.statdb"].get("dependencies", []) if "aardwolf" in d]


def test_after_load(env: Env) -> None:
    """Loading adds the settings, opens the database, adds the trigger and the backup timer."""
    from aardwolf.statdb.plugin import _statdb

    assert env.plugin.statdb is not None
    assert env.fake.settings_added == [
        (PLUGIN_ID, "backupstart", "0000", "miltime"),
        (PLUGIN_ID, "backupinterval", "4h", "timelength"),
        (PLUGIN_ID, "mobkillcount", 10, int),
        (PLUGIN_ID, "chartdays", 30, int),
        (PLUGIN_ID, "chartlevels", 50, int),
        (PLUGIN_ID, "chartareas", 20, int),
        (PLUGIN_ID, "timeformat", "%a, %d %b %Y %H:%M:%S", str),
    ]
    assert env.fake.trigger_adds == [("dead", r"^You die\.$")]
    assert env.fake.trigger_regs == [("tid", env.plugin._trigger_dead)]
    assert env.fake.timers_removed == []
    name, func, seconds, kwargs = env.fake.timers[0]
    assert (name, seconds) == (f"{PLUGIN_ID}_backup", 14400)
    assert kwargs == {"time": "0300", "catchup": True}
    assert func == env.plugin._timer_backup
    assert len(_statdb.EVENTS) == 15
    assert env.fake.database_add_kwargs["journal_mode"] == "wal"
    journal = env.plugin.statdb.db.select("PRAGMA journal_mode")
    assert next(iter(journal[0].values())) == "wal"


def test_registered_events(env: Env) -> None:
    """The plugin listens to the 15 source events, GMCP status, disconnect and two settings."""
    from aardwolf.statdb.plugin import _statdb

    names: set[str] = set()
    for _, method in inspect.getmembers(env.plugin, inspect.ismethod):
        for item in getattr(method, "event_registration", []):
            names.add(item["event_name"].format(**env.plugin.__dict__))
    expected = {
        f"{PREFIX}{name}"
        for name in (
            "quest_comp",
            "quest_failed",
            "cp_comp",
            "cp_failed",
            "whois_received",
            "level_gain",
            "level_hero",
            "level_superhero",
            "level_remort",
            "level_tier",
            "mobk_kill",
            "gq_completed",
            "gq_done",
            "gq_won",
            "daily_received",
        )
    }
    assert set(_statdb.EVENTS) == expected
    assert names == expected | {
        f"ev_{PLUGIN_ID}_var_backupstart_modified",
        f"ev_{PLUGIN_ID}_var_backupinterval_modified",
    }


def test_loads_when_the_database_fails(env: Env, tmp_path: Path) -> None:
    """A database that cannot be opened is logged and the commands say it is not available."""
    from bastproxy.plugins.core.commands import CommandResult

    env.fake.db_error = ValueError("cannot upgrade")
    env.plugin._phook_initialize()
    assert env.plugin.statdb is None
    env.fake.db_error = sqlite3.OperationalError("disk")
    env.plugin._phook_initialize()
    assert env.plugin.statdb is None
    for command in (
        "list",
        "comp",
        "quests",
        "levels",
        "cps",
        "gqs",
        "mobs",
        "mobkills",
    ):
        env.fake.args = {"milestone1": "", "milestone2": "", "count": 0, "number": 0}
        result = getattr(env.plugin, f"_command_{command}")()
        assert result == CommandResult(True, ["The stats database is not available"])
    for method in ("_eventcb_quest", "_eventcb_hero", "_eventcb_remort"):
        env.fake.record = {"failed": 0}
        getattr(env.plugin, method)()
    env.plugin._trigger_dead()
    env.plugin._timer_backup()


def test_trigger_failure_is_logged(env: Env) -> None:
    """A trigger that cannot be added does not stop the plugin from loading."""
    env.fake.trigger_ok = False
    env.plugin._phook_initialize()
    assert env.plugin.statdb is not None


def test_whois_event(env: Env) -> None:
    """The first whois adds current and start; the next updates current."""
    before = _send(env, "_eventcb_whois", dict(WHOIS))
    assert env.fake.record == before
    assert [r["milestone"] for r in env.select("SELECT milestone FROM stats")] == [
        "current",
        "start",
    ]
    _send(env, "_eventcb_whois", {**WHOIS, "totallevels": 12})
    assert env.select("SELECT totallevels FROM stats WHERE milestone = 'current'") == [
        {"totallevels": 12}
    ]
    assert env.plugin.statdb is not None
    assert env.plugin.statdb.get_classes() == ["mage"]


@pytest.fixture
def sent(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Collect the messages the plugin sends directly to the client."""
    from aardwolf.statdb.plugin import _statdb

    lines: list[str] = []

    class FakeSend:
        def __init__(self, data: "NetworkData") -> None:
            lines.extend(str(line.original_line) for line in data)

        def __call__(self) -> None:
            return None

    monkeypatch.setattr(_statdb, "SendDataDirectlyToClient", FakeSend)
    return lines


def test_whois_for_another_character_warns_and_saves(
    env: Env, sent: list[str], caplog: pytest.LogCaptureFixture
) -> None:
    """A whois for a different character warns in the log and the client, and still saves."""
    _send(env, "_eventcb_whois", dict(WHOIS))
    with caplog.at_level("WARNING"):
        _send(env, "_eventcb_whois", {**WHOIS, "name": "Other", "totallevels": 12})
    assert len(sent) == 1
    assert "holds Tester" in sent[0]
    assert "Other" in sent[0]
    assert any("holds Tester" in r.getMessage() for r in caplog.records)
    assert env.store.stored_name() == "Other"


@pytest.mark.parametrize("name", ["Tester", "tester", " TESTER "])
def test_whois_for_the_same_character_does_not_warn(
    env: Env, sent: list[str], caplog: pytest.LogCaptureFixture, name: str
) -> None:
    """The first whois and a whois for the same name, in any case, do not warn."""
    with caplog.at_level("WARNING"):
        _send(env, "_eventcb_whois", dict(WHOIS))
        _send(env, "_eventcb_whois", {**WHOIS, "name": name})
    assert sent == []
    assert not caplog.records


def test_quest_event(env: Env) -> None:
    """A completed and a failed quest write their rows and counters."""
    _start(env)
    _send(env, "_eventcb_quest", {"totqp": 30, "tp": 1, "failed": 0, "mobname": "a rat"})
    before = _send(env, "_eventcb_quest", {"failed": 1})
    assert env.fake.record == before
    assert len(env.select("SELECT * FROM quests")) == 2
    row = env.select("SELECT * FROM stats WHERE milestone = 'current'")[0]
    assert (row["questscomplete"], row["questsfailed"], row["qpearned"]) == (1, 1, 30)
    assert row["totaltrivia"] == 1


def test_campaign_event(env: Env) -> None:
    """A campaign writes its row and its mobs, and leaves the event data as it was."""
    _start(env)
    mobs = [{"name": "a goblin", "location": "Forest"}]
    before = _send(env, "_eventcb_cp", {"qp": 10, "tp": 0, "failed": 0, "mobs": mobs})
    assert env.fake.record == before
    assert env.select("SELECT cp_id, name FROM cpmobs") == [{"cp_id": 1, "name": "a goblin"}]
    assert env.select("SELECT campaignsdone FROM stats WHERE milestone = 'current'") == [
        {"campaignsdone": 1}
    ]


def test_gquest_events(env: Env) -> None:
    """A global quest counts a win only when it was won."""
    _start(env)
    mobs = [{"num": 2, "name": "a troll", "location": "Cave"}]
    _send(env, "_eventcb_gq", {"qp": 5, "qpmobs": 5, "won": 1, "mobs": mobs})
    _send(env, "_eventcb_gq", {"qp": 0, "qpmobs": 1, "won": 0, "mobs": []})
    row = env.select("SELECT gquestswon, qpearned FROM stats WHERE milestone = 'current'")[0]
    assert (row["gquestswon"], row["qpearned"]) == (1, 11)
    assert env.select("SELECT gq_id FROM gqmobs") == [{"gq_id": 1}]


def test_level_and_mobkill_events(env: Env) -> None:
    """A level adds a milestone and a kill adds to the kill count."""
    _start(env)
    _send(env, "_eventcb_level_gain", {"type": "level", "totallevels": 11, "starttime": 5})
    _send(env, "_eventcb_mobkill", {"name": "a rat", "tp": 1})
    assert env.store.get_milestone("11") is not None
    assert env.store.get_stat("monsterskilled") == 1
    assert env.store.get_stat("totallevels") == 11


def test_hero_event(env: Env) -> None:
    """A hero, superhero or tier event adds a milestone named from the GMCP total level."""
    _start(env)
    env.fake.gmcp = {"char.status.level": 3, "char.base.remorts": 1, "char.base.tier": 1}
    _send(env, "_eventcb_hero", {})
    assert env.store.get_milestone("t1r1l3") is not None
    _send(env, "_eventcb_hero", {})
    assert len(env.select("SELECT * FROM stats WHERE milestone = 't1r1l3'")) == 1


def test_remort_event(env: Env) -> None:
    """A remort sets the stats from GMCP and adds a milestone."""
    _start(env)
    env.fake.gmcp = {"char.status.level": 1, "char.base.remorts": 2, "char.base.tier": 0}
    _send(env, "_eventcb_remort", {})
    row = env.select("SELECT * FROM stats WHERE milestone = 'current'")[0]
    assert (row["remorts"], row["tiers"], row["totallevels"], row["level"]) == (2, 0, 202, 1)
    assert env.store.get_milestone("t0r2l1") is not None


def test_dead_trigger(env: Env) -> None:
    """A death adds one to timeskilled."""
    _start(env)
    env.plugin._trigger_dead()
    env.plugin._trigger_dead()
    assert env.store.get_stat("timeskilled") == 2


def test_save_failure_is_logged(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    """A database error while saving an event does not reach the event system."""
    _start(env)

    def broken(info: dict[str, Any]) -> int:
        raise sqlite3.OperationalError("locked")

    monkeypatch.setattr(env.store, "save_quest", broken)
    _send(env, "_eventcb_quest", {"failed": 0})


def _archives(env: Env) -> list[Path]:
    return list((env.fake.directory / "archive").glob("stats_*.sqlite.zip"))


def _core_add(
    env: Env,
    monkeypatch: pytest.MonkeyPatch,
    now: datetime.datetime,
    stored: datetime.datetime | None,
) -> "Timer":
    """Run the one recorded backup timer through the core's Timer at a made-up time."""
    assert len(env.fake.timers) == 1
    return add_with_core(monkeypatch, env.fake.timers[0], now=now, stored=stored)


def test_backup_timer_is_one_anchored_catchup_timer(env: Env) -> None:
    """Scheduling adds one `_backup` timer anchored at backupstart, with catch-up."""
    assert env.fake.timers_removed == []
    assert len(env.fake.timers) == 1
    name, func, seconds, kwargs = env.fake.timers[0]
    assert (name, seconds) == (f"{PLUGIN_ID}_backup", 14400)
    assert kwargs == {"time": "0300", "catchup": True}
    assert func == env.plugin._timer_backup


def test_backup_timer_arguments_pass_the_core_validator(env: Env) -> None:
    """The arguments given to timer.add are valid for the core."""
    from bastproxy.plugins.core.timers.plugin._timers import _schedule_error

    _name, _func, seconds, kwargs = env.fake.timers[0]
    assert _schedule_error(seconds, kwargs) is None


def test_restart_mid_day_schedules_the_next_slot(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    """A restart between slots waits for the next slot and makes no backup now."""
    timer = _core_add(env, monkeypatch, NOW, None)
    assert timer.next_fire_datetime == datetime.datetime(2030, 1, 15, 19, 0, tzinfo=datetime.UTC)
    assert timer.next_fire_datetime > NOW


def test_downtime_over_slots_gives_one_catchup_backup(
    env: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Slots missed while down give one backup, made by the timer's callback."""
    stored = datetime.datetime(2030, 1, 15, 9, 0, tzinfo=datetime.UTC)
    timer = _core_add(env, monkeypatch, NOW, stored)
    assert timer.next_fire_datetime <= NOW
    assert _archives(env) == []
    timer.func()
    assert len(_archives(env)) == 1


def test_no_catchup_when_no_slot_was_missed(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    """A restart soon after the last slot's fire gives no catch-up."""
    stored = datetime.datetime(2030, 1, 15, 15, 10, tzinfo=datetime.UTC)
    timer = _core_add(env, monkeypatch, NOW, stored)
    assert timer.next_fire_datetime == datetime.datetime(2030, 1, 15, 19, 0, tzinfo=datetime.UTC)
    assert _archives(env) == []


@pytest.mark.parametrize("interval", [0, -5, "4h", None, True])
def test_unusable_interval_means_one_backup_a_day(env: Env, interval: object) -> None:
    """An interval of 0, below 1 or not an int becomes 86400 seconds."""
    env.fake.setting_values["backupinterval"] = interval
    env.plugin._schedule_backup()
    assert len(env.fake.timers) == 1
    assert env.fake.timers[0][2] == 86400
    assert env.fake.timers[0][3] == {"time": "0300", "catchup": True}


def test_interval_of_a_day_or_more_fires_once_a_day(
    env: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With an interval over 24 hours the next slot is the next day's backupstart."""
    env.fake.setting_values["backupinterval"] = 172800
    env.plugin._schedule_backup()
    timer = _core_add(env, monkeypatch, NOW, None)
    assert timer.next_fire_datetime == datetime.datetime(2030, 1, 16, 3, 0, tzinfo=datetime.UTC)


def test_setting_change_replaces_the_backup_timer(env: Env) -> None:
    """A backup setting change leaves one `_backup` timer with the new time and seconds."""
    env.fake.setting_values["backupstart"] = "1200"
    env.fake.setting_values["backupinterval"] = 7200
    env.plugin._eventcb_backup_setting_modified()
    assert [timer[0] for timer in env.fake.timers] == [f"{PLUGIN_ID}_backup"]
    assert env.fake.timers[0][2] == 7200
    assert env.fake.timers[0][3] == {"time": "1200", "catchup": True}


def test_backup_timer_callback_backs_up(env: Env) -> None:
    """The timer's callback writes one archive."""
    env.plugin._timer_backup()
    assert len(_archives(env)) == 1


def test_backup_timer_callback_without_a_database_is_quiet(env: Env) -> None:
    """With no database the callback returns and writes nothing."""
    assert env.plugin.statdb is not None
    env.plugin.statdb.db.close()  # type: ignore[attr-defined]
    env.plugin.statdb = None
    env.plugin._timer_backup()
    assert _archives(env) == []


def _fill_from_old(env: Env, tmp_path: Path) -> None:
    """Replace the plugin's empty database with a copy of a made-up old one."""
    from statdb_support import make_db

    from aardwolf.statdb.libs import StatStore

    assert env.plugin.statdb is not None
    env.plugin.statdb.db.close()  # type: ignore[attr-defined]
    directory = tmp_path / "old"
    directory.mkdir()
    build_old_database(directory / "stats.sqlite")
    env.plugin.statdb = StatStore(make_db(directory))


def _run(env: Env, command: str, **args: object) -> list[str]:
    """Run a command and return its lines, checking it succeeded."""
    from bastproxy.plugins.core.commands import CommandResult

    defaults = {
        "milestone1": "",
        "milestone2": "",
        "name": "",
        "count": 0,
        "number": 0,
        "exact": False,
        "details": False,
    }
    env.fake.args = {**defaults, **args}
    result = getattr(env.plugin, f"_command_{command}")()
    assert isinstance(result, CommandResult)
    assert result.success is True
    assert isinstance(result.message, list)
    return result.message


def test_commands_on_an_empty_database(env: Env) -> None:
    """With no stats the commands say so; list says there are no milestones."""
    assert _run(env, "list") == ["No milestones"]
    assert _run(env, "comp") == [
        "milestone start does not exist",
        "milestone current does not exist",
    ]
    for command in ("quests", "levels", "cps", "gqs", "mobs"):
        assert _run(env, command) == ["No stats available"]


def test_commands_with_an_old_database(env: Env, tmp_path: Path) -> None:
    """Each command shows rows from a database written by the old plugin."""
    _fill_from_old(env, tmp_path)
    assert _run(env, "list")[0] == "Levels between 3 and 5"
    _run(env, "comp", milestone1="3")
    assert [c["name"] for c in env.fake.tables[-1][2][:3]] == ["Milestone", "3", "current"]
    _run(env, "quests", count=2)
    assert env.fake.tables[-1][1][-1]["id"] == "1"
    _run(env, "quests", number=1)
    assert env.fake.tables[-2][1][0]["id"] == "1"
    _run(env, "levels", count=1)
    assert env.fake.tables[-1][1][-1]["id"] == "3"
    env.fake.gmcp = {"char.base.perlevel": 600}
    assert _run(env, "levels", number=3)[1].split() == ["3", "lev", "5", "re0t0r1l5"]
    _run(env, "cps", count=1)
    assert env.fake.tables[-1][1][-1]["time"] == "Failed"
    _run(env, "cps", number=1)
    assert "an orc" in [mob["name"] for mob in env.fake.tables[-1][1]]
    _run(env, "gqs", count=1)
    assert env.fake.tables[-1][1][-1]["id"] == "2"
    _run(env, "gqs", number=1)
    assert env.fake.tables[-1][1][-1]["num"] == "3"
    _run(env, "mobs", count=1)
    assert env.fake.tables[-1][1][-1]["mob"] == "a bat"
    _run(env, "mobkills", count=10)
    assert len(env.fake.tables[-1][1]) == 3
    _run(env, "mobkills", count=1)
    assert len(env.fake.tables[-1][1]) == 1
    assert "a bat" in env.fake.tables[-1][1][-1]["name"]


def test_mobkills_on_an_empty_database(env: Env) -> None:
    """With no kills the command says so."""
    assert _run(env, "mobkills", count=10) == ["No kills recorded"]


@pytest.mark.parametrize(
    ("command", "text"),
    [
        ("quests", "No such quest: 77"),
        ("levels", "No such level: 77"),
        ("cps", "No such campaign: 77"),
        ("gqs", "No such global quest: 77"),
    ],
)
def test_unknown_number_reports_instead_of_failing(
    env: Env, tmp_path: Path, command: str, text: str
) -> None:
    """A number that is not in the table reports that it is missing."""
    _fill_from_old(env, tmp_path)
    assert _run(env, command, number=77) == [text]


def test_command_arguments_are_declared(env: Env) -> None:
    """The count and number arguments are whole numbers, with count optional."""
    for command in ("quests", "levels", "cps", "gqs"):
        data = getattr(env.plugin, f"_command_{command}").command_data
        names = [item["args"] for item in data.arguments]
        assert names == [("count",), ("-n", "--number")]
        assert all(item["kwargs"]["type"] is int for item in data.arguments)
    assert env.plugin._command_mobs.command_data.arguments[0]["kwargs"]["nargs"] == "?"
    assert env.plugin._command_list.command_data.command["kwargs"]["group"] == "Milestones"
    assert env.plugin._command_quests.command_data.command["kwargs"]["group"] == "Stats"


def test_mobkills_argument_is_declared(env: Env) -> None:
    """The count is an optional whole number; with none the mobkillcount setting applies."""
    data = env.plugin._command_mobkills.command_data
    assert [item["args"] for item in data.arguments] == [
        ("name",),
        ("-e", "--exact"),
        ("-d", "--details"),
        ("-c", "--count"),
    ]
    assert data.arguments[0]["kwargs"]["nargs"] == "?"
    assert data.arguments[0]["kwargs"]["default"] == ""
    assert data.arguments[1]["kwargs"]["action"] == "store_true"
    assert data.arguments[1]["kwargs"]["default"] is False
    assert data.arguments[2]["kwargs"]["action"] == "store_true"
    assert data.arguments[2]["kwargs"]["default"] is False
    assert data.arguments[3]["kwargs"]["type"] is int
    assert data.arguments[3]["kwargs"]["default"] is None
    assert data.command["kwargs"]["group"] == "Stats"


def test_mobkills_name_filters_the_list(env: Env) -> None:
    """A name lists only the kills matching it, ignoring case and outer spaces."""
    for name in ("a Rat", "a bat", "a ratty cat"):
        env.store.save_mobkill({"name": name, "totalxp": 1, "time": 100})
    _run(env, "mobkills", count=10, name="  RAT ")
    assert [row["name"] for row in env.fake.tables[-1][1]] == ["a ratty cat", "a Rat"]
    assert env.fake.tables[-1][0] == 'Recent mob kills matching "RAT"'
    _run(env, "mobkills", count=10)
    assert len(env.fake.tables[-1][1]) == 3
    assert env.fake.tables[-1][0] == "Recent mob kills"
    assert _run(env, "mobkills", count=10, name="dragon") == ["No kills of dragon"]


def test_mobkills_exact_flag_matches_the_whole_name(env: Env) -> None:
    """The exact flag reaches the report; without a name it is ignored."""
    for name in ("A Cat", "a cat lord", "a bat"):
        env.store.save_mobkill({"name": name, "totalxp": 1, "time": 100})
    _run(env, "mobkills", count=10, name="a cat", exact=True)
    assert [row["name"] for row in env.fake.tables[-1][1]] == ["A Cat"]
    assert env.fake.tables[-1][0] == 'Recent mob kills named "a cat"'
    _run(env, "mobkills", count=10, name="a cat")
    assert len(env.fake.tables[-1][1]) == 2
    assert _run(env, "mobkills", count=10, name="cat", exact=True) == ["No kills named cat"]
    _run(env, "mobkills", count=10, exact=True)
    assert len(env.fake.tables[-1][1]) == 3
    assert env.fake.tables[-1][0] == "Recent mob kills"


def test_mobkills_links_follow_the_mapper_being_loaded(env: Env) -> None:
    """The mapper plugin's presence adds the Go column; without it the columns are as before."""
    env.store.save_mobkill({"name": "a rat", "totalxp": 1, "time": 100, "room_id": 5})
    _run(env, "mobkills", count=10, details=True)
    assert [column["key"] for column in env.fake.tables[-1][2]][-1] == "flags"
    assert "go" not in env.fake.tables[-1][1][0]
    env.fake.mapper_loaded = True
    _run(env, "mobkills", count=10, name="rat")
    assert [column["key"] for column in env.fake.tables[-1][2]][-1] == "go"
    assert env.fake.tables[-1][1][0]["go"] == "(w) (g)"


def test_mobkills_count_defaults_to_the_setting(env: Env) -> None:
    """With no -c the mobkillcount setting says how many kills are listed; -c wins."""
    for number in range(1, 6):
        env.store.save_mobkill({"name": f"mob {number}", "totalxp": 1, "time": number * 100})
    assert env.fake.setting_values["mobkillcount"] == 10
    env.fake.setting_values["mobkillcount"] = 2
    _run(env, "mobkills", count=None)
    assert len(env.fake.tables[-1][1]) == 2
    _run(env, "mobkills", count=3)
    assert len(env.fake.tables[-1][1]) == 3


def test_new_settings_refuse_bad_values(env: Env) -> None:
    """Counts must be whole numbers in range and the time format a usable pattern."""
    for name in ("mobkillcount", "chartdays", "chartlevels", "chartareas"):
        assert env.fake.validators[name](0) is not None
        assert env.fake.validators[name](5) is None
        assert env.fake.validators[name]("5") is not None
    assert env.fake.validators["timeformat"]("%H:%M") is None
    assert env.fake.validators["timeformat"]("no directive") is not None


def test_formatters_table_goes_through_the_core_table_format(env: Env) -> None:
    """The table helper of the formatters calls plugins.core.utils:table.format."""
    cols = [{"name": "A", "key": "a"}]
    assert env.plugin._formatters().table("T", [{"a": "1"}], cols) == ["T"]
    assert env.fake.tables[-1] == ("T", [{"a": "1"}], cols)


def test_timeformat_setting_reaches_the_report_formatters(env: Env) -> None:
    """The formatters carry the timeformat setting, read each time."""
    assert env.plugin._formatters().time_format == "%a, %d %b %Y %H:%M:%S"
    env.fake.setting_values["timeformat"] = "%Y"
    assert env.plugin._formatters().time_format == "%Y"


# web pages

TABLE_ROUTES = {
    "milestones",
    "quests",
    "levels",
    "cps",
    "cpmobs",
    "gqs",
    "gqmobs",
    "blessings",
    "blessingitems",
    "mobs",
}
CHART_ROUTES = {"chart/qp-per-day", "chart/gold-per-day", "chart/level-time", "chart/area-kills"}


def _web_routes(env: Env) -> dict[str, tuple[Callable[..., Any], str, list[dict[str, str]] | None]]:
    """Return the routes the plugin registered, by subpath."""
    return {
        subpath: (handler, title, columns)
        for _owner, subpath, handler, title, columns in env.fake.routes
    }


async def _wait(value: Awaitable[object]) -> object:
    """Await a handler's result."""
    return await value


def _call(env: Env, subpath: str, query: dict[str, str] | None = None) -> dict[str, Any]:
    """Run a route handler the way the web plugin does, with a validated table query."""
    import asyncio

    from bastproxy.plugins.core.web.libs._table import make_columns, parse_table_query

    handler, _title, columns = _web_routes(env)[subpath]
    params = query or {}
    table = parse_table_query(params, make_columns(columns)) if columns is not None else None
    result = handler(SimpleNamespace(query=params, table=table))
    if inspect.isawaitable(result):
        result = asyncio.run(_wait(result))
    assert isinstance(result, dict)
    return result


def _fill_web_data(env: Env) -> None:
    """Give the plugin's database a few made-up rows."""
    _start(env)
    env.store.save_quest(
        {"starttime": 100, "finishtime": 160, "mobname": "a rat", "qp": 20, "totqp": 25,
         "gold": 300, "level": 5}
    )  # fmt: skip
    env.store.save_cp(
        {"starttime": 10, "finishtime": 70, "qp": 30, "level": 4, "mobs": [{"name": "an orc"}]}
    )
    env.store.save_gq({"starttime": 5, "finishtime": 65, "qp": 40, "level": 5, "won": 1})
    env.store.save_level({"type": "level", "level": 5, "totallevels": 5, "starttime": 1000})
    env.store.save_level({"type": "level", "level": 6, "totallevels": 6, "starttime": 1600})
    env.store.save_mobkill({"name": "a bat", "totalxp": 4, "time": 2600, "level": 5, "room_id": 7})
    env.store.save_mobkill({"name": "a cat", "totalxp": 5, "time": 2700, "level": 5, "room_id": 8})


def test_web_routes_are_registered_under_the_plugin(env: Env) -> None:
    """Sixteen routes are added by the plugin itself; tables declare their columns."""
    routes = _web_routes(env)
    assert len(env.fake.routes) == 16
    assert {owner for owner, *_rest in env.fake.routes} == {PLUGIN_ID}
    assert set(routes) == {"", "comp", *TABLE_ROUTES, *CHART_ROUTES}
    for subpath, (_handler, _title, columns) in routes.items():
        assert (columns is not None) == (subpath in TABLE_ROUTES)
    assert [column["name"] for column in routes["mobs"][2] or []][:3] == ["time", "lvl", "mob"]
    assert env.fake.unlisted == {"comp"}


def test_web_routes_follow_the_unload_contract(env: Env) -> None:
    """The real route table accepts every route under /aardwolf/statdb and removes them."""
    from bastproxy.plugins.core.web.libs._store import RouteTable

    table = RouteTable()
    for owner, subpath, handler, title, columns in env.fake.routes:
        path = table.add(
            owner, subpath, handler, title, columns, listed=subpath not in env.fake.unlisted
        )
        assert path == f"/aardwolf/statdb/{subpath}".rstrip("/")
        assert table.match(path) is not None
    assert table.count() == 16
    assert table.remove(PLUGIN_ID) == 16
    assert table.count() == 0


def test_web_index_lists_the_pages_as_text(env: Env) -> None:
    """The index page holds one text line per page the web plugin accepted."""
    result = _call(env, "")
    assert result["kind"] == "html"
    assert len(result["lines"]) == 15
    assert "Quests: /aardwolf/statdb/quests" in result["lines"]
    env.fake.routes.clear()
    env.fake.route_paths = False
    env.plugin._add_web_routes()
    assert _call(env, "")["lines"] == []


def test_table_handler_returns_a_page_with_the_summary(env: Env) -> None:
    """A table route returns its rows, the total and the text report's summary."""
    _fill_web_data(env)
    result = _call(env, "quests")
    assert result["kind"] == "table"
    assert result["total"] == 1
    assert result["rows"][0][1] == 20
    assert result["rows"][0][0] == {"text": "1", "href": "/aardwolf/statdb/quests?f_id=1"}
    assert any(line.startswith("@GDatabase Stats") for line in result["lines"])
    paged = _call(env, "mobs", {"count": "1", "page": "2"})
    assert paged["total"] == 2
    assert [row[2] for row in paged["rows"]] == ["a bat"]
    filtered = _call(env, "mobs", {"f_mob": "cat"})
    assert filtered["total"] == 1
    assert _call(env, "cpmobs", {"f_cp_id": "1"})["rows"] == [[1, "an orc", "Unknown"]]
    assert _call(env, "milestones")["lines"]


def test_table_handler_says_when_there_is_nothing_to_show(env: Env) -> None:
    """A report without data returns the text command's message as a page."""
    assert _call(env, "quests") == {
        "kind": "html",
        "title": "Quests",
        "lines": ["No stats available"],
    }
    _start(env)
    assert _call(env, "cps")["lines"] == ["No campaign stats available"]


def test_comp_handler_statuses(env: Env) -> None:
    """The comp page is 400 without both names, 404 for an unknown one, else the comparison."""
    _fill_web_data(env)
    for query in ({}, {"first": "start"}, {"first": "", "second": "current"}):
        result = _call(env, "comp", query)
        assert result == {
            "kind": "error",
            "status": 400,
            "message": "first and second milestone names are required",
        }
    missing = _call(env, "comp", {"first": "nope' OR 1=1 --", "second": "current"})
    assert missing == {
        "kind": "error",
        "status": 404,
        "message": "milestone nope' OR 1=1 -- does not exist",
    }
    both = _call(env, "comp", {"first": "nope", "second": "nada"})
    assert both["status"] == 404
    assert both["message"] == "milestone nope does not exist; milestone nada does not exist"
    result = _call(env, "comp", {"first": "start", "second": "current"})
    assert result["kind"] == "html"
    assert [c["name"] for c in env.fake.tables[-1][2][:3]] == ["Milestone", "start", "current"]


def test_table_handler_links_cells(env: Env) -> None:
    """The listed cells are link cells; a mob kill's room links to the core mapper."""
    _fill_web_data(env)

    def link(path: str, key: str, value: int) -> dict[str, str]:
        return {"text": str(value), "href": f"{path}?{key}={value}"}

    base = "/aardwolf/statdb"
    assert _call(env, "quests")["rows"][0][0] == link(f"{base}/quests", "f_id", 1)
    assert _call(env, "levels")["rows"][0][0] == link(f"{base}/levels", "f_id", 2)
    assert _call(env, "cps")["rows"][0][0] == link(f"{base}/cpmobs", "f_cp_id", 1)
    assert _call(env, "gqs")["rows"][0][0] == link(f"{base}/gqmobs", "f_gq_id", 1)
    cells = [cell for row in _call(env, "mobs")["rows"] for cell in row if isinstance(cell, dict)]
    assert cells == [
        link("/client/mapper/room", "uid", 8),
        link("/client/mapper/room", "uid", 7),
    ]


def test_linked_columns_still_sort_filter_and_page(env: Env) -> None:
    """Sorting, filtering and paging work on the linked columns."""
    _fill_web_data(env)
    link = {"text": "8", "href": "/client/mapper/room?uid=8"}
    desc = _call(env, "mobs", {"sort": "room", "dir": "desc"})
    assert desc["total"] == 2
    assert link in desc["rows"][0]
    filtered = _call(env, "mobs", {"f_room": "7"})
    assert filtered["total"] == 1
    assert {"text": "7", "href": "/client/mapper/room?uid=7"} in filtered["rows"][0]
    paged = _call(env, "cps", {"f_id": "1", "count": "1"})
    assert paged["total"] == 1
    assert paged["rows"][0][0] == {"text": "1", "href": "/aardwolf/statdb/cpmobs?f_cp_id=1"}


MOB_COLUMNS = ["time", "lvl", "mob", "txp", "xp", "rxp", "oxp", "tp", "flags", "gold", "room"]


def _fill_mob_rows(env: Env) -> None:
    """Give the plugin's database three made-up kills with distinct values."""
    _start(env)
    env.store.save_mobkill(
        {"name": "a bat", "xp": 3, "totalxp": 4, "time": 2600, "level": 5, "room_id": 0, "gold": 9}
    )
    env.store.save_mobkill(
        {"name": "a cat", "xp": 4, "totalxp": 5, "time": 2700, "level": 6, "room_id": -1}
    )
    env.store.save_mobkill(
        {
            "name": "a dog", "xp": 6, "totalxp": 12, "rarexp": 2, "bonusxp": 1, "blessingxp": 1,
            "tp": 1, "time": 2800, "level": 7, "room_id": 42, "gold": 30, "banishment": 1,
            "vorpal": 1, "assassinate": 1, "slit": 1, "deathblow": 1, "disintegrate": 1,
        }
    )  # fmt: skip


def test_mobs_page_has_every_column_newest_first(env: Env) -> None:
    """One mobs page has all eleven columns in order, newest kill first, and the summary."""
    _fill_mob_rows(env)
    routes = _web_routes(env)
    assert [column["name"] for column in routes["mobs"][2] or []] == MOB_COLUMNS
    result = _call(env, "mobs")
    assert result["total"] == 3
    assert [row[2] for row in result["rows"]] == ["a dog", "a cat", "a bat"]
    assert all(len(row) == len(MOB_COLUMNS) for row in result["rows"])
    assert result["rows"][0][3:6] == [12, 6, 2]
    assert result["rows"][0][6] == "DE"
    assert result["rows"][0][7] == 1
    assert result["rows"][0][9] == 30
    assert result["lines"]


def test_mobs_page_room_blank_for_0_and_minus_1_and_linked_otherwise(env: Env) -> None:
    """Rooms 0 and -1 show blank; a known room is a mapper link."""
    _fill_mob_rows(env)
    rooms = {row[2]: row[10] for row in _call(env, "mobs")["rows"]}
    assert rooms["a bat"] is None
    assert rooms["a cat"] is None
    assert rooms["a dog"] == {"text": "42", "href": "/client/mapper/room?uid=42"}


def test_mobs_page_flags_show_every_special_letter(env: Env) -> None:
    """A kill with every special set shows every letter; one with none shows none."""
    from aardwolf.statdb.libs._report import SPECIAL_FLAGS

    _fill_mob_rows(env)
    flags = {row[2]: row[8] for row in _call(env, "mobs")["rows"]}
    assert flags["a dog"] == "".join(letter for _column, letter in SPECIAL_FLAGS)
    assert len(flags["a dog"]) == 6
    assert not flags["a bat"]


def test_mobs_page_sorts_and_filters_on_every_column(env: Env) -> None:
    """Each column sorts both ways and filters on a value taken from a row."""
    _fill_mob_rows(env)
    first = _call(env, "mobs")["rows"][0]
    for index, name in enumerate(MOB_COLUMNS):
        for direction in ("asc", "desc"):
            sorted_page = _call(env, "mobs", {"sort": name, "dir": direction})
            assert sorted_page["kind"] == "table"
            assert sorted_page["total"] == 3
        value = first[index]
        if isinstance(value, dict):
            value = value["text"]
        if value in (None, ""):
            continue
        filtered = _call(env, "mobs", {f"f_{name}": str(value)})
        assert filtered["kind"] == "table"
        assert 1 <= filtered["total"] <= 3
        assert any(row[2] == "a dog" for row in filtered["rows"])


def test_mobkills_web_route_is_not_registered(env: Env) -> None:
    """The old mobkills page is gone; the mobs page replaces it."""
    routes = _web_routes(env)
    assert "mobkills" not in routes
    assert "mobs" in routes


def test_links_fall_back_to_plain_values_when_a_route_is_refused(env: Env) -> None:
    """A refused route gives plain cells; the mapper room path is a constant."""
    _fill_web_data(env)
    env.fake.routes.clear()
    env.fake.route_paths = False
    env.plugin._add_web_routes()
    assert _call(env, "quests")["rows"][0][0] == 1
    assert _call(env, "cps")["rows"][0][0] == 1
    cells = [cell for row in _call(env, "mobs")["rows"] for cell in row]
    assert {"text": "7", "href": "/client/mapper/room?uid=7"} in cells


def test_core_index_omits_comp(env: Env) -> None:
    """The route table lists the tables and leaves the comp page out of the core index."""
    from bastproxy.plugins.core.web.libs._store import RouteTable

    table = RouteTable()
    for owner, subpath, handler, title, columns in env.fake.routes:
        table.add(owner, subpath, handler, title, columns, listed=subpath not in env.fake.unlisted)
    comp = table.match("/aardwolf/statdb/comp")
    quests = table.match("/aardwolf/statdb/quests")
    assert comp is not None
    assert quests is not None
    assert comp.listed is False
    assert quests.listed is True


def test_chart_handlers_return_svg(env: Env) -> None:
    """Each day and level chart returns an SVG document with its title."""
    _fill_web_data(env)
    for subpath in ("chart/qp-per-day", "chart/gold-per-day", "chart/level-time"):
        result = _call(env, subpath)
        assert result["kind"] == "svg"
        assert result["svg"].startswith("<svg")
        assert "No data" not in result["svg"]
    assert "Quest points per day" in _call(env, "chart/qp-per-day")["svg"]


def test_chart_settings_set_the_bars_and_the_titles(env: Env) -> None:
    """The chart settings are read for each request: bars and the SVG title follow them."""
    _fill_web_data(env)
    env.fake.setting_values["chartdays"] = 7
    env.fake.setting_values["chartlevels"] = 9
    env.fake.setting_values["chartareas"] = 3
    assert "newest 7 days" in _call(env, "chart/qp-per-day")["svg"]
    assert "newest 7 days" in _call(env, "chart/gold-per-day")["svg"]
    assert "last 9 levels" in _call(env, "chart/level-time")["svg"]
    assert "top 3" in _call(env, "chart/area-kills")["svg"]
    titles = {subpath: title for _, subpath, _, title, _ in env.fake.routes}
    assert titles["chart/qp-per-day"] == "Quest points per day"
    assert titles["chart/area-kills"] == "Kills per area"


def test_area_chart_without_the_mapper_counts_unknown(env: Env) -> None:
    """With no mapper every kill is in the Unknown area."""
    _fill_web_data(env)
    assert env.fake.mapper_rooms is None
    svg = _call(env, "chart/area-kills")["svg"]
    assert "Unknown: 2 kills" in svg


def test_area_chart_maps_rooms_to_areas(env: Env) -> None:
    """With the mapper, kills are added per area name; a missing area uses its uid."""
    _fill_web_data(env)
    env.fake.mapper_rooms = {"7": {"area": "cave"}, "8": {"area": "pit"}}
    env.fake.mapper_areas = {"cave": {"name": "The Cave"}}
    svg = _call(env, "chart/area-kills")["svg"]
    assert "The Cave: 1 kills" in svg
    assert "pit: 1 kills" in svg
    assert "Unknown" not in svg


def test_area_chart_yields_between_lookups(env: Env) -> None:
    """Looking up many rooms still maps every room."""
    _start(env)
    for room in range(1, 121):
        env.store.save_mobkill({"name": "x", "room_id": room, "time": 1})
    env.fake.mapper_rooms = {str(room): {"area": "all"} for room in range(1, 121)}
    env.fake.mapper_areas = {"all": {"name": "Everywhere"}}
    assert "Everywhere: 120 kills" in _call(env, "chart/area-kills")["svg"]


def test_pages_say_so_when_there_is_no_database(env: Env) -> None:
    """Without a database every page says it is not available."""
    env.plugin.statdb = None
    for subpath in TABLE_ROUTES:
        assert _call(env, subpath)["lines"] == ["The stats database is not available"]
    both = {"first": "start", "second": "current"}
    assert _call(env, "comp", both)["lines"] == ["The stats database is not available"]
    for subpath in CHART_ROUTES:
        result = _call(env, subpath)
        assert "The stats database is not available" in result["svg"]
        assert "No data" in result["svg"]


def test_pages_say_so_when_the_database_cannot_be_read(
    env: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A sqlite error is logged and the page says the database could not be read."""
    from aardwolf.statdb.plugin import _statdb

    def fail(*_args: object) -> object:
        raise sqlite3.OperationalError("disk I/O error")

    for name in ("read_table", "read_milestone_rows", "read_chart", "read_room_kills"):
        monkeypatch.setattr(_statdb, name, fail)
    assert _call(env, "quests")["lines"] == ["The stats database could not be read"]
    both = {"first": "start", "second": "current"}
    assert _call(env, "comp", both)["lines"] == ["The stats database could not be read"]
    assert "The stats database could not be read" in _call(env, "chart/qp-per-day")["svg"]
    assert "The stats database could not be read" in _call(env, "chart/area-kills")["svg"]


def test_database_path_comes_from_the_open_database(env: Env, tmp_path: Path) -> None:
    """The path is the database file, and None when the database is not open."""
    assert env.plugin._db_path() == tmp_path / "db" / "stats.sqlite"
    env.plugin.statdb = None
    assert env.plugin._db_path() is None


def test_real_web_app_gates_and_serves_the_routes(
    env: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Through the real web app: POST is 405, no session 401, bad parameters 400, GET 200."""
    import asyncio

    from bastproxy.plugins.core.web.libs._http import Request
    from bastproxy.plugins.core.web.libs._server import SESSION_COOKIE, WebApp
    from bastproxy.plugins.core.web.libs._store import PageStore, RouteTable, SessionStore

    from aardwolf.statdb.plugin import _statdb

    _fill_web_data(env)
    routes = RouteTable()
    for owner, subpath, handler, title, columns in env.fake.routes:
        routes.add(owner, subpath, handler, title, columns, listed=subpath not in env.fake.unlisted)
    sessions = SessionStore()
    app = WebApp(PageStore(), routes=routes, sessions=sessions)
    cookies = {SESSION_COOKIE: sessions.create(60)}
    path = "/aardwolf/statdb/quests"

    def get(request: Request) -> "Response":
        return asyncio.run(app.dispatch(request))

    assert get(Request("POST", path, {}, cookies)).status == 405
    assert get(Request("GET", path, {}, {})).status == 401

    opened: list[object] = []
    real = _statdb.read_table

    def spy(path: Path, page: "TablePage", table: "TableParams") -> "TableResult":
        opened.append(path)
        return real(path, page, table)

    monkeypatch.setattr(_statdb, "read_table", spy)
    for query in (
        {"sort": "nope"},
        {"dir": "sideways"},
        {"page": "0"},
        {"count": "501"},
        {"f_nope": "x"},
        {"f_qp": "abc"},
        {"f_mob": "x" * 201},
    ):
        assert get(Request("GET", path, query, cookies)).status == 400
    assert opened == []

    response = get(Request("GET", path, {"sort": "qp", "dir": "desc"}, cookies))
    assert response.status == 200
    assert b"a rat" in response.body
    assert len(opened) == 1
    assert b"<a href='/aardwolf/statdb/quests?f_id=1'>1</a>" in response.body
    comp = "/aardwolf/statdb/comp"
    assert get(Request("GET", comp, {}, cookies)).status == 400
    assert get(Request("GET", comp, {"first": "nope", "second": "current"}, cookies)).status == 404
    assert get(Request("GET", comp, {"first": "start", "second": "current"}, cookies)).status == 200
    kills = get(Request("GET", "/aardwolf/statdb/mobs", {}, cookies))
    assert kills.status == 200
    assert b"<a href='/client/mapper/room?uid=7'>7</a>" in kills.body
    assert get(Request("GET", "/aardwolf/statdb/chart/qp-per-day", {}, cookies)).status == 200


def test_mud_text_in_link_text_stays_escaped(env: Env) -> None:
    """Through the web app, MUD text and the text of a link cell are both HTML-escaped."""
    import asyncio

    from bastproxy.plugins.core.web.libs._http import Request
    from bastproxy.plugins.core.web.libs._server import SESSION_COOKIE, WebApp
    from bastproxy.plugins.core.web.libs._store import PageStore, RouteTable, SessionStore

    from aardwolf.statdb.libs import link_cell

    _start(env)
    env.store.save_mobkill(
        {"name": "<b>x&</b>", "totalxp": 4, "time": 2600, "level": 5, "room_id": 7}
    )
    routes = RouteTable()
    for owner, subpath, handler, title, columns in env.fake.routes:
        routes.add(owner, subpath, handler, title, columns, listed=subpath not in env.fake.unlisted)
    routes.add("test", "evil", lambda _request: {
        "kind": "table",
        "title": "Evil",
        "rows": [[link_cell("<i>", "/aardwolf/statdb/quests", "f_id", 1)]],
        "total": 1,
        "lines": [],
    }, "Evil", [{"name": "id", "label": "ID", "type": "text"}])  # fmt: skip
    sessions = SessionStore()
    app = WebApp(PageStore(), routes=routes, sessions=sessions)
    cookies = {SESSION_COOKIE: sessions.create(60)}
    body = asyncio.run(app.dispatch(Request("GET", "/aardwolf/statdb/mobs", {}, cookies))).body
    assert b"&lt;b&gt;x&amp;&lt;/b&gt;" in body
    assert b"<b>" not in body
    evil = asyncio.run(app.dispatch(Request("GET", "/test/evil", {}, cookies))).body
    assert b"<a href='/aardwolf/statdb/quests?f_id=1'>&lt;i&gt;</a>" in evil


# the milestones data provider


def _load_providers(env: Env) -> None:
    """Run the after_load hook that offers the providers."""
    env.plugin._phook_add_web_providers()


def _snapshot(env: Env) -> list[list[Any]]:
    """Run the milestones provider's snapshot the way the web plugin does."""
    import asyncio

    snapshot = env.fake.providers["milestones"][0]
    result = asyncio.run(snapshot())
    assert isinstance(result, list)
    return result


def test_milestones_provider_is_offered_with_the_page_columns(env: Env) -> None:
    from aardwolf.statdb.libs import FIELDSTOCOMP, TABLE_PAGES

    _load_providers(env)
    assert set(env.fake.providers) == {"milestones"}
    _, columns, kind, event = env.fake.providers["milestones"]
    assert columns == TABLE_PAGES["milestones"].route_columns()
    assert kind == "table"
    assert event is None
    assert columns is not None
    assert len(columns) == 2 + len(FIELDSTOCOMP)
    assert {column["type"] for column in columns} == {"text", "int"}


def test_milestones_provider_returns_the_named_milestones_without_current(env: Env) -> None:
    _start(env)
    env.fake.gmcp = {"char.status.level": 3, "char.base.remorts": 1, "char.base.tier": 1}
    _send(env, "_eventcb_hero", {})
    _load_providers(env)
    rows = _snapshot(env)
    assert [row[0] for row in rows] == ["start", "t1r1l3"]


def test_milestones_provider_without_a_database_is_empty(
    env: Env, caplog: pytest.LogCaptureFixture
) -> None:
    import logging

    _load_providers(env)
    env.plugin.statdb = None
    with caplog.at_level(logging.WARNING):
        assert _snapshot(env) == []


def test_milestones_provider_logs_a_sqlite_error_and_is_empty(
    env: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    from aardwolf.statdb.plugin import _statdb

    logged: list[tuple[Any, ...]] = []

    def fail(*_args: object) -> object:
        raise sqlite3.OperationalError("disk I/O error")

    monkeypatch.setattr(_statdb, "read_latest_milestones", fail)
    monkeypatch.setattr(_statdb, "log_to", lambda *args, **kwargs: logged.append(args))
    _load_providers(env)
    assert _snapshot(env) == []
    assert logged
    assert logged[0][1] == 40  # logging.ERROR


def test_milestones_provider_change_is_raised_per_new_milestone(env: Env) -> None:
    _load_providers(env)
    changes = env.fake.provider_changes
    _start(env)
    assert changes == [(PLUGIN_ID, "milestones")]
    _send(env, "_eventcb_level_gain", {"type": "level", "totallevels": 11, "starttime": 5})
    assert len(changes) == 2
    env.fake.gmcp = {"char.status.level": 3, "char.base.remorts": 1, "char.base.tier": 1}
    _send(env, "_eventcb_hero", {})
    assert len(changes) == 3
    _send(env, "_eventcb_hero", {})
    assert len(changes) == 3
    env.fake.gmcp = {"char.status.level": 1, "char.base.remorts": 2, "char.base.tier": 0}
    _send(env, "_eventcb_remort", {})
    assert len(changes) == 4


def test_a_refused_milestones_provider_never_raises_a_change(env: Env) -> None:
    env.fake.provider_ok = False
    _load_providers(env)
    _start(env)
    env.fake.gmcp = {"char.status.level": 3, "char.base.remorts": 1, "char.base.tier": 1}
    _send(env, "_eventcb_hero", {})
    assert env.fake.provider_changes == []


def test_the_real_route_table_accepts_the_route_and_the_provider(env: Env) -> None:
    from bastproxy.plugins.core.web.libs._store import RouteTable

    _load_providers(env)
    table = RouteTable()
    for owner, subpath, handler, title, columns in env.fake.routes:
        table.add(owner, subpath, handler, title, columns, listed=subpath not in env.fake.unlisted)
    snapshot, columns, kind, event = env.fake.providers["milestones"]
    topic = table.add_provider(PLUGIN_ID, "milestones", snapshot, columns, kind, event, str)
    assert topic == "aardwolf.statdb.milestones"


def test_milestones_provider_registers_with_a_title(env: Env) -> None:
    """The milestones provider is offered with its title."""
    _load_providers(env)
    assert env.fake.provider_titles == {"milestones": "Milestones"}


def test_mobkills_details_flag_shows_every_column(env: Env) -> None:
    """By default only Name, Lvl and Room (and Go); -d combines with a name, -e and -c."""
    for name in ("A Cat", "a cat lord", "a bat"):
        env.store.save_mobkill({"name": name, "totalxp": 1, "time": 100, "room_id": 5})
    _run(env, "mobkills", count=10)
    assert [c["name"] for c in env.fake.tables[-1][2]] == ["Name", "Lvl", "Room"]
    _run(env, "mobkills", count=10, details=True)
    assert [c["name"] for c in env.fake.tables[-1][2]] == [
        "Time",
        "Name",
        "Lvl",
        "TXP",
        "Gold",
        "Room",
        "Flags",
    ]
    _run(env, "mobkills", count=10, name="cat", details=True)
    assert len(env.fake.tables[-1][1]) == 2
    assert env.fake.tables[-1][2][0]["name"] == "Time"
    _run(env, "mobkills", count=10, name="a cat", exact=True, details=True)
    assert [row["name"] for row in env.fake.tables[-1][1]] == ["A Cat"]
    assert env.fake.tables[-1][2][0]["name"] == "Time"
    _run(env, "mobkills", count=1, details=True)
    assert len(env.fake.tables[-1][1]) == 1
    env.fake.mapper_loaded = True
    _run(env, "mobkills", count=10)
    assert [c["name"] for c in env.fake.tables[-1][2]] == ["Name", "Lvl", "Room", "Go"]
    _run(env, "mobkills", count=10, details=True)
    assert [c["name"] for c in env.fake.tables[-1][2]][-2:] == ["Flags", "Go"]


def test_api_mobkills_rooms_get_returns_the_store_result(env: Env) -> None:
    """The API returns the rooms of the matching kills with the kills in each."""
    for name, room in (("a rat", 5), ("a rat", 5), ("a rat", 6), ("a bat", 7), ("a rat", -1)):
        env.store.save_mobkill({"name": name, "room_id": room})
    assert env.plugin._api_mobkills_rooms_get("rat") == [
        {"name": "a rat", "room_id": 5, "kills": 2},
        {"name": "a rat", "room_id": 6, "kills": 1},
    ]
    assert env.plugin._api_mobkills_rooms_get("a ra", exact=True) == []
    assert env.plugin._api_mobkills_rooms_get("a bat", exact=True) == [
        {"name": "a bat", "room_id": 7, "kills": 1}
    ]
    assert env.plugin._api_mobkills_rooms_get("  ") == []


def test_api_mobkills_summary_get_returns_the_store_result(env: Env) -> None:
    """The API returns one summary for each matching mob name."""
    env.store.save_mobkill({"name": "a rat", "room_id": 5, "level": 10, "xp": 2, "totalxp": 3})
    env.store.save_mobkill({"name": "a rat", "room_id": 0, "level": -1})
    env.store.save_mobkill({"name": "a bat", "room_id": 7})
    assert env.plugin._api_mobkills_summary_get("rat") == [
        {
            "name": "a rat",
            "kills": 2,
            "levels": [10],
            "xp_kills": 1,
            "total_xp": 2,
            "rooms": [{"room_id": 5, "kills": 1}],
        }
    ]
    assert env.plugin._api_mobkills_summary_get("a ra", exact=True) == []
    assert env.plugin._api_mobkills_summary_get("  ") == []


def test_api_mobkills_summary_get_without_a_database_is_empty(env: Env) -> None:
    """With no database the API returns an empty list."""
    env.plugin.statdb = None
    assert env.plugin._api_mobkills_summary_get("rat") == []


def test_api_mobkills_rooms_get_without_a_database_is_empty(env: Env) -> None:
    """With no database the API returns an empty list."""
    env.plugin.statdb = None
    assert env.plugin._api_mobkills_rooms_get("rat") == []


def test_api_mobkills_rooms_get_logs_a_sqlite_error_and_is_empty(
    env: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A sqlite error is logged at ERROR and the API returns an empty list."""
    from aardwolf.statdb.plugin import _statdb

    logged: list[tuple[Any, ...]] = []

    def fail(*_args: object) -> object:
        raise sqlite3.OperationalError("disk I/O error")

    monkeypatch.setattr(env.store, "mobkill_rooms", fail)
    monkeypatch.setattr(_statdb, "log_to", lambda *args, **kwargs: logged.append(args))
    assert env.plugin._api_mobkills_rooms_get("rat") == []
    assert len(logged) == 1
    assert logged[0][1] == 40  # logging.ERROR


def test_api_mobkills_rooms_get_result_is_a_copy(env: Env) -> None:
    """Changing a result does not change the next one."""
    env.store.save_mobkill({"name": "a rat", "room_id": 5})
    first = env.plugin._api_mobkills_rooms_get("rat")
    first[0]["kills"] = 99
    first.clear()
    assert env.plugin._api_mobkills_rooms_get("rat") == [
        {"name": "a rat", "room_id": 5, "kills": 1}
    ]


def test_blessing_event_stores_the_blessing_with_the_level(env: Env) -> None:
    """The daily received event saves the blessing, its items and the GMCP level."""
    _start(env)
    env.fake.gmcp["char.status.level"] = 70
    env.fake.record = {
        "time": 1_796_000_000,
        "rows": [{"kind": "quests", "text": "Next 3 quests", "count": 3, "left": 100}],
        "rewards": [{"kind": "trivia", "text": "a trivia point", "amount": 1}],
    }
    env.plugin._eventcb_blessing()
    blessing = env.select("SELECT time, level FROM blessings")
    assert blessing[0]["time"] == 1_796_000_000
    assert blessing[0]["level"] == env.plugin._actual_level()
    items = env.select("SELECT kind, amount, seconds, onetime FROM blessingitems ORDER BY item_id")
    assert items == [
        {"kind": "quests", "amount": 3, "seconds": 100, "onetime": 0},
        {"kind": "trivia", "amount": 1, "seconds": None, "onetime": 1},
    ]


def test_blessing_web_pages_list_the_blessings_and_link_to_the_items(env: Env) -> None:
    """The blessings page sums each kind and links to the items page, which lists them."""
    _start(env)
    env.store.save_blessing(
        {
            "time": 1_796_000_000,
            "level": 70,
            "rows": [
                {"kind": "expkills", "text": "x", "count": 65, "left": 100},
                {"kind": "unknown", "text": "A strange boon", "count": None, "left": 100},
            ],
            "rewards": [
                {"kind": "gold", "text": "g", "amount": 420000},
                {"kind": "trains", "text": "t", "amount": 1},
                {"kind": "lottery", "text": "l", "amount": 8},
            ],
        }
    )
    page = _call(env, "blessings")
    assert page["total"] == 1
    row = page["rows"][0]
    assert row[0] == {"text": "1", "href": "/aardwolf/statdb/blessingitems?f_blessing_id=1"}
    names = [c["name"] for c in _web_routes(env)["blessings"][2] or []]
    cells = dict(zip(names, row, strict=True))
    assert cells["date"] == "2026-11-30 00:53"
    assert (cells["xk"], cells["gold"], cells["tn"], cells["lot"]) == (65, 420000, 1, 8)
    assert (cells["qq"], cells["il"]) == (0, 0)
    assert cells["other"] == "A strange boon"
    items = _call(env, "blessingitems", {"f_blessing_id": "1"})
    assert items["total"] == 5
    assert items["rows"][-2][:3] == [1, "unknown", "A strange boon"]
