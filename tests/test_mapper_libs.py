"""Tests for the pure helpers of the mapper plugin."""

import re
from typing import Any

import pytest

from aardwolf.mapper.libs import (
    CEXIT_TEXT_COLUMNS,
    DOOR_CLOSED_REGEX,
    DOOR_KEY,
    DOOR_LOCKED_KEY_REGEX,
    DOOR_LOCKED_OTHER_REGEX,
    DOOR_TEXT_COLUMNS,
    DOOR_WARDS_REGEX,
    EXIT_TEXT_COLUMNS,
    EXITS_REGEX,
    MAX_AREA_ARG,
    NORECALL_REGEX,
    PLACE_KINDS,
    PLACE_TEXT_COLUMNS,
    PORTAL_PREFIX,
    PORTAL_TEXT_COLUMNS,
    ROOM_MARKERS,
    SEARCHES,
    TERRAIN_COLORS,
    PortalStep,
    area_arg,
    area_from_gmcp,
    area_link,
    closed_directions,
    detail_matches,
    direction_letter,
    door_direction,
    door_flags,
    exit_directions,
    is_cexit,
    is_recall_command,
    is_running,
    keep_door_flags,
    mismatch_lines,
    movement_chunks,
    movement_plan,
    open_command,
    parse_command,
    plain_exit_directions,
    portal_exit_changes,
    portal_marker,
    portal_requirement,
    portal_serial,
    portal_sort_key,
    requirement_allowed,
    requirement_level,
    resolve_portal,
    room_from_gmcp,
    room_kind,
    room_link,
    room_markers,
    room_uid,
    room_unmappable,
    route_step,
    serial_arg,
    split_command,
    step_has_wait,
    step_portal_serial,
    steps_to_commands,
    table_data,
    table_view,
    to_int,
    total_wait,
    with_door,
)

ROOM: dict[str, Any] = {
    "num": 1234,
    "name": "A Room",
    "zone": "aylor",
    "terrain": "city",
    "details": "bank,safe",
    "exits": {"n": 1235, "s": -1},
    "coord": {"id": 0, "x": 30, "y": 19, "cont": 1},
}


def step(direction: str, fromuid: str = "1") -> dict[str, Any]:
    """Return a walk step."""
    return {"fromuid": fromuid, "touid": "2", "dir": direction, "cost": 1, "requirement": None}


@pytest.mark.parametrize(
    ("info", "expected"),
    [
        ({"num": 1234}, "1234"),
        ({"num": "1234"}, "1234"),
        ({"num": -1}, None),
        ({"num": "-1"}, None),
        ({"num": 0}, None),
        ({}, None),
        ({"num": "abc"}, None),
        (None, None),
        ([1234], None),
    ],
)
def test_room_uid(info: object, expected: str | None) -> None:
    """Only a real room num gives a uid."""
    assert room_uid(info) == expected


@pytest.mark.parametrize(
    ("info", "expected"),
    [
        ({"num": -1}, True),
        ({"num": "-1"}, True),
        ({"num": 0}, True),
        ({"num": 1234}, False),
        ({}, False),
        ({"num": "abc"}, False),
        ({"num": None}, False),
        (None, False),
        ([-1], False),
    ],
)
def test_room_unmappable(info: object, expected: bool) -> None:
    """Only a message that gives num 0 or -1 is an unmappable room."""
    assert room_unmappable(info) is expected


def test_to_int() -> None:
    """Numbers convert; anything else is 0."""
    assert to_int("5") == 5
    assert to_int("x") == 0
    assert to_int(None) == 0


@pytest.mark.parametrize(
    ("state", "expected"),
    [
        (12, True),
        ("12", True),
        (3, False),
        ("8", False),
        (0, False),
        (None, None),
        ("", None),
        ("x", None),
        (True, None),
        ({}, None),
    ],
)
def test_is_running(state: object, expected: bool | None) -> None:
    """Only state 12 is running; a missing or non-numeric state is unknown."""
    assert is_running(state) is expected


def test_room_from_gmcp_full() -> None:
    """A full payload maps to the core room dict."""
    room = room_from_gmcp(ROOM, "A Room", ["noportal"])
    assert room == {
        "uid": "1234",
        "name": "A Room",
        "area": "aylor",
        "terrain": "city",
        "x": 30,
        "y": 19,
        "z": 0,
        "details": {"details": "bank,safe", "coord_id": 0, "cont": 1},
        "flags": ["noportal"],
        "exits": {"n": "1235", "s": "-1"},
    }


def test_room_from_gmcp_sparse() -> None:
    """Missing coord and exits, bad coordinates and bad exit values are handled."""
    room = room_from_gmcp({"num": 5, "exits": {"n": "x", "e": 0}}, "R", [])
    assert room["x"] is None
    assert room["y"] is None
    assert room["exits"] == {"n": "-1", "e": "-1"}
    bad = room_from_gmcp({"num": 5, "coord": {"x": "a", "y": None}}, "R", [])
    assert bad["x"] is None
    assert bad["y"] is None
    assert bad["exits"] == {}


def test_room_from_gmcp_non_continent_has_no_coords() -> None:
    """A room whose coord cont is 0 shares its area's coordinates, so x and y are unset."""
    info = {"num": 7, "coord": {"id": 3, "x": 40, "y": 12, "cont": 0}}
    room = room_from_gmcp(info, "R", [])
    assert room["x"] is None
    assert room["y"] is None
    assert room["details"]["coord_id"] == 3
    assert room["details"]["cont"] == 0


def test_room_from_gmcp_missing_cont_has_no_coords() -> None:
    """A coord without cont gives no x and y."""
    room = room_from_gmcp({"num": 7, "coord": {"id": 3, "x": 40, "y": 12}}, "R", [])
    assert room["x"] is None
    assert room["y"] is None


