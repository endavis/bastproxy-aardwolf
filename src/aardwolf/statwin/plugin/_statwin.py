"""Aardwolf statwin plugin: the character's stats and recent events in one web client window."""

import functools
import sqlite3
from collections.abc import Callable
from typing import Any

from bastproxy.libs.logger import get_logger
from bastproxy.libs.webview import ViewBuilder
from bastproxy.plugins._baseplugin import BasePlugin, RegisterPluginHook

from aardwolf._libs.validate import int_validator

from ..libs import (
    API_EXISTS,
    API_GMCP_VALUE,
    API_STRIP,
    CALLBACK_PRIORITY,
    DB_TABS,
    DEFAULT_MAXITEMS,
    DEFAULT_SHOWWHICHGQS,
    EVENT_CP_COMP,
    EVENT_CP_FAILED,
    EVENT_DISCONNECT,
    EVENT_GQ_COMPLETED,
    EVENT_GQ_DONE,
    EVENT_GQ_WON,
    EVENT_LEVEL_GAIN,
    EVENT_MOBKILL,
    EVENT_QUEST_COMP,
    EVENT_QUEST_FAILED,
    EVENTS_GMCP,
    GMCP_PACKAGES,
    PROVIDER_STATS,
    SELECT_API,
    SETTING_MAXITEMS,
    SETTING_SHOWWHICHGQS,
    STATS_HINTS,
    TAB_CPS,
    TAB_GQS,
    TAB_KILLS,
    TAB_LEVELS,
    TAB_QUESTS,
    WEB_PROVIDER_ADD,
    WEB_PROVIDER_CHANGED,
    MalformedStatsError,
    TabContent,
    build_db_tab,
    build_placeholder_tab,
    build_placeholder_view,
    build_stats_tab,
    build_view,
    cps_tab,
    format_when,
    gqs_tab,
    have_all,
    kills_tab,
    levels_tab,
    quests_tab,
    stats_lines,
)

# the events that change a tab: statdb saves on each of them
TAB_EVENTS: dict[str, tuple[str, ...]] = {
    TAB_LEVELS: (EVENT_LEVEL_GAIN,),
    TAB_QUESTS: (EVENT_QUEST_COMP, EVENT_QUEST_FAILED),
    TAB_CPS: (EVENT_CP_COMP, EVENT_CP_FAILED),
    TAB_GQS: (EVENT_GQ_WON, EVENT_GQ_COMPLETED, EVENT_GQ_DONE),
    TAB_KILLS: (EVENT_MOBKILL,),
}


