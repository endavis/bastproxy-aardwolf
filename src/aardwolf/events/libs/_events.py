"""Constants and pure helpers of the events window plugin. No bastproxy imports."""

import math
from collections.abc import Mapping, Sequence
from typing import Any, Protocol

# the web plugin APIs, used by name
WEB_PROVIDER_ADD = "plugins.core.web:web.provider.add"
WEB_PROVIDER_CHANGED = "plugins.core.web:web.provider.changed.raise"
PROVIDER_EVENTS = "events"
# display hints for socket clients
EVENTS_HINTS: dict[str, Any] = {
    "title": "Events",
    "open_on_change": True,
    "empty": "No events",
}

# the APIs and events of the plugins whose views make the tabs; declared here, not imported
API_QUEST_VIEW = "plugins.aardwolf.quest:view.get"
API_QUEST_STATUS = "plugins.aardwolf.quest:status.get"
API_CP_VIEW = "plugins.aardwolf.cp:view.get"
API_CP_ONCP = "plugins.aardwolf.cp:oncp"
API_CP_STATUS = "plugins.aardwolf.cp:status.get"
API_CP_MOBS = "plugins.aardwolf.cp:mobs.left.get"
API_GQ_VIEW = "plugins.aardwolf.gq:view.get"
API_GQ_MOBS = "plugins.aardwolf.gq:mobs.left.get"
API_GQ_STATUS = "plugins.aardwolf.gq:status.get"
EVENT_QUEST_VIEW_CHANGED = "ev_plugins.aardwolf.quest_view_changed"
EVENT_CP_VIEW_CHANGED = "ev_plugins.aardwolf.cp_view_changed"
EVENT_GQ_VIEW_CHANGED = "ev_plugins.aardwolf.gq_view_changed"

# the tab ids; Status is always first, the others follow in the order they are first given
TAB_STATUS = "status"
STATUS_LABEL = "Status"
TAB_QUEST = "quest"
TAB_CP = "cp"
TAB_GQ = "gq"

# the quest statuses ``plugins.aardwolf.quest:status.get`` returns
STATUS_NONE = "none"
STATUS_AVAILABLE = "available"
STATUS_WAITING = "waiting"
STATUS_ACTIVE = "active"
STATUS_KILLED = "killed"

# the settings: name -> (default, description)
SETTING_AVAIL_COLOUR = "quest_avail_colour"
SETTING_AVAIL_BG_COLOUR = "quest_avail_bg_colour"
SETTING_DEAD_COLOUR = "cp_mobdead_colour"
SETTING_NOTLEVEL_COLOUR = "cp_notlevel_colour"
SETTING_NUMBERMOBS = "numbermobs"
DEFAULT_AVAIL_COLOUR = "@x000"
DEFAULT_AVAIL_BG_COLOUR = "@z001"
DEFAULT_DEAD_COLOUR = "@R"
DEFAULT_NOTLEVEL_COLOUR = "@C"

TIMER_NAME = "events_refresh"
# the quest time in a label and the badge changes by the minute: look twice a minute
TIMER_SECONDS = 30

# a badge is highlighted while a global quest is on: black text on the quest-available background
HIGHLIGHT_TEXT_COLOUR = "@x000"
PLAIN_COLOUR = "@w"

# the limits of ``convert_time``, in seconds: weeks from 6.5 days, days from 23.5 hours, hours from
# 59.5 minutes, minutes from 59.5 seconds
_SECONDS_PER = {"w": 604800, "d": 86400, "h": 3600, "m": 60, "s": 1}
_LIMITS = (("w", 561600), ("d", 84600), ("h", 3570), ("m", 59.5))


class _ViewBuilder(Protocol):
    """The part of the core ViewBuilder the events view uses."""

    def spans(self, text: str, /) -> list[dict[str, Any]]:
        """The spans of one line of text."""
        ...

    def text(self, *lines: str) -> dict[str, Any]:
        """A text node; each argument is one line."""
        ...

    def tab(
        self, _ident: str, _label: str | Sequence[Mapping[str, Any]], /, *body: Mapping[str, Any]
    ) -> dict[str, Any]:
        """One tab of a tabs node."""
        ...

    def tabs(self, *tabs: Mapping[str, Any], selected: str | None = None) -> dict[str, Any]:
        """A tabs node."""
        ...

    def view(
        self,
        *body: Mapping[str, Any],
        menu: Sequence[Mapping[str, Any]] | None = None,
        badge: str | None = None,
    ) -> dict[str, Any]:
        """The root of a view."""
        ...


