"""Constants and pure helpers of the statwin plugin. No bastproxy imports."""

import math
import re
from collections.abc import Mapping, Sequence
from typing import Any, Protocol

# the web plugin APIs, used by name
WEB_PROVIDER_ADD = "plugins.core.web:web.provider.add"
WEB_PROVIDER_CHANGED = "plugins.core.web:web.provider.changed.raise"
PROVIDER_STATS = "stats"
# display hints for socket clients; the window does not open on its own
STATS_HINTS: dict[str, Any] = {
    "title": "Statmon",
    "empty": "Stats will appear when play begins.",
}

# the GMCP data comes from the core protocol cache
API_GMCP_VALUE = "libs.net.protocols:gmcp.value.get"
GMCP_PACKAGES = ("char.worth", "char.vitals", "char.stats", "char.status", "char.maxstats")
EVENTS_GMCP = tuple(f"ev_libs.net.mud_gmcp_{package}" for package in GMCP_PACKAGES)
EVENT_DISCONNECT = "ev_libs.net.mud_muddisconnect"

SETTING_STACKED = "stacked"
SETTING_COMMAS = "commas_in_gold"

# the 19 fields with a label and a data colour: (key, name in the original)
FIELDS: tuple[tuple[str, str], ...] = (
    ("strength", "Strength"),
    ("intelligence", "Intelligence"),
    ("wisdom", "Wisdom"),
    ("dexterity", "Dexterity"),
    ("constitution", "Constitution"),
    ("luck", "Luck"),
    ("health", "Health"),
    ("mana", "Mana"),
    ("moves", "Moves"),
    ("hitroll", "Hitroll"),
    ("damroll", "Damroll"),
    ("alignment", "Alignment"),
    ("gold", "Gold"),
    ("questpoints", "Quest Points"),
    ("trivia", "Trivia"),
    ("tnl", "TNL"),
    ("level", "Level"),
    ("trains", "Trains"),
    ("pracs", "Pracs"),
)

# the original's RGB colours as Aardwolf codes
DEFAULT_LABEL_COLOUR = "@w"
DEFAULT_DATA_COLOUR = "@W"
DEFAULT_GOLD_COLOUR = "@Y"
BODY_COLOUR = "@w"
FOE_EMPTY_COLOUR = "@x238"

PLACEHOLDER = ("Stats will appear ", "when play begins.")
STACKED_LINES = 12
FLAT_LINES = 23

COLOUR_KINDS = ("labels", "data")


def label_setting(key: str) -> str:
    """Return the name of the label colour setting of a field."""
    return f"{key}_label_colour"


def data_setting(key: str) -> str:
    """Return the name of the data colour setting of a field."""
    return f"{key}_data_colour"


def colour_settings(kind: str) -> list[str]:
    """Return the 19 label or data colour setting names, in field order."""
    if kind == "labels":
        return [label_setting(key) for key, _ in FIELDS]
    if kind == "data":
        return [data_setting(key) for key, _ in FIELDS]
    raise ValueError(f"unknown kind of colour: {kind!r}")


def colour_defaults() -> list[tuple[str, str]]:
    """Return every colour setting with its default: the labels, then the data."""
    result = [(label_setting(key), DEFAULT_LABEL_COLOUR) for key, _ in FIELDS]
    result.extend(
        (data_setting(key), DEFAULT_GOLD_COLOUR if key == "gold" else DEFAULT_DATA_COLOUR)
        for key, _ in FIELDS
    )
    return result


class MalformedStatsError(ValueError):
    """A GMCP value the original would have raised a script error for."""


