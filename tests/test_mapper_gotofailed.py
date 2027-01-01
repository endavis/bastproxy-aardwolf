"""A goto with no path walks the area's speedwalk or hints at walkto, from any source (#480).

Through the real core mapper, on a made-up map: room 800 has only a speedwalk, and room 900
has no path from the continent.
"""

from collections.abc import Iterator
from pathlib import Path

import pytest
from mapper_core import PORTAL, CoreWorld, _info, core_world
from test_mapper_stop import reply, stop
from test_mapper_stopfirst import answer, ask, state

from aardwolf.mapper.libs import (
    AYLOR_RECALL_UID,
    EVENT_MOVE_ROOM,
    SPEEDWALKS_ENTRIES,
    STATE_RUNNING,
    portal_marker,
)

STATE_ACTIVE = 3
SOURCES = ("typed goto", "web goto", "goto.start", "resume")
# (the room asked for, the room the character stands in, the line the plugin adds)
SPEEDWALK_LINE = "Mapper: no stored path to 800; trying the speedwalk of Kimr's Farm"
HINT_LINE = "Mapper: no stored path to 900; walkto 900 tries grid moves from here"
CASES = (("800", "1", SPEEDWALK_LINE), ("900", "100", HINT_LINE))


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[CoreWorld]:
    """A character in room 1 with both mapper plugins."""
    with core_world(monkeypatch, tmp_path) as made:
        yield made


def plugin_lines(world: CoreWorld) -> list[str]:
    """Return the hint and fallback lines the client got."""
    return [line for line in world.client if line.startswith("Mapper: no stored path")]


def stopped_search(world: CoreWorld, target: str) -> None:
    """Leave a goto that resume continues, by stopping it during its search."""
    world.type_line(f"goto {target}")
    stop(world)
    world.search()
    world.client.clear()


def check_once(world: CoreWorld, target: str, line: str) -> None:
    """The plugin's line came once, after the core's."""
    assert plugin_lines(world) == [line]
    assert world.client.index(f"no path to {target}") < world.client.index(line)
    assert (world.plugin._speedwalk is not None) is (target == "800")


def arrive_in_kimr(world: CoreWorld) -> None:
    """The game reports a new room of the area kimr."""
    world.raise_event(EVENT_MOVE_ROOM, {"to": _info("801", "kimr")})


# the fallback and the hint


@pytest.mark.parametrize(("target", "room", "line"), CASES)
@pytest.mark.parametrize("source", SOURCES)
def test_no_path_from_any_source(
    world: CoreWorld, source: str, target: str, room: str, line: str
) -> None:
    """The speedwalk starts, or the hint comes, once."""
    world.move(room)
    if source == "resume":
        stopped_search(world, target)
    ask(world, source, target)
    world.search()
    check_once(world, target, line)


@pytest.mark.parametrize(("target", "room", "line"), CASES)
@pytest.mark.parametrize("source", SOURCES)
def test_a_held_goto_is_judged_from_the_room_after_the_stop(
    world: CoreWorld, source: str, target: str, room: str, line: str
) -> None:
    """Nothing comes before the reply to the stop."""
    if source == "resume":
        stopped_search(world, target)
    state(world, STATE_RUNNING)
    ask(world, source, target)
    assert plugin_lines(world) == []
    assert world.mud == ["stop"]
    world.move(room)
    answer(world)
    world.search()
    check_once(world, target, line)


def held(world: CoreWorld) -> None:
    """Ask for a goto that waits behind a run."""
    state(world, STATE_RUNNING)
    ask(world, "typed goto", "800")


@pytest.mark.parametrize(
    "reason", ["search failed", "moved during search", "current room unknown", "hold ended"]
)
def test_another_reason_starts_nothing(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, reason: str
) -> None:
    """Only a goto with no path gets the fallback."""
    from bastproxy.plugins.client.mapper.plugin import _mapper as core_module

    failed: list[str] = []
    real = world.plugin._eventcb_goto_failed

    def spy() -> None:
        failed.append(str(world.plugin._record()["reason"]))
        real()

    world.handlers["ev_plugins.client.mapper_goto_failed"] = [(50, spy)]
    if reason == "search failed":
        monkeypatch.setattr(core_module, "find_path", lambda *_a, **_k: 1 / 0)
        ask(world, "typed goto", "800")
    elif reason == "moved during search":
        world.type_line("goto 800")
        world.move("2")
        world.search()
    elif reason == "current room unknown":
        held(world)
        world.core.current_room = None
        answer(world)
    else:
        held(world)
        world.core._api_travel_hold_unregister(world.plugin.plugin_id)
    assert failed == [reason]
    assert plugin_lines(world) == []
    assert world.plugin._speedwalk is None