def test_room_from_gmcp_continent_keeps_coords() -> None:
    """A room whose coord cont is 1 keeps its x and y."""
    room = room_from_gmcp({"num": 7, "coord": {"id": 0, "x": 40, "y": 12, "cont": 1}}, "R", [])
    assert room["x"] == 40
    assert room["y"] == 12


def test_area_from_gmcp() -> None:
    """A room.area message maps to the area.add arguments."""
    data = {"id": "aylor", "name": "Aylor", "col": "@W", "texture": "x", "flags": "virtual,foo"}
    assert area_from_gmcp(data) == {
        "uid": "aylor",
        "name": "Aylor",
        "flags": ["virtual", "foo"],
        "details": {"col": "@W", "texture": "x"},
    }
    empty = area_from_gmcp({"id": "a", "flags": ""})
    assert empty is not None
    assert empty["flags"] == []
    assert area_from_gmcp({"name": "x"}) is None
    assert area_from_gmcp("x") is None


@pytest.mark.parametrize(("level", "allowed"), [(99, False), (100, True), (101, True)])
def test_requirement_level(level: int, allowed: bool) -> None:
    """The level must reach the one required."""
    assert requirement_allowed({"level": 100}, step("n"), level, 0) is allowed


@pytest.mark.parametrize(("tier", "allowed"), [(0, False), (1, True), (2, True)])
def test_requirement_tier(tier: int, allowed: bool) -> None:
    """The tier must reach the one required."""
    assert requirement_allowed({"tier": 1}, step("n"), 200, tier) is allowed


def test_requirement_empty_and_bad() -> None:
    """An empty dict allows the exit; a bad requirement blocks it."""
    assert requirement_allowed({}, step("n"), 1, 0)
    assert not requirement_allowed("x", step("n"), 201, 0)
    assert not requirement_allowed(None, step("n"), 201, 0)
    assert not requirement_allowed({"level": "5"}, step("n"), 201, 0)
    assert not requirement_allowed({"tier": True}, step("n"), 201, 0)


def test_requirement_anywhere_counts_tier_levels() -> None:
    """An exit from * adds ten levels per tier."""
    portal = step("enter", "*")
    assert requirement_allowed({"level": 105}, portal, 100, 1)
    assert not requirement_allowed({"level": 105}, step("enter"), 100, 1)
    assert not requirement_allowed({"level": 105}, portal, 100, 0)


def test_requirement_unknown_level_and_tier() -> None:
    """An unknown level counts as 201, an unknown tier as 0."""
    assert requirement_allowed({"level": 201}, step("n"), None, None)
    assert not requirement_allowed({"tier": 1}, step("n"), None, None)


@pytest.mark.parametrize(
    ("dirs", "expected"),
    [
        (["n", "n", "n", "e", "e"], ["run 3n2e"]),
        (["n"], ["n"]),
        (["n", "e"], ["run ne"]),
        (["n", "s", "n"], ["run nsn"]),
        ([], []),
    ],
)
def test_steps_to_commands_plain(dirs: list[str], expected: list[str]) -> None:
    """Plain directions are joined into a run."""
    assert steps_to_commands([step(d) for d in dirs]) == expected


def test_steps_to_commands_special() -> None:
    """A non-direction step splits the run and is sent as it is."""
    steps = [step("n"), step("enter portal"), step("e"), step("e")]
    assert steps_to_commands(steps) == ["n", "enter portal", "run 2e"]
    assert steps_to_commands([step("enter aylor", "*")]) == ["enter aylor"]
    assert steps_to_commands([step("n", "*"), step("e")]) == ["n", "e"]


def test_mismatch_lines_area() -> None:
    """An area change names both areas and both purge hints."""
    lines = mismatch_lines("12", {"area": ("old", "new")})
    assert any("area old -> new" in line for line in lines)
    assert any("purge -a old" in line for line in lines)
    assert not any("purge -r" in line for line in lines)
    assert any("#bp.client.mapper.accept 12" in line for line in lines)


def test_mismatch_lines_exits_and_both() -> None:
    """An exit side that is missing shows as none."""
    exits = {"n": (None, "5"), "s": ("6", None), "e": ("7", "8")}
    lines = mismatch_lines("12", {"exits": exits})
    assert any("n: none -> 5" in line for line in lines)
    assert any("s: 6 -> none" in line for line in lines)
    assert any("e: 7 -> 8" in line for line in lines)
    both = mismatch_lines("12", {"area": ("a", "b"), "exits": exits})
    assert any("area a -> b" in line for line in both)
    assert any("n: none -> 5" in line for line in both)
    # a retargeted or removed exit is held by the core, so it gets the accept and ignore hints
    assert any("mapper.accept 12" in line for line in lines)
    assert any("mapper.ignoreexits 12" in line for line in lines)
    # a new direction is written at once and needs no hint
    fresh = mismatch_lines("12", {"exits": {"n": (None, "5")}})
    assert any("exit n: none -> 5" in line for line in fresh)
    assert not any("mapper." in line for line in fresh)


@pytest.mark.parametrize("key", ["name", "terrain"])
def test_mismatch_lines_single_change(key: str) -> None:
    """A name or terrain change alone is shown, with no hint."""
    lines = mismatch_lines("12", {key: ("Old", "New")})
    assert lines == ["Mapper: room 12 differs from the map", f"  {key}: Old -> New"]


def test_mismatch_lines_coordinates_and_details() -> None:
    """Coordinates and detail changes are shown; a missing side is none."""
    lines = mismatch_lines(
        "12",
        {"x": (None, 4), "y": (1, 2), "z": (0, -1), "details": {"details": ("bank", "bank,shop")}},
    )
    assert "  x: none -> 4" in lines
    assert "  y: 1 -> 2" in lines
    assert "  z: 0 -> -1" in lines
    assert "  details details: bank -> bank,shop" in lines