class _ViewBuilder(Protocol):
    """The part of the core ViewBuilder the statwin view uses."""

    def text(self, *lines: str, align: str | None = None) -> dict[str, Any]:
        """A text node; each argument is one line."""
        ...

    def menu_item(
        self,
        label: str,
        command: str | None = None,
        args: str | list[str] | None = None,
        checked: bool | None = None,
    ) -> dict[str, Any]:
        """A window menu item."""
        ...

    def view(
        self,
        *body: Mapping[str, Any],
        center: bool = False,
        menu: Sequence[Mapping[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """The root of a view."""
        ...


def lua_int(value: object) -> int:
    """Return a value as Lua 5.1 ``%d`` takes it.

    An int passes, a finite float truncates, a numeric string is parsed; anything else raises.
    """
    if isinstance(value, bool):
        raise MalformedStatsError(f"not a number: {value!r}")
    if isinstance(value, int):
        return value
    number: float
    if isinstance(value, float):
        number = value
    elif isinstance(value, str):
        text = value.strip()
        try:
            return int(text)
        except ValueError:
            try:
                number = float(text)
            except ValueError as exc:
                raise MalformedStatsError(f"not a number: {value!r}") from exc
    else:
        raise MalformedStatsError(f"not a number: {value!r}")
    if not math.isfinite(number):
        raise MalformedStatsError(f"not a finite number: {value!r}")
    return int(number)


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


_COMMAS = re.compile(r"([+-]?)([0-9]*)(\.?.*)", re.DOTALL)


def commas(value: object) -> str:
    """Add commas to a number, as ``commas`` of the original does, on its string form."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise MalformedStatsError(f"not a number or a string: {value!r}")
    match = _COMMAS.fullmatch(lua_str(value))
    assert match is not None  # the pattern matches any text
    sign, before, after = match.groups()
    result = ""
    while len(before) > 3:
        result = "," + before[-3:] + result
        before = before[:-3]
    return sign + before + result + after


def _escape(text: str) -> str:
    """Return text with its ``@`` doubled so it cannot add colour codes."""
    return text.replace("@", "@@")


def have_all(packages: Mapping[str, object]) -> bool:
    """Return True when each of the five GMCP packages is there; an empty one counts."""
    return all(
        packages.get(name) is not None
        for name in ("worth", "vitals", "stats", "status", "maxstats")
    )


def _num(package: object, key: str) -> int:
    """Return an integer field of a GMCP package."""
    if not isinstance(package, Mapping):
        raise MalformedStatsError(f"package is not a table: {package!r}")
    return lua_int(package.get(key))


def _raw(package: object, key: str) -> object:
    """Return a field of a GMCP package as it is."""
    if not isinstance(package, Mapping):
        raise MalformedStatsError(f"package is not a table: {package!r}")
    return package.get(key)


def _label(colours: Mapping[str, str], key: str, text: str) -> str:
    return f"{colours[label_setting(key)]}{text}"


def stat_pair(colours: Mapping[str, str], key: str, label: str, cur: str, maximum: str) -> str:
    """Return ``label : [cur/max]`` with the colours of a field."""
    data = colours[data_setting(key)]
    return (
        f"{_label(colours, key, label)}{BODY_COLOUR} : ["
        f"{data}{cur}{BODY_COLOUR}/{data}{maximum}{BODY_COLOUR}]"
    )


def stat_one(colours: Mapping[str, str], key: str, label: str, value: str) -> str:
    """Return ``label : [value]`` with the colours of a field."""
    data = colours[data_setting(key)]
    return f"{_label(colours, key, label)}{BODY_COLOUR} : [{data}{value}{BODY_COLOUR}]"


def gold_one(colours: Mapping[str, str], label: str, gold: object, commas_on: bool) -> str:
    """Return the gold ``label : [gold]``, with commas when asked; the text is escaped."""
    text = commas(gold) if commas_on else lua_str(gold)
    return stat_one(colours, "gold", label, _escape(text))


def foe_line(status: object) -> str:
    """Return the Foe line of the status: the foe with its percent, or a dim ``Foe :``."""
    enemy = _raw(status, "enemy")
    if enemy is not None and enemy != "":
        pct = lua_str(_raw(status, "enemypct"))
        return f"@RFoe : @R(@W{pct}%@R) @W{lua_str(enemy)}@w"
    return f"{FOE_EMPTY_COLOUR}Foe :"


def _three(colours: Mapping[str, str], key: str, label: str, cur: object, maximum: object) -> str:
    return stat_pair(colours, key, label, f"{lua_int(cur):3d}", f"{lua_int(maximum):<3d}")


def _wide(colours: Mapping[str, str], key: str, label: str, cur: object, maximum: object) -> str:
    return stat_pair(colours, key, label, f"{lua_int(cur):6d}", f"{lua_int(maximum):6d}")


def _five(colours: Mapping[str, str], key: str, label: str, value: object) -> str:
    return stat_one(colours, key, label, f"{lua_int(value):5d}")


def _seven(colours: Mapping[str, str], key: str, label: str, value: object) -> str:
    return stat_one(colours, key, label, f"{lua_int(value):7d}")


def _six_stats(char: Mapping[str, Any], colours: Mapping[str, str]) -> list[str]:
    """Return the Str, Int, Wis, Dex, Con and Luk texts."""
    stats, maxstats = char["stats"], char["maxstats"]
    return [
        _three(colours, key, label, _raw(stats, src), _raw(maxstats, f"max{src}"))
        for key, label, src in (
            ("strength", "Str", "str"),
            ("intelligence", "Int", "int"),
            ("wisdom", "Wis", "wis"),
            ("dexterity", "Dex", "dex"),
            ("constitution", "Con", "con"),
            ("luck", "Luk", "luck"),
        )
    ]


def stacked_lines(
    char: Mapping[str, Any], colours: Mapping[str, str], commas_on: bool
) -> list[str]:
    """Return the 12 lines of the two-column layout."""
    stats, vitals, worth, status = char["stats"], char["vitals"], char["worth"], char["status"]
    maxstats = char["maxstats"]
    six = _six_stats(char, colours)
    return [
        six[0] + _wide(colours, "health", "     Hp ", _raw(vitals, "hp"), _raw(maxstats, "maxhp")),
        six[1]
        + _wide(colours, "mana", "     Mn ", _raw(vitals, "mana"), _raw(maxstats, "maxmana")),
        six[2]
        + _wide(colours, "moves", "     Mvs", _raw(vitals, "moves"), _raw(maxstats, "maxmoves")),
        six[3],
        six[4] + _five(colours, "hitroll", "     HR ", _raw(stats, "hr")),
        six[5] + _five(colours, "damroll", "     DR ", _raw(stats, "dr")),
        "",
        _five(colours, "tnl", "TNL", _raw(status, "tnl"))
        + _five(colours, "level", "       Lvl", _raw(status, "level")),
        _seven(colours, "questpoints", "QP ", _raw(worth, "qp"))
        + _five(colours, "trivia", "     TP ", _raw(worth, "tp")),
        _five(colours, "alignment", "Align", _raw(status, "align"))
        + gold_one(colours, "     Gold", _raw(worth, "gold"), commas_on),
        _five(colours, "trains", "Train", _raw(worth, "trains"))
        + _five(colours, "pracs", "     Prac", _raw(worth, "pracs")),
        foe_line(status),
    ]


def flat_lines(char: Mapping[str, Any], colours: Mapping[str, str], commas_on: bool) -> list[str]:
    """Return the 23 lines of the one-column layout."""
    stats, vitals, worth, status = char["stats"], char["vitals"], char["worth"], char["status"]
    maxstats = char["maxstats"]
    return [
        *_six_stats(char, colours),
        _five(colours, "hitroll", "HR ", _raw(stats, "hr")),
        _five(colours, "damroll", "DR ", _raw(stats, "dr")),
        "",
        _five(colours, "trains", "Train", _raw(worth, "trains")),
        _five(colours, "pracs", "Prac ", _raw(worth, "pracs")),
        gold_one(colours, "Gold ", _raw(worth, "gold"), commas_on),
        _five(colours, "trivia", "TP   ", _raw(worth, "tp")),
        _seven(colours, "questpoints", "QP   ", _raw(worth, "qp")),
        "",
        _five(colours, "level", "Lvl  ", _raw(status, "level")),
        _five(colours, "tnl", "TNL  ", _raw(status, "tnl")),
        _five(colours, "alignment", "Align", _raw(status, "align")),
        "",
        _three(colours, "health", "Hp ", _raw(vitals, "hp"), _raw(maxstats, "maxhp")),
        _three(colours, "mana", "Mn ", _raw(vitals, "mana"), _raw(maxstats, "maxmana")),
        _three(colours, "moves", "Mvs", _raw(vitals, "moves"), _raw(maxstats, "maxmoves")),
        foe_line(status),
    ]


def build_menu(
    builder: _ViewBuilder,
    stacked: bool,
    commas_on: bool,
    set_command: str,
    reset_command: str,
) -> list[dict[str, Any]]:
    """Return the window menu: flip the layout, toggle commas in gold, reset the settings."""
    return [
        builder.menu_item(
            "Flip Orientation", set_command, [SETTING_STACKED, "false" if stacked else "true"]
        ),
        builder.menu_item(
            "Commas in Gold",
            set_command,
            [SETTING_COMMAS, "false" if commas_on else "true"],
            checked=commas_on,
        ),
        builder.menu_item("Reset Defaults", reset_command),
    ]


def build_stats_view(
    builder: _ViewBuilder, lines: Sequence[str], menu: Sequence[Mapping[str, Any]]
) -> dict[str, Any]:
    """Return the stats window: the lines as one text node."""
    return builder.view(builder.text(*lines), menu=menu)


def build_placeholder_view(
    builder: _ViewBuilder, menu: Sequence[Mapping[str, Any]]
) -> dict[str, Any]:
    """Return the two centred lines shown until the character data is there."""
    return builder.view(builder.text(*PLACEHOLDER, align="center"), center=True, menu=menu)
