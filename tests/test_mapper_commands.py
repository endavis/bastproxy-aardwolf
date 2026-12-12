"""Tests for the mapper plugin commands: the MUSHclient import and the searches."""

import argparse
import asyncio
import hashlib
import sqlite3
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import TYPE_CHECKING, Any
from unittest.mock import MagicMock

import pytest
from mapper_support import Env, build_env, room
from mush_db import build_mush_db

from aardwolf.mapper.libs import room_from_gmcp

if TYPE_CHECKING:
    from bastproxy.plugins.core.commands import CommandResult


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Env]:
    """A plugin with a stateful fake mapper."""
    yield build_env(monkeypatch, tmp_path)


@pytest.fixture
def db(tmp_path: Path) -> Path:
    """A made-up MUSH database."""
    return build_mush_db(tmp_path / "Aardwolf.db")


def test_import_end_to_end(env: Env, db: Path) -> None:
    """Areas, rooms, exits with requirements, portals, recall and notes are created."""
    result = env.run_import(db)
    assert result.success
    fake = env.fake
    assert set(fake.areas) == {"testarea", "otherarea"}
    assert fake.areas["testarea"]["flags"] == ["flagone", "flagtwo"]
    assert set(fake.rooms) == {"100", "101", "102", "103", "200"}
    assert fake.rooms["100"]["details"] == {"details": "bank,shop", "coord_id": None, "cont": None}
    assert fake.rooms["101"]["flags"] == ["norecall"]
    assert fake.rooms["103"]["flags"] == ["ignoreexits"]
    assert fake.rooms["100"]["flags"] == []
    assert fake.exits[("101", "n")]["requirement"] == {"level": 50}
    assert fake.exits[("101", "n")]["touid"] == "102"
    assert fake.exits[("100", "e")]["touid"] == "-1"
    assert fake.exits[("*", "enter test")]["touid"] == "100"
    assert fake.exits[("*", "enter far")]["requirement"] == {"level": 100}
    assert fake.exits[("**", "recall")]["touid"] == "100"
    assert all(e["cost"] == 1 for e in fake.exits.values())
    assert len(fake.exits) == 8
    assert fake.notes == {"100": "bookmark note", "102": "bookmark wins"}
    lines = env.lines()
    assert "Mapper import: areas 0/2" in lines
    assert "Mapper import: rooms 0/5" in lines
    assert "Mapper import: exits 0/8" in lines
    assert lines[-1] == (
        "Mapper import done: 2 areas, 5 rooms (flags added to 0 stored), "
        "8 exits (0 updated), 2 notes; skipped 1 rooms and 3 exits"
    )
    assert env.plugin._importing is False


