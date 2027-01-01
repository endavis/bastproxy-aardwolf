"""A new goto, walk, cexit or speedwalk stops the run under way first (#474).

Through the real core mapper, on a made-up map.
"""

from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any
from unittest.mock import MagicMock

import pytest
from mapper_core import CoreWorld, core_world
from test_mapper_plugin import PLUGIN_ID
from test_mapper_stop import goto_ends, grid_leg, reply, start, stop

from aardwolf.mapper.libs import (
    AYLOR_RECALL_UID,
    EVENT_GMCP_STATUS,
    EVENT_TO_MUD_READ,
    GMCP_STATE,
    STATE_RUNNING,
    pending_rows,
)

if TYPE_CHECKING:
    from bastproxy.plugins.core.commands import CommandResult

STATE_ACTIVE = 3
# (source, the movement under way)
GOTOS = ("typed goto", "web goto", "goto.start")
WALKS = ("walkto", "web walkto", "walk.start", "next")
SOURCES = ("typed", "web")


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[CoreWorld]:
    """A character in room 1 with both mapper plugins."""
    with core_world(monkeypatch, tmp_path) as made:
        whole_commands(monkeypatch, made)
        yield made


def whole_commands(monkeypatch: pytest.MonkeyPatch, world: CoreWorld) -> None:
    """Record each command of the core mapper whole; it sends them one string at a time."""
    from bastproxy.plugins.client.mapper.plugin import _mapper as core_module

    def to_mud(data: str | list[str]) -> MagicMock:
        world.mud.extend([data] if isinstance(data, str) else data)
        return MagicMock()

    monkeypatch.setattr(core_module, "SendDataDirectlyToMud", to_mud)


def ask(world: CoreWorld, source: str, target: str) -> None:
    """Ask for a new goto or walk and let its search run, if it has started."""
    if source == "typed goto":
        world.type_line(f"goto {target}")
    elif source == "web goto":
        world.web("goto", uid=target)
    elif source == "goto.start":
        assert world.core._api_goto_start(target)
    elif source == "walkto":
        world.type_line(f"walkto {target}")
    elif source == "web walkto":
        world.web("walkto", uid=target)
    elif source == "walk.start":
        assert world.core._api_walk_start(target)
    elif source == "walk.restart":
        assert world.core._api_walk_restart()
    elif source == "next":
        world.core.last_find = [target]
        world.type_line("next")
    else:
        world.type_line(source)
    world.search()


def state(world: CoreWorld, number: int) -> None:
    """The game reports the character state."""
    world.fake.gmcp[GMCP_STATE] = number
    world.raise_event(EVENT_GMCP_STATUS)


def answer(world: CoreWorld) -> None:
    """The game answers the stop, and the released search runs."""
    reply(world)
    world.search()


def cexit(world: CoreWorld, command: str = "enter x") -> "CommandResult":
    """Record a custom exit."""
    world.fake.args = {
        "command": [command],
        "level": 0,
        "timeout": 0,
        "touid": None,
        "fromuid": None,
    }
    result: CommandResult = world.plugin._command_cexit()
    return result


def exits(world: CoreWorld, uid: str) -> dict[str, str]:
    """Return the stored exits of a room."""
    return {str(e["dir"]): str(e["touid"]) for e in world.core._api_exit_list(uid)}


def waits(world: CoreWorld, before: list[str]) -> None:
    """One stop was sent and nothing behind it."""
    assert world.mud == [*before, "stop"]


# what waits


@pytest.mark.parametrize("old", ["goto", "walk"])
@pytest.mark.parametrize("source", [*GOTOS, *WALKS])
def test_a_new_run_waits_for_the_stop(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, source: str, old: str
) -> None:
    """One stop, nothing behind it, then the new path."""
    start(world, monkeypatch, old)
    before = list(world.mud)
    ask(world, source, "4")
    waits(world, before)
    answer(world)
    assert world.mud[len(before) + 1] == "n"


