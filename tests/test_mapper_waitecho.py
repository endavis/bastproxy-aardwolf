"""The marker echo that starts the seconds of a wait in a goto (#487), through the real mapper."""

import asyncio
import re
from collections.abc import Callable, Iterator
from pathlib import Path
from types import SimpleNamespace

import pytest
from mapper_core import DOOR, CoreWorld, core_world
from test_mapper_gotowait import (
    HALTS,
    LOAD,
    WAIT,
    come_back,
    goto,
    marker,
    run_tasks,
    wait_marker,
)
from test_mapper_plugin import PLUGIN_ID
from test_mapper_stop import goto_ends, stop

from aardwolf.mapper.libs import (
    GOTO_END_REGEX,
    GOTO_WAIT_REGEX,
    GOTO_WAIT_TIMEOUT,
    GOTO_WAIT_TRIGGER,
    STOP_REPLY_TRIGGER,
)

CANCELLED = "-- Input Cancelled --"
NOTHING = "There are no commands in your queue to cancel."
SILENT = "Mapper: the game did not answer before a wait; the goto stops"
DROPPED = "Mapper: the game cancelled its queue; the goto stops"
TWO_WAITS = "knock;wait(1);climb;wait(1);hop"


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[CoreWorld]:
    """A character in room 1 with a path with one wait, one with two and one with a long one."""
    with core_world(monkeypatch, tmp_path) as made:
        made.plugin._goto_load = LOAD
        for uid in ("10", "11", "30", "40"):
            made.add_room(uid, "aylor")
        made.core._api_exit_add("1", WAIT, "10")
        made.core._api_exit_add("10", "e", "11", 1, DOOR)
        made.core._api_exit_add("1", TWO_WAITS, "30")
        made.core._api_exit_add("1", "knock;wait(40);climb", "40")
        yield made


def answer(world: CoreWorld, number: int, load: str = LOAD) -> None:
    """The MUD sends the marker of a wait."""
    match = re.match(GOTO_WAIT_REGEX, f"{{bastproxy wait {load} {number}}}")
    assert match is not None
    world.records.append({"trigger_name": GOTO_WAIT_TRIGGER, "matches": match.groupdict()})
    try:
        world.fake.trigger_regs[GOTO_WAIT_TRIGGER]()
    finally:
        world.records.pop()


def cancelled(world: CoreWorld, text: str) -> None:
    """The MUD sends a cancelled-queue line."""
    line = SimpleNamespace(noansi=text)
    world.records.append({"trigger_name": STOP_REPLY_TRIGGER, "line": line})
    try:
        world.fake.trigger_regs[STOP_REPLY_TRIGGER]()
    finally:
        world.records.pop()


def waiting(world: CoreWorld) -> list[str]:
    """Return the client lines that say a wait began."""
    return [line for line in world.client if line.startswith("Mapper: waiting")]


