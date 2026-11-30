"""Tests for the assumed continent exits of the mapper plugin, on a made-up map."""

import asyncio
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest
from test_mapper_plugin import PLUGIN_ID, Env, make

from aardwolf.mapper.libs import (
    ContinentIndex,
    ContinentRoom,
    ContinentSnapshot,
    assumed_exits,
    build_snapshot,
    continent_room,
    derive_grid,
)

if TYPE_CHECKING:
    from bastproxy.plugins.client.mapper.libs._graph import MapGraph

MAPPER = "plugins.client.mapper"
TIMEOUT = "aardwolf.mapper.plugin._mapper.GRID_MOVE_TIMEOUT"
BASE = 1000
WIDTH = 10


def uid_at(x: int, y: int, base: int = BASE, width: int = WIDTH) -> int:
    """Return the formula uid of a cell."""
    return base + y * width + x


def croom(x: int, y: int, area: str = "c1", base: int = BASE, width: int = WIDTH) -> ContinentRoom:
    """Return a continent room on the formula."""
    return ContinentRoom(uid_at(x, y, base, width), area, x, y)


def stored_room(x: int, y: int, area: str = "c1") -> dict[str, Any]:
    """Return a stored continent room dict."""
    return {"uid": str(uid_at(x, y)), "area": area, "x": x, "y": y}


# derive_grid


def test_derive_grid_width_and_base_from_two_rows() -> None:
    """The first room on another row gives the width; the lowest uid gives the base."""
    grid = derive_grid("c1", [croom(3, 2), croom(2, 1), croom(4, 1)])
    assert grid is not None
    assert (grid.base, grid.width) == (BASE, WIDTH)
    assert (grid.min_x, grid.max_x, grid.min_y, grid.max_y) == (2, 4, 1, 2)


def test_derive_grid_one_row_is_skipped() -> None:
    """One row cannot give the width."""
    assert derive_grid("c1", [croom(2, 1), croom(4, 1)]) is None
    assert derive_grid("c1", []) is None


def test_derive_grid_off_formula_room_is_skipped() -> None:
    """A room that does not fit the derived formula rejects the area."""
    odd = ContinentRoom(uid_at(5, 3) + 1, "c1", 5, 3)
    assert derive_grid("c1", [croom(2, 1), croom(3, 2), odd]) is None


def test_derive_grid_bad_width_is_skipped() -> None:
    """A width that is not a positive whole number rejects the area."""
    assert (
        derive_grid("c1", [ContinentRoom(1000, "c1", 0, 0), ContinentRoom(1005, "c1", 0, 2)])
        is None
    )
    assert (
        derive_grid("c1", [ContinentRoom(1000, "c1", 0, 0), ContinentRoom(999, "c1", 0, 1)]) is None
    )


def test_derive_grid_x_span_must_be_narrower_than_width() -> None:
    """Stored columns as wide as the width would make uids ambiguous."""
    assert (
        derive_grid("c1", [croom(0, 0, width=4), croom(5, 0, width=4), croom(1, 1, width=4)])
        is None
    )


def test_continent_room_needs_numeric_uid_area_and_cell() -> None:
    """Only a room with a numeric uid, an area and whole coordinates is a continent room."""
    assert continent_room(stored_room(2, 1)) == croom(2, 1)
    assert continent_room(None) is None
    assert continent_room({"uid": "abc", "area": "c1", "x": 1, "y": 1}) is None
    assert continent_room({"uid": "-5", "area": "c1", "x": 1, "y": 1}) is None
    assert continent_room({"uid": "5", "area": "c1", "x": None, "y": None}) is None
    assert continent_room({"uid": "5", "area": "c1", "x": True, "y": 1}) is None
    assert continent_room({"uid": "5", "area": "", "x": 1, "y": 1}) is None


# build_snapshot


def test_build_snapshot_skips_overlapping_spans() -> None:
    """Two accepted areas whose uid spans overlap are both skipped."""
    first = [croom(0, 0), croom(1, 1)]
    second = [croom(0, 0, "c2", base=1005), croom(1, 1, "c2", base=1005)]
    snapshot = build_snapshot(first + second, {})
    assert snapshot.grids == ()


def test_build_snapshot_keeps_separate_spans() -> None:
    """Areas whose spans do not overlap are both kept."""
    first = [croom(0, 0), croom(1, 1)]
    second = [croom(0, 0, "c2", base=5000), croom(1, 1, "c2", base=5000)]
    snapshot = build_snapshot(first + second, {})
    assert {g.area for g in snapshot.grids} == {"c1", "c2"}


