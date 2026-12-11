"""Tests for the events window plugin, with a stubbed API and the real view builder."""

import dataclasses
import functools
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import TYPE_CHECKING, Any
from unittest.mock import MagicMock

import pytest

import aardwolf
from aardwolf.events.libs import (
    API_CP_MOBS,
    API_CP_STATUS,
    API_CP_VIEW,
    API_GQ_MOBS,
    API_GQ_STATUS,
    API_GQ_VIEW,
    API_QUEST_STATUS,
    API_QUEST_VIEW,
    EVENT_CP_VIEW_CHANGED,
    EVENT_GQ_VIEW_CHANGED,
    EVENT_QUEST_VIEW_CHANGED,
    EVENTS_HINTS,
    TIMER_NAME,
    TIMER_SECONDS,
)

if TYPE_CHECKING:
    from bastproxy.libs.webview import ViewBuilder

    from aardwolf.events.plugin._events import EventsPlugin

PLUGIN_ID = "plugins.aardwolf.events"
NOW = 1_000_000.0


def to_spans(text: str) -> list[dict[str, Any]]:
    """Convert colour codes with the core colour plugin's own tokenizer."""
    from bastproxy.plugins.core.colors.libs._spans import line_spans
    from bastproxy.plugins.core.colors.libs._tokenizer import tokenize

    return [dataclasses.asdict(span) for span in line_spans(tokenize(text))]


@functools.cache
def builder() -> "ViewBuilder":
    """A core ViewBuilder with the real colour conversion, made on first use."""
    from bastproxy.libs.webview import ViewBuilder

    return ViewBuilder(to_spans)


def visible(spans: list[dict[str, Any]]) -> str:
    """The text of spans."""
    return "".join(span["text"] for span in spans)


def plain_view(
    text: str, menu: list[dict[str, Any]] | None = None, badge: str | None = None
) -> dict[str, Any]:
    """A plugin view: one line of text."""
    return builder().view(builder().text(text), menu=menu, badge=badge)


class FakeApi:
    """A stand-in for the bastproxy API with the views of quest, cp and gq as data."""

    def __init__(self) -> None:
        self.settings: dict[str, object] = {}
        self.settings_added: list[tuple[Any, ...]] = []
        self.provider_adds: list[tuple[object, ...]] = []
        self.provider_kwargs: list[dict[str, object]] = []
        self.provider_accepts = True
        self.changes: list[tuple[str, str]] = []
        self.timers: list[tuple[str, Callable[..., Any], float]] = []
        self.missing: set[str] = set()
        self.quest_view: dict[str, Any] | None = None
        self.quest_status: dict[str, Any] = {"status": "none", "nextquest": None}
        self.cp_view: dict[str, Any] | None = None
        self.oncp: bool | None = False
        self.cantake: bool | None = None
        self.shtime: str | None = None
        self.cp_mobs: list[dict[str, Any]] = []
        self.gq_view: dict[str, Any] | None = None
        self.gq_mobs: list[dict[str, Any]] = []
        self.gq_joined = -1
        self.gq_started = False
        self.gq_declared: list[dict[str, Any]] = []
        self.calls: dict[str, list[dict[str, Any]]] = {}

    def _recorded(
        self, name: str, result: Callable[[], dict[str, Any] | None]
    ) -> Callable[..., dict[str, Any] | None]:
        def call(**kwargs: object) -> dict[str, Any] | None:
            self.calls.setdefault(name, []).append(kwargs)
            return result()

        return call

    def __call__(self, name: str) -> Callable[..., Any]:
        """Return the fake for an API name."""
        table: dict[str, Callable[..., Any]] = {
            "plugins.core.settings:setting.add": lambda *args: self.settings_added.append(args),
            "plugins.core.settings:setting.get": lambda pid, key: self.settings[key],
            "plugins.core.web:web.provider.add": self._provider_add,
            "plugins.core.web:web.provider.changed.raise": lambda pid, key: self.changes.append(
                (pid, key)
            ),
            "plugins.core.timers:timer.add": lambda *args: self.timers.append(args),
            "plugins.core.colors:colorcode.to.spans": to_spans,
            "libs.api:api.exists": lambda api: api not in self.missing,
            API_QUEST_VIEW: self._recorded(API_QUEST_VIEW, lambda: self.quest_view),
            API_QUEST_STATUS: lambda: dict(self.quest_status),
            API_CP_VIEW: self._recorded(API_CP_VIEW, lambda: self.cp_view),
            API_CP_STATUS: lambda: {
                "oncp": self.oncp,
                "cantake": self.cantake,
                "shtime": self.shtime,
            },
            API_CP_MOBS: lambda: list(self.cp_mobs),
            API_GQ_VIEW: self._recorded(API_GQ_VIEW, lambda: self.gq_view),
            API_GQ_MOBS: lambda: list(self.gq_mobs),
            API_GQ_STATUS: lambda: {
                "joined": self.gq_joined,
                "started": self.gq_started,
                "declared": list(self.gq_declared),
            },
        }
        return table[name]

    def _provider_add(self, *args: object, **kwargs: object) -> bool:
        self.provider_adds.append(args)
        self.provider_kwargs.append(kwargs)
        return self.provider_accepts


