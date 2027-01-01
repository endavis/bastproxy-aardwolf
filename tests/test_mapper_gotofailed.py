"""A goto with no path walks the area's speedwalk or hints at walkto, from any source (#480).

Through the real core mapper, on a made-up map: room 800 has only a speedwalk, and room 900
has no path from the continent.
"""

import asyncio
from collections.abc import Iterator
from pathlib import Path

import pytest
from mapper_core import CORE_ID, PORTAL, CoreWorld, _info, core_world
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


# resume after a speedwalk fallback goes for the room asked for (#482)

ASKERS = ("typed goto", "web goto", "goto.start", "walkto", "speedwalk.goto")
PHASES = ("recall search", "recall leg", "route", "hand-over search", "hand-over")
ROUTE_PHASES = ("recall leg", "route")
WALKING_LINE = "Mapper: walking the speedwalk of Kimr's Farm"
RECALL_LINE = "Mapper: going to the Aylor recall room for the speedwalk of Kimr's Farm"


def search_one(world: CoreWorld) -> None:
    """Run only the oldest path search of the core mapper."""
    index = next((i for i, t in enumerate(world.tasks) if t[0].startswith(CORE_ID)), None)
    assert index is not None
    asyncio.run(world.tasks.pop(index)[1])


def ask_for(world: CoreWorld, source: str, *, search: bool = True) -> None:
    """Ask for room 800, up to the start of its speedwalk."""
    if source == "typed goto":
        world.type_line("goto 800")
    elif source == "web goto":
        world.web("goto", uid="800")
    elif source == "goto.start":
        assert world.core._api_goto_start("800")
    elif source == "walkto":
        world.type_line("walkto 800")
    else:
        assert world.plugin._api_speedwalk_goto("800")
    if search:
        world.search()
    elif source != "speedwalk.goto":
        search_one(world)
    assert world.plugin._speedwalk is not None


def reach(world: CoreWorld, source: str, phase: str) -> None:
    """Ask for room 800 and go as far as the phase."""
    if phase.startswith("hand-over"):
        world.add_room("801", "kimr")
        world.core._api_exit_add("801", "n", "800")
    if phase not in ("recall search", "recall leg"):
        world.move(AYLOR_RECALL_UID)
    ask_for(world, source, search=phase != "recall search")
    if phase.startswith("hand-over"):
        arrive_in_kimr(world)
        if phase == "hand-over":
            world.search()


def stop_and_answer(world: CoreWorld) -> None:
    """Type stop, let the game answer it, and forget what was said and sent."""
    stop(world)
    if world.plugin._stop_flight is not None:
        answer(world)
    world.search()
    assert world.plugin._speedwalk is None
    world.client.clear()
    world.mud.clear()


def resume(world: CoreWorld) -> None:
    """Type resume and let what it starts finish its search."""
    world.type_line("resume")
    world.search()
    if world.plugin._stop_flight is not None:
        answer(world)


def check_resumed(world: CoreWorld, here: str) -> None:
    """Room 800 was asked for: by a path from its area, else by a new speedwalk."""
    assert "finding a path to 800" in world.client
    if here == "801":
        assert "going to 800: n" in world.client
        assert "n" in world.mud
    else:
        assert plugin_lines(world) == [SPEEDWALK_LINE]
        assert world.plugin._speedwalk is not None


def where(world: CoreWorld) -> list[str]:
    """Return what a bare where says."""
    world.fake.args = {"uid": None}
    return list(world.core._command_where().message)


@pytest.mark.parametrize("phase", PHASES)
@pytest.mark.parametrize("source", ASKERS)
def test_resume_after_a_stop_goes_for_the_room(world: CoreWorld, source: str, phase: str) -> None:
    """In every phase and from every source."""
    reach(world, source, phase)
    stop_and_answer(world)
    assert any("800" in line for line in where(world))
    resume(world)
    check_resumed(world, "801" if phase.startswith("hand-over") else "")