def test_build_snapshot_ignores_odd_rooms_through_the_index() -> None:
    """Rooms that are not continent rooms never reach the index, so they change nothing."""
    rooms = [stored_room(2, 1), stored_room(3, 2), {"uid": "x9", "area": "c1", "x": 1, "y": 1}]
    rooms.append({"uid": "77", "area": "town", "x": None, "y": None})
    index = ContinentIndex()
    for found in (continent_room(r) for r in rooms):
        if found is not None:
            index.set_room(found, {})
    assert [g.area for g in index.snapshot().grids] == ["c1"]
    assert set(index.snapshot().stored or {}) == {str(uid_at(2, 1)), str(uid_at(3, 2))}


# assumed_exits


def box_snapshot(exits: dict[str, dict[str, str]] | None = None) -> ContinentSnapshot:
    """Return a snapshot of a 3 x 3 box with stored corners (2,1) and (4,3)."""
    return build_snapshot([croom(2, 1), croom(4, 3)], exits or {})


def test_assumed_exits_interior_cell_gives_four_with_formula_uids() -> None:
    """An unstored interior cell offers n, s, e and w to the formula uids."""
    got = assumed_exits(box_snapshot(), str(uid_at(3, 2)))
    assert got == [
        {"dir": "e", "touid": str(uid_at(4, 2))},
        {"dir": "n", "touid": str(uid_at(3, 1))},
        {"dir": "s", "touid": str(uid_at(3, 3))},
        {"dir": "w", "touid": str(uid_at(2, 2))},
    ]


def test_assumed_exits_edge_cell_has_no_out_of_bounds_exit() -> None:
    """The box edge offers no exit that would leave the box."""
    got = assumed_exits(box_snapshot(), str(uid_at(3, 1)))
    assert {e["dir"] for e in got} == {"e", "s", "w"}


def test_assumed_exits_outside_or_non_numeric_uid_gives_nothing() -> None:
    """A uid outside every box, or not a number, has no assumed exit."""
    snapshot = box_snapshot()
    assert assumed_exits(snapshot, str(uid_at(9, 9))) == []
    assert assumed_exits(snapshot, str(uid_at(1, 2))) == []
    assert assumed_exits(snapshot, "abc") == []
    assert assumed_exits(snapshot, "-1") == []
    assert assumed_exits(snapshot, "**") == []


def test_assumed_exits_stored_room_gives_only_unexplored_directions() -> None:
    """A stored room never gets a duplicate of a stored exit."""
    corner = str(uid_at(2, 1))
    snapshot = box_snapshot({corner: {"e": str(uid_at(3, 1)), "s": "-1"}})
    assert assumed_exits(snapshot, corner) == [{"dir": "s", "touid": str(uid_at(2, 2))}]
    assert assumed_exits(box_snapshot(), corner) == []


def test_assumed_exits_leaves_out_impassable_cells() -> None:
    """A stored room with exits but none toward an in-box cell marks that cell impassable."""
    corner = str(uid_at(2, 1))
    snapshot = box_snapshot({corner: {"e": "-1"}})
    assert str(uid_at(2, 2)) in snapshot.impassable
    assert [e["touid"] for e in assumed_exits(snapshot, str(uid_at(3, 2)))] == [
        str(uid_at(4, 2)),
        str(uid_at(3, 1)),
        str(uid_at(3, 3)),
    ]
    assert str(uid_at(3, 1)) not in snapshot.impassable


def test_snapshot_is_isolated_from_index_changes() -> None:
    """A snapshot already handed out does not change when the index does."""
    index = ContinentIndex()
    index.set_room(croom(2, 1), {})
    index.set_room(croom(4, 3), {})
    before = index.snapshot()
    index.set_room(croom(8, 3), {})
    assert index.snapshot() is not before
    assert before.grids[0].max_x == 4
    assert index.snapshot().grids[0].max_x == 8
    assert index.snapshot() is index.snapshot()
    index.discard(str(uid_at(8, 3)))
    assert index.snapshot().grids[0].max_x == 4


# end to end with the real core search


