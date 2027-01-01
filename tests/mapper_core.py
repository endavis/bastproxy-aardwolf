"""The real core mapper wired to the Aardwolf mapper plugin, shared by the tests.

Events go from either plugin to both through each handler's ``event_registration``, typed lines
go through the core commands plugin, which decides whether ``commands_args_modify`` is raised,
and everything sent to the MUD by either plugin is recorded in one ordered list.

bastproxy is imported inside functions, as importing it needs BASTPROXY_HOME.
"""

import argparse
import asyncio
import contextlib
from collections.abc import Callable, Coroutine, Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock

import pytest
from sqlite_support import skip_syncs
from test_mapper_plugin import PLUGIN_ID, FakeApi

from aardwolf.mapper.libs import (
    AYLOR_RECALL_UID,
    EVENT_DISCONNECT,
    EVENT_MOVE_ROOM,
    SPEEDWALKS_ENTRIES,
    Speedwalk,
    portal_marker,
)

CORE_ID = "plugins.client.mapper"
PORTAL = 100
DOOR = {"door": True}
CONTINENT = {"100": 0, "101": 1, "103": 3}


def _info(uid: str, area: str, x: int | None = None) -> dict[str, Any]:
    """Return a room.info message; a room with ``x`` is a continent cell."""
    return {
        "num": int(uid),
        "name": f"Room {uid}",
        "zone": area,
        "terrain": "city",
        "exits": {},
        "coord": {"id": 0, "x": -1 if x is None else x, "y": 0, "cont": 0 if x is None else 1},
    }


class _Record(dict[str, Any]):
    """The event record of a typed line."""

    def addupdate(self, *_args: object, **_kwargs: object) -> None:
        pass


