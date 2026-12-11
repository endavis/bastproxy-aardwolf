"""Constants and pure helpers of the statwin plugin. No bastproxy imports.

The padded text lines reproduce the fixed-width output of the old ``miniwin_stats`` plugin, so the
formatters here follow the Lua ``string.format`` of the original rather than Python's habits.
"""

import math
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol

from aardwolf._libs.aardu import convert_level

# the web plugin APIs, used by name
WEB_PROVIDER_ADD = "plugins.core.web:web.provider.add"
WEB_PROVIDER_CHANGED = "plugins.core.web:web.provider.changed.raise"
API_EXISTS = "libs.api:api.exists"
API_STRIP = "plugins.core.colors:colorcode.strip"
# the statdb API that runs a select; copied, because a plugin never imports another
SELECT_API = "plugins.aardwolf.statdb:stats.select"
PROVIDER_STATS = "stats"
PLACEHOLDER_LINES = ("Stats will appear ", "when play begins.")
# display hints for socket clients; the window does not open on its own
STATS_HINTS: dict[str, Any] = {
    "title": "Stats",
    "empty": "".join(PLACEHOLDER_LINES),
}

# the GMCP data comes from the core protocol cache
API_GMCP_VALUE = "libs.net.protocols:gmcp.value.get"
GMCP_PACKAGES = (
    "char.vitals",
    "char.stats",
    "char.maxstats",
    "char.worth",
    "char.status",
    "char.base",
)
EVENTS_GMCP = tuple(f"ev_libs.net.mud_gmcp_{package}" for package in GMCP_PACKAGES)
EVENT_DISCONNECT = "ev_libs.net.mud_muddisconnect"

# the events statdb saves on, from the other Aardwolf plugins; copied, as no plugin imports another
EVENT_PREFIX = "ev_plugins.aardwolf."
EVENT_LEVEL_GAIN = f"{EVENT_PREFIX}level_gain"
EVENT_QUEST_COMP = f"{EVENT_PREFIX}quest_comp"
EVENT_QUEST_FAILED = f"{EVENT_PREFIX}quest_failed"
EVENT_CP_COMP = f"{EVENT_PREFIX}cp_comp"
EVENT_CP_FAILED = f"{EVENT_PREFIX}cp_failed"
EVENT_GQ_WON = f"{EVENT_PREFIX}gq_won"
EVENT_GQ_COMPLETED = f"{EVENT_PREFIX}gq_completed"
EVENT_GQ_DONE = f"{EVENT_PREFIX}gq_done"
EVENT_MOBKILL = f"{EVENT_PREFIX}mobk_kill"
# statdb's callbacks run at the default priority 50; these run after them
CALLBACK_PRIORITY = 90

SETTING_MAXITEMS = "maxitems"
SETTING_SHOWWHICHGQS = "showwhichgqs"
DEFAULT_MAXITEMS = 5
DEFAULT_SHOWWHICHGQS = 1

TAB_STATS = "stats"
TAB_LEVELS = "levels"
TAB_QUESTS = "quests"
TAB_CPS = "cps"
TAB_GQS = "gqs"
TAB_KILLS = "kills"
# the visible order: Stats first, then the tabs of the database
DB_TABS: tuple[tuple[str, str], ...] = (
    (TAB_LEVELS, "Levels"),
    (TAB_QUESTS, "Quests"),
    (TAB_CPS, "CPs"),
    (TAB_GQS, "GQs"),
    (TAB_KILLS, "Kills"),
)
TAB_ORDER = (TAB_STATS, *(tab_id for tab_id, _ in DB_TABS))

LINEWIDTH = 44
# the longest tooltip a view accepts
MAX_TOOLTIP = 1024

# the original's colours as Aardwolf codes
LSG = "@x037"  # lightseagreen
LIME = "@G"
WHITE = "@W"
RED = "@R"
YELLOW = "@Y"
LEVEL_COLOUR = "@G"
GOLD_COLOUR = "@x220"
TEXT_COLOUR = "@x253"  # the default text colour of the original, 0xDCDCDC

ALIGN_RED_AT = 1625
ALIGN_YELLOW_AT = 3375
ALIGN_ZERO = 2500


