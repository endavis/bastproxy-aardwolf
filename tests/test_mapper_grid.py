"""Tests for the continent grid fallback of the mapper plugin, on a made-up map."""

import asyncio
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from test_mapper_plugin import Env, make

from aardwolf.mapper.libs import (
    GRID_CANDIDATES,
    GRID_MAX_RESTARTS,
    first_positional,
    grid_cell,
    manhattan,
    nearest_cells,
    next_grid_move,
    noportals_arg,
    opposite_cell,
    step_cell,
)

MAPPER = "plugins.client.mapper"
GRID_GROUP = "plugins.aardwolf.mapper.grid"
TIMEOUT = "aardwolf.mapper.plugin._mapper.GRID_MOVE_TIMEOUT"
PATH = {"start": "x", "target": "900", "cost": 1, "steps": []}


def room(uid: str, x: int, y: int, area: str = "cont1") -> dict[str, Any]:
    """Return a stored continent room."""
    return {"uid": uid, "area": area, "x": x, "y": y}


def info(num: int, x: int, y: int, zone: str = "cont1", cont: int = 1) -> dict[str, Any]:
    """Return a room.info message for a made-up continent cell."""
    return {
        "num": num,
        "name": "Grass",
        "zone": zone,
        "terrain": "field",
        "exits": {},
        "coord": {"id": 0, "x": x, "y": y, "cont": cont},
    }


@pytest.fixture
def grid(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Env]:
    """A plugin standing on cell (0, 0) of a made-up continent, with one connecting room."""
    made = make(monkeypatch, tmp_path, {})
    rooms = made.fake.rooms
    rooms["100"] = room("100", 0, 0)
    rooms["200"] = room("200", 3, 0)
    rooms["900"] = {"uid": "900", "area": "town", "x": None, "y": None}
    made.fake.paths[("200", "900")] = PATH
    made.move(info(100, 0, 0))
    yield made
    for task in made.fake.tasks:
        task.close()


def command(env: Env, name: str, args: str = "900", plugin_id: str = MAPPER) -> None:
    """The core mapper is about to run a command."""
    env.fake.record = {"plugin_id": plugin_id, "command": name, "args": args}
    env.plugin._eventcb_args_modify()


def fail(env: Env, reason: str = "no path", target: str = "900") -> None:
    """The core walk failed."""
    env.fake.record = {"target": target, "reason": reason, "uid": env.fake.current}
    env.plugin._eventcb_walk_failed()


def goto_fail(
    env: Env, reason: str = "no path", target: str = "900", *, portals: bool = True
) -> None:
    """The core goto sent nothing."""
    env.fake.record = {
        "target": target,
        "reason": reason,
        "start": env.fake.current,
        "portals": portals,
        "recalls": True,
    }
    env.plugin._eventcb_goto_failed()


def run_next(env: Env) -> None:
    """Run the oldest queued task."""
    asyncio.run(env.fake.tasks.pop(0))


def running(env: Env) -> bool:
    """Return True while a grid leg runs."""
    return env.plugin._grid is not None


def drop_tasks(env: Env) -> None:
    """Close the queued tasks, such as the timeouts of moves already answered."""
    while env.fake.tasks:
        env.fake.tasks.pop().close()


def begin(env: Env, name: str = "walkto", args: str = "900") -> None:
    """walkto fails with no path and the search for the connecting room runs."""
    command(env, name, args)
    fail(env)
    run_next(env)


def arrive(env: Env, num: int, x: int, y: int, zone: str = "cont1", cont: int = 1) -> None:
    """The character moved to a continent cell."""
    env.move(info(num, x, y, zone, cont))


def test_cell_and_distance() -> None:
    """A continent room has a cell; any other room has none."""
    assert grid_cell(room("a", 2, -3)) == (2, -3)
    assert grid_cell({"x": None, "y": None}) is None
    assert grid_cell({"x": 1}) is None
    assert grid_cell({"x": True, "y": 1}) is None
    assert grid_cell(None) is None
    assert manhattan((0, 0), (3, -4)) == 7


def test_nearest_cells_orders_and_limits() -> None:
    """Nearest first, ties by uid; the origin cell, cell-less rooms and the limit are left out."""
    rooms = [
        room("b", 2, 0),
        room("a", 0, 2),
        room("c", 1, 0),
        room("o", 0, 0),
        {"uid": "n", "x": None, "y": None},
        room("far", 9, 9),
    ]
    assert nearest_cells(rooms, (0, 0), 3) == ["c", "a", "b"]
    assert nearest_cells(rooms, (0, 0), 0) == []


