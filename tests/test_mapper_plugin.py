"""Tests for the Aardwolf mapper plugin, with a stubbed API."""

import asyncio
import os
from collections.abc import Callable, Coroutine, Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any, cast
from unittest.mock import MagicMock

import pytest
from mapper_support import FakeEq

import aardwolf
from aardwolf.mapper.libs import (
    ALL_LINES_ID,
    CEXIT_COLUMNS,
    CEXIT_MAX_TIMEOUT,
    CEXIT_MIN_TIMEOUT,
    CEXIT_TIMEOUT,
    DOOR_CLOSED_REGEX,
    DOOR_LOCKED_KEY_REGEX,
    DOOR_LOCKED_OTHER_REGEX,
    DOOR_WARDS_REGEX,
    EXITS_REGEX,
    NOPORTAL_REGEX,
    NORECALL_REGEX,
    PLACE_COLUMNS,
    PORTAL_COLUMNS,
    portal_marker,
)

if TYPE_CHECKING:
    from bastproxy.plugins.core.commands import CommandResult

    from aardwolf.mapper.plugin._mapper import MapperPlugin

PLUGIN_ID = "plugins.aardwolf.mapper"
MAPPER = "plugins.client.mapper"
SKILLS_AFFECTED = "plugins.aardwolf.skills:skill.is.affected"
DOORS_GROUP = f"{PLUGIN_ID}.doors"
WEB = "plugins.core.web"
ROOM_A: dict[str, Any] = {
    "num": 1234,
    "name": "@RA Room@w",
    "zone": "aylor",
    "terrain": "city",
    "details": "bank",
    "exits": {"n": 1235, "s": -1},
    "coord": {"id": 0, "x": 30, "y": 19, "cont": 0},
}
ROOM_B: dict[str, Any] = {**ROOM_A, "num": 1235, "exits": {"s": 1234}}
ROOM_C: dict[str, Any] = {**ROOM_A, "num": 1236, "zone": "other"}


class FakeApi:
    """A stand-in for the bastproxy API that records what the plugin calls."""

    def __init__(self) -> None:
        self.gmcp: dict[str, Any] = {}
        self.record: dict[str, Any] = {}
        self.calls: list[tuple[str, tuple[Any, ...], dict[str, Any]]] = []
        self.rooms: dict[str, dict[str, Any]] = {}
        self.areas: dict[str, dict[str, Any]] = {}
        self.trigger_adds: list[tuple[str, str]] = []
        self.trigger_regs: dict[str, Callable[..., Any]] = {}
        self.callbacks: dict[str, Callable[..., Any]] = {}
        self.map_display: dict[str, object] = {}
        self.kind_callbacks: dict[str, object] = {}
        self.current: str | None = None
        self.args: dict[str, Any] = {}
        self.tasks: list[Coroutine[Any, Any, None]] = []
        self.mud: list[list[str]] = []
        self.web = True
        self.eq = FakeEq()
        self.routes: dict[str, tuple[Callable[..., Any], str, list[dict[str, str]]]] = {}
        self.route_result: str | None = "/aardwolf/mapper"
        self.removed: list[str] = []
        self.hosted: list[tuple[str, Callable[..., Any]]] = []
        self.host_accepts = True
        self.settings: dict[str, Any] = {}
        self.validators: dict[str, Callable[..., Any]] = {}
        self.walk_state: dict[str, Any] = {"state": "idle", "steps": [], "index": 0}
        self.refusals: list[tuple[str, str]] = []
        self.groups: dict[str, bool] = {}
        self.skills_present = False
        self.pass_door = False
        self.paths: dict[tuple[str, str], dict[str, Any]] = {}
        self.walk_starts: list[tuple[str, bool, bool]] = []
        self.extra: dict[str, Callable[..., Any]] = {}
        self.actions: dict[str, tuple[Any, ...]] = {}
        self.exits: dict[str, list[dict[str, Any]]] = {}
        self.active = False
        self.types: dict[str, dict[str, Any]] = {}
        self.queued: list[str] = []
        self.started: list[str] = []
        self.finished: list[str] = []
        self.event_regs: dict[str, Callable[..., Any]] = {}
        self.batches: list[list[dict[str, Any]]] = []
        self.batch_refused = False
        self.state: dict[str, Any] = {}
        self.state_refused: set[str] = set()
        self.cleared: list[str] = []
        self.ran: list[tuple[str, str, str]] = []
        self.run_result: tuple[bool | None, list[str]] = (True, ["finding a path"])

    def _state_set(self, name: str, value: object) -> bool:
        if name in self.state_refused:
            return False
        self.state[name] = value
        return True

    def _state_remove(self, name: str) -> bool:
        return self.state.pop(name, None) is not None

    def _type_add(self, cmdtype: str, cmd: str, regex: str, **kwargs: object) -> None:
        self.types[cmdtype] = {"cmd": cmd, "regex": regex, **kwargs}

    def _trigger_unregister(self, trigger_id: str, func: Callable[..., Any]) -> bool:
        if self.trigger_regs.get(trigger_id) == func:
            del self.trigger_regs[trigger_id]
        return True

    def _batch_add(self, areas: list[dict[str, Any]], **kwargs: object) -> dict[str, int] | None:
        if self.batch_refused:
            return None
        self.batches.append(areas)
        for area in areas:
            self.areas[area["uid"]] = area
        return {"areas": len(areas)}

    def _room_list(self, area: str | None = None, **kwargs: object) -> list[dict[str, Any]]:
        return [r for r in self.rooms.values() if area is None or r.get("area") == area]

    def _walk_start(self, target: str, portals: bool = True, recalls: bool = True) -> bool:
        self.walk_starts.append((target, portals, recalls))
        return True

    def _walk_clear(self, reason: str = "stopped") -> bool:
        self.cleared.append(reason)
        self.walk_state = {**self.walk_state, "state": "stopped"}
        return True

    def _command_run(
        self, plugin_id: str, name: str, args: str = ""
    ) -> tuple[bool | None, list[str]]:
        self.ran.append((plugin_id, name, args))
        return self.run_result

    def _refusal(self, kind: str, command: str = "") -> bool:
        self.refusals.append((kind, command))
        return True

    def _route_add(
        self,
        owner: str,
        subpath: str,
        handler: Callable[..., Any],
        title: str,
        columns: list[dict[str, str]],
    ) -> str | None:
        self.routes[subpath] = (handler, title, columns)
        return self.route_result

    def called(self, name: str) -> list[tuple[Any, ...]]:
        """Return the arguments of each call of an API."""
        return [args for api, args, _ in self.calls if api == name]

    def __call__(self, name: str) -> Callable[..., Any]:
        """Return the fake for an API name."""

        def record(*args: object, **kwargs: object) -> object:
            self.calls.append((name, args, kwargs))
            return table[name](*args, **kwargs)

        table: dict[str, Callable[..., Any]] = {
            f"{MAPPER}:room.add": lambda room: True,
            f"{MAPPER}:room.get": lambda uid: self.rooms.get(uid),
            f"{MAPPER}:room.current.set": self._set_current,
            f"{MAPPER}:room.current.get": lambda: self.current,
            f"{MAPPER}:room.current.clear": self._clear_current,
            f"{MAPPER}:exit.add": self._exit_add,
            f"{MAPPER}:exit.remove": self._exit_remove,
            "libs.asynch:task.add": lambda coro, name: self.tasks.append(coro),
            "plugins.core.commands:command.current.args.get": lambda: self.args,
            "plugins.core.commands:command.add.for.plugin": self._host_add,
            "plugins.core.settings:setting.add": self._setting_add,
            "plugins.core.settings:setting.get": lambda pid, name: self.settings[name],
            f"{MAPPER}:area.add": lambda **kwargs: True,
            f"{MAPPER}:character.running.set": lambda owner, running: running,
            f"{MAPPER}:travel.hold.register": lambda owner, callback: None,
            f"{MAPPER}:travel.hold.unregister": lambda owner: None,
            f"{MAPPER}:map.batch.add": self._batch_add,
            "plugins.core.mudcmds:type.add": self._type_add,
            "plugins.core.mudcmds:command.queue": self.queued.append,
            "plugins.core.mudcmds:command.start": self.started.append,
            "plugins.core.mudcmds:command.finish": self.finished.append,
            "plugins.core.events:event.register": self.event_regs.__setitem__,
            "plugins.core.triggers:trigger.unregister": self._trigger_unregister,
            "libs.api:character.is.active": lambda: self.active,
            f"{MAPPER}:area.get": lambda uid: self.areas.get(uid),
            f"{MAPPER}:requirement.register": self._register("requirement"),
            f"{MAPPER}:requirement.unregister": lambda owner: None,
            f"{MAPPER}:movement.register": self._register("movement"),
            f"{MAPPER}:movement.unregister": lambda owner: None,
            f"{MAPPER}:goto.end.unregister": lambda owner: None,
            f"{MAPPER}:room.marker.register": self._register_extra("marker"),
            f"{MAPPER}:room.marker.unregister": lambda owner: None,
            f"{MAPPER}:room.kind.register": self.kind_callbacks.__setitem__,
            f"{MAPPER}:room.kind.unregister": lambda owner: None,
            f"{MAPPER}:exit.preference.register": self._register("preference"),
            f"{MAPPER}:exit.preference.unregister": lambda owner: None,
            f"{MAPPER}:terrain.color.register": self._register_extra("terrain"),
            f"{MAPPER}:terrain.color.unregister": lambda owner: None,
            "libs.api:api.exists": lambda name: (
                (self.web and name.startswith(WEB))
                or (self.eq.present and name in self.eq.table())
                or (self.skills_present and name == SKILLS_AFFECTED)
            ),
            f"{MAPPER}:walk.step.register": self._register("step"),
            f"{MAPPER}:walk.step.unregister": lambda owner: self.callbacks.pop("step", None),
            f"{MAPPER}:walk.get": lambda: self.walk_state,
            f"{MAPPER}:walk.refusal.set": self._refusal,
            f"{MAPPER}:walk.clear": self._walk_clear,
            f"{MAPPER}:travel.set": lambda owner, label: True,
            f"{MAPPER}:travel.clear": lambda owner: True,
            f"{MAPPER}:travel.destination.set": lambda uid, portals, recalls: True,
            "plugins.core.commands:command.run": self._command_run,
            f"{MAPPER}:room.list": self._room_list,
            f"{MAPPER}:exit.list": lambda uid: self.exits.get(uid, []),
            f"{MAPPER}:exit.extra.register": self._register_extra_exit,
            f"{MAPPER}:exit.extra.unregister": lambda owner: self.extra.pop(owner, None),
            f"{MAPPER}:room.action.register": self._register_action,
            f"{MAPPER}:room.action.unregister": lambda owner: self.actions.pop(owner, None),
            f"{MAPPER}:path.get": lambda start, target, **kw: self.paths.get((start, target)),
            f"{MAPPER}:walk.start": self._walk_start,
            "plugins.core.triggers:group.toggle.enable": self.groups.__setitem__,
            SKILLS_AFFECTED: lambda name: self.pass_door and name == "pass door",
            **self.eq.table(),
            f"{WEB}:web.route.add": self._route_add,
            f"{WEB}:web.route.remove": lambda owner: self.removed.append(owner),
            "plugins.core.events:event.current.record.get": lambda: self.record,
            "libs.state:state.value.set": self._state_set,
            "libs.state:state.value.remove": self._state_remove,
            "libs.net.protocols:gmcp.value.get": self.gmcp.get,
            "libs.net.protocols:gmcp.send": lambda message: None,
            "plugins.core.triggers:trigger.add": self._trigger_add,
            "plugins.core.triggers:trigger.register": self._trigger_register,
            "plugins.core.colors:colorcode.escape": lambda text: text,
            "plugins.core.colors:colorcode.strip": lambda text: text.replace("@R", "").replace(
                "@w", ""
            ),
        }
        return record if name in table else table[name]

    def _exit_add(
        self, fromuid: str, dir: str, touid: str, cost: int, requirement: object = None
    ) -> bool:
        """Store the exit when the room's exits are given in self.exits; else do nothing."""
        if fromuid in self.exits:
            kept = [e for e in self.exits[fromuid] if e["dir"] != dir]
            self.exits[fromuid] = [
                *kept,
                {
                    "fromuid": fromuid,
                    "dir": dir,
                    "touid": touid,
                    "cost": cost,
                    "requirement": requirement,
                },
            ]
        return True

    def _exit_remove(self, fromuid: str, dir: str) -> bool:
        """Remove the exit when the room's exits are given in self.exits."""
        if fromuid in self.exits:
            self.exits[fromuid] = [e for e in self.exits[fromuid] if e["dir"] != dir]
        return True

    def _register_action(
        self,
        owner: str,
        name: str,
        label: str,
        callback: Callable[..., Any],
        args: list[dict[str, Any]] | tuple[()] = (),
        current: Callable[..., Any] | None = None,
    ) -> None:
        self.actions[owner] = (name, label, callback, args, current)

    def _register_extra_exit(self, owner: str, factory: Callable[..., Any]) -> None:
        self.extra[owner] = factory

    def _host_add(self, host_id: str, func: Callable[..., Any]) -> bool:
        if not self.host_accepts:
            return False
        self.hosted.append((host_id, func))
        return True

    def _setting_add(self, pid: str, name: str, default: object, *a: object, **kw: object) -> None:
        self.settings.setdefault(name, default)
        if "validator" in kw:
            self.validators[name] = cast("Callable[..., Any]", kw["validator"])

    def _set_current(self, uid: str) -> None:
        self.current = uid

    def _clear_current(self) -> bool:
        self.current = None
        return True

    def _register_extra(self, kind: str) -> Callable[[str, object], None]:
        def register(owner: str, value: object) -> None:
            assert owner == PLUGIN_ID
            self.map_display[kind] = value

        return register

    def _register(self, kind: str) -> Callable[[str, Callable[..., Any]], None]:
        def register(owner: str, callback: Callable[..., Any]) -> None:
            assert owner == PLUGIN_ID
            self.callbacks[kind] = callback

        return register

    def _trigger_add(self, name: str, regex: str, **kwargs: object) -> SimpleNamespace:
        self.trigger_adds.append((name, regex))
        return SimpleNamespace(success=True, trigger=SimpleNamespace(trigger_id=name))

    def _trigger_register(self, trigger_id: str, func: Callable[..., Any]) -> bool:
        self.trigger_regs[trigger_id] = func
        return True


