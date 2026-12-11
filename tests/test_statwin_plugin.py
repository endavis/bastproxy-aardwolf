"""Tests for the statwin plugin, with a stubbed API, the real view builder and a real statdb."""

import copy
import dataclasses
import functools
import sqlite3
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any
from unittest.mock import MagicMock

import pytest
from statdb_support import make_db

import aardwolf
from aardwolf.statwin.libs import (
    CALLBACK_PRIORITY,
    EVENT_DISCONNECT,
    EVENTS_GMCP,
    STATS_HINTS,
)

if TYPE_CHECKING:
    from bastproxy.libs.webview import ViewBuilder
    from bastproxy.plugins.core.sqldb.libs._sqlite import Sqldb

    from aardwolf.statwin.plugin._statwin import StatwinPlugin

PLUGIN_ID = "plugins.aardwolf.statwin"
PREFIX = "ev_plugins.aardwolf."

CHAR: dict[str, dict[str, Any]] = {
    "char.vitals": {"hp": 5280, "mana": 4390, "moves": 5185},
    "char.stats": {
        "str": 233,
        "int": 177,
        "wis": 213,
        "dex": 329,
        "con": 181,
        "luck": 245,
        "hr": 309,
        "dr": 371,
        "saves": 51,
    },
    "char.maxstats": {
        "maxhp": 5280,
        "maxmana": 4390,
        "maxmoves": 5185,
        "maxstr": 110,
        "maxint": 100,
        "maxwis": 131,
        "maxdex": 182,
        "maxcon": 108,
        "maxluck": 157,
    },
    "char.worth": {"gold": 322802, "bank": 0, "qp": 5257, "tp": 2, "trains": 1, "pracs": 3},
    "char.status": {"level": 180, "tnl": 1428, "align": 74},
    "char.base": {"name": "Tester"},
}
PLACEHOLDER = ["Stats will appear ", "when play begins."]
DB_EVENTS = {
    f"{PREFIX}level_gain": "_eventcb_levels",
    f"{PREFIX}quest_comp": "_eventcb_quests",
    f"{PREFIX}quest_failed": "_eventcb_quests",
    f"{PREFIX}cp_comp": "_eventcb_cps",
    f"{PREFIX}cp_failed": "_eventcb_cps",
    f"{PREFIX}gq_won": "_eventcb_gqs",
    f"{PREFIX}gq_completed": "_eventcb_gqs",
    f"{PREFIX}gq_done": "_eventcb_gqs",
    f"{PREFIX}mobk_kill": "_eventcb_kills",
}


def to_spans(text: str) -> list[dict[str, Any]]:
    """Convert colour codes with the core colour plugin's own tokenizer."""
    from bastproxy.plugins.core.colors.libs._spans import line_spans
    from bastproxy.plugins.core.colors.libs._tokenizer import tokenize

    return [dataclasses.asdict(span) for span in line_spans(tokenize(text))]


def strip(text: str) -> str:
    """The colour plugin's colorcode.strip."""
    from bastproxy.plugins.core.colors.libs._tokenizer import strip_colorcodes

    return strip_colorcodes(text)


@functools.cache
def builder() -> "ViewBuilder":
    """A core ViewBuilder with the real colour conversion, made on first use."""
    from bastproxy.libs.webview import ViewBuilder

    return ViewBuilder(to_spans)


def visible(spans: list[dict[str, Any]]) -> str:
    """The text of spans."""
    return "".join(span["text"] for span in spans)


