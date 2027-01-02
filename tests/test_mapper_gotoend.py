"""Tests for the echo that ends a goto (#470), on made-up steps and rooms.

The run APIs of the core mapper are bound to its real ``Runs``, so runs are counted as the core
counts them.
"""

import asyncio
import re
from collections.abc import Callable, Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any

import pytest
from test_mapper_plugin import (
    DOOR_N,
    PLUGIN_ID,
    PORTAL_STEP,
    ROOM_B,
    Env,
    FakeApi,
    build,
    goto,
    stock_eq,
)

from aardwolf.mapper.libs import (
    EVENT_GOTO_STARTED,
    GOTO_END_REGEX,
    GOTO_END_TRIGGER,
    GOTO_WAIT_REGEX,
    GOTO_WAIT_TRIGGER,
    STOP_REPLY_REGEX,
    goto_end_command,
)

if TYPE_CHECKING:
    from bastproxy.plugins.client.mapper.libs._runs import Runs

MAPPER = "plugins.client.mapper"
STOP_GROUP = "plugins.aardwolf.mapper.stop"
REPLIES = ("-- Input Cancelled --", "There are no commands in your queue to cancel.")
LOAD = "0123abcd"
DOOR_STEPS: tuple[dict[str, Any], ...] = ({"fromuid": "1235", "dir": "e"}, DOOR_N)
WAIT_STEP: dict[str, Any] = {"fromuid": "1", "dir": "open gate;wait(2);north"}


class GotoApi(FakeApi):
    """The fake API with the run APIs of the core mapper bound to its ``Runs``."""

    def __init__(self, runs: "Runs") -> None:
        super().__init__()
        self.runs = runs
        self.ids: list[str | None] = []
        self.ends: list[tuple[int, bool]] = []
        self.options: dict[str, dict[str, object]] = {}

    def _end_set(self, owner: str, walk_id: int) -> bool:
        ended = self.runs.finished(owner, walk_id)
        self.ends.append((walk_id, ended))
        return ended

    def _running_set(self, owner: str, running: bool) -> bool:
        new = self.runs.set_running(owner, running, moving=True)
        if new:
            self.ids.append(self.runs.id)
        return new

    def _trigger_add(self, name: str, regex: str, **kwargs: object) -> SimpleNamespace:
        self.options[name] = kwargs
        return super()._trigger_add(name, regex, **kwargs)

    def __call__(self, name: str) -> Callable[..., Any]:
        """Return the fake for an API name."""
        bound: dict[str, Callable[..., Any]] = {
            f"{MAPPER}:goto.end.register": self.runs.register,
            f"{MAPPER}:goto.end.unregister": self.runs.unregister,
            f"{MAPPER}:goto.end.set": self._end_set,
            f"{MAPPER}:character.running.set": self._running_set,
        }
        if name not in bound:
            return super().__call__(name)

        def record(*args: object) -> object:
            self.calls.append((name, args, {}))
            return bound[name](*args)

        return record


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Env]:
    """A loaded plugin for a character below the level that needs ``echo self``."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from bastproxy.plugins.client.mapper.libs._runs import Runs

    fake = GotoApi(Runs())
    fake.gmcp["char.status.level"] = 100
    sent: list[list[str]] = []
    plugin = build(fake, sent)
    plugin._phook_goto_end()
    plugin._goto_load = LOAD
    made = Env(plugin, fake, sent)
    yield made
    for task in fake.tasks:
        task.close()


@pytest.fixture
def delays(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Make asyncio.sleep return at once and record the delays."""
    seen: list[float] = []

    async def fake_sleep(delay: float, result: object = None) -> None:
        seen.append(delay)

    monkeypatch.setattr(asyncio, "sleep", fake_sleep)
    return seen


def api(env: Env) -> GotoApi:
    """Return the fake with its runs."""
    assert isinstance(env.fake, GotoApi)
    return env.fake


def send_goto(env: Env, walk_id: int, *steps: dict[str, Any]) -> None:
    """Send a goto as the core mapper does: build it, send it, then raise ``goto_started``."""
    commands = goto(env, walk_id, *steps)
    if commands:
        env.fake.mud.append(commands)
    api(env).runs.started(walk_id)
    env.fake.record = {"walk_id": walk_id, "step_count": len(steps)}
    env.plugin._eventcb_goto_started()