def convert_time(seconds: float) -> str:
    """Return a time as the original plugin showed it: ``5 m``, ``2 h``, ``-3 s``.

    Weeks from 6.5 days, days from 23.5 hours, hours from 59.5 minutes, minutes from 59.5
    seconds, else seconds; the number rounds half away from zero; a negative time has a ``-``.
    """
    size = abs(seconds)
    unit = "s"
    for name, limit in _LIMITS:
        if size >= limit:
            unit = name
            break
    number = math.floor(size / _SECONDS_PER[unit] + 0.5)
    sign = "-" if seconds < 0 and number else ""
    return f"{sign}{number} {unit}"


def _remaining(nextquest: float | None, now: float) -> str | None:
    """Return the time to the next quest as text, or None when it is not known."""
    if nextquest is None:
        return None
    return convert_time(nextquest - now)


def quest_label(
    builder: _ViewBuilder,
    status: str,
    nextquest: float | None,
    now: float,
    available_colour: str,
) -> str | list[dict[str, Any]]:
    """Return the label of the Quest tab: text, or spans when part of it is coloured."""
    if status == STATUS_AVAILABLE:
        return builder.spans(f"Quest{available_colour} Now ")
    if status == STATUS_KILLED:
        return "Quest: Comp"
    if status == STATUS_WAITING:
        remaining = _remaining(nextquest, now)
        if remaining is not None:
            return f"Quest: {remaining}"
    return "Quest"


def cp_label(mobs: int | None) -> str:
    """Return the label of the CP tab, with the number of mobs left when it is known."""
    return "CP" if mobs is None else f"CP: {mobs}"


def gq_label(mobs: Sequence[Mapping[str, Any]]) -> str:
    """Return the label of the GQ tab, with the kills left when the mobs are known."""
    if not mobs:
        return "GQ"
    return f"GQ: {sum(int(mob.get('num') or 0) for mob in mobs)}"


def badge_text(
    status: str,
    nextquest: float | None,
    now: float,
    gq_present: bool,
    available_colour: str,
    background: str,
) -> str | None:
    """Return the colour-coded status text of the window's title bar, or None for no badge.

    The text is the quest status; while a global quest is on it is highlighted, black on
    ``background`` (the quest-available background colour), and with no quest text the highlight
    says ``Events``. ``available_colour`` is the foreground and background of the available text.
    """
    colour = f"{HIGHLIGHT_TEXT_COLOUR}{background}" if gq_present else PLAIN_COLOUR
    if status == STATUS_AVAILABLE:
        return f"{colour if gq_present else available_colour}Quest: Now"
    if status == STATUS_ACTIVE:
        return f"{colour}Quest: On"
    if status == STATUS_KILLED:
        return f"{colour}Event Q:C"
    if status == STATUS_WAITING:
        return f"{colour}Events Q:{_remaining(nextquest, now) or '-'}"
    return f"{colour}Events" if gq_present else None


