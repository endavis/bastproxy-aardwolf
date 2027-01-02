"""A goto or walk behind an item portal waits for the portal's room (#436).

The real core mapper drives the Aardwolf mapper. Room 1 is where the character starts and the
portal item leads to room 3, with rooms 5 and 6 east of it.
"""

from collections.abc import Iterator
from pathlib import Path

import pytest
from mapper_core import PORTAL, CoreWorld, _info, core_world
from test_mapper_gotowait import wait_back
from test_mapper_plugin import PLUGIN_ID

from aardwolf.mapper.libs import (
    AYLOR_RECALL_UID,
    EVENT_MOVE_ROOM,
    NOT_READY_LINES,
    PORTAL_ARRIVAL_TIMEOUT,
    REFUSAL_BLOCKED,
    STOP_REPLY_TRIGGER,
    portal_marker,
)

RESTORED = ("equip", 200, "hold")
WRONG = "Mapper: room 2 is not the portal's room 3; the goto stops"
SILENT = "Mapper: no new room after the portal; the goto stops"
WALK_SILENT = "Mapper: no new room after the portal; the walk goes around it"
TIMER = f"{PLUGIN_ID}:portal"


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[CoreWorld]:
    """A character in room 1 with the portal item and the rooms behind it."""
    with core_world(monkeypatch, tmp_path) as made:
        made.add_portal()
        for uid in ("5", "6"):
            made.add_room(uid, "aylor")
        made.core._api_exit_add("3", "e", "5")
        made.core._api_exit_add("5", "e", "6")
        yield made


def go(world: CoreWorld, command: str) -> None:
    """Type a command and let the core mapper find its path."""
    world.type_line(command)
    world.search()


def timers(world: CoreWorld) -> int:
    """Return the number of portal timers queued."""
    return sum(1 for name, _ in world.tasks if name == TIMER)


