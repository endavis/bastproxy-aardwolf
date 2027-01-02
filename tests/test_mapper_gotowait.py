"""A goto with a wait keeps its later commands (#437), through the real core mapper."""

import asyncio
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from mapper_core import DOOR, PORTAL, CoreWorld, core_world
from test_mapper_plugin import PLUGIN_ID
from test_mapper_stop import goto_ends, reply, stop

from aardwolf.mapper.libs import (
    EVENT_GMCP_WRONGDIR,
    EVENT_GOTO_STARTED,
    GOTO_END_REGEX,
    GOTO_END_TRIGGER,
    GOTO_WAIT_REGEX,
    GOTO_WAIT_TRIGGER,
    portal_marker,
)

LOAD = "0123abcd"
# where the first and the second item portal of a path lead to
LANDINGS = ("3", "2")
WAIT = "open door;wait(2);jump"


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[CoreWorld]:
    """A character in room 1 with both mapper plugins and two paths with a wait and a door."""
    with core_world(monkeypatch, tmp_path) as made:
        made.plugin._goto_load = LOAD
        for uid in ("10", "11", "20", "21"):
            made.add_room(uid, "aylor")
        made.core._api_exit_add("1", WAIT, "10")
        made.core._api_exit_add("10", "e", "11", 1, DOOR)
        made.core._api_exit_add("1", "knock;wait(3);climb", "20")
        made.core._api_exit_add("20", "e", "21", 1, DOOR)
        yield made


def marker(walk_id: int) -> str:
    """Return the marker echo of a goto."""
    return f"echo {{bastproxy goto {LOAD} {walk_id}}}"


def wait_marker(number: int) -> str:
    """Return the marker echo sent before a wait."""
    return f"echo {{bastproxy wait {LOAD} {number}}}"


def wait_back(world: CoreWorld) -> None:
    """The MUD answers the marker echo before a wait, the last command sent."""
    match = re.match(GOTO_WAIT_REGEX, world.mud[-1][world.mud[-1].find("{") :])
    assert match is not None
    world.records.append({"trigger_name": GOTO_WAIT_TRIGGER, "matches": match.groupdict()})
    try:
        world.fake.trigger_regs[GOTO_WAIT_TRIGGER]()
    finally:
        world.records.pop()


def with_wait_markers(sent: list[str]) -> list[str]:
    """Return a list of sends with its wait marker before each wait."""
    made: list[str] = []
    number = 0
    for command in sent:
        if command.startswith("|"):
            number += 1
            made.append(wait_marker(number))
        made.append(command)
    return made