class Env:
    """The plugin under test with its fake API."""

    def __init__(self, plugin: "EventsPlugin", fake: FakeApi) -> None:
        self.plugin = plugin
        self.fake = fake

    def view(self) -> dict[str, Any] | None:
        """The view the plugin pushed last."""
        view = self.plugin._pushed
        if view is not None:
            from bastproxy.libs.webview import validate_view

            validate_view(view)
        return view

    def tabs(self) -> list[str]:
        """The ids of the tabs of the last view, Status first; none for no view."""
        view = self.view()
        if view is None:
            return []
        assert view["body"][0]["type"] == "tabs"
        return [tab["id"] for tab in view["body"][0]["tabs"]]

    def selected(self) -> str | None:
        """The selected tab of the last view."""
        view = self.view()
        assert view is not None
        selected: str | None = view["body"][0].get("selected")
        return selected

    def labels(self) -> dict[str, str]:
        """The visible label of each tab of the last view."""
        view = self.view()
        assert view is not None
        labels: dict[str, str] = {}
        for tab in view["body"][0]["tabs"]:
            label = tab["label"]
            labels[tab["id"]] = label if isinstance(label, str) else visible(label)
        return labels

    def badge(self) -> str:
        """The visible badge text of the last view."""
        view = self.view()
        assert view is not None
        return visible(view.get("badge", []))

    def body_text(self, tab: str) -> str:
        """The text of the lines of a tab of the last view."""
        view = self.view()
        assert view is not None
        for item in view["body"][0]["tabs"]:
            if item["id"] == tab:
                return " ".join(
                    visible(line["spans"])
                    for node in item["body"]
                    if node["type"] == "text"
                    for line in node["lines"]
                )
        raise AssertionError(tab)

    def set_quest(self, text: str | None, status: str, nextquest: float | None = None) -> None:
        """Set what quest shows."""
        self.fake.quest_view = None if text is None else plain_view(text)
        self.fake.quest_status = {"status": status, "nextquest": nextquest}

    def set_cp(
        self,
        text: str | None,
        mobs: int = 0,
        menu: list[dict[str, Any]] | None = None,
        badge: str | None = None,
    ) -> None:
        """Set what cp shows; a text means a campaign."""
        self.fake.cp_view = None if text is None else plain_view(text, menu, badge)
        self.fake.oncp = text is not None and mobs >= 0
        self.fake.cp_mobs = [{"name": f"mob {i}"} for i in range(mobs)]

    def set_gq(self, text: str | None, kills: tuple[int, ...] = (), joined: int = 12) -> None:
        """Set what gq shows; a text with ``joined`` -1 is a gquest declared and not joined."""
        self.fake.gq_view = None if text is None else plain_view(text)
        self.fake.gq_mobs = [{"num": num} for num in kills]
        self.fake.gq_joined = -1 if text is None else joined
        self.fake.gq_declared = (
            [{"gqnum": 12, "lowlev": "10", "highlev": "60"}]
            if text is not None and joined < 0
            else []
        )

    def baseline(self) -> None:
        """Build once, so the tabs of the next build are compared with this one."""
        self.plugin._refresh()

    def lines(self, tab: str = "status") -> list[str]:
        """The lines of a tab of the last view."""
        view = self.view()
        assert view is not None
        for item in view["body"][0]["tabs"]:
            if item["id"] == tab:
                return [
                    visible(line["spans"])
                    for node in item["body"]
                    if node["type"] == "text"
                    for line in node["lines"]
                ]
        raise AssertionError(tab)

    def quest_changed(self) -> None:
        """Run the quest view changed callback."""
        self.plugin._eventcb_view_changed()

    def cp_changed(self) -> None:
        """Run the cp view changed callback."""
        self.plugin._eventcb_view_changed()

    def gq_changed(self) -> None:
        """Run the gq view changed callback."""
        self.plugin._eventcb_view_changed()