def end_itself(world: CoreWorld, monkeypatch: pytest.MonkeyPatch, how: str) -> None:
    """Let the speedwalk to room 800 stop by itself."""
    if how == "recall fails":
        world.move("900")
        ask(world, "typed goto", "800")
    else:
        reach(world, "typed goto", "recall leg" if how == "recall timeout" else "route")
        if how == "refused step":
            world.plugin._speedwalk_line("Alas, you cannot go that way.")
        else:
            world.run("speedwalk", monkeypatch)
    assert world.plugin._speedwalk is None


@pytest.mark.parametrize("how", ["recall fails", "recall timeout", "refused step", "step timeout"])
def test_resume_after_a_speedwalk_ended_itself(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, how: str
) -> None:
    """Resume asks for the room again, and where names it."""
    end_itself(world, monkeypatch, how)
    assert any("800" in line for line in where(world))
    world.client.clear()
    resume(world)
    assert "finding a path to 800" in world.client
    assert SPEEDWALK_LINE in plugin_lines(world)


@pytest.mark.parametrize("phase", ROUTE_PHASES)
@pytest.mark.parametrize("source", ["typed goto", "walkto"])
def test_resume_keeps_the_options(world: CoreWorld, source: str, phase: str) -> None:
    """A room asked for with -n is searched again without portals and recalls."""
    if phase == "route":
        world.move(AYLOR_RECALL_UID)
    world.type_line("goto 800 -n" if source == "typed goto" else "walkto 800 -n")
    world.search()
    assert world.plugin._speedwalk is not None
    stop_and_answer(world)
    world.core._api_exit_add("*", portal_marker(PORTAL), "800")
    resume(world)
    assert "no path to 800" in world.client
    assert not any(line.startswith("going to 800") for line in world.client)


@pytest.mark.parametrize("phase", ["hand-over search", "hand-over"])
def test_resume_keeps_the_options_after_the_hand_over(world: CoreWorld, phase: str) -> None:
    """The goto from the area to the room does not forget a -n."""
    world.add_room("801", "kimr")
    world.core._api_exit_add("801", "n", "800")
    world.move(AYLOR_RECALL_UID)
    world.type_line("goto 800 -n")
    world.search()
    arrive_in_kimr(world)
    if phase == "hand-over":
        world.search()
    stop_and_answer(world)
    world.core._api_exit_remove("801", "n")
    world.core._api_exit_add("*", portal_marker(PORTAL), "800")
    resume(world)
    assert "finding a path to 800" in world.client
    assert "no path to 800" in world.client


@pytest.mark.parametrize("path", [True, False])
def test_resume_in_the_area_of_the_room(world: CoreWorld, path: bool) -> None:
    """A stored path is sent; with none there is one line and no second speedwalk."""
    reach(world, "typed goto", "route")
    stop_and_answer(world)
    world.add_room("801", "kimr")
    if path:
        world.core._api_exit_add("801", "n", "800")
    world.move("801")
    resume(world)
    if path:
        check_resumed(world, "801")
    else:
        assert world.client.count("no path to 800") == 1
        assert plugin_lines(world) == []
    assert world.plugin._speedwalk is None


@pytest.mark.parametrize("phase", ["recall search", "recall leg", "route"])
def test_resume_while_the_speedwalk_is_under_way(world: CoreWorld, phase: str) -> None:
    """One stop when something was sent, nothing before its reply, then one new fallback."""
    reach(world, "typed goto", phase)
    sent = phase != "recall search"
    world.client.clear()
    world.mud.clear()
    world.type_line("resume")
    assert "speedwalk of Kimr's Farm stopped" in world.client
    assert "finding a path to 800" in world.client
    assert world.mud == (["stop"] if sent else [])
    world.search()
    if sent:
        assert world.mud == ["stop"]
        assert plugin_lines(world) == []
        answer(world)
    assert world.mud.count("stop") == int(sent)
    assert plugin_lines(world) == [SPEEDWALK_LINE]
    assert world.plugin._speedwalk is not None
    assert world.plugin._speedwalk.handoff == "800"
    assert world.client.count(WALKING_LINE if phase == "route" else RECALL_LINE) == 1
    # the room asked for is still named, so a second stop and resume go for it again
    stop_and_answer(world)
    resume(world)
    assert "finding a path to 800" in world.client