def test_next_grid_move() -> None:
    """x comes before y; a refused pair moves on to the other axis; none is left at the end."""
    assert next_grid_move((0, 0), (2, 2), set()) == "e"
    assert next_grid_move((0, 0), (-2, 2), set()) == "w"
    assert next_grid_move((0, 0), (0, 2), set()) == "s"
    assert next_grid_move((0, 0), (0, -2), set()) == "n"
    assert next_grid_move((0, 0), (2, 2), {((0, 0), "e")}) == "s"
    assert next_grid_move((0, 0), (2, 2), {((1, 0), "e")}) == "e"
    assert next_grid_move((0, 0), (2, 0), {((0, 0), "e")}) is None
    assert next_grid_move((2, 2), (2, 2), set()) is None


def test_step_and_opposite_cell() -> None:
    """A move goes one way and its opposite cell is the other."""
    assert step_cell((1, 1), "n") == (1, 0)
    assert step_cell((1, 1), "e") == (2, 1)
    assert opposite_cell((1, 1), "n") == (1, 2)
    assert opposite_cell((1, 1), "w") == (2, 1)


def test_argument_parsing() -> None:
    """-n, --noportals and its abbreviations are found; the first word without a dash is the uid."""
    assert noportals_arg("-n 900")
    assert noportals_arg("900 --noportals")
    assert noportals_arg("--noport 900")
    assert not noportals_arg("900")
    assert not noportals_arg("--other 900")
    assert not noportals_arg("--")
    assert first_positional("-n 900") == "900"
    assert first_positional("") is None
    assert first_positional("-n") is None


def test_walkto_walks_to_the_connecting_room_then_hands_over(grid: Env) -> None:
    """With no path, grid moves reach the stored room and walk.start takes the rest."""
    begin(grid)
    assert grid.fake.mud == [["e"]]
    assert grid.fake.groups[GRID_GROUP] is True
    assert grid.fake.called(f"{MAPPER}:path.get") == [("200", "900")]
    arrive(grid, 101, 1, 0)
    arrive(grid, 102, 2, 0)
    assert grid.fake.mud == [["e"], ["e"], ["e"]]
    assert grid.fake.walk_starts == []
    arrive(grid, 200, 3, 0)
    assert grid.fake.walk_starts == [("900", True, True)]
    assert grid.fake.groups[GRID_GROUP] is False
    assert grid.fake.called(f"{MAPPER}:exit.add") == []
    assert grid.plugin._grid is None


def test_next_starts_the_fallback_too(grid: Env) -> None:
    """next is watched like walkto."""
    begin(grid, "next", "")
    assert grid.fake.mud == [["e"]]


def test_noportals_goes_to_the_search_and_the_core_leg(grid: Env) -> None:
    """-n is kept for the path search and for the hand-over."""
    begin(grid, args="-n 900")
    kwargs = [kw for api, _, kw in grid.fake.calls if api == f"{MAPPER}:path.get"]
    assert kwargs == [{"portals": False, "recalls": False}]
    arrive(grid, 101, 1, 0)
    arrive(grid, 102, 2, 0)
    arrive(grid, 200, 3, 0)
    assert grid.fake.walk_starts == [("900", False, False)]


def test_same_area_target_is_the_only_candidate(grid: Env) -> None:
    """A target with a cell on the same continent is walked to, with no path.get."""
    grid.fake.rooms["300"] = room("300", 0, 2)
    command(grid, "walkto", "300")
    fail(grid, target="300")
    run_next(grid)
    assert grid.fake.mud == [["s"]]
    assert grid.fake.called(f"{MAPPER}:path.get") == []
    arrive(grid, 103, 0, 1)
    arrive(grid, 300, 0, 2)
    assert grid.fake.walk_starts == [("300", True, True)]


def test_candidates_are_capped(grid: Env) -> None:
    """At most GRID_CANDIDATES path.get calls, nearest first; none leading on says so."""
    for i in range(8):
        grid.fake.rooms[f"r{i}"] = room(f"r{i}", 4 + i, 0)
    grid.fake.paths.clear()
    begin(grid)
    asked = grid.fake.called(f"{MAPPER}:path.get")
    assert len(asked) == GRID_CANDIDATES
    assert [a[0] for a in asked] == ["200", "r0", "r1", "r2", "r3"]
    assert grid.fake.mud == []
    assert any("no stored room near here" in line for batch in grid.sent for line in batch)