def tab_body(view: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Return the nodes of a tab from a plugin's view: header lines, the body, footer lines."""
    nodes: list[dict[str, Any]] = []
    if view.get("header"):
        nodes.append({"type": "text", "lines": list(view["header"])})
    nodes.extend(view.get("body", []))
    if view.get("footer"):
        nodes.append({"type": "text", "lines": list(view["footer"])})
    return nodes


def update_order(current: Sequence[str], present: Sequence[str]) -> list[str]:
    """Return the tab order: the tabs still present, then new ones as they arrived; Quest first."""
    kept = [ident for ident in current if ident in present]
    order = kept + [ident for ident in present if ident not in kept]
    if TAB_QUEST in order:
        order.remove(TAB_QUEST)
        order.insert(0, TAB_QUEST)
    return order


def select_tab(selected: str, before: Sequence[str] | None, order: Sequence[str]) -> str:
    """Return the tab to select after a build.

    ``before`` is the activity tabs of the previous build, None on the first build, when no tab
    counts as new. A tab that was not there before selects itself (the first of ``order`` when
    several are new). Otherwise ``selected`` stays when it is Status or still a tab; a selected
    tab that is gone gives the first of ``order``, else Status.
    """
    if before is not None:
        for ident in order:
            if ident not in before:
                return ident
    if selected == TAB_STATUS or selected in order:
        return selected
    return order[0] if order else TAB_STATUS


def _escape(value: object) -> str:
    """Return MUD text with its ``@`` doubled so it cannot add colour codes."""
    return str(value).replace("@", "@@")


def quest_status_line(
    status: str, nextquest: float | None, now: float, available_colour: str
) -> str:
    """Return the Quest line of the Status tab."""
    if status == STATUS_AVAILABLE:
        text = f"{available_colour}available now{PLAIN_COLOUR}"
    elif status == STATUS_WAITING:
        remaining = _remaining(nextquest, now)
        text = "waiting, time not known" if remaining is None else f"next in {remaining}"
    elif status == STATUS_ACTIVE:
        text = "on a quest"
    elif status == STATUS_KILLED:
        text = "target killed, hand it in"
    else:
        text = "not known"
    return f"Quest: {text}"


def cp_status_line(status: Mapping[str, Any] | None) -> str:
    """Return the Campaign line of the Status tab from ``cp:status.get`` (None: no plugin)."""
    if status is None or status.get("oncp") is None:
        text = "not known"
    elif status["oncp"]:
        text = "on a campaign" + (", you can take another" if status.get("cantake") else "")
    elif status.get("cantake"):
        text = "you can take one at this level"
    elif status.get("shtime"):
        text = f"you can take one in {_escape(status['shtime'])}"
    else:
        text = "you may not take one yet"
    return f"Campaign: {text}"


def gq_status_line(status: Mapping[str, Any] | None) -> str:
    """Return the GQuest line of the Status tab from ``gq:status.get`` (None: no plugin)."""
    if status is None:
        return "GQ: not known"
    joined = int(status.get("joined", -1))
    if joined >= 0:
        wait = "" if status.get("started") else ", waiting for it to start"
        return f"GQ: joined GQuest {joined}{wait}"
    declared = status.get("declared") or []
    if not declared:
        return "GQ: none declared"
    parts = []
    for item in declared:
        part = f"GQuest {item.get('gqnum')}"
        low, high = item.get("lowlev"), item.get("highlev")
        if low is not None and high is not None:
            part += f", levels {_escape(low)} to {_escape(high)}"
        parts.append(part)
    return f"GQ: declared, can join: {'; '.join(parts)}"


def status_view(builder: _ViewBuilder, quest: str, cp: str, gq: str) -> dict[str, Any]:
    """Return the view of the Status tab: the quest, campaign and global quest lines.

    The view format has no line spacing, so one empty line separates the quest from the campaign
    and the campaign from the global quest; there is none before the first or after the last.
    """
    return {"body": [builder.text(quest, "", cp, "", gq)]}


def build_events_view(
    builder: _ViewBuilder,
    tabs: Sequence[Mapping[str, Any]],
    selected: str | None,
    *,
    menu: Sequence[Mapping[str, Any]] | None = None,
    badge: str | None = None,
    extra_badge: Sequence[Mapping[str, Any]] | None = None,
) -> dict[str, Any] | None:
    """Return the events window as a view, or None when there is no tab.

    Each of ``tabs`` has an ``id``, a ``label`` (text or spans) and the ``view`` it shows, in the
    order they are drawn. The tabs node is always there, even for one tab, so the window's tab
    bar does not come and go. ``badge`` is colour-coded text; the ``extra_badge`` spans, from
    another view's badge, follow it.
    """
    if not tabs:
        return None
    nodes = [
        builder.tabs(
            *(builder.tab(tab["id"], tab["label"], *tab_body(tab["view"])) for tab in tabs),
            selected=selected,
        )
    ]
    view = builder.view(*nodes, menu=menu, badge=badge)
    if extra_badge:
        spans = list(view.get("badge", []))
        if spans:
            spans.extend(builder.spans(" "))
        spans.extend(dict(span) for span in extra_badge)
        view["badge"] = spans
    return view
