"""Tests for the pure helpers of the moons plugin."""

import re
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest

import aardwolf.moons.libs
from aardwolf.moons.libs import (
    COLOUR_SETTINGS,
    CYCLE,
    EVENT_ICEAGE_PASSED,
    ICEAGE_NOTE,
    MOONS,
    MOONS_HINTS,
    RISING_REGEX,
    SETTING_REGEX,
    TEXT_COLOUR,
    UNKNOWN_TEXT,
    UP,
    WINDOW_POSITIONS,
    Moons,
    advance,
    all_known,
    apply_rise,
    apply_set,
    background_error,
    badge_text,
    build_menu,
    build_moons_view,
    build_plot_lines,
    colour_error,
    convert_ticks,
    is_up,
    lost_note,
    max_lines_value,
    menu_colour,
    new_moons,
    next_union,
    plain_plot,
    position_label,
    position_value,
    step_countdown,
    union_line,
    union_message,
    zero_moons,
)

if TYPE_CHECKING:
    from bastproxy.libs.webview import ViewBuilder

COLOURS = {"black": "@x017", "white": "@W", "grey": "@x242", "three": "@G", "three_bg": ""}


def moons(black: int | None, grey: int | None, white: int | None) -> Moons:
    """Return moons at the given positions."""
    return {"black": black, "grey": grey, "white": white}


def validate_view(view: dict[str, Any]) -> None:
    """Check a view with core's validator; bastproxy is imported here, not at collection."""
    from bastproxy.libs.webview import validate_view as core_validate

    core_validate(view)


def builder() -> "ViewBuilder":
    """Return a real ViewBuilder with a converter that keeps the text as one span."""
    from bastproxy.libs.webview import ViewBuilder

    return ViewBuilder(lambda text: [{"text": text, "fg": None, "bg": None, "bold": False}])


def cmd(name: str) -> str:
    """Return the full command of a plugin command."""
    return f"#bp.aardwolf.moons.{name}"


# the trigger regexes


@pytest.mark.parametrize(
    ("line", "moon"),
    [
        ("You notice the black moon starting to fall to the east.", "black"),
        ("You notice the white moon starting to fall to the west.", "white"),
        ("You notice the grey moon starting to fall to the west.", "grey"),
    ],
)
def test_setting_regex_matches(line: str, moon: str) -> None:
    """The falling line matches and captures the moon."""
    match = re.match(SETTING_REGEX, line)
    assert match is not None
    assert match.group(1) == moon


@pytest.mark.parametrize(
    ("line", "moon"),
    [
        ("You see the black moon rise in the east.", "black"),
        ("You see the white moon rise in the west.", "white"),
        ("You see the grey moon rise in the east.", "grey"),
    ],
)
def test_rising_regex_matches(line: str, moon: str) -> None:
    """The rising line matches and captures the moon."""
    match = re.match(RISING_REGEX, line)
    assert match is not None
    assert match.group(1) == moon


@pytest.mark.parametrize(
    "line",
    [
        "You notice the red moon starting to fall to the east.",
        "You notice the black moon starting to rise to the east.",
        "You see the black moon starting to fall in the east.",
        "You notice the black moon starting to fall to the north.",
        "You notice the black moon starting to fall to the east!",
        "You notice the black moon starting to fall to the east.!",
        "x You notice the black moon starting to fall to the east.",
    ],
)
def test_setting_regex_refuses(line: str) -> None:
    """Another colour, verb or direction does not match."""
    assert re.match(SETTING_REGEX, line) is None


@pytest.mark.parametrize(
    "line",
    [
        "You see the red moon rise in the east.",
        "You see the black moon fall in the east.",
        "You see the black moon rise to the east.",
        "You see the black moon rise in the south.",
        "You see the black moon rise in the east!",
    ],
)
def test_rising_regex_refuses(line: str) -> None:
    """Another colour, verb or direction does not match."""
    assert re.match(RISING_REGEX, line) is None


def test_regexes_are_the_current_aardwolf_wording() -> None:
    """The regexes match Aardwolf's current lines exactly, with an escaped final dot."""
    assert (
        SETTING_REGEX
        == r"^You notice the (black|grey|white) moon starting to fall to the (ea|we)st\.$"
    )
    assert RISING_REGEX == r"^You see the (black|grey|white) moon rise in the (ea|we)st\.$"