class StatwinPlugin(BasePlugin):
    """Offer the stats, the last levels, quests, CPs, GQs and kills of the character as a window."""

    @RegisterPluginHook("__init__")
    def _phook_init_plugin(self) -> None:
        """Nothing was pushed yet, and no database tab was built."""
        self._pushed: dict[str, Any] | None = None
        self._provider_added = False
        self._warned = False
        self._select_warned = False
        # True from a MUD disconnect until the next GMCP char data
        self._disconnected = False
        # the Stats tab as last built from good data
        self._stats_tab: dict[str, Any] | None = None
        # the database tabs that were built, by id
        self._tabs: dict[str, dict[str, Any]] = {}

    @RegisterPluginHook("after_load")
    def _phook_initialize(self) -> None:
        """Add the settings and the provider, and watch the GMCP data, the database events."""
        add = self.api("plugins.core.settings:setting.add")
        add(
            self.plugin_id,
            SETTING_MAXITEMS,
            DEFAULT_MAXITEMS,
            int,
            "the number of last items to show for each tab",
            validator=int_validator(1, 50),
        )
        add(
            self.plugin_id,
            SETTING_SHOWWHICHGQS,
            DEFAULT_SHOWWHICHGQS,
            int,
            "which gqs to show, 1 = all, 2 = won, 3 = not won",
            validator=int_validator(1, 3),
        )
        self._provider_added = bool(
            self.api(WEB_PROVIDER_ADD)(
                self.plugin_id,
                PROVIDER_STATS,
                self._provider_stats,
                kind="view",
                hints=STATS_HINTS,
            )
        )
        register = self.api("plugins.core.events:event.register")
        for event in EVENTS_GMCP:
            register(event, self._eventcb_char)
        register(EVENT_DISCONNECT, self._eventcb_disconnect)
        register(f"ev_{self.plugin_id}_var_{SETTING_MAXITEMS}_modified", self._eventcb_maxitems)
        register(
            f"ev_{self.plugin_id}_var_{SETTING_SHOWWHICHGQS}_modified",
            self._eventcb_showwhichgqs,
        )
        callbacks = {
            TAB_LEVELS: self._eventcb_levels,
            TAB_QUESTS: self._eventcb_quests,
            TAB_CPS: self._eventcb_cps,
            TAB_GQS: self._eventcb_gqs,
            TAB_KILLS: self._eventcb_kills,
        }
        for tab_id, events in TAB_EVENTS.items():
            for event in events:
                register(event, callbacks[tab_id], prio=CALLBACK_PRIORITY)
        # statdb may load after this plugin; its tabs can be built then
        register(f"ev_{SELECT_API.split(':')[0]}_loaded", self._eventcb_statdb_loaded)
        # character data cached before this plugin loaded: build the tabs now
        if have_all(self._char()):
            self._refresh()

    # helpers

    def _setting(self, name: str) -> object:
        """Return the value of a setting of the plugin."""
        return self.api("plugins.core.settings:setting.get")(self.plugin_id, name)

    def _maxitems(self) -> int:
        """Return the number of last items to show."""
        return int(str(self._setting(SETTING_MAXITEMS)))

    def _char(self) -> dict[str, object]:
        """Return the six cached GMCP packages, None for one that is not there."""
        get = self.api(API_GMCP_VALUE)
        return {package.split(".")[1]: get(package) for package in GMCP_PACKAGES}

    def _builder(self) -> ViewBuilder:
        """Return a view builder with the colour conversion of the colors plugin."""
        return ViewBuilder(self.api("plugins.core.colors:colorcode.to.spans"))

    def _select(self) -> Callable[[str, Any], list[dict[str, Any]]] | None:
        """Return the statdb select, None when the plugin that has it is not loaded."""
        if not self.api(API_EXISTS)(SELECT_API):
            return None
        return self.api(SELECT_API)

    def _set_command(self) -> str:
        """Return the command the GQ letters run."""
        return f"#bp.{self.plugin_id.removeprefix('plugins.')}.set"

    def _content(self, tab_id: str) -> TabContent | None:
        """Return the content of a database tab from the database, None when it is not built."""
        select = self._select()
        if select is None:
            return None
        strip = self.api(API_STRIP)
        maxitems = self._maxitems()
        builders: dict[str, Callable[[], TabContent | None]] = {
            TAB_LEVELS: functools.partial(levels_tab, select, maxitems, format_when),
            TAB_QUESTS: functools.partial(quests_tab, select, maxitems, strip, format_when),
            TAB_CPS: functools.partial(cps_tab, select, maxitems, strip, format_when),
            TAB_GQS: functools.partial(
                gqs_tab,
                select,
                maxitems,
                int(str(self._setting(SETTING_SHOWWHICHGQS))),
                strip,
                format_when,
                self._set_command(),
            ),
            TAB_KILLS: functools.partial(kills_tab, select, maxitems, strip),
        }
        return builders[tab_id]()

    def _build_tab(self, tab_id: str) -> None:
        """Build a database tab; the old one stays when there is nothing to show or no database."""
        try:
            content = self._content(tab_id)
        except sqlite3.Error as exc:
            if not self._select_warned:
                self._select_warned = True
                get_logger(self.plugin_id).warning(
                    "could not read the stats of %s: %s", tab_id, exc
                )
            return
        self._select_warned = False
        if content is None:
            return
        label = dict(DB_TABS)[tab_id]
        self._tabs[tab_id] = build_db_tab(self._builder(), tab_id, label, content)

    def _stats_node(self, builder: ViewBuilder) -> dict[str, Any] | None:
        """Return the Stats tab, None when there is no character data and never was."""
        char = self._char()
        if self._disconnected or not have_all(char):
            return None
        try:
            lines = stats_lines(char)
        except MalformedStatsError as exc:
            if not self._warned:
                self._warned = True
                get_logger(self.plugin_id).warning("the character data is not usable: %s", exc)
            return self._stats_tab
        self._warned = False
        self._stats_tab = build_stats_tab(builder, lines)
        return self._stats_tab

    def _build_missing(self) -> None:
        """Build the database tabs not built yet, once the character data is there.

        This covers loading mid-session with cached GMCP and no new char event, and statdb
        loading after this plugin.
        """
        if self._disconnected or not have_all(self._char()):
            return
        for tab_id, _ in DB_TABS:
            if tab_id not in self._tabs:
                self._build_tab(tab_id)

    def _build(self) -> dict[str, Any]:
        """Build the view: the placeholder until there is something to show."""
        self._build_missing()
        builder = self._builder()
        stats = self._stats_node(builder)
        if stats is None and not self._tabs:
            return build_placeholder_view(builder)
        tabs = [stats or build_placeholder_tab(builder)]
        tabs.extend(self._tabs[tab_id] for tab_id, _ in DB_TABS if tab_id in self._tabs)
        return build_view(builder, tabs)

    def _provider_stats(self) -> dict[str, Any]:
        """The stats view."""
        return self._build()

    def _refresh(self) -> None:
        """Build the view and tell the web plugin when it changed."""
        view = self._build()
        if view == self._pushed:
            return
        self._pushed = view
        if self._provider_added:
            self.api(WEB_PROVIDER_CHANGED)(self.plugin_id, PROVIDER_STATS)

    # events

    def _eventcb_char(self) -> None:
        """The character data changed: build the Stats tab, and the tabs not built yet."""
        self._disconnected = False
        self._refresh()

    def _eventcb_statdb_loaded(self) -> None:
        """The statdb plugin loaded: build the tabs that need it."""
        self._refresh()

    def _eventcb_disconnect(self) -> None:
        """The MUD link dropped: the Stats tab shows the placeholder, the others stay."""
        self._disconnected = True
        self._refresh()

    def _rebuild(self, *tab_ids: str) -> None:
        """Build the tabs again and refresh the window."""
        for tab_id in tab_ids:
            self._build_tab(tab_id)
        self._refresh()

    def _eventcb_maxitems(self) -> None:
        """The number of last items changed: build every tab that was built again."""
        self._rebuild(*(tab_id for tab_id, _ in DB_TABS if tab_id in self._tabs))

    def _eventcb_showwhichgqs(self) -> None:
        """The GQs to show changed: build the GQs tab again, when it was built."""
        if TAB_GQS in self._tabs:
            self._rebuild(TAB_GQS)

    def _eventcb_levels(self) -> None:
        """A level or pup was saved."""
        self._rebuild(TAB_LEVELS)

    def _eventcb_quests(self) -> None:
        """A quest was completed or failed."""
        self._rebuild(TAB_QUESTS)

    def _eventcb_cps(self) -> None:
        """A campaign was completed or failed."""
        self._rebuild(TAB_CPS)

    def _eventcb_gqs(self) -> None:
        """A global quest ended."""
        self._rebuild(TAB_GQS)

    def _eventcb_kills(self) -> None:
        """A mob was killed."""
        self._rebuild(TAB_KILLS)