@pytest.mark.parametrize("how", ["stopped", "replaced"])
def test_a_goto_dropped_during_its_search_starts_nothing(world: CoreWorld, how: str) -> None:
    """A stopped or replaced goto raises no event."""
    world.type_line("goto 800")
    if how == "stopped":
        stop(world)
    else:
        world.type_line("goto 3")
    world.search()
    assert plugin_lines(world) == []
    assert world.plugin._speedwalk is None


@pytest.mark.parametrize("portal", [True, False])
def test_goto_without_portals(world: CoreWorld, portal: bool) -> None:
    """A path through a portal wins; with none at all the speedwalk starts."""
    if portal:
        world.core._api_exit_add("*", portal_marker(PORTAL), "800")
    world.type_line("goto 800 -n")
    world.search()
    assert "no path to 800" in world.client
    assert (world.plugin._speedwalk is None) is portal
    assert plugin_lines(world) == ([] if portal else [SPEEDWALK_LINE])


# the plugin's own gotos


def hand_over(world: CoreWorld, stored_area: str | None = None) -> None:
    """Walk the speedwalk into the area, up to the goto of the hand-over."""
    if stored_area:
        world.add_room("801", stored_area)
    world.move(AYLOR_RECALL_UID)
    ask(world, "typed goto", "800")
    assert world.plugin._speedwalk is not None
    world.client.clear()
    arrive_in_kimr(world)


@pytest.mark.parametrize("stored_area", [None, "aylor"])
def test_a_failed_hand_over_starts_no_second_fallback(
    world: CoreWorld, stored_area: str | None
) -> None:
    """The core's line is the message, also when the arrival room is stored elsewhere."""
    hand_over(world, stored_area)
    world.search()
    assert "no path to 800" in world.client
    assert plugin_lines(world) == []
    assert world.plugin._speedwalk is None


@pytest.mark.parametrize("source", ["typed goto", "web goto", "goto.start"])
def test_a_users_goto_during_the_hand_over_is_not_the_plugins(
    world: CoreWorld, source: str
) -> None:
    """The same room asked for again gets the fallback."""
    hand_over(world, "aylor")
    ask(world, source, "800")
    assert plugin_lines(world) == [SPEEDWALK_LINE]


def test_a_failed_recall_leg_ends_the_speedwalk(world: CoreWorld) -> None:
    """No wait for the timeout: the speedwalk is gone with one line."""
    world.move("900")
    ask(world, "typed goto", "800")
    assert world.plugin._speedwalk is None
    assert world.core.travels == {}
    assert [line for line in world.client if "speedwalk of Kimr's Farm stopped" in line] == [
        "Mapper: the speedwalk of Kimr's Farm stopped: "
        "the goto to the Aylor recall room failed: no path"
    ]


def test_arriving_during_the_recall_search_keeps_the_route(world: CoreWorld) -> None:
    """The recall goto fails with a move, but the route is already being walked."""
    assert world.plugin._api_speedwalk_run("kimr")
    world.move(AYLOR_RECALL_UID)
    world.search()
    assert any("you moved during the search" in line for line in world.client)
    assert world.plugin._speedwalk is not None
    assert world.plugin._speedwalk.state == "walking"


# other movements


def test_a_web_goto_with_no_path_cancels_a_grid_search(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The search not yet run sends nothing."""
    world.move("100")
    world.type_line("walkto 900")
    world.search()
    assert world.plugin._grid_target == "900"
    ask(world, "web goto", "900")
    assert world.plugin._grid_target is None
    world.run("grid", monkeypatch)
    assert world.mud == []


def test_a_web_goto_with_no_path_cancels_a_speedwalk_going_to_recall(world: CoreWorld) -> None:
    """The speedwalk does not wait out its timeout."""
    assert world.plugin._api_speedwalk_run("kimr")
    ask(world, "web goto", "900")
    assert world.plugin._speedwalk is None
    assert world.core.travels == {}


def test_no_stored_speedwalks_queues_one_read(world: CoreWorld) -> None:
    """The client is told once and no goto is repeated."""
    del world.plugin.speedwalks[SPEEDWALKS_ENTRIES]
    ask(world, "web goto", "800")
    assert len([line for line in world.client if "no speedwalks stored" in line]) == 1
    assert world.client.count("no path to 800") == 1
    assert world.core._goto_pending is None


# a run typed to the game


@pytest.mark.parametrize("source", ["typed", "web"])
def test_stop_ends_a_run_typed_to_the_game(world: CoreWorld, source: str) -> None:
    """One stop goes to the game, and none once its run is over."""
    state(world, STATE_RUNNING)
    stop(world, source)
    assert world.mud == ["stop"]
    if source == "typed":
        assert "run stopped" in world.client
    stop(world, source)
    assert world.mud == ["stop"]
    reply(world)
    state(world, STATE_ACTIVE)
    world.client.clear()
    stop(world, source)
    assert world.mud == ["stop"]
    if source == "typed":
        assert "there is nothing to stop" in world.client