@pytest.mark.parametrize(
    "line",
    [
        "You see the black moon rising in the east.",
        "You see the grey moon rising in the west.",
        "You notice the white moon falling to the west.",
        "You notice the black moon falling to the east.",
    ],
)
def test_old_wording_no_longer_matches(line: str) -> None:
    """The original's "rising in" and "falling to" lines match neither regex."""
    assert re.match(RISING_REGEX, line) is None
    assert re.match(SETTING_REGEX, line) is None


# the model


def test_model_constants() -> None:
    """The cycles and ticks up are those measured on the current Aardwolf (owner-approved)."""
    assert (CYCLE, UP) == (
        {"black": 48, "grey": 28, "white": 60},
        {"black": 13, "grey": 8, "white": 16},
    )
    assert MOONS == ("black", "grey", "white")


def test_is_up_boundaries() -> None:
    """A moon is up while the position is below its ticks up, wrapping at the cycle."""
    assert is_up("black", 12, 0)
    assert not is_up("black", 13, 0)
    assert is_up("black", 47, 1)
    assert is_up("black", 47, 13)
    assert not is_up("black", 47, 14)


def test_new_moons_and_all_known() -> None:
    """No moon is known to start; a zero position is known."""
    assert new_moons() == {"black": None, "grey": None, "white": None}
    assert not all_known(new_moons())
    assert not all_known(moons(0, 0, None))
    assert all_known(moons(0, 0, 0))


def test_apply_set_unknown_moon() -> None:
    """A moon falling that was unknown is set, with no message."""
    now = new_moons()
    assert apply_set(now, "grey") == (True, False)
    assert now["grey"] == UP["grey"] - 1


def test_apply_set_same_position() -> None:
    """A moon falling where expected changes nothing."""
    now = moons(12, None, None)
    assert apply_set(now, "black") == (False, False)
    assert now["black"] == 12


def test_apply_set_mismatch() -> None:
    """A moon falling elsewhere is reset and reported as lost."""
    now = moons(0, None, None)
    assert apply_set(now, "black") == (True, True)
    assert now["black"] == 12


def test_apply_rise_unknown_moon() -> None:
    """A moon rising that was unknown is set to 0, with no message."""
    now = new_moons()
    assert apply_rise(now, "white") == (True, False)
    assert now["white"] == 0


def test_apply_rise_zero_is_known() -> None:
    """A moon known to be at 0 is not nil: rising again changes nothing."""
    now = moons(None, None, 0)
    assert apply_rise(now, "white") == (False, False)
    assert now["white"] == 0


def test_apply_rise_mismatch() -> None:
    """A moon rising elsewhere is reset and reported as lost."""
    now = moons(None, 5, None)
    assert apply_rise(now, "grey") == (True, True)
    assert now["grey"] == 0


def test_lost_note_text() -> None:
    """The message of the original."""
    assert lost_note("grey") == "moonbot: lost the grey moon, had to reset"


def test_iceage_constants() -> None:
    """The event the iceage plugin raises and the note text."""
    assert EVENT_ICEAGE_PASSED == "ev_plugins.aardwolf.iceage_passed"
    assert ICEAGE_NOTE == "moonbot: the ice age reset the moons"


@pytest.mark.parametrize(
    "start",
    [
        (5, 20, 33),
        (0, 0, 0),
        (None, None, None),
        (3, None, 40),
    ],
)
def test_zero_moons_puts_every_moon_at_zero(start: tuple[int | None, ...]) -> None:
    """Known, unknown and mixed moons all end at 0, in place."""
    now = moons(*start)
    same = now
    zero_moons(now)
    assert now is same
    assert now == {"black": 0, "grey": 0, "white": 0}
    assert all_known(now)


def test_zero_moons_then_lines_match_the_log() -> None:
    """After an ice age the falls at 7, 12 and 15 ticks match, so no moon is lost."""
    now = new_moons()
    zero_moons(now)
    for _ in range(7):
        advance(now)
    assert apply_set(now, "grey") == (False, False)
    for _ in range(5):
        advance(now)
    assert apply_set(now, "black") == (False, False)
    for _ in range(3):
        advance(now)
    assert apply_set(now, "white") == (False, False)


def test_advance_only_known_moons_and_wraps() -> None:
    """Known moons move on one tick and wrap at their cycle; unknown ones stay unknown."""
    now = moons(47, None, 59)
    advance(now)
    assert now == {"black": 0, "grey": None, "white": 0}
    now = moons(29, 0, 10)
    advance(now)
    assert now == {"black": 30, "grey": 1, "white": 11}
    now["grey"] = 27
    advance(now)
    assert now["grey"] == 0


