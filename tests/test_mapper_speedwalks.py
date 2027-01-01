"""Tests for the speedwalks of the mapper plugin, on the rows of the Aylor recall list."""

import asyncio
import itertools
from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock

import pytest
from test_mapper_plugin import Env, make

from aardwolf.mapper.libs import (
    ALL_LINES_ID,
    AYLOR_RECALL_UID,
    SPEEDWALKS_MAX_LINES,
    SPEEDWALKS_TIMEOUT_EVENT,
    SPEEDWALKS_TYPE,
    Speedwalk,
    SpeedwalkRow,
    SpeedwalksReader,
    Step,
    classify,
    expand_route,
    filter_entries,
    lookup,
    match_rows,
    parse_row,
    split_route,
)

MAPPER = "plugins.client.mapper"
EXIT_ADD = f"{MAPPER}:exit.add"
START = "                  Directions from Aylor recall"
HEADER = "Area Name                       Speedwalk"
DASHES = "-" * 30 + "  " + "-" * 46
SAMPLE = [
    ("Kimr's Farm", "run 2s8enen"),
    ("Lowlands Paradise '96", "run 4ne;open n;run 2nw7nw"),
    ("Art of Melody", "run 2s5ws;dance"),
    ("Fantasy Fields", "run 2s8e3n2en3e;sleep"),
    ("Vidblain, the Ever Dark", "run 2s10e2n7e7n11e4n4e; enter hole"),
    ("Challenge Area", "See 'help duel'."),
    ("Adventures in Sendhia", "Find the blue star in Vidblain at coordinates 5,6."),
    ("Black Claw Crag", ""),
    ("Rogues Clan Hall", "Unreachable!"),
    (
        "Tribal Origins",
        "run 2s20e32n7e20n3es3en;open east;e;open down;d;learn more",
    ),
]
AREAS = {
    "kimr": "Kimr's Farm",
    "lowlands": "Lowlands Paradise '96",
    "melody": "Art of Melody",
    "fantasy": "Fantasy Fields",
    "vidblain": "Vidblain, the Ever Dark",
    "challenge": "Challenge Area",
    "sendhia": "Adventures in Sendhia",
    "crag": "Black Claw Crag",
    "rogues": "Rogues Clan Hall",
    "tribal": "Tribal Origins",
}
CLOSED = "The gate is closed."
REFUSED = "Alas, you cannot go that way."


def row_line(name: str, text: str) -> str:
    """Return a row of the reply: the name in 30 characters, two spaces, the route."""
    return f"{name:<30}  {text}".rstrip()


def reply_lines() -> list[str]:
    """Return the reply of speedwalks up to its last row."""
    return [START, HEADER, DASHES, *(row_line(name, text) for name, text in SAMPLE)]


def rows() -> list[SpeedwalkRow]:
    """Return the rows of the sample reply."""
    return [SpeedwalkRow(name, text) for name, text in SAMPLE]


def read(lines: list[str]) -> SpeedwalksReader:
    """Return a reader that was fed the lines and a prompt."""
    reader = SpeedwalksReader()
    for text in lines:
        reader.feed(text)
    reader.feed("<10hp>", True)
    return reader


# the reader and the pure helpers


def test_reader_takes_every_row_of_the_sample() -> None:
    """The names and the texts come out as they are; a name with no text has an empty one."""
    reader = read(["", *reply_lines()])
    assert reader.ok
    assert reader.rows == rows()
    assert reader.rows[7] == SpeedwalkRow("Black Claw Crag", "")


def test_reader_ends_at_a_blank_line_and_ignores_lines_before() -> None:
    """A row-like line before the start is nothing; a blank line after the rows ends the read."""
    reader = SpeedwalksReader()
    assert not reader.feed(row_line("Early Row", "run 2s"))
    assert not any(reader.feed(text) for text in reply_lines())
    assert reader.feed("")
    assert reader.ok
    assert len(reader.rows) == len(SAMPLE)
    assert not reader.feed("more")


def test_reader_fails() -> None:
    """A prompt before the dashes, no rows and a missing header fail."""
    early = SpeedwalksReader()
    early.feed(START)
    assert early.feed("<10hp>", True)
    assert not early.ok
    empty = read([START, HEADER, DASHES])
    assert not empty.ok
    assert empty.reason == "no speedwalks in the reply"
    other = SpeedwalksReader()
    other.feed(START)
    assert other.feed("Something else")
    assert not other.ok
    long = SpeedwalksReader()
    for _ in range(SPEEDWALKS_MAX_LINES):
        assert not long.feed("noise")
    assert long.feed("noise")
    assert not long.ok


def test_parse_row() -> None:
    """A row needs the two-space gap after 30 characters; a short line is a name only."""
    assert parse_row(row_line("Fantasy Fields", "run 2s;sleep")) == SpeedwalkRow(
        "Fantasy Fields", "run 2s;sleep"
    )
    assert parse_row("Black Claw Crag") == SpeedwalkRow("Black Claw Crag", "")
    assert parse_row("") is None
    assert parse_row("   ") is None
    assert parse_row("x" * 40) is None


def test_split_route_strips_and_drops_empty_commands() -> None:
    """A ; with a space after it splits as well; runs and open stay as commands."""
    assert split_route("run 2s5ws;dance") == ["run 2s5ws", "dance"]
    assert split_route("run 2s10e2n7e7n11e4n4e; enter hole") == [
        "run 2s10e2n7e7n11e4n4e",
        "enter hole",
    ]
    assert split_route("run 4ne;open n;run 2nw7nw") == ["run 4ne", "open n", "run 2nw7nw"]
    assert split_route(" ; a ;; b ") == ["a", "b"]


