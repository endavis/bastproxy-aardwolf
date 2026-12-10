"""Tests for the area list read of the mapper plugin, on made-up ``areas keywords`` output."""

import re
from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace

import pytest
from test_mapper_plugin import ROOM_A, Env, make

from aardwolf.mapper.libs import (
    ALL_LINES_ID,
    AREAS_COMMAND,
    AREAS_COOLDOWN,
    AREAS_MAX_LINES,
    AREAS_START_REGEX,
    AREAS_TIMEOUT_EVENT,
    AREAS_TYPE,
    AreaRow,
    AreasReader,
    area_needs_name,
    fix_area_name,
    keep_level_details,
    merge_area_row,
)

DASHES = "-" * 63
START = "[ Listing all areas in range 1 to 201 ]"
HEADER = "From To   Lock  Keyword  Area Name"
END = "'Lock' means you cannot enter until you are that level or higher."
LISTING = [
    "",
    START,
    HEADER,
    "  1  20      alpha     The Alpha Fields",
    " 10  50  30  beta      Beta Keep  of  Rust ",
    " 40  90   0  abyss     The Abyssal Caverns of Sahuagi",
    "100 120 110  dark      The Darkside of the Fractured",
    DASHES,
    END,
]


def feed_all(reader: AreasReader, lines: list[str]) -> bool:
    """Feed lines; return True when one of them ended the read."""
    return any(reader.feed(line) for line in lines)


def test_reader_parses_rows_with_and_without_lock() -> None:
    """Rows keep their levels; a missing lock is 0; names are fixed up and stripped."""
    reader = AreasReader()
    assert feed_all(reader, LISTING)
    assert reader.ok
    assert reader.rows == [
        AreaRow("alpha", "The Alpha Fields", 1, 20, 0),
        AreaRow("beta", "Beta Keep  of  Rust", 10, 50, 30),
        AreaRow("abyss", "The Abyssal Caverns of Sahuagin", 40, 90, 0),
        AreaRow("dark", "The Darkside of the Fractured Lands", 100, 120, 110),
    ]


def test_reader_ignores_lines_before_the_listing() -> None:
    """A row-like line before the listing line is not an area."""
    reader = AreasReader()
    assert not reader.feed("  1  20  early  Not An Area")
    assert not reader.feed("<10hp>", True)
    assert feed_all(reader, LISTING)
    assert [r.keyword for r in reader.rows] == ["alpha", "beta", "abyss", "dark"]


def test_reader_header_case_insensitive_and_wrong_header() -> None:
    """The fourth column must be keyword, whatever the case."""
    reader = AreasReader()
    assert feed_all(reader, [START, "From To Lock KEYWORD Area Name", " 1 2 a Area A", END])
    assert reader.ok
    other = AreasReader()
    assert feed_all(other, [START, "From To   Lock  Author  Area Name"])
    assert not other.ok
    assert "Author" in other.reason


def test_reader_rows_after_dashes_are_not_areas() -> None:
    """Only rows between the header and the dashed line count."""
    reader = AreasReader()
    lines = [START, HEADER, " 1 2 a Area A", DASHES, " 3 4 b Area B", END]
    assert feed_all(reader, lines)
    assert [r.keyword for r in reader.rows] == ["a"]


def test_reader_prompt_before_end() -> None:
    """A prompt fails the read before the dashes and ends it after them."""
    early = AreasReader()
    feed_all(early, [START, HEADER, " 1 2 a Area A"])
    assert early.feed("<10hp>", True)
    assert not early.ok
    assert early.reason
    late = AreasReader()
    feed_all(late, [START, HEADER, " 1 2 a Area A", DASHES])
    assert late.feed("<10hp>", True)
    assert late.ok


def test_reader_no_rows_fails() -> None:
    """A reply without a single area is a failure."""
    reader = AreasReader()
    assert feed_all(reader, [START, HEADER, DASHES, END])
    assert not reader.ok
    assert reader.reason == "no areas in the reply"


def test_reader_line_cap_counts_lines_before_the_listing() -> None:
    """Past the cap the read fails, lines before the listing included."""
    reader = AreasReader()
    for _ in range(AREAS_MAX_LINES):
        assert not reader.feed("noise")
    assert reader.feed("noise")
    assert not reader.ok
    assert "lines" in reader.reason
    assert not reader.feed("more")


def test_reader_start_forgets() -> None:
    """start() clears the last read."""
    reader = AreasReader()
    feed_all(reader, LISTING)
    reader.start()
    assert reader.rows == []
    assert not reader.finished
    assert not reader.ok


def test_fix_area_name() -> None:
    """Only the listed names change."""
    assert fix_area_name("The Abyssal Caverns of Sahuagi") == "The Abyssal Caverns of Sahuagin"
    assert fix_area_name("The Alpha Fields") == "The Alpha Fields"