class CoreWorld:
    """Both mapper plugins on one event bus, one API table and one list of sends."""

    def __init__(self, tmp_path: Path) -> None:
        from bastproxy.plugins.client.mapper.libs._graph import MapGraph
        from bastproxy.plugins.client.mapper.libs._schema import TABLES
        from bastproxy.plugins.client.mapper.libs._store import MapStore
        from bastproxy.plugins.client.mapper.plugin._mapper import MapperPlugin as CoreMapper
        from bastproxy.plugins.core.sqldb.libs._sqlite import create_database

        from aardwolf.mapper.plugin._mapper import MapperPlugin

        self.mud: list[str] = []
        # core APIs that api.exists reports as not there
        self.missing: set[str] = set()
        self.client: list[str] = []
        self.events: list[str] = []
        self.tasks: list[tuple[str, Coroutine[Any, Any, None]]] = []
        self.records: list[dict[str, Any]] = []
        self.handlers: dict[str, list[tuple[int, Callable[[], None]]]] = {}
        self.fake = FakeApi()
        self.fake.web = False
        self.fake.gmcp["char.status.level"] = 50
        self.fake.settings.update(
            maxdepth=300,
            shownotes=True,
            reroute=True,
            find_limit=50,
            find_sort=False,
            localdepth=10,
        )

        core: Any = CoreMapper.__new__(CoreMapper)
        core.plugin_id = CORE_ID
        core._phook_init_plugin()
        skip_syncs()
        self.database = create_database(CORE_ID, "map", TABLES, directory=tmp_path)
        core.store = MapStore(self.database)
        core.graph = MapGraph()
        core.api = self.api
        self.core = core

        plugin: Any = MapperPlugin.__new__(MapperPlugin)
        plugin.plugin_id = PLUGIN_ID
        plugin.plugin_info = SimpleNamespace(data_directory=tmp_path)
        plugin.api = self.api
        plugin._client = self.client.extend
        plugin._phook_init_plugin()
        plugin._phook_initialize()
        plugin._phook_goto_end()
        self.plugin = plugin

        for owner in (core, plugin):
            self._subscribe(owner)
        self._build_map()

    # the bus and the APIs

    def _subscribe(self, owner: object) -> None:
        for name in dir(type(owner)):
            if not name.startswith("_eventcb_"):
                continue
            for item in getattr(getattr(type(owner), name), "event_registration", []):
                self.handlers.setdefault(item["event_name"], []).append(
                    (item["priority"], getattr(owner, name))
                )

    def raise_event(self, name: str, event_args: dict[str, Any] | None = None) -> SimpleNamespace:
        """Call the handlers of an event; events nest, so the records are a stack."""
        record = dict(event_args or {})
        self.events.append(name.removeprefix(f"ev_{CORE_ID}_"))
        self.records.append(record)
        try:
            for _, handler in sorted(self.handlers.get(name, []), key=lambda item: item[0]):
                handler()
        finally:
            self.records.pop()
        return SimpleNamespace(event_data=record)

    def api(self, name: str) -> Callable[..., Any]:
        owner, _, call = name.partition(":")
        if owner == CORE_ID:
            if call in self.missing:
                raise KeyError(name)
            method: Callable[..., Any] = getattr(self.core, f"_api_{call.replace('.', '_')}")
            return method
        shared: dict[str, Callable[..., Any]] = {
            "libs.asynch:task.add": lambda coro, task: self.tasks.append((task, coro)),
            "plugins.core.events:event.raise": self.raise_event,
            "libs.api:api.exists": self._exists,
            "plugins.core.commands:command.run": self._command_run,
            "plugins.core.events:event.current.record.get": lambda: (
                self.records[-1] if self.records else None
            ),
        }
        if name in shared:
            return shared[name]
        return self.fake(name)

    def _exists(self, name: str) -> bool:
        owner, _, call = name.partition(":")
        if owner != CORE_ID:
            return bool(self.fake("libs.api:api.exists")(name))
        return call not in self.missing and hasattr(self.core, f"_api_{call.replace('.', '_')}")

    def _command_run(self, _plugin_id: str, name: str) -> tuple[bool, list[str]]:
        """Run a core mapper command for a plugin, as command.run does."""
        self.fake.args = {}
        result = getattr(self.core, f"_command_{name}")()
        return result.success, list(result.message)

    # tasks

    def search(self) -> None:
        """Run the core mapper's path searches, and the ones they start."""
        while True:
            index = next((i for i, t in enumerate(self.tasks) if t[0].startswith(CORE_ID)), None)
            if index is None:
                return
            asyncio.run(self.tasks.pop(index)[1])

    def run(self, kind: str, monkeypatch: pytest.MonkeyPatch) -> None:
        """Run the plugin's queued tasks of one kind, their sleeps returning at once."""
        real = asyncio.sleep

        async def no_wait(_delay: float, result: object = None) -> object:
            await real(0)
            return result

        name = f"{PLUGIN_ID}:{kind}"
        with monkeypatch.context() as patched:
            patched.setattr(asyncio, "sleep", no_wait)
            ready = [t for t in self.tasks if t[0] == name]
            self.tasks = [t for t in self.tasks if t[0] != name]
            for _, coro in ready:
                asyncio.run(coro)

    def close(self) -> None:
        for _, coro in self.tasks:
            coro.close()
        self.database.close()

    # the world

    def _build_map(self) -> None:
        """A made-up map.

        Town: 32418 - 1 - 2 = 3 (a door), a held custom exit 2 -> 4, an item portal from 1.
        The area kimr has no path to it, only a speedwalk; the tower is reached from the
        continent, where the stored exits have a gap.
        """
        add_exit = self.core._api_exit_add
        for uid in (AYLOR_RECALL_UID, "1", "2", "3", "4"):
            self.add_room(uid, "aylor")
        for uid, x in CONTINENT.items():
            self.add_room(uid, "cont1", x)
        self.add_room("900", "tower")
        self.add_room("800", "kimr")
        add_exit("1", "w", AYLOR_RECALL_UID)
        add_exit(AYLOR_RECALL_UID, "e", "1")
        add_exit("1", "n", "2")
        add_exit("2", "s", "1")
        add_exit("2", "e", "3", 1, DOOR)
        add_exit("3", "w", "2")
        add_exit("2", "climb;wait(5);enter hole", "4")
        add_exit("103", "u", "900")
        self.plugin.speedwalks[SPEEDWALKS_ENTRIES] = {
            "kimr": Speedwalk("kimr", "Kimr's Farm", "kimr", ("run 2s",), "").to_dict()
        }

    def add_room(self, uid: str, area: str, x: int | None = None) -> None:
        """Store a room; one without ``x`` is on no continent."""
        self.core._api_room_add(
            {
                "uid": uid,
                "name": f"Room {uid}",
                "area": area,
                "x": x,
                "y": None if x is None else 0,
            }
        )

    def add_portal(self) -> None:
        """Carry a portal item to room 3, with another item held before it."""
        self.fake.eq.add(PORTAL)
        self.fake.eq.add(200, "a lantern", itype=1, container="Worn")
        self.fake.eq.worn["hold"] = 200
        self.fake.eq.lands = "hold"
        self.core._api_exit_add("*", portal_marker(PORTAL), "3")

    def move(self, uid: str) -> None:
        """The character arrives in a stored room."""
        room = self.core._api_room_get(uid)
        x = CONTINENT.get(uid)
        self.raise_event(EVENT_MOVE_ROOM, {"to": _info(uid, str(room["area"]), x)})

    def disconnect(self) -> None:
        self.raise_event(EVENT_DISCONNECT)

    # what the user does

    def type_line(self, text: str) -> None:
        """Type a core mapper command, such as ``stop`` or ``goto 3``."""
        from bastproxy.plugins.core.commands.libs._command import CommandRunResult
        from bastproxy.plugins.core.commands.plugin._commands import (
            CommandLookup,
            CommandsPlugin,
        )

        command, _, args = text.partition(" ")
        parser = argparse.ArgumentParser(add_help=False, exit_on_error=False)
        parser.add_argument("-h", dest="help", action="store_true")
        if command in ("goto", "walkto"):
            parser.add_argument("uid", nargs="?")
            parser.add_argument("-n", "--noportals", action="store_true")
        elif command == "next":
            parser.add_argument("index", nargs="?", type=int)
            parser.add_argument("-n", "--noportals", action="store_true")

        def run(arg_string: str, **_kwargs: object) -> object:
            parsed = vars(parser.parse_args(arg_string.split()))
            if parsed.pop("help"):
                return CommandRunResult(True, ["help"], "")
            self.fake.args = parsed
            result = getattr(self.core, f"_command_{command}")()
            self.client.extend(result.message)
            return CommandRunResult(True, [], "")

        item = MagicMock()
        item.plugin_id = CORE_ID
        item.name = command
        item.literal_args = False
        item.run.side_effect = run
        commands = MagicMock()
        commands.plugin_id = "plugins.core.commands"
        commands.api = self.api
        commands.find_command.return_value = CommandLookup(item, args, True, "", [])
        record = _Record(
            client_id="c1",
            showinhistory=True,
            line=MagicMock(line=f"#bp.client.mapper.{text}", mask_log=False),
        )
        self.records.append(record)
        try:
            CommandsPlugin.run_internal_command_from_event(commands)
        finally:
            self.records.pop()
        item.run.assert_called_once()

    def web(self, name: str, **data: object) -> dict[str, Any]:
        """Make a web request of the core mapper."""
        from bastproxy.plugins.core.web.libs._request import RequestTable

        table = RequestTable()

        def add(
            owner: str, request: str, handler: Callable[..., Any], *, view_only: bool = False
        ) -> str:
            return table.add(owner, request, handler, view_only=view_only)

        self.core.api = lambda api: (
            add if api == "plugins.core.web:web.request.add" else self.api(api)
        )
        try:
            self.core._phook_add_web_requests()
        finally:
            self.core.api = self.api
        entry = table.get(f"client.mapper.{name}")
        assert entry is not None
        result: dict[str, Any] = entry.handler(data, {"view_only": False, "connection": "c1"})
        return result