def echo(walk_id: int, command: str = "echo") -> list[str]:
    """Return the send of the marker echo of a goto."""
    return [f"{command} {{bastproxy goto {LOAD} {walk_id}}}"]


def echoes(env: Env) -> list[list[str]]:
    """Return the echo sends, in order."""
    return [sent for sent in env.fake.mud if sent[0].startswith("echo")]


def come_back(env: Env, walk_id: int, *, load: str = LOAD, prefix: str = "") -> None:
    """The MUD answers an echo."""
    match = re.match(GOTO_END_REGEX, f"{prefix}{{bastproxy goto {load} {walk_id}}}")
    assert match is not None
    env.fake.record = {"trigger_name": GOTO_END_TRIGGER, "matches": match.groupdict()}
    env.fake.trigger_regs[GOTO_END_TRIGGER]()


def wait_echo(number: int) -> list[str]:
    """Return the send of the marker echo before a wait."""
    return [f"echo {{bastproxy wait {LOAD} {number}}}"]


def pass_wait(env: Env, number: int = 1) -> None:
    """Run up to a wait, answer its marker echo, and run the rest."""
    asyncio.run(env.fake.tasks.pop(0))
    env.fake.tasks.pop().close()  # the timer of the marker
    match = re.match(GOTO_WAIT_REGEX, f"{{bastproxy wait {LOAD} {number}}}")
    assert match is not None
    env.fake.record = {"trigger_name": GOTO_WAIT_TRIGGER, "matches": match.groupdict()}
    env.fake.trigger_regs[GOTO_WAIT_TRIGGER]()
    env.run_tasks()


def reply(env: Env, text: str = REPLIES[0]) -> None:
    """The MUD says its queue was cancelled."""
    assert re.match(STOP_REPLY_REGEX, text)
    env.fake.record = {"trigger_name": "stop_reply"}
    env.fake.trigger_regs["stop_reply"]()


def line(env: Env, name: str) -> None:
    """The MUD sends the line of a trigger."""
    env.fake.record = {"trigger_name": name}
    env.fake.trigger_regs[name]()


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


def new_run_after(env: Env) -> bool:
    """The game reports a stop and a start of running; return True when that is a new run."""
    before = len(api(env).ids)
    env.char_status(3)
    env.char_status(12)
    return len(api(env).ids) > before


def test_the_hook_registers_and_hides_the_marker(env: Env) -> None:
    """The plugin reports ends, and the marker line is omitted before other triggers see it."""
    assert env.fake.called(f"{MAPPER}:goto.end.register") == [(PLUGIN_ID,)]
    assert (GOTO_END_TRIGGER, GOTO_END_REGEX) in env.fake.trigger_adds
    assert api(env).options[GOTO_END_TRIGGER] == {
        "omit": True,
        "priority": 1,
        "stopevaluating": True,
    }


def test_the_goto_event_is_registered() -> None:
    """The handler listens to the core mapper's goto_started event."""
    assert EVENT_GOTO_STARTED == "ev_plugins.client.mapper_goto_started"


@pytest.mark.parametrize(
    ("level", "command"),
    [
        (1, "echo"),
        (201, "echo"),
        (202, "echo self"),
        ("210", "echo self"),
        (None, None),
        ("high", None),
    ],
)
def test_goto_end_command(level: object, command: str | None) -> None:
    """The form of echo follows the level; an unknown level gives no echo."""
    expected = None if command is None else f"{command} {{bastproxy goto {LOAD} 7}}"
    assert goto_end_command(level, LOAD, 7) == expected


@pytest.mark.parametrize("prefix", ["", "Tester echo> ", "*[AFK]* Tester echo> "])
def test_the_regex_takes_both_forms(prefix: str) -> None:
    """The plain marker and the ``echo self`` answer match."""
    match = re.match(GOTO_END_REGEX, f"{prefix}{{bastproxy goto {LOAD} 7}}")
    assert match is not None
    assert match.groupdict() == {"load": LOAD, "walk": "7"}