def test_mismatch_lines_escape() -> None:
    """Every shown value goes through the escape callable."""
    lines = mismatch_lines(
        "12", {"name": ("a", "b"), "exits": {"n": ("c", None)}}, escape=lambda s: s.upper()
    )
    assert "  name: A -> B" in lines
    assert "  exit N: C -> none" in lines


@pytest.mark.parametrize(
    "differences",
    [{"area": "x"}, {"exits": [1]}, {"details": "y"}, {"exits": {"n": 5}}, {"name": ("a",)}],
)
def test_mismatch_lines_malformed(differences: dict[str, Any]) -> None:
    """A malformed payload entry is ignored."""
    assert mismatch_lines("12", differences) == ["Mapper: room 12 differs from the map"]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("You cannot recall from this room.", True),
        ("You cannot return home from this room.", True),
        ("You cannot recall from this room. You feel trapped.", True),
        ("You cannot return home from this room. Try later.", True),
        ("You cannot recall.", False),
        ("You can recall from this room.", False),
        ("Bob says 'You cannot recall from this room.'", False),
        ("You cannot portal from this room.", False),
    ],
)
def test_norecall_regex(text: str, expected: bool) -> None:
    """The norecall message matches with text after the period, like the trigger engine."""
    assert bool(re.match(NORECALL_REGEX, text)) is expected


@pytest.mark.parametrize(
    ("details", "expected"),
    [
        ({"details": "Bank, safe"}, ["Bank"]),
        ({"details": " SHOP ,bank,Trainer"}, ["Shop", "Bank"]),
        ({"details": ""}, []),
        ({"details": None}, []),
        ({"details": "shopkeeper"}, []),
        ({}, []),
        (None, []),
        ("bank", []),
        (["bank"], []),
    ],
)
def test_detail_matches(details: object, expected: list[str]) -> None:
    """Items match whole, after strip and lowercase; anything else matches nothing."""
    assert detail_matches(details, SEARCHES["shops"]) == expected


def test_split_command() -> None:
    """A command splits on ; into text and waits; empty parts go and long waits are capped."""
    assert split_command("open north;wait(2);north") == ["open north", 2.0, "north"]
    assert split_command(" a ; ;b; ") == ["a", "b"]
    assert split_command("wait(0.5)") == [0.5]
    assert split_command("wait(100)") == [40.0]
    assert split_command("wait(x);go") == ["wait(x)", "go"]
    assert split_command("") == []


@pytest.mark.parametrize(
    "text", ["", " ; ", "wait(0)", "wait(41)", "wait(x)", "go;wait(-1)", "go;wait()"]
)
def test_parse_command_refuses(text: str) -> None:
    """An empty command or a bad wait cannot be stored."""
    assert parse_command(text) is None


def test_parse_command_accepts() -> None:
    """A good command parses like split_command; the limits are allowed."""
    assert parse_command("open north;wait(2);north") == ["open north", 2.0, "north"]
    assert parse_command("wait(40)") == [40.0]
    assert parse_command("wait(0.5)") == [0.5]
    assert total_wait(["a", 2.0, "b", 0.5]) == 2.5


def test_movement_chunks_plain() -> None:
    """Plain steps still make one speedwalk in one chunk with no delay."""
    steps = [step(d) for d in ("n", "n", "n", "e", "e")]
    assert movement_chunks(steps) == [(0.0, ["run 3n2e"])]
    assert steps_to_commands(steps) == ["run 3n2e"]
    assert movement_chunks([]) == []


def test_movement_chunks_cexit_waits() -> None:
    """A cexit splits the walk; each wait starts a chunk with its delay."""
    steps = [
        step("n"),
        step("n"),
        step("open door;wait(2);e"),
        step("s"),
        step("s"),
    ]
    assert movement_chunks(steps) == [(0.0, ["run 2n", "open door"]), (2.0, ["e", "run 2s"])]
    assert steps_to_commands(steps) == ["run 2n", "open door", "e", "run 2s"]


def test_movement_chunks_portal_and_leading_wait() -> None:
    """A portal command is split on ;, and a wait first leaves an empty first chunk."""
    portal = step("hold amulet;enter;hold sword", fromuid="*")
    assert movement_chunks([portal]) == [(0.0, ["hold amulet", "enter", "hold sword"])]
    assert movement_chunks([step("wait(3);go")]) == [(0.0, []), (3.0, ["go"])]
    assert movement_chunks([step("n", fromuid="*")]) == [(0.0, ["n"])]


def test_is_cexit() -> None:
    """Only a non-plain direction from a real room is a custom exit."""
    assert is_cexit({"fromuid": "1", "dir": "open door;n"})
    assert not is_cexit({"fromuid": "1", "dir": "n"})
    assert not is_cexit({"fromuid": "*", "dir": "enter"})
    assert not is_cexit({"fromuid": "**", "dir": "recall"})
    assert not is_cexit({"fromuid": "**", "dir": "eqportal:7"})


def test_is_recall_command() -> None:
    """recall, home and hom are recalls, in any case."""
    assert all(is_recall_command(c) for c in ("recall", " Home ", "HOM"))
    assert not is_recall_command("enter portal")


def test_requirement_level_for_display() -> None:
    """The level of a requirement, or 0."""
    assert requirement_level({"level": 50}) == 50
    assert requirement_level({"tier": 1}) == 0
    assert requirement_level(None) == 0


