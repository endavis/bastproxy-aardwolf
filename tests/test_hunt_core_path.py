"""The hunt's own sends through the real core input path (#399).

Unlike tests/test_hunt_plugin.py, the line the hunt sends here goes through the real
`CommandsPlugin._api_command_line_run`, `execute_line` and the real to-MUD records, so the line
the to-MUD read event delivers has its line ending and the owner the core really gives it.
"""

from collections.abc import Callable, Iterator
from typing import TYPE_CHECKING, Any, cast
from unittest.mock import MagicMock

import pytest
from test_hunt_plugin import CONFIDENT, OFF, Env
from test_hunt_plugin import env as env  # a fixture pytest finds by name

if TYPE_CHECKING:
    from bastproxy.libs.records.rtypes.networkdata import NetworkDataLine

SPLIT_REGEX = r"(?<=[^\|])\|(?=[^\|])"
COMMANDS_ID = "plugins.core.commands"
STOPPED = "Autohunt: stopped, you typed a command"


class FakeConnection:
    """A stand-in mud connection that records what it is sent."""

    def __init__(self) -> None:
        self.sent: list[str] = []

    def send_to(self, line: object) -> None:
        self.sent.append(str(line.line))  # type: ignore[attr-defined]


class Core:
    """The real commands plugin and records, wired to the hunt plugin under test."""

    def __init__(self, env: Env) -> None:
        # imported here because importing bastproxy needs BASTPROXY_HOME, which the env fixture sets
        from bastproxy.libs.api import API
        from bastproxy.plugins.core.commands.plugin._commands import CommandsPlugin

        self.api_class = API
        self.env = env
        self.connection = FakeConnection()
        self.current: dict[str, Any] = {}
        # (line text without its ending, owner) of every to-MUD read event the hunt saw
        self.read: list[tuple[str, str]] = []
        self.commands = CommandsPlugin.__new__(CommandsPlugin)
        self.commands.plugin_id = COMMANDS_ID
        self.commands.api = API(COMMANDS_ID)
        self.commands.current_input_event = None
        self.commands.lastcmd = ""
        self.commands.cmdcount = 0
        self.commands.add_command_to_history = lambda _line: None  # type: ignore[method-assign,assignment]
        self.commands.run_internal_command_from_event = self._run_internal  # type: ignore[method-assign]
        self.settings: dict[str, Any] = {
            "cmdprefix": "#bp",
            "spamcount": 100,
            "antispamcommand": "",
        }
        self.real_api = API("test399")

    def _run_internal(self) -> None:
        """Run a proxy command line: the hunt's own command handlers answer it."""
        record = self.current["record"]
        record["line"].send = False
        words = record["line"].line.split()
        assert words[0] == "#bp.aardwolf.hunt.auto"
        self.env.command(self.env.plugin._command_auto, mob=words[1], rest=[])

    def _event_raise(self, event_name: str, **kwargs: object) -> None:
        data_list = cast("list[NetworkDataLine]", kwargs.get("data_list", []))
        if event_name == "ev_to_mud_data_modify":
            event_args = cast("dict[str, object]", kwargs["event_args"])
            for line in data_list:
                outer = self.current.get("record")
                self.current["record"] = {
                    "line": line,
                    "showinhistory": event_args["showinhistory"],
                    "client_id": event_args["client_id"],
                }
                self.commands._eventcb_check_for_command()
                self.current["record"] = outer
        elif event_name == "ev_to_mud_data_read":
            for line in data_list:
                owner = str(line.parent.owner_id)
                self.read.append((str(line.line).rstrip("\r\n"), owner))
                saved = self.env.fake.record
                self.env.fake.record = {"line": line}
                self.env.plugin._eventcb_mud_sent()
                self.env.fake.record = saved

    def install(self) -> Callable[[], None]:
        """Register the stand-ins on the global API; return the restore function."""

        def setting_set(_pid: str, key: str, value: object) -> None:
            self.settings[key] = value

        stand_ins: dict[str, Callable[..., Any]] = {
            "plugins.core.events:event.raise": self._event_raise,
            "plugins.core.events:event.current.record.get": lambda: self.current.get("record"),
            "plugins.core.proxy:mud.connection.get": lambda: self.connection,
            "plugins.core.settings:setting.get": lambda _pid, key: self.settings[key],
            "plugins.core.settings:setting.set": setting_set,
            "plugins.core.clients:client.list": lambda uuid_only=False: [],
            "plugins.core.clients:client.is.view.client": lambda _uuid: False,
            "plugins.core.clients:client.is.logged.in": lambda _uuid: False,
            "plugins.core.clients:client.send": lambda _uuid, _line: None,
            "plugins.core.proxy:preamble.get": lambda: "#BP",
            "plugins.core.proxy:preamble.color.get": lambda error=False: "@C",
            "plugins.core.colors:colorcode.to.ansicode": lambda text: text,
            "libs.plugins.loader:plugin.id.is.valid": lambda _pid: False,
            # the real command: its caller.owner.get walk gives the commands plugin as owner
            f"{COMMANDS_ID}:command.line.run": self.commands._api_command_line_run,
        }
        api_class = self.api_class
        saved = {name: api_class._class_api.get(name) for name in stand_ins}
        for full_name, func in stand_ins.items():
            top, name = full_name.split(":")
            self.real_api.add(top, name, func, force=True, description="stand-in")

        def restore() -> None:
            for full_name, item in saved.items():
                if item is None:
                    api_class._class_api.pop(full_name, None)
                else:
                    api_class._class_api[full_name] = item

        return restore

    def type(self, text: str, client_id: str = "abc") -> None:
        """Type a line the way a client does: through ProcessDataToMud."""
        from bastproxy.libs.records.rtypes.muddata import ProcessDataToMud
        from bastproxy.libs.records.rtypes.networkdata import NetworkData, NetworkDataLine

        ProcessDataToMud(
            NetworkData(
                [NetworkDataLine(text, originated="client")], owner_id=f"client:{client_id}"
            ),
            client_id=client_id,
        )()


