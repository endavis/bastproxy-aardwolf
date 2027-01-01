"""Tests for the not-ready stop of a walk (#361), on made-up lines and steps."""

import asyncio
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from test_mapper_plugin import Env, make

from aardwolf.mapper.libs import (
    EVENT_GMCP_WRONGDIR,
    GRID_REFUSAL_REGEX,
    NOT_READY_BY_NAME,
    NOT_READY_LINES,
    STOP_REPLY_REGEX,
    not_ready_message,
)

MAPPER = "plugins.client.mapper"
DOORS = "plugins.aardwolf.mapper.doors"
STOP_GROUP = "plugins.aardwolf.mapper.stop"
TIMEOUT = "aardwolf.mapper.plugin._mapper.STOP_REPLY_TIMEOUT"

SAMPLES = {
    "notready_locked": "The door is locked.",
    "notready_balance": "You are regaining balance and are unable to move.",
    "notready_drunk": "You fumble about drunkenly.",
    "notready_standing": "You must be standing first.",
    "notready_water": "You need to use a boat, fly, or swim underwater to go there.",
    "notready_sitting": "You can't go north while sitting.",
    "notready_asleep": "You dream about a green field.",
    "notready_noexit": "There is no exit in that direction.",
    "notready_alas": "Alas, you cannot go that way.",
}


@pytest.fixture
def run(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Env]:
    """A loaded plugin walking one plain step, with the door triggers on."""
    env = make(monkeypatch, tmp_path, {})
    walking(env, assumed=False)
    yield env
    for task in env.fake.tasks:
        task.close()


def walking(env: Env, *, assumed: bool) -> None:
    """Put the core walk on one step and turn the walk triggers on."""
    step: dict[str, Any] = {"dir": "e", "fromuid": "1", "touid": "2"}
    if assumed:
        step["assumed"] = True
    env.fake.walk_state = {"state": "walking", "steps": [step], "index": 0}
    env.plugin._doors(True)


def line(env: Env, name: str) -> None:
    """The MUD sends the line of a trigger."""
    env.fake.record = {"trigger_name": name}
    env.fake.trigger_regs[name]()


def reply(env: Env, text: str = "-- Input Cancelled --") -> None:
    """The MUD answers the stop."""
    assert re.match(STOP_REPLY_REGEX, text)
    env.fake.record = {"trigger_name": "stop_reply"}
    env.fake.trigger_regs["stop_reply"]()


def pre_step(env: Env, walk_id: int) -> None:
    """The core asks for the pre-step commands of a step of a numbered walk."""
    env.fake.callbacks["step"]({"dir": "e", "fromuid": "1", "touid": "2", "walk_id": walk_id})


def claim(env: Env) -> bool:
    """Return the auto-resume claim, read through a call so a test's own checks do not narrow it."""
    return env.plugin._resume_claim


def held_walk(env: Env) -> object:
    """Return the held walk chunks, read through a call so a test's own set does not narrow it."""
    return env.plugin._held_walk


def last_message(env: Env) -> str:
    """Return the last client line."""
    return env.sent[-1][0]


# libs


@pytest.mark.parametrize(("name", "text"), list(SAMPLES.items()))
def test_every_line_matches_its_sample(name: str, text: str) -> None:
    """Each trigger regex matches its made-up sample line and the table has all nine."""
    assert re.search(NOT_READY_BY_NAME[name].regex, text)
    assert len(NOT_READY_LINES) == len(SAMPLES) == 9


def test_regexes_are_anchored_like_the_original() -> None:
    """The original lines match the whole line; only the asleep line is a prefix."""
    assert not re.search(NOT_READY_BY_NAME["notready_locked"].regex, "The door is locked and more")
    assert not re.search(NOT_READY_BY_NAME["notready_sitting"].regex, "You can't x while standing.")
    assert re.search(NOT_READY_BY_NAME["notready_asleep"].regex, "You dream about nothing")
    assert NOT_READY_BY_NAME["notready_alas"].regex == GRID_REFUSAL_REGEX


def test_stop_reply_regex_has_both_replies() -> None:
    """Both replies of the original end the wait."""
    assert re.match(STOP_REPLY_REGEX, "-- Input Cancelled --")
    assert re.match(STOP_REPLY_REGEX, "There are no commands in your queue to cancel.")
    assert not re.match(STOP_REPLY_REGEX, "Input Cancelled")