DEFAULT_SETTINGS: dict[str, object] = {
    "quest_avail_colour": "@x000",
    "quest_avail_bg_colour": "@z001",
    "cp_mobdead_colour": "@R",
    "cp_notlevel_colour": "@C",
    "numbermobs": False,
}


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Env]:
    """Build an EventsPlugin with a fake API, after load."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from aardwolf.events.plugin import _events

    fake = FakeApi()
    fake.settings = dict(DEFAULT_SETTINGS)
    plugin = _events.EventsPlugin.__new__(_events.EventsPlugin)
    plugin.plugin_id = PLUGIN_ID
    plugin.api = MagicMock(side_effect=fake)
    monkeypatch.setattr(plugin, "_now", lambda: NOW)
    plugin._phook_init_plugin()
    plugin._phook_initialize()
    yield Env(plugin, fake)


def registered(callback: Callable[..., Any]) -> set[str]:
    """The events a callback is registered to."""
    return {reg["event_name"] for reg in callback.event_registration}  # type: ignore[attr-defined]


def test_plugin_is_discovered(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The loader's discovery finds the plugin without errors."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from bastproxy.libs.plugins.imputils import find_packages_and_plugins

    result = find_packages_and_plugins(Path(aardwolf.__file__).resolve().parent, "aardwolf.")
    assert not result.errors
    assert "aardwolf.events" in {p["plugin_id"] for p in result.plugins}


def test_after_load_adds_the_settings(env: Env) -> None:
    """after_load adds the five settings with the old defaults."""
    added = {args[1]: args[2:4] for args in env.fake.settings_added}
    assert added == {
        "quest_avail_colour": ("@x000", str),
        "quest_avail_bg_colour": ("@z001", str),
        "cp_mobdead_colour": ("@R", str),
        "cp_notlevel_colour": ("@C", str),
        "numbermobs": (False, bool),
    }
    assert {args[0] for args in env.fake.settings_added} == {PLUGIN_ID}


def test_after_load_registers_the_provider_and_the_timer(env: Env) -> None:
    """The provider is a view with the hints, and a timer refreshes it every 30 seconds."""
    assert env.fake.provider_adds == [(PLUGIN_ID, "events", env.plugin._provider_events)]
    assert env.fake.provider_kwargs == [{"kind": "view", "hints": EVENTS_HINTS}]
    assert TIMER_SECONDS == 30
    assert env.fake.timers == [(TIMER_NAME, env.plugin._timer_refresh, 30)]
    assert EVENTS_HINTS["open_on_change"] is True
    assert EVENTS_HINTS["empty"] == "No events"
    assert EVENTS_HINTS["title"] == "Events"


def test_the_hints_pass_the_core_check(env: Env) -> None:
    """The hints are accepted by the core web plugin's check."""
    from bastproxy.plugins.core.web.libs._store import read_hints

    assert read_hints(EVENTS_HINTS) == EVENTS_HINTS