def sitting(world: CoreWorld) -> None:
    """The game says the character is sitting."""
    world.records.append({"trigger_name": "notready_sitting"})
    world.fake.trigger_regs["notready_sitting"]()
    world.records.pop()


def test_the_automatic_resume_starts_the_speedwalk_again(world: CoreWorld) -> None:
    """One stop, then stand, then the recall leg again; the route starts on arrival."""
    reach(world, "typed goto", "recall leg")
    world.mud.clear()
    sitting(world)
    assert world.mud == ["stop"]
    world.client.clear()
    reply(world)
    assert world.mud == ["stop", "stand"]
    world.search()
    assert world.mud.count("stop") == 1
    assert plugin_lines(world) == [SPEEDWALK_LINE]
    assert RECALL_LINE in world.client
    world.move(AYLOR_RECALL_UID)
    assert world.mud[-1] == "s"


def test_the_automatic_resume_happens_once(world: CoreWorld) -> None:
    """A second sitting line in the new recall leg only reports."""
    reach(world, "typed goto", "recall leg")
    sitting(world)
    answer(world)
    world.client.clear()
    world.mud.clear()
    sitting(world)
    assert any("not resuming twice" in line for line in world.client)
    answer(world)
    assert world.mud == ["stop"]


def test_resume_for_a_speedwalk_that_waited_for_a_goto(world: CoreWorld) -> None:
    """Stopped while it waits for the stop, its room is the one resumed."""
    world.type_line("goto 3")
    world.search()
    assert world.plugin._api_speedwalk_goto("800")
    assert world.plugin._speedwalk is not None
    assert world.plugin._speedwalk.state == "stopping"
    stop_and_answer(world)
    resume(world)
    check_resumed(world, "")


def test_a_speedwalk_that_waited_goes_on(world: CoreWorld) -> None:
    """After the reply it goes to the recall room, then walks the route."""
    world.type_line("goto 3")
    world.search()
    assert world.plugin._api_speedwalk_goto("800")
    answer(world)
    assert world.plugin._speedwalk is not None
    assert world.plugin._speedwalk.state == "recall"
    world.move(AYLOR_RECALL_UID)
    assert world.mud[-1] == "s"


def test_an_older_stopped_walk_waits_for_the_room(world: CoreWorld) -> None:
    """It wins only once the room asked for was reached."""
    world.move(AYLOR_RECALL_UID)
    world.type_line("walkto 3")
    world.search()
    stop_and_answer(world)
    ask_for(world, "typed goto")
    stop_and_answer(world)
    resume(world)
    check_resumed(world, "")
    stop_and_answer(world)
    world.move("800")
    world.move("1")
    world.client.clear()
    resume(world)
    assert "finding a path to 3" in world.client


@pytest.mark.parametrize("source", ["goto", "walkto"])
def test_a_newer_goto_or_walk_replaces_the_room(world: CoreWorld, source: str) -> None:
    """Resume goes for the newer one."""
    reach(world, "typed goto", "route")
    stop_and_answer(world)
    world.type_line(f"{source} 3")
    world.search()
    stop_and_answer(world)
    resume(world)
    assert "finding a path to 3" in world.client
    assert "finding a path to 800" not in world.client


def test_a_disconnect_forgets_the_room(world: CoreWorld) -> None:
    """There is nothing to resume afterwards."""
    reach(world, "typed goto", "route")
    world.disconnect()
    world.move("1")
    world.client.clear()
    resume(world)
    assert "there is nothing to resume" in world.client


@pytest.mark.parametrize("phase", ROUTE_PHASES)
def test_a_speedwalk_by_name_names_no_room(world: CoreWorld, phase: str) -> None:
    """On the recall leg resume goes to the recall room; on the route there is nothing."""
    if phase == "route":
        world.move(AYLOR_RECALL_UID)
    assert world.plugin._api_speedwalk_run("kimr")
    world.search()
    stop_and_answer(world)
    resume(world)
    if phase == "route":
        assert "there is nothing to resume" in world.client
    else:
        assert f"finding a path to {AYLOR_RECALL_UID}" in world.client
    assert world.plugin._speedwalk is None