@pytest.mark.parametrize(
    "text",
    [
        "Tester says '{bastproxy goto 0123abcd 7}'",
        "x {bastproxy goto 0123abcd 7}",
        "{bastproxy goto 0123abcd 7} x",
        "{bastproxy goto 0123abc 7}",
        "{bastproxy goto 0123abcd x}",
    ],
)
def test_the_regex_refuses_other_lines(text: str) -> None:
    """Only a whole marker line matches."""
    assert re.match(GOTO_END_REGEX, text) is None


def test_the_level_picks_the_echo_at_send_time(env: Env) -> None:
    """A character from level 202 echoes to itself."""
    env.fake.gmcp["char.status.level"] = 210
    send_goto(env, 1, *DOOR_STEPS)
    assert echoes(env) == [echo(1, "echo self")]


def test_a_goto_through_a_door_is_one_run(env: Env) -> None:
    """One echo follows the commands; running counts again only after it is back."""
    send_goto(env, 1, *DOOR_STEPS)
    assert env.fake.mud == [["e", "open n", "n"], echo(1)]
    env.char_status(12)
    assert not new_run_after(env)
    assert api(env).ids == []
    come_back(env, 1)
    assert api(env).ends == [(1, True)]
    assert new_run_after(env)


def test_waits_hold_the_echo_to_the_end(env: Env, delays: list[float]) -> None:
    """No echo goes before the last chunk."""
    send_goto(env, 1, WAIT_STEP)
    assert env.fake.mud == [["open gate"]]
    pass_wait(env)
    assert env.fake.mud == [["open gate"], wait_echo(1), ["north"], echo(1)]
    assert delays == [2.0]


def test_a_door_after_a_wait_waits_with_it(env: Env, delays: list[float]) -> None:
    """A door after a waiting custom exit is opened after the wait; the goto has one echo."""
    send_goto(env, 1, WAIT_STEP, DOOR_N)
    pass_wait(env)
    assert env.fake.mud == [["open gate"], wait_echo(1), ["north"], ["open n"], ["n"], echo(1)]


def test_a_held_rest_behind_a_portal(env: Env) -> None:
    """The echo follows the rest that is sent after the landing."""
    stock_eq(env)
    send_goto(env, 1, PORTAL_STEP, {"fromuid": "1235", "dir": "e"}, DOOR_N)
    assert env.fake.mud == [["enter"]]
    env.move(ROOM_B)
    env.run_tasks()
    assert env.fake.mud == [["enter"], ["e"], ["open n"], ["n"], echo(1)]


def test_a_portal_as_the_last_step(env: Env) -> None:
    """The echo goes right after ``enter`` when the portal is the whole goto."""
    stock_eq(env)
    send_goto(env, 1, PORTAL_STEP)
    assert env.fake.mud == [["enter"], echo(1)]


def test_a_portal_at_the_end_of_a_path(env: Env) -> None:
    """A portal sent by a task is followed by the echo."""
    stock_eq(env)
    send_goto(env, 1, {"fromuid": "1", "dir": "n"}, PORTAL_STEP)
    assert env.fake.mud == [["n"]]
    env.run_tasks()
    assert env.fake.mud == [["n"], ["enter"], echo(1)]


def test_an_unusable_portal_first_sends_no_echo(env: Env) -> None:
    """Nothing was sent, so the end is reported directly."""
    send_goto(env, 1, PORTAL_STEP, {"fromuid": "1235", "dir": "e"})
    assert env.fake.mud == []
    assert api(env).ends == [(1, True)]
    assert new_run_after(env)


def test_an_unusable_portal_later_still_echoes(env: Env) -> None:
    """Commands sent before it may still be queued in the game."""
    send_goto(env, 1, {"fromuid": "1", "dir": "n"}, PORTAL_STEP, {"fromuid": "2", "dir": "e"})
    env.run_tasks()
    assert env.fake.mud == [["n"], echo(1)]


def test_a_refused_portal_echoes_once(env: Env) -> None:
    """The held rest is dropped and the goto gets its one echo."""
    stock_eq(env)
    send_goto(env, 1, PORTAL_STEP, {"fromuid": "1235", "dir": "e"})
    env.plugin._trigger_noportal()
    env.move(ROOM_B)
    env.run_tasks()
    assert echoes(env) == [echo(1)]
    assert env.fake.mud == [["enter"], echo(1)]


