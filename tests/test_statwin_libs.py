"""Tests for the pure helpers of the statwin plugin, one per branch of the original.

The original is ``miniwin_stats.xml`` of the old plugin. The expected lines are written by hand
from its ``string.format`` patterns, with made-up character data.
"""

import copy
import dataclasses
import functools
from typing import TYPE_CHECKING, Any

import pytest

from aardwolf.statwin.libs import (
    EVENTS_GMCP,
    GMCP_PACKAGES,
    STATS_HINTS,
    LinkLine,
    LinkSegment,
    MalformedStatsError,
    RowDetail,
    TabContent,
    align_colour,
    build_db_tab,
    build_placeholder_tab,
    build_placeholder_view,
    build_stats_tab,
    build_view,
    cell_line,
    convert_time,
    dash_line,
    escape,
    format_row,
    format_stat,
    format_time,
    format_when,
    gq_last_n_line,
    have_all,
    header_line,
    last_n_line,
    level_parts,
    lua_d,
    lua_int,
    lua_number,
    lua_str,
    lua_tostring,
    readable_number,
    seconds_to_dhms,
    stats_lines,
    tooltip_text,
)

if TYPE_CHECKING:
    from bastproxy.libs.webview import ViewBuilder

SET_COMMAND = "#bp.aardwolf.statwin.set"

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
    "status": {"level": 180, "tnl": 1428, "align": 74},
    "base": {"name": "Tester"},
}


def char(**changes: dict[str, Any]) -> dict[str, Any]:
    """A copy of the made-up character with some values changed."""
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


def vis(text: str) -> str:
    """The visible text of a line with colour codes."""
    return "".join(span["text"] for span in to_spans(text))


def visible_lines(char_data: dict[str, Any]) -> list[str]:
    """The 12 Stats lines as shown."""
    return [vis(line) for line in stats_lines(char_data)]


# the Stats tab, line by line


def test_stats_line_1_strength_and_hp() -> None:
    """Line 1: Strength str/maxstr three wide, HP as wide as the maximum."""
    assert visible_lines(CHAR)[0] == "Strength      : 233/110    HP    : 5280/5280"


def test_stats_line_2_intelligence_and_mana() -> None:
    """Line 2: Intelligence, Mana as wide as the maximum."""
    assert visible_lines(CHAR)[1] == "Intelligence  : 177/100    Mana  : 4390/4390"


def test_stats_line_3_wisdom_and_moves_width_follows_maxmoves() -> None:
    """Line 3: Moves is as wide as maxmoves (the original used a nil field and got 3)."""
    assert visible_lines(CHAR)[2] == "Wisdom        : 213/131    Moves : 5185/5185"
    lines = visible_lines(char(vitals={"moves": 7}, maxstats={"maxmoves": 12345}))
    assert lines[2] == "Wisdom        : 213/131    Moves :     7/12345"


def test_stats_line_4_dexterity_and_saves_width_follows_saves() -> None:
    """Line 4: Saves is as wide as the value (the original used the hitroll field)."""
    assert visible_lines(CHAR)[3] == "Dexterity     : 329/182    Saves : 51"
    assert (
        visible_lines(char(stats={"saves": 1234}))[3] == "Dexterity     : 329/182    Saves : 1234"
    )


def test_stats_line_5_constitution_and_hr() -> None:
    """Line 5: Constitution, HR as wide as itself."""
    assert visible_lines(CHAR)[4] == "Constitution  : 181/108    HR    : 309"
    assert visible_lines(char(stats={"hr": 5}))[4] == "Constitution  : 181/108    HR    : 5"


def test_stats_line_6_luck_and_dr() -> None:
    """Line 6: Luck, DR as wide as itself."""
    assert visible_lines(CHAR)[5] == "Luck          : 245/157    DR    : 371"
    assert visible_lines(char(stats={"dr": 12345}))[5] == "Luck          : 245/157    DR    : 12345"


def test_stats_line_7_total_is_four_wide_with_a_two_space_separator() -> None:
    """Line 7: the sums, 4 wide, then 2 spaces and the alignment."""
    assert visible_lines(CHAR)[6] == "Total         : 1378/788   Align : 74"