class FakeApi:
    """A stand-in for the bastproxy API with the GMCP cache, the settings and statdb as data."""

    def __init__(self) -> None:
        self.settings: dict[str, object] = {}
        self.settings_added: list[tuple[Any, ...]] = []
        self.setting_kwargs: dict[str, dict[str, Callable[[object], str | None]]] = {}
        self.provider_adds: list[tuple[object, ...]] = []
        self.provider_kwargs: list[dict[str, object]] = []
        self.changes: list[tuple[str, str]] = []
        self.registered: list[tuple[str, Callable[..., Any], dict[str, object]]] = []
        self.gmcp: dict[str, Any] = {}
        # the statdb select; None when statdb is not loaded
        self.select: Callable[[str, Sequence[object]], list[dict[str, Any]]] | None = None

    def __call__(self, name: str) -> Callable[..., Any]:
        """Return the fake for an API name."""
        table: dict[str, Callable[..., Any]] = {
            "plugins.core.settings:setting.add": self._setting_add,
            "plugins.core.settings:setting.get": lambda pid, key: self.settings[key],
            "plugins.core.web:web.provider.add": self._provider_add,
            "plugins.core.web:web.provider.changed.raise": lambda pid, key: self.changes.append(
                (pid, key)
            ),
            "plugins.core.events:event.register": self._register,
            "plugins.core.colors:colorcode.to.spans": to_spans,
            "plugins.core.colors:colorcode.strip": strip,
            "libs.net.protocols:gmcp.value.get": lambda path: self.gmcp.get(path),
            "libs.api:api.exists": lambda api_name: self.select is not None,
            "plugins.aardwolf.statdb:stats.select": self._select,
        }
        return table[name]

    def _setting_add(self, *args: object, **kwargs: Callable[[object], str | None]) -> None:
        self.settings_added.append(args)
        self.setting_kwargs[str(args[1])] = kwargs

    def _register(self, event: str, callback: Callable[..., Any], **kwargs: object) -> None:
        self.registered.append((event, callback, kwargs))

    def _select(self, sql: str, params: Sequence[object]) -> list[dict[str, Any]]:
        assert self.select is not None
        return self.select(sql, params)

    def _provider_add(self, *args: object, **kwargs: object) -> bool:
        self.provider_adds.append(args)
        self.provider_kwargs.append(kwargs)
        return True


class Env:
    """The plugin under test with its fake API and a real statdb database."""

    def __init__(
        self, plugin: "StatwinPlugin", fake: FakeApi, logger: MagicMock, db: "Sqldb"
    ) -> None:
        self.plugin = plugin
        self.fake = fake
        self.logger = logger
        self.db = db

    def view(self) -> dict[str, Any]:
        """The view the plugin pushed last, validated."""
        view = self.plugin._pushed
        assert view is not None
        from bastproxy.libs.webview import validate_view

        validate_view(view)
        return view

    def tab_ids(self) -> list[str]:
        """The ids of the tabs of the last view."""
        return [tab["id"] for tab in self.view()["body"][0]["tabs"]]

    def tab(self, tab_id: str) -> dict[str, Any]:
        """A tab of the last view."""
        found = [tab for tab in self.view()["body"][0]["tabs"] if tab["id"] == tab_id]
        assert len(found) == 1, tab_id
        result: dict[str, Any] = found[0]
        return result

    def stats_lines(self) -> list[str]:
        """The visible lines of the Stats tab."""
        return [visible(line["spans"]) for line in self.tab("stats")["body"][0]["lines"]]

    def fill(self, **overrides: dict[str, Any]) -> None:
        """Put the character data in the cache."""
        self.fake.gmcp = copy.deepcopy(CHAR)
        for package, values in overrides.items():
            self.fake.gmcp[f"char.{package}"].update(values)

    def callback(self, event: str) -> Callable[..., Any]:
        """The callback registered to an event."""
        found = [cb for name, cb, _ in self.fake.registered if name == event]
        assert len(found) == 1, event
        return found[0]

    def kill(self, name: str = "a rat") -> None:
        """Save a kill, and the stats row if it is not there."""
        if not self.db.select("SELECT * FROM stats"):
            self.db.modify(
                "INSERT INTO stats (name, milestone, monsterskilled) VALUES ('T', 'current', 3)"
            )
        self.db.modify("INSERT INTO mobkills (name, level) VALUES (?, 1)", (name,))

    def quest(self) -> None:
        """Save a completed quest, and the stats row if it is not there."""
        if not self.db.select("SELECT * FROM stats"):
            self.db.modify(
                "INSERT INTO stats (name, milestone, questscomplete, totallevels) "
                "VALUES ('T', 'current', 1, 5)"
            )
        self.db.modify(
            "INSERT INTO quests (mobname, qp, totqp, level, failed) VALUES ('a bat', 5, 5, 1, 0)"
        )