@contextlib.contextmanager
def core_world(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[CoreWorld]:
    """Build a world with the character in room 1, recording what both plugins send."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from bastproxy.plugins.client.mapper.plugin import _mapper as core_module
    from bastproxy.plugins.core.commands.plugin import _commands

    from aardwolf.mapper.plugin import _mapper as plugin_module

    sent: list[str] = []

    def to_mud(data: str | list[str]) -> MagicMock:
        # the core mapper sends each command as one string, the plugin a list of them
        sent.extend([data] if isinstance(data, str) else data)
        return MagicMock()

    for module in (core_module, plugin_module):
        monkeypatch.setattr(module, "SendDataDirectlyToMud", to_mud)
    monkeypatch.setattr(plugin_module, "NetworkData", lambda data, **_kwargs: data)
    monkeypatch.setattr(core_module, "NetworkData", lambda data, **_kwargs: data)
    monkeypatch.setattr(_commands, "SendDataDirectlyToClient", MagicMock())

    world = CoreWorld(tmp_path)
    world.mud = sent

    def to_client(data: list[str]) -> MagicMock:
        world.client.extend(data)
        return MagicMock()

    monkeypatch.setattr(core_module, "SendDataDirectlyToClient", to_client)
    world.move("1")
    sent.clear()
    try:
        yield world
    finally:
        world.close()