def run_through_waits(world: CoreWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    """Run the walk tasks, answering the marker before each wait."""
    run_tasks(world, monkeypatch)
    while world.plugin._wait_held():
        wait_back(world)
        run_tasks(world, monkeypatch)


def run_tasks(world: CoreWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    """Run the plugin's walk tasks; each sleep is listed among the sends as ``|seconds``."""
    real = asyncio.sleep

    async def note(delay: float, result: object = None) -> object:
        world.mud.append(f"|{delay:g}")
        await real(0)
        return result

    name = f"{PLUGIN_ID}:walk"
    with monkeypatch.context() as patched:
        patched.setattr(asyncio, "sleep", note)
        ready = [t for t in world.tasks if t[0] == name]
        world.tasks = [t for t in world.tasks if t[0] != name]
        for _, coro in ready:
            asyncio.run(coro)


def come_back(world: CoreWorld, walk_id: int) -> None:
    """The MUD answers the marker echo."""
    match = re.match(GOTO_END_REGEX, f"{{bastproxy goto {LOAD} {walk_id}}}")
    assert match is not None
    world.records.append({"trigger_name": GOTO_END_TRIGGER, "matches": match.groupdict()})
    try:
        world.fake.trigger_regs[GOTO_END_TRIGGER]()
    finally:
        world.records.pop()


def goto(world: CoreWorld, target: str) -> int:
    """Type a goto, let its path be found, and return its walk_id."""
    world.type_line(f"goto {target}")
    world.search()
    walk_id: int = world.core._walk_id
    return walk_id


# the path table: what is sent at once, and what the tasks send afterwards

Step = tuple[str, str]
# (command, kind): "" a plain exit, "door" a known door, "portal" the item portal
W: Step = (WAIT, "")
S: Step = ("s", "")
PLAIN_E: Step = ("e", "")
E: Step = ("e", "door")
N: Step = ("n", "door")
DOOR_S: Step = ("s", "door")
P: Step = ("", "portal")

PATHS: dict[str, tuple[tuple[Step, ...], list[str], list[str]]] = {
    "wait door": ((W, E), ["open door"], ["|2", "jump", "open e", "e"]),
    "wait door s door": (
        (W, E, S, N),
        ["open door"],
        ["|2", "jump", "open e", "run es", "open n", "n"],
    ),
    "two waits": (
        (W, E, W, DOOR_S),
        ["open door"],
        ["|2", "jump", "open e", "e", "open door", "|2", "jump", "open s", "s"],
    ),
    "wait of 0": ((("sit;wait(0);hop", ""), E), ["sit"], ["hop", "open e", "e"]),
    "wait at the end": ((("hop;wait(3)", ""), E), ["hop"], ["|3", "open e", "e"]),
    "door wait s door": (
        (E, W, S, N),
        ["open e", "e", "open door"],
        ["|2", "jump", "s", "open n", "n"],
    ),
    "wait portal door": (
        (W, P, E),
        ["open door"],
        ["|2", "jump", "enter", "[land]", "open e", "e"],
    ),
    "portal wait door": (
        (P, W, E),
        ["enter"],
        ["[land]", "open door", "|2", "jump", "open e", "e"],
    ),
    "wait door portal door": (
        (W, E, P, N),
        ["open door"],
        ["|2", "jump", "open e", "e", "enter", "[land]", "open n", "n"],
    ),
    "portal door portal door": (
        (P, E, P, N),
        ["enter"],
        ["[land]", "open e", "e", "enter", "[land]", "open n", "n"],
    ),
    "no wait": ((PLAIN_E, E, S), ["e", "open e", "run es"], []),
}


def send_path(world: CoreWorld, steps: tuple[Step, ...]) -> int:
    """Send a goto over these steps as the core mapper does, and return its walk_id."""
    from bastproxy.plugins.client.mapper.plugin._mapper import Exit

    world.add_portal()
    landings = iter(LANDINGS)
    path = [
        Exit("*", portal_marker(PORTAL), next(landings))
        if kind == "portal"
        else Exit(str(50 + index), command, str(51 + index), 1, DOOR if kind else None)
        for index, (command, kind) in enumerate(steps)
    ]
    world.core._send_commands(world.core._goto_commands(path))
    walk_id: int = world.core._walk_id
    world.core._run_started(walk_id)
    world.raise_event(EVENT_GOTO_STARTED, {"walk_id": walk_id, "step_count": len(path)})
    return walk_id


def drain(world: CoreWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    """Run the tasks and land after each portal until nothing is held."""
    landings = iter(LANDINGS)
    run_through_waits(world, monkeypatch)
    while world.plugin._held_walk is not None:
        world.mud.append("[land]")
        world.move(next(landings))
        run_through_waits(world, monkeypatch)


@pytest.mark.parametrize("name", PATHS)
def test_the_order_of_a_path(world: CoreWorld, monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    """Each command goes in path order, and the marker is the last one."""
    steps, at_once, later = PATHS[name]
    ended = goto_ends(world, monkeypatch)
    walk_id = send_path(world, steps)
    first = list(world.mud)
    drain(world, monkeypatch)
    assert world.mud.count(marker(walk_id)) == 1
    assert world.mud[-1] == marker(walk_id)
    sent = world.mud[:-1]
    assert sent[: len(at_once)] == at_once
    assert sent[len(at_once) :] == with_wait_markers(later)
    assert [c for c in first if c != marker(walk_id)] == at_once
    come_back(world, walk_id)
    assert ended == [walk_id]


@pytest.mark.parametrize("door", [True, False])
def test_the_goto_of_the_issue(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, door: bool
) -> None:
    """The commands behind the wait are sent, with and without a door on the later step."""
    if not door:
        world.core._api_exit_add("10", "e", "11")
    ended = goto_ends(world, monkeypatch)
    walk_id = goto(world, "11")
    assert world.mud == ["open door"]
    run_through_waits(world, monkeypatch)
    moves = ["open e", "e"] if door else ["e"]
    assert world.mud == ["open door", wait_marker(1), "|2", "jump", *moves, marker(walk_id)]
    come_back(world, walk_id)
    assert ended == [walk_id]


def locked(world: CoreWorld) -> None:
    """The MUD says a door is locked."""
    world.records.append({"trigger_name": "notready_locked"})
    world.fake.trigger_regs["notready_locked"]()
    world.records.pop()


HALTS: dict[str, tuple[Any, list[str]]] = {
    "stop": (stop, ["stop"]),
    "wrongdir": (lambda world: world.raise_event(EVENT_GMCP_WRONGDIR), ["stop"]),
    "locked": (locked, ["stop"]),
    "disconnect": (CoreWorld.disconnect, []),
    "unload": (lambda world: world.plugin._phook_uninitialize(), []),
}


@pytest.mark.parametrize("halt", HALTS)
def test_nothing_is_sent_after_a_halt(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, halt: str
) -> None:
    """What waits, the kept open included, is dropped."""
    goto(world, "11")
    assert world.mud == ["open door"]
    act, sent = HALTS[halt]
    act(world)
    run_tasks(world, monkeypatch)
    world.search()
    assert world.mud == ["open door", *sent]


@pytest.mark.parametrize("command", ["goto", "walkto"])
def test_a_new_run_during_the_wait(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, command: str
) -> None:
    """The new goto or walk sends only its own commands."""
    goto(world, "11")
    world.type_line(f"{command} 32418")
    run_tasks(world, monkeypatch)
    assert world.mud == ["open door", "stop"]
    reply(world)
    world.search()
    run_tasks(world, monkeypatch)
    own = [marker(world.core._walk_id)] if command == "goto" else []
    assert world.mud == ["open door", "stop", "w", *own]


def test_a_new_goto_with_its_own_wait_and_door(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Nothing of the old path joins the new one."""
    goto(world, "11")
    world.type_line("goto 21")
    reply(world)
    world.search()
    walk_id: int = world.core._walk_id
    run_through_waits(world, monkeypatch)
    assert world.mud == [
        "open door",
        "stop",
        "knock",
        wait_marker(1),
        "|3",
        "climb",
        "open e",
        "e",
        marker(walk_id),
    ]


def test_a_refused_portal_after_a_wait(world: CoreWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    """The kept open and the move behind the portal are never sent."""
    walk_id = send_path(world, (W, P, E))
    run_through_waits(world, monkeypatch)
    world.fake.trigger_regs["noportal"]()
    world.move("3")
    run_tasks(world, monkeypatch)
    assert world.mud == ["open door", wait_marker(1), "|2", "jump", "enter", marker(walk_id)]


def test_a_walk_over_the_same_map(world: CoreWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    """A walk is sent step by step, as before."""
    world.type_line("walkto 11")
    world.search()
    assert world.mud == ["open door"]
    run_tasks(world, monkeypatch)
    assert world.mud == ["open door", "|2", "jump"]
    world.move("10")
    world.search()
    assert world.mud == ["open door", "|2", "jump", "open e", "e"]