def test_import_progress_lines(env: Env, db: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A progress line is sent after every batch."""
    from aardwolf.mapper.plugin import _mapper

    monkeypatch.setattr(_mapper, "IMPORT_BATCH", 3)
    env.run_import(db)
    assert "Mapper import: rooms 0/5" in env.lines()
    assert "Mapper import: rooms 2/5" in env.lines()
    assert "Mapper import: rooms 4/5" in env.lines()
    assert "Mapper import: rooms 5/5" in env.lines()
    assert "Mapper import: exits 8/8" in env.lines()


def test_import_is_idempotent(env: Env, db: Path) -> None:
    """A second import finds everything present and writes nothing."""
    env.run_import(db)
    before = env.fake.state()
    env.fake.calls.clear()
    env.sent.clear()
    env.run_import(db)
    assert env.fake.state() == before
    assert env.fake.count("area.add", "room.add", "exit.add", "room.note.set") == 0
    assert env.lines()[-1].startswith(
        "Mapper import done: 0 areas, 0 rooms (flags added to 0 stored), 0 exits"
    )


def test_import_leaves_the_file_alone(env: Env, db: Path) -> None:
    """The file is the same bytes after an import."""
    before = hashlib.sha256(db.read_bytes()).hexdigest()
    env.run_import(db)
    assert hashlib.sha256(db.read_bytes()).hexdigest() == before


def test_captured_data_wins(env: Env, db: Path) -> None:
    """A stored room, exit, note and area keep their data; only the gaps are filled."""
    fake = env.fake
    fake.areas["testarea"] = {"uid": "testarea", "name": "Captured", "flags": [], "details": {}}
    captured = room_from_gmcp(
        {"num": 101, "zone": "testarea", "details": "trainer, extra", "coord": {"id": 7}},
        "Captured Hall",
        [],
    )
    del captured["exits"]
    fake.rooms["101"] = captured
    fake.exits[("101", "n")] = {
        "fromuid": "101",
        "dir": "n",
        "touid": "555",
        "cost": 3,
        "requirement": None,
    }
    fake.rooms["100"] = {**captured, "uid": "100", "flags": ["noportal"]}
    fake.notes["100"] = "my own note"
    env.run_import(db)
    assert fake.areas["testarea"]["name"] == "Captured"
    assert fake.rooms["101"]["details"]["details"] == "trainer, extra"
    assert fake.rooms["101"]["name"] == "Captured Hall"
    assert fake.rooms["101"]["flags"] == ["norecall"]
    assert fake.exits[("101", "n")]["touid"] == "555"
    assert fake.exits[("101", "n")]["cost"] == 3
    assert fake.exits[("101", "n")]["requirement"] == {"level": 50}
    assert fake.rooms["100"]["flags"] == ["noportal"]
    assert fake.notes["100"] == "my own note"
    assert env.lines()[-1].startswith(
        "Mapper import done: 1 areas, 3 rooms (flags added to 1 stored)"
    )
    assert "(1 updated)" in env.lines()[-1]


def test_import_makes_only_batch_writes(env: Env, db: Path) -> None:
    """No per-item room, exit, area or note write is made, and fill mode is used."""
    env.run_import(db)
    assert env.fake.count("area.add", "room.add", "exit.add", "room.note.set") == 0
    assert env.fake.count("map.batch.add") == len(env.fake.batches) > 0
    assert all(batch["overwrite"] is False for batch in env.fake.batches)
    assert [batch["kinds"] for batch in env.fake.batches] == [
        {"areas"},
        {"rooms", "notes"},
        {"exits"},
    ]


def test_every_batch_is_within_the_cap(env: Env, db: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A small cap splits the import into several batches that all fit it."""
    from aardwolf.mapper.plugin import _mapper

    monkeypatch.setattr(_mapper, "IMPORT_BATCH", 3)
    env.fake.batch_limit = 3
    env.run_import(db)
    assert len(env.fake.batches) > 3
    assert all(batch["rows"] <= 3 for batch in env.fake.batches)
    assert set(env.fake.rooms) == {"100", "101", "102", "103", "200"}
    assert len(env.fake.exits) == 8
    assert env.lines()[-1].startswith("Mapper import done: 2 areas, 5 rooms")
    assert "8 exits (0 updated), 2 notes" in env.lines()[-1]


def test_a_refused_batch_stops_the_import(env: Env, db: Path) -> None:
    """A batch the core mapper refuses (None) stops the import with one line."""
    env.fake.batch_limit = 0
    env.run_import(db)
    assert env.lines()[-1] == "Mapper import stopped in areas at 0/2: the mapper refused a batch"
    assert env.plugin._importing is False


def test_second_import_is_refused_while_running(env: Env, db: Path) -> None:
    """Only one import runs at a time; the flag clears when it finishes."""
    env.fake.args = {"path": str(db)}
    first = env.plugin._command_importmush()
    assert first.success
    second = env.plugin._command_importmush()
    assert not second.success
    assert "already running" in second.message[0]
    assert len(env.fake.tasks) == 1
    asyncio.run(env.fake.tasks.pop())
    assert env.plugin._command_importmush().success
    env.fake.tasks.pop().close()


def test_bad_path_is_refused_without_a_task(env: Env, tmp_path: Path) -> None:
    """A relative path, a missing file and a directory fail on the loop with no task."""
    for text in ("relative.db", str(tmp_path / "none.db"), str(tmp_path)):
        env.fake.args = {"path": text}
        assert not env.plugin._command_importmush().success
    assert env.fake.tasks == []
    assert env.plugin._importing is False


def test_bad_file_writes_nothing(env: Env, tmp_path: Path) -> None:
    """A file that is not a mapper database sends the error and writes nothing."""
    path = tmp_path / "bad.db"
    path.write_text("this is not a database, just some text to fill the header " * 4)
    result = env.run_import(path)
    assert result.success
    assert env.lines()[-1].startswith("Mapper import: not an SQLite database")
    assert env.fake.state() == {"areas": {}, "rooms": {}, "exits": {}, "notes": {}}
    assert env.plugin._importing is False


def test_unload_stops_the_writes(env: Env, db: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """An unload after the read stops the import before it writes."""
    real = asyncio.to_thread

    async def read_then_unload(func: Callable[[Path], object], arg: Path) -> object:
        result = await real(func, arg)
        env.plugin._unload_token += 1
        return result

    monkeypatch.setattr(asyncio, "to_thread", read_then_unload)
    env.run_import(db)
    assert env.fake.state() == {"areas": {}, "rooms": {}, "exits": {}, "notes": {}}
    assert env.plugin._importing is False


def test_unload_during_the_writes_stops(env: Env, db: Path) -> None:
    """An unload while writing stops before the next batch."""

    def unload() -> None:
        env.plugin._unload_token += 1

    env.fake.on_batch = unload
    env.run_import(db)
    assert len(env.fake.batches) == 1
    assert len(env.fake.areas) == 2
    assert env.fake.rooms == {}
    assert not any(line.startswith("Mapper import done") for line in env.lines())


def test_write_failure_stops_with_a_line(env: Env, db: Path) -> None:
    """A sqlite error from a batch stops the import, says where, and clears the flag."""
    env.fake.batch_error = sqlite3.OperationalError("disk is full")
    env.run_import(db)
    assert env.lines()[-1] == "Mapper import stopped in areas at 0/2: disk is full"
    assert [line for line in env.lines() if "stopped" in line] == [env.lines()[-1]]
    assert env.plugin._importing is False


def test_time_slicing_yields(env: Env, db: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The import yields to the loop between batches, never before the first."""
    from aardwolf.mapper.plugin import _mapper

    monkeypatch.setattr(_mapper, "IMPORT_BATCH", 3)
    sleeps: list[float] = []
    real_sleep = asyncio.sleep

    async def counting(delay: float) -> None:
        sleeps.append(delay)
        await real_sleep(delay)

    monkeypatch.setattr(asyncio, "sleep", counting)
    env.run_import(db)
    assert len(env.fake.batches) == 1 + 3 + 3
    assert sleeps == [0] * (len(env.fake.batches) - 1)
    assert env.lines()[-1].startswith("Mapper import done")


def test_one_batch_per_phase_yields_between_phases(
    env: Env, db: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With the default cap each phase is one batch, so the import yields twice."""
    sleeps: list[float] = []

    async def counting(delay: float) -> None:
        sleeps.append(delay)

    monkeypatch.setattr(asyncio, "sleep", counting)
    env.run_import(db)
    assert len(env.fake.batches) == 3
    assert sleeps == [0, 0]


# searches


def _imported(env: Env, db: Path) -> None:
    env.run_import(db)
    env.fake.current = "100"
    env.fake.calls.clear()


def test_shops_here(env: Env, db: Path) -> None:
    """Shops in the current room's area list the bank and shop rooms."""
    _imported(env, db)
    result = env.search("shops")
    assert result.success
    assert result.message == ["Mapper shops in testarea: 1 rooms"]
    assert env.table_cells() == [("100", "The Test Bank", "testarea", "Bank, Shop")]
    title, _data, columns = env.fake.tables[-1]
    assert title == result.message[0]
    assert [c["name"] for c in columns] == ["uid", "name", "area", "found"]


def test_train_and_quest_by_area_lowercased(env: Env, db: Path) -> None:
    """The area argument is lowercased and exact."""
    _imported(env, db)
    train = env.search("train", "TestArea")
    assert train.success
    assert env.table_cells()[-1] == ("101", "Training Hall", "testarea", "Trainer")
    quest = env.search("quest", "testarea")
    assert quest.success
    assert env.table_cells()[-1] == ("102", "Quest Office", "testarea", "Questor")


def test_notes_lists_note_text(env: Env, db: Path) -> None:
    """Notes lists the rooms with a note, with the note text."""
    _imported(env, db)
    result = env.search("notes", "testarea")
    assert result.message == ["Mapper notes in testarea: 2 rooms"]
    assert env.table_cells() == [
        ("100", "The Test Bank", "testarea", "bookmark note"),
        ("102", "Quest Office", "testarea", "bookmark wins"),
    ]


def test_search_in_other_area_uses_spaced_details(env: Env, db: Path) -> None:
    """Details with spaces and capitals still match."""
    _imported(env, db)
    result = env.search("shops", "otherarea")
    assert result.success
    assert env.table_cells()[-1] == ("200", "Far Hut", "otherarea", "Shop")


def test_search_here_without_current_room_fails(env: Env, db: Path) -> None:
    """With no current room, here fails."""
    _imported(env, db)
    env.fake.current = None
    result = env.search("shops")
    assert not result.success
    assert result.message == ["Mapper: the current room is not known"]


def test_search_unknown_area(env: Env, db: Path) -> None:
    """An area with no rooms says so."""
    _imported(env, db)
    result = env.search("shops", "nowhere")
    assert not result.success
    assert result.message == ["Mapper: area nowhere has no mapped rooms"]


def test_search_without_match(env: Env, db: Path) -> None:
    """An area with rooms but no match says none were found."""
    _imported(env, db)
    result = env.search("shops", "testarea")
    assert result.success
    env.fake.rooms["100"]["details"] = {"details": "", "coord_id": None, "cont": None}
    result = env.search("shops", "testarea")
    assert result.success
    assert result.message == ["No shops found in testarea"]


def test_search_works_on_captured_rooms(env: Env) -> None:
    """A room stored from GMCP matches the same way as an imported one."""
    room = room_from_gmcp(
        {"num": 1234, "zone": "aylor", "details": "bank,safe", "coord": {"id": 0}},
        "Aylor Bank",
        [],
    )
    del room["exits"]
    env.fake.rooms["1234"] = room
    result = env.search("shops", "aylor")
    assert result.message == ["Mapper shops in aylor: 1 rooms"]
    assert env.table_cells() == [("1234", "Aylor Bank", "aylor", "Bank")]


def test_search_rows_are_in_numeric_uid_order(env: Env) -> None:
    """Rooms sort by number, not by text."""
    for uid in ("9", "10"):
        env.fake.rooms[uid] = {
            "uid": uid,
            "name": f"R{uid}",
            "area": "a",
            "details": {"details": "shop"},
        }
    result = env.search("shops", "a")
    assert result.success
    assert [cells[0] for cells in env.table_cells()] == ["9", "10"]


def test_search_escapes_names(env: Env) -> None:
    """Names and notes go through colorcode.escape."""
    env.fake.rooms["1"] = {
        "uid": "1",
        "name": "@RRed",
        "area": "a",
        "details": {"details": "shop"},
    }
    env.fake.notes["1"] = "@Gnote"
    original = env.fake.__call__

    def escaping(name: str) -> Callable[..., Any]:
        if name == "plugins.core.colors:colorcode.escape":
            return lambda text: text.replace("@", "@@")
        return original(name)

    env.plugin.api = MagicMock(side_effect=escaping)
    assert env.search("shops", "a").success
    assert env.table_cells()[-1] == ("1", "@@RRed", "a", "Shop")
    assert env.search("notes", "a").success
    assert env.table_cells()[-1] == ("1", "@@RRed", "a", "@@Gnote")


def test_command_arguments_are_declared(env: Env) -> None:
    """Each command declares its arguments, and the area defaults to here."""
    arguments = env.plugin._command_importmush.command_data.arguments
    assert [item["args"] for item in arguments] == [("path",)]
    for name in ("shops", "train", "quest", "notes"):
        arguments = getattr(env.plugin, f"_command_{name}").command_data.arguments
        assert [item["args"] for item in arguments] == [("area",)]
        parser = argparse.ArgumentParser(exit_on_error=False)
        parser.add_argument(*arguments[0]["args"], **arguments[0]["kwargs"])
        assert parser.parse_args([]).area == "here"
        assert parser.parse_args(["aylor"]).area == "aylor"


@pytest.fixture
def mapped(env: Env) -> Env:
    """Rooms 1 to 3 in area a and 9 in area b, standing in room 1."""
    for uid, area in (("1", "a"), ("2", "a"), ("3", "a"), ("9", "b")):
        env.fake.rooms[uid] = room(uid, area, f"Room {uid}")
    env.fake.exit_add("1", "n", "2")
    env.fake.exit_add("1", "open door;wait(2);e", "3", 1, {"level": 50})
    env.fake.exit_add("3", "pull lever", "9")
    env.fake.exit_add("9", "squeeze", "1")
    env.fake.current = "1"
    return env


def test_cexits_listing(mapped: Env) -> None:
    """here lists the area, thisroom the room, an area id that area; plain exits are left out."""
    here = mapped.run("cexits", where="here")
    assert here.success
    assert here.message[0] == "Mapper custom exits in here: 2"
    assert [c["name"] for c in mapped.fake.tables[-1][2]] == [
        "uid",
        "name",
        "area",
        "command",
        "to",
        "level",
    ]
    assert mapped.table_cells() == [
        ("1", "Room 1", "a", "open door;wait(2);e", "3", "50"),
        ("3", "Room 3", "a", "pull lever", "9", "0"),
    ]
    assert mapped.run("cexits", where="thisroom").success
    assert len(mapped.table_cells()) == 1
    assert mapped.run("cexits", where="b").success
    assert mapped.table_cells()[0][:4] == ("9", "Room 9", "b", "squeeze")
    mapped.fake.exit_add("*", "enter", "1")
    assert mapped.run("cexits", where="here").success
    assert len(mapped.table_cells()) == 2


def test_lockexit_without_exits_prints_an_empty_table(mapped: Env) -> None:
    """A room with no exits still prints its table, with no rows."""
    mapped.fake.rooms["5"] = room("5", "a")
    result = mapped.run("lockexit", exit=[], room="5", level=None)
    assert result.message == ["Mapper exits of 5"]
    assert mapped.table_cells() == []


def test_cexits_empty_and_unknown_room(mapped: Env) -> None:
    """An area with none gets a message; here needs a known room."""
    assert mapped.run("cexits", where="nowhere").message == ["No custom exits found in nowhere"]
    mapped.fake.current = None
    assert not mapped.run("cexits", where="here").success


def test_cexitdel(mapped: Env) -> None:
    """One named cexit, or all of the room's, are deleted; plain exits stay."""
    mapped.fake.exit_add("1", "pull rope", "2")
    assert not mapped.run("cexitdel", command=["nothing"]).success
    assert mapped.run("cexitdel", command=["pull", "rope"]).success
    assert ("1", "pull rope") not in mapped.fake.exits
    assert ("1", "open door;wait(2);e") in mapped.fake.exits
    assert mapped.run("cexitdel", command=[]).success
    assert set(mapped.fake.exits) >= {("1", "n"), ("3", "pull lever")}
    assert ("1", "open door;wait(2);e") not in mapped.fake.exits
    assert not mapped.run("cexitdel", command=[]).success
    mapped.fake.current = None
    assert not mapped.run("cexitdel", command=[]).success


def test_cexitpurge(mapped: Env) -> None:
    """Without --confirm nothing changes; with it only the named area is purged."""
    before = set(mapped.fake.exits)
    counted = mapped.run("cexitpurge", where="a", confirm=False)
    assert "2 custom exits in a" in counted.message[0]
    assert set(mapped.fake.exits) == before
    assert mapped.run("cexitpurge", where="here", confirm=True).success
    assert set(mapped.fake.exits) == {("1", "n"), ("9", "squeeze")}
    assert mapped.run("cexitpurge", where="here", confirm=True).message == [
        "No custom exits found in a"
    ]
    assert mapped.run("cexitpurge", where="all", confirm=True).success
    assert set(mapped.fake.exits) == {("1", "n")}
    mapped.fake.current = None
    assert not mapped.run("cexitpurge", where="here", confirm=True).success


def test_lockexit(mapped: Env) -> None:
    """List the exits, show a lock, set one keeping touid and cost, and remove it."""
    listed = mapped.run("lockexit", exit=[], room=None, level=None)
    assert listed.message == ["Mapper exits of 1"]
    assert mapped.table_cells() == [("n", "2", "0"), ("open door;wait(2);e", "3", "50")]
    shown = mapped.run("lockexit", exit=["open", "door;wait(2);e"], room=None, level=None)
    assert "needs level 50" in shown.message[0]
    mapped.fake.exit_add("1", "s", "2", 4)
    assert mapped.run("lockexit", exit=["s"], room=None, level=100).success
    assert mapped.fake.exits[("1", "s")] == {
        "fromuid": "1",
        "dir": "s",
        "touid": "2",
        "cost": 4,
        "requirement": {"level": 100},
    }
    assert mapped.run("lockexit", exit=["s"], room="1", level=0).success
    assert mapped.fake.exits[("1", "s")]["requirement"] is None
    assert mapped.fake.exits[("1", "s")]["cost"] == 4
    assert mapped.run("lockexit", exit=["pull", "lever"], room="3", level=70).success
    assert mapped.fake.exits[("3", "pull lever")]["requirement"] == {"level": 70}


def test_lockexit_failures(mapped: Env) -> None:
    """A missing exit and an unknown room fail."""
    assert not mapped.run("lockexit", exit=["up"], room=None, level=5).success
    assert not mapped.run("lockexit", exit=["n"], room="77", level=5).success
    mapped.fake.current = None
    assert not mapped.run("lockexit", exit=[], room=None, level=None).success


def portal(
    env: Env, *command: str, level: int = 0, touid: str | None = None, recall: bool = False
) -> "CommandResult":
    """Run the portal command."""
    return env.run("portal", command=list(command), level=level, touid=touid, recall=recall)


def test_portal_adds(mapped: Env) -> None:
    """A portal goes under *, recall and home under **, --recall forces **; touid defaults here."""
    assert portal(mapped, "enter", "portal", level=20).success
    assert mapped.fake.exits[("*", "enter portal")]["touid"] == "1"
    assert mapped.fake.exits[("*", "enter portal")]["requirement"] == {"level": 20}
    assert portal(mapped, "Home", touid="2").success
    assert ("**", "Home") in mapped.fake.exits
    assert portal(mapped, "gate", recall=True, touid="3").success
    assert ("**", "gate") in mapped.fake.exits
    assert not portal(mapped, "gate", touid="77").success
    assert not portal(mapped, "x;wait(99)").success
    mapped.fake.current = None
    assert not portal(mapped, "gate").success


def test_portal_other_kind_is_replaced(mapped: Env) -> None:
    """Adding a command under the other kind removes the old exit."""
    portal(mapped, "gate")
    portal(mapped, "gate", recall=True)
    assert ("*", "gate") not in mapped.fake.exits
    assert ("**", "gate") in mapped.fake.exits


def add_portals(env: Env) -> None:
    """Three portals in two areas, added out of order."""
    portal(env, "zzz", touid="9", level=5)
    portal(env, "recall", touid="3")
    portal(env, "aaa", touid="2")


def test_portals_listing(mapped: Env) -> None:
    """Sorted by area, room number and command; numbers stay stable under a filter."""
    add_portals(mapped)
    assert mapped.run("portals", filter="").success
    assert [c["name"] for c in mapped.fake.tables[-1][2]] == [
        "#",
        "kind",
        "area",
        "name",
        "to",
        "command",
        "level",
    ]
    assert mapped.table_cells() == [
        ("#1", "portal", "a", "Room 2", "2", "aaa", "0"),
        ("#2", "recall", "a", "Room 3", "3", "recall", "0"),
        ("#3", "portal", "b", "Room 9", "9", "zzz", "5"),
    ]
    assert mapped.run("portals", filter="B").success
    assert mapped.table_cells() == [("#3", "portal", "b", "Room 9", "9", "zzz", "5")]
    assert mapped.run("portals", filter="nope").message == ["No portals found"]


def test_portal_edits(mapped: Env) -> None:
    """Each edit works by #N and by command and keeps the other fields."""
    add_portals(mapped)
    assert mapped.run("portalchange", ref="#1", command=["bbb", "ccc"]).success
    assert ("*", "aaa") not in mapped.fake.exits
    assert mapped.fake.exits[("*", "bbb ccc")]["touid"] == "2"
    assert mapped.run("portallevel", ref="zzz", level=40).success
    assert mapped.fake.exits[("*", "zzz")]["requirement"] == {"level": 40}
    assert mapped.fake.exits[("*", "zzz")]["touid"] == "9"
    assert mapped.run("portallevel", ref="zzz", level=0).success
    assert mapped.fake.exits[("*", "zzz")]["requirement"] is None
    assert mapped.run("portalrecall", ref="zzz").success
    assert ("*", "zzz") not in mapped.fake.exits
    assert mapped.fake.exits[("**", "zzz")]["touid"] == "9"
    assert mapped.run("portalrecall", ref="zzz").success
    assert ("*", "zzz") in mapped.fake.exits
    assert ("**", "zzz") not in mapped.fake.exits
    assert mapped.run("portaldel", ref="recall").success
    assert ("**", "recall") not in mapped.fake.exits


def test_portal_unknown_reference(mapped: Env) -> None:
    """An unknown number or command fails, and a bad new command is refused."""
    add_portals(mapped)
    before = mapped.fake.state()
    assert not mapped.run("portalchange", ref="#9", command=["x"]).success
    assert not mapped.run("portalchange", ref="aaa", command=["wait(0)"]).success
    assert not mapped.run("portallevel", ref="nope", level=3).success
    assert not mapped.run("portalrecall", ref="nope").success
    assert not mapped.run("portaldel", ref="nope").success
    assert mapped.fake.state() == before


def test_portalpurge(mapped: Env) -> None:
    """It needs --confirm and leaves the exits of rooms alone."""
    assert mapped.run("portalpurge", confirm=False).message == ["No portals found"]
    add_portals(mapped)
    count = len(mapped.fake.exits)
    assert "3 portals" in mapped.run("portalpurge", confirm=False).message[0]
    assert len(mapped.fake.exits) == count
    assert mapped.run("portalpurge", confirm=True).success
    assert {f for f, _ in mapped.fake.exits} == {"1", "3", "9"}


def item_portal(env: Env, serial: int = 7, *, touid: str = "2", level: int | None = None) -> None:
    """Record the item portal with this serial straight to a room, with the item in eq."""
    if serial not in env.fake.eq.items:
        env.fake.eq.add(serial, "a swirling portal", level=50)
    wanted = 50 if level is None else level
    requirement = {"serial": serial, **({"level": wanted} if wanted > 0 else {})}
    assert env.fake.exit_add("*", f"eqportal:{serial}", touid, 1, requirement)


def test_item_portal_listing_and_references(mapped: Env) -> None:
    """The item name and serial show in the command column; a bare serial names the portal."""
    item_portal(mapped, level=30)
    assert mapped.fake.exits[("*", "eqportal:7")]["requirement"] == {"serial": 7, "level": 30}
    assert mapped.run("portals", filter="").success
    assert mapped.table_cells()[0] == (
        "#1",
        "portal",
        "a",
        "Room 2",
        "2",
        "a swirling portal (7)",
        "30",
    )
    del mapped.fake.eq.items[7]
    assert mapped.run("portals", filter="").success
    assert mapped.table_cells()[0][5:] == ("item 7 (not carried)", "30")
    mapped.fake.eq.present = False
    assert mapped.run("portals", filter="").success
    assert mapped.table_cells()[0][5:] == ("item 7 (not carried)", "30")
    assert mapped.run("portallevel", ref="7", level=0).success
    assert mapped.fake.exits[("*", "eqportal:7")]["requirement"] == {"serial": 7}
    assert mapped.run("portallevel", ref="#1", level=45).success
    assert mapped.fake.exits[("*", "eqportal:7")]["requirement"] == {"serial": 7, "level": 45}
    assert not mapped.run("portaldel", ref="8").success
    assert mapped.run("portaldel", ref="7").success
    assert ("*", "eqportal:7") not in mapped.fake.exits


def test_item_portal_edits(mapped: Env) -> None:
    """portalchange applies the serial rule and keeps the level; recall is refused."""
    item_portal(mapped, level=30)
    assert not mapped.run("portalrecall", ref="#1").success
    assert mapped.fake.exits[("*", "eqportal:7")]["fromuid"] == "*"
    assert mapped.run("portalchange", ref="#1", command=["hold", "5;enter"]).success
    assert ("*", "eqportal:7") not in mapped.fake.exits
    assert mapped.fake.exits[("*", "hold 5;enter")]["requirement"] == {"level": 30}
    assert mapped.run("portalchange", ref="hold 5;enter", command=["9"]).success
    assert mapped.fake.exits[("*", "eqportal:9")]["requirement"] == {"serial": 9, "level": 30}
    assert mapped.fake.exits[("*", "eqportal:9")]["touid"] == "2"


def learned(env: Env, *, level: int | None = None) -> None:
    """Item 7 is carried and its name leads to room 2; the sync makes its exit."""
    env.fake.eq.add(7, "a swirling portal", level=50)
    record: dict[str, Any] = {"touid": "2"}
    if level is not None:
        record["level"] = level
    env.plugin._save_portal_names({"a swirling portal": record})
    env.plugin._sync_portals()
    assert ("*", "eqportal:7") in env.fake.exits


def test_portal_refuses_a_serial(mapped: Env) -> None:
    """A bare serial is refused with a pointer to eq's portal; nothing is stored or sent."""
    mapped.fake.eq.add(7, "a swirling portal")
    result = mapped.run("portal", command=["7"], level=None, touid="2", recall=False)
    assert not result.success
    assert "#bp.aardwolf.eq.portal" in result.message[0]
    assert ("*", "eqportal:7") not in mapped.fake.exits
    assert mapped.plugin._portal_names() == {}


def test_portallevel_sets_the_record_level(mapped: Env) -> None:
    """The level set on an item exit is kept with the name, so a sync keeps it."""
    learned(mapped)
    assert mapped.run("portallevel", ref="#1", level=30).success
    assert mapped.plugin._portal_names()["a swirling portal"] == {"touid": "2", "level": 30}
    mapped.plugin._sync_portals()
    assert mapped.fake.exits[("*", "eqportal:7")]["requirement"] == {"serial": 7, "level": 30}
    assert mapped.run("portallevel", ref="#1", level=0).success
    mapped.plugin._sync_portals()
    assert mapped.fake.exits[("*", "eqportal:7")]["requirement"] == {"serial": 7}


def test_portaldel_forgets_the_name(mapped: Env) -> None:
    """A deleted item exit does not come back at the next sync."""
    learned(mapped)
    assert mapped.run("portaldel", ref="7").success
    assert mapped.plugin._portal_names() == {}
    mapped.plugin._sync_portals()
    assert ("*", "eqportal:7") not in mapped.fake.exits


def test_portalchange_to_text_forgets_the_name(mapped: Env) -> None:
    """An item exit changed to a text command is not made again by a sync."""
    learned(mapped, level=30)
    assert mapped.run("portalchange", ref="#1", command=["hold", "5;enter"]).success
    assert mapped.plugin._portal_names() == {}
    mapped.plugin._sync_portals()
    assert ("*", "eqportal:7") not in mapped.fake.exits
    assert mapped.fake.exits[("*", "hold 5;enter")]["requirement"] == {"level": 30}


def test_portalpurge_clears_the_records(mapped: Env) -> None:
    """The purge with --confirm forgets the learned destinations too; without it nothing goes."""
    learned(mapped)
    assert mapped.run("portalpurge", confirm=False).success
    assert mapped.plugin._portal_names() != {}
    assert mapped.run("portalpurge", confirm=True).success
    assert mapped.plugin._portal_names() == {}
    mapped.plugin._sync_portals()
    assert ("*", "eqportal:7") not in mapped.fake.exits


def test_portalpurge_clears_records_with_no_exit(mapped: Env) -> None:
    """Records with no exit in the map are cleared by the purge as well."""
    mapped.plugin._save_portal_names({"a swirling portal": {"touid": "2"}})
    assert mapped.run("portalpurge", confirm=False).message == ["No portals found"]
    assert mapped.run("portalpurge", confirm=True).success
    assert mapped.plugin._portal_names() == {}


def test_lockexit_keeps_the_serial(mapped: Env) -> None:
    """Locking an item portal's exit keeps its serial in the requirement."""
    item_portal(mapped, level=30)
    mapped.fake.rooms["*"] = room("*", "a")
    result = mapped.run("lockexit", exit=["eqportal:7"], room="*", level=60)
    assert result.success
    assert mapped.fake.exits[("*", "eqportal:7")]["requirement"] == {"serial": 7, "level": 60}


def test_item_portalpurge(mapped: Env) -> None:
    """The purge removes item portals with the others."""
    item_portal(mapped)
    add_portals(mapped)
    assert mapped.run("portalpurge", confirm=True).success
    assert not [key for key in mapped.fake.exits if key[0] in ("*", "**")]


# the Go column


def _go_env(env: Env) -> Env:
    """Make the core mapper count as loaded and render tables with padded cells."""
    from golinks_support import GoTable

    env.fake.loaded = {"plugins.client.mapper"}
    env.fake.render = GoTable()
    return env


def _go_links(lines: list[str] | str) -> list[tuple[str, str, list[str]]]:
    from golinks_support import linked

    return linked([lines] if isinstance(lines, str) else lines)


def _go_cells(env: Env) -> list[str]:
    return [row.get("go", "<none>") for row in env.fake.tables[-1][1]]


@pytest.mark.parametrize("kind", ["shops", "train", "quest", "notes"])
def test_searches_get_a_go_column(env: Env, kind: str) -> None:
    """Each search lists a Go column with links to the room found; unmapped rooms get none."""
    _go_env(env)
    details = {"details": "shop, trainer, questor"}
    for uid in ("0", "7", "nomap", "12"):
        env.fake.rooms[uid] = {**room(uid, "z"), "details": details}
        env.fake.notes[uid] = "a note"
    env.fake.current = "7"
    result = env.search(kind)
    assert result.success
    assert [c["key"] for c in env.fake.tables[-1][2]] == ["uid", "name", "area", "found", "go"]
    assert _go_cells(env) == ["", "", "(w) (g)", "(w) (g)"]
    assert [row["uid"] for row in env.fake.tables[-1][1]] == ["0", "nomap", "7", "12"]


def test_search_links_run_walkto_and_goto(env: Env) -> None:
    _go_env(env)
    env.fake.rooms["7"] = {**room("7", "z"), "details": {"details": "shop"}}
    env.fake.rooms["0"] = {**room("0", "z"), "details": {"details": "shop"}}
    env.fake.current = "7"
    result = env.search("shops")
    assert env.fake.tables[-1][2][-1] == {"name": "Go", "key": "go"}
    assert _go_links(result.message) == [
        ("(w)", "client.mapper.walkto", ["7"]),
        ("(g)", "client.mapper.goto", ["7"]),
    ]


def test_search_without_the_core_mapper_has_no_go_column(env: Env, db: Path) -> None:
    _imported(env, db)
    assert env.fake.loaded == set()
    env.search("shops")
    assert [c["name"] for c in env.fake.tables[-1][2]] == ["uid", "name", "area", "found"]
    assert all("go" not in row for row in env.fake.tables[-1][1])


def test_cexits_link_the_source_room(mapped: Env) -> None:
    """The Go links of a custom exit lead to the room it is used from."""
    _go_env(mapped)
    result = mapped.run("cexits", where="a")
    assert result.success
    assert [c["name"] for c in mapped.fake.tables[-1][2]][-1] == "Go"
    sources = [row["uid"] for row in mapped.fake.tables[-1][1]]
    assert _go_links(result.message)[0::2] == [
        ("(w)", "client.mapper.walkto", [uid]) for uid in sources
    ]
    assert {row["to"] for row in mapped.fake.tables[-1][1]} != set(sources)


def test_portals_link_the_destination(mapped: Env) -> None:
    """The Go links of a portal lead to its destination room, with both walk and goto."""
    _go_env(mapped)
    add_portals(mapped)
    result = mapped.run("portals", filter="")
    assert [c["name"] for c in mapped.fake.tables[-1][2]][-1] == "Go"
    assert _go_cells(mapped) == ["(w) (g)"] * 3
    assert _go_links(result.message) == [
        (text, command, [uid])
        for uid in ("2", "3", "9")
        for text, command in (("(w)", "client.mapper.walkto"), ("(g)", "client.mapper.goto"))
    ]


def test_portal_to_an_unexplored_room_has_no_links(mapped: Env) -> None:
    _go_env(mapped)
    mapped.fake.exit_add("*", "enter void", "-1")
    result = mapped.run("portals", filter="")
    assert _go_cells(mapped) == [""]
    assert _go_links(result.message) == []


def test_lockexit_has_no_go_column(mapped: Env) -> None:
    _go_env(mapped)
    assert mapped.run("lockexit").success
    assert "go" not in {c["key"] for c in mapped.fake.tables[-1][2]}


def test_doors_lists_the_doors_of_a_room(mapped: Env) -> None:
    """The doors of the current room, or of -r, sorted, with whether each is warded."""
    mapped.fake.exit_add("1", "s", "2", 1, {"level": 10, "door": True, "warded": True})
    mapped.fake.exit_add("1", "n", "2", 1, {"door": True})
    result = mapped.run("doors", room=None)
    assert result.success
    assert result.message == ["Mapper doors of 1"]
    assert [c["name"] for c in mapped.fake.tables[-1][2]] == ["exit", "to", "warded"]
    assert mapped.table_cells() == [("n", "2", "no"), ("s", "2", "yes")]
    mapped.fake.exit_add("3", "e", "1", 1, {"door": True})
    assert mapped.run("doors", room="3").success
    assert mapped.table_cells() == [("e", "1", "no")]


def test_doors_without_doors_or_with_an_unknown_room(mapped: Env) -> None:
    """A room with no doors says so; an unknown room fails."""
    none = mapped.run("doors", room=None)
    assert none.success
    assert none.message == ["Mapper: No doors known in room 1"]
    assert not mapped.run("doors", room="77").success
    mapped.fake.current = None
    assert not mapped.run("doors", room=None).success


def test_lockexit_keeps_the_door_flags(mapped: Env) -> None:
    """Setting or removing a level leaves the door and warded keys."""
    mapped.fake.exit_add("1", "n", "2", 1, {"door": True, "warded": True})
    assert mapped.run("lockexit", exit=["n"], room=None, level=40).success
    assert mapped.fake.exits[("1", "n")]["requirement"] == {
        "level": 40,
        "door": True,
        "warded": True,
    }
    assert mapped.run("lockexit", exit=["n"], room=None, level=0).success
    assert mapped.fake.exits[("1", "n")]["requirement"] == {"door": True, "warded": True}


def test_cexitpurge_directions_lists_only(mapped: Env) -> None:
    """-d without -c lists the direction-word custom exits and changes nothing."""
    mapped.fake.exit_add("1", "down", "2")
    mapped.fake.exit_add("2", "East", "3")
    mapped.fake.exit_add("1", "d", "2")
    before = set(mapped.fake.exits)
    result = mapped.run("cexitpurge", where="a", confirm=False, directions=True)
    assert result.success
    assert set(mapped.fake.exits) == before
    assert result.message[0] == "Mapper direction custom exits in a: 2"
    assert mapped.table_cells() == [
        ("1", "Room 1", "a", "down", "2", "0"),
        ("2", "Room 2", "a", "East", "3", "0"),
    ]
    assert result.message[-1] == "Mapper: 2 direction custom exits in a; add -c to delete"


def test_cexitpurge_directions_confirm_deletes_only_them(mapped: Env) -> None:
    """-d -c deletes the direction words; plain exits and other custom exits stay."""
    mapped.fake.exit_add("1", "down", "2")
    mapped.fake.exit_add("1", "d", "2")
    assert mapped.run("cexitpurge", where="a", confirm=True, directions=True).success
    assert ("1", "down") not in mapped.fake.exits
    assert {("1", "d"), ("1", "n"), ("1", "open door;wait(2);e")} <= set(mapped.fake.exits)
    assert ("3", "pull lever") in mapped.fake.exits


def test_cexitpurge_directions_with_none_found(mapped: Env) -> None:
    """-d with no direction-word custom exit says so."""
    result = mapped.run("cexitpurge", where="a", confirm=False, directions=True)
    assert result.message == ["No custom exits found in a"]


def test_cexitpurge_without_directions_still_counts_all(mapped: Env) -> None:
    """Plain cexitpurge, even with a direction word stored, counts every custom exit."""
    mapped.fake.exit_add("1", "down", "2")
    counted = mapped.run("cexitpurge", where="a", confirm=False, directions=False)
    assert "3 custom exits in a" in counted.message[0]