def test_portal_sort_key() -> None:
    """Portals sort by area, then room number, then command."""
    rooms = {"9": {"area": "a"}, "10": {"area": "a"}, "5": {"area": "b"}}
    portals = [
        {"touid": "5", "dir": "x"},
        {"touid": "10", "dir": "y"},
        {"touid": "9", "dir": "z"},
        {"touid": "9", "dir": "a"},
        {"touid": "77", "dir": "q"},
    ]
    ordered = sorted(portals, key=lambda p: portal_sort_key(p, rooms.get(p["touid"])))
    assert [(p["touid"], p["dir"]) for p in ordered] == [
        ("77", "q"),
        ("9", "a"),
        ("9", "z"),
        ("10", "y"),
        ("5", "x"),
    ]


def test_resolve_portal() -> None:
    """A portal is found by #N or by its exact command."""
    portals = [{"dir": "one"}, {"dir": "two"}]
    assert resolve_portal(portals, "#2") == {"dir": "two"}
    assert resolve_portal(portals, "#9") is None
    assert resolve_portal(portals, "#0") is None
    assert resolve_portal(portals, "#x") is None
    assert resolve_portal(portals, "one") == {"dir": "one"}
    assert resolve_portal(portals, "three") is None


def test_table_data() -> None:
    """Rows become dicts keyed by the column keys, in row order."""
    assert table_data(EXIT_TEXT_COLUMNS, [("n", "1", "0"), ("s", "2", "5")]) == [
        {"exit": "n", "to": "1", "level": "0"},
        {"exit": "s", "to": "2", "level": "5"},
    ]
    assert table_data(EXIT_TEXT_COLUMNS, []) == []
    with pytest.raises(ValueError):
        table_data(EXIT_TEXT_COLUMNS, [("n", "1")])


def test_text_columns() -> None:
    """Each text column list has unique keys, today's headers and exactly name and key."""
    headers = {
        "PLACE": ["uid", "name", "area", "found"],
        "CEXIT": ["uid", "name", "area", "command", "to", "level"],
        "EXIT": ["exit", "to", "level"],
        "PORTAL": ["#", "kind", "area", "name", "to", "command", "level"],
    }
    lists = {
        "PLACE": PLACE_TEXT_COLUMNS,
        "CEXIT": CEXIT_TEXT_COLUMNS,
        "EXIT": EXIT_TEXT_COLUMNS,
        "PORTAL": PORTAL_TEXT_COLUMNS,
    }
    for kind, columns in lists.items():
        assert [c["name"] for c in columns] == headers[kind]
        assert len({c["key"] for c in columns}) == len(columns)
        assert all(set(c) == {"name", "key"} for c in columns)


COLUMNS = [
    {"name": "uid", "label": "Room", "type": "text"},
    {"name": "name", "label": "Name", "type": "text"},
    {"name": "level", "label": "Level", "type": "int"},
]
ROWS: list[list[Any]] = [
    ["10", {"text": "Beta", "href": "/x?uid=10"}, 5],
    ["2", {"text": "alpha", "href": "/x?uid=2"}, 5],
    ["3", "Gamma", 1],
    ["x", "beta two", 9],
]


def view(
    *,
    sort: str | None = None,
    descending: bool = False,
    filters: dict[str, str | int | float] | None = None,
    offset: int = 0,
    count: int = 50,
) -> tuple[list[Any], int]:
    """Run table_view over ROWS; the defaults change nothing."""
    return table_view(
        ROWS,
        COLUMNS,
        sort=sort,
        descending=descending,
        filters=filters or {},
        offset=offset,
        count=count,
    )


def test_links_hold_only_text_and_href() -> None:
    """A link cell is exactly the two keys, with the uid percent-encoded."""
    assert room_link("5", "Inn") == {"text": "Inn", "href": "/client/mapper/room?uid=5"}
    assert area_link("a b&c", "A") == {"text": "A", "href": "/client/mapper/area?uid=a+b%26c"}


def test_area_arg() -> None:
    """The area is trimmed and lower cased, empty is here, too long is refused."""
    assert area_arg("  AyLor ") == "aylor"
    assert area_arg("") == "here"
    assert area_arg("a" * MAX_AREA_ARG) == "a" * MAX_AREA_ARG
    assert area_arg("a" * (MAX_AREA_ARG + 1)) is None


def test_place_kinds_are_the_searches_and_notes() -> None:
    """The places page offers every search command."""
    assert PLACE_KINDS == ("shops", "train", "quest", "notes")


def test_table_view_without_options_keeps_order() -> None:
    """No sort and no filter returns every row in order."""
    rows, total = view()
    assert rows == ROWS
    assert total == 4


def test_table_view_sorts_text_by_link_text_and_room_numbers_by_value() -> None:
    """A link sorts by its text, digits by value before other text; descending reverses."""
    assert [r[0] for r in view(sort="uid")[0]] == ["2", "3", "10", "x"]
    assert [r[0] for r in view(sort="name")[0]] == ["2", "10", "x", "3"]
    assert [r[0] for r in view(sort="name", descending=True)[0]] == ["3", "x", "10", "2"]


def test_table_view_sort_is_stable() -> None:
    """Equal cells keep their order, ascending and descending."""
    assert [r[0] for r in view(sort="level")[0]] == ["3", "10", "2", "x"]
    assert [r[0] for r in view(sort="level", descending=True)[0]] == ["x", "10", "2", "3"]


def test_table_view_filters() -> None:
    """Text matches a part without case, a link by its text; an int matches when equal."""
    assert [r[0] for r in view(filters={"name": "BETA"})[0]] == ["10", "x"]
    assert view(filters={"level": 5})[1] == 2
    assert [r[0] for r in view(filters={"name": "beta", "level": 9})[0]] == ["x"]
    assert view(filters={"name": "zzz"}) == ([], 0)