def test_the_plugin_listens_to_the_views_and_its_settings(env: Env) -> None:
    """One callback listens to the three view events and the settings; no other callback is."""
    plugin = env.plugin
    assert registered(plugin._eventcb_view_changed) == {
        EVENT_QUEST_VIEW_CHANGED,
        EVENT_CP_VIEW_CHANGED,
        EVENT_GQ_VIEW_CHANGED,
        *(f"ev_{{plugin_id}}_var_{name}_modified" for name in DEFAULT_SETTINGS),
    }
    for name in ("_eventcb_gq_view_changed", "_eventcb_cp_mobsorig", "_eventcb_quest_comp"):
        assert not hasattr(plugin, name)


def test_the_status_tab_is_there_when_nothing_is_known(env: Env) -> None:
    """With no activity the window is the Status tab alone, with three lines, and is pushed."""
    env.baseline()
    assert env.tabs() == ["status"]
    assert env.selected() == "status"
    assert env.labels() == {"status": "Status"}
    assert env.lines() == [
        "Quest: not known",
        "",
        "Campaign: you may not take one yet",
        "",
        "GQ: none declared",
    ]
    assert env.plugin._provider_events() == env.view()
    assert len(env.fake.changes) == 1


def test_the_status_lines_say_not_known_without_the_status_apis(env: Env) -> None:
    """A plugin that is not loaded gives not known on its Status line."""
    env.fake.missing = {API_QUEST_STATUS, API_CP_STATUS, API_GQ_STATUS}
    env.baseline()
    assert env.lines() == ["Quest: not known", "", "Campaign: not known", "", "GQ: not known"]
    env.fake.oncp = None
    env.fake.missing = set()
    env.baseline()
    assert env.lines()[2] == "Campaign: not known"


def test_the_status_lines_follow_the_activities(env: Env) -> None:
    """The Status tab shows the quest time, the campaign and the declared gquest."""
    env.set_quest("Next quest: 5 m", "waiting", NOW + 300)
    env.fake.cantake = False
    env.fake.shtime = "3m 4s"
    env.set_gq("GQuest Available", joined=-1)
    env.baseline()
    assert env.lines() == [
        "Quest: next in 5 m",
        "",
        "Campaign: you can take one in 3m 4s",
        "",
        "GQ: declared, can join: GQuest 12, levels 10 to 60",
    ]


def test_the_quest_tab_is_only_there_while_on_a_quest(env: Env) -> None:
    """Available and waiting quests show on the Status tab only; active and killed have a tab."""
    for status in ("none", "available", "waiting"):
        env.set_quest("Quest view", status, NOW + 300)
        env.baseline()
        assert env.tabs() == ["status"]
    env.set_quest("Target: a rat", "active")
    env.baseline()
    assert env.tabs() == ["status", "quest"]
    env.set_quest("Quest Complete - Hand it in", "killed")
    env.baseline()
    assert env.tabs() == ["status", "quest"]


def test_a_new_quest_selects_the_quest_tab(env: Env) -> None:
    """A quest taken, with no Quest tab before, selects it."""
    env.set_cp("campaign", mobs=2)
    env.baseline()
    assert env.selected() == "status"
    env.set_quest("Target: a rat", "active")
    env.quest_changed()
    assert env.tabs() == ["status", "quest", "cp"]
    assert env.selected() == "quest"


def test_a_killed_quest_first_seen_selects_the_quest_tab(env: Env) -> None:
    """A quest first seen as killed makes the tab appear, so it is selected."""
    env.baseline()
    env.set_quest("Quest Complete - Hand it in", "killed")
    env.quest_changed()
    assert env.tabs() == ["status", "quest"]
    assert env.selected() == "quest"


def test_a_killed_target_does_not_move_the_focus(env: Env) -> None:
    """Active to killed is no new tab: the selected tab stays."""
    env.baseline()
    env.set_quest("Target: a rat", "active")
    env.set_gq("gq")
    env.quest_changed()
    assert env.selected() == "quest"
    env.set_cp("campaign", mobs=1)
    env.cp_changed()
    assert env.selected() == "cp"
    env.set_quest("Quest Complete - Hand it in", "killed")
    env.quest_changed()
    assert env.selected() == "cp"