DEFAULT_SETTINGS: dict[str, object] = {"maxitems": 5, "showwhichgqs": 1}


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Env]:
    """Build a StatwinPlugin with a fake API and a real statdb, after load."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("BASTPROXY_HOME", str(home))
    from aardwolf.statwin.plugin import _statwin

    logger = MagicMock()
    monkeypatch.setattr(_statwin, "get_logger", lambda name: logger)
    db = make_db(tmp_path / "db")
    fake = FakeApi()
    fake.settings = dict(DEFAULT_SETTINGS)
    fake.select = db.select
    plugin = _statwin.StatwinPlugin.__new__(_statwin.StatwinPlugin)
    plugin.plugin_id = PLUGIN_ID
    plugin.api = MagicMock(side_effect=fake)
    plugin._phook_init_plugin()
    plugin._phook_initialize()
    yield Env(plugin, fake, logger, db)
    db.close()


# loading


def test_plugin_is_discovered(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The loader's discovery finds the plugin without errors."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from bastproxy.libs.plugins.imputils import find_packages_and_plugins

    result = find_packages_and_plugins(Path(aardwolf.__file__).resolve().parent, "aardwolf.")
    assert not result.errors
    assert "aardwolf.statwin" in {p["plugin_id"] for p in result.plugins}


def test_after_load_adds_the_two_settings(env: Env) -> None:
    """maxitems (default 5, 1 to 50) and showwhichgqs (default 1, 1 to 3), both int."""
    added = {args[1]: args[2:4] for args in env.fake.settings_added}
    assert added == {"maxitems": (5, int), "showwhichgqs": (1, int)}
    assert {args[0] for args in env.fake.settings_added} == {PLUGIN_ID}
    maxitems = env.fake.setting_kwargs["maxitems"]["validator"]
    which = env.fake.setting_kwargs["showwhichgqs"]["validator"]
    assert [maxitems(value) for value in (1, 5, 50)] == [None, None, None]
    assert all(maxitems(value) for value in (0, 51, -1, "5", True))
    assert [which(value) for value in (1, 2, 3)] == [None, None, None]
    assert all(which(value) for value in (0, 4))


def test_after_load_adds_provider_with_hints(env: Env) -> None:
    """The provider is a view with the hints, and the window does not open on its own."""
    assert env.fake.provider_adds == [(PLUGIN_ID, "stats", env.plugin._provider_stats)]
    assert env.fake.provider_kwargs == [{"kind": "view", "hints": STATS_HINTS}]
    assert STATS_HINTS["title"] == "Stats"
    assert "open_on_change" not in STATS_HINTS


def test_the_hints_pass_the_core_check(env: Env) -> None:
    """The hints are accepted by the core web plugin's check."""
    from bastproxy.plugins.core.web.libs._store import read_hints

    assert read_hints(STATS_HINTS) == STATS_HINTS


def test_registers_the_six_gmcp_events(env: Env) -> None:
    """The six packages of the original, and no other GMCP event."""
    gmcp = [
        (name, cb) for name, cb, _ in env.fake.registered if name.startswith("ev_libs.net.mud_gmcp")
    ]
    assert sorted(name for name, _ in gmcp) == sorted(
        f"ev_libs.net.mud_gmcp_char.{p}"
        for p in ("stats", "maxstats", "vitals", "worth", "status", "base")
    )
    assert {name for name, _ in gmcp} == set(EVENTS_GMCP)
    assert all(cb == env.plugin._eventcb_char for _, cb in gmcp)