def test_table_view_pages() -> None:
    """The offset and count pick the page; the total counts all matching rows."""
    rows, total = view(offset=1, count=2)
    assert [r[0] for r in rows] == ["2", "3"]
    assert total == 4
    assert view(offset=10) == ([], 4)


@pytest.mark.parametrize(
    ("text", "serial"),
    [("1234", 1234), (" 7 ", 7), ("0", None), ("-5", None), ("12 34", None), ("enter", None),
     ("hold 5", None), ("", None), ("\u0663", None), (5, None)],
)  # fmt: skip
def test_serial_arg(text: object, serial: int | None) -> None:
    """A single word of ascii digits above 0 is a serial."""
    assert serial_arg(text) == serial


def test_portal_marker_round_trip() -> None:
    """The marker holds the serial and reads back; other directions have none."""
    assert portal_marker(1234) == f"{PORTAL_PREFIX}1234"
    assert portal_serial(portal_marker(1234)) == 1234
    for direction in ("n", "enter portal", f"{PORTAL_PREFIX}x", f"{PORTAL_PREFIX}0", None):
        assert portal_serial(direction) is None


def test_portal_requirement() -> None:
    """The serial is always in the requirement; the level only above 0."""
    assert portal_requirement(5, 40) == {"serial": 5, "level": 40}
    assert portal_requirement(5, 0) == {"serial": 5}
    assert portal_requirement(5, -3) == {"serial": 5}


def test_requirement_allowed_ignores_serial() -> None:
    """The serial key does not change the level check."""
    anywhere = {"fromuid": "*", "dir": portal_marker(5)}
    assert requirement_allowed({"serial": 5}, anywhere, 1, 0)
    assert requirement_allowed({"serial": 5, "level": 40}, anywhere, 40, 0)
    assert not requirement_allowed({"serial": 5, "level": 40}, anywhere, 39, 0)


def test_movement_plan() -> None:
    """Item portal steps split the chunks; no item portal gives the movement chunks."""
    walk = [{"fromuid": "1", "dir": "n"}, {"fromuid": "1", "dir": "n"}]
    assert movement_plan(walk) == movement_chunks(walk)
    assert movement_plan([]) == []
    marker = portal_marker(9)
    steps = [
        {"fromuid": "1", "dir": "n"},
        {"fromuid": "*", "dir": marker},
        {"fromuid": "2", "dir": "e"},
        {"fromuid": "2", "dir": "open;wait(2);w"},
    ]
    assert movement_plan(steps) == [
        (0.0, ["n"]),
        PortalStep(9),
        (0.0, ["e", "open"]),
        (2.0, ["w"]),
    ]
    assert movement_plan(steps[1:2]) == [PortalStep(9)]
    # a marker that is not from * is a plain command
    assert movement_plan([{"fromuid": "1", "dir": marker}]) == [(0.0, [marker])]


def test_movement_plan_names_the_portal_rooms() -> None:
    """A portal step knows where it leads and which room it is used from."""
    marker = portal_marker(9)
    first = {"fromuid": "*", "dir": marker, "touid": "3"}
    walked = {"fromuid": "1", "dir": "n", "touid": "2"}
    again = {"fromuid": "*", "dir": marker, "touid": 6}
    assert movement_plan([first]) == [PortalStep(9, "3", None)]
    assert movement_plan([walked, first, again]) == [
        (0.0, ["n"]),
        PortalStep(9, "3", "2"),
        PortalStep(9, "6", "3"),
    ]
    unknown = {"fromuid": "*", "dir": marker, "touid": "-1"}
    assert movement_plan([{**walked, "touid": -1}, unknown]) == [(0.0, ["n"]), PortalStep(9)]


def made_up_room(details: object) -> dict[str, Any]:
    """Return a made-up room dict carrying the given details."""
    return {"uid": "9001", "details": details, "flags": [], "terrain": "city"}


@pytest.mark.parametrize(
    ("text", "markers"),
    [
        ("graffiti", ["G"]),
        ("pk", ["P"]),
        ("shop", ["$"]),
        ("healer", ["H"]),
        ("bank", ["B"]),
        ("trainer", ["T"]),
        ("questor", ["Q"]),
        ("graffiti,shop,pk", ["$", "P", "G"]),
        ("  PK , Shop ,Healer", ["$", "H", "P"]),
        ("shop,shop", ["$"]),
        ("fountain,Shop,unknown", ["$"]),
        ("fountain, unknown", []),
        ("", []),
    ],
)
def test_room_markers(text: str, markers: list[str]) -> None:
    """Notable details give their markers, once each, in table order."""
    assert room_markers(made_up_room({"details": text, "coord_id": 1, "cont": 0})) == markers


@pytest.mark.parametrize("details", [None, "shop", 5, {}, {"details": None}, {"details": 7}])
def test_room_markers_malformed_details(details: object) -> None:
    """Details that are not a dict with text give no markers."""
    assert room_markers(made_up_room(details)) == []


def test_room_markers_without_details_key_or_dict() -> None:
    """A room without details, or not a dict, gives no markers."""
    assert room_markers({"uid": "1"}) == []
    assert room_markers(None) == []


def test_marker_letters_are_unique() -> None:
    """Every detail has its own marker and no two share one."""
    markers = list(ROOM_MARKERS.values())
    assert len(set(markers)) == len(markers)
    assert all(len(marker) == 1 for marker in markers)
    assert not set(markers) & {"N", "R"}