def test_area_needs_name() -> None:
    """A missing area and an area with a blank name need one."""
    assert area_needs_name(None)
    assert area_needs_name({"name": "  "})
    assert area_needs_name({})
    assert not area_needs_name({"name": "Alpha"})


def test_merge_area_row_new_and_stored() -> None:
    """A stored name, flags and details win; the level range is added."""
    row = AreaRow("alpha", "Listed Name", 1, 20, 5)
    new = merge_area_row(row, None)
    assert new == {
        "uid": "alpha",
        "name": "Listed Name",
        "flags": [],
        "details": {"from": 1, "to": 20, "lock": 5},
    }
    stored = {"name": "Stored", "flags": ["pk"], "details": {"x": 1, "from": 99}}
    merged = merge_area_row(row, stored)
    assert merged["name"] == "Stored"
    assert merged["flags"] == ["pk"]
    assert merged["details"] == {"x": 1, "from": 1, "to": 20, "lock": 5}
    assert stored["details"] == {"x": 1, "from": 99}
    assert merge_area_row(row, {"name": "", "flags": ["a"]})["name"] == "Listed Name"


def test_keep_level_details() -> None:
    """The stored level range is carried over unless the new details have it."""
    stored = {"details": {"from": 1, "to": 20, "lock": 0, "other": 1}}
    assert keep_level_details({"x": 2}, stored) == {"x": 2, "from": 1, "to": 20, "lock": 0}
    assert keep_level_details({"from": 5}, stored)["from"] == 5
    assert keep_level_details({"x": 2}, None) == {"x": 2}


# the plugin


def line(text: str, prompt: bool = False) -> SimpleNamespace:
    """Return a line object as the every-line trigger gives it."""
    return SimpleNamespace(noansi=text, is_prompt=prompt)


def reply(env: Env, lines: list[str]) -> None:
    """Send lines to the plugin the way the every-line trigger does."""
    for text in lines:
        env.fake.record = {"line": line(text)}
        func = env.fake.trigger_regs.get(ALL_LINES_ID)
        if func is None:
            return
        func()


@pytest.fixture
def areas(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Env]:
    """A loaded plugin with an active character."""
    made = make(monkeypatch, tmp_path, {})
    made.fake.active = True
    made.fake.settings["autoareas"] = True
    yield made
    for task in made.fake.tasks:
        task.close()


def started(env: Env) -> None:
    """The queue sends the queued command: run its beforef."""
    env.fake.types[AREAS_TYPE]["beforef"]()


def test_registers_type_and_timeout_event(areas: Env) -> None:
    """The command type hides the reply and the timeout event is registered; no triggers yet."""
    kind = areas.fake.types[AREAS_TYPE]
    assert kind["cmd"] == AREAS_COMMAND
    assert kind["hide_output"] is True
    assert kind["hide_max"] == AREAS_MAX_LINES + 2
    assert AREAS_TIMEOUT_EVENT in areas.fake.event_regs
    assert ALL_LINES_ID in areas.fake.trigger_regs
    assert not areas.plugin._areas_listening
    assert areas.fake.settings["autoareas"] is True
    from aardwolf.mapper import PLUGIN_DEPENDENCIES

    assert "plugins.core.mudcmds" in PLUGIN_DEPENDENCIES


def test_readareas_guards(areas: Env) -> None:
    """The command fails when the character is inactive or a read is under way."""
    areas.fake.active = False
    result = areas.plugin._command_readareas()
    assert not result.success
    assert areas.fake.queued == []
    areas.fake.active = True
    result = areas.plugin._command_readareas()
    assert result.success
    assert result.message == ["Mapper areas: reading the area list"]
    assert areas.fake.queued == [AREAS_TYPE]
    assert not areas.plugin._command_readareas().success
    assert areas.fake.queued == [AREAS_TYPE]


def test_full_read_merges_and_reports(areas: Env) -> None:
    """A read stores each area, keeps stored names and flags, and tells the client."""
    areas.fake.areas["beta"] = {
        "uid": "beta",
        "name": "Kept Name",
        "flags": ["pk"],
        "details": {"x": 1},
    }
    areas.plugin._command_readareas()
    started(areas)
    assert areas.fake.started == [AREAS_TYPE]
    assert ALL_LINES_ID in areas.fake.trigger_regs
    reply(areas, LISTING)
    assert not areas.plugin._areas_listening
    assert areas.fake.finished == [AREAS_TYPE]
    assert areas.sent[-1] == ["Mapper areas: 4 areas read"]
    stored = areas.fake.areas
    assert stored["alpha"]["name"] == "The Alpha Fields"
    assert stored["alpha"]["details"] == {"from": 1, "to": 20, "lock": 0}
    assert stored["beta"]["name"] == "Kept Name"
    assert stored["beta"]["flags"] == ["pk"]
    assert stored["beta"]["details"] == {"x": 1, "from": 10, "to": 50, "lock": 30}
    assert stored["abyss"]["name"] == "The Abyssal Caverns of Sahuagin"
    assert areas.plugin._areas_covered == {"alpha", "beta", "abyss", "dark"}
    assert not areas.plugin._areas_reading