def test_stats_line_8_trains_and_pracs() -> None:
    """Line 8: Trains seven wide, Pracs as wide as itself."""
    assert visible_lines(CHAR)[7] == "Trains        :       1    Pracs : 3"


def test_stats_line_9_xp_to_level_and_level() -> None:
    """Line 9: XP to Level seven wide, Level as wide as itself."""
    assert visible_lines(CHAR)[8] == "XP to Level   :    1428    Level : 180"


def test_stats_line_10_qp_and_tp() -> None:
    """Line 10: QP seven wide, TP as wide as itself."""
    assert visible_lines(CHAR)[9] == "QP            :    5257    TP    : 2"


def test_stats_line_11_gold() -> None:
    """Line 11: Gold as wide as itself, with no right half."""
    assert visible_lines(CHAR)[10] == "Gold          : 322802"


def test_stats_line_12_bank() -> None:
    """Line 12: Bank as wide as itself, with no right half."""
    assert visible_lines(CHAR)[11] == "Bank          : 0"


def test_stats_has_twelve_lines() -> None:
    """The tab has the 12 lines of the original and no Foe line."""
    assert len(stats_lines(CHAR)) == 12


def test_stat_colours_of_a_line() -> None:
    """Names, colons and slashes are lightseagreen; the values are white."""
    assert stats_lines(CHAR)[0] == (
        "@x037Strength      : @W233@x037/@W110    @x037HP    : @W5280@x037/@W5280"
    )


@pytest.mark.parametrize(
    ("align", "colour"),
    [(-875, "@R"), (-2500, "@R"), (-874, None), (0, None), (874, None), (875, "@Y"), (2500, "@Y")],
)
def test_align_colour_thresholds(align: int, colour: str | None) -> None:
    """z = align + 2500: red up to 1625, yellow from 3375, white between."""
    assert align_colour(align) == colour


def test_stats_align_value_takes_the_alignment_colour() -> None:
    """The alignment value on line 7 is red, yellow or white by its colour."""
    assert stats_lines(char(status={"align": -875}))[6].endswith("@x037Align : @R-875")
    assert stats_lines(char(status={"align": 875}))[6].endswith("@x037Align : @Y875")
    assert stats_lines(char(status={"align": 874}))[6].endswith("@x037Align : @W874")


def test_stats_level_value_is_green() -> None:
    """The Level value on line 9 has its own colour."""
    assert stats_lines(CHAR)[8].endswith("@x037Level : @G180")


def test_stats_gold_and_bank_values_are_gold_coloured() -> None:
    """Gold and Bank use the gold colour."""
    lines = stats_lines(CHAR)
    assert lines[10].endswith("@x037Gold          : @x220322802")
    assert lines[11].endswith("@x037Bank          : @x2200")


@pytest.mark.parametrize("package", ["vitals", "stats", "maxstats", "worth", "status", "base"])
def test_have_all_needs_each_package(package: str) -> None:
    """The original built the tab only when all six packages were there."""
    assert have_all(CHAR)
    missing = {**CHAR, package: None}
    assert not have_all(missing)
    assert not have_all({k: v for k, v in CHAR.items() if k != package})


def test_have_all_counts_an_empty_package() -> None:
    """A table with no keys is still a table in Lua."""
    assert have_all({**CHAR, "base": {}})


def test_malformed_values_raise() -> None:
    """A nil or text value where the original did arithmetic or %d raises."""
    with pytest.raises(MalformedStatsError):
        stats_lines(char(status={"align": None}))
    with pytest.raises(MalformedStatsError):
        stats_lines(char(status={"align": "abc"}))
    with pytest.raises(MalformedStatsError):
        stats_lines(char(stats={"str": None}))
    with pytest.raises(MalformedStatsError):
        stats_lines({**CHAR, "worth": "text"})


