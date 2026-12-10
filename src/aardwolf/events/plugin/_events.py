"""Aardwolf events plugin: show the quest, campaign and global quest as tabs of one window."""

import time
from typing import Any

from bastproxy.libs.webview import ViewBuilder
from bastproxy.plugins._baseplugin import BasePlugin, RegisterPluginHook
from bastproxy.plugins.core.events import RegisterToEvent

from ..libs import (
    API_CP_MOBS,
    API_CP_STATUS,
    API_CP_VIEW,
    API_GQ_MOBS,
    API_GQ_STATUS,
    API_GQ_VIEW,
    API_QUEST_STATUS,
    API_QUEST_VIEW,
    DEFAULT_AVAIL_BG_COLOUR,
    DEFAULT_AVAIL_COLOUR,
    DEFAULT_DEAD_COLOUR,
    DEFAULT_NOTLEVEL_COLOUR,
    EVENT_CP_VIEW_CHANGED,
    EVENT_GQ_VIEW_CHANGED,
    EVENT_QUEST_VIEW_CHANGED,
    EVENTS_HINTS,
    PROVIDER_EVENTS,
    SETTING_AVAIL_BG_COLOUR,
    SETTING_AVAIL_COLOUR,
    SETTING_DEAD_COLOUR,
    SETTING_NOTLEVEL_COLOUR,
    SETTING_NUMBERMOBS,
    STATUS_ACTIVE,
    STATUS_KILLED,
    STATUS_LABEL,
    STATUS_NONE,
    TAB_CP,
    TAB_GQ,
    TAB_QUEST,
    TAB_STATUS,
    TIMER_NAME,
    TIMER_SECONDS,
    WEB_PROVIDER_ADD,
    WEB_PROVIDER_CHANGED,
    badge_text,
    build_events_view,
    cp_label,
    cp_status_line,
    gq_label,
    gq_status_line,
    quest_label,
    quest_status_line,
    select_tab,
    status_view,
    update_order,
)

_SETTINGS: tuple[tuple[str, Any, type, str], ...] = (
    (
        SETTING_AVAIL_COLOUR,
        DEFAULT_AVAIL_COLOUR,
        str,
        "the colour code of the foreground of the quest available text",
    ),
    (
        SETTING_AVAIL_BG_COLOUR,
        DEFAULT_AVAIL_BG_COLOUR,
        str,
        "the colour code of the background of the quest available text",
    ),
    (
        SETTING_DEAD_COLOUR,
        DEFAULT_DEAD_COLOUR,
        str,
        "the colour code of a dead campaign mob",
    ),
    (
        SETTING_NOTLEVEL_COLOUR,
        DEFAULT_NOTLEVEL_COLOUR,
        str,
        "the colour code of a campaign level that is not the current level",
    ),
    (SETTING_NUMBERMOBS, False, bool, "number the mobs of the campaign and the global quest"),
)