def test_registers_the_database_events_after_statdb(env: Env) -> None:
    """Each event statdb saves on rebuilds its tab, at priority 90 (statdb runs at 50)."""
    assert CALLBACK_PRIORITY == 90
    found = {name: (cb, kwargs) for name, cb, kwargs in env.fake.registered if name in DB_EVENTS}
    assert {name: cb.__name__ for name, (cb, _) in found.items()} == DB_EVENTS
    assert all(kwargs == {"prio": 90} for _, kwargs in found.values())


def test_registers_the_settings_and_disconnect_events(env: Env) -> None:
    """The two settings and the MUD disconnect have their own callbacks."""
    events = {name: cb for name, cb, _ in env.fake.registered}
    assert events[f"ev_{PLUGIN_ID}_var_maxitems_modified"] == env.plugin._eventcb_maxitems
    assert events[f"ev_{PLUGIN_ID}_var_showwhichgqs_modified"] == env.plugin._eventcb_showwhichgqs
    assert events[EVENT_DISCONNECT] == env.plugin._eventcb_disconnect
    assert len(env.fake.registered) == 6 + 2 + 1 + len(DB_EVENTS) + 1


# the window


def test_placeholder_before_the_character_data(env: Env) -> None:
    """Until the data is there the view is the placeholder and has no tabs."""
    env.plugin._refresh()
    view = env.view()
    assert view["center"] is True
    assert view["body"][0]["type"] == "text"
    assert [visible(line["spans"]) for line in view["body"][0]["lines"]] == PLACEHOLDER
    assert env.plugin._provider_stats() == view


def test_placeholder_until_all_six_packages(env: Env) -> None:
    """The placeholder shows until every package, base included, is there."""
    env.fill()
    del env.fake.gmcp["char.base"]
    env.callback("ev_libs.net.mud_gmcp_char.vitals")()
    assert env.view()["body"][0]["type"] == "text"
    env.fill()
    env.callback("ev_libs.net.mud_gmcp_char.base")()
    assert env.tab_ids() == ["stats"]
    assert env.stats_lines()[0] == "Strength      : 233/110    HP    : 5280/5280"
    assert env.view()["body"][0]["selected"] == "stats"


def test_complete_data_builds_stats_then_the_database_tabs(env: Env) -> None:
    """A char event builds the Stats tab and every database tab that has data, in order."""
    env.kill()
    env.quest()
    env.fill()
    env.callback("ev_libs.net.mud_gmcp_char.stats")()
    assert env.tab_ids() == ["stats", "quests", "kills"]
    from bastproxy.libs.webview import validate_view

    validate_view(env.view())


def test_a_later_char_event_builds_a_tab_that_has_data_now(env: Env) -> None:
    """Tabs not built yet are tried on each char event."""
    env.fill()
    env.callback("ev_libs.net.mud_gmcp_char.stats")()
    assert env.tab_ids() == ["stats"]
    env.kill()
    env.callback("ev_libs.net.mud_gmcp_char.vitals")()
    assert env.tab_ids() == ["stats", "kills"]


def _second_plugin(env: Env) -> "StatwinPlugin":
    """A new plugin on the fake API of env, not loaded yet."""
    plugin = type(env.plugin).__new__(type(env.plugin))
    plugin.plugin_id = PLUGIN_ID
    plugin.api = MagicMock(side_effect=env.fake)
    plugin._phook_init_plugin()
    return plugin


def _tab_ids_of(plugin: "StatwinPlugin") -> list[str]:
    assert plugin._pushed is not None
    return [tab["id"] for tab in plugin._pushed["body"][0]["tabs"]]