def test_the_first_build_selects_nothing_new(env: Env) -> None:
    """Nothing counts as new on the first build: the Status tab is selected."""
    env.set_quest("Target: a rat", "active")
    env.set_cp("campaign", mobs=2)
    env.set_gq("gq")
    env.baseline()
    assert env.tabs() == ["status", "quest", "cp", "gq"]
    assert env.selected() == "status"


def test_the_quest_tab_is_first_then_tabs_in_arrival_order(env: Env) -> None:
    """After Status, Quest is first even when it comes last; CP and GQ keep their arrival order."""
    env.baseline()
    env.set_gq("gq")
    env.gq_changed()
    env.set_cp("campaign", mobs=1)
    env.cp_changed()
    assert env.tabs() == ["status", "gq", "cp"]
    env.set_quest("Target: a rat", "active")
    env.quest_changed()
    assert env.tabs() == ["status", "quest", "gq", "cp"]


def test_a_finished_quest_takes_its_tab_away(env: Env) -> None:
    """When the quest is handed in the tab goes and Status shows the next quest time."""
    env.set_quest("Quest Complete - Hand it in", "killed")
    env.baseline()
    env.quest_changed()
    env.set_quest("Next quest: 30 m", "waiting", NOW + 1800)
    env.quest_changed()
    assert env.tabs() == ["status"]
    assert env.selected() == "status"
    assert env.lines()[0] == "Quest: next in 30 m"


def test_a_user_pick_stands_until_a_tab_appears_or_goes(env: Env) -> None:
    """An update that adds and removes no tab leaves the selected value as it was."""
    env.baseline()
    env.set_quest("Target: a rat", "active")
    env.quest_changed()
    env.set_cp("campaign", mobs=3)
    env.cp_changed()
    assert env.selected() == "cp"
    env.set_cp("campaign", mobs=2)
    env.cp_changed()
    env.quest_changed()
    env.plugin._timer_refresh()
    assert env.selected() == "cp"


def test_timer_pushes_only_when_the_view_changed(env: Env) -> None:
    """The timer pushes the view when the minutes of the label changed, else not."""
    env.set_quest("Next quest: 5 m", "waiting", NOW + 300)
    env.plugin._timer_refresh()
    assert len(env.fake.changes) == 1
    env.plugin._timer_refresh()
    assert len(env.fake.changes) == 1
    env.plugin._now = lambda: NOW + 60  # type: ignore[method-assign]
    env.plugin._timer_refresh()
    assert len(env.fake.changes) == 2
    assert env.fake.changes[-1] == (PLUGIN_ID, "events")
    assert env.badge() == "Events Q:4 m"


def test_the_provider_is_not_told_when_it_was_refused(env: Env) -> None:
    """A provider the web plugin refused is not told about changes."""
    env.plugin._provider_added = False
    env.set_quest("Next quest: 5 m", "waiting", NOW + 300)
    env.quest_changed()
    assert env.fake.changes == []


def test_cp_tab_present_on_a_campaign(env: Env) -> None:
    """The CP tab shows while on a campaign, labelled with the mobs left."""
    env.set_quest("Next quest: 5 m", "waiting", NOW + 300)
    env.set_cp("campaign", mobs=3)
    env.cp_changed()
    assert env.tabs() == ["status", "cp"]
    assert env.labels()["cp"] == "CP: 3"
    assert env.body_text("cp") == "campaign"
    assert env.lines()[2] == "Campaign: on a campaign"


def test_no_cp_tab_off_a_campaign(env: Env) -> None:
    """Off a campaign cp's can-take view makes no tab, and the Status line says so."""
    env.set_quest("Next quest: 5 m", "waiting", NOW + 300)
    env.fake.cp_view = plain_view("You can take a campaign")
    env.fake.oncp = False
    env.fake.cantake = True
    env.cp_changed()
    assert env.tabs() == ["status"]
    assert env.lines()[2] == "Campaign: you can take one at this level"


