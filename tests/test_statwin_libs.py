"""Tests for the pure helpers of the statwin plugin, one per branch of the original.

The original is ``aard_statmon_gmcp.xml``. The expected lines are written by hand from its
``string.format`` patterns, with made-up character data.
"""

import copy
import dataclasses
import functools
from typing import TYPE_CHECKING, Any

import pytest

from aardwolf.statwin.libs import (
    BODY_COLOUR,
    DEFAULT_DATA_COLOUR,
    DEFAULT_GOLD_COLOUR,
    DEFAULT_LABEL_COLOUR,
    FIELDS,
    FLAT_LINES,
    FOE_EMPTY_COLOUR,
    PLACEHOLDER,
    STACKED_LINES,
    MalformedStatsError,
    build_menu,
    build_placeholder_view,
    build_stats_view,
    colour_defaults,
    colour_settings,
    commas,
    data_setting,
    flat_lines,
    foe_line,
    have_all,
    label_setting,
    lua_int,
    lua_str,
    stacked_lines,
)

if TYPE_CHECKING:
    from bastproxy.libs.webview import ViewBuilder

CHAR: dict[str, Any] = {
    "vitals": {"hp": 5280, "mana": 4390, "moves": 5185},
    "stats": {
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
    "maxstats": {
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
    "worth": {"gold": 322802, "bank": 0, "qp": 5257, "tp": 2, "trains": 1, "pracs": 3},
    "status": {
        "level": 180,
        "tnl": 1428,
        "hunger": 70,
        "thirst": 70,
        "align": 74,
        "state": 8,
        "pos": "Fighting",
        "enemy": "a mountain cyclops",
        "enemypct": 12,
    },
}
DEFAULT_COLOURS = dict(colour_defaults())
SET_COMMAND = "#bp.aardwolf.statwin.set"
RESET_COMMAND = "#bp.aardwolf.statwin.reset"


def char(**changes: dict[str, Any]) -> dict[str, Any]:
    """A copy of the made-up character with a package changed."""
    result = copy.deepcopy(CHAR)
    for package, values in changes.items():
        result[package].update(values)
    return result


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


def visible(text: str) -> str:
    """The text a colour-coded line shows."""
    return "".join(span["text"] for span in to_spans(text))


def flat(commas_on: bool = False, **changes: dict[str, Any]) -> list[str]:
    """The visible flat lines."""
    return [visible(x) for x in flat_lines(char(**changes), DEFAULT_COLOURS, commas_on)]


def stacked(commas_on: bool = False, **changes: dict[str, Any]) -> list[str]:
    """The visible stacked lines."""
    return [visible(x) for x in stacked_lines(char(**changes), DEFAULT_COLOURS, commas_on)]


@pytest.mark.parametrize("missing", ["worth", "vitals", "stats", "status", "maxstats"])
def test_have_all_false_when_any_package_missing(missing: str) -> None:
    """Row 1: the page is not built while any of the five packages is nil."""
    packages: dict[str, object] = {name: {"x": 1} for name in CHAR}
    packages[missing] = None
    assert not have_all(packages)
    assert have_all({name: {"x": 1} for name in CHAR})


def test_have_all_true_for_empty_package_dict() -> None:
    """Row 1: an empty table is true in Lua, so it passes the gate."""
    assert have_all({name: {} for name in CHAR})


def test_stacked_layout_exact_lines() -> None:
    """Rows 4-15: the 12 lines of the stacked layout."""
    assert stacked() == [
        "Str : [233/110]     Hp  : [  5280/  5280]",
        "Int : [177/100]     Mn  : [  4390/  4390]",
        "Wis : [213/131]     Mvs : [  5185/  5185]",
        "Dex : [329/182]",
        "Con : [181/108]     HR  : [  309]",
        "Luk : [245/157]     DR  : [  371]",
        "",
        "TNL : [ 1428]       Lvl : [  180]",
        "QP  : [   5257]     TP  : [    2]",
        "Align : [   74]     Gold : [322802]",
        "Train : [    1]     Prac : [    3]",
        "Foe : (12%) a mountain cyclops",
    ]
    assert len(stacked()) == STACKED_LINES


def test_flat_layout_exact_lines() -> None:
    """Rows 16-24: the 23 lines of the flat layout."""
    assert flat() == [
        "Str : [233/110]",
        "Int : [177/100]",
        "Wis : [213/131]",
        "Dex : [329/182]",
        "Con : [181/108]",
        "Luk : [245/157]",
        "HR  : [  309]",
        "DR  : [  371]",
        "",
        "Train : [    1]",
        "Prac  : [    3]",
        "Gold  : [322802]",
        "TP    : [    2]",
        "QP    : [   5257]",
        "",
        "Lvl   : [  180]",
        "TNL   : [ 1428]",
        "Align : [   74]",
        "",
        "Hp  : [5280/5280]",
        "Mn  : [4390/4390]",
        "Mvs : [5185/5185]",
        "Foe : (12%) a mountain cyclops",
    ]
    assert len(flat()) == FLAT_LINES


def test_flat_vitals_use_3d_and_minus_3d() -> None:
    """Row 23: the flat vitals pad the current to 3 and the maximum to the left, 3 wide."""
    lines = flat(vitals={"hp": 12}, maxstats={"maxhp": 100, "maxmana": 5})
    assert lines[19] == "Hp  : [ 12/100]"
    assert lines[20] == "Mn  : [4390/5  ]"


def test_stacked_vitals_use_6d() -> None:
    """Row 4: the stacked vitals pad both numbers to 6 on the left."""
    lines = stacked(vitals={"hp": 12}, maxstats={"maxhp": 100})
    assert lines[0] == "Str : [233/110]     Hp  : [    12/   100]"


def test_qp_uses_7d_in_both_layouts() -> None:
    """Rows 12 and 19: the quest points are 7 wide, trivia 5."""
    assert stacked(worth={"qp": 42})[8] == "QP  : [     42]     TP  : [    2]"
    assert flat(worth={"qp": 42})[13] == "QP    : [     42]"


def test_gold_plain_without_commas() -> None:
    """Row 26: the gold has no padding and no commas by default."""
    assert flat(worth={"gold": 5})[11] == "Gold  : [5]"
    assert stacked(worth={"gold": 5})[9] == "Align : [   74]     Gold : [5]"


def test_gold_with_commas() -> None:
    """Row 26: commas_in_gold puts a comma before each group of three digits."""
    assert flat(commas_on=True)[11] == "Gold  : [322,802]"
    assert stacked(commas_on=True)[9] == "Align : [   74]     Gold : [322,802]"


def test_commas_negative_and_decimal() -> None:
    """Row 26: the sign and what follows the integer part are kept."""
    assert commas(-1234567.5) == "-1,234,567.5"
    assert commas("+1234567.25") == "+1,234,567.25"
    assert commas("1234567abc") == "1,234,567abc"


def test_commas_short_number_unchanged() -> None:
    """Row 26: up to three digits get no comma."""
    assert commas(999) == "999"
    assert commas("12") == "12"
    assert commas(0) == "0"


def test_commas_rejects_non_number() -> None:
    """Row 26: the original asserts a number or a string."""
    for bad in (None, True, [1]):
        with pytest.raises(MalformedStatsError):
            commas(bad)


def test_gold_at_sign_escaped() -> None:
    """Row 26: the gold is plain text in the original, so an @ in it is shown, not a colour."""
    assert flat(worth={"gold": "@Rx"})[11] == "Gold  : [@Rx]"


def test_lua_int_coerces_numeric_string() -> None:
    """Row 28: Lua 5.1 takes a numeric string for %d."""
    assert lua_int("42") == 42
    assert lua_int(" 7 ") == 7
    assert lua_int("3.9") == 3
    assert flat(stats={"str": "233"})[0] == "Str : [233/110]"


def test_lua_int_truncates_float() -> None:
    """Row 28: a float is cut at the point."""
    assert lua_int(12.9) == 12
    assert lua_int(-12.9) == -12


def test_lua_int_rejects_none_and_text_and_bool() -> None:
    """Rows 28-29: any other value is an error in the original."""
    for bad in (None, "abc", True, [1], float("nan"), float("inf")):
        with pytest.raises(MalformedStatsError):
            lua_int(bad)


def test_lua_str() -> None:
    """Row 26: ``%s`` shows a string, a number, a float with 14 digits."""
    assert lua_str("a") == "a"
    assert lua_str(5) == "5"
    assert lua_str(5.0) == "5"
    assert lua_str(0.1) == "0.1"
    with pytest.raises(MalformedStatsError):
        lua_str(None)


def test_foe_line_with_enemy() -> None:
    """Row 30: red Foe, the percent in white in red brackets, the enemy in white."""
    spans = to_spans(foe_line(CHAR["status"]))
    assert [(s["text"], s["fg"]) for s in spans] == [
        ("Foe : ", 9),
        ("(", 9),
        ("12%", 15),
        (") ", 9),
        ("a mountain cyclops", 15),
    ]


def test_foe_line_enemy_colour_codes_interpreted() -> None:
    """Row 30: the enemy goes through ColoursToStyles, so its codes are colours."""
    spans = to_spans(foe_line(char(status={"enemy": "@Gorc"})["status"]))
    assert spans[-1]["text"] == "orc"
    assert spans[-1]["fg"] == 10


def test_foe_line_empty_enemy_is_dim() -> None:
    """Row 31: an empty enemy shows a dim ``Foe :``."""
    spans = to_spans(foe_line(char(status={"enemy": ""})["status"]))
    assert [(s["text"], s["fg"]) for s in spans] == [("Foe :", 238)]
    assert FOE_EMPTY_COLOUR == "@x238"


def test_foe_line_missing_enemy_is_dim() -> None:
    """Row 31: a nil enemy shows the dim ``Foe :`` too."""
    assert visible(foe_line({"level": 1})) == "Foe :"
    assert visible(foe_line({"enemy": None})) == "Foe :"


def test_foe_line_missing_enemypct_raises() -> None:
    """Row 32: an enemy without a percent is an error in the original."""
    with pytest.raises(MalformedStatsError):
        foe_line({"enemy": "a rat"})


@pytest.mark.parametrize(
    ("package", "key"),
    [
        ("stats", "str"),
        ("maxstats", "maxluck"),
        ("vitals", "hp"),
        ("worth", "gold"),
        ("worth", "qp"),
        ("status", "tnl"),
    ],
)
def test_missing_field_raises_malformed(package: str, key: str) -> None:
    """Row 29: a missing value is an error in the original; the port raises MalformedStatsError."""
    bad = char()
    del bad[package][key]
    for build in (stacked_lines, flat_lines):
        with pytest.raises(MalformedStatsError):
            build(bad, DEFAULT_COLOURS, False)


def test_non_table_package_raises_malformed() -> None:
    """Row 29: a package that is not a table has no fields."""
    bad = char()
    bad["stats"] = 5
    with pytest.raises(MalformedStatsError):
        flat_lines(bad, DEFAULT_COLOURS, False)


# the field of each flat line that has a label and a data colour, by line index
FLAT_FIELDS = {
    0: "strength",
    1: "intelligence",
    2: "wisdom",
    3: "dexterity",
    4: "constitution",
    5: "luck",
    6: "hitroll",
    7: "damroll",
    9: "trains",
    10: "pracs",
    11: "gold",
    12: "trivia",
    13: "questpoints",
    15: "level",
    16: "tnl",
    17: "alignment",
    19: "health",
    20: "mana",
    21: "moves",
}


def test_label_and_data_colours_applied_per_field() -> None:
    """Rows 33, 34, 36: each field has its own label and data colour, the original's mapping."""
    colours = {}
    for index, (key, _) in enumerate(FIELDS):
        colours[label_setting(key)] = f"@x{100 + index}"
        colours[data_setting(key)] = f"@x{150 + index}"
    index_of = {key: i for i, (key, _) in enumerate(FIELDS)}
    lines = flat_lines(CHAR, colours, False)
    for line_no, key in FLAT_FIELDS.items():
        spans = to_spans(lines[line_no])
        assert spans[0]["fg"] == 100 + index_of[key], key
        data = [s for s in spans if s["fg"] == 150 + index_of[key]]
        assert data, key
    stacked_all = stacked_lines(CHAR, colours, False)
    hp_spans = to_spans(stacked_all[0])
    assert [s["fg"] for s in hp_spans if s["fg"] is not None] == [
        100,
        150,
        150,
        100 + index_of["health"],
        150 + index_of["health"],
        150 + index_of["health"],
    ]


def test_default_colours() -> None:
    """Rows 33-35: label @w, data @W, gold @Y, the brackets and the slash @w."""
    assert (DEFAULT_LABEL_COLOUR, DEFAULT_DATA_COLOUR, DEFAULT_GOLD_COLOUR) == ("@w", "@W", "@Y")
    assert BODY_COLOUR == "@w"
    spans = to_spans(flat_lines(CHAR, DEFAULT_COLOURS, False)[0])
    assert [(s["text"], s["fg"]) for s in spans] == [
        ("Str", None),
        (" : [", None),
        ("233", 15),
        ("/", None),
        ("110", 15),
        ("]", None),
    ]
    defaults = dict(colour_defaults())
    assert defaults[label_setting("strength")] == "@w"
    assert defaults[data_setting("strength")] == "@W"
    assert defaults[data_setting("gold")] == "@Y"
    assert len(defaults) == 38


def test_colour_settings_kinds() -> None:
    """Row 43: the bulk command sets the 19 label or the 19 data settings, in field order."""
    assert len(FIELDS) == 19
    assert colour_settings("labels") == [f"{key}_label_colour" for key, _ in FIELDS]
    assert colour_settings("data") == [f"{key}_data_colour" for key, _ in FIELDS]
    assert colour_settings("labels")[0] == "strength_label_colour"
    assert colour_settings("data")[-1] == "pracs_data_colour"
    with pytest.raises(ValueError, match="unknown kind"):
        colour_settings("fonts")


def test_placeholder_view_centred_two_lines() -> None:
    """Row 2: two centred lines, the first with its trailing space."""
    view = build_placeholder_view(builder(), [])
    assert view["center"] is True
    lines = view["body"][0]["lines"]
    assert [visible("".join(s["text"] for s in line["spans"])) for line in lines] == [
        "Stats will appear ",
        "when play begins.",
    ]
    assert all(line["align"] == "center" for line in lines)
    assert PLACEHOLDER == ("Stats will appear ", "when play begins.")


def test_stats_view_is_one_text_node() -> None:
    """Rows 4-24: the lines are one text node, one line each, blank lines kept."""
    view = build_stats_view(builder(), flat_lines(CHAR, DEFAULT_COLOURS, False), [])
    assert [node["type"] for node in view["body"]] == ["text"]
    assert len(view["body"][0]["lines"]) == FLAT_LINES
    assert "center" not in view


def test_menu_items() -> None:
    """Rows 41, 44, 46: Flip Orientation, Commas in Gold and Reset Defaults."""
    menu = build_menu(builder(), False, True, SET_COMMAND, RESET_COMMAND)
    assert [item["label"] for item in menu] == [
        "Flip Orientation",
        "Commas in Gold",
        "Reset Defaults",
    ]
    assert menu[0]["command"] == SET_COMMAND
    assert menu[0]["args"] == ["stacked", "true"]
    assert "checked" not in menu[0]
    assert menu[1]["args"] == ["commas_in_gold", "false"]
    assert menu[1]["checked"] is True
    assert menu[2]["command"] == RESET_COMMAND
    assert "args" not in menu[2]
    flipped = build_menu(builder(), True, False, SET_COMMAND, RESET_COMMAND)
    assert flipped[0]["args"] == ["stacked", "false"]
    assert flipped[1]["args"] == ["commas_in_gold", "true"]
    assert flipped[1]["checked"] is False