class Env:
    """The plugin under test with its fake API."""

    def __init__(self, plugin: "MapperPlugin", fake: FakeApi, sent: list[list[str]]) -> None:
        self.plugin = plugin
        self.fake = fake
        self.sent = sent

    def move(self, room: dict[str, Any]) -> None:
        """The character moves to a room."""
        self.fake.record = {"to": room}
        self.plugin._eventcb_move_room()

    def room_info(self, room: dict[str, Any]) -> None:
        """The MUD sends a Room.Info message."""
        self.fake.record = {"data": room}
        self.plugin._eventcb_room_info()

    def run_tasks(self) -> None:
        """Run the queued tasks in order."""
        while self.fake.tasks:
            asyncio.run(self.fake.tasks.pop(0))

    def char_status(self, state: object) -> None:
        """The MUD sends a char.status message with this state."""
        self.fake.gmcp["char.status.state"] = state
        self.plugin._eventcb_char_status()

    def area_info(self, data: object) -> None:
        """The MUD sends a Room.Area message."""
        self.fake.record = {"data": data}
        self.plugin._eventcb_room_area()


def build(fake: FakeApi, sent: list[list[str]]) -> "MapperPlugin":
    """Build and load a plugin."""
    from aardwolf.mapper.plugin import _mapper

    plugin = _mapper.MapperPlugin.__new__(_mapper.MapperPlugin)
    plugin.plugin_id = PLUGIN_ID
    plugin.plugin_info = SimpleNamespace(  # type: ignore[assignment]
        data_directory=Path(os.environ["BASTPROXY_HOME"])
    )
    plugin.api = MagicMock(side_effect=fake)
    plugin._client = sent.append  # type: ignore[method-assign,assignment]
    plugin._mud = fake.mud.append  # type: ignore[method-assign,assignment]
    plugin._phook_init_plugin()
    plugin._phook_initialize()
    return plugin


def make(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, gmcp: dict[str, Any]) -> Env:
    """Build an Env with a GMCP cache."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    fake = FakeApi()
    fake.gmcp.update(gmcp)
    sent: list[list[str]] = []
    return Env(build(fake, sent), fake, sent)


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Env]:
    """A loaded plugin with an empty GMCP cache."""
    made = make(monkeypatch, tmp_path, {})
    yield made
    for task in made.fake.tasks:
        task.close()


def test_plugin_is_discovered(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The loader finds the plugin and its dependencies include the mapper and move."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from bastproxy.libs.plugins.imputils import find_packages_and_plugins

    result = find_packages_and_plugins(Path(aardwolf.__file__).resolve().parent, "aardwolf.")
    assert not result.errors
    assert "aardwolf.mapper" in {p["plugin_id"] for p in result.plugins}
    from aardwolf.mapper import PLUGIN_DEPENDENCIES

    assert "plugins.client.mapper" in PLUGIN_DEPENDENCIES
    assert "plugins.aardwolf.move" in PLUGIN_DEPENDENCIES
    assert "plugins.core.utils" in PLUGIN_DEPENDENCIES


def test_after_load_registers(env: Env) -> None:
    """The triggers and both callbacks are set up."""
    assert env.fake.trigger_adds == [
        ("noportal", NOPORTAL_REGEX),
        ("norecall", NORECALL_REGEX),
        ("door_closed", DOOR_CLOSED_REGEX),
        ("door_wards", DOOR_WARDS_REGEX),
        ("door_locked_key", DOOR_LOCKED_KEY_REGEX),
        ("door_locked_other", DOOR_LOCKED_OTHER_REGEX),
        ("exits_tag", EXITS_REGEX),
    ]
    assert set(env.fake.trigger_regs) == {
        "noportal",
        "norecall",
        "door_closed",
        "door_wards",
        "door_locked_key",
        "door_locked_other",
        "exits_tag",
        ALL_LINES_ID,
    }
    assert set(env.fake.callbacks) == {"requirement", "movement", "step", "preference"}
    assert set(env.fake.map_display) == {"marker", "terrain"}


def test_registered_marker_callback_and_colours(env: Env) -> None:
    """The marker callback marks a room and the colours are the terrain table."""
    from aardwolf.mapper.libs import TERRAIN_COLORS

    room = {"details": {"details": "Shop, graffiti"}, "flags": [], "terrain": "city"}
    marker = cast("Callable[..., Any]", env.fake.map_display["marker"])
    assert marker(room) == ["$", "G"]
    assert env.fake.map_display["terrain"] == dict(TERRAIN_COLORS)


def test_registered_kind_callback(env: Env) -> None:
    """Initialize registers a callback that gives a room its kind."""
    callback = cast("Callable[..., Any]", env.fake.kind_callbacks[PLUGIN_ID])
    assert callback({"details": {"details": "safe, bank, graffiti"}}) == "bank"
    assert callback({"details": {"details": "pk"}}) is None


def own_command_names() -> set[str]:
    """Return the _command_ names this plugin class defines."""
    from aardwolf.mapper.plugin._mapper import MapperPlugin

    return {n for n in vars(MapperPlugin) if n.startswith("_command_")}


def test_after_load_adds_commands_under_client_mapper(env: Env) -> None:
    """Every command of the class is added under the core mapper, bound to the plugin."""
    hosted = env.fake.hosted
    assert {host for host, _ in hosted} == {MAPPER}
    assert all(func.__self__ is env.plugin for _, func in hosted)  # type: ignore[attr-defined]
    names = {func.__name__ for _, func in hosted}
    assert names == own_command_names()
    assert len(names) == 21
    assert not names & {"_command_help", "_command_save", "_command_reset", "_command_set"}


def test_hosted_command_runs_the_aardwolf_function(env: Env) -> None:
    """A hosted command gives the same lines as calling the method directly."""
    func = next(f for _, f in env.fake.hosted if f.__name__ == "_command_shops")
    assert func() == env.plugin._command_shops()


def test_refused_command_does_not_stop_load(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """When the core mapper refuses the commands, the rest of the load still happens."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    fake = FakeApi()
    fake.host_accepts = False
    build(fake, [])
    assert fake.hosted == []
    assert set(fake.trigger_regs) == {
        "noportal",
        "norecall",
        "door_closed",
        "door_wards",
        "door_locked_key",
        "door_locked_other",
        "exits_tag",
        ALL_LINES_ID,
    }
    assert set(fake.callbacks) == {"requirement", "movement", "step", "preference"}
    assert fake.routes


def test_commands_keep_their_old_names(env: Env) -> None:
    """Each hosted command still has autoadd set, so it keeps its own name."""
    for _, func in env.fake.hosted:
        assert func.command_data.command["autoadd"] is True  # type: ignore[attr-defined]