def test_cp_label_follows_a_kill(env: Env) -> None:
    """The CP label counts the mobs left, so a kill changes it."""
    env.set_quest("Next quest: 5 m", "waiting", NOW + 300)
    env.set_cp("campaign", mobs=3)
    env.cp_changed()
    pushed = len(env.fake.changes)
    env.set_cp("campaign", mobs=2)
    env.cp_changed()
    assert env.labels()["cp"] == "CP: 2"
    assert len(env.fake.changes) == pushed + 1


def test_cp_view_changed_pushes_a_change(env: Env) -> None:
    """A changed campaign view is pushed; the same view again is not."""
    env.set_quest("Next quest: 5 m", "waiting", NOW + 300)
    env.set_cp("campaign: 3 left", mobs=3)
    env.cp_changed()
    assert len(env.fake.changes) == 1
    env.cp_changed()
    assert len(env.fake.changes) == 1
    env.set_cp("campaign: 2 left", mobs=3)
    env.cp_changed()
    assert len(env.fake.changes) == 2


def test_taking_a_campaign_selects_the_cp_tab(env: Env) -> None:
    """A campaign taken makes its tab appear, and selects it."""
    env.baseline()
    env.set_quest("Target: a rat", "active")
    env.quest_changed()
    env.set_cp("campaign", mobs=3)
    assert env.selected() == "quest"
    env.cp_changed()
    assert env.selected() == "cp"


def test_campaign_end_removes_the_cp_tab(env: Env) -> None:
    """A campaign that ends takes its tab away, and the focus goes to Status."""
    env.baseline()
    env.set_cp("campaign", mobs=3)
    env.cp_changed()
    assert env.tabs() == ["status", "cp"]
    assert env.selected() == "cp"
    env.set_cp(None)
    env.cp_changed()
    assert env.tabs() == ["status"]
    assert env.selected() == "status"


def test_removing_the_selected_tab_selects_the_first_activity_tab(env: Env) -> None:
    """When the selected tab goes the first open activity tab is selected, else Status."""
    env.baseline()
    env.set_quest("Target: a rat", "active")
    env.set_gq("gq")
    env.quest_changed()
    env.set_cp("campaign", mobs=3)
    env.cp_changed()
    assert env.selected() == "cp"
    env.set_cp(None)
    env.cp_changed()
    assert env.selected() == "quest"
    assert env.tabs() == ["status", "quest", "gq"]


def test_gq_joined_adds_and_selects_the_gq_tab(env: Env) -> None:
    """Joining a global quest adds the GQ tab, selects it and highlights the badge."""
    env.set_quest("Target: a rat", "active")
    env.baseline()
    env.set_gq("Joined GQuest 12")
    env.gq_changed()
    assert env.tabs() == ["status", "quest", "gq"]
    assert env.selected() == "gq"
    assert env.body_text("gq") == "Joined GQuest 12"
    assert env.badge() == "Quest: On"
    badge = env.view()["badge"]  # type: ignore[index]
    assert badge[0]["bg"] == 1
    assert env.lines()[4] == "GQ: joined GQuest 12, waiting for it to start"


def test_a_declared_gq_has_no_tab_but_the_highlight(env: Env) -> None:
    """A gquest declared and not joined shows on the Status tab and the badge, not as a tab."""
    env.set_quest("Target: a rat", "active")
    env.baseline()
    env.set_gq("GQuest Available", joined=-1)
    env.gq_changed()
    assert env.tabs() == ["status", "quest"]
    assert env.selected() == "status"
    assert env.lines()[4] == "GQ: declared, can join: GQuest 12, levels 10 to 60"
    assert env.view()["badge"][0]["bg"] == 1  # type: ignore[index]