def test_failed_read_reports_reason(areas: Env) -> None:
    """A prompt before the end fails the read with its reason and still finishes the command."""
    areas.plugin._command_readareas()
    started(areas)
    reply(areas, [START, HEADER, " 1 2 a Area A"])
    areas.fake.record = {"line": line("<1hp>", True)}
    areas.fake.trigger_regs[ALL_LINES_ID]()
    assert areas.sent[-1][0].startswith("Mapper areas: the area list could not be read (")
    assert areas.fake.areas == {}
    assert areas.fake.finished == [AREAS_TYPE]


def test_refused_batch_reports(areas: Env) -> None:
    """A batch the mapper refuses is a failure, with nothing counted as covered."""
    areas.fake.batch_refused = True
    areas.plugin._command_readareas()
    started(areas)
    reply(areas, LISTING)
    assert areas.sent[-1] == [
        "Mapper areas: the area list could not be read (the mapper refused a batch)"
    ]
    assert areas.plugin._areas_covered == set()
    assert areas.fake.finished == [AREAS_TYPE]


def test_timeout_aborts_and_reports(areas: Env) -> None:
    """The timeout event stops the read and tells the client."""
    areas.plugin._command_readareas()
    started(areas)
    areas.fake.event_regs[AREAS_TIMEOUT_EVENT]()
    assert not areas.plugin._areas_listening
    assert not areas.plugin._areas_reading
    assert areas.sent[-1] == ["Mapper areas: the area list could not be read (timed out)"]
    areas.fake.event_regs[AREAS_TIMEOUT_EVENT]()
    assert len(areas.sent) == 1


def test_disconnect_aborts_but_keeps_covered_and_last_run(areas: Env) -> None:
    """A dropped link ends a read but the guards' memory stays."""
    areas.plugin._areas_covered.add("alpha")
    areas.plugin._command_readareas()
    last = areas.plugin._areas_last_run
    started(areas)
    areas.plugin._eventcb_disconnect()
    assert not areas.plugin._areas_listening
    assert not areas.plugin._areas_reading
    assert areas.plugin._areas_covered == {"alpha"}
    assert areas.plugin._areas_last_run == last
    assert areas.sent == []


def test_gmcp_area_carries_level_details(areas: Env) -> None:
    """A room.area message keeps the stored level range."""
    areas.fake.areas["aylor"] = {"uid": "aylor", "name": "", "details": {"from": 1, "to": 9}}
    areas.area_info({"id": "aylor", "name": "Aylor", "flags": "", "extra": 1})
    call = next(c for c in areas.fake.calls if c[0].endswith("area.add"))
    assert call[2]["details"] == {"extra": 1, "from": 1, "to": 9}


# the automatic read


def enter(env: Env, zone: str = "aylor", num: int = 1234) -> None:
    """The character moves into a made-up room of a zone."""
    env.move({**ROOM_A, "num": num, "zone": zone})


def test_auto_read_runs_once_for_an_unknown_zone(areas: Env) -> None:
    """An unnamed zone queues one read; the same zone again does not."""
    enter(areas)
    assert areas.fake.queued == [AREAS_TYPE]
    started(areas)
    reply(areas, LISTING)
    assert areas.sent[-1] == ["Mapper areas: 4 areas read (automatic: area aylor was unknown)"]
    enter(areas, num=1235)
    assert areas.fake.queued == [AREAS_TYPE]


def test_auto_read_guards(areas: Env) -> None:
    """Each guard stops the read on its own."""
    areas.fake.settings["autoareas"] = False
    enter(areas, "z1", 1)
    assert areas.fake.queued == []
    areas.fake.settings["autoareas"] = True
    areas.fake.active = False
    enter(areas, "z2", 2)
    assert areas.fake.queued == []
    areas.fake.active = True
    areas.fake.areas["z3"] = {"uid": "z3", "name": "Known"}
    enter(areas, "z3", 3)
    assert areas.fake.queued == []
    enter(areas, "", 4)
    assert areas.fake.queued == []
    enter(areas, "z4", 5)
    assert areas.fake.queued == [AREAS_TYPE]
    # a read is pending: another unknown zone does not queue a second one
    enter(areas, "z5", 6)
    assert areas.fake.queued == [AREAS_TYPE]