def test_format_stat_with_and_without_the_other_value() -> None:
    """name %-Ns, ' : ', cur %Ls, then '/' and other %-Ls when there is one."""
    assert vis(format_stat("Str", 5, 10, 6, 3)) == "Str    :   5/10 "
    assert vis(format_stat("Str", 5, None, 6, 3)) == "Str    :   5"
    assert format_stat("Str", 5, None, 6, 3, "@R") == "@x037Str    : @R  5"


# the lines the database tabs share


def test_format_row_default_colours() -> None:
    """name %-14s, ' :  ', data %-12s twice; the name lightseagreen, the data white."""
    assert (
        format_row("Total", 5, 6) == "@x037Total" + " " * 9 + " :  " + "@W5           6           "
    )


def test_format_row_header_colours() -> None:
    """The header rows pass lime for both the name and the data."""
    assert format_row("Type", "Levels", "Pups", "@G", "@G") == (
        "@GType" + " " * 10 + " :  " + "@GLevels      Pups        "
    )


def test_format_row_shows_nil_and_whole_floats_like_lua() -> None:
    """tostring: nil as nil, a whole float without .0, others with 14 significant digits."""
    assert vis(format_row("a", None, 5.0)).rstrip() == "a              :  nil         5"
    assert vis(format_row("a", 5.333, "x")).rstrip() == "a              :  5.333       x"


def test_dash_line_is_44_dashes() -> None:
    """The dividers are 44 dashes in a colour."""
    assert dash_line("@G") == "@G" + "-" * 44


@pytest.mark.parametrize(("count", "dashes"), [(5, 17), (10, 16), (50, 16), (1, 17)])
def test_last_n_line(count: int, dashes: int) -> None:
    """The title is 2 spaces, Last N, 2 spaces; string.rep truncates (10 gives 16 and 16)."""
    title = f"  Last {count}  "
    assert last_n_line(count) == "@G" + "-" * dashes + "@x253" + title + "@G" + "-" * dashes
    assert vis(last_n_line(count)) == "-" * dashes + title + "-" * dashes


@pytest.mark.parametrize(
    ("which", "colours"),
    [(1, ("@G", "@x253", "@x253")), (2, ("@x253", "@G", "@x253")), (3, ("@x253", "@x253", "@G"))],
)
def test_gq_last_n_line(which: int, colours: tuple[str, str, str]) -> None:
    """The title ends in (A/W/L): the letter of the filter is lime, each is a link."""
    line = gq_last_n_line(5, which, SET_COMMAND)
    assert isinstance(line, LinkLine)
    assert [segment.text for segment in line.segments] == [
        "@G" + "-" * 13 + "@x253  Last 5 (",
        f"{colours[0]}A",
        "@x253/",
        f"{colours[1]}W",
        "@x253/",
        f"{colours[2]}L",
        "@x253)  @G" + "-" * 13,
    ]
    assert [segment.link for segment in line.segments] == [
        None,
        (SET_COMMAND, ["showwhichgqs", "1"]),
        None,
        (SET_COMMAND, ["showwhichgqs", "2"]),
        None,
        (SET_COMMAND, ["showwhichgqs", "3"]),
        None,
    ]


def test_cell_line_gives_a_tooltip_only_to_cells_with_a_hint() -> None:
    """A cell with a hint carries it; an empty hint or none gives no tooltip."""
    line = cell_line("@W", [("a ", "hint a"), ("b ", ""), ("c", None)])
    assert [(segment.text, segment.tooltip) for segment in line.segments] == [
        ("@Wa ", "hint a"),
        ("@Wb ", None),
        ("@Wc", None),
    ]
    assert header_line(("QP ", "Quest points")).segments[0].text == "@x037QP "


def test_tooltip_text_is_cut_cleaned_and_never_empty() -> None:
    """A tooltip is at most 1024 characters, keeps its newline, loses other control characters."""
    assert tooltip_text("a\nb") == "a\nb"
    assert tooltip_text("a\tb\x00c") == "abc"
    assert tooltip_text("x" * 2000) == "x" * 1024
    assert tooltip_text("") is None
    assert tooltip_text("  \t ") is None