def test_gq_available_while_joined_keeps_the_joined_body(env: Env) -> None:
    """A second gq declared while joined shows the same joined body, as gq builds it."""
    env.set_quest("Target: a rat", "active")
    env.set_gq("Joined GQuest 12", kills=(2, 1))
    env.gq_changed()
    before = env.body_text("gq")
    env.gq_changed()
    assert env.body_text("gq") == before == "Joined GQuest 12"


def test_gq_mobs_change_keeps_the_selection(env: Env) -> None:
    """A gquest update does not select the GQ tab again; the label sums the kills."""
    env.baseline()
    env.set_gq("Joined GQuest 12", kills=(2, 3))
    env.gq_changed()
    assert env.labels()["gq"] == "GQ: 5"
    env.set_cp("campaign", mobs=2)
    env.cp_changed()
    assert env.selected() == "cp"
    env.set_gq("Joined GQuest 12", kills=(1, 3))
    env.gq_changed()
    assert env.selected() == "cp"
    assert env.labels()["gq"] == "GQ: 4"


def test_gq_end_with_none_declared_removes_the_tab(env: Env) -> None:
    """When the global quest ends with none declared its tab goes."""
    env.baseline()
    env.set_gq("Joined GQuest 12")
    env.gq_changed()
    assert env.tabs() == ["status", "gq"]
    env.set_gq(None)
    env.gq_changed()
    assert env.tabs() == ["status"]
    assert env.selected() == "status"


def test_gq_end_with_another_declared_removes_the_tab(env: Env) -> None:
    """A global quest that ends while another is declared leaves the Status line only."""
    env.baseline()
    env.set_gq("Joined GQuest 12")
    env.gq_changed()
    env.set_gq("GQuest Available", joined=-1)
    env.gq_changed()
    assert env.tabs() == ["status"]
    assert env.lines()[4].startswith("GQ: declared, can join")


def test_no_gq_clears_the_highlight(env: Env) -> None:
    """With no gq view the badge has no highlight."""
    env.set_quest("Target: a rat", "active")
    env.set_gq("GQuest Available", joined=-1)
    env.gq_changed()
    assert env.view()["badge"][0]["bg"] == 1  # type: ignore[index]
    env.set_gq(None)
    env.gq_changed()
    view = env.view()
    assert view is not None
    assert visible(view["badge"]) == "Quest: On"
    assert view["badge"][0]["bg"] is None


def test_quest_available_body_uses_the_colour_settings(env: Env) -> None:
    """The quest view is asked for the colour of the two quest-available settings."""
    env.set_quest("You can quest again!", "available")
    env.fake.settings["quest_avail_colour"] = "@x015"
    env.fake.settings["quest_avail_bg_colour"] = "@z004"
    env.quest_changed()
    assert env.fake.calls[API_QUEST_VIEW][-1] == {"available_colour": "@x015@z004"}
    assert env.badge() == "Quest: Now"
    view = env.view()
    assert view is not None
    assert (view["badge"][0]["fg"], view["badge"][0]["bg"]) == (15, 4)
    env.set_gq("gq")
    env.gq_changed()
    assert env.fake.calls[API_GQ_VIEW][-1]["available_colour"] == "@x015@z004"


def test_numbermobs_setting_reaches_cp_and_gq(env: Env) -> None:
    """The numbermobs setting is passed to the cp and gq views."""
    env.set_cp("campaign", mobs=1)
    env.set_gq("gq")
    env.cp_changed()
    assert env.fake.calls[API_CP_VIEW][-1]["numbermobs"] is False
    assert env.fake.calls[API_GQ_VIEW][-1]["numbermobs"] is False
    env.fake.settings["numbermobs"] = True
    env.cp_changed()
    assert env.fake.calls[API_CP_VIEW][-1]["numbermobs"] is True
    assert env.fake.calls[API_GQ_VIEW][-1]["numbermobs"] is True