def test_unexpected_arrival_restarts_toward_the_same_goal(grid: Env) -> None:
    """An arrival off the expected cell sends the next move from there."""
    begin(grid)
    arrive(grid, 110, 0, 1)
    assert grid.fake.mud == [["e"], ["e"]]
    assert grid.plugin._grid is not None
    assert grid.plugin._grid.cell == (0, 1)


def test_restarts_are_capped(grid: Env) -> None:
    """After GRID_MAX_RESTARTS restarts the leg stops with a reason."""
    begin(grid)
    for i in range(GRID_MAX_RESTARTS + 1):
        arrive(grid, 110 + i, 0, 1 + i)
    assert grid.plugin._grid is None
    assert len(grid.fake.mud) == GRID_MAX_RESTARTS + 1
    assert any("too many unexpected arrivals" in line for batch in grid.sent for line in batch)


def test_opposite_cell_stops_the_leg(grid: Env) -> None:
    """Arriving where the move cannot lead means the y or x direction is wrong: stop."""
    begin(grid)
    arrive(grid, 110, -1, 0)
    assert grid.plugin._grid is None
    assert grid.fake.mud == [["e"]]
    assert any("grid direction mismatch" in line for batch in grid.sent for line in batch)
    assert grid.fake.groups[GRID_GROUP] is False


def test_refused_move_tries_the_other_axis(grid: Env) -> None:
    """The refusal line marks the (cell, move) pair, so the other axis is tried."""
    grid.fake.rooms["200"] = room("200", 2, 2)
    begin(grid)
    assert grid.fake.mud == [["e"]]
    grid.plugin._trigger_grid()
    assert grid.fake.mud == [["e"], ["s"]]
    assert grid.plugin._grid is not None
    assert ((0, 0), "e") in grid.plugin._grid.refused