def test_auto_read_cooldown_and_new_zone(areas: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    """A new unknown zone waits for the cooldown; a failed zone is not retried."""
    clock = [1000.0]
    monkeypatch.setattr(type(areas.plugin), "_now", staticmethod(lambda: clock[0]))
    enter(areas, "z1", 1)
    started(areas)
    reply(areas, [START, HEADER])
    areas.fake.event_regs[AREAS_TIMEOUT_EVENT]()
    clock[0] += AREAS_COOLDOWN - 1
    enter(areas, "z2", 2)
    assert areas.fake.queued == [AREAS_TYPE]
    clock[0] += 1
    enter(areas, "z1", 3)
    assert areas.fake.queued == [AREAS_TYPE]
    enter(areas, "z2", 4)
    assert areas.fake.queued == [AREAS_TYPE, AREAS_TYPE]


def test_character_active_hook_uses_the_cached_room(areas: Env) -> None:
    """When the character becomes active, the cached room's zone is checked."""
    areas.fake.gmcp["room.info"] = {**ROOM_A, "zone": "late"}
    areas.fake.active = True
    areas.plugin._phook_character_active()
    assert areas.fake.queued == [AREAS_TYPE]
    areas.plugin._phook_character_active()
    assert areas.fake.queued == [AREAS_TYPE]


def test_character_active_hook_without_a_room(areas: Env) -> None:
    """No cached room, no read."""
    areas.plugin._phook_character_active()
    assert areas.fake.queued == []


def test_reload_keeps_guard_state(areas: Env) -> None:
    """The covered zones and the last run are saved over a reload."""
    assert set(areas.plugin.attributes_to_save_on_reload) == {"_areas_covered", "_areas_last_run"}


# the reply as the MUD sends it, colour codes stripped: the first line is indented and every line
# ends with a carriage return
REAL_LISTING = [
    "\r",
    "              [ Listing all areas in range 1 to 210 ]\r",
    "\r",
    "From To   Lock  Keyword          Area Name    \r",
    "---- ---- ----  ---------------  ------------------------------\r",
    "   1    5       farm             Pine Hollow Farm\r",
    " 140  160  100  moss            The Abyssal Caverns of Sahuagi\r",
    "-" * 63 + "\r",
    "\r",
    "'Lock' means you cannot enter until you are that level or higher.\r",
    "\r",
]


def test_reader_reads_the_indented_reply_with_carriage_returns() -> None:
    """The start line is indented and every line ends with a carriage return."""
    reader = AreasReader()
    assert feed_all(reader, REAL_LISTING)
    assert reader.ok
    assert reader.rows == [
        AreaRow("farm", "Pine Hollow Farm", 1, 5, 0),
        AreaRow("moss", "The Abyssal Caverns of Sahuagin", 140, 160, 100),
    ]


def test_start_regex_matches_the_indented_line_as_mudcmds_searches_it() -> None:
    """mudcmds compiles the regex and searches the colour-stripped line."""
    start = re.compile(AREAS_START_REGEX)
    assert start.search("              [ Listing all areas in range 1 to 210 ]\r")
    assert start.search("[ Listing all areas in range 1 to 210 ]")
    assert not start.search("[ Listing all areas in range 1 to x ]")


def test_indented_reply_through_the_plugin(areas: Env) -> None:
    """A whole indented reply sent line by line is stored."""
    areas.plugin._command_readareas()
    started(areas)
    reply(areas, REAL_LISTING)
    assert areas.sent[-1] == ["Mapper areas: 2 areas read"]
    assert areas.fake.areas["farm"]["name"] == "Pine Hollow Farm"


def test_read_started_mid_event_misses_no_line(areas: Env) -> None:
    """The listener is registered before the read, so the start line and later lines all count."""
    listener = areas.fake.trigger_regs[ALL_LINES_ID]
    areas.plugin._command_readareas()
    # the listener ignores lines until the queue sends the command
    reply(areas, REAL_LISTING[:2])
    assert not areas.plugin._areas_listening
    started(areas)
    # the same registered function stays in place: nothing is registered during the event
    assert areas.fake.trigger_regs[ALL_LINES_ID] == listener
    reply(areas, REAL_LISTING)
    assert areas.sent[-1] == ["Mapper areas: 2 areas read"]
    assert areas.fake.trigger_regs[ALL_LINES_ID] == listener


def test_the_type_closes_its_window_on_text(areas: Env) -> None:
    """The areas reply finishes on its last line, so the next text line closes the window."""
    assert areas.fake.types[AREAS_TYPE]["hide_close_on_text"] is True