def test_char_data_cached_before_the_load_shows_every_tab_without_a_char_event(env: Env) -> None:
    """Loading mid-session: cached GMCP and no later char event still builds the database tabs."""
    env.kill()
    env.quest()
    env.fill()
    plugin = _second_plugin(env)
    plugin._phook_initialize()
    assert _tab_ids_of(plugin) == ["stats", "quests", "kills"]
    assert (PLUGIN_ID, "stats") in env.fake.changes


def test_the_view_builds_the_missing_tabs_when_it_is_asked_for(env: Env) -> None:
    """Data that arrived with no event is read when the web plugin asks for the view."""
    env.fill()
    env.callback("ev_libs.net.mud_gmcp_char.stats")()
    assert env.tab_ids() == ["stats"]
    env.kill()
    ids = [tab["id"] for tab in env.plugin._provider_stats()["body"][0]["tabs"]]
    assert ids == ["stats", "kills"]


def test_statdb_loading_after_statwin_builds_the_tabs(env: Env) -> None:
    """Statdb absent at load and loaded later: its loaded event builds the tabs and pushes."""
    env.kill()
    env.quest()
    env.fill()
    env.fake.select = None
    plugin = _second_plugin(env)
    plugin._phook_initialize()
    assert _tab_ids_of(plugin) == ["stats"]
    env.fake.select = env.db.select
    loaded = [
        cb for name, cb, _ in env.fake.registered if name == "ev_plugins.aardwolf.statdb_loaded"
    ]
    assert len(loaded) == 2  # the fixture's plugin and this one
    before = len(env.fake.changes)
    loaded[1]()
    assert _tab_ids_of(plugin) == ["stats", "quests", "kills"]
    assert len(env.fake.changes) == before + 1


def test_no_database_tabs_are_built_without_character_data(env: Env) -> None:
    """Cached data is what triggers the build: with none, the placeholder stays."""
    env.kill()
    plugin = _second_plugin(env)
    plugin._phook_initialize()
    assert plugin._provider_stats()["body"][0]["type"] == "text"
    assert plugin._tabs == {}


def test_without_statdb_only_the_stats_tab(env: Env) -> None:
    """With no statdb the Stats tab shows alone and nothing is read."""
    env.kill()
    env.fake.select = None
    env.fill()
    env.callback("ev_libs.net.mud_gmcp_char.stats")()
    assert env.tab_ids() == ["stats"]
    env.callback(f"{PREFIX}mobk_kill")()
    assert env.tab_ids() == ["stats"]


def test_database_event_builds_only_its_tab(env: Env) -> None:
    """An event rebuilds its tab and leaves the others as they were."""
    env.kill()
    env.quest()
    env.fill()
    env.callback("ev_libs.net.mud_gmcp_char.stats")()
    quests, kills = env.plugin._tabs["quests"], env.plugin._tabs["kills"]
    env.kill("a bat")
    env.callback(f"{PREFIX}mobk_kill")()
    assert env.plugin._tabs["quests"] is quests
    assert env.plugin._tabs["kills"] is not kills
    assert len(env.tab("kills")["body"]) == len(kills["body"]) + 1
    assert env.fake.changes[-1] == (PLUGIN_ID, "stats")


@pytest.mark.parametrize(
    ("event", "tab_id"),
    [
        (f"{PREFIX}quest_comp", "quests"),
        (f"{PREFIX}quest_failed", "quests"),
        (f"{PREFIX}mobk_kill", "kills"),
    ],
)
def test_database_event_adds_its_tab(env: Env, event: str, tab_id: str) -> None:
    """An event for a tab that is not there yet builds it, as the original did."""
    env.kill()
    env.quest()
    env.callback(event)()
    assert env.tab_ids() == ["stats", tab_id]
    assert env.plugin._tabs.keys() == {tab_id}


def test_guard_failure_keeps_the_old_tab(env: Env) -> None:
    """When the data is gone the tab built before stays."""
    env.kill()
    env.fill()
    env.callback("ev_libs.net.mud_gmcp_char.stats")()
    before = env.plugin._tabs["kills"]
    env.db.modify("DELETE FROM mobkills")
    env.callback(f"{PREFIX}mobk_kill")()
    assert env.plugin._tabs["kills"] is before
    assert env.tab_ids() == ["stats", "kills"]