def test_dead_colour_setting_reaches_cp(env: Env) -> None:
    """The dead mob colour is passed to the cp view."""
    env.set_cp("campaign", mobs=1)
    env.cp_changed()
    assert env.fake.calls[API_CP_VIEW][-1]["dead_colour"] == "@R"
    env.fake.settings["cp_mobdead_colour"] = "@D"
    env.cp_changed()
    assert env.fake.calls[API_CP_VIEW][-1]["dead_colour"] == "@D"


def test_notlevel_colour_setting_reaches_cp(env: Env) -> None:
    """The not-this-level colour is passed to the cp view."""
    env.set_cp("campaign", mobs=1)
    env.cp_changed()
    assert env.fake.calls[API_CP_VIEW][-1]["notlevel_colour"] == "@C"
    env.fake.settings["cp_notlevel_colour"] = "@Y"
    env.cp_changed()
    assert env.fake.calls[API_CP_VIEW][-1]["notlevel_colour"] == "@Y"


def test_a_setting_change_pushes_a_change(env: Env) -> None:
    """A setting that shapes a body builds the view again and pushes the change."""
    env.set_cp("campaign", mobs=1)
    env.cp_changed()
    pushed = len(env.fake.changes)
    env.set_cp("campaign numbered", mobs=1)
    env.fake.settings["numbermobs"] = True
    env.plugin._eventcb_view_changed()
    assert len(env.fake.changes) == pushed + 1


def test_cp_noexp_menu_and_badge_are_carried(env: Env) -> None:
    """The campaign view's noexp menu and badge are in the events view, the badge last."""
    menu = [builder().menu_item("Auto noexp", "#bp.aardwolf.noexp.set", ["auto", "true"])]
    env.set_quest("Target: a rat", "active")
    env.set_cp("campaign", mobs=1, menu=menu, badge="@RNOEXP")
    env.cp_changed()
    view = env.view()
    assert view is not None
    assert view["menu"] == menu
    assert env.badge() == "Quest: On NOEXP"


def test_the_noexp_menu_is_carried_off_a_campaign(env: Env) -> None:
    """Off a campaign the noexp chip stays on the window, which has the quest tab."""
    menu = [builder().menu_item("Auto noexp", "#bp.aardwolf.noexp.set", ["auto", "true"])]
    env.set_quest("Target: a rat", "active")
    env.fake.cp_view = plain_view("You can take a campaign", menu=menu, badge="@RNOEXP")
    env.fake.oncp = False
    env.quest_changed()
    view = env.view()
    assert view is not None
    assert view["menu"] == menu
    assert env.badge() == "Quest: On NOEXP"


def test_a_missing_foreign_api_means_no_tab(env: Env) -> None:
    """A plugin that is not loaded gives no tab, and no error."""
    env.set_quest("Target: a rat", "active")
    env.set_cp("campaign", mobs=1)
    env.set_gq("gq")
    env.fake.missing = {API_QUEST_VIEW, API_QUEST_STATUS, API_CP_VIEW, API_GQ_VIEW}
    env.plugin._eventcb_view_changed()
    assert env.tabs() == ["status"]
    env.fake.missing = {API_CP_MOBS, API_GQ_MOBS}
    env.plugin._eventcb_view_changed()
    assert env.tabs() == ["status", "quest", "cp", "gq"]
    assert env.labels() == {"status": "Status", "quest": "Quest", "cp": "CP", "gq": "GQ"}


def test_one_tab_still_has_a_tabs_node(env: Env) -> None:
    """With the Status tab alone the view still has a tabs node, so the tab bar stays."""
    env.baseline()
    view = env.view()
    assert view is not None
    assert [node["type"] for node in view["body"]] == ["tabs"]
    assert view["body"][0]["selected"] == "status"


def test_the_highlight_follows_the_background_setting(env: Env) -> None:
    """The highlight is black on the quest-available background setting."""
    env.fake.settings["quest_avail_bg_colour"] = "@z004"
    env.set_quest("Target: a rat", "active")
    env.set_gq("GQuest Available")
    env.gq_changed()
    badge = env.view()["badge"]  # type: ignore[index]
    assert (badge[0]["fg"], badge[0]["bg"]) == (0, 4)