class EventsPlugin(BasePlugin):
    """Offer the quest, campaign and global quest views as the tabs of one web window."""

    @RegisterPluginHook("__init__")
    def _phook_init_plugin(self) -> None:
        """Start on the Status tab, with no activity tab seen yet."""
        self._order: list[str] = []
        self._selected: str = TAB_STATUS
        # the last view that was pushed, to push only a change
        self._pushed: dict[str, Any] | None = None
        # the activity tabs of the last build, None before the first, to find a tab that appeared
        self._present: list[str] | None = None
        self._provider_added = False

    @RegisterPluginHook("after_load")
    def _phook_initialize(self) -> None:
        """Add the settings, the provider and the timer."""
        add_setting = self.api("plugins.core.settings:setting.add")
        for name, default, kind, description in _SETTINGS:
            add_setting(self.plugin_id, name, default, kind, description)
        self._provider_added = bool(
            self.api(WEB_PROVIDER_ADD)(
                self.plugin_id,
                PROVIDER_EVENTS,
                self._provider_events,
                kind="view",
                hints=EVENTS_HINTS,
            )
        )
        self.api("plugins.core.timers:timer.add")(TIMER_NAME, self._timer_refresh, TIMER_SECONDS)

    @staticmethod
    def _now() -> float:
        """Return the current time."""
        return time.time()

    def _setting(self, name: str) -> object:
        """Return the value of a setting of the plugin."""
        return self.api("plugins.core.settings:setting.get")(self.plugin_id, name)

    def _has(self, name: str) -> bool:
        """Return True when an API of another plugin exists."""
        return bool(self.api("libs.api:api.exists")(name))

    def _get_view(self, name: str, kwargs: dict[str, object]) -> dict[str, Any] | None:
        """Return the view of a plugin, or None when its API is not there."""
        if not self._has(name):
            return None
        view: dict[str, Any] | None = self.api(name)(**kwargs)
        return view

    def _quest_status(self) -> dict[str, Any]:
        """Return the quest status and next quest time, or no status without the plugin."""
        if not self._has(API_QUEST_STATUS):
            return {"status": STATUS_NONE, "nextquest": None}
        status: dict[str, Any] = self.api(API_QUEST_STATUS)()
        return status

    def _provider_events(self) -> dict[str, Any] | None:
        """The events view, or None when there is no tab."""
        return self._build()

    def _status_of(self, name: str) -> dict[str, Any] | None:
        """Return the status of the cp or gq plugin, or None when its API is not there."""
        if not self._has(name):
            return None
        status: dict[str, Any] = self.api(name)()
        return status

    def _build(self) -> dict[str, Any] | None:
        """Build the events view and keep the tab order and the selected tab.

        The Status tab is always first. The Quest, CP and GQ tabs are there only while that activity
        is on. A tab that was not in the previous build is selected; when the selected tab goes
        away, the first activity tab is selected, else Status.
        """
        now = self._now()
        builder = ViewBuilder(self.api("plugins.core.colors:colorcode.to.spans"))
        numbermobs = bool(self._setting(SETTING_NUMBERMOBS))
        avail = f"{self._setting(SETTING_AVAIL_COLOUR)}{self._setting(SETTING_AVAIL_BG_COLOUR)}"
        status = self._quest_status()
        quest_status = str(status.get("status", STATUS_NONE))
        cp_status = self._status_of(API_CP_STATUS)
        gq_status = self._status_of(API_GQ_STATUS)
        views: dict[str, dict[str, Any]] = {}
        quest = self._get_view(API_QUEST_VIEW, {"available_colour": avail})
        if quest is not None and quest_status in (STATUS_ACTIVE, STATUS_KILLED):
            views[TAB_QUEST] = quest
        cp = self._get_view(
            API_CP_VIEW,
            {
                "numbermobs": numbermobs,
                "dead_colour": str(self._setting(SETTING_DEAD_COLOUR)),
                "notlevel_colour": str(self._setting(SETTING_NOTLEVEL_COLOUR)),
            },
        )
        if cp is not None and cp_status is not None and cp_status.get("oncp") is True:
            views[TAB_CP] = cp
        gq = self._get_view(API_GQ_VIEW, {"numbermobs": numbermobs, "available_colour": avail})
        if gq is not None and gq_status is not None and int(gq_status.get("joined", -1)) >= 0:
            views[TAB_GQ] = gq
        present = [ident for ident in (TAB_QUEST, TAB_CP, TAB_GQ) if ident in views]
        self._order = update_order(self._order, present)
        self._selected = select_tab(self._selected, self._present, self._order)
        self._present = list(self._order)
        status_tab: dict[str, Any] = {
            "id": TAB_STATUS,
            "label": STATUS_LABEL,
            "view": status_view(
                builder,
                quest_status_line(quest_status, status.get("nextquest"), now, avail),
                cp_status_line(cp_status),
                gq_status_line(gq_status),
            ),
        }
        tabs: list[dict[str, Any]] = [status_tab]
        tabs.extend(
            {
                "id": ident,
                "label": self._label(builder, ident, status, now, avail),
                "view": views[ident],
            }
            for ident in self._order
        )
        badge = badge_text(
            quest_status,
            status.get("nextquest"),
            now,
            gq is not None,
            avail,
            str(self._setting(SETTING_AVAIL_BG_COLOUR)),
        )
        return build_events_view(
            builder,
            tabs,
            self._selected,
            menu=cp.get("menu") if cp else None,
            badge=badge,
            extra_badge=cp.get("badge") if cp else None,
        )

    def _label(
        self,
        builder: ViewBuilder,
        ident: str,
        status: dict[str, Any],
        now: float,
        avail: str,
    ) -> str | list[dict[str, Any]]:
        """Return the label of a tab."""
        if ident == TAB_QUEST:
            return quest_label(
                builder,
                str(status.get("status", STATUS_NONE)),
                status.get("nextquest"),
                now,
                avail,
            )
        if ident == TAB_CP:
            return cp_label(len(self.api(API_CP_MOBS)()) if self._has(API_CP_MOBS) else None)
        return gq_label(self.api(API_GQ_MOBS)() if self._has(API_GQ_MOBS) else [])

    def _refresh(self) -> None:
        """Build the view and tell the web plugin when it changed."""
        view = self._build()
        if view == self._pushed:
            return
        self._pushed = view
        if self._provider_added:
            self.api(WEB_PROVIDER_CHANGED)(self.plugin_id, PROVIDER_EVENTS)

    def _timer_refresh(self) -> None:
        """The timer fired: the quest time in the label and the badge may have changed."""
        self._refresh()

    @RegisterToEvent(event_name=EVENT_QUEST_VIEW_CHANGED)
    @RegisterToEvent(event_name=EVENT_CP_VIEW_CHANGED)
    @RegisterToEvent(event_name=EVENT_GQ_VIEW_CHANGED)
    @RegisterToEvent(event_name=f"ev_{{plugin_id}}_var_{SETTING_AVAIL_COLOUR}_modified")
    @RegisterToEvent(event_name=f"ev_{{plugin_id}}_var_{SETTING_AVAIL_BG_COLOUR}_modified")
    @RegisterToEvent(event_name=f"ev_{{plugin_id}}_var_{SETTING_DEAD_COLOUR}_modified")
    @RegisterToEvent(event_name=f"ev_{{plugin_id}}_var_{SETTING_NOTLEVEL_COLOUR}_modified")
    @RegisterToEvent(event_name=f"ev_{{plugin_id}}_var_{SETTING_NUMBERMOBS}_modified")
    def _eventcb_view_changed(self) -> None:
        """What a tab shows changed, or a setting that shapes it: build the view again."""
        self._refresh()