def test_select_error_keeps_the_old_tab_and_warns_once(env: Env) -> None:
    """A database error keeps the tab; one warning until a tab builds again."""
    env.kill()
    env.fill()
    env.callback("ev_libs.net.mud_gmcp_char.stats")()
    before = env.plugin._tabs["kills"]

    def broken(sql: str, params: Sequence[object]) -> list[dict[str, Any]]:
        raise sqlite3.OperationalError("locked")

    env.fake.select = broken
    env.callback(f"{PREFIX}mobk_kill")()
    env.callback(f"{PREFIX}mobk_kill")()
    assert env.plugin._tabs["kills"] is before
    assert env.logger.warning.call_count == 1
    env.fake.select = env.db.select
    env.callback(f"{PREFIX}mobk_kill")()
    assert env.plugin._tabs["kills"] is not before
    env.fake.select = broken
    env.callback(f"{PREFIX}mobk_kill")()
    assert env.logger.warning.call_count == 2


def test_maxitems_change_rebuilds_every_held_tab(env: Env) -> None:
    """Changing maxitems builds each tab that was built again with the new count."""
    for index in range(4):
        env.kill(f"mob {index}")
    env.quest()
    env.fill()
    env.callback("ev_libs.net.mud_gmcp_char.stats")()
    assert len(env.tab("kills")["body"]) == 1 + 4
    env.fake.settings["maxitems"] = 2
    env.callback(f"ev_{PLUGIN_ID}_var_maxitems_modified")()
    assert len(env.tab("kills")["body"]) == 1 + 2
    assert len(env.tab("quests")["body"]) == 1 + 1
    assert "Last 2" in "".join(
        visible(line["spans"]) for line in env.tab("kills")["body"][0]["lines"]
    )
    assert env.plugin._maxitems() == 2


def test_showwhichgqs_change_rebuilds_the_gqs_tab_only(env: Env) -> None:
    """Changing showwhichgqs builds the GQs tab again and no other."""
    env.db.modify("INSERT INTO stats (name, milestone, gquestswon) VALUES ('T', 'current', 1)")
    env.db.modify("INSERT INTO gquests (won, level, starttime, finishtime) VALUES (1, 1, 1, 2)")
    env.db.modify("INSERT INTO gquests (won, level, starttime, finishtime) VALUES (0, 1, 3, 4)")
    env.kill()
    env.fill()
    env.callback("ev_libs.net.mud_gmcp_char.stats")()
    kills, gqs = env.plugin._tabs["kills"], env.plugin._tabs["gqs"]
    assert len(gqs["body"]) == 1 + 2
    env.fake.settings["showwhichgqs"] = 3
    env.callback(f"ev_{PLUGIN_ID}_var_showwhichgqs_modified")()
    assert env.plugin._tabs["kills"] is kills
    assert len(env.plugin._tabs["gqs"]["body"]) == 1 + 1


def test_showwhichgqs_change_does_nothing_without_the_gqs_tab(env: Env) -> None:
    """With no GQs tab built the setting builds nothing."""
    env.fill()
    env.callback("ev_libs.net.mud_gmcp_char.stats")()
    env.callback(f"ev_{PLUGIN_ID}_var_showwhichgqs_modified")()
    assert env.tab_ids() == ["stats"]


def test_gq_letters_link_to_the_set_command(env: Env) -> None:
    """The A, W and L of the GQs title run the plugin's set command."""
    env.db.modify("INSERT INTO stats (name, milestone, gquestswon) VALUES ('T', 'current', 1)")
    env.db.modify("INSERT INTO gquests (won, level, starttime, finishtime) VALUES (1, 1, 1, 2)")
    env.fill()
    env.callback("ev_libs.net.mud_gmcp_char.stats")()
    lines = env.tab("gqs")["body"][0]["lines"]
    linked = [span["link"] for line in lines for span in line["spans"] if "link" in span]
    assert linked == [
        {"command": "#bp.aardwolf.statwin.set", "args": ["showwhichgqs", number]}
        for number in ("1", "2", "3")
    ]