def test_classify_routes_and_notes() -> None:
    """A text with a run is a route; the other rows are notes."""
    kinds = {name: classify(text) for name, text in SAMPLE}
    assert kinds["Kimr's Farm"] == (("run 2s8enen",), "")
    assert kinds["Lowlands Paradise '96"][0] == ("run 4ne", "open n", "run 2nw7nw")
    assert kinds["Fantasy Fields"] == (("run 2s8e3n2en3e", "sleep"), "")
    assert kinds["Challenge Area"] == (None, "See 'help duel'.")
    assert kinds["Adventures in Sendhia"][0] is None
    assert kinds["Black Claw Crag"] == (None, "")
    assert kinds["Rogues Clan Hall"] == (None, "Unreachable!")
    tribal = kinds["Tribal Origins"][0]
    assert tribal is not None
    assert tribal[1:] == ("open east", "e", "open down", "d", "learn more")


def test_expand_route_into_steps() -> None:
    """Runs become single moves, open and op door steps, a direction a move, the rest other."""
    fantasy = expand_route(["run 2s8e3n2en3e", "sleep"])
    assert fantasy is not None
    assert [s.command for s in fantasy[:3]] == ["s", "s", "e"]
    assert len(fantasy) == 2 + 8 + 3 + 2 + 1 + 3 + 1
    assert fantasy[-1] == Step("other", "sleep")
    assert {s.kind for s in fantasy[:-1]} == {"move"}
    lowlands = expand_route(["run 4ne", "open n", "run 2nw7nw"])
    assert lowlands is not None
    assert [s.command for s in lowlands[:6]] == ["n", "n", "n", "n", "e", "open n"]
    assert lowlands[5].kind == "door"
    tribal = expand_route(["open east", "e", "open down", "d", "learn more"])
    assert tribal == [
        Step("door", "open east"),
        Step("move", "e"),
        Step("door", "open down"),
        Step("move", "d"),
        Step("other", "learn more"),
    ]
    assert expand_route(["op n"]) == [Step("door", "op n")]
    assert expand_route(["run 2s5ws", "dance"])[-1] == Step("other", "dance")  # type: ignore[index]
    assert expand_route(["run 2x"]) is None
    assert expand_route(["run 100n"]) is None
    assert expand_route([]) is None


def test_match_rows_by_keyword_and_name() -> None:
    """A name that one row and one area have is stored under the keyword."""
    entries = {e.key: e for e in match_rows(rows(), AREAS)}
    assert set(entries) == set(AREAS)
    assert entries["fantasy"].keyword == "fantasy"
    assert entries["fantasy"].route == ("run 2s8e3n2en3e", "sleep")
    assert entries["challenge"].route is None
    assert entries["challenge"].note == "See 'help duel'."
    assert entries["crag"].note == ""


def test_match_rows_duplicate_and_unknown_names() -> None:
    """A repeated name is stored as name#1 and name#2 with no keyword; an unknown name by name."""
    listed = [
        SpeedwalkRow("The School of Horror", "Hidden!"),
        SpeedwalkRow("The School of Horror", "Unreachable!"),
        SpeedwalkRow("Fantasy Fields", "run 2s8e3n2en3e;sleep"),
    ]
    areas = {"horror1": "The School of Horror", "horror2": "The School of Horror"}
    entries = match_rows(listed, areas)
    assert [e.key for e in entries] == [
        "The School of Horror#1",
        "The School of Horror#2",
        "Fantasy Fields",
    ]
    assert [e.keyword for e in entries] == [None, None, None]
    assert [e.note for e in entries[:2]] == ["Hidden!", "Unreachable!"]
    shared = match_rows([SpeedwalkRow("The School of Horror", "Hidden!")], areas)
    assert shared[0].keyword is None
    assert shared[0].key == "The School of Horror"


def test_match_rows_fixes_a_cut_name() -> None:
    """A name the MUD cut short gets its full name before it is matched."""
    listed = [SpeedwalkRow("The Abyssal Caverns of Sahuagi", "run 3n")]
    entries = match_rows(listed, {"abyss": "The Abyssal Caverns of Sahuagin"})
    assert entries[0].key == "abyss"
    assert entries[0].name == "The Abyssal Caverns of Sahuagin"


def test_lookup_and_filter() -> None:
    """A key, a keyword or a name finds the entry; a part of a name only when it is unique."""
    entries = {e.key: e for e in match_rows(rows(), AREAS)}
    assert lookup(entries, "fantasy") is entries["fantasy"]
    assert lookup(entries, "FANTASY") is entries["fantasy"]
    assert lookup(entries, "Fantasy Fields") is entries["fantasy"]
    assert lookup(entries, "tribal orig") is entries["tribal"]
    assert lookup(entries, "a") is None
    assert lookup(entries, "") is None
    assert lookup(entries, "nowhere") is None
    assert [e.key for e in filter_entries(entries, "fields")] == ["fantasy"]
    assert [e.key for e in filter_entries(entries, "VID")] == ["vidblain"]
    assert len(filter_entries(entries, "")) == len(SAMPLE)
    assert [e.name for e in filter_entries(entries, "")][:2] == [
        "Adventures in Sendhia",
        "Art of Melody",
    ]