class World:
    """A made-up map as a plugin Env plus the same map as a core graph."""

    def __init__(self, env: Env) -> None:
        self.env = env

    def add(self, x: int, y: int, exits: dict[str, str]) -> str:
        """Store a continent room with exits (direction to touid)."""
        room = stored_room(x, y)
        uid = room["uid"]
        self.env.fake.rooms[uid] = room
        self.env.fake.exits[uid] = [{"dir": d, "touid": t} for d, t in exits.items()]
        return str(uid)

    def town(self, uid: str) -> None:
        """Store a town room."""
        self.env.fake.rooms[uid] = {"uid": uid, "area": "town", "x": None, "y": None}

    def graph(self) -> "MapGraph":
        """Return the core graph of the stored rooms and exits."""
        from bastproxy.plugins.client.mapper.libs._graph import Exit, MapGraph

        graph = MapGraph()
        for uid in self.env.fake.rooms:
            graph.set_room(uid)
        for uid, exits in self.env.fake.exits.items():
            for item in exits:
                graph.set_exit(Exit(uid, item["dir"], item["touid"]))
        return graph

    def provider(self) -> Callable[[str], Any] | None:
        """Ask the registered factory for a provider."""
        result: Callable[[str], Any] | None = self.env.fake.extra[PLUGIN_ID](
            {"start": "s", "target": "t"}
        )
        return result

    def steps(
        self, start: str, target: str, *, assumed: bool = True
    ) -> list[dict[str, Any]] | None:
        """Return the steps of a search, as goto, walkto, next and path.get run it."""
        from bastproxy.plugins.client.mapper.libs._graph import AssumedExits, find_path

        provider = self.provider() if assumed else None
        result = find_path(
            self.graph(),
            start,
            target,
            max_depth=50,
            allowed=lambda _exit: True,
            assumed=AssumedExits(provider) if provider is not None else None,
        )
        return None if result is None else [s.to_dict() for s in result.steps]


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[World]:
    """A loaded plugin with an empty map."""
    made = make(monkeypatch, tmp_path, {})
    yield World(made)
    for task in made.fake.tasks:
        task.close()


def straight(world: World) -> tuple[str, str]:
    """Store a row: start, connecting room with an exit into the town, and the town room."""
    start = world.add(2, 1, {"e": str(uid_at(3, 1))})
    world.add(3, 1, {"w": start, "e": "-1"})
    gate = world.add(5, 1, {"enter": "900"})
    world.add(5, 2, {"w": "-1"})
    world.town("900")
    return start, gate


def test_path_through_unvisited_cells_to_a_town_room(world: World) -> None:
    """The search crosses the unstored cells to the connecting room and into the town."""
    start, gate = straight(world)
    steps = world.steps(start, "900")
    assert steps is not None
    assert [s["dir"] for s in steps] == ["e", "e", "e", "enter"]
    assert [s["touid"] for s in steps] == [str(uid_at(3, 1)), str(uid_at(4, 1)), gate, "900"]
    assert [bool(s.get("assumed")) for s in steps] == [False, True, True, False]


def test_no_path_without_the_factory(world: World) -> None:
    """Without the assumed exits the unstored cells cannot be crossed."""
    start, _ = straight(world)
    assert world.steps(start, "900", assumed=False) is None


def test_path_detours_around_an_impassable_cell(world: World) -> None:
    """A cell next to a stored room that has no exit toward it is not entered."""
    start = world.add(2, 1, {"s": "-1", "e": "-1"})
    world.add(3, 1, {"n": "-1"})
    world.add(2, 3, {"e": "-1", "n": "-1"})
    world.add(4, 1, {"enter": "900"})
    world.town("900")
    steps = world.steps(start, "900")
    assert steps is not None
    assert [s["dir"] for s in steps] == ["s", "s", "e", "e", "n", "n", "enter"]
    assert str(uid_at(3, 2)) not in [s["touid"] for s in steps]


def test_provider_is_none_without_continent_rooms(world: World) -> None:
    """No accepted grid, no provider."""
    world.town("900")
    assert world.provider() is None


def test_provider_stores_nothing(world: World) -> None:
    """The assumed exits are never written to the map."""
    start, _ = straight(world)
    assert world.steps(start, "900") is not None
    fake = world.env.fake
    assert fake.called(f"{MAPPER}:room.add") == []
    assert fake.called(f"{MAPPER}:exit.add") == []


# plugin


def test_factory_registered_on_load_and_removed_on_unload(world: World) -> None:
    """The plugin registers its factory under its own id and takes it back on unload."""
    assert PLUGIN_ID in world.env.fake.extra
    world.env.plugin._phook_uninitialize()
    assert PLUGIN_ID not in world.env.fake.extra