def test_a_refusal_after_the_echo_sends_no_second_one(env: Env) -> None:
    """The portal line may come after the echo was sent."""
    stock_eq(env)
    send_goto(env, 1, PORTAL_STEP)
    env.plugin._trigger_noportal()
    assert echoes(env) == [echo(1)]


def halt_not_ready(env: Env) -> None:
    line(env, "notready_balance")


def halt_wrongdir(env: Env) -> None:
    env.plugin._eventcb_wrongdir()


@pytest.mark.parametrize("halt", [halt_not_ready, halt_wrongdir, typed_stop])
def test_the_timeout_ends_a_stopped_goto(
    env: Env, delays: list[float], halt: Callable[[Env], None]
) -> None:
    """With no reply, only ``stop`` was sent and the timeout ends the goto."""
    send_goto(env, 1, WAIT_STEP)
    env.fake.mud.clear()
    halt(env)
    env.run_tasks()  # the dropped rest and the stop timeout
    assert env.fake.mud == [["stop"]]
    assert api(env).ends == [(1, True)]


@pytest.mark.parametrize("halt", [halt_not_ready, halt_wrongdir, typed_stop])
@pytest.mark.parametrize("text", REPLIES)
def test_the_reply_ends_a_stopped_goto(env: Env, halt: Callable[[Env], None], text: str) -> None:
    """The reply to the stop ends the goto, and running counts again."""
    send_goto(env, 1, {"fromuid": "1", "dir": "n"})
    env.fake.mud.clear()
    halt(env)
    assert api(env).ends == []
    reply(env, text)
    assert env.fake.mud == [["stop"]]
    assert api(env).ends == [(1, True)]
    assert new_run_after(env)
    assert env.fake.groups[STOP_GROUP] is False


def test_a_dropped_rest_is_not_echoed_while_a_stop_is_in_flight(env: Env) -> None:
    """A portal refusal behind a stop sends nothing more."""
    stock_eq(env)
    send_goto(env, 1, PORTAL_STEP, {"fromuid": "1235", "dir": "e"})
    line(env, "notready_balance")
    env.plugin._trigger_noportal()
    assert env.fake.mud == [["enter"], ["stop"]]


def test_the_end_comes_before_the_resume(env: Env) -> None:
    """The old goto ends first, and the resumed goto has an echo of its own."""
    send_goto(env, 1, {"fromuid": "1", "dir": "n"})
    line(env, "notready_standing")
    env.fake.mud.clear()
    reply(env)
    assert env.fake.mud == [["stand"]]
    names = [name for name, _, _ in env.fake.calls]
    assert names.index(f"{MAPPER}:goto.end.set") < names.index("plugins.core.commands:command.run")
    send_goto(env, 2, {"fromuid": "1", "dir": "n"})
    assert echoes(env) == [echo(2)]


def test_a_typed_game_stop_ends_the_goto_with_a_rest_waiting(env: Env, delays: list[float]) -> None:
    """The rest is still sent, but without a second end."""
    send_goto(env, 1, WAIT_STEP)
    assert env.fake.groups[STOP_GROUP] is True
    reply(env)
    assert api(env).ends == [(1, True)]
    assert env.fake.groups[STOP_GROUP] is False
    env.run_tasks()
    assert env.fake.mud == [["open gate"], ["north"]]


def test_the_stop_lines_are_read_only_while_awaited(env: Env) -> None:
    """The group is on while a goto is awaited and off after its end."""
    send_goto(env, 1, *DOOR_STEPS)
    assert env.fake.groups[STOP_GROUP] is True
    come_back(env, 1)
    assert env.fake.groups[STOP_GROUP] is False


def test_the_reply_to_an_old_stop_keeps_a_newer_goto(env: Env) -> None:
    """A goto started after the stop is not ended by its reply."""
    send_goto(env, 1, {"fromuid": "1", "dir": "n"})
    line(env, "notready_balance")
    send_goto(env, 2, {"fromuid": "1", "dir": "n"})
    reply(env)
    assert api(env).ends == []
    assert env.fake.groups[STOP_GROUP] is True


def test_late_and_foreign_echoes_end_nothing(env: Env) -> None:
    """An older goto's echo and another load's echo leave the goto awaited."""
    send_goto(env, 1, *DOOR_STEPS)
    send_goto(env, 2, *DOOR_STEPS)
    come_back(env, 1)
    come_back(env, 2, load="deadbeef")
    assert api(env).ends == [(1, False)]
    come_back(env, 2, prefix="Tester echo> ")
    assert api(env).ends == [(1, False), (2, True)]