def test_speedwalk_dict_round_trip() -> None:
    """The stored form gives back the entry; a route is a list there and a tuple here."""
    entry = Speedwalk("fantasy", "Fantasy Fields", "fantasy", ("run 2s", "sleep"), "")
    data = entry.to_dict()
    assert data["route"] == ["run 2s", "sleep"]
    assert Speedwalk.from_dict("fantasy", data) == entry
    note = Speedwalk("crag", "Black Claw Crag", None, None, "Hidden!")
    assert Speedwalk.from_dict("crag", note.to_dict()) == note
    assert entry.text() == "run 2s; sleep"
    assert note.text() == "Hidden!"


# the plugin


class Walk(Env):
    """An Env with the APIs the speedwalk code calls that the shared fake does not have."""

    def __init__(self, env: Env) -> None:
        super().__init__(env.plugin, env.fake, env.sent)
        self.gotos: list[str] = []
        self.goto_ok = True
        self.tables: list[tuple[str, list[dict[str, str]]]] = []
        extra: dict[str, Any] = {
            f"{MAPPER}:goto.start": self._goto_start,
            f"{MAPPER}:area.list": lambda: [{"uid": k, "name": v} for k, v in AREAS.items()],
            "plugins.core.utils:table.format": self._table_format,
        }
        fake = env.fake
        env.plugin.api = MagicMock(
            side_effect=lambda name: extra[name] if name in extra else fake(name)
        )
        fake.settings["cexittimeout"] = 0

    def _goto_start(self, uid: str, *args: object, **kwargs: object) -> bool:
        self.gotos.append(uid)
        return self.goto_ok

    def _table_format(self, title: str, data: list[dict[str, str]], columns: object) -> list[str]:
        self.tables.append((title, list(data)))
        return [title]


@pytest.fixture
def sw(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Walk]:
    """A loaded plugin standing in the Aylor recall room, with the sample routes stored."""
    made = Walk(make(monkeypatch, tmp_path, {}))
    made.fake.rooms[AYLOR_RECALL_UID] = {"uid": AYLOR_RECALL_UID, "area": "aylor"}
    made.fake.areas.update({k: {"uid": k, "name": v} for k, v in AREAS.items()})
    capture(made, reply_lines(), prompt=True)
    made.fake.mud.clear()
    made.fake.calls.clear()
    made.move(info(int(AYLOR_RECALL_UID)))
    yield made
    for task in made.fake.tasks:
        task.close()


COUNTER = itertools.count(1000)


def info(num: int, zone: str = "aylor") -> dict[str, Any]:
    """Return a room.info message for a made-up room."""
    return {
        "num": num,
        "name": "Room",
        "zone": zone,
        "terrain": "city",
        "exits": {},
        "coord": {"id": 0, "x": 0, "y": 0, "cont": 0},
    }


def capture(env: Env, lines: list[str], prompt: bool = False) -> None:
    """Send lines to the plugin the way the every-line trigger does."""
    texts = [*lines, "<10hp>"] if prompt else lines
    for index, text in enumerate(texts):
        end = prompt and index == len(texts) - 1
        env.fake.record = {"line": SimpleNamespace(noansi=text, is_prompt=end)}
        env.fake.trigger_regs[ALL_LINES_ID]()


def arrive(env: Env, zone: str = "aylor", count: int = 1) -> list[str]:
    """Move to a new room count times; return the uids."""
    uids = []
    for _ in range(count):
        num = next(COUNTER)
        env.move(info(num, zone))
        uids.append(str(num))
    return uids


def fire(env: Env) -> None:
    """Run the newest queued task, the timeout of the step in flight."""
    asyncio.run(env.fake.tasks.pop())


def sent(env: Env) -> list[list[str]]:
    """Return what was sent to the MUD."""
    return env.fake.mud


def learned(env: Env) -> list[tuple[Any, ...]]:
    """Return the exit.add calls."""
    return env.fake.called(EXIT_ADD)


def running(env: Env) -> bool:
    """Return True while a speedwalk runs."""
    return env.plugin._speedwalk is not None


def run_area(env: Env, area: str) -> bool:
    """Call speedwalk.run."""
    return env.plugin._api_speedwalk_run(area)  # type: ignore[no-any-return]


def test_load_registers_the_type_and_the_timeout_event(sw: Walk) -> None:
    """The type hides the reply and the timeout event is registered; no trigger is added."""
    kind = sw.fake.types[SPEEDWALKS_TYPE]
    assert kind["cmd"] == "speedwalks"
    assert kind["hide_output"] is True
    assert kind["hide_max"] == SPEEDWALKS_MAX_LINES + 2
    assert SPEEDWALKS_TIMEOUT_EVENT in sw.fake.event_regs
    assert "speedwalks" not in {name for name, _ in sw.fake.trigger_adds}


def test_a_typed_reply_is_captured_and_nothing_is_sent(sw: Walk) -> None:
    """The routes and notes are stored from the lines alone, and the MUD gets nothing."""
    assert sw.fake.mud == []
    assert sw.fake.queued == []
    entries = sw.plugin._speedwalk_entries()
    assert set(entries) == set(AREAS)
    assert entries["fantasy"].route == ("run 2s8e3n2en3e", "sleep")
    assert entries["challenge"].note == "See 'help duel'."
    assert entries["lowlands"].route == ("run 4ne", "open n", "run 2nw7nw")
    assert sw.sent[-1] == ["Mapper speedwalks: 10 areas read, 6 with a route"]
    assert not sw.plugin._sw_reading