def expire(world: CoreWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    """Let the queued marker timers run out."""
    world.run("gotowait", monkeypatch)


def test_the_seconds_start_when_the_marker_is_back(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Before that nothing is sent and no wait is reported."""
    walk_id = goto(world, "11")
    run_tasks(world, monkeypatch)
    run_tasks(world, monkeypatch)
    assert world.mud == ["open door", wait_marker(1)]
    assert waiting(world) == []
    answer(world, 1)
    assert waiting(world) == []
    run_tasks(world, monkeypatch)
    assert waiting(world) == ["Mapper: waiting 2 seconds"]
    assert world.mud[2:] == ["|2", "jump", "open e", "e", marker(walk_id)]


def test_each_wait_has_its_own_marker(world: CoreWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    """An old marker and a marker of another load start nothing."""
    ended = goto_ends(world, monkeypatch)
    walk_id = goto(world, "30")
    run_tasks(world, monkeypatch)
    answer(world, 1)
    run_tasks(world, monkeypatch)
    sent = ["knock", wait_marker(1), "|1", "climb", wait_marker(2)]
    assert world.mud == sent
    answer(world, 1)
    answer(world, 2, load="deadbeef")
    run_tasks(world, monkeypatch)
    assert world.mud == sent
    answer(world, 2)
    run_tasks(world, monkeypatch)
    answer(world, 2)
    run_tasks(world, monkeypatch)
    assert world.mud == [*sent, "|1", "hop", marker(walk_id)]
    assert ended == []
    come_back(world, walk_id)
    assert ended == [walk_id]


@pytest.mark.parametrize(
    ("level", "sent"),
    [
        (202, ["open door", f"echo self {{bastproxy wait {LOAD} 1}}"]),
        (None, ["open door", "|2", "jump", "open e", "e"]),
    ],
)
def test_the_level_picks_the_marker(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, level: int | None, sent: list[str]
) -> None:
    """From level 202 it is ``echo self``; with no known level the seconds start at once."""
    world.fake.gmcp["char.status.level"] = level
    goto(world, "11")
    run_tasks(world, monkeypatch)
    assert world.mud == sent


def run_cexit(world: CoreWorld) -> None:
    """Record a custom exit during the goto."""
    world.fake.args = {
        "command": ["enter hole"],
        "level": 0,
        "timeout": 0,
        "touid": None,
        "fromuid": None,
    }
    assert world.plugin._command_cexit().success


DROPS: dict[str, Callable[[CoreWorld], None]] = {
    **{name: act for name, (act, _) in HALTS.items()},
    "goto": lambda world: world.type_line("goto 32418"),
    "walkto": lambda world: world.type_line("walkto 32418"),
    "cexit": run_cexit,
}


@pytest.mark.parametrize("drop", DROPS)
def test_a_held_wait_is_dropped(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, drop: str
) -> None:
    """The rest is not sent, also when the marker comes back later."""
    goto(world, "11")
    run_tasks(world, monkeypatch)
    DROPS[drop](world)
    sent = list(world.mud)
    answer(world, 1)
    run_tasks(world, monkeypatch)
    expire(world, monkeypatch)
    assert world.mud == sent
    assert "jump" not in sent
    assert SILENT not in world.client


def test_a_cancelled_queue_ends_a_held_goto(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The marker was cancelled too: one end, a line for the client, nothing more sent."""
    ended = goto_ends(world, monkeypatch)
    walk_id = goto(world, "11")
    run_tasks(world, monkeypatch)
    cancelled(world, CANCELLED)
    answer(world, 1)
    run_tasks(world, monkeypatch)
    expire(world, monkeypatch)
    assert ended == [walk_id]
    assert world.client.count(DROPPED) == 1
    assert world.mud == ["open door", wait_marker(1)]


def test_nothing_to_cancel_keeps_the_hold(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The marker was not cancelled, so the goto goes on."""
    ended = goto_ends(world, monkeypatch)
    walk_id = goto(world, "11")
    run_tasks(world, monkeypatch)
    cancelled(world, NOTHING)
    assert ended == []
    answer(world, 1)
    run_tasks(world, monkeypatch)
    assert world.mud[2:] == ["|2", "jump", "open e", "e", marker(walk_id)]


def test_a_late_reply_after_our_stop_timed_out(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """It cannot be told from a stop typed to the game, so the new goto ends and says so."""
    ended = goto_ends(world, monkeypatch)
    goto(world, "11")
    stop(world)
    world.run("stop", monkeypatch)
    walk_id = goto(world, "11")
    run_tasks(world, monkeypatch)
    ended.clear()
    cancelled(world, CANCELLED)
    assert ended == [walk_id]
    assert DROPPED in world.client


@pytest.mark.parametrize("text", [CANCELLED, NOTHING])
@pytest.mark.parametrize("before_the_task", [True, False])
def test_the_line_while_the_seconds_run(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, text: str, before_the_task: bool
) -> None:
    """The goto ends once and the rest is sent; a second wait behind it counts at once."""
    ended = goto_ends(world, monkeypatch)
    walk_id = goto(world, "30")
    if not before_the_task:
        run_tasks(world, monkeypatch)
        answer(world, 1)
    cancelled(world, text)
    run_tasks(world, monkeypatch)
    assert ended == [walk_id]
    echoed = [] if before_the_task else [wait_marker(1)]
    assert world.mud == ["knock", *echoed, "|1", "climb", "|1", "hop"]
    assert DROPPED not in world.client


def test_a_wait_longer_than_the_timer(world: CoreWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    """The timer of the marker does nothing once the seconds run."""
    walk_id = goto(world, "40")
    run_tasks(world, monkeypatch)
    answer(world, 1)
    expire(world, monkeypatch)
    run_tasks(world, monkeypatch)
    assert SILENT not in world.client
    assert world.mud == ["knock", wait_marker(1), "|40", "climb", marker(walk_id)]


def test_the_timeout_is_thirty_seconds() -> None:
    """The time with no marker and no new room."""
    assert GOTO_WAIT_TIMEOUT == 30.0


def test_a_silent_marker_ends_the_goto(world: CoreWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    """The rest is dropped, the end is reported once and the next goto sends stop first."""
    ended = goto_ends(world, monkeypatch)
    walk_id = goto(world, "11")
    run_tasks(world, monkeypatch)
    expire(world, monkeypatch)
    assert ended == [walk_id]
    assert world.client.count(SILENT) == 1
    answer(world, 1)
    run_tasks(world, monkeypatch)
    assert world.mud == ["open door", wait_marker(1)]
    world.type_line("goto 32418")
    assert world.mud[-1] == "stop"


def test_a_new_room_restarts_the_timer(world: CoreWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    """The timer from before the room does nothing; the newer one still ends the goto."""
    ended = goto_ends(world, monkeypatch)
    walk_id = goto(world, "11")
    run_tasks(world, monkeypatch)
    world.move("2")
    name = f"{PLUGIN_ID}:gotowait"
    old, new = [coro for task, coro in world.tasks if task == name]
    world.tasks = [task for task in world.tasks if task[0] != name]

    async def no_wait(_delay: float, result: object = None) -> object:
        return result

    with monkeypatch.context() as patched:
        patched.setattr(asyncio, "sleep", no_wait)
        asyncio.run(old)
        assert ended == []
        asyncio.run(new)
    assert ended == [walk_id]


def test_running_reports_during_the_hold_are_no_new_run(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The goto is still one run while its wait is held."""
    new_runs: list[bool] = []
    real = world.core._api_character_running_set

    def spy(owner: str, running: bool) -> bool:
        new_runs.append(bool(real(owner, running)))
        return new_runs[-1]

    monkeypatch.setattr(world.core, "_api_character_running_set", spy)
    goto(world, "11")
    run_tasks(world, monkeypatch)
    for state in (12, 3, 12, 3, 12):
        world.fake.gmcp["char.status.state"] = state
        world.plugin._eventcb_char_status()
    assert new_runs == [False] * 5


@pytest.mark.parametrize("command", ["walkto", "cexit"])
def test_no_marker_outside_a_goto(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, command: str
) -> None:
    """A walk and a custom exit being recorded count at once."""
    if command == "walkto":
        world.type_line("walkto 11")
        world.search()
    else:
        world.fake.args = {
            "command": [WAIT],
            "level": 0,
            "timeout": 0,
            "touid": None,
            "fromuid": None,
        }
        assert world.plugin._command_cexit().success
    run_tasks(world, monkeypatch)
    assert world.mud == ["open door", "|2", "jump"]


@pytest.mark.parametrize("prefix", ["", "Tester echo> ", "*[AFK]* Tester echo> "])
def test_the_regex_takes_both_forms(prefix: str) -> None:
    """The plain marker and the ``echo self`` answer match."""
    match = re.match(GOTO_WAIT_REGEX, f"{prefix}{{bastproxy wait {LOAD} 7}}")
    assert match is not None
    assert match.groupdict() == {"load": LOAD, "number": "7"}
    assert re.match(GOTO_END_REGEX, f"{prefix}{{bastproxy wait {LOAD} 7}}") is None


@pytest.mark.parametrize(
    "text",
    [
        f"Someone says '{{bastproxy wait {LOAD} 7}}'",
        f"{{bastproxy wait {LOAD} 7}} and more",
        f"{{bastproxy goto {LOAD} 7}}",
        "{bastproxy wait xyz 7}",
    ],
)
def test_the_regex_refuses_other_lines(text: str) -> None:
    """Only a whole marker line matches."""
    assert re.match(GOTO_WAIT_REGEX, text) is None