def test_next_union_unknown() -> None:
    """With a moon unknown there is no union to find."""
    assert next_union(new_moons()) == (None, None)
    assert next_union(moons(0, 0, None)) == (None, None)


def brute_union(now: Moons) -> tuple[int, int]:
    """Find the next union by stepping tick by tick, from the cycles alone (a cross-check)."""

    def all_up(tick: int) -> bool:
        return all(((now[moon] or 0) + tick) % CYCLE[moon] < UP[moon] for moon in MOONS)

    offset = 0
    while not all_up(offset):
        offset += 1
    duration = 1
    while all_up(offset + duration):
        duration += 1
    return offset, duration


def test_next_union_all_zero_and_all_eight() -> None:
    """All at 0: up now for 8 ticks. All at 8: the next one is 52 ticks away for 1."""
    assert next_union(moons(0, 0, 0)) == (0, 8)
    assert next_union(moons(8, 8, 8)) == (52, 1)
    assert brute_union(moons(0, 0, 0)) == (0, 8)
    assert brute_union(moons(8, 8, 8)) == (52, 1)


def test_next_union_run_table() -> None:
    """The runs of the 1680 tick period (lcm of 48, 28 and 60), from the all-zero start."""
    runs = [
        (0, 8),
        (60, 1),
        (252, 1),
        (480, 4),
        (672, 4),
        (728, 5),
        (1152, 4),
        (1204, 8),
        (1260, 1),
    ]
    for start, length in runs:
        state = moons(start % 48, start % 28, start % 60)
        assert next_union(state) == (0, length)
        if start:
            before = moons((start - 1) % 48, (start - 1) % 28, (start - 1) % 60)
            assert next_union(before) == (1, length)


def test_next_union_matches_a_brute_force_search_everywhere() -> None:
    """For every position of the 1680 tick period the search equals the tick by tick one."""
    state = moons(0, 0, 0)
    for _ in range(1680):
        offset, duration = next_union(state)
        assert offset is not None
        assert duration is not None
        assert (offset, duration) == brute_union(state)
        assert offset <= 1260
        advance(state)
    assert state == moons(0, 0, 0)


def test_step_countdown_unknown_stays_nil() -> None:
    """With a moon unknown the countdown stays nil and nothing is announced."""
    assert step_countdown(new_moons(), None, None) == (None, None, None)


def test_step_countdown_nil_with_union_now() -> None:
    """Nil countdown and the moons up now: countdown 0 and the union is announced."""
    assert step_countdown(moons(0, 0, 0), None, None) == (0, 8, 8)


def test_step_countdown_nil_with_union_later() -> None:
    """Nil countdown and a union later: the countdown is set, with no announcement."""
    assert step_countdown(moons(8, 8, 8), None, None) == (52, 1, None)


def test_step_countdown_decrements() -> None:
    """A running countdown loses one tick; no announcement before the union."""
    assert step_countdown(moons(0, 0, 0), 5, 2) == (4, 2, None)


def test_step_countdown_reaching_zero_announces() -> None:
    """The tick that brings the countdown to 0 announces the union length."""
    assert step_countdown(moons(0, 0, 0), 1, 3) == (0, 3, 3)


def test_step_countdown_during_union() -> None:
    """At countdown 0 the duration loses a tick and is announced while above 0."""
    assert step_countdown(moons(0, 0, 0), 0, 3) == (0, 2, 2)
    assert step_countdown(moons(0, 0, 0), 0, 2) == (0, 1, 1)


def test_step_countdown_recomputes_at_zero_duration() -> None:
    """When the duration runs out the next union is searched."""
    state = moons(8, 8, 8)
    assert step_countdown(state, 0, 1) == (52, 1, None)


# text


def test_convert_ticks_values() -> None:
    """Thirty seconds a tick; units joined with colons; zero seconds left out."""
    assert convert_ticks(0) == ""
    assert convert_ticks(1) == "30s"
    assert convert_ticks(2) == "1m"
    assert convert_ticks(3) == "1m:30s"
    assert convert_ticks(120) == "1h:0m"
    assert convert_ticks(121) == "1h:0m:30s"
    assert convert_ticks(2880) == "1d:0h:0m"
    assert convert_ticks(2881) == "1d:0h:0m:30s"
    assert convert_ticks(2 * 60 * 24 * 365) == "1y:0d:0h:0m"
    assert convert_ticks(2 * 60 * 24 * 365 + 1) == "1y:0d:0h:0m:30s"
    assert convert_ticks(1050) == "8h:45m"
    assert convert_ticks(210) == "1h:45m"