@pytest.mark.parametrize(
    ("number", "places", "text"),
    [
        (None, 2, "0"),
        (999, 2, "999"),
        (999.5, 2, "999.5"),
        (1000, 2, "1.00 K"),
        (1500, 0, "2 K"),
        (1500000, 2, "1.50 M"),
        (2000000000, 2, "2.00 B"),
        (3000000000000, 2, "3.00 T"),
    ],
)
def test_readable_number(number: object, places: int, text: str) -> None:
    """ReadableNumber: K from 1000, M, B, T; below 1000 the number as it is; nil is 0."""
    assert readable_number(number, places) == text


def test_seconds_to_dhms() -> None:
    """SecondsToDHMS: years, days, hours, minutes, and the seconds remainder."""
    assert seconds_to_dhms(0) == (0, 0, 0, 0, 0)
    assert seconds_to_dhms(93784) == (0, 1, 2, 3, 4)
    assert seconds_to_dhms(31536000 + 86400 + 5) == (1, 1, 0, 0, 5)
    assert seconds_to_dhms(65.5) == (0, 0, 0, 1, 5.5)


@pytest.mark.parametrize(
    ("seconds", "text"),
    [
        (0, "00s"),
        (5, "05s"),
        (65, "01m:05s"),
        (3600, "01h"),
        (3725, "01h:02m:05s"),
        (90061, "01d:01h:01m:01s"),
        (31536000 + 86400, "1y:01d"),
    ],
)
def test_format_time(seconds: int, text: str) -> None:
    """format_time: y, d, h, m, s parts, zero parts left out, 00s for none."""
    assert format_time(seconds) == text


@pytest.mark.parametrize(
    ("seconds", "text"),
    [
        (0, "0 s"),
        (59, "59 s"),
        (59.5, "1 m"),
        (3569, "59 m"),
        (3570, "1 h"),
        (84600, "1 d"),
        (561600, "1 w"),
        (-3, "-3 s"),
    ],
)
def test_convert_time_boundaries(seconds: float, text: str) -> None:
    """convert_time: the unit changes at 59.5 of the one below."""
    assert convert_time(seconds) == text


def test_lua_conversions() -> None:
    """lua_int truncates, lua_d turns None into 0, lua_str shows whole floats without a dot."""
    assert lua_int(3.9) == 3
    assert lua_int("7") == 7
    assert lua_d(None) == 0
    assert lua_d(4.7) == 4
    assert lua_number("2.5") == 2.5
    assert lua_str(5.0) == "5"
    assert lua_str(5.333) == "5.333"
    assert lua_str(True) == "true"
    assert lua_tostring(None) == "nil"
    assert lua_tostring(4) == "4"
    for bad in (None, True, [1], "x", float("inf")):
        with pytest.raises(MalformedStatsError):
            lua_number(bad)
    with pytest.raises(MalformedStatsError):
        lua_str(None)


def test_escape_doubles_at_signs() -> None:
    """An @ in data is doubled so it is not a colour code."""
    assert escape("a@b") == "a@@b"


def test_level_parts_use_the_correct_remort() -> None:
    """Level 403 is T0 R3 L1; the original's divisor of 202 gave remort 2 (D7)."""
    assert level_parts(403) == {"tier": 0, "redos": 0, "remort": 3, "level": 1}
    assert level_parts(1) == {"tier": 0, "redos": 0, "remort": 1, "level": 1}
    assert level_parts(None) == {"tier": -1, "redos": -1, "remort": -1, "level": -1}
    assert level_parts(0)["level"] == -1


def test_format_when_is_the_percent_c_of_the_local_time() -> None:
    """The times are os.date("%c", t)."""
    import time

    assert format_when(1000) == time.strftime("%c", time.localtime(1000))


# the view


def test_gmcp_packages_include_base() -> None:
    """The six packages of the original, and an event for each."""
    assert GMCP_PACKAGES == (
        "char.vitals",
        "char.stats",
        "char.maxstats",
        "char.worth",
        "char.status",
        "char.base",
    )
    assert set(EVENTS_GMCP) == {f"ev_libs.net.mud_gmcp_{package}" for package in GMCP_PACKAGES}