class MalformedStatsError(ValueError):
    """A GMCP value the original would have raised a script error for."""


class _ViewBuilder(Protocol):
    """The part of the core ViewBuilder the statwin view uses."""

    def text(self, *lines: str, align: str | None = None) -> dict[str, Any]:
        """A text node; each argument is one line."""
        ...

    def spans(
        self,
        text: str,
        *,
        link: Mapping[str, Any] | None = None,
        tooltip: str | None = None,
    ) -> list[dict[str, Any]]:
        """The spans of one line of text."""
        ...

    def details(
        self, _summary: str | Mapping[str, Any], /, *body: Mapping[str, Any]
    ) -> dict[str, Any]:
        """A collapsible section."""
        ...

    def tab(self, _ident: str, _label: str, /, *body: Mapping[str, Any]) -> dict[str, Any]:
        """One tab of a tabs node."""
        ...

    def tabs(self, *tabs: Mapping[str, Any], selected: str | None = None) -> dict[str, Any]:
        """A tabs node."""
        ...

    def view(
        self,
        *body: Mapping[str, Any],
        center: bool = False,
        menu: Sequence[Mapping[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """The root of a view."""
        ...


# the text of a tab, before the rows


@dataclass(frozen=True)
class LinkSegment:
    """A piece of a line: the command a click runs when it is a link, the hover text."""

    text: str
    link: tuple[str, list[str]] | None = None
    tooltip: str | None = None


@dataclass(frozen=True)
class LinkLine:
    """A line made of pieces, some of them links or carrying a tooltip."""

    segments: list[LinkSegment]


@dataclass(frozen=True)
class RowDetail:
    """A last-N row: the padded line, and the lines shown when it is expanded.

    A row with no ``body`` is a plain line; one with a ``body`` is a collapsible section.
    """

    summary: str | LinkLine
    body: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class TabContent:
    """A database tab: its lines and its last-N rows."""

    lines: list[str | LinkLine]
    rows: list[RowDetail]


# Lua number and string conversions


def lua_number(value: object) -> int | float:
    """Return a value as Lua arithmetic takes it: a number, or a string that holds one.

    Anything else, including None, raises, as the original's script error did.
    """
    if isinstance(value, bool):
        raise MalformedStatsError(f"not a number: {value!r}")
    if isinstance(value, (int, float)):
        number: int | float = value
    elif isinstance(value, str):
        text = value.strip()
        try:
            number = int(text)
        except ValueError:
            try:
                number = float(text)
            except ValueError as exc:
                raise MalformedStatsError(f"not a number: {value!r}") from exc
    else:
        raise MalformedStatsError(f"not a number: {value!r}")
    if isinstance(number, float) and not math.isfinite(number):
        raise MalformedStatsError(f"not a finite number: {value!r}")
    return number


def lua_int(value: object) -> int:
    """Return a value as Lua 5.1 ``%d`` takes it: a number truncated; anything else raises."""
    return int(lua_number(value))


def lua_d(value: object) -> int:
    """Return a value as ``%d`` shows it, where the original had ``x or 0``: None is 0."""
    return 0 if value is None else lua_int(value)


def lua_str(value: object) -> str:
    """Return a value as Lua ``tostring`` shows it; None and other types raise."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        return value
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return f"{value:.14g}"
    raise MalformedStatsError(f"not a string or a number: {value!r}")


def lua_tostring(value: object) -> str:
    """Return a value as Lua ``tostring`` shows it, nil as ``nil``."""
    return "nil" if value is None else lua_str(value)


def escape(text: str) -> str:
    """Return text with its ``@`` doubled so it cannot add colour codes."""
    return text.replace("@", "@@")


def have_all(char: Mapping[str, object]) -> bool:
    """Return True when each of the six GMCP packages is there; an empty one counts."""
    return all(
        char.get(name) is not None
        for name in ("vitals", "stats", "maxstats", "worth", "status", "base")
    )


def _field(package: object, key: str) -> object:
    """Return a field of a GMCP package as it is."""
    if not isinstance(package, Mapping):
        raise MalformedStatsError(f"package is not a table: {package!r}")
    return package.get(key)


# the Stats tab


def format_stat(
    name: str,
    cur: object,
    other: object,
    colwidth: int,
    statlength: int,
    colour: str | None = None,
) -> str:
    """Return ``name : cur`` or ``name : cur/other``, as ``format_stat`` of the original does.

    The name pads left to ``colwidth``, the value right to ``statlength`` and the other value left
    to ``statlength``. The name, the colon and the slash are lightseagreen, the values white,
    the first one in ``colour`` when given.
    """
    text = f"{LSG}{escape(f'{name:<{colwidth}}')} : {colour or WHITE}"
    text += escape(f"{lua_str(cur):>{statlength}}")
    if other is not None:
        text += f"{LSG}/{WHITE}" + escape(f"{lua_str(other):<{statlength}}")
    return text


def _width(value: object) -> int:
    """Return the length of the text Lua shows for a value, the original's ``#tostring(x)``."""
    return len(lua_str(value))


def align_colour(align: object) -> str | None:
    """Return the colour of the alignment: red at the evil end, yellow at the good end."""
    zeroed = lua_number(align) + ALIGN_ZERO
    if zeroed <= ALIGN_RED_AT:
        return RED
    if zeroed >= ALIGN_YELLOW_AT:
        return YELLOW
    return None


def stats_lines(char: Mapping[str, Any]) -> list[str]:
    """Return the 12 lines of the Stats tab; raise MalformedStatsError for a bad value."""
    stats, vitals, maxstats = char["stats"], char["vitals"], char["maxstats"]
    worth, status = char["worth"], char["status"]

    def stat(name: str, key: str) -> str:
        """A stat with its maximum, as the left half of a line."""
        return format_stat(name, _field(stats, key), _field(maxstats, f"max{key}"), 13, 3)

    def vital(name: str, key: str) -> str:
        """A vital with its maximum, as wide as the maximum."""
        maximum = _field(maxstats, f"max{key}")
        return format_stat(name, _field(vitals, key), maximum, 5, _width(maximum))

    def own(name: str, source: object, key: str, colour: str | None = None) -> str:
        """A value as wide as itself, as the right half of a line."""
        value = _field(source, key)
        return format_stat(name, value, None, 5, _width(value), colour)

    lines = [
        stat("Strength", "str") + "    " + vital("HP", "hp"),
        stat("Intelligence", "int") + "    " + vital("Mana", "mana"),
        stat("Wisdom", "wis") + "    " + vital("Moves", "moves"),
        stat("Dexterity", "dex") + "    " + own("Saves", stats, "saves"),
        stat("Constitution", "con") + "    " + own("HR", stats, "hr"),
        stat("Luck", "luck") + "    " + own("DR", stats, "dr"),
    ]
    keys = ("str", "int", "wis", "dex", "con", "luck")
    total = sum(lua_number(_field(stats, key)) for key in keys)
    total_max = sum(lua_number(_field(maxstats, f"max{key}")) for key in keys)
    align = _field(status, "align")
    lines.append(
        format_stat("Total", total, total_max, 13, 4)
        + "  "
        + format_stat("Align", align, None, 5, _width(align), align_colour(align))
    )
    for name, source, key, other in (
        ("Trains", worth, "trains", own("Pracs", worth, "pracs")),
        ("XP to Level", status, "tnl", own("Level", status, "level", LEVEL_COLOUR)),
        ("QP", worth, "qp", own("TP", worth, "tp")),
    ):
        lines.append(format_stat(name, _field(source, key), None, 13, 7) + "    " + other)
    for name, key in (("Gold", "gold"), ("Bank", "bank")):
        value = _field(worth, key)
        lines.append(format_stat(name, value, None, 13, _width(value), GOLD_COLOUR))
    return lines


# the lines the database tabs share


def format_row(
    rowname: object,
    data1: object,
    data2: object,
    datacolour: str = WHITE,
    headercolour: str = LSG,
) -> str:
    """Return ``name :  data1 data2``, as ``format_row`` of the original does."""
    return (
        f"{headercolour}{escape(f'{lua_tostring(rowname):<14}')} :  "
        f"{datacolour}{escape(f'{lua_tostring(data1):<12}')}{escape(f'{lua_tostring(data2):<12}')}"
    )


def dash_line(colour: str) -> str:
    """Return a line of dashes the width of the window."""
    return f"{colour}{'-' * LINEWIDTH}"


def _replen(taken: int) -> int:
    """Return the dashes on each side of a title, as Lua's ``string.rep`` truncates the count."""
    return int((LINEWIDTH - taken) / 2)


def last_n_line(maxitems: int) -> str:
    """Return the ``Last N`` title between two runs of lime dashes."""
    title = f"  Last {maxitems}  "
    dashes = "-" * _replen(len(title))
    return f"{LIME}{dashes}{TEXT_COLOUR}{title}{LIME}{dashes}"


def gq_last_n_line(maxitems: int, which: int, set_command: str) -> LinkLine:
    """Return the global quest title: ``Last N (A/W/L)``, the letters links that pick the rows.

    The letter of the chosen filter is lime, the others the default text colour.
    """
    title = f"  Last {maxitems} "
    dashes = "-" * _replen(len(title) + 9)

    def letter(text: str, number: int, hint: str) -> LinkSegment:
        colour = LIME if which == number else TEXT_COLOUR
        return LinkSegment(f"{colour}{text}", (set_command, ["showwhichgqs", str(number)]), hint)

    return LinkLine(
        [
            LinkSegment(f"{LIME}{dashes}{TEXT_COLOUR}{title}("),
            letter("A", 1, "Show All GQs"),
            LinkSegment(f"{TEXT_COLOUR}/"),
            letter("W", 2, "Show only GQs that were won"),
            LinkSegment(f"{TEXT_COLOUR}/"),
            letter("L", 3, "Show only GQs that were lost"),
            LinkSegment(f"{TEXT_COLOUR})  {LIME}{dashes}"),
        ]
    )


def tooltip_text(text: object) -> str | None:
    """Return the text as a tooltip a view accepts, None when nothing is left to show.

    The control characters but newline go, and the text is cut at the limit of the view.
    """
    cleaned = "".join(
        char for char in str(text) if char == "\n" or (char >= " " and char != "\x7f")
    )
    cleaned = cleaned.strip()[:MAX_TOOLTIP]
    return cleaned or None


def cell_line(colour: str, cells: Sequence[tuple[str, object]]) -> LinkLine:
    """Return a line of cells, each ``(text, hint)`` in ``colour``; a hint is its hover text.

    The text carries its own ``@`` escapes; an empty hint or None gives no tooltip.
    """
    return LinkLine(
        [LinkSegment(f"{colour}{text}", None, tooltip_text(hint or "")) for text, hint in cells]
    )


def header_line(*cells: tuple[str, str | None]) -> LinkLine:
    """Return the column headers of a tab in lightseagreen, each ``(text, hint)``."""
    return cell_line(LSG, cells)


def readable_number(num: object, places: int = 0) -> str:
    """Return a number as ``ReadableNumber`` of the original shows it: ``1.50 K``, ``2 M``."""
    if num is None:
        return "0"
    value = lua_number(num)
    for limit, suffix in ((10**12, "T"), (10**9, "B"), (10**6, "M"), (10**3, "K")):
        if value >= limit:
            return f"{value / limit:.{places}f} {suffix}"
    return lua_tostring(value)


def seconds_to_dhms(seconds: object) -> tuple[int, int, int, int, float]:
    """Return years, days, hours, minutes and seconds, as ``SecondsToDHMS`` of the original does.

    The seconds are the remainder of the original number, so they can carry a fraction.
    """
    total = lua_number(seconds)
    if total == 0:
        return 0, 0, 0, 0, 0
    years = math.floor(total / (3600 * 24 * 365))
    rest = total - years * 365 * 24 * 60 * 60
    days = math.floor(rest / (3600 * 24))
    hours = math.floor(rest / 3600 - days * 24)
    mins = math.floor(rest / 60 - hours * 60 - days * 24 * 60)
    return years, days, hours, mins, total % 60


def format_time(length: object) -> str:
    """Return a time as ``format_time`` of the original does: ``1y:02d:03h:04m:05s``."""
    years, days, hours, mins, secs = seconds_to_dhms(length)
    parts: list[str] = []
    if years > 0:
        parts.append(f"{years}y")
    if days > 0:
        parts.append(f"{days:02d}d")
    if hours > 0:
        parts.append(f"{hours:02d}h")
    if mins > 0:
        parts.append(f"{mins:02d}m")
    if secs > 0 or not parts:
        parts.append(f"{int(secs):02d}s")
    return ":".join(parts)


# the limits of ``convert_time``, in seconds: weeks from 6.5 days, days from 23.5 hours, hours from
# 59.5 minutes, minutes from 59.5 seconds
_SECONDS_PER = {"w": 604800, "d": 86400, "h": 3600, "m": 60, "s": 1}
_LIMITS = (("w", 561600), ("d", 84600), ("h", 3570), ("m", 59.5))


def convert_time(seconds: float) -> str:
    """Return a time as the original showed it: ``5 m``, ``2 h``, ``-3 s``.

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


def format_when(seconds: float) -> str:
    """Return a time as the original's ``os.date("%c", t)`` shows it."""
    return time.strftime("%c", time.localtime(seconds))


def level_parts(total: object) -> dict[str, int]:
    """Return tier, redos, remort and level of a total level; all -1 for none or below 1."""
    if total is None:
        return {"tier": -1, "redos": -1, "remort": -1, "level": -1}
    parts = convert_level(lua_int(total))
    return {key: parts[key] for key in ("tier", "redos", "remort", "level")}


# the view


def _line_node(builder: _ViewBuilder, item: str | LinkLine) -> list[dict[str, Any]]:
    """Return the lines of one item: a LinkLine is one line of linked or hinted pieces."""
    if not isinstance(item, LinkLine):
        return list(builder.text(item)["lines"])
    spans: list[dict[str, Any]] = []
    for segment in item.segments:
        link = None
        if segment.link is not None:
            link = {"command": segment.link[0], "args": list(segment.link[1])}
        if segment.tooltip is None:
            spans.extend(builder.spans(segment.text, link=link))
        else:
            spans.extend(builder.spans(segment.text, link=link, tooltip=segment.tooltip))
    return [{"spans": spans}]


def _text_node(builder: _ViewBuilder, items: Sequence[str | LinkLine]) -> dict[str, Any]:
    """Return a text node of lines, a LinkLine one line of linked pieces."""
    lines: list[dict[str, Any]] = []
    for item in items:
        lines.extend(_line_node(builder, item))
    return {"type": "text", "lines": lines}


def build_db_tab(
    builder: _ViewBuilder, tab_id: str, label: str, content: TabContent
) -> dict[str, Any]:
    """Return a tab: its lines, then each last-N row.

    A row with lines to show is a collapsible section; one without is a plain line.
    """
    body = [_text_node(builder, content.lines)]
    for row in content.rows:
        if row.body:
            summary = _line_node(builder, row.summary)[0]
            body.append(builder.details(summary, _text_node(builder, row.body)))
        else:
            body.append(_text_node(builder, [row.summary]))
    return builder.tab(tab_id, label, *body)


def build_stats_tab(builder: _ViewBuilder, lines: Sequence[str]) -> dict[str, Any]:
    """Return the Stats tab: the lines as one text node."""
    return builder.tab(TAB_STATS, "Stats", builder.text(*lines))


def build_placeholder_tab(builder: _ViewBuilder) -> dict[str, Any]:
    """Return the Stats tab with the centred lines shown until the character data is there."""
    return builder.tab(TAB_STATS, "Stats", builder.text(*PLACEHOLDER_LINES, align="center"))


def build_view(
    builder: _ViewBuilder,
    tabs: Sequence[Mapping[str, Any]],
    menu: Sequence[Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    """Return the window: the tabs, the Stats tab chosen."""
    return builder.view(builder.tabs(*tabs, selected=TAB_STATS), menu=menu)


def build_placeholder_view(
    builder: _ViewBuilder, menu: Sequence[Mapping[str, Any]] | None = None
) -> dict[str, Any]:
    """Return the two centred lines shown until the character data is there."""
    return builder.view(builder.text(*PLACEHOLDER_LINES, align="center"), center=True, menu=menu)