def test_union_line_now_and_later() -> None:
    """The two texts of the last line and the report."""
    assert union_line(0, 8) == "3 moons are up for 8 ticks (4m)!!"
    assert union_line(210, 2) == ("Next Union in 210 ticks (1h:45m) for 2 ticks (1m).")


def test_union_message_text() -> None:
    """The note shown while the moons are up."""
    assert union_message(5) == "Three moons are up for 5 ticks!"


def test_badge_text_both_cases() -> None:
    """The badge is the union length in the union colours, or the offset and the length."""
    assert badge_text(0, 8, COLOURS) == "@G Moons: 8 @w"
    assert badge_text(0, 8, {**COLOURS, "three_bg": "@z017"}) == "@G@z017 Moons: 8 @w"
    assert badge_text(210, 2, COLOURS) == " Moons: 210-2 "


# the plot


def test_plain_plot() -> None:
    """The plot command's text: the cells in brackets and the moon name."""
    lines = plain_plot(moons(0, 0, 0), 4)
    assert lines == ["[OOOOO] black", "[OOOOO] grey", "[OOOOO] white"]
    lines = plain_plot(moons(12, 7, 15), 3)
    assert lines == ["[O...] black", "[O...] grey", "[O...] white"]


@pytest.mark.parametrize("length", [0, 1, 66, 80])
def test_plot_cell_count(length: int) -> None:
    """A plot of length n has n + 1 cells."""
    for _, line in build_plot_lines(moons(30, 20, 40), length, COLOURS):
        cells = re.findall(r"@x220\.|@x017O|@x242O|@WO|@GO@w", line)
        assert len(cells) == length + 1


def test_plot_colours_per_moon() -> None:
    """An up moon is an O in its own colour; a down moon is a dot in the text colour."""
    rows = dict(build_plot_lines(moons(0, 20, 20), 0, COLOURS))
    assert rows["black"] == f"{TEXT_COLOUR}[@x017O{TEXT_COLOUR}]"
    assert rows["grey"] == f"{TEXT_COLOUR}[{TEXT_COLOUR}.{TEXT_COLOUR}]"
    assert rows["white"] == f"{TEXT_COLOUR}[{TEXT_COLOUR}.{TEXT_COLOUR}]"
    rows = dict(build_plot_lines(moons(20, 0, 20), 0, COLOURS))
    assert "@x242O" in rows["grey"]
    rows = dict(build_plot_lines(moons(20, 20, 0), 0, COLOURS))
    assert "@WO" in rows["white"]


def test_plot_union_column_on_all_three_rows() -> None:
    """Where all three are up the cell has the union colours on every row."""
    colours = {**COLOURS, "three_bg": "@z017"}
    for _, line in build_plot_lines(moons(0, 0, 0), 0, colours):
        assert line == f"{TEXT_COLOUR}[@G@z017O@w{TEXT_COLOUR}]"
    # cells 0 to 7 are the union; at 8 only black is still up, in its own colour
    rows = dict(build_plot_lines(moons(0, 0, 0), 8, colours))
    assert rows["grey"].count("@z017") == 8
    assert rows["black"].count("@z017") == 8
    assert rows["black"].count("@x017O") == 1


def test_plot_union_empty_background_has_none() -> None:
    """An empty background code adds no background to the union cell."""
    rows = dict(build_plot_lines(moons(0, 0, 0), 0, COLOURS))
    assert rows["black"] == f"{TEXT_COLOUR}[@GO@w{TEXT_COLOUR}]"
    assert "@z" not in rows["black"]


# the view and the menu


def test_view_empty_state_has_the_menu_and_no_badge() -> None:
    """With a moon unknown the view holds the empty-state line and the menu."""
    menu = build_menu(builder(), cmd, {})
    view = build_moons_view(builder(), moons(None, 0, 0), 66, COLOURS, menu)
    validate_view(view)
    lines = view["body"][0]["lines"]
    assert [span["text"] for span in lines[0]["spans"]] == [UNKNOWN_TEXT]
    assert len(lines) == 1
    assert "badge" not in view
    assert len(view["menu"]) == 6