@pytest.fixture
def core(env: Env, monkeypatch: pytest.MonkeyPatch) -> Iterator[Core]:
    """The hunt plugin with its line run routed to the real commands plugin."""
    built = Core(env)
    monkeypatch.setattr(built.api_class, "command_split_regex", SPLIT_REGEX, raising=False)
    restore = built.install()
    fake = env.fake
    plugin = env.plugin

    def routed(name: str) -> Callable[..., Any]:
        if name == f"{COMMANDS_ID}:command.line.run":
            return built.real_api(name)
        return fake(name)

    plugin.api = MagicMock(side_effect=routed)
    plugin.api.command_separator = "^"
    try:
        yield built
    finally:
        restore()


def test_own_send_keeps_auto_hunt_on(core: Core) -> None:
    """A typed auto command starts the hunt; its own `hunt` send and direction do not stop it."""
    env = core.env
    core.type("#bp.aardwolf.hunt.auto goblin")
    assert core.connection.sent == ["hunt goblin\r\n"]
    assert core.read == [("hunt goblin", COMMANDS_ID)]
    assert env.enabled("hunt_next1")
    env.clear()
    env.feed(CONFIDENT)
    assert core.connection.sent[-1] == "north\r\n"
    assert env.enabled("hunt_next1")
    assert OFF not in env.notices


def test_typed_line_stops_auto_hunt(core: Core) -> None:
    """A line really typed for the MUD stops the hunt."""
    env = core.env
    core.type("#bp.aardwolf.hunt.auto goblin")
    env.clear()
    core.type("look")
    assert ("look", "client:abc") in core.read
    assert STOPPED in env.notices
    assert not env.enabled("hunt_next1")


def test_restart_on_another_mob_stays_on(core: Core) -> None:
    """Running auto again for another mob restarts the hunt, and it stays on."""
    env = core.env
    core.type("#bp.aardwolf.hunt.auto goblin")
    core.type("#bp.aardwolf.hunt.auto orc")
    assert core.connection.sent == ["hunt goblin\r\n", "hunt orc\r\n"]
    assert env.enabled("hunt_next1")
    assert STOPPED not in env.notices


def test_typed_line_same_as_consumed_send_stops(core: Core) -> None:
    """Once a send is consumed, a typed line with the same text is a typed line."""
    env = core.env
    core.type("#bp.aardwolf.hunt.auto goblin")
    assert env.plugin._own_sends == []
    env.clear()
    core.type("hunt goblin")
    assert STOPPED in env.notices
    assert not env.enabled("hunt_next1")