def test_resume_of_a_goto_during_it_waits(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The goto under way is sent again only after the stop."""
    start(world, monkeypatch, "goto")
    before = list(world.mud)
    ask(world, "resume", "3")
    waits(world, before)
    answer(world)
    assert world.mud[len(before) + 1] == "n"


def test_resume_of_a_walk_during_it_waits(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A walking walk is resumed from the room after the stop."""
    start(world, monkeypatch, "walk")
    before = list(world.mud)
    ask(world, "resume", "3")
    waits(world, before)
    answer(world)
    assert world.mud[len(before) + 1] == "n"


def test_walk_restart_during_a_goto_waits(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A stopped walk restarted beside a goto."""
    start(world, monkeypatch, "walk")
    stop(world)
    reply(world)
    start(world, monkeypatch, "goto")
    before = list(world.mud)
    ask(world, "walk.restart", "3")
    waits(world, before)
    answer(world)
    assert len(world.mud) > len(before) + 1


@pytest.mark.parametrize("source", ["typed goto", "walkto"])
def test_the_path_starts_from_the_room_after_the_stop(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, source: str
) -> None:
    """The character moved on before the stop took effect."""
    start(world, monkeypatch, "goto")
    ask(world, source, "3")
    sent = len(world.mud)
    world.move("2")
    world.client.clear()
    answer(world)
    assert "n" not in world.mud[sent:]
    assert "e" in world.mud[sent:]
    assert not [line for line in world.client if "moved during" in line]


@pytest.mark.parametrize("source", ["typed goto", "web goto"])
def test_a_goto_ends_the_walk(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, source: str
) -> None:
    """The old walk sends no step, even on arriving during the wait or after it."""
    start(world, monkeypatch, "walk")
    before = list(world.mud)
    ask(world, source, AYLOR_RECALL_UID)
    world.move("2")
    waits(world, before)
    assert world.core.walk.state == "stopped"


@pytest.mark.parametrize("source", [*GOTOS, *WALKS])
def test_nothing_running_sends_no_stop(world: CoreWorld, source: str) -> None:
    """The path is sent at once."""
    ask(world, source, "3")
    assert "stop" not in world.mud
    assert world.mud[0] == "n"


@pytest.mark.parametrize("source", ["typed goto", "walkto"])
def test_no_reply_sends_the_path_after_the_timeout(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, source: str
) -> None:
    """The wait ends by itself."""
    start(world, monkeypatch, "goto")
    before = list(world.mud)
    ask(world, source, "3")
    world.run("stop", monkeypatch)
    world.search()
    assert world.mud[len(before) + 1] == "n"
    assert world.plugin._waiter is None


# the game's own run


@pytest.mark.parametrize("source", ["typed goto", "walkto"])
def test_a_run_typed_to_the_game_is_stopped_once(world: CoreWorld, source: str) -> None:
    """State 12 is a run under way until the stop is answered."""
    state(world, STATE_RUNNING)
    ask(world, source, "3")
    waits(world, [])
    answer(world)
    assert world.mud[1] == "n"
    stop(world)
    reply(world)
    world.mud.clear()
    # still 12 for the game: answered already
    ask(world, "typed goto", "3")
    assert "stop" not in world.mud


def test_a_later_run_of_the_game_is_stopped_again(world: CoreWorld) -> None:
    """Leaving state 12 forgets that it was answered."""
    state(world, STATE_RUNNING)
    ask(world, "typed goto", "3")
    answer(world)
    world.move("3")
    world.plugin._goto_run = None
    state(world, STATE_ACTIVE)
    state(world, STATE_RUNNING)
    world.mud.clear()
    ask(world, "typed goto", "1")
    assert world.mud == ["stop"]


def test_the_echo_answers_the_running_state(world: CoreWorld) -> None:
    """Our own goto came back, so the state 12 it left needs no stop."""
    ask(world, "typed goto", "3")
    state(world, STATE_RUNNING)
    matches = {"load": world.plugin._goto_load, "walk": str(world.plugin._goto_run)}
    world.records.append({"matches": matches})
    world.plugin._trigger_goto_end()
    world.records.pop()
    world.mud.clear()
    ask(world, "typed goto", "1")
    assert "stop" not in world.mud


# newest wins


@pytest.mark.parametrize(
    ("first", "second"),
    [
        ("typed goto", "typed goto"),
        ("typed goto", "walkto"),
        ("walkto", "typed goto"),
        ("walkto", "walkto"),
    ],
)
def test_only_the_newest_waiting_run_is_sent(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, first: str, second: str
) -> None:
    """One stop, and only the second target's path."""
    start(world, monkeypatch, "goto")
    before = list(world.mud)
    ask(world, first, "2")
    ask(world, second, AYLOR_RECALL_UID)
    waits(world, before)
    answer(world)
    assert world.mud[len(before) + 1] == "w"
    assert "n" not in world.mud[len(before) + 1 :]


# dropped


@pytest.mark.parametrize("source", SOURCES)
@pytest.mark.parametrize("new", ["typed goto", "walkto", "cexit", "speedwalk"])
def test_stop_during_the_wait_drops_it(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, new: str, source: str
) -> None:
    """Nothing more is sent, not even a second stop."""
    start(world, monkeypatch, "goto")
    before = list(world.mud)
    if new == "cexit":
        assert cexit(world).success
    elif new == "speedwalk":
        assert world.plugin._api_speedwalk_run("kimr")
    else:
        ask(world, new, "3")
    stop(world, source)
    waits(world, before)
    assert world.plugin._waiter is None
    assert world.core.travels == {}
    answer(world)
    waits(world, before)


@pytest.mark.parametrize("end", ["disconnect", "unload"])
@pytest.mark.parametrize("new", ["typed goto", "walkto", "cexit", "speedwalk"])
def test_disconnect_or_unload_during_the_wait(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, new: str, end: str
) -> None:
    """The waiting run is never sent."""
    start(world, monkeypatch, "goto")
    before = list(world.mud)
    if new == "cexit":
        assert cexit(world).success
    elif new == "speedwalk":
        assert world.plugin._api_speedwalk_run("kimr")
    else:
        ask(world, new, "3")
    if end == "disconnect":
        world.disconnect()
    else:
        world.plugin._phook_uninitialize()
    world.run("stop", monkeypatch)
    world.search()
    waits(world, before)
    assert world.plugin._waiter is None
    assert world.core.travels == {}


# no stop of our own movements


def test_walk_steps_a_reroute_and_a_detour_send_no_stop(world: CoreWorld) -> None:
    """A walk never stops itself."""
    ask(world, "walkto", "3")
    world.move("2")
    # an unexpected room reroutes
    world.move(AYLOR_RECALL_UID)
    world.search()
    world.move("1")
    assert world.core.walk.state == "walking"
    assert world.core._api_walk_refusal_set("blocked")
    world.search()
    assert "stop" not in world.mud


def test_an_auto_resume_sends_no_second_stop(world: CoreWorld) -> None:
    """The reply cleared the flight before the resume asks."""
    ask(world, "walkto", "3")
    world.records.append({"trigger_name": "notready_sitting"})
    world.fake.trigger_regs["notready_sitting"]()
    world.records.pop()
    answer(world)
    assert world.mud.count("stop") == 1
    assert "stand" in world.mud


def test_a_goto_during_a_waiting_resume(world: CoreWorld) -> None:
    """No stand and no resume; only the goto follows the reply."""
    ask(world, "walkto", "3")
    world.records.append({"trigger_name": "notready_sitting"})
    world.fake.trigger_regs["notready_sitting"]()
    world.records.pop()
    sent = list(world.mud)
    ask(world, "typed goto", AYLOR_RECALL_UID)
    assert world.mud == sent
    answer(world)
    assert "stand" not in world.mud
    assert world.mud.count("stop") == 1
    assert world.mud[len(sent)] == "w"


# the plugin's own movements


@pytest.mark.parametrize("source", ["typed goto", "web goto"])
@pytest.mark.parametrize("old", ["grid", "walking"])
def test_a_goto_during_a_grid_leg_or_speedwalk(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, old: str, source: str
) -> None:
    """The unanswered move is stopped first."""
    if old == "grid":
        world.core._api_exit_add("100", "e", "101")
    start(world, monkeypatch, old)
    before = list(world.mud)
    ask(world, source, "101" if old == "grid" else "3")
    waits(world, before)
    assert world.plugin._grid is None
    assert world.plugin._speedwalk is None
    answer(world)
    assert len(world.mud) > len(before) + 1


def test_the_hand_overs_send_no_stop(world: CoreWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    """Nothing is under way when a grid leg or speedwalk goes on to its room."""
    grid_leg(world, monkeypatch)
    world.move("103")
    world.search()
    assert world.mud == ["e", "u"]
    world.disconnect()
    world.mud.clear()
    world.move(AYLOR_RECALL_UID)
    add_kimr_room(world)
    assert world.plugin._api_speedwalk_goto("801")
    world.move("800")
    world.search()
    assert "stop" not in world.mud
    assert "e" in world.mud


def add_kimr_room(world: CoreWorld) -> None:
    """A second room of the speedwalk's area, east of the first."""
    world.add_room("801", "kimr")
    world.core._api_exit_add("800", "e", "801")


@pytest.mark.parametrize("unanswered", ["state", "step"])
@pytest.mark.parametrize("room", ["1", AYLOR_RECALL_UID])
def test_a_speedwalk_stops_the_run_and_goes_on(
    world: CoreWorld, room: str, unanswered: str
) -> None:
    """It does not cancel itself, in the recall room or on the way to it."""
    world.move(room)
    if unanswered == "state":
        state(world, STATE_RUNNING)
    else:
        world.plugin._step_open = True
    assert world.plugin._api_speedwalk_run("kimr")
    assert world.mud == ["stop"]
    assert world.core.travels == {PLUGIN_ID: "speedwalk of Kimr's Farm"}
    answer(world)
    assert world.plugin._speedwalk is not None
    if room != AYLOR_RECALL_UID:
        assert world.mud == ["stop", "w", world.mud[-1]]
        world.move(AYLOR_RECALL_UID)
    assert world.plugin._speedwalk.state == "walking"
    assert "s" in world.mud
    assert world.mud.count("stop") == 1


def test_the_recall_room_during_the_wait_starts_nothing(world: CoreWorld) -> None:
    """The old run passes the recall room before the stop takes effect."""
    ask(world, "typed goto", "3")
    before = list(world.mud)
    assert world.plugin._api_speedwalk_run("kimr")
    world.move(AYLOR_RECALL_UID)
    waits(world, before)
    answer(world)
    assert "s" in world.mud[len(before) :]


def test_a_speedwalk_hand_over_waits_and_goes_on(world: CoreWorld) -> None:
    """The game still says running when the area is reached."""
    world.move(AYLOR_RECALL_UID)
    add_kimr_room(world)
    assert world.plugin._api_speedwalk_goto("801")
    world.mud.clear()
    state(world, STATE_RUNNING)
    world.move("800")
    world.search()
    assert world.mud == ["stop"]
    answer(world)
    assert world.mud[1] == "e"


def test_a_grid_hand_over_waits_and_goes_on(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The game still says running when the leg is done."""
    grid_leg(world, monkeypatch)
    state(world, STATE_RUNNING)
    world.move("103")
    world.search()
    assert world.mud == ["e", "stop"]
    answer(world)
    assert world.mud == ["e", "stop", "u"]


@pytest.mark.parametrize("room", ["1", AYLOR_RECALL_UID])
@pytest.mark.parametrize("new", ["typed goto", "web goto", "walkto", "web walkto", "cexit"])
def test_a_replaced_speedwalk_never_starts(world: CoreWorld, new: str, room: str) -> None:
    """A newer run takes the place of the waiting speedwalk."""
    world.move(room)
    state(world, STATE_RUNNING)
    assert world.plugin._api_speedwalk_run("kimr")
    if new == "cexit":
        assert cexit(world).success
    else:
        ask(world, new, "3" if room == "1" else "1")
    assert world.plugin._speedwalk is None
    answer(world)
    assert world.plugin._speedwalk is None
    assert "s" not in world.mud
    assert world.mud.count("stop") == 1
    recording = {PLUGIN_ID: "custom exit (enter x)"} if new == "cexit" else {}
    assert world.core.travels == recording


def test_a_speedwalk_in_the_recall_room_during_a_goto(world: CoreWorld) -> None:
    """One stop, then the route."""
    world.move(AYLOR_RECALL_UID)
    ask(world, "typed goto", "3")
    before = list(world.mud)
    assert world.plugin._api_speedwalk_run("kimr")
    waits(world, before)
    reply(world)
    assert world.mud[len(before) + 1 :] == ["s"]


# what the old run held


def test_the_rest_behind_a_wait_is_never_sent(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The replaced goto's commands after the wait are dropped."""
    ask(world, "typed goto", "4")
    ask(world, "typed goto", "1")
    world.run("walk", monkeypatch)
    answer(world)
    world.run("walk", monkeypatch)
    assert "enter hole" not in world.mud


def test_a_held_portal_rest_is_dropped_and_the_gear_restored(world: CoreWorld) -> None:
    """The gear goes back with the stop."""
    world.add_portal()
    world.add_room("5", "aylor")
    world.core._api_exit_add("3", "e", "5")
    ask(world, "typed goto", "5")
    assert world.plugin._held_walk is not None
    world.fake.eq.calls.clear()
    ask(world, "typed goto", "1")
    assert ("equip", 200, "hold") in world.fake.eq.calls
    assert world.plugin._held_walk is None
    sent = len(world.mud)
    world.move("3")
    assert len(world.mud) == sent


def commands_of(world: CoreWorld, monkeypatch: pytest.MonkeyPatch, target: str) -> list[str]:
    """The commands of a goto, its waits run out and its marker left out."""
    world.run("walk", monkeypatch)
    return [line for line in world.mud if not line.startswith("echo")]


@pytest.mark.parametrize("target", ["3", "4", "5"])
def test_the_new_path_is_sent_as_without_a_stop(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, target: str
) -> None:
    """A door, a wait and a portal are handled the same."""
    sent: list[list[str]] = []
    for name, running in (("plain", False), ("stopped", True)):
        directory = tmp_path / name
        directory.mkdir()
        with core_world(monkeypatch, directory) as made:
            whole_commands(monkeypatch, made)
            if target == "5":
                made.add_portal()
                made.add_room("5", "aylor")
                made.core._api_exit_add("3", "e", "5")
            if running:
                state(made, STATE_RUNNING)
            ask(made, "typed goto", target)
            if running:
                answer(made)
                assert made.mud.pop(0) == "stop"
            sent.append(commands_of(made, monkeypatch, target))
    assert sent[0] == sent[1]
    assert sent[0]


def test_the_replaced_goto_ends_once_and_the_new_one_is_one_run(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The old goto ends on the reply, and one run is counted for the new one."""
    ended = goto_ends(world, monkeypatch)
    ask(world, "typed goto", "3")
    old = world.plugin._goto_run
    runs = [world.core.runs.id]
    ask(world, "typed goto", AYLOR_RECALL_UID)
    runs.append(world.core.runs.id)
    assert runs[1] == runs[0]
    assert ended == []
    answer(world)
    assert ended == [old]
    assert world.core.runs.id != runs[0]
    assert world.plugin._goto_run not in (None, old)


def test_the_goto_hint_waits_for_the_stop(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With no path, the speedwalk fallback starts from the room after the stop."""
    ask(world, "typed goto", "3")
    before = list(world.mud)
    ask(world, "typed goto", "800")
    world.run("grid", monkeypatch)
    waits(world, before)
    world.move("2")
    answer(world)
    world.run("grid", monkeypatch)
    world.search()
    assert world.plugin._speedwalk is not None
    assert world.mud[len(before) + 1] == "run sw"


# cexit


@pytest.mark.parametrize("old", ["goto", "walk"])
def test_cexit_stops_the_run_first(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, old: str
) -> None:
    """One stop; the exit is stored from the room after the wait."""
    start(world, monkeypatch, old)
    before = list(world.mud)
    result = cexit(world)
    assert result.success
    assert "waiting" in result.message[0]
    assert world.core.travels == {PLUGIN_ID: "waiting custom exit"}
    waits(world, before)
    world.move("2")
    waits(world, before)
    reply(world)
    assert world.mud == [*before, "stop", "enter x"]
    assert world.core.travels == {PLUGIN_ID: "custom exit (enter x)"}
    world.move("4")
    assert exits(world, "2")["enter x"] == "4"
    assert "enter x" not in exits(world, "1")


def test_cexit_with_an_unknown_room_after_the_wait(world: CoreWorld) -> None:
    """Nothing is tried and the client is told."""
    ask(world, "typed goto", "3")
    before = list(world.mud)
    assert cexit(world).success
    world.core._api_room_current_clear()
    reply(world)
    waits(world, before)
    assert "Mapper: the current room is not known" in world.client
    assert world.plugin._pending_cexit is None


@pytest.mark.parametrize("newer", ["typed goto", "walkto"])
def test_a_waiting_cexit_is_replaced(world: CoreWorld, newer: str) -> None:
    """The newer run is sent, the exit is not."""
    ask(world, "typed goto", "3")
    before = list(world.mud)
    assert cexit(world).success
    ask(world, newer, AYLOR_RECALL_UID)
    assert "Mapper: custom exit (enter x) is not recorded, a new run began" in world.client
    answer(world)
    assert "enter x" not in world.mud
    assert world.mud[len(before) + 1] == "w"


@pytest.mark.parametrize("held", ["typed goto", "walkto"])
def test_cexit_replaces_a_held_run(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, held: str
) -> None:
    """The held goto or walk is dropped in the core mapper too."""
    start(world, monkeypatch, "goto")
    before = list(world.mud)
    ask(world, held, AYLOR_RECALL_UID)
    assert cexit(world).success
    assert world.core._hold is None
    answer(world)
    assert world.mud == [*before, "stop", "enter x"]


@pytest.mark.parametrize("source", ["typed goto", "walkto"])
def test_a_new_run_drops_a_recording_cexit(world: CoreWorld, source: str) -> None:
    """The client is told and no exit is stored."""
    assert cexit(world).success
    ask(world, source, "3")
    assert "Mapper: custom exit (enter x) is not recorded, a new run began" in world.client
    assert world.mud == ["enter x", "stop"]
    world.move("2")
    assert "enter x" not in exits(world, "1")


def test_resume_after_a_cexit_cleared_a_walk(world: CoreWorld) -> None:
    """The walk is stopped, and resume goes on with it from the new room."""
    ask(world, "walkto", "3")
    assert cexit(world).success
    assert world.core.walk.state == "stopped"
    reply(world)
    world.move("4")
    world.core._api_exit_add("4", "w", "1")
    sent = len(world.mud)
    ask(world, "resume", "3")
    assert world.mud[sent:] == ["w"]
    assert world.core.walk.target == "3"
    assert world.core.walk.state == "walking"


def test_resume_during_a_recording_cexit_drops_it(world: CoreWorld) -> None:
    """The resumed walk stops the custom exit like any run."""
    ask(world, "walkto", "3")
    assert cexit(world).success
    reply(world)
    ask(world, "resume", "3")
    assert "Mapper: custom exit (enter x) is not recorded, a new run began" in world.client
    assert world.mud[-1] == "stop"
    answer(world)
    assert world.mud[-1] == "n"


def test_a_second_cexit_replaces_the_recording(world: CoreWorld) -> None:
    """One stop, then the new exit from the room after the wait; the first stores nothing."""
    assert cexit(world, "enter x").success
    assert cexit(world, "enter y").success
    assert "Mapper: custom exit (enter x) is not recorded, a new run began" in world.client
    assert world.mud == ["enter x", "stop"]
    # the first command lands late, during the wait
    world.move("2")
    assert "enter x" not in exits(world, "1")
    reply(world)
    assert world.mud == ["enter x", "stop", "enter y"]
    world.move("4")
    assert exits(world, "2")["enter y"] == "4"
    assert "enter y" not in exits(world, "1")
    assert "enter x" not in exits(world, "2")


@pytest.mark.parametrize("bad", ["timeout", "room"])
def test_a_refused_second_cexit_keeps_the_recording(world: CoreWorld, bad: str) -> None:
    """A bad timeout or an unknown room sends nothing and drops nothing."""
    assert cexit(world, "enter x").success
    pending = world.plugin._pending_cexit
    if bad == "room":
        world.core._api_room_current_clear()
        assert not cexit(world, "enter y").success
    else:
        world.fake.args = {
            "command": ["enter y"],
            "level": 0,
            "timeout": 99,
            "touid": None,
            "fromuid": None,
        }
        assert not world.plugin._command_cexit().success
    assert world.plugin._pending_cexit == pending
    assert world.mud == ["enter x"]


@pytest.mark.parametrize("target", ["900", "1"])
def test_the_goto_hint_is_judged_from_the_room_after_the_stop(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, target: str
) -> None:
    """Typed in a room that gives no hint: off the continent, even the target itself."""
    ask(world, "typed goto", "3")
    ask(world, "typed goto", target)
    world.run("grid", monkeypatch)
    world.move("100")
    world.client.clear()
    answer(world)
    world.run("grid", monkeypatch)
    hint = f"Mapper: no stored path to {target}; walkto {target} tries grid moves from here"
    assert hint in world.client


@pytest.mark.parametrize("target", ["1", "999"])
def test_no_hint_check_with_nothing_under_way(world: CoreWorld, target: str) -> None:
    """Off the continent and with no speedwalk, nothing is queued."""
    world.type_line(f"goto {target}")
    assert not [name for name, _ in world.tasks if name == f"{PLUGIN_ID}:grid"]


# current room, and the timeout


@pytest.mark.parametrize("source", ["typed goto", "web goto", "walkto", "web walkto"])
def test_a_goto_to_the_current_room_stops_the_run(world: CoreWorld, source: str) -> None:
    """The run ends where the character is."""
    ask(world, "typed goto", "3")
    before = list(world.mud)
    ask(world, source, "1")
    waits(world, before)


@pytest.mark.parametrize("stops", [1, 2])
@pytest.mark.parametrize("new", ["typed goto", "walkto"])
def test_the_timeout_releases_after_a_users_stops(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, new: str, stops: int
) -> None:
    """A stop the user started, or two in flight, still release the hold."""
    ask(world, "typed goto", "3")
    stop(world)
    if stops == 2:
        # something sent after the first stop, then a second stop
        world.plugin._goto_run = 999
        ask(world, "walkto", "4")
        stop(world)
        assert world.mud.count("stop") == 2
    ask(world, new, "3")
    sent = len(world.mud)
    world.run("stop", monkeypatch)
    world.search()
    assert world.mud[sent] == "n"
    assert world.core._hold is None
    assert world.plugin._waiter is None


def test_a_reply_to_the_older_stop_keeps_the_hold(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The newest stop is still out, until its own reply or timeout."""
    ask(world, "typed goto", "3")
    stop(world)
    world.plugin._goto_run = 999
    ask(world, "typed goto", "2")
    assert world.mud.count("stop") == 2
    sent = len(world.mud)
    answer(world)
    assert len(world.mud) == sent
    world.run("stop", monkeypatch)
    world.search()
    assert world.mud[sent] == "n"


# stop while a cexit is recorded (#475)

TWO_PARTS = "open x;wait(2);enter x"


def learner_sees_sends(world: CoreWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    """Raise the to-MUD event for each command the plugin sends, as the proxy does."""
    from aardwolf.mapper.plugin import _mapper as plugin_module

    send: Any = plugin_module.SendDataDirectlyToMud

    def to_mud(data: list[str]) -> MagicMock:
        for text in data:
            line = SimpleNamespace(line=text, fromclient=False, is_io=True, mask_log=False)
            world.raise_event(EVENT_TO_MUD_READ, {"line": line})
        result: MagicMock = send(data)
        return result

    monkeypatch.setattr(plugin_module, "SendDataDirectlyToMud", to_mud)


@pytest.mark.parametrize("source", SOURCES)
def test_stop_ends_a_recording_cexit(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, source: str
) -> None:
    """One stop, nothing behind the wait, nothing stored; a second stop sends nothing."""
    assert cexit(world, TWO_PARTS).success
    assert world.core.travels == {PLUGIN_ID: f"custom exit ({TWO_PARTS})"}
    stop(world, source)
    if source == "typed":
        assert f"custom exit ({TWO_PARTS}) stopped" in world.client
    assert world.plugin._pending_cexit is None
    assert world.core.travels == {}
    world.run("walk", monkeypatch)
    stop(world, source)
    reply(world)
    world.move("2")
    world.run("cexit", monkeypatch)
    assert world.mud == ["open x", "stop"]
    assert TWO_PARTS not in exits(world, "1")
    assert not [line for line in world.client if "no new room" in line]
    assert world.fake.eq.calls == []


def test_the_record_of_a_long_cexit_keeps_its_bracket(world: CoreWorld) -> None:
    """The command is cut, not the label, so stop still names and ends it."""
    assert cexit(world, "enter " + "x" * 300).success
    label = world.core.travels[PLUGIN_ID]
    assert len(label) == 200
    assert label.startswith("custom exit (enter x")
    assert label.endswith("x)")
    stop(world)
    assert world.mud[-1] == "stop"


@pytest.mark.parametrize("new", ["typed goto", "walkto", "cexit"])
def test_a_new_run_after_stopping_a_cexit_waits_for_the_reply(world: CoreWorld, new: str) -> None:
    """It is sent only once the game answers the stop."""
    assert cexit(world, "enter x").success
    stop(world)
    if new == "cexit":
        assert cexit(world, "enter y").success
    else:
        ask(world, new, "3")
    assert world.mud == ["enter x", "stop"]
    answer(world)
    assert world.mud[2] == ("enter y" if new == "cexit" else "n")


@pytest.mark.parametrize("how", ["stored", "timeout", "dropped", "disconnect", "unload"])
def test_a_cexit_that_is_over_leaves_nothing_to_stop(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, how: str
) -> None:
    """The record never outlives the recording."""
    assert cexit(world, "enter x").success
    if how == "stored":
        world.move("4")
    elif how == "timeout":
        world.run("cexit", monkeypatch)
    elif how == "dropped":
        ask(world, "typed goto", "3")
    elif how == "disconnect":
        world.disconnect()
    else:
        world.plugin._phook_uninitialize()
    assert world.plugin._pending_cexit is None
    assert world.core.travels == {}
    if how in ("stored", "timeout"):
        sent = list(world.mud)
        stop(world)
        assert "there is nothing to stop" in world.client
        assert world.mud == sent


def test_walk_clear_by_another_plugin_keeps_the_recording(world: CoreWorld) -> None:
    """One stop is sent, and the exit is still stored when its room arrives."""
    assert cexit(world, "enter x").success
    # a new walk drops the recording, so the walk is put beside it directly
    world.core.walk.start("3", [MagicMock()], "1")
    assert world.core._api_walk_clear("other")
    assert world.mud == ["enter x", "stop"]
    assert world.core.travels == {PLUGIN_ID: "custom exit (enter x)"}
    world.move("4")
    assert exits(world, "1")["enter x"] == "4"


def test_a_stopped_cexit_is_not_learned_as_a_typed_command(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The move still lands after the stop: no exit and no candidate are stored."""
    learner_sees_sends(world, monkeypatch)
    line = SimpleNamespace(line="climb rope", fromclient=True, is_io=True, mask_log=False)
    world.raise_event(EVENT_TO_MUD_READ, {"line": line})
    assert world.plugin._learner.watching
    assert cexit(world, "enter x").success
    stop(world)
    world.move("2")
    assert pending_rows(world.plugin.cexit_pending) == []
    assert "enter x" not in exits(world, "1")
    assert "climb rope" not in exits(world, "1")