def test_terrain_colors_cover_known_terrains() -> None:
    """Every known Aardwolf terrain has a valid #rgb or #rrggbb colour."""
    known = {
        "air", "cave", "city", "desert", "dungeon", "field", "forest", "hills", "inside",
        "jungle", "lava", "mountain", "road", "sand", "shore", "swamp", "underwater", "water",
    }  # fmt: skip
    assert known <= set(TERRAIN_COLORS)
    for terrain, color in TERRAIN_COLORS.items():
        assert terrain == terrain.lower()
        assert re.fullmatch(r"#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})", color), terrain


# doors


@pytest.mark.parametrize(
    ("line", "closed"),
    [
        ("(east) west", {"e"}),
        ("(north) (up) south", {"n", "u"}),
        ("north south", set()),
        ("(Down)", {"d"}),
        ("(somewhere) east", set()),
        ("", set()),
    ],
)
def test_closed_directions(line: str, closed: set[str]) -> None:
    """The directions in parentheses are the closed ones."""
    assert closed_directions(line) == closed


def test_closed_directions_needs_text() -> None:
    """Anything but text gives nothing."""
    assert closed_directions(None) == frozenset()


def test_exits_regex_captures_the_exits() -> None:
    """The exits tag line gives the text between the brackets."""
    match = re.match(EXITS_REGEX, "{exits}[ Exits: (east) west ]")
    assert match is not None
    assert match.group("exits") == "(east) west"
    assert re.match(EXITS_REGEX, "{exits}[ Exits: ]") is not None


@pytest.mark.parametrize(
    ("regex", "line", "door"),
    [
        (DOOR_CLOSED_REGEX, "The oak gate is closed.", "oak gate"),
        (DOOR_WARDS_REGEX, "Magical wards around the oak gate bounce you back.", "oak gate"),
        (DOOR_LOCKED_KEY_REGEX, "The oak gate is locked and you do not have a key.", "oak gate"),
        (DOOR_LOCKED_OTHER_REGEX, "The oak gate is locked from the other side.", "oak gate"),
    ],
)
def test_door_regexes(regex: str, line: str, door: str) -> None:
    """Each door line matches and names the door; a different line does not."""
    match = re.match(regex, line)
    assert match is not None
    assert match.group("door") == door
    assert re.match(regex, "You open the oak gate.") is None


def test_open_command_and_door_direction() -> None:
    """Only a plain direction from a real room has a door to open."""
    assert open_command("e") == "open e"
    assert door_direction({"fromuid": "1", "dir": "e"}) == "e"
    assert door_direction({"fromuid": "*", "dir": "e"}) is None
    assert door_direction({"fromuid": "1", "dir": "enter gate"}) is None
    assert door_direction(None) is None


def test_room_from_gmcp_maze_gets_ignore_exits() -> None:
    """A maze room is flagged so the core mapper ignores its exits."""
    room = room_from_gmcp({"num": 9, "details": "bank,maze"}, "R", ["noportal"])
    assert room["flags"] == ["noportal", "ignoreexits"]


def test_room_from_gmcp_non_maze_has_no_ignore_exits() -> None:
    """A room without maze in its details, or with none, gets no flag."""
    assert room_from_gmcp({"num": 9, "details": "bank,mazelike"}, "R", [])["flags"] == []
    assert room_from_gmcp({"num": 9}, "R", [])["flags"] == []


def test_room_from_gmcp_maze_is_case_insensitive_and_comma_separated() -> None:
    """Case and spaces around the comma do not matter; the flag is not doubled."""
    assert room_from_gmcp({"num": 9, "details": "Shop, MAZE ,bank"}, "R", [])["flags"] == [
        "ignoreexits"
    ]
    again = room_from_gmcp({"num": 9, "details": "maze"}, "R", ["ignoreexits"])
    assert again["flags"] == ["ignoreexits"]


def test_room_values_publishes_the_uid_and_each_flag() -> None:
    """The uid is text; details and flags become bools."""
    from aardwolf.mapper.libs import ROOM_VALUE_DETAILS, ROOM_VALUE_FLAGS, room_values

    room = {
        "uid": 1234,
        "details": {"details": "Shop, healer"},
        "flags": ["noportal"],
    }
    values = room_values(room)
    assert values["room.uid"] == "1234"
    assert values["room.is_shop"] is True
    assert values["room.is_healer"] is True
    assert values["room.is_bank"] is False
    assert values["room.is_noportal"] is True
    assert values["room.is_norecall"] is False
    assert set(values) == {"room.uid", *ROOM_VALUE_DETAILS, *ROOM_VALUE_FLAGS}


def test_room_values_maze_detail() -> None:
    """A maze room has is_maze."""
    from aardwolf.mapper.libs import room_values

    assert room_values({"uid": "1", "details": {"details": "maze"}, "flags": []})["room.is_maze"]


@pytest.mark.parametrize("room", [None, "x", [], {}, {"uid": ""}, {"uid": None}])
def test_room_values_of_no_room_is_empty(room: object) -> None:
    """Anything that is not a dict with a uid gives no values."""
    from aardwolf.mapper.libs import room_values

    assert room_values(room) == {}


def test_room_values_without_details_or_flags() -> None:
    """Missing or odd details and flags give false values."""
    from aardwolf.mapper.libs import room_values

    values = room_values({"uid": "7", "details": None, "flags": None})
    assert values["room.uid"] == "7"
    assert not any(v for k, v in values.items() if k != "room.uid")


def test_door_flags_reads_door_and_warded() -> None:
    """A warded exit is a door too; anything that is not a dict has neither flag."""
    assert door_flags(None) == (False, False)
    assert door_flags("door") == (False, False)
    assert door_flags({"level": 5}) == (False, False)
    assert door_flags({"door": True}) == (True, False)
    assert door_flags({"door": True, "warded": True}) == (True, True)
    assert door_flags({"warded": True}) == (True, True)
    assert door_flags({"door": 1}) == (False, False)