def test_actions_and_flags() -> None:
    """Only asleep wakes, standing and sitting stand, no-exit and Alas are no-exit lines."""
    actions = {e.name: e.action for e in NOT_READY_LINES if e.action}
    assert actions == {
        "notready_standing": "stand",
        "notready_sitting": "stand",
        "notready_asleep": "wake",
    }
    assert {e.name for e in NOT_READY_LINES if e.no_exit} == {
        "notready_noexit",
        "notready_alas",
    }


def test_message_variants() -> None:
    """The message says what stopped the run and what happens next."""
    assert not_ready_message("asleep", "wake", False) == (
        "Mapper: stopped, asleep; waking up and resuming"
    )
    assert not_ready_message("sitting", "stand", False) == (
        "Mapper: stopped, sitting; standing up and resuming"
    )
    assert not_ready_message("sitting", "stand", True) == (
        "Mapper: stopped, sitting again; not resuming twice, #bp.client.mapper.resume continues"
    )
    assert not_ready_message("regaining balance", None, False) == (
        "Mapper: stopped, regaining balance; #bp.client.mapper.resume continues"
    )


# stop only


@pytest.mark.parametrize(
    "name",
    ["notready_locked", "notready_balance", "notready_drunk", "notready_water"],
)
def test_stop_only_lines_stop_without_resume(run: Env, name: str) -> None:
    """A line without an action stops the walk, sends one stop and does not resume."""
    line(run, name)
    assert run.fake.cleared == [f"not ready: {NOT_READY_BY_NAME[name].reason}"]
    assert run.fake.mud == [["stop"]]
    assert "continues" in last_message(run)
    reply(run)
    assert run.fake.mud == [["stop"]]
    assert run.fake.ran == []


def test_door_is_locked_stops_without_resume(run: Env) -> None:
    """The bare locked line stops the walk and does not resume."""
    line(run, "notready_locked")
    reply(run)
    assert run.fake.cleared == ["not ready: a door is locked"]
    assert run.fake.ran == []


def test_balance_line_stops_without_resume(run: Env) -> None:
    """Regaining balance stops, reports and never resumes."""
    line(run, "notready_balance")
    reply(run)
    assert "regaining balance" in last_message(run)
    assert run.fake.ran == []


def test_drunk_line_stops_without_resume(run: Env) -> None:
    """Drunkenness stops, reports and never resumes."""
    line(run, "notready_drunk")
    reply(run)
    assert "too drunk" in last_message(run)
    assert run.fake.ran == []


def test_water_line_stops_without_resume(run: Env) -> None:
    """The water line stops, reports and never resumes."""
    line(run, "notready_water")
    reply(run)
    assert "boat" in last_message(run)
    assert run.fake.ran == []


def test_no_exit_line_stops_without_resume(run: Env) -> None:
    """No exit in that direction stops a plain step and never resumes."""
    line(run, "notready_noexit")
    reply(run)
    assert run.fake.cleared == ["not ready: no exit that way"]
    assert run.fake.ran == []


def test_alas_line_stops_without_resume(run: Env) -> None:
    """Alas stops a plain step and never resumes."""
    line(run, "notready_alas")
    reply(run)
    assert run.fake.cleared == ["not ready: cannot go that way"]
    assert run.fake.ran == []


def test_no_exit_on_assumed_step_is_left_to_reroute(run: Env) -> None:
    """On an assumed continent step the no-exit line is left to the refusal reroute."""
    walking(run, assumed=True)
    line(run, "notready_noexit")
    assert run.fake.cleared == []
    assert run.fake.mud == []


def test_alas_on_assumed_step_is_left_to_reroute(run: Env) -> None:
    """On an assumed continent step Alas is left to the refusal reroute."""
    walking(run, assumed=True)
    line(run, "notready_alas")
    assert run.fake.cleared == []
    assert run.fake.mud == []
    assert run.fake.refusals == []


# wake and stand


def test_standing_line_stands_and_resumes(run: Env) -> None:
    """The standing line stops, then stands up and runs the core resume once."""
    line(run, "notready_standing")
    assert last_message(run) == "Mapper: stopped, not standing; standing up and resuming"
    assert run.fake.mud == [["stop"]]
    reply(run)
    assert run.fake.mud == [["stop"], ["stand"]]
    assert run.fake.ran == [(MAPPER, "resume", "")]
    assert last_message(run) == "finding a path"