def test_no_clash_with_core_mapper_commands(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The command names of the two plugins stay apart, so hosting cannot clash."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from bastproxy.plugins.client.mapper.plugin._mapper import MapperPlugin as CoreMapper

    def names(cls: type) -> set[str]:
        return {
            n.removeprefix("_command_")
            for n, f in vars(cls).items()
            if n.startswith("_command_") and hasattr(f, "command_data")
        }

    from aardwolf.mapper.plugin._mapper import MapperPlugin

    core = names(CoreMapper)
    assert core
    assert not core & names(MapperPlugin)


def test_seed_from_cache(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """A room in the GMCP cache at load is stored and made current."""
    env = make(monkeypatch, tmp_path, {"room.info": ROOM_A})
    room = env.fake.called(f"{MAPPER}:room.add")[0][0]
    assert room["uid"] == "1234"
    assert room["name"] == "A Room"
    assert env.fake.called(f"{MAPPER}:room.current.set") == [("1234",)]


def test_empty_cache_does_nothing(env: Env) -> None:
    """With no cached room nothing is stored."""
    assert not env.fake.called(f"{MAPPER}:room.add")
    assert not env.fake.called(f"{MAPPER}:room.current.set")


def test_first_room_info_then_ignored(env: Env) -> None:
    """The first room.info is taken; later ones are left to move_room."""
    env.room_info(ROOM_A)
    assert env.fake.called(f"{MAPPER}:room.current.set") == [("1234",)]
    env.room_info(ROOM_B)
    env.room_info(ROOM_A)
    assert len(env.fake.called(f"{MAPPER}:room.add")) == 1


def test_move_room(env: Env) -> None:
    """A move stores the room with its exits and makes it current, once."""
    env.move(ROOM_A)
    room = env.fake.called(f"{MAPPER}:room.add")[0][0]
    assert room["exits"] == {"n": "1235", "s": "-1"}
    assert env.fake.called(f"{MAPPER}:room.current.set") == [("1234",)]
    env.move(ROOM_A)
    assert len(env.fake.called(f"{MAPPER}:room.add")) == 1
    env.move(ROOM_B)
    assert env.fake.called(f"{MAPPER}:room.current.set")[-1] == ("1235",)


def test_stored_flags_survive(env: Env) -> None:
    """The flags of the stored room are sent again so room.add does not wipe them."""
    env.fake.rooms["1234"] = {"uid": "1234", "flags": ["noportal"]}
    env.move(ROOM_A)
    assert env.fake.called(f"{MAPPER}:room.add")[0][0]["flags"] == ["noportal"]


def test_maze_room_is_stored_with_ignoreexits(env: Env) -> None:
    """A maze room is sent to the core mapper flagged, so it holds and reports no exit change."""
    env.move({**ROOM_A, "details": "Maze"})
    assert env.fake.called(f"{MAPPER}:room.add")[0][0]["flags"] == ["ignoreexits"]
    env.move(ROOM_B)
    assert env.fake.called(f"{MAPPER}:room.add")[1][0]["flags"] == []


def test_nomap_room(env: Env) -> None:
    """A room with num -1 leads to no calls."""
    env.move({**ROOM_A, "num": -1})
    assert not env.fake.called(f"{MAPPER}:room.add")
    assert not env.fake.called(f"{MAPPER}:room.current.set")
    assert not env.fake.called("libs.net.protocols:gmcp.send")


def test_area_requested_once(env: Env) -> None:
    """An unknown area is requested once; a known one never."""
    env.move(ROOM_A)
    env.move({**ROOM_B, "zone": "aylor"})
    assert env.fake.called("libs.net.protocols:gmcp.send") == [("request area",)]
    env.fake.areas["other"] = {"uid": "other"}
    env.move(ROOM_C)
    assert len(env.fake.called("libs.net.protocols:gmcp.send")) == 1


def test_area_reply(env: Env) -> None:
    """A room.area reply is stored and clears the pending zone."""
    env.move(ROOM_A)
    env.area_info({"id": "aylor", "name": "Aylor", "col": "@W", "flags": "virtual"})
    call = next(kw for api, _, kw in env.fake.calls if api == f"{MAPPER}:area.add")
    assert call == {
        "uid": "aylor",
        "name": "Aylor",
        "flags": ["virtual"],
        "details": {"col": "@W"},
    }
    assert "aylor" not in env.plugin._requested_areas
    env.area_info({"name": "no id"})
    assert len([1 for api, _, _ in env.fake.calls if api == f"{MAPPER}:area.add"]) == 1


def test_disconnect_resets(env: Env) -> None:
    """After a disconnect the room and the area are handled again."""
    env.room_info(ROOM_A)
    env.plugin._eventcb_disconnect()
    env.room_info(ROOM_A)
    assert len(env.fake.called(f"{MAPPER}:room.add")) == 2
    assert len(env.fake.called("libs.net.protocols:gmcp.send")) == 2


RUNNING = f"{MAPPER}:character.running.set"


def test_char_status_is_registered(env: Env) -> None:
    """The handler listens to the char.status event."""
    registered = {reg["event_name"] for reg in env.plugin._eventcb_char_status.event_registration}
    assert registered == {"ev_libs.net.mud_gmcp_char.status"}


@pytest.mark.parametrize("state", [12, "12"])
def test_char_status_running_reports_once(env: Env, state: object) -> None:
    """State 12, as a number or as text, reports running once."""
    env.char_status(state)
    assert env.fake.called(RUNNING) == [(PLUGIN_ID, True)]


@pytest.mark.parametrize("state", [3, 8, 11])
def test_char_status_other_states_report_not_running(env: Env, state: int) -> None:
    """Active, fighting and sitting report not running, never running."""
    env.char_status(state)
    assert env.fake.called(RUNNING) == [(PLUGIN_ID, False)]


def test_char_status_keeps_no_state(env: Env) -> None:
    """Every message is passed on; core ignores the repeat."""
    for state in (3, 12, 12, 3):
        env.char_status(state)
    assert env.fake.called(RUNNING) == [
        (PLUGIN_ID, False),
        (PLUGIN_ID, True),
        (PLUGIN_ID, True),
        (PLUGIN_ID, False),
    ]


@pytest.mark.parametrize("state", [None, "", "x"])
def test_char_status_without_a_number_reports_nothing(env: Env, state: object) -> None:
    """An uncached, empty or non-numeric state makes no call."""
    env.char_status(state)
    assert not env.fake.called(RUNNING)


@pytest.mark.parametrize(("trigger", "flag"), [("noportal", "noportal"), ("norecall", "norecall")])
def test_flag_triggers(env: Env, trigger: str, flag: str) -> None:
    """A flag trigger marks the current room, without exits, once."""
    env.fake.trigger_regs[trigger]()
    assert not env.fake.called(f"{MAPPER}:room.add")
    env.move(ROOM_A)
    env.fake.rooms["1234"] = {"uid": "1234", "name": "A Room", "area": "aylor", "flags": []}
    before = len(env.fake.called(f"{MAPPER}:room.add"))
    env.fake.trigger_regs[trigger]()
    added = env.fake.called(f"{MAPPER}:room.add")
    assert len(added) == before + 1
    assert flag in added[-1][0]["flags"]
    assert "exits" not in added[-1][0]
    assert env.sent == [[f"Mapper: room 1234 marked {flag}"]]
    env.fake.rooms["1234"]["flags"] = [flag]
    env.fake.trigger_regs[trigger]()
    assert len(env.fake.called(f"{MAPPER}:room.add")) == before + 1


def test_flag_trigger_unstored_room(env: Env) -> None:
    """A room the mapper does not have is left alone."""
    env.move(ROOM_A)
    env.fake.rooms.clear()
    before = len(env.fake.called(f"{MAPPER}:room.add"))
    env.fake.trigger_regs["noportal"]()
    assert len(env.fake.called(f"{MAPPER}:room.add")) == before


def test_requirement_callback(env: Env) -> None:
    """The requirement callback reads the level and tier from GMCP."""
    callback = env.fake.callbacks["requirement"]
    env.fake.gmcp.update({"char.status.level": 50, "char.base.tier": 0})
    exit_dict = {"fromuid": "1", "dir": "n"}
    assert not callback({"level": 100}, exit_dict)
    assert callback({"level": 50}, exit_dict)
    assert not callback({"tier": 1}, exit_dict)
    env.fake.gmcp["char.base.tier"] = 1
    assert callback({"tier": 1}, exit_dict)


def test_movement_callback(env: Env) -> None:
    """The movement callback builds speedwalks."""
    steps = [{"fromuid": "1", "dir": d} for d in ("n", "n", "n", "e", "e")]
    assert env.fake.callbacks["movement"](steps) == ["run 3n2e"]


def test_room_mismatch_event(env: Env) -> None:
    """A mismatch event tells the client the uid, the area change and the purge hint."""
    env.fake.record = {"uid": "1234", "differences": {"area": ("old", "new")}}
    env.plugin._eventcb_room_mismatch()
    text = "\n".join(env.sent[0])
    assert "1234" in text
    assert "old -> new" in text
    assert "purge -a old" in text


def test_room_mismatch_name_only(env: Env) -> None:
    """A name-only mismatch is shown, and its text goes through colorcode.escape."""
    env.fake.record = {"uid": "1234", "differences": {"name": ("Old", "New")}}
    env.plugin._eventcb_room_mismatch()
    assert "  name: Old -> New" in env.sent[0]
    assert env.fake.called("plugins.core.colors:colorcode.escape")


def test_area_reply_sends_no_room_request(env: Env) -> None:
    """The area reply stores the area; no room is requested again (#157)."""
    env.move(ROOM_A)
    env.area_info({"id": "aylor", "name": "Aylor"})
    assert env.fake.called("libs.net.protocols:gmcp.send") == [("request area",)]
    assert env.fake.called(f"{MAPPER}:area.add")


def test_area_reply_without_room_sends_nothing(env: Env) -> None:
    """An area reply before any room is stored and requests nothing."""
    env.area_info({"id": "aylor", "name": "Aylor"})
    assert not env.fake.called("libs.net.protocols:gmcp.send")
    assert env.fake.called(f"{MAPPER}:area.add")


def test_registered_on_initialize(env: Env) -> None:
    """The action is registered with its name, label and arguments."""
    name, label, callback, args, current = env.fake.actions[PLUGIN_ID]
    assert name == "lockexit"
    assert label == "Change exit level lock"
    assert args == [
        {"name": "exit", "type": "exit", "label": "Exit"},
        {"name": "level", "type": "int", "label": "Level", "min": 0},
    ]
    assert callback == env.plugin._action_lockexit
    assert current == env.plugin._action_lockexit_current


def test_unregistered_on_uninitialize(env: Env) -> None:
    """The action is taken back."""
    env.plugin._phook_uninitialize()
    assert env.fake.called(f"{MAPPER}:room.action.unregister") == [(PLUGIN_ID,)]
    assert PLUGIN_ID not in env.fake.actions


def test_uninitialize(env: Env) -> None:
    """Both callbacks are taken back."""
    env.plugin._phook_uninitialize()
    assert env.fake.called(f"{MAPPER}:requirement.unregister") == [(PLUGIN_ID,)]
    assert env.fake.called(f"{MAPPER}:movement.unregister") == [(PLUGIN_ID,)]
    assert env.fake.called(f"{MAPPER}:room.marker.unregister") == [(PLUGIN_ID,)]
    assert env.fake.called(f"{MAPPER}:room.kind.unregister") == [(PLUGIN_ID,)]
    assert env.fake.called(f"{MAPPER}:terrain.color.unregister") == [(PLUGIN_ID,)]
    assert env.fake.called(f"{MAPPER}:exit.preference.unregister") == [(PLUGIN_ID,)]


CEXIT = "open north;wait(2);north"


@pytest.fixture
def delays(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Make asyncio.sleep return at once and record the delays."""
    seen: list[float] = []

    async def fake_sleep(delay: float, result: object = None) -> None:
        seen.append(delay)

    monkeypatch.setattr(asyncio, "sleep", fake_sleep)
    return seen


def start_cexit(env: Env, **args: object) -> "CommandResult":
    """Stand in room A, and run the cexit command."""
    env.move(ROOM_A)
    env.fake.rooms["1234"] = {"uid": "1234", "name": "A Room", "area": "aylor", "flags": []}
    env.fake.args = {
        "command": [CEXIT],
        "level": 50,
        "timeout": 0,
        "touid": None,
        "fromuid": None,
        **args,
    }
    result: CommandResult = env.plugin._command_cexit()
    return result


def test_cexit_records_on_arrival(env: Env, delays: list[float]) -> None:
    """The first part is sent at once, the rest after the wait; the new room stores the exit."""
    result = start_cexit(env)
    assert result.success
    assert env.fake.mud == [["open north"]]
    assert len(env.fake.tasks) == 2
    env.move(ROOM_B)
    assert env.fake.called(f"{MAPPER}:exit.add") == [("1234", CEXIT, "1235", 1, {"level": 50})]
    assert env.sent[-1] == ["Mapper: custom exit 1234 (open north;wait(2);north) -> 1235"]
    env.run_tasks()
    assert env.fake.mud == [["open north"], ["north"]]
    assert delays == [2.0, 7.0]
    assert env.plugin._pending_cexit is None
    assert not any("no new room" in line for chunk in env.sent for line in chunk)


def test_cexit_timeout(env: Env, delays: list[float]) -> None:
    """With no new room the timeout (default 5 plus the waits) clears the record and reports."""
    start_cexit(env)
    env.run_tasks()
    assert delays == [2.0, 7.0]
    assert env.plugin._pending_cexit is None
    assert "no new room" in env.sent[-1][0]
    assert not env.fake.called(f"{MAPPER}:exit.add")


def test_cexit_timeout_setting_is_the_default_wait(env: Env, delays: list[float]) -> None:
    """The cexittimeout setting replaces the 5 second default; an explicit -T wins."""
    assert env.fake.settings["cexittimeout"] == CEXIT_TIMEOUT
    env.fake.settings["cexittimeout"] = 9
    start_cexit(env)
    env.run_tasks()
    assert delays == [2.0, 11.0]
    env.plugin._pending_cexit = None
    delays.clear()
    start_cexit(env, timeout=3)
    env.run_tasks()
    assert delays == [2.0, 5.0]


def test_cexit_timeout_setting_is_validated(env: Env) -> None:
    """The setting stays inside the minimum and maximum of the command."""
    check = env.fake.validators["cexittimeout"]
    assert check(CEXIT_MIN_TIMEOUT) is None
    assert check(CEXIT_MAX_TIMEOUT) is None
    assert check(CEXIT_MIN_TIMEOUT - 1) is not None
    assert check(CEXIT_MAX_TIMEOUT + 1) is not None
    assert check("5") is not None


def test_cexit_same_room_is_ignored(env: Env) -> None:
    """Arriving in the room it left does not record the exit."""
    start_cexit(env)
    env.plugin._finish_cexit("1234")
    assert env.plugin._pending_cexit is not None


def test_cexit_refusals(env: Env) -> None:
    """Unknown room, a bad wait and a bad timeout send nothing."""
    env.fake.args = {"command": ["go"], "level": 0, "timeout": 0, "touid": None, "fromuid": None}
    assert not env.plugin._command_cexit().success
    assert start_cexit(env).success
    env.plugin._pending_cexit = None
    env.fake.mud.clear()
    for bad in ({"command": ["go;wait(41)"]}, {"command": [" "]}, {"timeout": 1}, {"timeout": 41}):
        env.fake.args = {**env.fake.args, **bad}
        assert not env.plugin._command_cexit().success
    assert env.fake.mud == []
    assert env.plugin._pending_cexit is None


def test_cexit_direct(env: Env) -> None:
    """With -t the exit is stored at once and nothing is sent."""
    env.fake.rooms["1"] = {"uid": "1"}
    env.fake.rooms["2"] = {"uid": "2"}
    env.fake.args = {"command": ["go"], "level": 0, "timeout": 0, "touid": "2", "fromuid": "1"}
    assert env.plugin._command_cexit().success
    assert env.fake.called(f"{MAPPER}:exit.add") == [("1", "go", "2", 1, None)]
    assert env.fake.mud == []
    for args in ({"fromuid": "9"}, {"touid": "9"}, {"touid": "1"}):
        env.fake.args = {**env.fake.args, **args}
        assert not env.plugin._command_cexit().success
    assert len(env.fake.called(f"{MAPPER}:exit.add")) == 1


def walk(env: Env) -> list[str]:
    """Run the movement callback on a walk with a waited cexit in the middle."""
    steps = [
        {"fromuid": "1", "dir": "n"},
        {"fromuid": "1", "dir": "open door;wait(2);e"},
        {"fromuid": "1", "dir": "s"},
    ]
    first: list[str] = env.fake.callbacks["movement"](steps)
    return first


def test_movement_waits(env: Env, delays: list[float]) -> None:
    """The callback returns the first chunk; the rest is sent after the delay."""
    assert walk(env) == ["n", "open door"]
    env.run_tasks()
    assert env.fake.mud == [["e", "s"]]
    assert delays == [2.0]
    assert env.sent == [["Mapper: waiting 2 seconds"]]


@pytest.mark.parametrize("cancel", ["move", "failed", "disconnect", "uninitialize"])
def test_movement_waits_cancelled(env: Env, delays: list[float], cancel: str) -> None:
    """A new move, a failed walk, a disconnect or an unload stop the waiting commands."""
    walk(env)
    if cancel == "move":
        assert env.fake.callbacks["movement"]([{"fromuid": "1", "dir": "n"}]) == ["n"]
    elif cancel == "failed":
        env.plugin._eventcb_walk_failed()
    elif cancel == "disconnect":
        env.plugin._eventcb_disconnect()
    else:
        env.plugin._phook_uninitialize()
    env.run_tasks()
    assert env.fake.mud == []


def test_disconnect_drops_pending_cexit(env: Env, delays: list[float]) -> None:
    """A disconnect forgets the custom exit being recorded."""
    start_cexit(env)
    env.plugin._eventcb_disconnect()
    assert env.plugin._pending_cexit is None
    env.run_tasks()
    assert not any("no new room" in line for chunk in env.sent for line in chunk)


def test_web_routes_are_added(env: Env) -> None:
    """Loading adds the three table pages with their column specs."""
    routes = env.fake.routes
    assert set(routes) == {"portals", "cexits", "places"}
    assert routes["portals"][2] == PORTAL_COLUMNS
    assert routes["cexits"][2] == CEXIT_COLUMNS
    assert routes["places"][2] == PLACE_COLUMNS
    assert routes["portals"][0] == env.plugin._web_portals
    assert len(env.fake.called("plugins.core.web:web.route.add")) == 3
    assert all(call[0] == PLUGIN_ID for call in env.fake.called("plugins.core.web:web.route.add"))


def test_no_routes_without_the_web_plugin(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """With no web.route.add API nothing is added, and unloading removes nothing."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    fake = FakeApi()
    fake.web = False
    plugin = build(fake, [])
    assert fake.routes == {}
    plugin._phook_uninitialize()
    assert fake.removed == []


def test_a_refused_route_does_not_raise(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The web plugin returns None for a refused route; loading goes on."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    fake = FakeApi()
    fake.route_result = None
    build(fake, [])
    assert len(fake.routes) == 3


def test_unload_removes_the_routes(env: Env) -> None:
    """Unloading takes the plugin's routes down."""
    env.plugin._phook_uninitialize()
    assert env.fake.removed == [PLUGIN_ID]


def test_web_dependency() -> None:
    """The plugin depends on the core web plugin."""
    import aardwolf.mapper as package

    assert "plugins.core.web" in package.PLUGIN_DEPENDENCIES


# portal items

PORTAL_ARGS: dict[str, Any] = {"command": ["7"], "level": None, "touid": None, "recall": False}
ENTER = ["enter"]


def stock_eq(env: Env, *, previous: bool = True) -> None:
    """Item 7 is a portal in bag 1000; the portal slot holds item 3 when `previous`."""
    env.fake.eq.add(7, "a swirling portal", level=50, container="1000")
    env.fake.eq.add(3, "a ring", itype=7, container="Worn")
    env.fake.eq.lands = "portal"  # eq sees the portal land in the portal slot
    if previous:
        env.fake.eq.worn["portal"] = 3


def exits_added(env: Env) -> list[tuple[Any, ...]]:
    """Return the arguments of each exit.add call."""
    return env.fake.called(f"{MAPPER}:exit.add")


def test_portal_item_already_in_the_slot(env: Env) -> None:
    """A portal already held is entered and nothing is moved or restored."""
    stock_eq(env, previous=False)
    env.fake.eq.items[7]["container"] = "Worn"
    env.fake.eq.worn["portal"] = 7
    assert env.plugin._use_portal(7) is None
    assert env.fake.mud == [ENTER]
    assert env.fake.eq.calls == []
    env.move(ROOM_B)
    assert env.fake.eq.calls == []


def test_portal_item_from_inventory_with_an_empty_slot(env: Env) -> None:
    """With nothing in the slot only the portal is held, then put back to the inventory."""
    stock_eq(env, previous=False)
    env.fake.eq.items[7]["container"] = "Inventory"
    assert env.plugin._use_portal(7) is None
    assert env.fake.eq.calls == [("equip", 7)]
    env.move(ROOM_B)
    assert env.fake.eq.calls[1:] == [("put", 7, "Inventory")]


@pytest.mark.parametrize(("lands", "other"), [("portal", "hold"), ("hold", "portal")])
def test_portal_item_wear_lands_in_the_bought_or_held_slot(
    env: Env, lands: str, other: str
) -> None:
    """A plain wear is sent; the item the portal displaced is worn back at that slot only."""
    stock_eq(env, previous=False)
    env.fake.eq.add(3, "a ring", itype=7, container="Worn")
    env.fake.eq.add(4, "a lamp", itype=7, container="Worn")
    env.fake.eq.worn[lands] = 3
    env.fake.eq.worn[other] = 4
    env.fake.eq.lands = lands
    assert env.plugin._use_portal(7) is None
    env.plugin._restore_portal()
    assert env.fake.eq.calls == [("equip", 7), ("put", 7, "1000"), ("equip", 3, lands)]


def test_portal_item_unseen_move_restores_the_changed_slot(env: Env) -> None:
    """When eq has not seen the portal move, the slot whose item changed is restored."""
    stock_eq(env, previous=False)
    env.fake.eq.add(3, "a ring", itype=7, container="Worn")
    env.fake.eq.worn["hold"] = 3
    env.fake.eq.lands = None
    assert env.plugin._use_portal(7) is None
    env.fake.eq.worn["hold"] = 5  # eq now lists a different item there
    env.fake.eq.add(5, "a stick", itype=7, container="Worn")
    env.plugin._restore_portal()
    assert env.fake.eq.calls == [("equip", 7), ("put", 7, "1000"), ("equip", 3, "hold")]


def hold_portal(env: Env) -> None:
    """Use portal 7, then restore it as the walk does."""
    assert env.plugin._use_portal(7) is None
    env.plugin._restore_portal()


def stock_held(env: Env, **worn: int | None) -> None:
    """Portal 7 lands in the hold slot, clearing the second and shield slots; `worn` is before."""
    stock_eq(env, previous=False)
    env.fake.eq.lands = "hold"
    env.fake.eq.clears = ["second", "shield"]
    for slot, serial in worn.items():
        if serial is not None:
            env.fake.eq.add(serial, f"item {serial}", itype=5, container="Worn")
            env.fake.eq.worn[slot] = serial


def test_portal_item_held_rewears_the_second_weapon(env: Env) -> None:
    """A held portal clears the second weapon; it is worn back after the portal is put away."""
    stock_held(env, second=9)
    hold_portal(env)
    assert env.fake.eq.calls == [("equip", 7), ("put", 7, "1000"), ("equip", 9, "second")]


def test_portal_item_held_rewears_the_held_item(env: Env) -> None:
    """A held portal displaces the held item; it is worn back only after the put."""
    stock_held(env, hold=8)
    hold_portal(env)
    assert env.fake.eq.calls == [("equip", 7), ("put", 7, "1000"), ("equip", 8, "hold")]


def test_portal_item_held_rewears_hold_then_second(env: Env) -> None:
    """The held item is worn back before the second weapon, both after the put."""
    stock_held(env, hold=8, second=9)
    hold_portal(env)
    assert env.fake.eq.calls == [
        ("equip", 7),
        ("put", 7, "1000"),
        ("equip", 8, "hold"),
        ("equip", 9, "second"),
    ]


def test_portal_item_held_rewears_the_shield(env: Env) -> None:
    """A shield the held portal cleared is worn back."""
    stock_held(env, shield=6)
    hold_portal(env)
    assert env.fake.eq.calls == [("equip", 7), ("put", 7, "1000"), ("equip", 6, "shield")]


def test_portal_item_portal_slot_leaves_the_offhand_alone(env: Env) -> None:
    """A portal in the portal slot re-wears that slot's item only, not the second or shield."""
    stock_held(env, portal=3, second=9, shield=6)
    env.fake.eq.lands = "portal"
    env.fake.eq.clears = []
    hold_portal(env)
    assert env.fake.eq.calls == [("equip", 7), ("put", 7, "1000"), ("equip", 3, "portal")]


def test_portal_item_nothing_decided_puts_the_portal_back(env: Env) -> None:
    """With no slot seen to change the portal is put back and nothing is worn."""
    stock_eq(env)
    env.fake.eq.lands = None
    assert env.plugin._use_portal(7) is None
    env.plugin._restore_portal()
    assert env.fake.eq.calls == [("equip", 7), ("put", 7, "1000")]


def test_portal_item_already_held_is_entered_without_restore(env: Env) -> None:
    """An item eq lists in the held slot is entered and nothing is moved or restored."""
    stock_eq(env, previous=False)
    env.fake.eq.items[7]["container"] = "Worn"
    env.fake.eq.worn["hold"] = 7
    assert env.plugin._use_portal(7) is None
    assert env.plugin._taken is None
    env.plugin._restore_portal()
    assert env.fake.eq.calls == []


def test_portal_text_command_is_unchanged(env: Env) -> None:
    """A text command is stored as it is, with no eq call."""
    stock_eq(env)
    env.move(ROOM_A)
    env.fake.rooms["1234"] = {"uid": "1234", "name": "A Room", "area": "aylor", "flags": []}
    env.fake.args = {**PORTAL_ARGS, "command": ["hold", "7;enter"], "level": 30}
    assert env.plugin._command_portal().success
    assert exits_added(env) == [("*", "hold 7;enter", "1234", 1, {"level": 30})]
    assert env.fake.mud == []
    assert env.fake.eq.calls == []


def test_disconnect_and_unload_drop_the_taken_portal(env: Env) -> None:
    """A disconnect or an unload forget the portal taken."""
    stock_eq(env)
    assert env.plugin._use_portal(7) is None
    env.plugin._eventcb_disconnect()
    assert env.plugin._taken is None
    assert env.plugin._use_portal(7) is None
    env.plugin._phook_uninitialize()
    assert env.plugin._taken is None


def item_walk(env: Env, *steps: dict[str, str]) -> list[str]:
    """Run the movement callback on steps."""
    result: list[str] = env.fake.callbacks["movement"](list(steps))
    return result


PORTAL_STEP = {"fromuid": "*", "dir": portal_marker(7)}


def test_walk_uses_the_portal_first(env: Env) -> None:
    """The portal is taken and entered before the returned commands; the move puts it back."""
    stock_eq(env)
    assert item_walk(env, PORTAL_STEP, {"fromuid": "1235", "dir": "e"}) == []
    assert env.fake.mud == [ENTER]
    assert env.fake.eq.calls == [("equip", 7)]
    env.move(ROOM_B)
    env.run_tasks()
    assert env.fake.mud == [ENTER, ["e"]]
    assert env.fake.eq.calls[1:] == [("put", 7, "1000"), ("equip", 3, "portal")]


def test_walk_failed_puts_the_portal_back(env: Env) -> None:
    """A walk that stops after the portal still restores."""
    stock_eq(env)
    item_walk(env, PORTAL_STEP)
    env.plugin._eventcb_walk_failed()
    assert env.fake.eq.calls[1:] == [("put", 7, "1000"), ("equip", 3, "portal")]
    env.plugin._eventcb_walk_failed()
    assert len(env.fake.eq.calls) == 3


def test_walk_mid_path_portal(env: Env) -> None:
    """A portal after other steps is used when its turn comes, then the rest is sent."""
    stock_eq(env)
    steps = [{"fromuid": "1", "dir": "n"}, PORTAL_STEP, {"fromuid": "2", "dir": "e"}]
    assert item_walk(env, *steps) == ["n"]
    assert env.fake.mud == []
    env.run_tasks()
    assert env.fake.mud == [ENTER]
    assert env.fake.eq.calls == [("equip", 7)]
    env.move(ROOM_B)
    env.run_tasks()
    assert env.fake.mud == [ENTER, ["e"]]


def record_order(env: Env) -> list[str]:
    """Log each MUD send and each eq call, in the order they happen, into one list."""
    log: list[str] = []
    seen = 0

    def sync() -> None:
        nonlocal seen
        for call in env.fake.eq.calls[seen:]:
            log.append(" ".join(str(part) for part in call))
        seen = len(env.fake.eq.calls)

    def send(commands: list[str]) -> None:
        sync()
        env.fake.mud.append(commands)
        log.append("mud " + " ".join(commands))

    env.plugin._mud = send  # type: ignore[method-assign]
    env.fake.sync_log = sync  # type: ignore[attr-defined]
    return log


def test_walk_portal_head_restores_before_the_next_move(env: Env) -> None:
    """A portal at the head: wear it, enter, put, wear, and only then the move that follows."""
    stock_eq(env)
    log = record_order(env)
    item_walk(env, PORTAL_STEP, {"fromuid": "1235", "dir": "e"})
    env.move(ROOM_B)
    env.run_tasks()
    env.fake.sync_log()  # type: ignore[attr-defined]
    assert log == ["equip 7", "mud enter", "put 7 1000", "equip 3 portal", "mud e"]


def test_walk_portal_mid_walk_restores_before_the_next_move(env: Env) -> None:
    """A portal after another step (the delayed path): the same order, then the move."""
    stock_eq(env)
    log = record_order(env)
    item_walk(env, {"fromuid": "1", "dir": "n"}, PORTAL_STEP, {"fromuid": "2", "dir": "e"})
    env.run_tasks()
    env.move(ROOM_B)
    env.run_tasks()
    env.fake.sync_log()  # type: ignore[attr-defined]
    assert log == ["equip 7", "mud enter", "put 7 1000", "equip 3 portal", "mud e"]


def test_walk_failed_while_held_sends_nothing_and_restores(env: Env) -> None:
    """A walk that fails before the portal's room arrives never sends the held move."""
    stock_eq(env)
    log = record_order(env)
    item_walk(env, PORTAL_STEP, {"fromuid": "1235", "dir": "e"})
    env.plugin._eventcb_walk_failed()
    env.move(ROOM_B)
    env.run_tasks()
    env.fake.sync_log()  # type: ignore[attr-defined]
    assert log == ["equip 7", "mud enter", "put 7 1000", "equip 3 portal"]
    assert env.plugin._held_walk is None


def test_walk_held_portal_restores_hold_then_second_before_the_move(env: Env) -> None:
    """A held portal that cleared the second weapon: hold, then second, then the move."""
    stock_held(env, hold=8, second=9)
    log = record_order(env)
    item_walk(env, PORTAL_STEP, {"fromuid": "1235", "dir": "e"})
    env.move(ROOM_B)
    env.run_tasks()
    env.fake.sync_log()  # type: ignore[attr-defined]
    assert log == [
        "equip 7",
        "mud enter",
        "put 7 1000",
        "equip 8 hold",
        "equip 9 second",
        "mud e",
    ]


def test_walk_mid_path_portal_is_cancelled(env: Env) -> None:
    """A cancelled walk does not use the waiting portal."""
    stock_eq(env)
    item_walk(env, {"fromuid": "1", "dir": "n"}, PORTAL_STEP)
    env.plugin._eventcb_walk_failed()
    env.run_tasks()
    assert env.fake.mud == []
    assert env.fake.eq.calls == []


def test_walk_unknown_item_returns_nothing(env: Env) -> None:
    """An item eq does not have is reported and nothing is sent."""
    assert item_walk(env, PORTAL_STEP, {"fromuid": "2", "dir": "e"}) == []
    assert env.fake.mud == []
    assert "does not know item 7" in env.sent[-1][0]
    env.run_tasks()
    assert env.fake.mud == []


def test_disconnect_drops_the_taken_portal(env: Env) -> None:
    """A disconnect forgets the taken portal, so the next move restores nothing."""
    stock_eq(env)
    item_walk(env, PORTAL_STEP)
    env.plugin._eventcb_disconnect()
    env.move(ROOM_B)
    assert len(env.fake.eq.calls) == 1


def test_requirement_blocks_a_missing_item(env: Env) -> None:
    """An item portal is blocked when eq lacks the item or is absent; the level still applies."""
    callback = env.fake.callbacks["requirement"]
    env.fake.gmcp.update({"char.status.level": 50, "char.base.tier": 0})
    step = {"fromuid": "*", "dir": portal_marker(7)}
    assert not callback({"serial": 7}, step)
    stock_eq(env)
    assert callback({"serial": 7}, step)
    assert callback({"serial": 7, "level": 50}, step)
    assert not callback({"serial": 7, "level": 51}, step)
    env.fake.eq.present = False
    assert not callback({"serial": 7}, step)
    # a text portal does not need eq
    assert callback({"level": 50}, {"fromuid": "*", "dir": "hold 7;enter"})


def test_requirement_needs_the_item_carried(env: Env) -> None:
    """A portal in the vault or the keyring does not count as carried."""
    callback = env.fake.callbacks["requirement"]
    env.fake.gmcp.update({"char.status.level": 50, "char.base.tier": 0})
    step = {"fromuid": "*", "dir": portal_marker(7)}
    stock_eq(env)
    assert callback({"serial": 7}, step)
    for container in ("Vault", "Keyring"):
        env.fake.eq.items[7]["container"] = container
        assert not callback({"serial": 7}, step)
    env.fake.eq.items[7]["container"] = "Inventory"
    assert callback({"serial": 7}, step)
    assert callback({"serial": 7}, {"fromuid": "**", "dir": portal_marker(7)})
    env.fake.gmcp.update({"char.status.level": 29, "char.base.tier": 2})  # counts as 49
    assert not callback({"serial": 7, "level": 50}, step)
    env.fake.gmcp.update({"char.status.level": 30, "char.base.tier": 2})  # counts as 50
    assert callback({"serial": 7, "level": 50}, step)


# learning and syncing portal items

CARRIED_EVENT = "portals"


def portal_env(env: Env) -> None:
    """Stand in room A with the exit lists of the fake core mapper empty."""
    env.fake.exits = {"*": [], "**": []}
    env.fake.eq.add(7, "a swirling portal", level=50, container="Inventory")


def item_exits(env: Env) -> dict[str, dict[str, Any]]:
    """Return the item portal exits stored under *, by direction."""
    return {e["dir"]: e for e in env.fake.exits["*"] if e["dir"].startswith("eqportal:")}


def used(
    env: Env,
    name: object = "a swirling portal",
    touid: object = "1235",
    fromuid: object = "1234",
    serial: int = 7,
) -> None:
    """Eq reports a used portal."""
    env.fake.record = {"serial": serial, "name": name, "fromuid": fromuid, "touid": touid}
    env.plugin._eventcb_portal_used()


def carried_changed(env: Env) -> None:
    """Eq reports the carried portals it now has."""
    env.fake.record = {"portals": env.fake.eq.carried()}
    env.plugin._eventcb_portals_carried_changed()


def test_a_used_portal_is_learned_by_name(env: Env) -> None:
    """The destination is recorded by name, one line tells it, the carried serial gets an exit."""
    portal_env(env)
    used(env)
    assert env.plugin._portal_names() == {"a swirling portal": {"touid": "1235"}}
    assert env.sent == [["Mapper: portal a swirling portal -> 1235"]]
    assert item_exits(env)["eqportal:7"] == {
        "fromuid": "*",
        "dir": "eqportal:7",
        "touid": "1235",
        "cost": 1,
        "requirement": {"serial": 7, "level": 50},
    }
    used(env)
    assert len(env.sent) == 1


def test_a_later_use_corrects_the_record(env: Env) -> None:
    """A portal that leads elsewhere now moves the record, and the level set by hand stays."""
    portal_env(env)
    used(env)
    names = env.plugin._portal_names()
    names["a swirling portal"]["level"] = 20
    env.plugin._save_portal_names(names)
    used(env, touid="2000")
    assert env.plugin._portal_names() == {"a swirling portal": {"touid": "2000", "level": 20}}
    assert item_exits(env)["eqportal:7"]["touid"] == "2000"
    assert item_exits(env)["eqportal:7"]["requirement"] == {"serial": 7, "level": 20}
    assert len(env.sent) == 2


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "", "touid": "5", "fromuid": "1"},
        {"name": None, "touid": "5", "fromuid": "1"},
        {"name": "a portal", "touid": None, "fromuid": "1"},
        {"name": "a portal", "touid": "", "fromuid": "1"},
        {"name": "a portal", "touid": [5], "fromuid": "1"},
        {"name": "a portal", "touid": "5", "fromuid": "5"},
        {},
    ],
)
def test_a_bad_portal_used_payload_learns_nothing(env: Env, payload: dict[str, Any]) -> None:
    """A missing name or room, or a portal that stayed in its room, is ignored."""
    portal_env(env)
    env.fake.record = payload
    env.plugin._eventcb_portal_used()
    assert env.plugin._portal_names() == {}
    assert env.sent == []
    assert item_exits(env) == {}


def test_a_learned_portal_survives_a_rebuild(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The records are on disk: a plugin built again over the data directory has them."""
    first = make(monkeypatch, tmp_path, {})
    portal_env(first)
    used(first)
    again = make(monkeypatch, tmp_path, {})
    assert again.plugin._portal_names() == {"a swirling portal": {"touid": "1235"}}


def test_load_time_sync_adds_the_exits(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """At load the carried portals with a record get their exits, without any event."""
    first = make(monkeypatch, tmp_path, {})
    portal_env(first)
    used(first)
    fake = FakeApi()
    fake.exits = {"*": [], "**": []}
    fake.eq.add(9, "a swirling portal", level=40)
    build(fake, [])
    assert [e["dir"] for e in fake.exits["*"]] == ["eqportal:9"]
    assert fake.exits["*"][0]["requirement"] == {"serial": 9, "level": 40}


def test_a_bought_again_portal_gets_its_exit_at_once(env: Env) -> None:
    """The new serial of a known name is routed and the lost serial's exit goes."""
    portal_env(env)
    used(env)
    env.fake.eq.items.clear()
    env.fake.eq.add(12, "a swirling portal", level=50)
    carried_changed(env)
    assert list(item_exits(env)) == ["eqportal:12"]
    assert item_exits(env)["eqportal:12"]["touid"] == "1235"


def test_losing_and_regaining_a_portal(env: Env) -> None:
    """An empty carried list removes the exits; the portal back restores the exit."""
    portal_env(env)
    used(env)
    env.fake.record = {"portals": []}
    env.plugin._eventcb_portals_carried_changed()
    assert item_exits(env) == {}
    carried_changed(env)
    assert list(item_exits(env)) == ["eqportal:7"]
    env.fake.eq.items[7]["container"] = "Vault"
    carried_changed(env)
    assert item_exits(env) == {}


def test_sync_without_eq_changes_nothing(env: Env) -> None:
    """With no eq APIs a sync leaves the exits alone."""
    portal_env(env)
    used(env)
    env.fake.eq.present = False
    env.plugin._sync_portals()
    assert list(item_exits(env)) == ["eqportal:7"]


def test_a_portal_without_a_record_has_no_exit(env: Env) -> None:
    """A carried portal whose name was never used gets no exit."""
    portal_env(env)
    carried_changed(env)
    assert item_exits(env) == {}


def test_migration_moves_serial_exits_to_names(env: Env) -> None:
    """Exits of items eq knows by name become records; the rest are dropped; counts only."""
    portal_env(env)
    env.fake.eq.add(8, "a gleaming portal", level=30, container="Vault")
    env.fake.eq.add(5, "a ring", itype=7)
    old = [
        ("eqportal:7", "1235", {"serial": 7, "level": 50}),
        ("eqportal:8", "2000", {"serial": 8, "level": 10}),
        ("eqportal:99", "3000", {"serial": 99, "level": 50}),
        ("eqportal:5", "-1", {"serial": 5}),
    ]
    for direction, touid, requirement in old:
        env.fake.exits["*"].append(
            {
                "fromuid": "*",
                "dir": direction,
                "touid": touid,
                "cost": 1,
                "requirement": requirement,
            }
        )
    env.plugin._sync_portals([])
    assert env.sent == []
    assert env.plugin._portal_names() == {}
    carried_changed(env)
    assert env.plugin._portal_names() == {
        "a swirling portal": {"touid": "1235"},
        "a gleaming portal": {"touid": "2000", "level": 10},
    }
    assert env.sent == [["Mapper: portal items are now kept by name: 2 kept, 2 dropped"]]
    assert list(item_exits(env)) == ["eqportal:7"]
    assert env.plugin.portals["migrated"] is True
    env.fake.exits["*"].append(
        {"fromuid": "*", "dir": "eqportal:8", "touid": "9", "cost": 1, "requirement": None}
    )
    carried_changed(env)
    assert len(env.sent) == 1
    assert env.plugin._portal_names()["a gleaming portal"] == {"touid": "2000", "level": 10}


def test_migration_waits_for_a_carried_portal(env: Env) -> None:
    """An empty first list does not migrate, so the exits are not lost before eq has read."""
    portal_env(env)
    env.fake.exits["*"].append(
        {"fromuid": "*", "dir": "eqportal:7", "touid": "1235", "cost": 1, "requirement": None}
    )
    env.plugin._sync_portals([])
    assert env.plugin.portals.get("migrated") is None
    assert list(item_exits(env)) == ["eqportal:7"]


def test_a_learned_portal_walks_through_eq(env: Env) -> None:
    """The exit of a learned, carried portal is walked with the carried serial."""
    portal_env(env)
    env.fake.eq.items[7]["container"] = "1000"
    env.fake.eq.add(3, "a ring", itype=7, container="Worn")
    env.fake.eq.worn["portal"] = 3
    env.fake.eq.lands = "portal"
    used(env)
    step = item_exits(env)["eqportal:7"]
    assert item_walk(env, step) == []
    assert env.fake.mud == [ENTER]
    assert env.fake.eq.calls == [("equip", 7)]
    env.move(ROOM_B)
    assert env.fake.eq.calls[1:] == [("put", 7, "1000"), ("equip", 3, "portal")]


# doors

STEP_E: dict[str, Any] = {"fromuid": "1", "dir": "e"}
STEP_CUSTOM: dict[str, Any] = {"fromuid": "1", "dir": "enter gate"}
STEP_PORTAL: dict[str, Any] = {"fromuid": "*", "dir": "eqportal:77"}


def walking(env: Env, step: dict[str, Any]) -> None:
    """The core mapper is walking, waiting on a step."""
    env.fake.walk_state = {"state": "walking", "steps": [step], "index": 0}


def stand(env: Env, uid: str = "1") -> None:
    """The character is in a room, with its exits line (if any) still to come."""
    env.plugin._current = uid


def exits_line(env: Env, text: str) -> None:
    """The MUD shows an exits tag."""
    env.fake.record = {"matches": {"exits": text}}
    env.fake.trigger_regs["exits_tag"]()


def pre_step(env: Env, step: dict[str, Any]) -> list[str]:
    """Run the pre-step callback."""
    commands: list[str] = env.fake.callbacks["step"](step)
    return commands


def test_door_group_is_off_until_a_walk_step(env: Env) -> None:
    """The door triggers are added off, in the group, and the group follows the walk events."""
    assert env.fake.groups == {DOORS_GROUP: False}
    env.plugin._eventcb_walk_step()
    assert env.fake.groups[DOORS_GROUP] is True
    env.plugin._eventcb_walk_done()
    assert env.fake.groups[DOORS_GROUP] is False
    env.plugin._eventcb_walk_step()
    env.plugin._eventcb_walk_failed()
    assert env.fake.groups[DOORS_GROUP] is False


def test_door_group_is_on_when_loaded_mid_walk(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A plugin loaded while a walk is walking reads the door lines at once."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    fake = FakeApi()
    fake.walk_state = {"state": "walking", "steps": [STEP_E], "index": 0}
    build(fake, [])
    assert fake.groups == {DOORS_GROUP: True}


def test_uninitialize_takes_the_step_callback_back(env: Env) -> None:
    """Unloading removes the pre-step callback and turns the group off."""
    env.plugin._eventcb_walk_step()
    env.plugin._phook_uninitialize()
    assert "step" not in env.fake.callbacks
    assert env.fake.groups[DOORS_GROUP] is False


@pytest.mark.parametrize("trigger", ["door_closed", "door_wards"])
def test_closed_door_opens_and_retries(env: Env, trigger: str) -> None:
    """A closed or warded door asks the walk to open it and send the step again."""
    walking(env, STEP_E)
    env.fake.trigger_regs[trigger]()
    assert env.fake.refusals == [("closed", "open e")]


@pytest.mark.parametrize("step", [STEP_CUSTOM, STEP_PORTAL])
def test_closed_line_on_a_custom_or_portal_step_is_blocked(env: Env, step: dict[str, Any]) -> None:
    """Only a plain direction is opened; anything else is reported blocked."""
    walking(env, step)
    env.fake.trigger_regs["door_closed"]()
    assert env.fake.refusals == [("blocked", "")]


@pytest.mark.parametrize("trigger", ["door_locked_key", "door_locked_other"])
def test_locked_door_is_blocked_and_never_opened(env: Env, trigger: str) -> None:
    """A locked door is blocked; the plugin sends no command of its own."""
    walking(env, STEP_E)
    env.fake.trigger_regs[trigger]()
    assert env.fake.refusals == [("blocked", "")]
    assert env.fake.mud == []


def test_noportal_while_walking_is_blocked(env: Env) -> None:
    """The noportal line also tells a walking walk its step is blocked, and still flags the room."""
    env.move(ROOM_A)
    env.fake.rooms["1234"] = {"uid": "1234", "name": "A Room", "area": "aylor", "flags": []}
    walking(env, STEP_PORTAL)
    env.fake.trigger_regs["noportal"]()
    assert env.fake.refusals == [("blocked", "")]
    assert env.sent == [["Mapper: room 1234 marked noportal"]]


def test_noportal_when_not_walking_reports_nothing(env: Env) -> None:
    """Outside a walk the noportal line only flags the room."""
    env.fake.trigger_regs["noportal"]()
    assert env.fake.refusals == []


def test_noportal_ends_a_goto_and_restores_the_gear(env: Env) -> None:
    """A refused portal is put away at once, and the held moves are never sent (#436)."""
    env.move(ROOM_A)
    stock_eq(env)
    log = record_order(env)
    goto(env, 1, PORTAL_STEP, {"fromuid": "1235", "dir": "e"}, {"fromuid": "1236", "dir": "e"})
    env.fake.trigger_regs["noportal"]()
    env.fake.sync_log()  # type: ignore[attr-defined]
    restored = ["equip 7", "mud enter", "put 7 1000", "equip 3 portal"]
    assert log == restored
    assert ["Mapper: the portal was refused; the goto stops"] in env.sent
    env.move(ROOM_B)
    env.run_tasks()
    env.fake.sync_log()  # type: ignore[attr-defined]
    assert log == restored


def test_noportal_restores_after_a_goto_of_only_a_portal(env: Env) -> None:
    """With nothing held behind the portal the gear still goes back on the noportal line."""
    env.move(ROOM_A)
    stock_eq(env)
    goto(env, 1, PORTAL_STEP)
    env.fake.trigger_regs["noportal"]()
    assert env.fake.eq.calls == [("equip", 7), ("put", 7, "1000"), ("equip", 3, "portal")]


def test_noportal_drops_the_moves_behind_a_portal_already_worn(env: Env) -> None:
    """A portal that was already held has no gear to restore, but the goto still ends."""
    env.move(ROOM_A)
    stock_held(env, hold=7)
    goto(env, 1, PORTAL_STEP, {"fromuid": "1235", "dir": "e"})
    assert env.plugin._taken is None
    env.fake.trigger_regs["noportal"]()
    env.move(ROOM_B)
    env.run_tasks()
    assert env.fake.mud == [ENTER]


def test_noportal_on_a_walk_restores_before_the_walk_goes_around(env: Env) -> None:
    """A walk gets its gear back, then the refusal; no goto message, no held move."""
    env.move(ROOM_A)
    stock_eq(env)
    walking(env, STEP_PORTAL)
    item_walk(env, PORTAL_STEP, {"fromuid": "1235", "dir": "e"})
    env.fake.trigger_regs["noportal"]()
    assert env.fake.eq.calls == [("equip", 7), ("put", 7, "1000"), ("equip", 3, "portal")]
    assert env.fake.refusals == [("blocked", "")]
    assert ["Mapper: the portal was refused; the goto stops"] not in env.sent
    env.move(ROOM_B)
    env.run_tasks()
    assert env.fake.mud == [ENTER]


def test_noportal_without_a_mapper_portal_leaves_the_gear(env: Env) -> None:
    """A portal the user entered by hand is not the mapper's to take off."""
    env.move(ROOM_A)
    stock_eq(env)
    env.fake.trigger_regs["noportal"]()
    assert env.fake.eq.calls == []
    assert ["Mapper: the portal was refused; the goto stops"] not in env.sent


def test_pre_step_opens_a_closed_exit(env: Env) -> None:
    """A fresh exits line with the direction in parentheses gives an open before the move."""
    stand(env)
    exits_line(env, "(east) west")
    assert pre_step(env, STEP_E) == ["open e"]


def test_pre_step_leaves_an_open_exit(env: Env) -> None:
    """A direction not in parentheses, or not listed, gets no open."""
    stand(env)
    exits_line(env, "(north) east")
    assert pre_step(env, STEP_E) == []
    exits_line(env, "(north)")
    assert pre_step(env, STEP_E) == []


def test_pre_step_with_pass_door_opens_nothing(env: Env) -> None:
    """A character under pass door walks through, so nothing is opened."""
    stand(env)
    env.fake.skills_present = True
    env.fake.pass_door = True
    exits_line(env, "(east)")
    assert pre_step(env, STEP_E) == []
    env.fake.pass_door = False
    assert pre_step(env, STEP_E) == ["open e"]


def test_pre_step_without_the_skills_plugin_opens(env: Env) -> None:
    """With no skills plugin the character is taken as not under pass door."""
    stand(env)
    env.fake.pass_door = True
    exits_line(env, "(east)")
    assert pre_step(env, STEP_E) == ["open e"]


def test_pre_step_ignores_a_stale_exits_line(env: Env) -> None:
    """Once a step has been sent since the exits line, the line is not trusted."""
    stand(env)
    exits_line(env, "(east)")
    env.plugin._eventcb_walk_step()
    assert pre_step(env, STEP_E) == []
    exits_line(env, "(east)")
    assert pre_step(env, STEP_E) == ["open e"]


@pytest.mark.parametrize("step", [STEP_CUSTOM, STEP_PORTAL])
def test_pre_step_only_for_plain_directions(env: Env, step: dict[str, Any]) -> None:
    """A custom exit or a portal step is never opened."""
    stand(env)
    exits_line(env, "(east)")
    assert pre_step(env, step) == []


def test_tags_off_refusal_triggers_alone_handle_a_door(env: Env) -> None:
    """With no exits line the step goes out unopened, and the closed line then opens it."""
    walking(env, STEP_E)
    assert pre_step(env, STEP_E) == []
    env.fake.trigger_regs["door_closed"]()
    assert env.fake.refusals == [("closed", "open e")]
    assert env.fake.mud == []


def test_walk_end_keeps_and_disconnect_forgets_the_closed_set(env: Env) -> None:
    """The current room's closed exits stay when a walk ends, and go with a disconnect."""
    stand(env)
    exits_line(env, "(east)")
    env.plugin._eventcb_walk_done()
    assert pre_step(env, STEP_E) == ["open e"]
    env.plugin._eventcb_walk_failed()
    assert pre_step(env, STEP_E) == ["open e"]
    env.plugin._eventcb_disconnect()
    stand(env)
    assert pre_step(env, STEP_E) == []


def test_pre_step_from_another_room_opens_nothing(env: Env) -> None:
    """A step that starts in a room other than the current one gets no open."""
    stand(env, "2")
    exits_line(env, "(east)")
    assert pre_step(env, STEP_E) == []


def test_goto_asks_each_step_and_opens_only_the_first(env: Env) -> None:
    """Without a walk_step, w, w from a room showing (west) sends open w once."""
    stand(env)
    exits_line(env, "(west)")
    first = {"fromuid": "1", "dir": "w"}
    second = {"fromuid": "2", "dir": "w"}
    assert [pre_step(env, first), pre_step(env, second)] == [["open w"], []]


def test_goto_through_pass_door_opens_nothing(env: Env) -> None:
    """Under pass door neither step of a goto is opened."""
    env.fake.skills_present = True
    env.fake.pass_door = True
    stand(env)
    exits_line(env, "(west)")
    first = {"fromuid": "1", "dir": "w"}
    second = {"fromuid": "2", "dir": "w"}
    assert [pre_step(env, first), pre_step(env, second)] == [[], []]


def test_step_asked_during_the_room_change_sees_the_new_room(env: Env) -> None:
    """Core runs the pre-step inside room.current.set; the plugin's room is already new."""
    seen: list[list[str]] = []
    set_current = env.fake._set_current

    def set_and_ask(uid: str) -> None:
        set_current(uid)
        seen.append(pre_step(env, {"fromuid": uid, "dir": "e"}))

    env.fake._set_current = set_and_ask  # type: ignore[method-assign]
    exits_line(env, "(east)")
    env.move(ROOM_A)
    assert seen == [["open e"]]


def test_room_change_without_an_exits_line_forgets_the_closed_set(env: Env) -> None:
    """A closed set belongs to the room whose exits line came; a room with no line has none."""
    exits_line(env, "(east)")
    env.move(ROOM_A)
    env.move(ROOM_B)
    assert pre_step(env, {"fromuid": "1235", "dir": "e"}) == []


def test_room_change_with_an_exits_line_keeps_the_closed_set(env: Env) -> None:
    """An exits line before the room change is kept for that room."""
    exits_line(env, "(east)")
    env.move(ROOM_A)
    assert pre_step(env, {"fromuid": "1234", "dir": "e"}) == ["open e"]


@pytest.mark.parametrize(
    ("exit_dict", "expected"),
    [
        ({"fromuid": "1", "dir": "open door;jump"}, True),
        ({"fromuid": "1", "dir": "e"}, False),
        ({"fromuid": "*", "dir": "recall"}, False),
        ({"fromuid": "**", "dir": "eqportal:7"}, False),
    ],
)
def test_preference_callback_prefers_only_a_cexit(
    env: Env, exit_dict: dict[str, Any], expected: bool
) -> None:
    """Only a custom exit wins a tie of equal cost."""
    assert env.fake.callbacks["preference"](exit_dict) is expected


NS = "aardwolf.mapper.room."
ALL_FALSE = {
    f"{NS}{name}": False
    for name in (
        "is_shop",
        "is_bank",
        "is_healer",
        "is_trainer",
        "is_questor",
        "is_pk",
        "is_graffiti",
        "is_maze",
        "is_noportal",
        "is_norecall",
    )
}


def test_move_publishes_the_uid_and_the_flags(env: Env) -> None:
    """A move publishes the room uid as text and each flag as a bool."""
    env.move(ROOM_A)
    assert env.fake.state == {**ALL_FALSE, f"{NS}uid": "1234", f"{NS}is_bank": True}


def test_seed_publishes_the_loaded_room(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """A room in the GMCP cache at load is published."""
    env = make(monkeypatch, tmp_path, {"room.info": ROOM_A})
    assert env.fake.state[f"{NS}uid"] == "1234"
    assert env.fake.state[f"{NS}is_bank"] is True


def test_only_changed_values_are_set(env: Env) -> None:
    """A second room sets the names that differ and no others."""
    env.move(ROOM_A)
    env.fake.calls.clear()
    env.move({**ROOM_B, "details": "shop, healer"})
    set_calls = {args[0]: args[1] for args in env.fake.called("libs.state:state.value.set")}
    assert set_calls == {
        f"{NS}uid": "1235",
        f"{NS}is_bank": False,
        f"{NS}is_shop": True,
        f"{NS}is_healer": True,
    }
    assert not env.fake.called("libs.state:state.value.remove")


def test_arriving_again_sets_nothing(env: Env) -> None:
    """The same room again makes no set call."""
    env.move(ROOM_A)
    env.fake.calls.clear()
    env.move(ROOM_A)
    assert not env.fake.called("libs.state:state.value.set")


def test_maze_room_publishes_is_maze(env: Env) -> None:
    """A maze room publishes is_maze."""
    env.move({**ROOM_A, "details": "Maze"})
    assert env.fake.state[f"{NS}is_maze"] is True


def test_noportal_trigger_publishes_the_flag(env: Env) -> None:
    """The noportal line sets is_noportal on the current room, and only that name."""
    env.move(ROOM_A)
    env.fake.rooms["1234"] = {
        "uid": "1234",
        "name": "A Room",
        "area": "aylor",
        "details": {"details": "bank"},
        "flags": [],
    }
    env.fake.calls.clear()
    env.fake.trigger_regs["noportal"]()
    assert env.fake.called("libs.state:state.value.set") == [(f"{NS}is_noportal", True)]
    assert env.fake.state[f"{NS}is_bank"] is True


def test_disconnect_removes_every_value(env: Env) -> None:
    """A disconnect removes all the published room values, and a new arrival publishes again."""
    env.move(ROOM_A)
    env.plugin._eventcb_disconnect()
    assert env.fake.state == {}
    assert len(env.fake.called("libs.state:state.value.remove")) == len(ALL_FALSE) + 1
    env.room_info(ROOM_A)
    assert env.fake.state[f"{NS}uid"] == "1234"


def test_a_refused_set_is_tried_again(env: Env) -> None:
    """A value core refuses is not recorded, so the next publish sets it again."""
    env.fake.state_refused.add(f"{NS}uid")
    env.move(ROOM_A)
    assert f"{NS}uid" not in env.fake.state
    env.fake.state_refused.clear()
    env.fake.calls.clear()
    env.move(ROOM_B)
    assert env.fake.state[f"{NS}uid"] == "1235"
    assert env.fake.called("libs.state:state.value.set")[0] == (f"{NS}uid", "1235")


def test_a_room_without_a_uid_publishes_nothing(env: Env) -> None:
    """A nomap room, with no room known before, publishes nothing."""
    env.move({**ROOM_A, "num": -1})
    assert env.fake.state == {}


def test_an_unmappable_room_removes_the_published_values(env: Env) -> None:
    """Known values are removed when the character enters a room without a number."""
    env.move(ROOM_A)
    assert env.fake.state["aardwolf.mapper.room.uid"] == "1234"
    env.move({**ROOM_A, "num": -1})
    assert env.fake.state == {}


# unmappable rooms (#459)


def test_unmappable_room_forgets_the_current_room(env: Env) -> None:
    """The room is unknown there: no flag, and the way back is a normal arrival."""
    env.move(ROOM_A)
    adds = len(env.fake.called(f"{MAPPER}:room.add"))
    asks = len(env.fake.called("libs.net.protocols:gmcp.send"))
    env.move({**ROOM_A, "num": -1})
    assert env.plugin._current is None
    assert env.plugin._previous is None
    assert env.fake.called(f"{MAPPER}:room.current.clear") == [()]
    assert env.fake.current is None
    env.fake.trigger_regs["noportal"]()
    env.fake.trigger_regs["norecall"]()
    assert len(env.fake.called(f"{MAPPER}:room.add")) == adds
    assert env.sent == []
    assert len(env.fake.called("libs.net.protocols:gmcp.send")) == asks
    env.move(ROOM_A)
    assert env.fake.called(f"{MAPPER}:room.current.set") == [("1234",), ("1234",)]
    assert env.fake.current == "1234"


@pytest.mark.parametrize("num", [0, -1, "-1"])
def test_second_unmappable_room_does_nothing(env: Env, num: object) -> None:
    """Only the first room without a number clears the current room."""
    env.move(ROOM_A)
    env.move({**ROOM_A, "num": num})
    env.move({**ROOM_A, "num": -1})
    assert env.fake.called(f"{MAPPER}:room.current.clear") == [()]


@pytest.mark.parametrize("bad", [None, "x", [1], {"name": "No num"}, {"num": "abc"}, {"num": None}])
def test_malformed_room_info_changes_nothing(env: Env, bad: object) -> None:
    """A message with no usable num is ignored, the current room stays."""
    env.move(ROOM_A)
    env.fake.record = {"to": bad}
    env.plugin._eventcb_move_room()
    assert env.plugin._current == "1234"
    assert not env.fake.called(f"{MAPPER}:room.current.clear")


def test_arrival_after_an_unmappable_room_is_processed_once(env: Env) -> None:
    """room.info and move_room both carry the same room; it is taken once."""
    env.move(ROOM_A)
    env.move({**ROOM_A, "num": -1})
    env.room_info({**ROOM_A, "num": -1})
    assert env.plugin._current is None
    env.room_info(ROOM_B)
    env.move(ROOM_B)
    assert env.fake.called(f"{MAPPER}:room.current.set") == [("1234",), ("1235",)]


def test_unmappable_room_forgets_the_learned_command(env: Env) -> None:
    """A command that led into an unmappable room is not learned for the next room."""
    env.move(ROOM_A)
    env.plugin._learner.sent("enter", "1234", env.plugin._now())
    env.move({**ROOM_A, "num": -1})
    env.move(ROOM_B)
    assert env.plugin._learner.arrived("1235", env.plugin._now(), 5.0) is None


def test_unmappable_room_forgets_the_closed_exits(env: Env) -> None:
    """The last exits line does not carry over."""
    env.move(ROOM_A)
    env.plugin._closed = frozenset({"n"})
    env.plugin._exit_set = frozenset({"n", "s"})
    env.plugin._exits_seen = True
    env.move({**ROOM_A, "num": -1})
    assert env.plugin._closed == frozenset()
    assert env.plugin._exit_set == frozenset()
    assert env.plugin._exits_seen is False


def test_cexit_through_an_unmappable_room_is_stored_to_the_numbered_room(
    env: Env, delays: list[float]
) -> None:
    """A command path A -> (unmappable) -> B keeps its recording and stores A -> B."""
    start_cexit(env)
    env.move({**ROOM_A, "num": -1})
    assert env.plugin._pending_cexit is not None
    env.move(ROOM_B)
    assert env.fake.called(f"{MAPPER}:exit.add") == [("1234", CEXIT, "1235", 1, {"level": 50})]
    assert env.plugin._pending_cexit is None


# door memory (#316)


def door_exits(env: Env, uid: str, *specs: tuple[str, str, object]) -> None:
    """Give a room stored exits: (direction, touid, requirement), each with cost 3."""
    env.fake.exits[uid] = [
        {"fromuid": uid, "dir": d, "touid": to, "cost": 3, "requirement": req}
        for d, to, req in specs
    ]


def stored(env: Env, uid: str, direction: str) -> dict[str, Any]:
    """Return a stored exit of the fake."""
    return next(e for e in env.fake.exits[uid] if e["dir"] == direction)


def test_arrival_learns_the_closed_exit_of_the_exits_line(env: Env) -> None:
    """The closed direction is flagged, with touid and cost kept; the open one is left alone."""
    door_exits(env, "1234", ("n", "1235", None), ("s", "1236", None))
    exits_line(env, "(north) south")
    env.move(ROOM_A)
    assert exits_added(env) == [("1234", "n", "1235", 3, {"door": True})]
    assert stored(env, "1234", "s")["requirement"] is None


def test_arrival_merges_the_flag_into_a_level_requirement(env: Env) -> None:
    """A level lock stays when the door flag is added."""
    door_exits(env, "1234", ("n", "1235", {"level": 40}))
    exits_line(env, "(north)")
    env.move(ROOM_A)
    assert exits_added(env) == [("1234", "n", "1235", 3, {"level": 40, "door": True})]


def test_arrival_writes_nothing_when_the_flag_is_known(env: Env) -> None:
    """A door already flagged is not written again."""
    door_exits(env, "1234", ("n", "1235", {"door": True}))
    exits_line(env, "(north)")
    env.move(ROOM_A)
    assert exits_added(env) == []


def test_arrival_skips_a_requirement_that_is_not_a_dict(env: Env) -> None:
    """An odd requirement is not overwritten."""
    door_exits(env, "1234", ("n", "1235", "odd"))
    exits_line(env, "(north)")
    env.move(ROOM_A)
    assert exits_added(env) == []


def test_arrival_creates_no_exit(env: Env) -> None:
    """A closed direction the map does not list is not stored."""
    door_exits(env, "1234", ("n", "1235", None))
    exits_line(env, "(east)")
    env.move(ROOM_A)
    assert exits_added(env) == []
    assert [e["dir"] for e in env.fake.exits["1234"]] == ["n"]


def test_arrival_without_an_exits_line_learns_nothing(env: Env) -> None:
    """With no exits line there is nothing to learn."""
    door_exits(env, "1234", ("n", "1235", None))
    env.move(ROOM_A)
    assert exits_added(env) == []


def test_pre_step_learns_a_fresh_tag(env: Env) -> None:
    """A step from the current room whose exit shows closed is opened and remembered."""
    door_exits(env, "1", ("e", "2", None))
    stand(env)
    exits_line(env, "(east)")
    assert pre_step(env, STEP_E) == ["open e"]
    assert exits_added(env) == [("1", "e", "2", 3, {"door": True})]
    assert pre_step(env, STEP_E) == ["open e"]
    assert len(exits_added(env)) == 1


def test_door_closed_line_on_a_walk_step_learns_the_door(env: Env) -> None:
    """The refusal is as before, and the step's exit becomes a door."""
    door_exits(env, "1", ("e", "2", {"level": 5}), ("w", "0", None))
    walking(env, STEP_E)
    env.fake.trigger_regs["door_closed"]()
    assert env.fake.refusals == [("closed", "open e")]
    assert exits_added(env) == [("1", "e", "2", 3, {"level": 5, "door": True})]


def test_wards_line_on_a_walk_step_learns_warded(env: Env) -> None:
    """The wards line flags the exit as a warded door; an existing door gains the flag."""
    door_exits(env, "1", ("e", "2", {"door": True}))
    walking(env, STEP_E)
    env.fake.trigger_regs["door_wards"]()
    assert env.fake.refusals == [("closed", "open e")]
    assert stored(env, "1", "e")["requirement"] == {"door": True, "warded": True}
    env.fake.trigger_regs["door_wards"]()
    assert len(exits_added(env)) == 1


@pytest.mark.parametrize("step", [STEP_CUSTOM, STEP_PORTAL])
def test_door_lines_on_a_custom_or_portal_step_learn_nothing(
    env: Env, step: dict[str, Any]
) -> None:
    """Only a plain direction becomes a door."""
    door_exits(env, "1", ("enter gate", "2", None))
    walking(env, step)
    env.fake.trigger_regs["door_closed"]()
    env.fake.trigger_regs["door_wards"]()
    assert env.fake.refusals == [("blocked", ""), ("blocked", "")]
    assert exits_added(env) == []


def known_door(*, warded: bool = False) -> dict[str, Any]:
    """Return the requirement of a remembered door."""
    return {"door": True, "warded": True} if warded else {"door": True}


def goto_route(env: Env) -> list[dict[str, Any]]:
    """Return four steps along room 1 to 5, with doors known at the second and fourth."""
    return [
        {"fromuid": "1", "dir": "e", "touid": "2", "requirement": None},
        {"fromuid": "2", "dir": "e", "touid": "3", "requirement": known_door()},
        {"fromuid": "3", "dir": "n", "touid": "4", "requirement": None},
        {"fromuid": "4", "dir": "n", "touid": "5", "requirement": known_door()},
    ]


def test_goto_opens_before_every_known_door(env: Env) -> None:
    """Of four steps, only the two known doors are opened, each once."""
    stand(env)
    assert [pre_step(env, step) for step in goto_route(env)] == [[], ["open e"], [], ["open n"]]


def test_pass_door_skips_a_plain_door_but_not_a_warded_one(env: Env) -> None:
    """Under pass door a warded door is still opened; with it off both are."""
    stand(env)
    plain = {"fromuid": "1", "dir": "e", "requirement": known_door()}
    warded = {"fromuid": "2", "dir": "e", "requirement": known_door(warded=True)}
    env.fake.skills_present = True
    env.fake.pass_door = True
    assert [pre_step(env, plain), pre_step(env, warded)] == [[], ["open e"]]
    env.fake.pass_door = False
    assert [pre_step(env, plain), pre_step(env, warded)] == [["open e"], ["open e"]]


def test_a_door_learned_on_arrival_is_opened_on_the_next_pass(env: Env) -> None:
    """After the run stopped, the tag at arrival learns the door; the stored flag alone opens it."""
    door_exits(env, "1234", ("n", "1235", None))
    exits_line(env, "(north)")
    env.move(ROOM_A)
    env.plugin._forget_closed()
    step = {"fromuid": "1234", "dir": "n", "requirement": stored(env, "1234", "n")["requirement"]}
    assert pre_step(env, step) == ["open n"]


def test_goto_wards_line_teaches_the_stopped_step(env: Env) -> None:
    """With pass door up, a wards line after a goto flags the step's exit warded: nothing is
    retried or opened, and the next pass opens it."""
    env.fake.skills_present = True
    env.fake.pass_door = True
    door_exits(env, "2", ("e", "3", None))
    route = goto_route(env)
    route[1]["requirement"] = None
    route[3]["requirement"] = None
    assert [pre_step(env, step) for step in route] == [[], [], [], []]
    env.plugin._current = "2"
    env.fake.trigger_regs["door_wards"]()
    assert exits_added(env) == [("2", "e", "3", 3, {"door": True, "warded": True})]
    assert env.fake.refusals == []
    assert env.fake.mud == []
    again = {**route[1], "requirement": stored(env, "2", "e")["requirement"]}
    assert pre_step(env, route[0]) == []
    assert pre_step(env, again) == ["open e"]


def test_goto_closed_line_learns_a_plain_door(env: Env) -> None:
    """The closed line during a goto flags a door, not warded, and sends nothing."""
    door_exits(env, "2", ("e", "3", None))
    for step in goto_route(env):
        pre_step(env, {**step, "requirement": None})
    env.plugin._current = "2"
    env.fake.trigger_regs["door_closed"]()
    assert exits_added(env) == [("2", "e", "3", 3, {"door": True})]
    assert env.fake.refusals == []


def test_door_lines_with_no_route_and_no_walk_are_blocked(env: Env) -> None:
    """Without a route or a walk the line keeps its old meaning."""
    env.plugin._current = "2"
    env.fake.trigger_regs["door_wards"]()
    assert env.fake.refusals == [("blocked", "")]
    assert exits_added(env) == []


def test_goto_route_ends_on_arrival_elsewhere_or_at_the_target(env: Env) -> None:
    """A room the route does not leave, or its last target, ends it and the door group."""
    route = [
        {"fromuid": "1234", "dir": "e", "touid": "1236"},
        {"fromuid": "1236", "dir": "w", "touid": "1234"},
    ]
    for step in route:
        pre_step(env, step)
    assert env.fake.groups[DOORS_GROUP] is True
    env.move(ROOM_C)
    assert env.plugin._route == route
    env.move(ROOM_A)
    assert env.plugin._route == []
    assert env.fake.groups[DOORS_GROUP] is False
    pre_step(env, route[0])
    env.move(ROOM_B)
    assert env.plugin._route == []


def test_walk_step_and_disconnect_clear_the_route(env: Env) -> None:
    """A core walk, or a dropped link, forgets the goto route."""
    pre_step(env, STEP_E)
    env.plugin._eventcb_walk_step()
    assert env.plugin._route == []
    pre_step(env, STEP_E)
    env.plugin._eventcb_disconnect()
    assert env.plugin._route == []


def test_a_walking_walk_does_not_record_a_route(env: Env) -> None:
    """The core walk reports its own steps; its pre-steps leave no route."""
    walking(env, STEP_E)
    pre_step(env, STEP_E)
    assert env.plugin._route == []


# exits line attribution (#316)


def debug_lines(env: Env, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Collect the plugin's debug lines, formatted."""
    lines: list[str] = []
    monkeypatch.setattr(
        env.plugin, "_debug", lambda message, *args: lines.append(message % args), raising=False
    )
    return lines


def step_from(uid: str, direction: str, touid: str) -> dict[str, Any]:
    """Return a plain walk step."""
    return {"fromuid": uid, "dir": direction, "touid": touid, "requirement": None}


def test_exits_line_after_the_room_info_is_learned_on_that_room(env: Env) -> None:
    """The room info came first: the pre-step learns when the full direction set matches."""
    door_exits(env, "1234", ("n", "1235", None), ("s", "1236", None))
    env.move(ROOM_A)
    exits_line(env, "(north) south")
    assert pre_step(env, step_from("1234", "n", "1235")) == ["open n"]
    assert exits_added(env) == [("1234", "n", "1235", 3, {"door": True})]


def test_exits_line_of_the_previous_room_is_not_learned_on_arrival(
    env: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A line that lists the previous room's exits, seen before the new room, learns nothing."""
    lines = debug_lines(env, monkeypatch)
    door_exits(env, "1234", ("n", "1235", None), ("s", "1236", None))
    door_exits(env, "1235", ("s", "1234", None))
    env.move(ROOM_A)
    exits_line(env, "(north) south")
    env.move(ROOM_B)
    assert exits_added(env) == []
    assert lines == ["exits line is not room 1235: it belongs to room 1234"]


def test_exits_line_with_equal_sets_is_ambiguous_on_arrival(
    env: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    """When the previous and the new room have the same plain exits, nothing is learned."""
    lines = debug_lines(env, monkeypatch)
    door_exits(env, "1234", ("s", "1235", None))
    door_exits(env, "1235", ("s", "1234", None))
    env.move(ROOM_A)
    exits_line(env, "(south)")
    env.move(ROOM_B)
    assert exits_added(env) == []
    assert lines == ["exits line is ambiguous between room 1235 and room 1234"]


def test_exits_line_with_an_unmapped_exit_learns_nothing(
    env: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A listed direction the map does not have means the line cannot be tied to the room."""
    lines = debug_lines(env, monkeypatch)
    door_exits(env, "1234", ("n", "1235", None))
    exits_line(env, "(north) south")
    env.move(ROOM_A)
    assert exits_added(env) == []
    assert lines == ["exits line matches neither room 1234 nor room None"]


def test_exits_line_for_the_first_room_matches_with_no_previous_room(env: Env) -> None:
    """With no previous room there is no ambiguity."""
    door_exits(env, "1234", ("n", "1235", None))
    exits_line(env, "(north)")
    env.move(ROOM_A)
    assert exits_added(env) == [("1234", "n", "1235", 3, {"door": True})]


def test_pre_step_learns_nothing_when_the_line_is_the_previous_rooms(
    env: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The open is still sent, but the door is not learned on the current room."""
    lines = debug_lines(env, monkeypatch)
    door_exits(env, "1234", ("n", "1235", None), ("s", "1236", None))
    door_exits(env, "1235", ("s", "1234", None), ("e", "1237", None))
    env.move(ROOM_A)
    env.move(ROOM_B)
    exits_line(env, "north (south)")
    assert pre_step(env, step_from("1235", "s", "1234")) == ["open s"]
    assert exits_added(env) == []
    exits_line(env, "(south) east")
    assert pre_step(env, step_from("1235", "s", "1234")) == ["open s"]
    assert exits_added(env) == [("1235", "s", "1234", 3, {"door": True})]
    assert lines[0] == "exits line is not room 1235: it belongs to room 1234"


def test_pre_step_learns_nothing_when_the_line_is_ambiguous(
    env: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Equal plain exits in the current and previous room: the open goes, nothing is learned."""
    lines = debug_lines(env, monkeypatch)
    door_exits(env, "1234", ("s", "1235", None))
    door_exits(env, "1235", ("s", "1234", None))
    env.move(ROOM_A)
    env.move(ROOM_B)
    exits_line(env, "(south)")
    assert pre_step(env, step_from("1235", "s", "1234")) == ["open s"]
    assert exits_added(env) == []
    assert lines == ["exits line is ambiguous between room 1235 and room 1234"]


def test_disconnect_forgets_the_previous_room(env: Env) -> None:
    """After a disconnect no room is a candidate."""
    env.move(ROOM_A)
    env.move(ROOM_B)
    assert env.plugin._previous == "1234"
    env.plugin._eventcb_disconnect()
    assert env.plugin._previous is None


# an item portal followed by a door in one goto (#347)


def goto(env: Env, walk_id: int, *steps: dict[str, Any]) -> list[str]:
    """Run a goto's steps as the core mapper's `_goto_commands` does, with one walk_id."""
    commands: list[str] = []
    run: list[dict[str, Any]] = []
    before: list[str] = []
    movement = env.fake.callbacks["movement"]
    for raw in steps:
        step = {**raw, "walk_id": walk_id}
        extras = env.fake.callbacks["step"](step)
        if run and extras:
            commands.extend([*before, *movement(run)])
            run, before = [], []
        if not run:
            before = extras
        run.append(step)
    if run:
        commands.extend([*before, *movement(run)])
    return commands


DOOR_N: dict[str, Any] = {"fromuid": "1236", "dir": "n", "requirement": {"door": True}}
DOOR_W: dict[str, Any] = {"fromuid": "1237", "dir": "w", "requirement": {"door": True}}


def test_goto_door_after_a_portal_is_sent_in_order_after_landing(env: Env) -> None:
    """A door after the portal keeps the whole tail held: move, open, then the rest in order."""
    stock_eq(env)
    steps = [PORTAL_STEP, {"fromuid": "1235", "dir": "e"}, DOOR_N, {"fromuid": "1238", "dir": "s"}]
    assert goto(env, 1, *steps) == []
    assert env.fake.mud == [ENTER]
    env.move(ROOM_B)
    env.run_tasks()
    assert env.fake.mud == [ENTER, ["e"], ["open n"], ["run ns"]]
    assert env.plugin._held_walk is None


def test_goto_two_doors_after_a_portal(env: Env) -> None:
    """Each door after a portal gets its open in front of its own step."""
    stock_eq(env)
    steps = [PORTAL_STEP, DOOR_N, {"fromuid": "1238", "dir": "s"}, DOOR_W]
    assert goto(env, 1, *steps) == []
    env.move(ROOM_B)
    env.run_tasks()
    assert env.fake.mud == [ENTER, ["open n"], ["run ns"], ["open w"], ["w"]]


def test_goto_new_walk_id_cancels_the_held_walk(env: Env) -> None:
    """A goto with another walk_id drops the held walk of the first one."""
    stock_eq(env)
    goto(env, 1, PORTAL_STEP, DOOR_N)
    assert bool(env.plugin._held_walk)
    assert goto(env, 2, {"fromuid": "5", "dir": "n"}) == ["n"]
    assert env.plugin._held_walk is None
    env.move(ROOM_B)
    env.run_tasks()
    assert env.fake.mud == [ENTER]


def test_goto_without_a_portal_is_unchanged(env: Env) -> None:
    """A path with a door and no portal splits the run at the door as before."""
    steps = [{"fromuid": "1", "dir": "n"}, DOOR_N, {"fromuid": "1238", "dir": "s"}]
    assert goto(env, 1, *steps) == ["n", "open n", "run ns"]
    assert env.plugin._after_portal is None
    assert env.fake.callbacks["step"]({**DOOR_N, "walk_id": 3}) == ["open n"]


def test_goto_door_before_the_portal_opens_at_once(env: Env) -> None:
    """A door ahead of the portal is opened as before; the portal's tail stays held."""
    stock_eq(env)
    steps = [DOOR_N, PORTAL_STEP, {"fromuid": "1235", "dir": "e"}]
    assert goto(env, 1, *steps) == ["open n", "n"]
    assert env.fake.mud == []
    env.run_tasks()
    assert env.fake.mud == [ENTER]
    env.move(ROOM_B)
    env.run_tasks()
    assert env.fake.mud == [ENTER, ["e"]]


def test_movement_with_the_held_walk_id_is_appended(env: Env) -> None:
    """A movement call of the held walk joins the held chunks and does not bump the token."""
    stock_eq(env)
    movement = env.fake.callbacks["movement"]
    first = [{**PORTAL_STEP, "walk_id": 4}, {"fromuid": "1235", "dir": "e", "walk_id": 4}]
    assert movement(first) == []
    token = env.plugin._send_token
    assert movement([{"fromuid": "1236", "dir": "n", "walk_id": 4}]) == []
    assert env.plugin._send_token == token
    env.move(ROOM_B)
    env.run_tasks()
    assert env.fake.mud == [ENTER, ["e"], ["n"]]


def test_walk_step_by_step_defers_nothing(env: Env) -> None:
    """While the core mapper walks step by step, an open after a portal is returned at once."""
    stock_eq(env)
    env.fake.callbacks["step"]({**PORTAL_STEP, "walk_id": 1})
    assert env.plugin._after_portal == (1, {})
    walking(env, DOOR_N)
    assert env.fake.callbacks["step"]({**DOOR_N, "walk_id": 1}) == ["open n"]
    assert env.plugin._after_portal == (1, {})


def test_walk_failed_clears_the_walk_state(env: Env) -> None:
    """A failed walk forgets the held walk, its id and the kept-back opens."""
    stock_eq(env)
    goto(env, 1, PORTAL_STEP, DOOR_N)
    assert bool(env.plugin._after_portal)
    held_id = env.plugin._held_id
    assert held_id == 1
    env.plugin._eventcb_walk_failed()
    assert env.plugin._held_walk is None
    assert env.plugin._held_id is None
    assert env.plugin._after_portal is None
    assert env.plugin._movement_id is None


def test_step_without_a_walk_id_is_not_deferred(env: Env) -> None:
    """A step with no int walk_id (or a bool) keeps the old behavior."""
    stock_eq(env)
    env.fake.callbacks["step"](PORTAL_STEP)
    assert env.fake.callbacks["step"](DOOR_N) == ["open n"]
    env.fake.callbacks["step"]({**PORTAL_STEP, "walk_id": True})
    assert env.fake.callbacks["step"]({**DOOR_N, "walk_id": True}) == ["open n"]


# direction words and doors (#397)

STEP_DOWN: dict[str, Any] = {"fromuid": "1", "dir": "down"}


def test_closed_line_on_a_direction_word_step_opens_the_plain_direction(env: Env) -> None:
    """A step named down opens d, and the door is flagged on both exits."""
    door_exits(env, "1", ("d", "2", None), ("down", "2", None))
    walking(env, STEP_DOWN)
    env.fake.trigger_regs["door_closed"]()
    assert env.fake.refusals == [("closed", "open d")]
    assert stored(env, "1", "d")["requirement"] == {"door": True}
    assert stored(env, "1", "down")["requirement"] == {"door": True}


def test_wards_line_on_a_direction_word_step_flags_both_exits_warded(env: Env) -> None:
    """The wards line flags the plain exit and its word as warded doors."""
    door_exits(env, "1", ("e", "2", None), ("east", "2", None))
    walking(env, {"fromuid": "1", "dir": "east"})
    env.fake.trigger_regs["door_wards"]()
    assert env.fake.refusals == [("closed", "open e")]
    assert stored(env, "1", "e")["requirement"] == {"door": True, "warded": True}
    assert stored(env, "1", "east")["requirement"] == {"door": True, "warded": True}


def test_pre_step_opens_for_a_door_flag_on_the_plain_twin(env: Env) -> None:
    """A word step opens from the flag of the plain exit, nothing more in the step itself."""
    door_exits(env, "1", ("d", "2", known_door()), ("down", "2", None))
    assert pre_step(env, {**STEP_DOWN, "requirement": None}) == ["open d"]


def test_pre_step_opens_for_a_closed_tag_on_a_word_step(env: Env) -> None:
    """The exits line shows (down) closed, and the word step opens d."""
    door_exits(env, "1", ("d", "2", None), ("down", "2", None))
    stand(env)
    exits_line(env, "(down) north")
    assert pre_step(env, STEP_DOWN) == ["open d"]


def test_pre_step_word_step_under_pass_door(env: Env) -> None:
    """Pass door skips an unwarded door of the plain twin, and not a warded one."""
    env.fake.skills_present = True
    env.fake.pass_door = True
    door_exits(env, "1", ("d", "2", known_door()), ("down", "2", None))
    assert pre_step(env, STEP_DOWN) == []
    door_exits(env, "1", ("d", "2", known_door(warded=True)), ("down", "2", None))
    assert pre_step(env, STEP_DOWN) == ["open d"]


def test_goto_closed_line_on_a_word_step_learns_the_door(env: Env) -> None:
    """A goto through a down custom exit learns the door on d and down, and sends nothing."""
    door_exits(env, "2", ("d", "3", None), ("down", "3", None))
    steps = [
        {"fromuid": "1", "dir": "e", "touid": "2", "requirement": None},
        {"fromuid": "2", "dir": "down", "touid": "3", "requirement": None},
    ]
    for step in steps:
        pre_step(env, step)
    env.plugin._current = "2"
    env.fake.trigger_regs["door_closed"]()
    assert stored(env, "2", "d")["requirement"] == {"door": True}
    assert stored(env, "2", "down")["requirement"] == {"door": True}
    assert env.fake.refusals == []


def test_a_word_step_from_anywhere_is_still_blocked(env: Env) -> None:
    """A portal or recall step named like a direction has no door."""
    walking(env, {"fromuid": "*", "dir": "down"})
    env.fake.trigger_regs["door_closed"]()
    assert env.fake.refusals == [("blocked", "")]


@pytest.mark.parametrize("word", ["down", "N", "east", " up "])
def test_cexit_refuses_a_direction_word(env: Env, word: str) -> None:
    """Recording and -t both refuse a direction, and nothing is stored or sent."""
    env.fake.rooms["1"] = {"uid": "1"}
    env.fake.rooms["2"] = {"uid": "2"}
    env.fake.args = {"command": [word], "level": 0, "timeout": 0, "touid": "2", "fromuid": "1"}
    assert not env.plugin._command_cexit().success
    result = start_cexit(env, command=[word])
    assert not result.success
    assert env.fake.called(f"{MAPPER}:exit.add") == []
    assert env.fake.mud == []
    assert env.plugin._pending_cexit is None