def test_with_door_merges_into_a_copy() -> None:
    """The flags are added next to other keys; nothing changes when there is nothing new."""
    assert with_door(None) == {"door": True}
    assert with_door(None, warded=True) == {"door": True, "warded": True}
    old = {"level": 40, "serial": 7}
    assert with_door(old) == {"level": 40, "serial": 7, "door": True}
    assert old == {"level": 40, "serial": 7}
    assert with_door({"door": True}) is None
    assert with_door({"door": True, "warded": True}, warded=True) is None
    assert with_door({"door": True, "warded": True}) is None
    assert with_door({"door": True}, warded=True) == {"door": True, "warded": True}
    assert with_door("odd") is None
    assert with_door(["odd"], warded=True) is None


def test_keep_door_flags_carries_the_old_flags_over() -> None:
    """A new requirement keeps the door keys the old one had, and only those."""
    assert keep_door_flags(None, None) is None
    assert keep_door_flags({"level": 40}, None) == {"level": 40}
    assert keep_door_flags(None, {"level": 5}) is None
    assert keep_door_flags(None, {"level": 5, "door": True}) == {"door": True}
    assert keep_door_flags({"level": 40}, {"door": True, "warded": True}) == {
        "level": 40,
        "door": True,
        "warded": True,
    }
    assert keep_door_flags({"level": 40}, "odd") == {"level": 40}


def test_route_step_finds_the_openable_step_of_a_room() -> None:
    """The first step leaving the room by a plain direction; none for a custom exit."""
    route = [
        {"fromuid": "1", "dir": "enter gate"},
        {"fromuid": "2", "dir": "e"},
        {"fromuid": "3", "dir": "n"},
    ]
    assert route_step(route, "2") == {"fromuid": "2", "dir": "e"}
    assert route_step(route, "1") is None
    assert route_step(route, "9") is None
    assert route_step([], "2") is None


def test_door_keys_do_not_change_who_may_use_an_exit() -> None:
    """requirement_allowed looks only at level and tier."""
    exit_dict = {"fromuid": "1", "dir": "e"}
    assert requirement_allowed({"door": True, "warded": True}, exit_dict, 1, 0)
    assert requirement_allowed({"level": 40, "door": True}, exit_dict, 50, 0)
    assert not requirement_allowed({"level": 40, "door": True}, exit_dict, 10, 0)


def test_door_text_columns_and_key() -> None:
    """The doors table has the exit, where it leads and whether it is warded."""
    assert [c["name"] for c in DOOR_TEXT_COLUMNS] == ["exit", "to", "warded"]
    assert DOOR_KEY == "door"


@pytest.mark.parametrize(
    ("line", "listed"),
    [
        ("(east) west", {"e", "w"}),
        ("north (south) up down", {"n", "s", "u", "d"}),
        ("(North)", {"n"}),
        ("(door) west", {"w"}),
        ("", set()),
    ],
)
def test_exit_directions(line: str, listed: set[str]) -> None:
    """Every plain direction of an exits line counts, open or closed."""
    assert exit_directions(line) == listed


def test_exit_directions_needs_text() -> None:
    """Anything but text gives nothing."""
    assert exit_directions(None) == frozenset()


def test_plain_exit_directions_keeps_plain_exits_only() -> None:
    """A custom exit is not a plain direction."""
    exits = [{"dir": "n"}, {"dir": "s"}, {"dir": "enter shop"}]
    assert plain_exit_directions(exits) == {"n", "s"}


def _stored(
    serial: int, touid: str, level: int | None = None, fromuid: str = "*"
) -> dict[str, Any]:
    """Return a stored item portal exit."""
    return {
        "fromuid": fromuid,
        "dir": portal_marker(serial),
        "touid": touid,
        "cost": 1,
        "requirement": portal_requirement(serial, 0 if level is None else level),
    }


PORTAL_RECORDS = {"a swirling portal": {"touid": "10"}}


def test_portal_exit_changes_adds_for_a_carried_name() -> None:
    """A carried portal with a record gets an exit from *, with the item's level."""
    carried = [{"serial": 7, "name": "a swirling portal", "level": 50}]
    add, remove = portal_exit_changes(PORTAL_RECORDS, carried, [])
    assert add == [_stored(7, "10", 50)]
    assert remove == []


def test_portal_exit_changes_level_override() -> None:
    """A level in the record replaces the item's; 0 leaves the level out."""
    carried = [{"serial": 7, "name": "a swirling portal", "level": 50}]
    records = {"a swirling portal": {"touid": "10", "level": 20}}
    assert portal_exit_changes(records, carried, [])[0] == [_stored(7, "10", 20)]
    records = {"a swirling portal": {"touid": "10", "level": 0}}
    assert portal_exit_changes(records, carried, [])[0] == [_stored(7, "10")]


def test_portal_exit_changes_removes_what_is_not_carried() -> None:
    """An exit of a serial not carried goes, from * and from **; other exits stay."""
    stored = [
        _stored(7, "10", 50),
        _stored(8, "10", 50, "**"),
        {"fromuid": "*", "dir": "hold 7;enter", "touid": "3", "cost": 1, "requirement": None},
    ]
    add, remove = portal_exit_changes(PORTAL_RECORDS, [], stored)
    assert add == []
    assert remove == [("*", portal_marker(7)), ("**", portal_marker(8))]


def test_portal_exit_changes_without_a_record() -> None:
    """A carried portal whose name has no record, or no room, gets no exit."""
    carried = [{"serial": 7, "name": "another portal", "level": 5}]
    assert portal_exit_changes(PORTAL_RECORDS, carried, []) == ([], [])
    carried = [{"serial": 7, "name": "a swirling portal", "level": 5}]
    assert portal_exit_changes({"a swirling portal": {"touid": ""}}, carried, []) == ([], [])