def test_sitting_line_stands_and_resumes(run: Env) -> None:
    """The sitting line stands up and resumes."""
    line(run, "notready_sitting")
    reply(run)
    assert run.fake.mud == [["stop"], ["stand"]]
    assert run.fake.ran == [(MAPPER, "resume", "")]


def test_asleep_line_wakes_and_resumes(run: Env) -> None:
    """The dreaming line wakes the character and resumes."""
    line(run, "notready_asleep")
    assert last_message(run) == "Mapper: stopped, asleep; waking up and resuming"
    reply(run, "There are no commands in your queue to cancel.")
    assert run.fake.mud == [["stop"], ["wake"]]
    assert run.fake.ran == [(MAPPER, "resume", "")]


def test_repeat_after_auto_resume_stops_and_reports(run: Env) -> None:
    """After the one auto resume ran, the same run stops and reports without resuming again."""
    pre_step(run, 1)
    line(run, "notready_sitting")
    reply(run)
    pre_step(run, 2)  # the resumed walk
    walking(run, assumed=False)
    line(run, "notready_sitting")
    assert "again; not resuming twice" in last_message(run)
    reply(run)
    assert run.fake.mud == [["stop"], ["stand"], ["stop"]]
    assert len(run.fake.ran) == 1


def test_asleep_then_sitting_in_same_run_does_not_resume_twice(run: Env) -> None:
    """A second line before the resumed walk's first step sees the pending claim."""
    pre_step(run, 1)
    line(run, "notready_asleep")
    reply(run)
    walking(run, assumed=False)
    line(run, "notready_sitting")
    assert "not resuming twice" in last_message(run)
    reply(run)
    assert len(run.fake.ran) == 1
    assert run.fake.mud == [["stop"], ["wake"], ["stop"]]


def test_new_goto_rearms_auto_resume(run: Env) -> None:
    """A new walk that was not resumed by us may auto resume again."""
    pre_step(run, 1)
    line(run, "notready_sitting")
    reply(run)
    pre_step(run, 2)
    pre_step(run, 3)  # a new walk nobody claimed
    walking(run, assumed=False)
    line(run, "notready_sitting")
    assert "standing up and resuming" in last_message(run)
    reply(run)
    assert len(run.fake.ran) == 2


def test_typed_command_clears_pending_claim(run: Env) -> None:
    """A typed walk command re-arms the resume, also while the claim is waiting."""
    pre_step(run, 1)
    line(run, "notready_sitting")
    reply(run)
    run.fake.record = {"plugin_id": MAPPER, "command": "next", "args": ""}
    run.plugin._eventcb_args_modify()
    pre_step(run, 2)
    walking(run, assumed=False)
    line(run, "notready_sitting")
    assert "standing up and resuming" in last_message(run)


def test_failed_resume_clears_the_claim(run: Env) -> None:
    """A resume the core refused leaves the next stop free to resume."""
    run.fake.run_result = (False, ["there is nothing to resume"])
    line(run, "notready_sitting")
    reply(run)
    assert last_message(run) == "there is nothing to resume"
    assert run.plugin._resume_claim is False
    walking(run, assumed=False)
    line(run, "notready_sitting")
    assert "standing up and resuming" in last_message(run)


def test_walk_failed_clears_the_claim(run: Env) -> None:
    """A walk_failed after the resume drops the claim."""
    line(run, "notready_sitting")
    reply(run)
    assert run.plugin._resume_claim is True
    run.fake.record = {"target": "900", "reason": "no path"}
    run.plugin._eventcb_walk_failed()
    assert run.plugin._resume_claim is False


# the stop in flight


def test_second_line_in_flight_sends_no_second_stop(run: Env) -> None:
    """While a stop waits for its reply, another line sends nothing."""
    line(run, "notready_drunk")
    walking(run, assumed=False)
    line(run, "notready_balance")
    assert run.fake.mud == [["stop"]]
    assert len(run.fake.cleared) == 1


def test_cancelled_reply_ends_flight(run: Env) -> None:
    """The cancelled reply ends the wait and turns the reply trigger off."""
    line(run, "notready_drunk")
    assert run.fake.groups[STOP_GROUP] is True
    reply(run, "-- Input Cancelled --")
    assert run.plugin._stop_flight is None
    assert run.fake.groups[STOP_GROUP] is False