def expire(world: CoreWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    """Let the queued portal timers run out."""
    world.run("portal", monkeypatch)


def said(world: CoreWorld) -> list[str]:
    """Return the client lines about a portal that failed."""
    wanted = ("portal's room", "after the portal", "refused", "stopped:")
    return [line for line in world.client if any(text in line for text in wanted)]


def marked(sent: list[str]) -> list[str]:
    """Return what was sent with the goto end marker shortened to ``echo``."""
    return ["echo" if "{bastproxy goto " in line else line for line in sent]


def assert_dropped(world: CoreWorld, before: list[str]) -> None:
    """Only the goto end marker followed what was sent, and the gear is worn again.

    After a portal that is the last step, the marker was sent with it.
    """
    assert marked(world.mud) == [*before, "echo"]
    assert world.plugin._held_walk is None
    assert world.plugin._taken is None
    assert world.plugin._portal_wait is None


def test_the_timeout_is_five_seconds() -> None:
    """The portal has five seconds to bring a new room."""
    assert PORTAL_ARRIVAL_TIMEOUT == 5.0


def wear_portal(world: CoreWorld) -> None:
    """The portal is in the hand already, so there is no gear to put back."""
    world.fake.eq.worn["hold"] = PORTAL
    world.fake.eq.items[PORTAL]["container"] = "Worn"


@pytest.mark.parametrize("worn", [False, True])
@pytest.mark.parametrize("destination", ["6", "3"])
def test_a_wrong_room_stops_the_goto(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, destination: str, worn: bool
) -> None:
    """Nothing planned for the portal's room is sent, also for a last step or a worn portal."""
    if worn:
        wear_portal(world)
    go(world, f"goto {destination}")
    assert world.mud[0] == "enter"
    world.fake.eq.calls.clear()
    world.move("2")
    assert_dropped(world, ["enter"])
    assert (RESTORED in world.fake.eq.calls) is not worn
    assert said(world) == [WRONG]
    world.run("walk", monkeypatch)
    expire(world, monkeypatch)
    assert_dropped(world, ["enter"])
    assert said(world) == [WRONG]


def test_the_portal_room_releases_the_held_commands(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The gear is back before the rest of the path is sent, and the timer does nothing."""
    go(world, "goto 6")
    world.fake.eq.calls.clear()
    sent_at: list[bool] = []
    real = world.plugin._send_rest

    def spy(chunks: list[tuple[float, list[str]]], token: int) -> None:
        sent_at.append(RESTORED in world.fake.eq.calls)
        real(chunks, token)

    monkeypatch.setattr(world.plugin, "_send_rest", spy)
    world.move("3")
    world.run("walk", monkeypatch)
    assert sent_at == [True]
    assert world.mud[:2] == ["enter", "run 2e"]
    expire(world, monkeypatch)
    assert said(world) == []


@pytest.mark.parametrize("worn", [False, True])
@pytest.mark.parametrize("destination", ["6", "3"])
def test_no_new_room_stops_the_goto(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, destination: str, worn: bool
) -> None:
    """The timer drops the hold, also for a last step and a portal already worn."""
    if worn:
        wear_portal(world)
    go(world, f"goto {destination}")
    world.fake.eq.calls.clear()
    expire(world, monkeypatch)
    assert_dropped(world, ["enter"])
    assert (RESTORED in world.fake.eq.calls) is not worn
    assert said(world) == [SILENT]
    world.move("3")
    world.run("walk", monkeypatch)
    assert_dropped(world, ["enter"])


@pytest.mark.parametrize("failure", ["wrong room", "late landing"])
def test_resume_searches_from_the_new_room(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, failure: str
) -> None:
    """The goto keeps its target after either failure."""
    go(world, "goto 6")
    if failure == "wrong room":
        world.move("2")
    else:
        expire(world, monkeypatch)
        world.move("3")
    assert said(world) == [WRONG if failure == "wrong room" else SILENT]
    assert "run 2e" not in world.mud
    before = len(world.mud)
    go(world, "resume")
    # the goto's marker is not back yet, so a stop goes first
    assert world.mud[before:] == ["stop"]
    world.fake.trigger_regs[STOP_REPLY_TRIGGER]()
    world.search()
    world.run("walk", monkeypatch)
    new = world.mud[before + 1 :]
    if failure == "late landing":
        assert new[0] == "run 2e"
    else:
        assert new


def between(world: CoreWorld, exit_command: str) -> None:
    """The rooms near 1 refuse portals, so a custom exit to room 7 comes before the portal."""
    for uid in ("1", "2", AYLOR_RECALL_UID):
        room = {"uid": uid, "name": f"Room {uid}", "area": "aylor", "x": None, "y": None}
        world.core._api_room_add({**room, "flags": ["noportal"]})
    world.add_room("7", "aylor")
    for uid in ("20", "21", "22"):
        world.add_room(uid, "aylor")
    world.core._api_exit_add("1", exit_command, "7")
    world.core._api_exit_add("*", portal_marker(PORTAL), "20")
    world.core._api_exit_add("20", "e", "21")
    world.core._api_exit_add("21", "e", "22")


def test_rooms_before_the_portal_keep_the_hold(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The room in between and the room the portal is used from change nothing."""
    between(world, "u;n")
    go(world, "goto 22")
    world.run("walk", monkeypatch)
    sent = ["u", "n", "enter"]
    assert world.mud == sent
    world.fake.eq.calls.clear()
    for uid in ("2", "7"):
        world.move(uid)
        assert world.mud == sent
        assert world.fake.eq.calls == []
        assert world.plugin._held_walk is not None
    world.move("20")
    world.run("walk", monkeypatch)
    assert world.mud[:4] == [*sent, "run 2e"]
    assert RESTORED in world.fake.eq.calls
    assert said(world) == []


def test_a_wrong_room_after_the_entry_room_stops_the_goto(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Once the portal's own room arrived, any other room but its target is wrong."""
    between(world, "u;n")
    go(world, "goto 22")
    world.run("walk", monkeypatch)
    world.move("7")
    world.move("2")
    assert_dropped(world, ["u", "n", "enter"])
    assert said(world) == ["Mapper: room 2 is not the portal's room 20; the goto stops"]


def test_a_portal_behind_a_wait_counts_from_enter(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The timer starts with enter, and an entry room reached before it counts."""
    between(world, "climb;wait(5);enter hole")
    go(world, "goto 22")
    assert timers(world) == 0
    world.move("7")
    world.run("walk", monkeypatch)
    wait_back(world)
    world.run("walk", monkeypatch)
    assert world.mud[-1] == "enter"
    assert timers(world) == 1
    before = list(world.mud)
    world.move("2")
    assert_dropped(world, before)


def test_a_new_room_on_the_way_restarts_the_timer(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The older timer does nothing; the new one ends the goto."""
    between(world, "u;n")
    go(world, "goto 22")
    world.run("walk", monkeypatch)
    old = [task for task in world.tasks if task[0] == TIMER]
    assert len(old) == 1
    world.tasks = [task for task in world.tasks if task[0] != TIMER]
    world.move("2")
    new, world.tasks = world.tasks, old
    expire(world, monkeypatch)
    assert world.plugin._held_walk is not None
    assert said(world) == []
    world.tasks = new
    expire(world, monkeypatch)
    assert said(world) == [SILENT]


def test_each_of_two_portals_has_its_own_room_and_timer(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The second portal is judged against its own room."""
    world.plugin._movement(
        [
            {"fromuid": "*", "dir": portal_marker(PORTAL), "touid": "3"},
            {"fromuid": "*", "dir": portal_marker(PORTAL), "touid": "6"},
            {"fromuid": "6", "dir": "n", "touid": "5"},
        ]
    )
    world.move("3")
    world.run("walk", monkeypatch)
    assert world.mud == ["enter", "enter"]
    assert world.plugin._portal_wait is not None
    assert world.plugin._portal_wait.touid == "6"
    expire(world, monkeypatch)
    assert said(world) == [SILENT]
    assert "n" not in world.mud


def test_a_refresh_and_an_unnumbered_room_keep_the_hold(world: CoreWorld) -> None:
    """Neither is another room."""
    go(world, "goto 6")
    world.move("1")
    world.raise_event(EVENT_MOVE_ROOM, {"to": _info("-1", "aylor")})
    assert world.plugin._held_walk is not None
    assert world.plugin._portal_wait is not None
    assert world.mud == ["enter"]
    world.move("2")
    assert_dropped(world, ["enter"])


def test_a_portal_with_no_known_room_is_not_judged(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """No timer starts and any room releases the rest."""
    world.plugin._movement(
        [{"fromuid": "*", "dir": portal_marker(PORTAL)}, {"fromuid": "3", "dir": "e"}]
    )
    assert timers(world) == 0
    world.move("2")
    world.run("walk", monkeypatch)
    assert world.mud == ["enter", "e"]


def test_a_wrong_room_reroutes_a_walk(world: CoreWorld) -> None:
    """The gear goes back, the plugin says nothing and the core mapper goes on."""
    go(world, "walkto 6")
    assert world.mud == ["enter"]
    world.fake.eq.calls.clear()
    world.move("2")
    world.search()
    assert RESTORED in world.fake.eq.calls
    assert said(world) == []
    assert world.plugin._walking()
    assert len(world.mud) > 1


def test_no_new_room_blocks_the_portal_step_of_a_walk(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The step is reported blocked once and the core mapper searches again."""
    reported: list[str] = []
    real = world.core._api_walk_refusal_set

    def spy(reason: str) -> object:
        reported.append(reason)
        return real(reason)

    monkeypatch.setattr(world.core, "_api_walk_refusal_set", spy)
    go(world, "walkto 6")
    world.fake.eq.calls.clear()
    expire(world, monkeypatch)
    world.search()
    assert reported == [REFUSAL_BLOCKED]
    assert said(world) == [WALK_SILENT]
    assert RESTORED in world.fake.eq.calls
    assert len(world.mud) > 1


@pytest.mark.parametrize("action", ["stop", "new goto", "disconnect", "unload"])
def test_the_timer_of_a_dropped_goto_does_nothing(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, action: str
) -> None:
    """After the goto is gone the timer sends, says and wears nothing."""
    go(world, "goto 6")
    assert timers(world) == 1
    if action == "stop":
        go(world, "stop")
    elif action == "new goto":
        go(world, "goto 2")
    elif action == "disconnect":
        world.disconnect()
    else:
        world.plugin._cancel_walk()
    before = list(world.mud), list(world.client), list(world.fake.eq.calls)
    expire(world, monkeypatch)
    assert (world.mud, world.client, world.fake.eq.calls) == before


def test_a_not_ready_line_leaves_only_the_gear_to_the_timer(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The goto was dropped already, so no line about the portal follows."""
    go(world, "goto 6")
    world.plugin._halt_run(f"not ready: {NOT_READY_LINES[0].reason}")
    assert world.plugin._taken is not None
    world.fake.eq.calls.clear()
    before = list(world.mud), list(world.client)
    expire(world, monkeypatch)
    assert RESTORED in world.fake.eq.calls
    assert (world.mud, world.client) == before


@pytest.mark.parametrize(
    ("failure", "reason"),
    [
        ("wrong room", f"room 3 is not the portal's room {AYLOR_RECALL_UID}"),
        ("timeout", "no new room after the portal"),
        ("noportal", "the portal was refused"),
    ],
)
def test_a_failed_recall_leg_ends_the_speedwalk_with_one_line(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, failure: str, reason: str
) -> None:
    """The speedwalk ends at once and its recall timer adds nothing."""
    world.core._api_exit_add("*", portal_marker(PORTAL), AYLOR_RECALL_UID)
    world.move("4")
    assert world.plugin._api_speedwalk_run("kimr")
    world.search()
    assert marked(world.mud) == ["enter", "echo"]
    if failure == "wrong room":
        world.move("3")
    elif failure == "timeout":
        expire(world, monkeypatch)
    else:
        world.plugin._trigger_noportal()
    assert world.plugin._speedwalk is None
    world.run("speedwalk", monkeypatch)
    expire(world, monkeypatch)
    assert said(world) == [f"Mapper: the speedwalk of Kimr's Farm stopped: {reason}"]
    assert "the goto stops" not in " ".join(world.client)