def test_disconnect_turns_only_the_stats_tab_into_the_placeholder(env: Env) -> None:
    """On a MUD disconnect the Stats tab shows the placeholder and the others stay."""
    env.kill()
    env.fill()
    env.callback("ev_libs.net.mud_gmcp_char.stats")()
    kills = env.plugin._tabs["kills"]
    env.callback(EVENT_DISCONNECT)()
    assert env.tab_ids() == ["stats", "kills"]
    assert env.stats_lines() == PLACEHOLDER
    assert env.plugin._tabs["kills"] is kills
    env.callback("ev_libs.net.mud_gmcp_char.vitals")()
    assert env.stats_lines()[0].startswith("Strength")


def test_disconnect_without_database_tabs_gives_the_placeholder_view(env: Env) -> None:
    """With only the Stats tab a disconnect gives the placeholder view again."""
    env.fill()
    env.callback("ev_libs.net.mud_gmcp_char.stats")()
    env.callback(EVENT_DISCONNECT)()
    assert env.view()["body"][0]["type"] == "text"


def test_pushes_only_on_change(env: Env) -> None:
    """The web plugin is told only when the view differs from the last one pushed."""
    env.fill()
    env.plugin._refresh()
    env.plugin._refresh()
    env.callback("ev_libs.net.mud_gmcp_char.stats")()
    assert env.fake.changes == [(PLUGIN_ID, "stats")]
    env.fill(vitals={"hp": 5000})
    env.callback("ev_libs.net.mud_gmcp_char.vitals")()
    assert env.fake.changes == [(PLUGIN_ID, "stats")] * 2


def test_malformed_data_keeps_the_last_view_and_warns_once(env: Env) -> None:
    """A malformed value keeps the last good Stats tab and logs one warning."""
    env.fill()
    env.callback("ev_libs.net.mud_gmcp_char.stats")()
    good = env.view()
    env.fill(status={"align": None})
    env.callback("ev_libs.net.mud_gmcp_char.status")()
    env.callback("ev_libs.net.mud_gmcp_char.status")()
    assert env.view() == good
    assert env.logger.warning.call_count == 1
    assert env.fake.changes == [(PLUGIN_ID, "stats")]
    env.fill()
    env.callback("ev_libs.net.mud_gmcp_char.status")()
    env.fill(status={"align": None})
    env.callback("ev_libs.net.mud_gmcp_char.status")()
    assert env.logger.warning.call_count == 2


def test_malformed_before_any_view_gives_the_placeholder(env: Env) -> None:
    """With no good Stats tab yet a malformed value gives the placeholder."""
    env.fill(stats={"str": "abc"})
    env.callback("ev_libs.net.mud_gmcp_char.stats")()
    assert env.view()["body"][0]["type"] == "text"
    assert env.logger.warning.call_count == 1


def test_every_view_validates(env: Env) -> None:
    """Every view the plugin builds passes the core view check."""
    from bastproxy.libs.webview import validate_view

    env.plugin._refresh()
    validate_view(env.view())
    env.kill()
    env.quest()
    env.fill()
    env.callback("ev_libs.net.mud_gmcp_char.stats")()
    validate_view(env.view())
    validate_view(env.plugin._provider_stats())


def test_there_are_no_plugin_commands_of_its_own() -> None:
    """The plugin adds no command; set, reset and help come from the base plugin."""
    from aardwolf.statwin.plugin import _statwin

    own = [name for name in vars(_statwin.StatwinPlugin) if name.startswith("_command")]
    assert own == []