def test_room_changed_adds_a_room_once_loaded(world: World) -> None:
    """A changed room is read into the index, and the next search sees it."""
    world.add(2, 1, {"e": "-1"})
    world.add(3, 2, {"n": "-1"})
    provider = world.provider()
    assert provider is not None
    assert provider(str(uid_at(5, 1))) == []
    fresh = world.add(4, 1, {"w": "-1"})
    world.env.fake.record = {"uid": fresh, "new": True}
    world.env.plugin._eventcb_room_changed()
    again = world.provider()
    assert again is not None
    assert {e["touid"] for e in again(str(uid_at(3, 1)))} >= {fresh}
    # the provider handed out earlier still reads its own snapshot
    assert provider(fresh) == []


def test_room_changed_before_first_search_does_not_read_the_map(world: World) -> None:
    """The index is read lazily, so an event before the first search does no api call."""
    world.add(2, 1, {})
    world.env.fake.record = {"uid": str(uid_at(2, 1)), "new": True}
    world.env.plugin._eventcb_room_changed()
    assert world.env.fake.called(f"{MAPPER}:room.get") == []


def test_map_changed_rebuilds_the_index(world: World) -> None:
    """After a batch write the next search reads the whole map again."""
    world.add(2, 1, {"e": "-1"})
    world.add(3, 2, {"n": "-1"})
    assert world.provider() is not None
    world.add(4, 3, {})
    world.env.plugin._eventcb_map_changed()
    provider = world.provider()
    assert provider is not None
    assert provider(str(uid_at(4, 2))) != []


def test_index_is_read_once_per_load(world: World) -> None:
    """Two searches read room.list once."""
    world.add(2, 1, {})
    world.add(3, 2, {})
    world.provider()
    world.provider()
    assert len(world.env.fake.called(f"{MAPPER}:room.list")) == 1


# refusal of an assumed step


def walking(world: World, assumed: bool) -> dict[str, Any]:
    """Put the core walk on one step, assumed or not, and return the step."""
    step = {"dir": "e", "fromuid": "1", "touid": "2", "assumed": True} if assumed else {"dir": "e"}
    world.env.fake.walk_state = {"state": "walking", "steps": [step], "index": 0}
    return step


def step_event(world: World, step: dict[str, Any]) -> None:
    """The core sent a step."""
    world.env.fake.record = {"index": 0, "step": step, "commands": ["e"]}
    world.env.plugin._eventcb_walk_step()


def test_refusal_trigger_is_added_on_first_walk_step(world: World) -> None:
    """The trigger is absent after load and added once, on the first step of a walk."""
    assert "walk_refused" not in dict(world.env.fake.trigger_adds)
    step_event(world, walking(world, False))
    step_event(world, walking(world, False))
    names = [name for name, _ in world.env.fake.trigger_adds]
    assert names.count("walk_refused") == 1


def test_refusal_blocks_an_assumed_step_only(world: World) -> None:
    """The refusal line blocks an assumed step and leaves a stored step alone."""
    step_event(world, walking(world, False))
    world.env.fake.trigger_regs["walk_refused"]()
    assert world.env.fake.refusals == []
    step_event(world, walking(world, True))
    world.env.fake.trigger_regs["walk_refused"]()
    assert world.env.fake.refusals == [("blocked", "")]


def run_timeout(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    """Run the queued timeout tasks with no wait."""
    monkeypatch.setattr(TIMEOUT, 0)
    while world.env.fake.tasks:
        asyncio.run(world.env.fake.tasks.pop(0))


def test_timeout_reports_an_unanswered_assumed_step_blocked(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An assumed step with no arrival in time is reported blocked."""
    step_event(world, walking(world, True))
    assert len(world.env.fake.tasks) == 1
    run_timeout(world, monkeypatch)
    assert world.env.fake.refusals == [("blocked", "")]


def test_no_timeout_for_a_stored_step(world: World) -> None:
    """A stored step starts no timeout."""
    step_event(world, walking(world, False))
    assert world.env.fake.tasks == []


@pytest.mark.parametrize("ending", ["next_step", "done", "failed", "cancel"])
def test_arrival_or_end_cancels_the_timeout(
    world: World, monkeypatch: pytest.MonkeyPatch, ending: str
) -> None:
    """The next step, the end of the walk, a failure or a cancel stop the pending timeout."""
    step_event(world, walking(world, True))
    plugin = world.env.plugin
    if ending == "next_step":
        step_event(world, walking(world, False))
    elif ending == "done":
        plugin._eventcb_walk_done()
    elif ending == "failed":
        world.env.fake.record = {"target": "t", "reason": "stopped"}
        plugin._eventcb_walk_failed()
    else:
        plugin._cancel_walk()
    run_timeout(world, monkeypatch)
    assert world.env.fake.refusals == []