def test_view_known_union_now() -> None:
    """Known moons: three rows with tooltips, the union line and the badge."""
    menu = build_menu(builder(), cmd, {})
    view = build_moons_view(builder(), moons(0, 0, 0), 66, COLOURS, menu)
    lines = view["body"][0]["lines"]
    assert len(lines) == 4
    tips = [line["spans"][0].get("tooltip") for line in lines]
    assert tips == ["Black moon", "Grey moon", "White moon", None]
    assert lines[3]["spans"][0]["text"] == "@G3 moons are up for 8 ticks (4m)!!@w"
    assert view["badge"][0]["text"] == "@G Moons: 8 @w"
    assert "title" not in view


def test_view_known_union_later() -> None:
    """Known moons with a union later: the line in the text colour and the plain badge."""
    menu = build_menu(builder(), cmd, {})
    view = build_moons_view(builder(), moons(8, 8, 8), 10, COLOURS, menu)
    lines = view["body"][0]["lines"]
    assert lines[3]["spans"][0]["text"] == (
        f"{TEXT_COLOUR}Next Union in 52 ticks (26m) for 1 ticks (30s)."
    )
    assert view["badge"][0]["text"] == " Moons: 52-1 "


def test_hints_open_on_first_view_only() -> None:
    """The window opens on its first view, never on every change."""
    assert MOONS_HINTS["open_on_first_view"] is True
    assert "open_on_change" not in MOONS_HINTS