def test_the_routes_survive_a_reload(
    sw: Walk, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A new plugin on the same data directory has the routes."""
    again = make(monkeypatch, tmp_path, {})
    assert set(again.plugin._speedwalk_entries()) == set(AREAS)
    assert again.plugin._speedwalk_entries()["fantasy"].route == ("run 2s8e3n2en3e", "sleep")


def test_a_failed_read_keeps_the_stored_routes(sw: Walk) -> None:
    """A reply that ends before its list says so and changes nothing."""
    before = sw.plugin._speedwalk_entries()
    sw.sent.clear()
    capture(sw, [START], prompt=True)
    assert sw.sent == [
        ["Mapper speedwalks: the list could not be read (the reply ended before the list did)"]
    ]
    assert sw.plugin._speedwalk_entries() == before


def test_a_line_that_is_not_the_start_is_ignored(sw: Walk) -> None:
    """Rows without the start line do not start a read."""
    sw.sent.clear()
    capture(sw, [HEADER, DASHES, row_line("Kimr's Farm", "run 2s")], prompt=True)
    assert sw.sent == []
    assert not sw.plugin._sw_reading


def test_refresh_queues_the_command_and_the_queue_reads_it(sw: Walk) -> None:
    """-r queues speedwalks; the queue starts the read, the end finishes the command."""
    sw.fake.active = True
    sw.fake.args = {"refresh": True}
    result = sw.plugin._command_speedwalks()
    assert result.success
    assert sw.fake.queued == [SPEEDWALKS_TYPE]
    assert not sw.plugin._command_speedwalks().success
    assert sw.fake.queued == [SPEEDWALKS_TYPE]
    sw.fake.types[SPEEDWALKS_TYPE]["beforef"]()
    assert sw.fake.started == [SPEEDWALKS_TYPE]
    capture(sw, reply_lines(), prompt=True)
    assert sw.fake.finished == [SPEEDWALKS_TYPE]
    assert sw.fake.mud == []
    capture(sw, reply_lines(), prompt=True)
    assert sw.fake.finished == [SPEEDWALKS_TYPE]


def test_refresh_needs_an_active_character(sw: Walk) -> None:
    """With no active character nothing is queued."""
    sw.fake.active = False
    sw.fake.args = {"refresh": True}
    assert not sw.plugin._command_speedwalks().success
    assert sw.fake.queued == []


def test_a_queued_read_that_times_out_says_so(sw: Walk) -> None:
    """The timeout of the type stops the read and tells the client."""
    sw.fake.types[SPEEDWALKS_TYPE]["beforef"]()
    sw.sent.clear()
    sw.plugin._eventcb_speedwalks_timeout()
    assert sw.sent == [["Mapper speedwalks: the list could not be read (timed out)"]]
    assert not sw.plugin._sw_reading
    sw.plugin._eventcb_speedwalks_timeout()
    assert len(sw.sent) == 1


def test_the_command_lists_and_filters(sw: Walk) -> None:
    """The list has a row per area, by name; a filter keeps the ones that match."""
    sw.fake.args = {"filter": "", "refresh": False}
    result = sw.plugin._command_speedwalks()
    assert result.success
    title, data = sw.tables[-1]
    assert title == "Mapper speedwalks: 10"
    by_key = {row["area"]: row for row in data}
    assert by_key["fantasy"]["route"] == "run 2s8e3n2en3e; sleep"
    assert by_key["rogues"]["route"] == "Unreachable!"
    assert by_key["fantasy"]["name"] == "Fantasy Fields"
    sw.fake.args = {"filter": "fantasy", "refresh": False}
    assert sw.plugin._command_speedwalks().success
    assert [row["area"] for row in sw.tables[-1][1]] == ["fantasy"]
    sw.fake.args = {"filter": "zzz", "refresh": False}
    assert sw.plugin._command_speedwalks().message == ["No speedwalks found"]


def test_the_api_returns_the_route_or_the_note(sw: Walk) -> None:
    """speedwalk.get takes a keyword or a name; an unknown area is None."""
    got = sw.plugin._api_speedwalk_get("fantasy")
    assert got == {
        "key": "fantasy",
        "name": "Fantasy Fields",
        "keyword": "fantasy",
        "route": ["run 2s8e3n2en3e", "sleep"],
        "note": "",
    }
    assert sw.plugin._api_speedwalk_get("Fantasy Fields") == got
    note = sw.plugin._api_speedwalk_get("rogues")
    assert note is not None
    assert note["route"] is None
    assert note["note"] == "Unreachable!"
    assert sw.plugin._api_speedwalk_get("nowhere") is None


def test_run_returns_false_without_a_route_and_sends_nothing(sw: Walk) -> None:
    """A note, an unknown area and a second run while one runs all return False."""
    assert not run_area(sw, "rogues")
    assert not run_area(sw, "challenge")
    assert not run_area(sw, "nowhere")
    assert sw.fake.mud == []
    assert sw.gotos == []
    assert run_area(sw, "kimr")
    assert not run_area(sw, "melody")


def test_nothing_is_sent_until_a_caller_asks(sw: Walk) -> None:
    """Capturing and moving about send nothing."""
    arrive(sw, count=3)
    assert sw.fake.mud == []
    assert sw.gotos == []


def test_the_route_is_walked_one_step_at_a_time(sw: Walk) -> None:
    """Each arrival sends the next move; the whole route is never sent at once."""
    assert run_area(sw, "kimr")
    assert sw.gotos == []
    assert sent(sw) == [["s"]]
    expected = ["s", "s", "e", "e", "e", "e", "e", "e", "e", "e", "n", "e", "n"]
    for index in range(1, len(expected)):
        arrive(sw)
        assert sent(sw) == [[move] for move in expected[: index + 1]]
    arrive(sw)
    assert sw.plugin._speedwalk is None
    assert sw.sent[-1] == ["Mapper: the speedwalk of Kimr's Farm is done"]
    assert learned(sw) == []


def test_a_door_step_is_sent_with_the_move_after_it(sw: Walk) -> None:
    """open n goes out in front of the next move and the walk goes on."""
    assert run_area(sw, "lowlands")
    arrive(sw, count=4)
    assert sent(sw)[-1] == ["e"]
    arrive(sw)
    assert sent(sw)[-2:] == [["e"], ["open n", "n"]]
    assert sw.plugin._speedwalk.sent == Step("move", "n")  # type: ignore[union-attr]
    assert len(sent(sw)) == 6


def test_a_non_direction_step_is_learned_as_a_custom_exit(sw: Walk) -> None:
    """sleep is sent from the room it was sent in; the room it led to gets the exit."""
    assert run_area(sw, "fantasy")
    last = arrive(sw, count=19)
    assert len(sent(sw)) == 20
    assert sent(sw)[-1] == ["sleep"]
    assert learned(sw) == []
    inside = arrive(sw, "fantasy")
    assert learned(sw) == [(last[-1], "sleep", inside[0], 1, None)]
    assert sw.sent[-2:] == [
        [f"Mapper: custom exit {last[-1]} (sleep) -> {inside[0]}"],
        ["Mapper: the speedwalk of Fantasy Fields is done"],
    ]
    assert sw.plugin._speedwalk is None


def test_a_known_custom_exit_is_not_added_again(sw: Walk) -> None:
    """The exit that is stored already is left alone."""
    assert run_area(sw, "melody")
    last = arrive(sw, count=8)
    inside = str(next(COUNTER))
    sw.fake.exits[last[-1]] = [{"dir": "dance", "touid": inside}]
    sw.move(info(int(inside)))
    assert learned(sw) == []


def test_each_step_has_a_timeout(sw: Walk) -> None:
    """A step starts a timeout task."""
    assert run_area(sw, "kimr")
    assert len(sw.fake.tasks) == 1
    arrive(sw)
    assert len(sw.fake.tasks) == 2


def test_a_move_that_times_out_stops_the_walk(sw: Walk) -> None:
    """No new room after a move ends the walk; a late arrival does nothing."""
    assert run_area(sw, "kimr")
    fire(sw)
    assert sw.plugin._speedwalk is None
    assert sw.sent[-1] == ["Mapper: the speedwalk of Kimr's Farm stopped: no new room after s"]
    arrive(sw)
    assert sent(sw) == [["s"]]


def test_a_step_that_was_answered_in_time_is_not_timed_out(sw: Walk) -> None:
    """The timeout of a step that got its room does nothing."""
    assert run_area(sw, "kimr")
    arrive(sw)
    first = sw.fake.tasks.pop(0)
    asyncio.run(first)
    assert sw.plugin._speedwalk is not None
    assert sent(sw) == [["s"], ["s"]]


def test_an_other_step_that_times_out_learns_nothing(sw: Walk) -> None:
    """The walk goes on, and a room that arrives late is not credited to the command."""
    assert run_area(sw, "melody")
    arrive(sw, count=8)
    assert sent(sw)[-1] == ["dance"]
    fire(sw)
    assert sw.plugin._speedwalk is None
    assert sw.sent[-2:] == [
        ["Mapper: no new room after dance; it is not stored as an exit"],
        ["Mapper: the speedwalk of Art of Melody is done"],
    ]
    arrive(sw, "melody")
    assert learned(sw) == []


def test_a_refused_move_stops_the_walk(sw: Walk) -> None:
    """Alas, you cannot go that way. stops it and nothing is learned."""
    assert run_area(sw, "kimr")
    capture(sw, [REFUSED])
    assert sw.plugin._speedwalk is None
    assert sw.sent[-1] == ["Mapper: the speedwalk of Kimr's Farm stopped: the MUD refused s"]
    assert sent(sw) == [["s"]]
    assert learned(sw) == []


def test_a_closed_door_is_opened_and_the_move_sent_again_once(sw: Walk) -> None:
    """The first closed door sends open and the move; the second stops the walk."""
    assert run_area(sw, "kimr")
    capture(sw, [CLOSED])
    assert sent(sw) == [["s"], ["open s", "s"]]
    assert running(sw)
    capture(sw, [CLOSED])
    assert not running(sw)
    assert sw.sent[-1] == [
        "Mapper: the speedwalk of Kimr's Farm stopped: the door of s stayed closed"
    ]
    assert len(sent(sw)) == 2


def test_a_closed_door_is_remembered_as_a_door(sw: Walk) -> None:
    """The exit that was blocked is stored again with the door flag."""
    here = AYLOR_RECALL_UID
    sw.fake.exits[here] = [
        {"fromuid": here, "dir": "s", "touid": "7", "cost": 1, "requirement": None}
    ]
    assert run_area(sw, "kimr")
    capture(sw, [CLOSED])
    assert [call[:3] for call in learned(sw)] == [(here, "s", "7")]
    assert learned(sw)[0][4]


@pytest.mark.parametrize(
    "text",
    [
        "Magical wards around the gate bounce you back.",
        "The gate is locked and you do not have a key.",
        "The gate is locked from the other side.",
    ],
)
def test_a_warded_or_locked_door_stops_the_walk(sw: Walk, text: str) -> None:
    """These doors do not open, so the walk ends."""
    assert run_area(sw, "kimr")
    capture(sw, [text])
    assert sw.plugin._speedwalk is None
    assert sent(sw) == [["s"]]


def test_a_refusal_is_not_read_while_an_other_step_waits(sw: Walk) -> None:
    """Only a move in flight reads the refusal lines."""
    assert run_area(sw, "melody")
    arrive(sw, count=8)
    assert sent(sw)[-1] == ["dance"]
    capture(sw, [REFUSED, CLOSED])
    assert sw.plugin._speedwalk is not None


def test_a_walk_command_cancels_the_speedwalk(sw: Walk) -> None:
    """goto, walkto, next, resume and stop end it; no more moves are sent."""
    for name in ("goto", "walkto", "next", "resume", "stop"):
        assert run_area(sw, "kimr")
        if name == "stop":
            # the core raises travel_stopped for it, and the MUD's queue is cleared once
            sw.fake.record = {"plugins": {sw.plugin.plugin_id: "speedwalk of Kimr's Farm"}}
            sw.plugin._eventcb_travel_stopped()
        else:
            sw.fake.record = {"plugin_id": MAPPER, "command": name, "args": ""}
            sw.plugin._eventcb_args_modify()
        assert sw.plugin._speedwalk is None
        arrive(sw)
        assert sent(sw) == ([["s"], ["stop"]] if name == "stop" else [["s"]])
        sw.fake.mud.clear()
        for task in sw.fake.tasks:
            task.close()
        sw.fake.tasks.clear()
        sw.move(info(int(AYLOR_RECALL_UID)))


def test_a_disconnect_cancels_the_speedwalk(sw: Walk) -> None:
    """The link going down ends it."""
    assert run_area(sw, "kimr")
    sw.plugin._eventcb_disconnect()
    assert sw.plugin._speedwalk is None
    fire(sw)
    assert sent(sw) == [["s"]]


def test_an_unload_cancels_the_speedwalk(sw: Walk) -> None:
    """Unloading the plugin ends it."""
    assert run_area(sw, "kimr")
    sw.plugin._cancel_walk()
    assert sw.plugin._speedwalk is None


def test_run_goes_to_the_recall_room_first(sw: Walk) -> None:
    """From another room the character goes to Aylor recall; the route starts on arrival."""
    arrive(sw)
    assert run_area(sw, "kimr")
    assert sw.gotos == [AYLOR_RECALL_UID]
    assert sent(sw) == []
    arrive(sw)
    assert sent(sw) == []
    sw.move(info(int(AYLOR_RECALL_UID)))
    assert sent(sw) == [["s"]]


def test_run_stops_when_there_is_no_way_to_the_recall_room(sw: Walk) -> None:
    """goto.start returning False ends it before anything is sent."""
    arrive(sw)
    sw.goto_ok = False
    assert not run_area(sw, "kimr")
    assert sw.plugin._speedwalk is None
    assert sent(sw) == []


def test_a_stalled_recall_leg_stops_after_its_time(
    sw: Walk, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The leg to the recall room is given up at the limit, and a late arrival sends nothing."""
    monkeypatch.setattr("aardwolf.mapper.plugin._mapper.SPEEDWALK_RECALL_TIMEOUT", 0)
    arrive(sw)
    assert run_area(sw, "kimr")
    fire(sw)
    assert sw.plugin._speedwalk is None
    assert "the Aylor recall room was not reached in time" in sw.sent[-1][0]
    sw.move(info(int(AYLOR_RECALL_UID)))
    assert sent(sw) == []


def test_the_recall_timer_does_nothing_once_the_route_started(
    sw: Walk, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Reaching the recall room cancels the stall timer."""
    monkeypatch.setattr("aardwolf.mapper.plugin._mapper.SPEEDWALK_RECALL_TIMEOUT", 0)
    arrive(sw)
    assert run_area(sw, "kimr")
    sw.move(info(int(AYLOR_RECALL_UID)))
    asyncio.run(sw.fake.tasks.pop(0))
    assert sw.plugin._speedwalk is not None


# the fallback when the map has no path


def stored(env: Env, uid: str = "9001", area: str = "fantasy") -> None:
    """Store a room of an area the map has no way into."""
    env.fake.rooms[uid] = {"uid": uid, "area": area, "x": None, "y": None}


def command(env: Env, name: str, args: str = "9001") -> None:
    """The core mapper is about to run a command."""
    env.fake.record = {"plugin_id": MAPPER, "command": name, "args": args}
    env.plugin._eventcb_args_modify()


def no_path(env: Env, target: str = "9001") -> None:
    """The core walk failed with no path."""
    env.fake.record = {"target": target, "reason": "no path", "uid": env.fake.current}
    env.plugin._eventcb_walk_failed()


def goto_failed(env: Env, reason: str = "no path", *, portals: bool = True) -> None:
    """The core goto to the stored room sent nothing."""
    env.fake.record = {
        "target": "9001",
        "reason": reason,
        "start": env.fake.current,
        "portals": portals,
        "recalls": True,
    }
    env.plugin._eventcb_goto_failed()


def test_walkto_with_no_path_walks_the_route(sw: Walk) -> None:
    """The route starts, from the recall room, instead of the grid fallback."""
    stored(sw)
    command(sw, "walkto")
    no_path(sw)
    assert sent(sw) == [["s"]]
    assert sw.plugin._speedwalk is not None
    assert sw.plugin._speedwalk.handoff == "9001"
    assert any("Fantasy Fields" in line for lines in sw.sent for line in lines)


def test_next_with_no_path_walks_the_route_through_the_recall_room(sw: Walk) -> None:
    """From another room the character goes to the recall room first."""
    stored(sw)
    arrive(sw)
    command(sw, "next")
    no_path(sw)
    assert sw.gotos == [AYLOR_RECALL_UID]
    assert sent(sw) == []


def test_goto_with_no_path_walks_the_route(sw: Walk) -> None:
    """A goto the core reports as having no path starts the route."""
    stored(sw)
    command(sw, "goto")
    goto_failed(sw)
    assert sent(sw) == [["s"]]
    assert sw.plugin._speedwalk is not None


def test_goto_with_a_path_does_not_walk_the_route(sw: Walk) -> None:
    """A stored path wins: the route is not walked."""
    stored(sw)
    sw.fake.paths[(AYLOR_RECALL_UID, "9001")] = {"steps": []}
    command(sw, "goto")
    goto_failed(sw, portals=False)
    assert sent(sw) == []
    assert sw.plugin._speedwalk is None


def test_goto_after_a_move_is_left_alone(sw: Walk) -> None:
    """The character moved during the goto's search, so nothing starts."""
    stored(sw)
    command(sw, "goto")
    arrive(sw)
    goto_failed(sw, "moved during search")
    assert sw.plugin._speedwalk is None
    assert sent(sw) == []


def test_the_walk_hands_over_on_the_first_arrival_in_the_area(sw: Walk) -> None:
    """The rest of the route is dropped and the goto to the room starts."""
    stored(sw)
    command(sw, "walkto")
    no_path(sw)
    arrive(sw, count=3)
    assert sent(sw) == [["s"]] * 1 + [["s"], ["e"], ["e"]]
    arrive(sw, "fantasy")
    assert sw.gotos == ["9001"]
    assert sw.plugin._speedwalk is None
    assert len(sent(sw)) == 4
    assert learned(sw) == []


def test_the_exit_into_the_area_is_learned_before_the_handoff(sw: Walk) -> None:
    """sleep leads into Fantasy Fields: the exit is stored, then the goto to the room starts."""
    stored(sw)
    command(sw, "walkto")
    no_path(sw)
    last = arrive(sw, count=19)
    assert sent(sw)[-1] == ["sleep"]
    inside = arrive(sw, "fantasy")
    assert learned(sw) == [(last[-1], "sleep", inside[0], 1, None)]
    assert sw.gotos == ["9001"]
    assert sw.plugin._speedwalk is None


def test_a_failed_handoff_says_so(sw: Walk) -> None:
    """When the goto cannot start the client is told."""
    stored(sw)
    command(sw, "walkto")
    no_path(sw)
    sw.goto_ok = False
    arrive(sw, "fantasy")
    assert sw.sent[-1] == ["Mapper: in the area of Fantasy Fields; no path to 9001"]


def test_the_api_goto_starts_the_same_walk(sw: Walk) -> None:
    """speedwalk.goto is the fallback, called by name."""
    stored(sw)
    assert sw.plugin._api_speedwalk_goto("9001")
    assert sent(sw) == [["s"]]
    assert not sw.plugin._api_speedwalk_goto("9001")


@pytest.mark.parametrize(
    ("uid", "room"),
    [
        ("9001", None),
        ("9002", {"uid": "9002", "area": "fantasy", "x": 3, "y": 4}),
        ("9003", {"uid": "9003", "area": "rogues", "x": None, "y": None}),
        ("9004", {"uid": "9004", "area": "nowhere", "x": None, "y": None}),
        ("9005", {"uid": "9005", "area": "aylor", "x": None, "y": None}),
    ],
)
def test_the_fallback_needs_a_stored_room_off_a_continent_with_a_route(
    sw: Walk, uid: str, room: dict[str, Any] | None
) -> None:
    """An unknown room, a continent room, an area with a note or none, or the current area."""
    if room is not None:
        sw.fake.rooms[uid] = room
    command(sw, "walkto", uid)
    no_path(sw, uid)
    assert sw.plugin._speedwalk is None
    assert sent(sw) == []
    assert not sw.plugin._api_speedwalk_goto(uid)


def test_the_fallback_leaves_the_grid_fallback_alone(sw: Walk) -> None:
    """A target the speedwalk cannot reach still gets the grid search from a continent cell."""
    sw.fake.rooms["100"] = {"uid": "100", "area": "cont1", "x": 0, "y": 0}
    sw.fake.rooms["900"] = {"uid": "900", "area": "town", "x": None, "y": None}
    sw.move({**info(100, "cont1"), "coord": {"id": 0, "x": 0, "y": 0, "cont": 1}})
    command(sw, "walkto", "900")
    no_path(sw, "900")
    assert sw.plugin._speedwalk is None
    assert len(sw.fake.tasks) == 1


# reading the speedwalks by itself


@pytest.fixture
def empty(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Walk]:
    """A loaded plugin with an active character and no speedwalks stored."""
    made = Walk(make(monkeypatch, tmp_path, {}))
    made.fake.rooms[AYLOR_RECALL_UID] = {"uid": AYLOR_RECALL_UID, "area": "aylor"}
    made.fake.areas.update({k: {"uid": k, "name": v} for k, v in AREAS.items()})
    made.fake.active = True
    yield made
    for task in made.fake.tasks:
        task.close()


def test_the_first_active_sends_speedwalks_when_none_are_stored(empty: Walk) -> None:
    """The queue is asked once, and the MUD gets nothing from the plugin itself."""
    empty.plugin._phook_character_active_speedwalks()
    assert empty.fake.queued == [SPEEDWALKS_TYPE]
    assert empty.fake.mud == []


def test_nothing_is_sent_when_speedwalks_are_stored(sw: Walk) -> None:
    """A full store is left alone, active character or not."""
    sw.fake.active = True
    sw.plugin._phook_character_active_speedwalks()
    assert sw.fake.queued == []


def test_nothing_is_sent_for_an_inactive_character(empty: Walk) -> None:
    """The hook only reads once the character is active, and a later one still can."""
    empty.fake.active = False
    empty.plugin._phook_character_active_speedwalks()
    assert empty.fake.queued == []
    empty.fake.active = True
    empty.plugin._phook_character_active_speedwalks()
    assert empty.fake.queued == [SPEEDWALKS_TYPE]


def test_the_automatic_read_is_sent_at_most_once_per_connection(empty: Walk) -> None:
    """A failed read does not loop; a disconnect lets the next connection try again."""
    empty.plugin._phook_character_active_speedwalks()
    empty.fake.types[SPEEDWALKS_TYPE]["beforef"]()
    empty.plugin._eventcb_speedwalks_timeout()
    empty.plugin._phook_character_active_speedwalks()
    assert empty.plugin._auto_read_speedwalks() is False
    assert empty.fake.queued == [SPEEDWALKS_TYPE]
    empty.plugin._eventcb_disconnect()
    empty.plugin._phook_character_active_speedwalks()
    assert empty.fake.queued == [SPEEDWALKS_TYPE, SPEEDWALKS_TYPE]


def test_refresh_sends_even_after_the_automatic_read(empty: Walk) -> None:
    """-r always sends, whatever the automatic read did."""
    empty.plugin._phook_character_active_speedwalks()
    empty.fake.types[SPEEDWALKS_TYPE]["beforef"]()
    empty.plugin._eventcb_speedwalks_timeout()
    empty.fake.args = {"refresh": True}
    assert empty.plugin._command_speedwalks().success
    assert empty.fake.queued == [SPEEDWALKS_TYPE, SPEEDWALKS_TYPE]


def test_the_reply_of_the_automatic_read_is_hidden_and_stored(empty: Walk) -> None:
    """The queued type hides the output and times the read; the reply is stored."""
    empty.plugin._phook_character_active_speedwalks()
    kind = empty.fake.types[SPEEDWALKS_TYPE]
    assert kind["hide_output"] is True
    kind["beforef"]()
    assert empty.fake.started == [SPEEDWALKS_TYPE]
    capture(empty, reply_lines(), prompt=True)
    assert empty.fake.finished == [SPEEDWALKS_TYPE]
    assert set(empty.plugin._speedwalk_entries()) == set(AREAS)


def test_a_typed_reply_is_shown_and_stored(empty: Walk) -> None:
    """A typed speedwalks is read without the type: it is not started, so not hidden."""
    capture(empty, reply_lines(), prompt=True)
    assert empty.fake.started == []
    assert empty.fake.finished == []
    assert set(empty.plugin._speedwalk_entries()) == set(AREAS)


def test_run_with_no_speedwalks_reads_them_and_returns_false(empty: Walk) -> None:
    """speedwalk.run asks for the read, tells the client to retry and walks nothing."""
    assert not run_area(empty, "kimr")
    assert empty.fake.queued == [SPEEDWALKS_TYPE]
    assert empty.sent[-1] == ["Mapper: no speedwalks stored yet, reading them now; try again after"]
    assert empty.plugin._speedwalk is None
    assert empty.fake.mud == []
    assert not run_area(empty, "kimr")
    assert empty.fake.queued == [SPEEDWALKS_TYPE]
    assert "being read" in empty.sent[-1][0]
    empty.fake.types[SPEEDWALKS_TYPE]["beforef"]()
    capture(empty, reply_lines(), prompt=True)
    assert run_area(empty, "kimr")


def test_run_after_a_failed_automatic_read_points_at_the_refresh(empty: Walk) -> None:
    """With the one automatic read spent, the client is told to use speedwalks -r."""
    empty.plugin._phook_character_active_speedwalks()
    empty.fake.types[SPEEDWALKS_TYPE]["beforef"]()
    empty.plugin._eventcb_speedwalks_timeout()
    assert not run_area(empty, "kimr")
    assert empty.fake.queued == [SPEEDWALKS_TYPE]
    assert empty.sent[-1] == ["Mapper: no speedwalks stored; read them with speedwalks -r"]


def test_the_fallback_with_no_speedwalks_reads_them(empty: Walk) -> None:
    """A no-path fallback to a stored room off the continents asks for the read."""
    stored(empty, "9002")
    assert not empty.plugin._api_speedwalk_goto("9002")
    assert empty.fake.queued == [SPEEDWALKS_TYPE]
    assert empty.plugin._speedwalk is None
    assert empty.fake.mud == []


def test_the_fallback_with_no_speedwalks_ignores_a_room_it_cannot_reach(empty: Walk) -> None:
    """An unknown room or a continent room does not start a read."""
    empty.fake.rooms["9003"] = {"uid": "9003", "area": "cont1", "x": 0, "y": 0}
    assert not empty.plugin._api_speedwalk_goto("9001")
    assert not empty.plugin._api_speedwalk_goto("9003")
    assert empty.fake.queued == []


def test_the_type_closes_its_window_on_text(sw: Walk) -> None:
    """The reply finishes on the line after its rows, so the next text line closes the window."""
    assert sw.fake.types[SPEEDWALKS_TYPE]["hide_close_on_text"] is True