def test_portal_exit_changes_moves_a_copy_from_the_other_kind() -> None:
    """An exit under ** is removed and the one under * is added."""
    carried = [{"serial": 7, "name": "a swirling portal", "level": 50}]
    add, remove = portal_exit_changes(PORTAL_RECORDS, carried, [_stored(7, "10", 50, "**")])
    assert add == [_stored(7, "10", 50)]
    assert remove == [("**", portal_marker(7))]


def test_portal_exit_changes_no_churn() -> None:
    """Exits already as wanted give no change; a changed room or level is added again."""
    carried = [{"serial": 7, "name": "a swirling portal", "level": 50}]
    assert portal_exit_changes(PORTAL_RECORDS, carried, [_stored(7, "10", 50)]) == ([], [])
    assert portal_exit_changes(PORTAL_RECORDS, carried, [_stored(7, "11", 50)])[0] == [
        _stored(7, "10", 50)
    ]
    assert portal_exit_changes(PORTAL_RECORDS, carried, [_stored(7, "10", 40)])[0] == [
        _stored(7, "10", 50)
    ]


def test_portal_exit_changes_same_name_twice_and_rebought() -> None:
    """Two carried serials of a name each get an exit; a re-bought serial replaces the old."""
    carried = [
        {"serial": 7, "name": "a swirling portal", "level": 50},
        {"serial": 9, "name": "a swirling portal", "level": 50},
    ]
    add, remove = portal_exit_changes(PORTAL_RECORDS, carried, [])
    assert [e["dir"] for e in add] == [portal_marker(7), portal_marker(9)]
    assert remove == []
    add, remove = portal_exit_changes(PORTAL_RECORDS, carried[1:], [_stored(7, "10", 50)])
    assert [e["dir"] for e in add] == [portal_marker(9)]
    assert remove == [("*", portal_marker(7))]


def test_movement_plan_before_opens_ahead_of_a_step() -> None:
    """`before` puts commands in a chunk of their own just before a non-portal step."""
    marker = portal_marker(9)
    steps = [
        {"fromuid": "*", "dir": marker},
        {"fromuid": "2", "dir": "e"},
        {"fromuid": "3", "dir": "n"},
        {"fromuid": "4", "dir": "w"},
    ]
    before = {("3", "n"): ["open n"]}
    assert movement_plan(steps, before) == [
        PortalStep(9),
        (0.0, ["e"]),
        (0.0, ["open n"]),
        (0.0, ["run nw"]),
    ]
    assert movement_plan(steps, None) == movement_plan(steps)
    assert movement_plan(steps, {}) == movement_plan(steps)


def test_step_portal_serial() -> None:
    """Only a portal marker from * names a serial."""
    marker = portal_marker(9)
    assert step_portal_serial({"fromuid": "*", "dir": marker}) == 9
    assert step_portal_serial({"fromuid": "1", "dir": marker}) is None
    assert step_portal_serial({"fromuid": "*", "dir": "n"}) is None


@pytest.mark.parametrize(
    ("command", "waits"),
    [
        ("a;wait(2);b", True),
        ("a;wait(0);b", True),
        ("enter portal;wait(1.5);say hi", True),
        ("n", False),
        ("open n;n", False),
        (portal_marker(9), False),
        ("a;wait(x);b", False),
    ],
)
def test_step_has_wait(command: str, waits: bool) -> None:
    """A `wait(N)` part counts, even one of 0 seconds."""
    assert step_has_wait({"dir": command}) is waits


@pytest.mark.parametrize(
    ("command", "letter"),
    [
        ("n", "n"),
        ("down", "d"),
        (" Down ", "d"),
        ("NORTH", "n"),
        ("up", "u"),
        ("dow", None),
        ("enter gate", None),
        ("", None),
        (5, None),
    ],
)
def test_direction_letter(command: object, letter: str | None) -> None:
    """A letter or a direction word is its plain direction; anything else is not."""
    assert direction_letter(command) == letter


def test_door_direction_counts_a_direction_word() -> None:
    """A word step from a real room has its plain letter's door; from anywhere it has none."""
    assert door_direction({"fromuid": "1", "dir": "down"}) == "d"
    assert door_direction({"fromuid": "1", "dir": "East"}) == "e"
    assert door_direction({"fromuid": "*", "dir": "down"}) is None
    assert door_direction({"fromuid": "**", "dir": "down"}) is None


@pytest.mark.parametrize(
    ("text", "kind"),
    [
        ("shop", "shop"),
        ("healer", "healer"),
        ("guild", "guild"),
        ("trainer", "trainer"),
        ("questor", "questor"),
        ("bank", "bank"),
        ("safe", "safe"),
        ("safe, bank, shop", "shop"),
        ("bank,safe", "bank"),
        ("  SAFE , Guild ", "guild"),
        ("graffiti, fountain", None),
        ("pk", None),
        ("shopkeeper", None),
        ("", None),
    ],
)
def test_room_kind(text: str, kind: str | None) -> None:
    """A room's kind is the first kind detail in ROOM_KINDS order, or None."""
    assert room_kind(made_up_room({"details": text, "coord_id": 1, "cont": 0})) == kind


@pytest.mark.parametrize("details", [None, "shop", 5, {}, {"details": None}, {"details": 7}])
def test_room_kind_malformed_details(details: object) -> None:
    """Details that are not a dict with text give no kind."""
    assert room_kind(made_up_room(details)) is None


def test_room_kind_without_details_key_or_dict() -> None:
    """A room without details, or not a dict, has no kind."""
    assert room_kind({"uid": "1"}) is None
    assert room_kind("shop") is None
    assert room_kind(None) is None