def test_timeout_counts_as_a_refusal(grid: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    """A move with no answer in time is a refusal."""
    monkeypatch.setattr(TIMEOUT, 0)
    grid.fake.rooms["200"] = room("200", 2, 2)
    begin(grid)
    run_next(grid)
    assert grid.fake.mud == [["e"], ["s"]]


def test_a_move_answered_in_time_is_not_timed_out(
    grid: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The timeout of a move that arrived does nothing."""
    monkeypatch.setattr(TIMEOUT, 0)
    begin(grid)
    arrive(grid, 101, 1, 0)
    run_next(grid)
    assert grid.fake.mud == [["e"], ["e"]]


def test_refusal_moves_to_the_next_candidate_then_stops(grid: Env) -> None:
    """When no move toward a candidate is left the next one is tried, then the leg stops."""
    grid.fake.rooms["201"] = room("201", 0, -4)
    grid.fake.paths[("201", "900")] = PATH
    begin(grid)
    assert grid.fake.mud == [["e"]]
    grid.plugin._trigger_grid()
    assert grid.fake.mud == [["e"], ["n"]]
    grid.plugin._trigger_grid()
    assert grid.plugin._grid is None
    assert any("refused" in line for batch in grid.sent for line in batch)
    assert grid.fake.walk_starts == []


def test_refusal_without_a_leg_does_nothing(grid: Env) -> None:
    """The refusal line outside a leg sends nothing."""
    grid.plugin._trigger_grid()
    assert grid.fake.mud == []


def test_off_grid_arrival_hands_over(grid: Env) -> None:
    """A room that is not a continent cell hands the walk to the core from there."""
    begin(grid)
    arrive(grid, 500, 0, 0, cont=0)
    assert grid.fake.walk_starts == [("900", True, True)]
    arrive(grid, 501, 1, 0, zone="other")
    assert len(grid.fake.walk_starts) == 1


def test_other_area_arrival_hands_over(grid: Env) -> None:
    """A cell of another continent is off this grid."""
    begin(grid)
    arrive(grid, 501, 1, 0, zone="other")
    assert grid.fake.walk_starts == [("900", True, True)]


def test_a_walk_with_a_path_is_left_alone(grid: Env) -> None:
    """Once the walk steps, a later no-path from another caller does not start the fallback."""
    command(grid, "walkto")
    grid.fake.record = {}
    grid.plugin._eventcb_walk_step()
    fail(grid)
    assert grid.fake.tasks == []
    command(grid, "walkto")
    grid.plugin._eventcb_walk_done()
    fail(grid)
    assert grid.fake.tasks == []


def test_other_reasons_and_unmarked_walks_do_not_start_it(grid: Env) -> None:
    """Only no path after walkto or next starts the fallback."""
    command(grid, "walkto")
    fail(grid, "blocked exit")
    assert grid.fake.tasks == []
    fail(grid)
    assert grid.fake.tasks == []
    command(grid, "resume")
    fail(grid)
    command(grid, "walkto", plugin_id="plugins.other")
    fail(grid)
    assert grid.fake.tasks == []


def test_no_fallback_from_a_room_without_a_cell(grid: Env) -> None:
    """Standing off the continent, no path stays no path."""
    grid.fake.rooms["100"] = {"uid": "100", "area": "cont1", "x": None, "y": None}
    command(grid, "walkto")
    fail(grid)
    assert grid.fake.tasks == []


def test_goto_hint_from_a_cell_with_no_path(grid: Env) -> None:
    """goto from a continent cell with no path gets a walkto hint."""
    command(grid, "goto")
    goto_fail(grid)
    assert any("walkto 900" in line for batch in grid.sent for line in batch)
    assert grid.fake.mud == []


def test_goto_hint_stays_quiet(grid: Env) -> None:
    """No hint when there is a path, when the room changed, or off the continent."""
    grid.fake.paths[("100", "900")] = PATH
    command(grid, "goto")
    goto_fail(grid, portals=False)
    assert grid.sent == []
    del grid.fake.paths[("100", "900")]
    command(grid, "goto")
    arrive(grid, 101, 1, 0)
    goto_fail(grid, "moved during search")
    assert grid.sent == []
    command(grid, "goto", "-x")
    assert grid.fake.tasks == []
    grid.fake.rooms["101"] = {"uid": "101", "area": "cont1", "x": None, "y": None}
    command(grid, "goto")
    goto_fail(grid)
    assert not [line for batch in grid.sent for line in batch if "walkto 900" in line]


@pytest.mark.parametrize("name", ["walkto", "next", "goto", "resume", "stop"])
def test_a_walk_command_cancels_the_leg(grid: Env, name: str) -> None:
    """A new walk command ends a running leg."""
    begin(grid)
    if name == "stop":
        # the core raises travel_stopped for it, and the MUD's queue is cleared once
        grid.fake.record = {"plugins": {grid.plugin.plugin_id: "grid walk to 900"}}
        grid.plugin._eventcb_travel_stopped()
    else:
        command(grid, name, "")
    assert grid.plugin._grid is None
    assert grid.fake.groups[GRID_GROUP] is False
    arrive(grid, 101, 1, 0)
    assert grid.fake.mud == ([["e"], ["stop"]] if name == "stop" else [["e"]])


def test_a_command_cancels_a_search_not_yet_run(grid: Env) -> None:
    """A walk command before the search runs leaves nothing to start."""
    command(grid, "walkto")
    fail(grid)
    # the core raises travel_stopped for a typed stop, naming the plugin's movement
    grid.fake.record = {"plugins": {grid.plugin.plugin_id: "grid walk to 900"}}
    grid.plugin._eventcb_travel_stopped()
    run_next(grid)
    assert grid.fake.mud == []
    assert grid.plugin._grid is None


def test_disconnect_and_unload_cancel(grid: Env) -> None:
    """A disconnect or an unload ends a running leg."""
    begin(grid)
    grid.plugin._eventcb_disconnect()
    assert not running(grid)
    drop_tasks(grid)
    grid.move(info(100, 0, 0))
    begin(grid)
    assert running(grid)
    grid.plugin._phook_uninitialize()
    assert not running(grid)


def test_the_trigger_is_added_off_and_only_once(grid: Env) -> None:
    """The refusal trigger is added on the first leg, in its own group, and reused."""
    assert ("grid_refused", r"^Alas, you cannot go that way\.$") not in grid.fake.trigger_adds
    begin(grid)
    arrive(grid, 101, 1, 0)
    arrive(grid, 102, 2, 0)
    arrive(grid, 200, 3, 0)
    assert grid.fake.trigger_adds.count(("grid_refused", r"^Alas, you cannot go that way\.$")) == 1
    drop_tasks(grid)
    grid.move(info(100, 0, 0))
    begin(grid)
    assert grid.fake.trigger_adds.count(("grid_refused", r"^Alas, you cannot go that way\.$")) == 1
    assert grid.fake.groups[GRID_GROUP] is True