def test_no_commands_reply_ends_flight(run: Env) -> None:
    """The empty-queue reply ends the wait too."""
    line(run, "notready_drunk")
    reply(run, "There are no commands in your queue to cancel.")
    assert run.plugin._stop_flight is None


def test_stop_without_reply_times_out_without_resume(
    run: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With no reply the wait ends after the timeout and nothing resumes."""
    monkeypatch.setattr(TIMEOUT, 0)
    line(run, "notready_sitting")
    run.run_tasks()
    assert run.plugin._stop_flight is None
    assert run.fake.ran == []
    assert run.fake.mud == [["stop"]]


def test_stale_timeout_does_nothing(run: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    """A timeout of an earlier stop does not end a newer one."""
    monkeypatch.setattr(TIMEOUT, 0)
    line(run, "notready_drunk")
    old = run.fake.tasks.pop(0)
    reply(run)
    walking(run, assumed=False)
    line(run, "notready_drunk")
    asyncio.run(old)
    assert run.plugin._stop_flight is not None
    for task in run.fake.tasks:
        task.close()


def test_disconnect_ends_flight(run: Env) -> None:
    """A disconnect forgets the stop in flight and the claim."""
    line(run, "notready_sitting")
    run.plugin._eventcb_disconnect()
    assert run.plugin._stop_flight is None
    assert run.fake.groups[STOP_GROUP] is False
    assert run.fake.mud == [["stop"]]


# the triggers


def test_triggers_off_outside_a_walk(run: Env) -> None:
    """The lines are read only while a walk walks: walk_done turns their group off."""
    assert run.fake.groups[DOORS] is True
    run.plugin._eventcb_walk_done()
    assert run.fake.groups[DOORS] is False


def test_line_ignored_when_nothing_runs(run: Env) -> None:
    """With no walk and no goto route a line does nothing."""
    run.fake.walk_state = {"state": "idle", "steps": [], "index": 0}
    line(run, "notready_drunk")
    assert run.fake.mud == []
    assert run.fake.cleared == []
    assert run.sent == []


def test_goto_route_is_dropped_and_stopped(run: Env) -> None:
    """With a goto route read but no walk, the queued chunks go and a stop is sent."""
    run.fake.walk_state = {"state": "idle", "steps": [], "index": 0}
    run.plugin._route = [{"fromuid": "1", "touid": "2", "dir": "e"}]
    run.plugin._held_walk = ([], run.plugin._send_token)
    token = run.plugin._send_token
    line(run, "notready_drunk")
    assert run.plugin._route == []
    assert held_walk(run) is None
    assert run.plugin._send_token == token + 1
    assert run.fake.cleared == []
    assert run.fake.mud == [["stop"]]


def test_notready_triggers_are_added_once_in_the_doors_group(run: Env) -> None:
    """The nine triggers are added on the first walk step only."""
    run.plugin._doors(True)
    run.plugin._doors(True)
    added = [name for name, _ in run.fake.trigger_adds if name.startswith("notready_")]
    assert added == [e.name for e in NOT_READY_LINES]


# the original's other cancel_speedwalk callers (#361): mapper stop and room.wrongdir


def typed_stop(env: Env) -> None:
    """The user types the core mapper stop command."""
    # the core stops its walk itself, then raises travel_stopped and no args event
    walking = env.fake.walk_state["state"] == "walking"
    if walking:
        env.fake.walk_state = {**env.fake.walk_state, "state": "stopped"}
    env.fake.record = {
        "walk": "9" if walking else None,
        "goto": "9" if env.plugin._route else None,
    }
    env.plugin._eventcb_travel_stopped()


def test_typed_stop_sends_stop_to_the_mud_during_a_walk(run: Env) -> None:
    """mapper stop clears the MUD's queue; the core stop command clears the walk itself."""
    typed_stop(run)
    assert run.fake.mud == [["stop"]]
    assert run.fake.cleared == []
    assert run.sent == []
    reply(run)
    assert run.fake.mud == [["stop"]]
    assert run.fake.ran == []


def test_typed_stop_drops_a_goto_route_and_sends_stop(run: Env) -> None:
    """With only a goto route read, mapper stop drops the queued chunks and sends stop."""
    run.fake.walk_state = {"state": "idle", "steps": [], "index": 0}
    run.plugin._route = [{"fromuid": "1", "touid": "2", "dir": "e"}]
    run.plugin._held_walk = ([], run.plugin._send_token)
    typed_stop(run)
    assert run.plugin._route == []
    assert held_walk(run) is None
    assert run.fake.mud == [["stop"]]


def test_typed_stop_when_idle_sends_nothing(run: Env) -> None:
    """Like the original, mapper stop sends nothing when no run is going."""
    run.fake.walk_state = {"state": "idle", "steps": [], "index": 0}
    typed_stop(run)
    assert run.fake.mud == []


def test_typed_stop_does_not_double_the_stop_in_flight(run: Env) -> None:
    """A stop already in flight is not sent again."""
    line(run, "notready_drunk")
    typed_stop(run)
    assert run.fake.mud == [["stop"]]


def test_wrongdir_event_stops_without_resume(run: Env) -> None:
    """room.wrongdir stops the run and sends stop once, and never resumes."""
    run.plugin._eventcb_wrongdir()
    assert run.fake.cleared == ["not ready: the MUD says the last move went the wrong way"]
    assert run.fake.mud == [["stop"]]
    assert last_message(run) == (
        "Mapper: stopped, the MUD says the last move went the wrong way; "
        "#bp.client.mapper.resume continues"
    )
    reply(run)
    assert run.fake.mud == [["stop"]]
    assert run.fake.ran == []


def test_wrongdir_event_is_registered(run: Env) -> None:
    """The handler listens to the GMCP room.wrongdir event."""
    assert EVENT_GMCP_WRONGDIR == "ev_libs.net.mud_gmcp_room.wrongdir"
    registrations = getattr(run.plugin._eventcb_wrongdir, "event_registration", [])
    assert [r["event_name"] for r in registrations] == [EVENT_GMCP_WRONGDIR]


def test_wrongdir_event_ignored_when_nothing_runs(run: Env) -> None:
    """room.wrongdir outside a run does nothing."""
    run.fake.walk_state = {"state": "idle", "steps": [], "index": 0}
    run.plugin._eventcb_wrongdir()
    assert run.fake.mud == []
    assert run.sent == []


def test_typed_command_cancels_a_pending_auto_resume(run: Env) -> None:
    """A typed stop or goto while the stop is unanswered cancels the stand and the resume."""
    line(run, "notready_sitting")
    typed_stop(run)
    reply(run)
    assert run.fake.mud == [["stop"]]
    assert run.fake.ran == []


CLAIM_TIMEOUT = "aardwolf.mapper.plugin._mapper.RESUME_CLAIM_TIMEOUT"


def test_resume_that_starts_no_walk_ends_the_claim(
    run: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A resume that raises no step (already there, no path) does not mark the next walk."""
    monkeypatch.setattr(CLAIM_TIMEOUT, 0)
    monkeypatch.setattr(TIMEOUT, 0)
    line(run, "notready_sitting")
    reply(run)
    assert claim(run) is True
    run.run_tasks()
    assert claim(run) is False
    pre_step(run, 9)
    assert run.plugin._resumed_id is None
    walking(run, assumed=False)
    line(run, "notready_sitting")
    assert "standing up and resuming" in last_message(run)


def test_claim_timeout_after_a_step_does_nothing(run: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    """When the resumed walk gave its first step, the timeout leaves the resumed id alone."""
    monkeypatch.setattr(CLAIM_TIMEOUT, 0)
    monkeypatch.setattr(TIMEOUT, 0)
    line(run, "notready_sitting")
    reply(run)
    pre_step(run, 9)
    run.run_tasks()
    assert run.plugin._resumed_id == 9
    walking(run, assumed=False)
    line(run, "notready_sitting")
    assert "not resuming twice" in last_message(run)


@pytest.mark.parametrize("args", ["-h", "--bogus", "extra"])
def test_typed_stop_with_arguments_sends_nothing(run: Env, args: str) -> None:
    """The core stop command takes no argument, so help or a typo sends no stop."""
    run.fake.record = {"plugin_id": MAPPER, "command": "stop", "args": args}
    run.plugin._eventcb_args_modify()
    assert run.fake.mud == []
    assert run.plugin._stop_flight is None