def test_hints_name_the_window_and_leave_it_closed() -> None:
    """The window is titled Stats and does not open on its own."""
    assert STATS_HINTS == {"title": "Stats", "empty": "Stats will appear when play begins."}


def test_build_placeholder_view_validates() -> None:
    """The placeholder is two centred lines and no tabs."""
    from bastproxy.libs.webview import validate_view

    view = build_placeholder_view(builder())
    validate_view(view)
    assert view["center"] is True
    assert view["body"][0]["type"] == "text"
    assert [vis_spans(line["spans"]) for line in view["body"][0]["lines"]] == [
        "Stats will appear ",
        "when play begins.",
    ]


def vis_spans(spans: list[dict[str, Any]]) -> str:
    """The text of spans."""
    return "".join(span["text"] for span in spans)


def test_build_view_has_the_tabs_with_stats_selected() -> None:
    """The view holds the given tabs and selects Stats."""
    from bastproxy.libs.webview import validate_view

    content = TabContent(
        ["@Glines", LinkLine([LinkSegment("@GA", (SET_COMMAND, ["showwhichgqs", "1"]))])],
        [RowDetail("@Wrow with body", ["body @@ line"]), RowDetail("@Wrow", [])],
    )
    tabs = [
        build_stats_tab(builder(), stats_lines(CHAR)),
        build_db_tab(builder(), "quests", "Quests", content),
    ]
    view = build_view(builder(), tabs)
    validate_view(view)
    node = view["body"][0]
    assert node["type"] == "tabs"
    assert node["selected"] == "stats"
    assert [tab["id"] for tab in node["tabs"]] == ["stats", "quests"]
    assert [tab["label"] for tab in node["tabs"]] == ["Stats", "Quests"]


def test_build_db_tab_has_lines_and_rows_with_their_tooltips() -> None:
    """The tab is a text node, then a details node per row with a body and a text node per row."""
    from bastproxy.libs.webview import validate_view

    content = TabContent(
        [
            "@Glines",
            LinkLine(
                [
                    LinkSegment("@GA", (SET_COMMAND, ["showwhichgqs", "1"]), "Show All GQs"),
                    LinkSegment("@Wb", None, "head hint"),
                ]
            ),
        ],
        [
            RowDetail(
                cell_line("@W", [("row ", "cell hint"), ("with body", None)]), ["body @@ line"]
            ),
            RowDetail(cell_line("@W", [("row", "plain\nhint")])),
        ],
    )
    tab = build_db_tab(builder(), "quests", "Quests", content)
    validate_view(build_view(builder(), [build_stats_tab(builder(), ["x"]), tab]))
    body = tab["body"]
    assert [node["type"] for node in body] == ["text", "details", "text"]
    first = body[0]["lines"]
    assert vis_spans(first[0]["spans"]) == "lines"
    link_span, hint_span = first[1]["spans"]
    assert link_span["link"] == {"command": SET_COMMAND, "args": ["showwhichgqs", "1"]}
    assert link_span["tooltip"] == "Show All GQs"
    assert hint_span["tooltip"] == "head hint"
    assert "tooltip" not in first[0]["spans"][0]
    assert vis_spans(body[1]["summary"]["spans"]) == "row with body"
    assert body[1]["summary"]["spans"][0]["tooltip"] == "cell hint"
    assert "tooltip" not in body[1]["summary"]["spans"][1]
    assert vis_spans(body[1]["body"][0]["lines"][0]["spans"]) == "body @ line"
    assert vis_spans(body[2]["lines"][0]["spans"]) == "row"
    assert body[2]["lines"][0]["spans"][0]["tooltip"] == "plain\nhint"
    assert "Column key" not in str(tab)


def test_build_placeholder_tab_is_the_centred_lines() -> None:
    """The Stats tab shows the placeholder lines while there is no data."""
    tab = build_placeholder_tab(builder())
    assert tab["id"] == "stats"
    lines = tab["body"][0]["lines"]
    assert [vis_spans(line["spans"]) for line in lines] == [
        "Stats will appear ",
        "when play begins.",
    ]
    assert all(line["align"] == "center" for line in lines)