def _walk(menu: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return every entry of a menu, the heads and their items."""
    found: list[dict[str, Any]] = []
    for entry in menu:
        found.append(entry)
        found.extend(entry.get("items", []))
    return found


def test_menu_has_25_entries_and_validates() -> None:
    """The menu has 25 entries, within the core's cap, and passes the real validator."""
    menu = build_menu(builder(), cmd, dict.fromkeys(COLOUR_SETTINGS, ""))
    assert len(_walk(menu)) == 25
    from bastproxy.libs.webview import MAX_MENU_ITEMS

    assert len(_walk(menu)) <= MAX_MENU_ITEMS
    view = build_moons_view(builder(), moons(0, 0, 0), 66, COLOURS, menu)
    validate_view(view)


def test_menu_colours_use_the_colour_kind() -> None:
    """The four foreground colours are colour prompts running set; the background is text."""
    menu = build_menu(
        builder(), cmd, {"black": "@r", "grey": "@x100", "white": "@W", "three": "@Y"}
    )
    items = {item["label"]: item for item in menu[0]["items"]}
    assert list(items) == [
        "Black",
        "Grey",
        "White",
        "Three moons",
        "Three moons background",
    ]
    expected = {"Black": "black_colour", "Grey": "grey_colour", "White": "white_colour"}
    expected["Three moons"] = "three_colour"
    for label, setting in expected.items():
        assert items[label]["command"] == cmd("set")
        assert items[label]["args"] == [setting]
        field = items[label]["prompt"][0]
        assert field["kind"] == "colour"
    assert items["Black"]["prompt"][0]["default"] == "@r"
    assert items["Three moons"]["prompt"][0]["default"] == "@Y"
    background = items["Three moons background"]
    assert background["command"] == cmd("set")
    assert background["args"] == ["three_bg_colour"]
    assert "kind" not in background["prompt"][0]
    assert background["prompt"][0].get("required", True) is True


def test_menu_invalid_colour_falls_back_to_the_default() -> None:
    """A stored value that is not a colour code starts the prompt on the setting's default."""
    values = {"black": "@z017", "grey": "nonsense", "white": "", "three": 5}
    menu = build_menu(builder(), cmd, values)
    items = {item["label"]: item for item in menu[0]["items"]}
    assert items["Black"]["prompt"][0]["default"] == "@x017"
    assert items["Grey"]["prompt"][0]["default"] == "@x242"
    assert items["White"]["prompt"][0]["default"] == "@W"
    assert items["Three moons"]["prompt"][0]["default"] == "@G"
    validate_view(build_moons_view(builder(), moons(0, 0, 0), 66, COLOURS, menu))


def test_menu_background_default_only_when_not_empty() -> None:
    """An empty background has no default; a stored one is the default."""
    for stored, has_default in (("", False), ("@z017", True)):
        menu = build_menu(builder(), cmd, {"three_bg": stored})
        field = menu[0]["items"][4]["prompt"][0]
        assert ("default" in field) is has_default
        validate_view(build_moons_view(builder(), moons(0, 0, 0), 66, COLOURS, menu))


def test_menu_commands_submenu() -> None:
    """The commands of the original, report to a channel with a prompt, and mreset."""
    menu = build_menu(builder(), cmd, {})
    items = menu[1]["items"]
    assert [item["label"] for item in items] == [
        "plot",
        "union",
        "print",
        "report",
        "report to channel",
        "mreset",
    ]
    assert [item["command"] for item in items] == [
        cmd(name) for name in ("plot", "union", "print", "report", "report", "mreset")
    ]
    assert "prompt" not in items[3]
    assert items[4]["prompt"][0]["name"] == "channel"


def test_menu_toggle_items_are_window_actions() -> None:
    """The Toggle items are local window actions with no command and no value."""
    menu = build_menu(builder(), cmd, {})
    assert menu[2]["label"] == "Toggle"
    actions = [item["window_action"] for item in menu[2]["items"]]
    assert actions == ["titlebar", "tabline", "resize", "lock", "shade", "header_shade"]
    for item in menu[2]["items"]:
        assert "command" not in item
        assert "window_value" not in item


def test_menu_other_items_are_prompted_commands() -> None:
    """Position... asks for one of the nine anchors; Max lines... asks for a number."""
    menu = build_menu(builder(), cmd, {})
    assert menu[3]["label"] == "Other"
    position, lines = menu[3]["items"]
    assert position["command"] == cmd("position")
    choices = position["prompt"][0]["choices"]
    assert [choice["value"] for choice in choices] == list(WINDOW_POSITIONS)
    assert lines["command"] == cmd("maxlines")
    assert lines["prompt"][0]["placeholder"] == "0-1000"
    assert "default" not in lines["prompt"][0]


def test_menu_reset_and_help() -> None:
    """The last two entries restore the settings and open the plugin help."""
    menu = build_menu(builder(), cmd, {})
    assert (menu[4]["label"], menu[4]["command"]) == ("Reset", cmd("defaults"))
    assert (menu[5]["label"], menu[5]["command"]) == ("Help", cmd("help"))


# validators and values


def test_colour_error() -> None:
    """A setting colour is one foreground code."""
    for good in ("@r", "@W", "@x000", "@x255", "@x017"):
        assert colour_error(good) is None
    for bad in ("", "r", "@z017", "@x256", "@x17", "@rr", "@q", 5, None):
        assert colour_error(bad) is not None


def test_background_error() -> None:
    """The background is empty or one @z code."""
    for good in ("", "@z000", "@z017", "@z255"):
        assert background_error(good) is None
    for bad in ("@x017", "@z256", "@z17", "red", 5, None):
        assert background_error(bad) is not None


def test_menu_colour() -> None:
    """The stored colour when valid, else the default."""
    assert menu_colour("@r", "@G") == "@r"
    assert menu_colour("@z017", "@G") == "@G"
    assert menu_colour(None, "@G") == "@G"


def test_max_lines_value() -> None:
    """A whole number from 0 to 1000 only."""
    assert max_lines_value("0") == 0
    assert max_lines_value("1000") == 1000
    assert max_lines_value("250") == 250
    for bad in ("-1", "1001", "abc", "", "1.5", " 5", "+5", "٣", None, 5, "99999"):
        assert max_lines_value(bad) is None


def test_position_value_and_label() -> None:
    """Only the nine anchors are accepted."""
    for name in WINDOW_POSITIONS:
        assert position_value(name) == name
    for bad in ("", "middle", "TOP", None, 3):
        assert position_value(bad) is None
    assert position_label("top_left") == "Top Left"


def test_constants_copy_core() -> None:
    """The copies of core's constants in the libs equal core's."""
    from bastproxy.libs import webview

    from aardwolf.moons.libs import MAX_WINDOW_LINES, PROMPT_COLOUR_PATTERN

    assert PROMPT_COLOUR_PATTERN == webview.PROMPT_COLOUR_PATTERN
    assert MAX_WINDOW_LINES == webview.MAX_WINDOW_LINES
    assert WINDOW_POSITIONS == webview.WINDOW_POSITIONS


def test_libs_import_no_bastproxy() -> None:
    """The libs module needs no bastproxy, so collecting its tests needs no BASTPROXY_HOME."""
    source = Path(aardwolf.moons.libs.__file__ or "").parent
    for path in source.glob("*.py"):
        assert (
            "import bastproxy" not in path.read_text() and "from bastproxy" not in path.read_text()
        )
