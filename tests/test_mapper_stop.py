"""``stop`` reaches the game, whatever asked for it (#472), through the real core mapper."""

from collections.abc import Iterator
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest
from mapper_core import PORTAL, CoreWorld, core_world
from test_mapper_plugin import PLUGIN_ID

from aardwolf.mapper.libs import (
    AYLOR_RECALL_UID,
    EVENT_GMCP_WRONGDIR,
    EVENT_WALK_STEP,
    GMCP_STATE,
    STATE_RUNNING,
    STOP_REPLY_TRIGGER,
)

STARTS = ("goto", "walk", "recall", "walking", "grid")
SOURCES = ("typed", "web")


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[CoreWorld]:
    """A character in room 1 with both mapper plugins."""
    with core_world(monkeypatch, tmp_path) as made:
        yield made


def grid_leg(world: CoreWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    """Start a grid leg from the continent toward the tower."""
    world.move("100")
    world.type_line("walkto 900")
    world.search()
    world.run("grid", monkeypatch)


def recall_speedwalk(world: CoreWorld) -> None:
    """Start the speedwalk from room 1, which first goes to the recall room."""
    assert world.plugin._api_speedwalk_run("kimr")
    world.search()


def walking_speedwalk(world: CoreWorld) -> None:
    """Start the speedwalk in the recall room."""
    world.move(AYLOR_RECALL_UID)
    assert world.plugin._api_speedwalk_run("kimr")


def start(world: CoreWorld, monkeypatch: pytest.MonkeyPatch, what: str) -> None:
    """Start a movement that has sent something to the game."""
    if what == "goto":
        world.type_line("goto 3")
        world.search()
    elif what == "walk":
        world.type_line("walkto 3")
        world.search()
    elif what == "recall":
        recall_speedwalk(world)
    elif what == "walking":
        walking_speedwalk(world)
    else:
        grid_leg(world, monkeypatch)
    assert world.mud


def test_the_world_records_whole_commands(world: CoreWorld) -> None:
    """A command of the core mapper is one entry, so a check that it was not sent can fail."""
    world.type_line("goto 3")
    world.search()
    assert world.mud[:3] == ["n", "open e", "e"]


def stop(world: CoreWorld, source: str = "typed") -> None:
    """Stop, by a typed line or a web request."""
    if source == "typed":
        world.type_line("stop")
    else:
        world.web("stop")


def reply(world: CoreWorld) -> None:
    """The game says it cancelled its queue."""
    world.fake.trigger_regs[STOP_REPLY_TRIGGER]()


def goto_ends(world: CoreWorld, monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """Record the walk_id of each goto the plugin reports as ended."""
    ended: list[int] = []
    real = world.core._api_goto_end_set

    def spy(owner: str, walk_id: int) -> bool:
        ended.append(walk_id)
        return bool(real(owner, walk_id))

    monkeypatch.setattr(world.core, "_api_goto_end_set", spy)
    return ended


def run_moves(world: CoreWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    """Let every search and every task that could send a move run."""
    world.search()
    for kind in ("walk", "grid", "speedwalk"):
        world.run(kind, monkeypatch)
    world.search()


@pytest.mark.parametrize("source", SOURCES)
@pytest.mark.parametrize("what", STARTS)
def test_stop_sends_one_stop(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, what: str, source: str
) -> None:
    """One stop follows the commands already sent, and nothing follows it."""
    start(world, monkeypatch, what)
    before = list(world.mud)
    stop(world, source)
    run_moves(world, monkeypatch)
    assert world.mud == [*before, "stop"]
    assert world.core.travels == {}


def test_stop_drops_the_commands_behind_a_wait(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """What waits for a wait(N) is never sent and the goto ends once."""
    ended = goto_ends(world, monkeypatch)
    world.type_line("goto 4")
    world.search()
    before = list(world.mud)
    assert "enter hole" not in before
    stop(world)
    run_moves(world, monkeypatch)
    assert world.mud == [*before, "stop"]
    reply(world)
    assert len(ended) == 1


def test_stop_drops_a_held_portal_and_restores_the_gear(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The rest behind an item portal is dropped and the gear is worn again."""
    world.add_portal()
    world.add_room("5", "aylor")
    world.core._api_exit_add("3", "e", "5")
    ended = goto_ends(world, monkeypatch)
    world.type_line("goto 5")
    world.search()
    before = list(world.mud)
    assert world.plugin._held_walk is not None
    assert ("equip", PORTAL) in world.fake.eq.calls
    world.fake.eq.calls.clear()
    stop(world)
    assert ("equip", 200, "hold") in world.fake.eq.calls
    assert world.plugin._taken is None
    world.move("3")
    run_moves(world, monkeypatch)
    assert world.mud == [*before, "stop"]
    reply(world)
    assert len(ended) == 1


@pytest.mark.parametrize("ask", ["next", "web walkto"])
@pytest.mark.parametrize("fallback", ["grid", "speedwalk"])
def test_a_walk_with_no_path_starts_the_fallback(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, ask: str, fallback: str
) -> None:
    """Plain ``next`` and a web ``walkto`` fall back like a typed ``walkto``."""
    target = "900" if fallback == "grid" else "800"
    if fallback == "grid":
        world.move("100")
    if ask == "next":
        world.core.last_find = [target]
        world.type_line("next")
    else:
        world.web("walkto", uid=target)
    world.search()
    world.run("grid", monkeypatch)
    if fallback == "grid":
        assert world.mud == ["e"]
    else:
        assert world.plugin._speedwalk is not None
        assert world.mud


def arrange_new_run(world: CoreWorld, ask: str, target: str) -> None:
    """Prepare what ``ask`` needs: a find result, or a stopped walk to resume."""
    if ask == "next":
        world.core.last_find = [target]
    elif ask == "resume":
        world.type_line(f"walkto {target}")
        world.search()
        world.type_line("stop")
        reply(world)


def ask_new_run(world: CoreWorld, ask: str, target: str) -> None:
    """Ask for a new run without typed arguments."""
    if ask in ("next", "resume"):
        world.type_line(ask)
    else:
        world.web(ask.removeprefix("web "), uid=target)
    world.search()


@pytest.mark.parametrize("ask", ["next", "resume", "web goto", "web walkto"])
def test_a_new_run_cancels_a_speedwalk(world: CoreWorld, ask: str) -> None:
    """The speedwalk ends once the path of the new run is found."""
    arrange_new_run(world, ask, "3")
    walking_speedwalk(world)
    ask_new_run(world, ask, "3")
    assert world.plugin._speedwalk is None
    assert world.core.travels == {}


@pytest.mark.parametrize("ask", ["next", "resume", "web goto", "web walkto"])
def test_a_new_run_cancels_a_grid_leg(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, ask: str
) -> None:
    """The grid leg ends once the path of the new run is found."""
    world.move("100")
    world.core._api_exit_add("100", "e", "101")
    arrange_new_run(world, ask, "101")
    # the fallback's own entry: a walkto would replace the stopped walk resume needs
    world.plugin._grid_begin("900", True)
    world.run("grid", monkeypatch)
    assert world.plugin._grid is not None
    ask_new_run(world, ask, "101")
    assert world.plugin._grid is None
    assert world.core.travels == {}


@pytest.mark.parametrize(("what", "label"), [("walking", "speedwalk of Kimr's Farm"), ("grid", "")])
def test_stop_names_the_movement(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, what: str, label: str
) -> None:
    """The reply names it, and a second stop finds nothing and sends nothing."""
    label = label or "grid walk to 900"
    start(world, monkeypatch, what)
    world.client.clear()
    stop(world)
    assert f"{label} stopped" in world.client
    sent = list(world.mud)
    world.client.clear()
    stop(world)
    assert "there is nothing to stop" in world.client
    assert world.mud == sent


def test_stop_with_nothing_running_sends_nothing(world: CoreWorld) -> None:
    """Core raises no event."""
    stop(world)
    assert world.mud == []
    assert "travel_stopped" not in world.events


@pytest.mark.parametrize("command", ["goto 3", "walkto 3"])
def test_stop_during_a_first_search_sends_nothing(world: CoreWorld, command: str) -> None:
    """Nothing was sent yet."""
    world.type_line(command)
    stop(world)
    world.search()
    assert world.mud == []


@pytest.mark.parametrize("first", ["goto 3", "walkto 3"])
@pytest.mark.parametrize("second", ["goto 4", "walkto 4"])
def test_stop_while_searching_for_a_replacement_sends_stop(
    world: CoreWorld, first: str, second: str
) -> None:
    """The commands of the replaced run may still be queued."""
    world.type_line(first)
    world.search()
    before = list(world.mud)
    world.type_line(second)
    stop(world)
    world.search()
    assert world.mud == [*before, "stop"]


def test_stop_while_the_game_says_running_sends_stop(world: CoreWorld) -> None:
    """The original's test of a run under way."""
    world.fake.gmcp[GMCP_STATE] = STATE_RUNNING
    world.type_line("goto 3")
    stop(world)
    assert world.mud == ["stop"]


def test_walk_clear_by_another_plugin_keeps_own_movements(world: CoreWorld) -> None:
    """One stop is sent, and the speedwalk goes on."""
    world.move(AYLOR_RECALL_UID)
    assert world.plugin._api_speedwalk_run("kimr")
    # a new run stops the one before it, so the walk is put beside the speedwalk directly
    world.core.walk.start("3", [MagicMock()], AYLOR_RECALL_UID)
    before = list(world.mud)
    assert world.core._api_walk_clear("other")
    assert world.mud == [*before, "stop"]
    assert world.plugin._speedwalk is not None


@pytest.mark.parametrize("cause", ["not ready", "wrongdir"])
def test_our_own_walk_clear_sends_one_stop(world: CoreWorld, cause: str) -> None:
    """The stop of a not-ready line or a wrong direction is not doubled."""
    world.type_line("walkto 3")
    world.search()
    before = list(world.mud)
    if cause == "wrongdir":
        world.raise_event(EVENT_GMCP_WRONGDIR)
    else:
        world.records.append({"trigger_name": "notready_drunk"})
        world.fake.trigger_regs["notready_drunk"]()
        world.records.pop()
    assert "travel_stopped" in world.events
    assert world.mud == [*before, "stop"]


def test_a_disconnect_sends_no_stop(world: CoreWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    """The queue is gone with the link, and the movement's record too."""
    grid_leg(world, monkeypatch)
    before = list(world.mud)
    world.disconnect()
    assert world.mud == before
    assert world.core.travels == {}


def test_a_goto_right_after_stop(world: CoreWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    """The stop goes out first; its reply ends the old goto, then the new one is sent."""
    ended = goto_ends(world, monkeypatch)
    world.type_line("goto 3")
    world.search()
    old = world.plugin._goto_run
    before = list(world.mud)
    stop(world)
    world.type_line("goto 2")
    world.search()
    assert world.mud == [*before, "stop"]
    assert ended == []
    reply(world)
    assert ended == [old]
    world.search()
    assert world.mud[len(before) + 1] == "n"
    assert world.plugin._goto_run not in (None, old)


def test_two_stops_with_late_replies(world: CoreWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    """A goto that still waits was never sent, so a second stop sends nothing."""
    ended = goto_ends(world, monkeypatch)
    world.type_line("goto 3")
    world.search()
    first = world.plugin._goto_run
    stop(world)
    world.type_line("goto 2")
    world.search()
    stop(world)
    assert world.mud.count("stop") == 1
    reply(world)
    world.search()
    assert ended == [first]
    assert world.mud[-1] == "stop"
    assert world.plugin._stop_flight is None


def test_a_walk_after_an_unanswered_stop_needs_its_own(world: CoreWorld) -> None:
    """A walk that waits for the first stop has sent nothing, so one stop is enough."""
    world.type_line("goto 3")
    world.search()
    stop(world)
    world.type_line("walkto 2")
    world.search()
    stop(world)
    assert world.mud.count("stop") == 1


def test_no_second_stop_when_nothing_newer_was_sent(world: CoreWorld) -> None:
    """A search started after the first stop has sent nothing."""
    world.type_line("goto 3")
    world.search()
    stop(world)
    world.type_line("goto 2")
    stop(world)
    assert world.mud.count("stop") == 1


def test_a_goto_ended_without_an_echo_may_still_be_queued(world: CoreWorld) -> None:
    """With no level the goto's end is reported at once, which proves nothing was carried out."""
    del world.fake.gmcp["char.status.level"]
    world.type_line("goto 3")
    world.search()
    before = list(world.mud)
    world.type_line("walkto 2")
    stop(world)
    assert world.mud == [*before, "stop"]


def test_an_unanswered_stop_times_out_with_the_older_one(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The newest stop's timeout ends them all, their goto, and releases the waiting one."""
    ended = goto_ends(world, monkeypatch)
    world.type_line("goto 3")
    world.search()
    first = world.plugin._goto_run
    stop(world)
    # a walk step sent after the first stop needs one of its own
    world.core.walk.start("2", [MagicMock()], "1")
    world.raise_event(EVENT_WALK_STEP)
    stop(world)
    assert world.mud.count("stop") == 2
    world.type_line("goto 2")
    sent = list(world.mud)
    world.run("stop", monkeypatch)
    assert ended == [first]
    assert world.plugin._stop_older == []
    assert world.plugin._stop_flight is None
    world.search()
    assert world.mud[len(sent)] == "n"


def test_stop_cancels_a_waiting_auto_resume(world: CoreWorld) -> None:
    """No stand and no resume follow the reply."""
    world.type_line("walkto 3")
    world.search()
    world.records.append({"trigger_name": "notready_sitting"})
    world.fake.trigger_regs["notready_sitting"]()
    world.records.pop()
    assert world.plugin._stop_flight is not None and world.plugin._stop_flight.resume
    sent = list(world.mud)
    # the walk is stopped, so core has nothing to stop; a new search gives stop something
    world.type_line("goto 3")
    stop(world)
    reply(world)
    world.search()
    assert world.mud == sent


def waiting_resume(world: CoreWorld) -> None:
    """A walk halted by the sitting line, its ``stop`` not yet answered."""
    world.type_line("walkto 3")
    world.search()
    world.records.append({"trigger_name": "notready_sitting"})
    world.fake.trigger_regs["notready_sitting"]()
    world.records.pop()
    assert world.plugin._stop_flight is not None and world.plugin._stop_flight.resume


@pytest.mark.parametrize("source", SOURCES)
def test_a_bare_stop_cancels_a_waiting_auto_resume(world: CoreWorld, source: str) -> None:
    """The stop is accepted; no second stop, no stand and no resume."""
    waiting_resume(world)
    assert world.core.travels == {PLUGIN_ID: "waiting resume"}
    sent = list(world.mud)
    world.client.clear()
    stop(world, source)
    assert "there is nothing to stop" not in world.client
    assert world.core.travels == {}
    reply(world)
    world.search()
    assert world.mud == sent


def test_the_reply_resumes_and_forgets_the_waiting_resume(world: CoreWorld) -> None:
    """The record is gone before the resume command runs."""
    waiting_resume(world)
    sent = list(world.mud)
    reply(world)
    assert world.core.travels == {}
    world.search()
    assert world.mud[: len(sent) + 1] == [*sent, "stand"]
    assert len(world.mud) > len(sent) + 1


@pytest.mark.parametrize("source", SOURCES)
def test_stop_while_the_resumed_walk_searches(world: CoreWorld, source: str) -> None:
    """The core mapper holds the search, so the walk never goes on."""
    waiting_resume(world)
    reply(world)
    sent = list(world.mud)
    world.client.clear()
    stop(world, source)
    assert "there is nothing to stop" not in world.client
    world.search()
    assert world.mud == sent


def test_an_unanswered_stop_forgets_the_waiting_resume(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The timeout removes the record."""
    waiting_resume(world)
    world.run("stop", monkeypatch)
    assert world.core.travels == {}


@pytest.mark.parametrize("end", ["disconnect", "unload"])
@pytest.mark.parametrize("what", ["walking", "grid"])
def test_clean_up_without_the_core_travel_apis(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, what: str, end: str
) -> None:
    """A core mapper that is gone does not stop the clean-up."""
    start(world, monkeypatch, what)
    world.missing.update({"travel.set", "travel.clear"})
    if end == "disconnect":
        world.disconnect()
    else:
        world.plugin._phook_uninitialize()
    assert world.plugin._speedwalk is None
    assert world.plugin._grid is None


def test_resume_walks_on_after_stop(world: CoreWorld) -> None:
    """The stopped walk is still core's to resume."""
    world.type_line("walkto 3")
    world.search()
    stop(world)
    reply(world)
    sent = len(world.mud)
    world.type_line("resume")
    world.search()
    assert len(world.mud) > sent


def test_a_resume_with_no_path_starts_no_fallback(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A failed resume leaves the walk stopped."""
    world.move("100")
    world.core._api_exit_add("100", "e", "101")
    world.type_line("walkto 101")
    world.search()
    stop(world)
    reply(world)
    world.core._api_exit_remove("100", "e")
    sent = list(world.mud)
    world.type_line("resume")
    world.search()
    world.run("grid", monkeypatch)
    assert "walk_failed" in world.events
    assert world.plugin._grid_target is None
    assert world.mud == sent


def test_the_recall_goto_keeps_its_speedwalk(world: CoreWorld) -> None:
    """The goto of the speedwalk's own recall leg does not cancel it; another goto does."""
    recall_speedwalk(world)
    assert "goto_started" in world.events
    assert world.plugin._speedwalk is not None
    assert world.core.travels == {PLUGIN_ID: "speedwalk of Kimr's Farm"}
    world.type_line("goto 3")
    world.search()
    assert world.plugin._speedwalk is None
    assert world.core.travels == {}


def test_travel_is_cleared_when_a_speedwalk_is_done(world: CoreWorld) -> None:
    """The record goes with the speedwalk."""
    walking_speedwalk(world)
    assert world.core.travels == {PLUGIN_ID: "speedwalk of Kimr's Farm"}
    for uid in ("1", "2"):
        world.move(uid)
    assert world.plugin._speedwalk is None
    assert world.core.travels == {}


@pytest.mark.parametrize("end", ["refused", "timeout", "disconnect", "unload"])
def test_travel_is_cleared_when_a_speedwalk_ends(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, end: str
) -> None:
    """A refusal, a timeout, a disconnect and an unload all forget the record."""
    walking_speedwalk(world)
    assert world.core.travels
    if end == "refused":
        world.plugin._speedwalk_line("Alas, you cannot go that way.")
    elif end == "timeout":
        world.run("speedwalk", monkeypatch)
    elif end == "disconnect":
        world.disconnect()
    else:
        world.plugin._phook_uninitialize()
    assert world.plugin._speedwalk is None
    assert world.core.travels == {}


def test_travel_is_cleared_when_a_speedwalk_hands_over(world: CoreWorld) -> None:
    """The goto that ends the walk is core's own."""
    world.move(AYLOR_RECALL_UID)
    assert world.plugin._api_speedwalk_goto("800")
    assert world.core.travels
    world.move("800")
    assert world.plugin._speedwalk is None
    assert world.core.travels == {}


@pytest.mark.parametrize("end", ["refused", "handover", "disconnect", "unload"])
def test_travel_is_cleared_when_a_grid_leg_ends(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, end: str
) -> None:
    """The record is set with the search and goes with the leg."""
    world.move("100")
    world.type_line("walkto 900")
    world.search()
    assert world.core.travels == {PLUGIN_ID: "grid walk to 900"}
    world.run("grid", monkeypatch)
    if end == "refused":
        world.plugin._grid_stop("refused")
    elif end == "handover":
        world.move("103")
    elif end == "disconnect":
        world.disconnect()
    else:
        world.plugin._phook_uninitialize()
    assert world.plugin._grid is None
    assert world.core.travels == {}


@pytest.mark.parametrize("failure", ["no goals", "moved"])
def test_travel_is_cleared_when_a_grid_search_fails(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch, failure: str
) -> None:
    """A search that starts no leg forgets the record."""
    world.move("100")
    if failure == "no goals":
        world.core._api_exit_remove("103", "u")
    world.type_line("walkto 900")
    world.search()
    assert world.core.travels
    if failure == "moved":
        world.move("101")
    world.run("grid", monkeypatch)
    assert world.plugin._grid is None
    assert world.core.travels == {}


def test_stop_during_a_grid_search_sends_nothing(
    world: CoreWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The search is cancelled before its first move."""
    world.move("100")
    world.type_line("walkto 900")
    world.search()
    stop(world)
    world.run("grid", monkeypatch)
    assert world.mud == []
    assert world.plugin._grid is None


def test_a_stop_for_help_leaves_the_leg(world: CoreWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    """``stop -h`` stops nothing."""
    grid_leg(world, monkeypatch)
    world.type_line("stop -h")
    assert world.plugin._grid is not None
    assert world.core.travels == {PLUGIN_ID: "grid walk to 900"}
    assert world.mud == ["e"]


@pytest.mark.parametrize("name", ["Bad\x1bName\n", "x" * 400])
def test_the_label_is_always_accepted(world: CoreWorld, name: str) -> None:
    """Control characters are dropped and a long label is cut to what core takes."""
    world.move(AYLOR_RECALL_UID)
    entry: dict[str, Any] = {"name": name, "keyword": "kimr", "route": ["run 2s"], "note": ""}
    world.plugin.speedwalks["entries"] = {"kimr": entry}
    assert world.plugin._api_speedwalk_run("kimr")
    label = world.core.travels[PLUGIN_ID]
    assert label.isprintable()
    assert len(label) <= 200
    assert label.startswith("speedwalk of ")