def test_a_new_goto_drops_the_old_echo(env: Env, delays: list[float]) -> None:
    """The old goto's rest and echo are never sent."""
    send_goto(env, 1, WAIT_STEP)
    send_goto(env, 2, {"fromuid": "1", "dir": "s"})
    env.run_tasks()
    assert env.fake.mud == [["open gate"], ["s"], echo(2)]


def test_a_new_walk_drops_the_old_echo(env: Env, delays: list[float]) -> None:
    """A walk replaces the goto, and gets no echo."""
    send_goto(env, 1, WAIT_STEP)
    env.fake.walk_state = {"state": "walking", "steps": [], "index": 0}
    env.fake.callbacks["movement"]([{"fromuid": "1", "dir": "s", "walk_id": 2}])
    env.run_tasks()
    assert env.fake.mud == [["open gate"]]
    assert env.fake.groups[STOP_GROUP] is False


def fail_walk(env: Env) -> None:
    env.fake.record = {"reason": "no path"}
    env.plugin._eventcb_walk_failed()


def record_cexit(env: Env) -> None:
    env.fake.rooms["1234"] = {"uid": "1234", "name": "A Room", "area": "aylor", "flags": []}
    env.fake.current = "1234"
    env.fake.args = {
        "command": ["enter hole"],
        "level": 0,
        "timeout": 0,
        "touid": None,
        "fromuid": None,
    }
    assert env.plugin._command_cexit().success


def test_a_dropped_wait_still_ends_once(env: Env, delays: list[float]) -> None:
    """A failed walk drops the waiting commands, so the echo goes at once."""
    send_goto(env, 1, WAIT_STEP)
    fail_walk(env)
    env.run_tasks()
    assert echoes(env) == [echo(1)]
    assert ["north"] not in env.fake.mud


def test_a_cexit_stops_a_waiting_goto_first(env: Env, delays: list[float]) -> None:
    """A cexit sends one stop; the reply ends the goto once and the exit is tried."""
    send_goto(env, 1, WAIT_STEP)
    record_cexit(env)
    assert env.fake.mud.count(["stop"]) == 1
    assert ["enter hole"] not in env.fake.mud
    env.plugin._trigger_stop_reply()
    env.run_tasks()
    assert api(env).ends == [(1, True)]
    assert env.fake.mud.count(["stop"]) == 1
    assert echoes(env) == []
    assert ["north"] not in env.fake.mud
    assert env.fake.mud[-1] == ["enter hole"]


def test_a_walk_sends_no_echo(env: Env) -> None:
    """The core raises no goto_started for a walk."""
    env.fake.walk_state = {"state": "walking", "steps": [], "index": 0}
    env.fake.callbacks["movement"]([{"fromuid": "1", "dir": "n", "walk_id": 1}])
    fail_walk(env)
    env.run_tasks()
    assert env.fake.mud == []
    assert api(env).ends == []


@pytest.mark.parametrize("leave", ["_eventcb_disconnect", "_phook_uninitialize"])
def test_nothing_is_sent_after_a_disconnect_or_unload(
    env: Env, delays: list[float], leave: str
) -> None:
    """The goto is forgotten without an echo."""
    send_goto(env, 1, WAIT_STEP)
    getattr(env.plugin, leave)()
    env.run_tasks()
    assert env.fake.mud == [["open gate"]]
    assert api(env).ends == []


def test_unload_unregisters(env: Env) -> None:
    """The core mapper is told that ends are no longer reported."""
    env.plugin._phook_uninitialize()
    assert env.fake.called(f"{MAPPER}:goto.end.unregister") == [(PLUGIN_ID,)]


@pytest.mark.parametrize("level", [None, "high"])
def test_an_unknown_level_ends_the_goto_without_an_echo(env: Env, level: object) -> None:
    """The right form of echo is not known, so none is sent."""
    env.fake.gmcp["char.status.level"] = level
    send_goto(env, 1, *DOOR_STEPS)
    assert echoes(env) == []
    assert api(env).ends == [(1, True)]
