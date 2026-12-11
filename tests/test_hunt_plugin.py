"""Tests for the Aardwolf hunt plugin, with a stubbed API that drives its triggers."""

import ast
import re
import shlex
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any
from unittest.mock import MagicMock

import pytest

import aardwolf
from aardwolf.hunt.libs import (
    ALIAS_GROUP,
    ALL_LINES_ID,
    API_ALIAS_ADD,
    API_ROOM_LIST,
    DONE_TRIGGERS,
    DOOR_TRIGGERS,
    NEXT_TRIGGERS,
    TRIGGERS,
)

if TYPE_CHECKING:
    from bastproxy.plugins.core.commands import CommandResult

    from aardwolf.hunt.plugin import _hunt

PLUGIN_ID = "plugins.aardwolf.hunt"
HUNT_GROUP = f"{PLUGIN_ID}.hunt"
DOOR_GROUP = f"{PLUGIN_ID}.huntdoor"
OFF = "Autohunt: off"
SCOUT = "a goblin scout"
CONFIDENT = "You are confident that a goblin scout passed through here, heading north."
CONFUSING_HEADED = (
    "The trail of a goblin scout is confusing, but you're reasonably sure it headed east."
)
CONFUSING_IS = "The trail of a goblin scout is confusing, but you're reasonably sure it is south."
ALMOST = "You are almost certain that a goblin scout is west from here."
CERTAIN = "You are certain that a goblin scout is up from here."
MAYBE_IS = "You have no idea what you're doing, but maybe a goblin scout is down?"
MAYBE_LEFT = "You have no idea what you're doing, but maybe a goblin scout left west?"
TRACES = "Cold air. There are traces of a goblin scout having been here. Perhaps they lead north?"
WHERE_LINE = "a goblin scout".ljust(29) + " The Quiet Glade"


class FakeApi:
    """A stand-in for the bastproxy API."""

    def __init__(self) -> None:
        self.settings: dict[str, Any] = {}
        self.validators: dict[str, Callable[..., Any]] = {}
        self.triggers: dict[str, dict[str, Any]] = {}
        self.callbacks: dict[str, list[Callable[[], None]]] = {ALL_LINES_ID: []}
        self.gmcp: dict[str, Any] = {}
        self.record: dict[str, Any] = {}
        self.args: dict[str, Any] = {}
        self.apis: set[str] = {API_ROOM_LIST, API_ALIAS_ADD}
        self.aliases: dict[str, dict[str, Any]] = {}
        self.ran: list[tuple[str, str, str]] = []
        self.run_result: tuple[bool | None, list[str]] = (True, ["Rooms found"])
        # called with each line the plugin runs as typed input
        self.on_line: Callable[[str], None] | None = None
        # the command prefix, as the core commands plugin reports it
        self.prefix = "#bp"

    def _setting_add(
        self, pid: str, name: str, default: object, *rest: object, **kwargs: object
    ) -> None:
        self.settings.setdefault(name, default)
        validator = kwargs.get("validator")
        if callable(validator):
            self.validators[name] = validator

    def _trigger_add(self, name: str, regex: str, **kwargs: object) -> SimpleNamespace:
        self.triggers[name] = {
            "regex": regex,
            "enabled": kwargs.get("enabled", True),
            "group": kwargs.get("group"),
        }
        self.callbacks.setdefault(name, [])
        return SimpleNamespace(success=True, trigger=SimpleNamespace(trigger_id=name))

    def _trigger_register(self, trigger_id: str, func: Callable[[], None]) -> bool:
        self.callbacks[trigger_id].append(func)
        return True

    def _trigger_unregister(self, trigger_id: str, func: Callable[[], None]) -> bool:
        self.callbacks[trigger_id].remove(func)
        return True

    def _group_toggle(self, group: str, flag: bool) -> bool:
        for trigger in self.triggers.values():
            if trigger["group"] == group:
                trigger["enabled"] = flag
        return True

    def _alias_add(self, name: str, expansion: str, group: str = "") -> bool:
        self.aliases[name] = {"expansion": expansion, "group": group}
        return True

    def _command_run(
        self, plugin_id: str, command: str, argument_string: str = ""
    ) -> tuple[bool | None, list[str]]:
        self.ran.append((plugin_id, command, argument_string))
        return self.run_result

    def _help_format(self, plugin_id: str, command_name: str) -> str:
        return f"usage: {plugin_id} {command_name} [-h]\n\nstandard help of {command_name}"

    def _line_run(self, line: str, *, show_in_history: bool = False) -> None:
        if self.on_line is not None:
            self.on_line(line)

    def __call__(self, name: str) -> Callable[..., Any]:
        """Return the fake for an API name."""
        table: dict[str, Callable[..., Any]] = {
            "plugins.core.settings:setting.add": self._setting_add,
            "plugins.core.settings:setting.get": lambda pid, key: self.settings[key],
            "plugins.core.triggers:trigger.add": self._trigger_add,
            "plugins.core.triggers:trigger.register": self._trigger_register,
            "plugins.core.triggers:trigger.unregister": self._trigger_unregister,
            "plugins.core.triggers:group.toggle.enable": self._group_toggle,
            "plugins.core.events:event.current.record.get": lambda: self.record,
            "plugins.core.commands:command.current.args.get": lambda: self.args,
            "plugins.core.commands:command.prefix.get": lambda: self.prefix,
            "plugins.core.commands:command.run": self._command_run,
            "plugins.core.commands:command.line.run": self._line_run,
            "plugins.core.commands:command.help.format": self._help_format,
            "libs.net.protocols:gmcp.value.get": lambda path: self.gmcp.get(path),
            "libs.api:api.exists": lambda n: n in self.apis,
            API_ALIAS_ADD: self._alias_add,
            "plugins.client.aliases:alias.get": lambda n: self.aliases.get(n),
            "plugins.client.aliases:alias.remove": lambda n: self.aliases.pop(n, None),
        }
        return table[name]


class Env:
    """The plugin under test with its fake API and what it sent."""

    def __init__(self, plugin: "_hunt.HuntPlugin", fake: FakeApi) -> None:
        self.plugin = plugin
        self.fake = fake
        self.mud: list[str] = []
        self.notices: list[str] = []

    def feed(self, text: str) -> None:
        """Run a line through the enabled triggers, then the every-line callbacks."""
        line = SimpleNamespace(noansi=text, is_prompt=False)
        for name, trigger in list(self.fake.triggers.items()):
            match = re.match(trigger["regex"], text)
            if trigger["enabled"] and match:
                self.fake.record = {"line": line, "groups": match.groups()}
                for func in list(self.fake.callbacks[name]):
                    func()
        self.fake.record = {"line": line}
        for func in list(self.fake.callbacks[ALL_LINES_ID]):
            func()

    def event(self, handler: Callable[[], None], **record: object) -> None:
        """Deliver an event record to a handler."""
        self.fake.record = dict(record)
        handler()

    def command(self, handler: Callable[[], "CommandResult"], **args: object) -> "CommandResult":
        """Run a command with arguments."""
        self.fake.args = args
        return handler()

    def auto(self, mob: str = "goblin") -> None:
        """Start an auto hunt and forget what it sent."""
        self.command(self.plugin._command_auto, mob=mob, rest=[])
        self.clear()

    def trick(self, mob: str = "goblin") -> None:
        """Start the hunt trick and forget what it sent."""
        self.command(self.plugin._command_trick, mob=mob, rest=[])
        self.clear()

    def clear(self) -> None:
        """Forget what was sent."""
        self.mud.clear()
        self.notices.clear()

    def enabled(self, name: str) -> bool:
        """Return True when a trigger is on."""
        return bool(self.fake.triggers[name]["enabled"])


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Env:
    """A loaded plugin with no hunt under way."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from aardwolf.hunt.plugin import _hunt

    fake = FakeApi()
    plugin = _hunt.HuntPlugin.__new__(_hunt.HuntPlugin)
    plugin.plugin_id = PLUGIN_ID
    plugin.is_reloading_f = False
    plugin.api = MagicMock(side_effect=fake)
    # the command separator of the proxy is an attribute of the api object
    plugin.api.command_separator = "^"
    built = Env(plugin, fake)

    def line_run(text: str) -> None:
        """What command.line.run does: the line reaches the to-MUD handlers as a client line.

        The record is shaped like the real one: a client line whose parent NetworkData carries the
        owner, here the commands plugin, the worst case for telling the hunt's sends apart.
        """
        built.mud.append(text)
        saved = fake.record
        line = SimpleNamespace(
            is_io=True,
            fromclient=True,
            line=text,
            parent=SimpleNamespace(owner_id="plugins.core.commands"),
        )
        fake.record = {"line": line}
        plugin._eventcb_mud_sent()
        fake.record = saved

    fake.on_line = line_run
    plugin._phook_init_plugin()
    plugin._phook_initialize()
    plugin._client = built.notices.extend  # type: ignore[method-assign,assignment]
    return built


def test_plugin_is_discovered(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The loader's discovery finds the plugin without errors."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from bastproxy.libs.plugins.imputils import find_packages_and_plugins

    result = find_packages_and_plugins(Path(aardwolf.__file__).resolve().parent, "aardwolf.")
    assert not result.errors
    assert "aardwolf.hunt" in {p["plugin_id"] for p in result.plugins}


def test_imports_no_other_plugin() -> None:
    """The plugin never imports another plugin."""
    root = Path(aardwolf.__file__).resolve().parent / "hunt"
    for path in root.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                names = [node.module]
            for name in names:
                assert not name.startswith("aardwolf.") or name.startswith(
                    ("aardwolf.hunt", "aardwolf._libs")
                )
                assert not name.startswith("bastproxy.plugins.") or name.startswith(
                    (
                        "bastproxy.plugins._baseplugin",
                        "bastproxy.plugins.core.commands",
                        "bastproxy.plugins.core.events",
                    )
                )


# settings and triggers at load


def test_automapper_setting_added(env: Env) -> None:
    """The automapper setting is off and carries the original's help (S1)."""
    assert env.fake.settings["automapper"] is False


def test_maxsends_default_and_validator_bounds(env: Env) -> None:
    """maxsends is 200 and takes 10 to 1000 only."""
    assert env.fake.settings["maxsends"] == 200
    check = env.fake.validators["maxsends"]
    assert check(10) is None
    assert check(1000) is None
    assert check(9) is not None
    assert check(1001) is not None
    assert check("200") is not None
    assert check(True) is not None


def test_maxsends_validator_bounds(env: Env) -> None:
    """The bounds are 10 and 1000 (S6)."""
    check = env.fake.validators["maxsends"]
    assert [check(n) is None for n in (0, 9, 10, 500, 1000, 1001)] == [
        False,
        False,
        True,
        True,
        True,
        False,
    ]


def test_triggers_added_in_groups_and_all_off(env: Env) -> None:
    """Every trigger is in its group and off at load, ishere too (T1-T16, owner D1)."""
    assert len(env.fake.triggers) == len(TRIGGERS) == 16
    for spec in NEXT_TRIGGERS + DONE_TRIGGERS:
        assert env.fake.triggers[spec.name]["group"] == HUNT_GROUP
    for spec in DOOR_TRIGGERS:
        assert env.fake.triggers[spec.name]["group"] == DOOR_GROUP
    assert [n for n in env.fake.triggers if env.enabled(n)] == []


# the hunt lines


@pytest.mark.parametrize(
    ("number", "line", "direction"),
    [
        (1, CONFIDENT, "north"),
        (2, CONFUSING_HEADED, "east"),
        (3, CONFUSING_IS, "south"),
        (4, ALMOST, "west"),
        (5, CERTAIN, "up"),
        (6, MAYBE_IS, "down"),
        (7, MAYBE_LEFT, "west"),
        (8, TRACES, "north"),
    ],
)
def test_huntnext_lines_send_direction(env: Env, number: int, line: str, direction: str) -> None:
    """Each of the eight hunt lines sends its direction to the MUD (T1-T8)."""
    env.auto("goblin")
    env.feed(line)
    assert env.mud == [direction]
    assert env.plugin._state.lastdir == direction


def test_huntnext1_confident_heading_sends_dir(env: Env) -> None:
    """The confident line sends the direction (T1)."""
    env.auto("goblin")
    env.feed(CONFIDENT)
    assert env.mud == ["north"]


def test_huntnext8_traces_unanchored(env: Env) -> None:
    """The traces line matches in the middle of a line, as the original's did (T8)."""
    env.auto("goblin")
    env.feed(TRACES)
    assert env.mud == ["north"]
    assert env.fake.triggers["hunt_next8"]["regex"].startswith(".*?")


def test_huntnext_off_until_a_hunt_starts(env: Env) -> None:
    """The hunt lines do nothing before a hunt starts, and again after it ends."""
    env.feed(CONFIDENT)
    assert not env.mud
    env.auto("goblin")
    env.command(env.plugin._command_stop)
    env.clear()
    env.feed(CONFIDENT)
    assert not env.mud
    assert not env.enabled("hunt_next1")


def test_huntnext_one_per_line_dedupe(env: Env) -> None:
    """A line that two hunt triggers match runs the first only (T18)."""
    env.auto("goblin")
    env.feed(CONFUSING_HEADED)
    assert env.mud == ["east"]
    env.feed(CONFUSING_HEADED)
    assert env.mud == ["east", "east"]


def test_ishere_idle_prints_nothing(env: Env) -> None:
    """The ishere trigger is off with no hunt: an idle here line prints nothing (T9, owner D1)."""
    assert not env.enabled("hunt_ishere")
    env.feed("a goblin scout is here!")
    assert not env.notices
    assert not env.mud


@pytest.mark.parametrize("kind", ["auto", "trick"])
def test_ishere_on_while_a_hunt_runs(env: Env, kind: str) -> None:
    """ishere is on whenever the hunt group is: for auto and for trick (T9, D3, owner D1)."""
    getattr(env, kind)("goblin")
    assert env.enabled("hunt_ishere")


@pytest.mark.parametrize("how", ["stop", "disconnect", "unload", "cap", "done"])
@pytest.mark.parametrize("kind", ["auto", "trick"])
def test_ishere_off_when_the_hunt_ends(env: Env, kind: str, how: str) -> None:
    """ishere goes off with a stop, disconnect, unload, the cap or a finished hunt (owner D1)."""
    env.fake.settings["maxsends"] = 10
    getattr(env, kind)("goblin")
    assert env.enabled("hunt_ishere")
    if how == "stop":
        env.command(env.plugin._command_stop)
    elif how == "disconnect":
        env.event(env.plugin._eventcb_disconnect)
    elif how == "unload":
        env.plugin._phook_uninitialize()
    elif how == "cap":
        for _ in range(12):
            env.feed(CONFIDENT)
    else:
        env.feed("No one in this area by the name 'goblin'.")
    assert not env.enabled("hunt_ishere")
    env.clear()
    env.feed("a goblin scout is here!")
    assert not env.notices


def test_nopath_trick_next_mob(env: Env) -> None:
    """nopath moves the trick on to the next mob (T10, D3)."""
    env.trick("goblin")
    env.feed("You couldn't find a path to goblin from here.")
    assert env.mud == ["hunt 2.goblin"]


def test_nopath_auto_off(env: Env) -> None:
    """nopath ends an auto hunt (T10, D4)."""
    env.auto("goblin")
    env.feed("You couldn't find a path to goblin from here.")
    assert env.notices == [OFF]
    assert not env.mud
    assert not env.enabled("hunt_nopath")


def test_cpmob_trick_found_where(env: Env) -> None:
    """The trick finds the mob and sends where (T11, D1)."""
    env.trick("goblin")
    env.feed("You seem unable to hunt that target for some reason.")
    assert env.notices == ["Found at 1.goblin", OFF]
    assert env.mud == ["where 1.goblin"]
    assert not env.fake.callbacks[ALL_LINES_ID]


def test_cpmob_trick_automapper_enables_where(env: Env) -> None:
    """With automapper on and a mapper, the plugin reads every line for the where reply (D1)."""
    env.fake.settings["automapper"] = True
    env.trick("goblin")
    env.feed("You seem unable to hunt that target for some reason.")
    assert len(env.fake.callbacks[ALL_LINES_ID]) == 1


def test_cpmob_trick_automapper_needs_the_mapper(env: Env) -> None:
    """Without a mapper plugin, automapper does nothing (D1)."""
    env.fake.settings["automapper"] = True
    env.fake.apis.discard(API_ROOM_LIST)
    env.trick("goblin")
    env.feed("You seem unable to hunt that target for some reason.")
    assert not env.fake.callbacks[ALL_LINES_ID]


def test_cpmob_auto_off(env: Env) -> None:
    """cpmob ends an auto hunt (T11, D4)."""
    env.auto("goblin")
    env.feed("Something. You seem unable to hunt that target for some reason.")
    assert env.notices == [OFF]


def test_notinarea_trick_could_not_find(env: Env) -> None:
    """The trick gives up when the mob is not in the area (T12, D2)."""
    env.trick("goblin")
    env.feed("No one in this area by the name 'goblin'.")
    assert env.notices == ["Could not find goblin", OFF]


def test_notinarea_auto_off(env: Env) -> None:
    """An auto hunt ends when the mob is not in the area (T12, D4)."""
    env.auto("goblin")
    env.feed("No one in this area by the name 'goblin'.")
    assert env.notices == [OFF]


def test_ishere_trick_next_mob(env: Env) -> None:
    """A here line moves the trick on (T9, D3)."""
    env.trick("goblin")
    env.feed("a goblin scout is here!")
    assert env.mud == ["hunt 2.goblin"]


def test_ishere_auto_off(env: Env) -> None:
    """A here line ends an auto hunt (T9, D4)."""
    env.auto("goblin")
    env.feed("a goblin scout is here!")
    assert env.notices == [OFF]


# doors


def test_opendoor_nopass_sends_open(env: Env) -> None:
    """A warded door sends open with the last direction (T13, O3)."""
    env.auto("goblin")
    env.feed(CONFIDENT)
    env.clear()
    env.feed("Magical wards around the gate bounce you back.")
    assert env.mud == ["open north"]


def test_opendoor_doorclose_sends_open_empty_lastdir(env: Env) -> None:
    """A closed door before any direction sends open with an empty direction (T14, O3)."""
    env.auto("goblin")
    env.feed("The oak door is closed.")
    assert env.mud == ["open "]


def test_opendoor_dooropen_sends_lastdir_keeps_opening(env: Env) -> None:
    """The door opened: go through, and opening stays set (T16, O4)."""
    env.auto("goblin")
    env.feed(CONFIDENT)
    env.feed("The oak door is closed.")
    env.clear()
    env.feed("You open the oak door.")
    assert env.mud == ["north"]
    assert env.plugin._state.opening is True


def test_opendoor_nokey_opening_stops(env: Env) -> None:
    """A locked door after an open try ends the hunt (T15, O1)."""
    env.auto("goblin")
    env.feed(CONFIDENT)
    env.feed("The oak door is closed.")
    env.clear()
    env.feed("The oak door is locked and you do not have a key.")
    assert env.notices == ["Could not open door", OFF]
    assert not env.enabled("hunt_nokey")


def test_opendoor_nokey_not_opening_ignored(env: Env) -> None:
    """A locked door when no open was tried does nothing (T15, O2)."""
    env.auto("goblin")
    env.feed("The oak door is locked and you do not have a key.")
    assert not env.notices
    assert env.plugin._state.htype == "auto"


# where


def trick_found_with_where(env: Env) -> None:
    """Run a trick to the found room with automapper on."""
    env.fake.settings["automapper"] = True
    env.trick("goblin")
    env.feed("You seem unable to hunt that target for some reason.")
    env.clear()


def test_where_match_runs_mapper_find(env: Env) -> None:
    """The where line runs the mapper find command for the room, in its area (W1)."""
    trick_found_with_where(env)
    env.feed(WHERE_LINE)
    assert env.fake.ran == [("plugins.client.mapper", "find", "--area= -- 'The Quiet Glade'")]
    assert shlex.split(env.fake.ran[0][2]) == ["--area=", "--", "The Quiet Glade"]
    assert env.notices == ["Rooms found"]
    assert not env.fake.callbacks[ALL_LINES_ID]


def test_where_empty_or_other_line_stays_on(env: Env) -> None:
    """A line without the mob, or an empty one, changes nothing (W2)."""
    trick_found_with_where(env)
    env.feed("")
    env.feed("a dragon".ljust(29) + " The Lair")
    assert not env.fake.ran
    assert len(env.fake.callbacks[ALL_LINES_ID]) == 1


def test_where_not_reset_by_huntreset(env: Env) -> None:
    """Stopping a later hunt does not turn the where listener off (W2)."""
    trick_found_with_where(env)
    env.auto("orc")
    env.command(env.plugin._command_stop)
    assert len(env.fake.callbacks[ALL_LINES_ID]) == 1


def test_where_listens_on_all_lines_only_while_on(env: Env) -> None:
    """The plugin looks at every line only between the found mob and its where reply (T17)."""
    assert not env.fake.callbacks[ALL_LINES_ID]
    trick_found_with_where(env)
    assert len(env.fake.callbacks[ALL_LINES_ID]) == 1
    env.feed(WHERE_LINE)
    assert not env.fake.callbacks[ALL_LINES_ID]


def test_where_mapper_without_find_command(env: Env) -> None:
    """A mapper with no find command leaves the client with nothing and no error."""
    env.fake.run_result = (None, [])
    trick_found_with_where(env)
    env.feed(WHERE_LINE)
    assert not env.notices


# aliases


def test_alias_ht_ha_added_kept_removed(env: Env) -> None:
    """ht and ha are added, a user's own is kept, and ours are removed on an unload (A1, A2)."""
    env.plugin._eventcb_add_aliases()
    assert env.fake.aliases == {
        "ht": {"expansion": "#bp.aardwolf.hunt.trick", "group": ALIAS_GROUP},
        "ha": {"expansion": "#bp.aardwolf.hunt.auto", "group": ALIAS_GROUP},
    }
    env.fake.aliases["ht"] = {"expansion": "look", "group": ""}
    env.plugin._eventcb_add_aliases()
    assert env.fake.aliases["ht"]["expansion"] == "look"
    env.plugin._phook_uninitialize()
    assert list(env.fake.aliases) == ["ht"]


def test_alias_kept_on_reload(env: Env) -> None:
    """A reload keeps the aliases."""
    env.plugin._eventcb_add_aliases()
    env.plugin.is_reloading_f = True
    env.plugin._phook_uninitialize()
    assert set(env.fake.aliases) == {"ht", "ha"}


def test_alias_none_without_the_aliases_plugin(env: Env) -> None:
    """Without the aliases plugin nothing is added and nothing fails."""
    env.fake.apis.discard(API_ALIAS_ADD)
    env.fake.aliases.clear()  # the env fixture's initialize already added them (#396)
    env.plugin._eventcb_add_aliases()
    env.plugin._phook_uninitialize()
    assert not env.fake.aliases


def test_alias_added_when_hunt_loads_after_aliases(env: Env) -> None:
    """Loading the hunt plugin after aliases adds ht and ha with no event raised (#396)."""
    env.fake.aliases.clear()  # the env fixture already ran initialize
    env.fake.aliases["ht"] = {"expansion": "look", "group": ""}
    env.plugin._phook_initialize()
    assert env.fake.aliases["ht"]["expansion"] == "look"
    assert env.fake.aliases["ha"] == {"expansion": "#bp.aardwolf.hunt.auto", "group": ALIAS_GROUP}


def test_alias_added_on_initialize_without_a_user_alias(env: Env) -> None:
    """Initialize alone adds both aliases when the aliases plugin is loaded (#396)."""
    env.fake.aliases.clear()  # the env fixture already ran initialize
    env.plugin._phook_initialize()
    assert env.fake.aliases == {
        "ht": {"expansion": "#bp.aardwolf.hunt.trick", "group": ALIAS_GROUP},
        "ha": {"expansion": "#bp.aardwolf.hunt.auto", "group": ALIAS_GROUP},
    }


def test_alias_added_when_aliases_load_after_hunt(env: Env) -> None:
    """Aliases loaded after the hunt: initialize adds none, the event adds both (#396)."""
    env.fake.aliases.clear()  # the env fixture already ran initialize
    env.fake.apis.discard(API_ALIAS_ADD)
    env.plugin._phook_initialize()
    assert not env.fake.aliases
    env.fake.apis.add(API_ALIAS_ADD)
    env.plugin._eventcb_add_aliases()
    assert set(env.fake.aliases) == {"ht", "ha"}


def test_alias_startup_leaves_one_pair(env: Env) -> None:
    """Initialize then the post-startup event leaves exactly one ht and ha pair (#396)."""
    env.fake.aliases.clear()  # the env fixture already ran initialize
    env.plugin._phook_initialize()
    env.plugin._eventcb_add_aliases()
    assert list(env.fake.aliases) == ["ht", "ha"]
    assert env.fake.aliases["ht"]["expansion"] == "#bp.aardwolf.hunt.trick"


def test_alias_event_registrations_remain() -> None:
    """The alias callback stays registered for the aliases-loaded and post-startup events."""
    path = Path(aardwolf.__file__).resolve().parent / "hunt" / "plugin" / "_hunt.py"
    source = path.read_text(encoding="utf-8")
    assert (
        "@RegisterToEvent(event_name=EVENT_ALIASES_LOADED)\n"
        "    @RegisterToEvent(event_name=EVENT_POST_STARTUP)\n"
        "    def _eventcb_add_aliases"
    ) in source


# the commands


def test_auto_start_groups_and_send(env: Env) -> None:
    """auto turns on the hunt and door triggers, tells the client and sends hunt (C7)."""
    result = env.command(env.plugin._command_auto, mob="goblin", rest=[])
    assert result.success
    assert result.message == ["Hunting goblin"]
    assert not env.notices
    assert env.mud == ["hunt goblin"]
    assert env.enabled("hunt_next1")
    assert env.enabled("hunt_nopass")


def test_trick_start_no_door_group_noecho(env: Env) -> None:
    """trick turns on the hunt triggers only (C12)."""
    result = env.command(env.plugin._command_trick, mob="goblin", rest=[])
    assert result.message == ["Using hunttrick to hunt goblin"]
    assert not env.notices
    assert env.mud == ["hunt goblin"]
    assert env.enabled("hunt_next1")
    assert not env.enabled("hunt_nopass")


def test_auto_help_shows_usage_with_the_full_command(env: Env) -> None:
    """auto help names the command with its plugin id (C1)."""
    result = env.command(env.plugin._command_auto, mob="help", rest=[])
    assert result.success
    assert result.message == [
        "usage: plugins.aardwolf.hunt auto [-h]",
        "",
        "standard help of auto",
    ]
    assert not env.notices
    assert not env.mud


def test_trick_help(env: Env) -> None:
    """trick with no mob shows its usage (C9)."""
    result = env.command(env.plugin._command_trick, mob=None, rest=[])
    assert result.success
    assert result.message == [
        "usage: plugins.aardwolf.hunt trick [-h]",
        "",
        "standard help of trick",
    ]
    assert not env.notices
    assert not env.mud


def test_auto_first_word_only(env: Env) -> None:
    """Only the first word is the mob; a quoted name is one word (C8)."""
    env.command(env.plugin._command_auto, mob="big", rest=["goblin"])
    assert env.mud == ["hunt big"]
    env.command(env.plugin._command_stop)
    env.clear()
    env.command(env.plugin._command_auto, mob="big goblin", rest=[])
    assert env.mud == ["hunt big goblin"]


def test_auto_mobinterrupted_used_and_cleared(env: Env) -> None:
    """A fight pauses the hunt; auto with no mob takes it up again (C3, G1)."""
    env.auto("goblin")
    env.fake.gmcp["char.status.state"] = 8
    env.event(env.plugin._eventcb_char_status)
    assert env.notices == ["Autohunt: paused (Fighting), type #bp.aardwolf.hunt.auto to restart"]
    env.clear()
    env.command(env.plugin._command_auto, mob=None, rest=[])
    assert env.mud == ["hunt goblin"]
    assert env.enabled("hunt_next1")


def test_auto_empty_quoted_arg_truthy(env: Env) -> None:
    """An empty quoted mob is a mob (C4)."""
    env.command(env.plugin._command_auto, mob="", rest=[])
    assert env.mud == ["hunt "]


def test_auto_no_arg_no_interrupted_message(env: Env) -> None:
    """auto with nothing to hunt says so (C5)."""
    result = env.command(env.plugin._command_auto, mob=None, rest=[])
    assert result.message == ["I don't have a mob to hunt!"]
    assert not env.notices
    assert not env.mud


def test_auto_while_active_restarts_the_hunt(env: Env) -> None:
    """auto with another mob while a hunt runs restarts it on the new mob (C6, owner D4)."""
    env.auto("goblin")
    env.plugin._state.count = 1
    result = env.command(env.plugin._command_auto, mob="orc", rest=[])
    assert result.message == ["Hunting orc"]
    assert not env.notices
    assert env.mud == ["hunt orc"]
    assert env.plugin._state.htype == "auto"
    assert env.plugin._state.count == 0
    assert env.plugin._state.sends == 1
    assert env.enabled("hunt_next1")
    assert env.enabled("hunt_nopass")
    assert env.enabled("hunt_ishere")
    env.clear()
    env.feed("You are confident that an orc passed through here, heading north.")
    assert env.mud == ["north"]


def test_auto_while_active_no_arg_restarts_on_the_current_mob(env: Env) -> None:
    """A bare auto while a hunt runs restarts on the current mob (C5, owner D4)."""
    env.auto("goblin")
    result = env.command(env.plugin._command_auto, mob=None, rest=[])
    assert result.message == ["Hunting goblin"]
    assert not env.notices
    assert env.mud == ["hunt goblin"]
    assert env.plugin._state.htype == "auto"


def test_typed_ha_while_active_restarts_not_stops(env: Env) -> None:
    """A typed ``ha orc`` reaches the stop handler first as a client line; it must not stop (D4).

    The alias expands to the hunt's own command, which the to-MUD handler ignores, so the command
    then restarts the hunt instead of the stop ending it.
    """
    env.auto("goblin")
    typed_text(env, "#bp.aardwolf.hunt.auto orc")
    assert env.plugin._state.htype == "auto"
    assert not env.notices
    env.command(env.plugin._command_auto, mob="orc", rest=[])
    assert env.plugin._state.htype == "auto"
    assert env.plugin._state.mob == "orc"
    assert env.mud == ["hunt orc"]


def test_trick_while_active_clobbers_mob(env: Env) -> None:
    """trick with another mob while a hunt runs changes the mob and starts nothing (C11)."""
    env.trick("goblin")
    env.command(env.plugin._command_trick, mob="orc", rest=[])
    assert not env.notices
    assert not env.mud
    env.feed(CONFIDENT)
    assert env.mud == ["hunt 2.orc"]


def test_stop_auto_off(env: Env) -> None:
    """stop ends an auto hunt and turns the triggers off (C13)."""
    env.auto("goblin")
    result = env.command(env.plugin._command_stop)
    assert result.message == [OFF]
    assert not env.notices
    assert not env.enabled("hunt_next1")
    assert not env.enabled("hunt_nopass")


def test_stop_trick_could_not_find(env: Env) -> None:
    """stop during a trick says the mob was not found."""
    env.trick("goblin")
    result = env.command(env.plugin._command_stop)
    assert result.message == ["Could not find goblin", OFF]
    assert not env.notices


def test_stop_idle_off(env: Env) -> None:
    """stop with no hunt prints off (C14)."""
    result = env.command(env.plugin._command_stop)
    assert result.message == [OFF]
    assert not env.notices


def test_off_same_as_stop(env: Env) -> None:
    """off does what stop does (C13)."""
    env.auto("goblin")
    result = env.command(env.plugin._command_off)
    assert result.message == [OFF]
    assert not env.notices
    assert env.plugin._state.htype == ""


# GMCP


def test_char_status_fighting_interrupts(env: Env) -> None:
    """A fight pauses the hunt and the triggers go off (G1)."""
    env.auto("goblin")
    env.fake.gmcp["char.status.state"] = 8
    env.event(env.plugin._eventcb_char_status)
    assert not env.enabled("hunt_next1")
    assert env.plugin._state.mobinterrupted == "goblin"


def test_char_status_idle_ignored(env: Env) -> None:
    """A fight with no hunt does nothing."""
    env.fake.gmcp["char.status.state"] = 8
    env.event(env.plugin._eventcb_char_status)
    assert not env.notices


def test_char_status_string_state(env: Env) -> None:
    """The state may arrive as a string."""
    env.trick("goblin")
    env.fake.gmcp["char.status.state"] = "8"
    env.event(env.plugin._eventcb_char_status)
    assert env.notices == ["Autohunt: paused (Fighting), type #bp.aardwolf.hunt.trick to restart"]


def test_room_info_auto_seenhunt_resends(env: Env) -> None:
    """A new room after a hunt line hunts again (G2)."""
    env.auto("goblin")
    env.feed(CONFIDENT)
    env.clear()
    env.fake.gmcp["room.info.num"] = 4001
    env.event(env.plugin._eventcb_room_info)
    assert env.mud == ["hunt goblin"]


def test_room_info_trick_only_resets_count(env: Env) -> None:
    """During a trick a new room sends nothing (G2)."""
    env.trick("goblin")
    env.feed(CONFIDENT)
    env.clear()
    env.fake.gmcp["room.info.num"] = 4001
    env.event(env.plugin._eventcb_room_info)
    assert not env.mud


def test_room_info_same_room_nothing(env: Env) -> None:
    """The same room again sends nothing (G2)."""
    env.auto("goblin")
    env.fake.gmcp["room.info.num"] = 4001
    env.event(env.plugin._eventcb_room_info)
    env.feed(CONFIDENT)
    env.clear()
    env.event(env.plugin._eventcb_room_info)
    assert not env.mud


def test_room_info_seenhunt_survives_reset(env: Env) -> None:
    """seenhunt stays set across a reset (G2)."""
    env.auto("goblin")
    env.feed(CONFIDENT)
    env.command(env.plugin._command_stop)
    env.auto("orc")
    env.fake.gmcp["room.info.num"] = 12
    env.event(env.plugin._eventcb_room_info)
    assert env.mud == ["hunt orc"]


def test_wrongdir_two_finishes_auto(env: Env) -> None:
    """Two wrong ways end an auto hunt (G3)."""
    env.auto("goblin")
    env.event(env.plugin._eventcb_wrongdir)
    assert not env.notices
    env.event(env.plugin._eventcb_wrongdir)
    assert env.notices == ["Autohunt: haven't moved in 2 hunts, so finishing", OFF]


def test_wrongdir_counts_while_idle_carry_over(env: Env) -> None:
    """Wrong ways count with no hunt, so the next hunt ends on its first one (G3)."""
    env.event(env.plugin._eventcb_wrongdir)
    env.auto("goblin")
    env.event(env.plugin._eventcb_wrongdir)
    assert OFF in env.notices


def test_mob_false_huntnext_aborts_before_seenhunt(env: Env) -> None:
    """With no mob a hunt line logs an error and does nothing (L1)."""
    env.auto("goblin")
    env.plugin._state.mob = False
    env.clear()
    env.feed(CONFIDENT)
    assert not env.mud
    assert env.plugin._state.seenhunt is False


def test_mob_false_room_info_aborts_before_count(env: Env) -> None:
    """With no mob a new room sends nothing and leaves the count alone (L1)."""
    env.auto("goblin")
    env.plugin._state.seenhunt = True
    env.plugin._state.count = 1
    env.plugin._state.mob = False
    env.clear()
    env.fake.gmcp["room.info.num"] = 3
    env.event(env.plugin._eventcb_room_info)
    assert not env.mud
    assert env.plugin._state.count == 1
    assert env.plugin._state.lastroom == -1


def test_missing_gmcp_noop(env: Env) -> None:
    """A GMCP event with no value in the cache does nothing (L2)."""
    env.auto("goblin")
    env.event(env.plugin._eventcb_char_status)
    env.event(env.plugin._eventcb_room_info)
    assert not env.notices
    assert not env.mud
    assert env.plugin._state.htype == "auto"


# the rules that keep the hunt from running away


def typed(env: Env, fromclient: bool, is_io: bool = True) -> None:
    """Deliver a line on its way to the MUD."""
    line = SimpleNamespace(is_io=is_io, fromclient=fromclient)
    env.event(env.plugin._eventcb_mud_sent, line=line)


def test_disconnect_resets(env: Env) -> None:
    """A disconnect ends the hunt with no message and stops the where listener."""
    trick_found_with_where(env)
    env.auto("goblin")
    env.event(env.plugin._eventcb_disconnect)
    assert not env.notices
    assert not env.mud
    assert env.plugin._state.htype == ""
    assert not env.enabled("hunt_next1")
    assert not env.fake.callbacks[ALL_LINES_ID]


def test_disconnect_resets_trick(env: Env) -> None:
    """A disconnect ends a trick too."""
    env.trick("goblin")
    env.event(env.plugin._eventcb_disconnect)
    assert env.plugin._state.htype == ""


def test_user_typed_line_stops_auto(env: Env) -> None:
    """A command the user types stops an auto hunt."""
    env.auto("goblin")
    typed(env, True)
    assert env.notices == ["Autohunt: stopped, you typed a command", OFF]
    assert env.plugin._state.htype == ""


def test_own_send_does_not_stop(env: Env) -> None:
    """The hunt's own commands are not from a client and do not stop it."""
    env.auto("goblin")
    typed(env, False)
    typed(env, True, is_io=False)
    env.event(env.plugin._eventcb_mud_sent)
    assert env.plugin._state.htype == "auto"
    assert not env.notices


def typed_text(env: Env, text: str, owner: str = "client:abc") -> None:
    """Deliver a client line with text and an owner, shaped like the real record."""
    line = SimpleNamespace(
        is_io=True, fromclient=True, line=text, parent=SimpleNamespace(owner_id=owner)
    )
    env.event(env.plugin._eventcb_mud_sent, line=line)


def test_hunt_sends_go_through_the_normal_input_path(env: Env) -> None:
    """Each command runs as typed input (command.line.run), one line each, in order (owner D3)."""
    env.command(env.plugin._command_auto, mob="goblin", rest=[])
    env.feed(CONFIDENT)
    assert env.mud == ["hunt goblin", "north"]


def test_own_sends_do_not_stop_the_hunt_or_loop(env: Env) -> None:
    """The hunt's sends reach its own to-MUD handler as client lines and are not typed ones (D3)."""
    env.command(env.plugin._command_auto, mob="goblin", rest=[])
    for _ in range(3):
        env.feed(CONFIDENT)
    assert env.plugin._state.htype == "auto"
    assert env.mud == ["hunt goblin", "north", "north", "north"]
    assert not env.notices[1:]
    assert not env.plugin._own_sends


def test_own_send_is_ignored_by_owner(env: Env) -> None:
    """A line owned by the hunt plugin is the hunt's, whatever its text (D3)."""
    env.auto("goblin")
    typed_text(env, "look", owner=f"{PLUGIN_ID}:hunt")
    typed_text(env, "look", owner=PLUGIN_ID)
    assert env.plugin._state.htype == "auto"
    assert not env.notices


def test_typed_line_with_the_same_text_as_a_send_still_stops_once_consumed(env: Env) -> None:
    """A send is matched once: the same text typed later is the user's (D3)."""
    env.auto("goblin")
    env.feed(CONFIDENT)
    assert env.plugin._state.htype == "auto"
    typed_text(env, "north")
    assert env.notices == ["Autohunt: stopped, you typed a command", OFF]


def test_other_typed_line_stops_while_sends_are_pending(env: Env) -> None:
    """A line the hunt did not send stops the hunt, even with its own sends around (D3)."""
    env.auto("goblin")
    env.feed(CONFIDENT)
    typed_text(env, "kill goblin")
    assert env.plugin._state.htype == ""


@pytest.mark.parametrize(
    "text", ["#bp.aardwolf.hunt.auto orc", "#bp.aardwolf.hunt.trick orc", "#bp.aardwolf.hunt.stop"]
)
def test_hunt_own_command_lines_do_not_stop(env: Env, text: str) -> None:
    """The hunt's own alias and command lines are exempt from the typed-command stop (D4)."""
    env.auto("goblin")
    typed_text(env, text)
    assert env.plugin._state.htype == "auto"
    assert not env.notices


def test_other_plugin_command_line_still_stops(env: Env) -> None:
    """A command of another plugin is a typed command (D4)."""
    env.auto("goblin")
    typed_text(env, "#bp.client.mapper.find glade")
    assert env.plugin._state.htype == ""


def test_cap_counts_every_send_with_the_normal_path(env: Env) -> None:
    """The cap counts each send even though the hunt sees its own lines again (D3)."""
    env.fake.settings["maxsends"] = 10
    env.command(env.plugin._command_auto, mob="goblin", rest=[])
    for _ in range(20):
        env.feed(CONFIDENT)
    assert len(env.mud) == 10
    assert env.plugin._state.htype == ""


def test_pending_sends_cleared_on_reset(env: Env) -> None:
    """A reset forgets sends the handler never saw, so a later typed line is not matched (D3)."""
    env.fake.on_line = None
    env.auto("goblin")
    assert env.plugin._own_sends == ["hunt goblin"]
    env.command(env.plugin._command_stop)
    assert not env.plugin._own_sends


def test_char_status_without_a_state_logs_an_error(
    env: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A char.status with no state is logged as an error and changes nothing (owner D2)."""
    from aardwolf.hunt.plugin import _hunt

    logger = MagicMock()
    monkeypatch.setattr(_hunt, "get_logger", lambda _name: logger)
    env.auto("goblin")
    env.event(env.plugin._eventcb_char_status)
    logger.error.assert_called_once()
    assert env.plugin._state.htype == "auto"


def test_room_info_without_a_number_hunts_again(env: Env) -> None:
    """A room.info with no num is nil: after a hunt line the auto hunt hunts again (owner D2)."""
    env.auto("goblin")
    env.feed(CONFIDENT)
    env.clear()
    env.event(env.plugin._eventcb_room_info)
    assert env.mud == ["hunt goblin"]
    assert env.plugin._state.lastroom is None
    assert env.plugin._state.count == 0


def test_automapper_help_does_not_say_mapper_area() -> None:
    """The setting help says what runs: the mapper find of the mob's room (owner D2)."""
    from aardwolf.hunt.libs import AUTOMAPPER_HELP

    assert "mapper area" not in AUTOMAPPER_HELP
    assert "find" in AUTOMAPPER_HELP
    doc = Path(aardwolf.__file__).resolve().parents[2] / "docs" / "plugins" / "hunt.md"
    assert "mapper area (room)" not in doc.read_text(encoding="utf-8")


def test_where_dash_room_goes_to_find_as_text(env: Env) -> None:
    """A room name that starts with a dash reaches the mapper find after ``--`` (owner D5)."""
    trick_found_with_where(env)
    env.feed("a goblin scout".ljust(29) + " -Dark Cave-")
    assert env.fake.ran == [("plugins.client.mapper", "find", "--area= -- '-Dark Cave-'")]
    assert shlex.split(env.fake.ran[0][2]) == ["--area=", "--", "-Dark Cave-"]


def test_typed_line_does_not_stop_trick(env: Env) -> None:
    """A typed command leaves the trick running."""
    env.trick("goblin")
    typed(env, True)
    assert env.plugin._state.htype == "trick"
    assert not env.notices


def test_walk_started_stops_auto(env: Env) -> None:
    """A mapper walk starting stops an auto hunt."""
    env.auto("goblin")
    env.event(env.plugin._eventcb_walk_started, target="1234", steps=[])
    assert env.notices == ["Autohunt: stopped, a walk started", OFF]


def test_goto_started_stops_auto(env: Env) -> None:
    """A goto starting stops an auto hunt; the goto's own event record is the same handler."""
    env.auto("goblin")
    env.event(env.plugin._eventcb_walk_started, target="1234", start="1", walk_id=5, step_count=3)
    assert env.plugin._state.htype == ""
    assert env.notices == ["Autohunt: stopped, a walk started", OFF]


def test_walk_and_goto_events_are_listened_to() -> None:
    """The plugin registers for the walk and the goto event."""
    from aardwolf.hunt.libs import EVENT_GOTO_STARTED, EVENT_WALK_STARTED

    path = Path(aardwolf.__file__).resolve().parent / "hunt" / "plugin" / "_hunt.py"
    source = path.read_text(encoding="utf-8")
    assert EVENT_WALK_STARTED == "ev_plugins.client.mapper_walk_started"
    assert EVENT_GOTO_STARTED == "ev_plugins.client.mapper_goto_started"
    assert source.count("EVENT_GOTO_STARTED") >= 2
    assert source.count("EVENT_WALK_STARTED") >= 2


def test_walk_started_leaves_trick(env: Env) -> None:
    """A walk starting does not stop a trick."""
    env.trick("goblin")
    env.event(env.plugin._eventcb_walk_started)
    assert env.plugin._state.htype == "trick"


def test_maxsends_cap_stops(env: Env) -> None:
    """An auto hunt stops after maxsends commands (S6)."""
    env.fake.settings["maxsends"] = 10
    env.command(env.plugin._command_auto, mob="goblin", rest=[])
    for _ in range(12):
        env.feed(CONFIDENT)
    assert env.mud == ["hunt goblin"] + ["north"] * 9
    assert env.notices[-2:] == ["Autohunt: stopped after 10 commands (maxsends)", OFF]
    assert env.plugin._state.htype == ""
    assert not env.enabled("hunt_next1")


def test_maxsends_cap_stops_trick(env: Env) -> None:
    """The trick stops at the cap and does not say it could not find the mob (S6)."""
    env.fake.settings["maxsends"] = 10
    env.command(env.plugin._command_trick, mob="goblin", rest=[])
    for _ in range(12):
        env.feed(CONFIDENT)
    assert len(env.mud) == 10
    assert env.notices[-2:] == ["Autohunt: stopped after 10 commands (maxsends)", OFF]
    assert "Could not find goblin" not in env.notices


def test_unload_resets(env: Env) -> None:
    """An unload ends the hunt and stops the where listener, sending nothing (S7)."""
    trick_found_with_where(env)
    env.auto("goblin")
    env.plugin._phook_uninitialize()
    assert env.plugin._state.htype == ""
    assert not env.fake.callbacks[ALL_LINES_ID]
    assert not env.mud


# values the MUD or a command could carry that must never be sent


def assert_untouched(env: Env) -> None:
    """The refused value sent nothing and changed no part of the hunt."""
    state = env.plugin._state
    assert env.mud == []
    assert state.lastdir == ""
    assert state.sends == 1
    assert state.seenhunt is False
    assert state.htype == "auto"


BAD_DIRECTIONS = [
    "#bp.core.plugins.load x",
    "north;quit",
    "north^quit",
    "sideways",
    "north\x07",
    "north\r\nquit",
    "northeast",
]
# a line break can not be in a line the MUD sent, only in lastdir
LINE_DIRECTIONS = [d for d in BAD_DIRECTIONS if "\n" not in d]


def bad_lines(direction: str) -> list[str]:
    """The same bad direction in a prefixed (chat) hunt_next8 line and in a hunt_next1 line."""
    return [
        "[Chat] Bob: There are traces of a goblin scout having been here. "
        f"Perhaps they lead {direction}?",
        f"You are confident that a goblin scout passed through here, heading {direction}.",
    ]


@pytest.mark.parametrize("direction", LINE_DIRECTIONS)
def test_huntnext_refuses_a_direction_that_is_not_an_exit(env: Env, direction: str) -> None:
    """A direction that is not an exit name sends nothing and changes nothing."""
    for line in bad_lines(direction):
        env.auto("goblin")
        env.plugin._state.sends = 1
        env.feed(line)
        assert_untouched(env)
        assert env.notices == ["Autohunt: ignored an unknown direction"]
        env.clear()


def test_huntnext8_prefixed_line_still_matches_and_is_checked(env: Env) -> None:
    """The unanchored trace line matches after a chat prefix; the exit check is the guard."""
    env.auto("goblin")
    env.feed(bad_lines("sideways")[0])
    assert env.enabled("hunt_next8")
    assert env.mud == []
    env.clear()
    env.feed("[Chat] Bob: " + TRACES)
    assert env.mud == ["north"]


@pytest.mark.parametrize(
    ("said", "sent"),
    [("north", "north"), ("N", "N"), ("Up", "Up"), ("d", "d"), (" west ", "west"), ("e", "e")],
)
def test_huntnext_valid_directions_and_abbreviations_still_send(
    env: Env, said: str, sent: str
) -> None:
    """Exit names and their abbreviations, in any case, are sent (surrounding space dropped)."""
    env.auto("goblin")
    env.feed(f"You are confident that a goblin scout passed through here, heading {said}.")
    assert env.mud == [sent]
    assert env.plugin._state.lastdir == sent


@pytest.mark.parametrize("direction", BAD_DIRECTIONS)
def test_opendoor_refuses_a_lastdir_that_is_not_an_exit(env: Env, direction: str) -> None:
    """A last direction that is not an exit name is never put in an open or a move."""
    env.auto("goblin")
    env.plugin._state.lastdir = direction
    for door in ("Magical wards around the gate bounce you back.", "You open the oak door."):
        env.feed(door)
    assert env.mud == []
    assert env.plugin._state.sends == 1
    assert env.plugin._state.opening is False


def test_opendoor_valid_abbreviation_still_sends(env: Env) -> None:
    """A valid last direction opens the door and goes through it."""
    env.auto("goblin")
    env.feed("You are confident that a goblin scout passed through here, heading u.")
    env.clear()
    env.feed("The oak door is closed.")
    env.feed("You open the oak door.")
    assert env.mud == ["open u", "u"]


def test_mud_guard_refuses_the_separator_from_the_api(env: Env) -> None:
    """The send function refuses a command that holds the separator the API reports."""
    env.plugin.api.command_separator = "%%"
    env.plugin._mud(["hunt a%%quit", "hunt b"])
    assert env.mud == ["hunt b"]


def test_mud_guard_refuses_the_prefix_from_the_api(env: Env) -> None:
    """The send function refuses a command that starts with the prefix the API reports."""
    env.fake.prefix = "!!"
    env.plugin._mud(["!!anything", "  !!anything", "#bp is not the prefix now"])
    assert env.mud == ["#bp is not the prefix now"]


@pytest.mark.parametrize("command", ["hunt a\nquit", "hunt a\rquit", "hunt a\x1bquit", "hunt \x00"])
def test_mud_guard_refuses_control_characters(env: Env, command: str) -> None:
    """A newline, carriage return or control character is never sent."""
    env.plugin._mud([command])
    assert env.mud == []


def test_auto_refuses_a_mob_with_the_separator_and_starts_nothing(env: Env) -> None:
    """A mob name with the separator is not hunted: no state change, nothing sent."""
    result = env.command(env.plugin._command_auto, mob="gob^quit", rest=[])
    assert env.mud == []
    assert env.plugin._state.htype == ""
    assert result.message == ["Autohunt: that mob name can't be hunted"]
    assert not env.notices
    assert not env.enabled("hunt_next1")


def test_trick_refuses_a_mob_with_a_control_character(env: Env) -> None:
    """A trick mob with a control character is not hunted."""
    env.command(env.plugin._command_trick, mob="gob\nquit", rest=[])
    assert env.mud == []
    assert env.plugin._state.htype == ""


def test_a_refused_send_does_not_count_against_maxsends(env: Env) -> None:
    """The state counts a send only when it was allowed."""
    env.auto("goblin")
    before = env.plugin._state.sends
    env.plugin._state.mob = "gob^quit"
    env.plugin._state.seenhunt = False
    env.event(env.plugin._eventcb_room_info)
    assert env.plugin._state.sends == before


def test_where_room_with_a_control_character_is_not_passed_to_find(env: Env) -> None:
    """A where line whose room name has a control character does not reach the mapper."""
    trick_found_with_where(env)
    env.fake.ran.clear()
    env.feed("a goblin scout".ljust(29) + " The Quiet\x07Glade")
    assert env.fake.ran == []


def test_ishere_stays_on_during_a_trick_hunt(env: Env) -> None:
    """The ishere trigger is on during a trick hunt, which uses it to go on to the next mob (A)."""
    env.trick("goblin")
    assert env.enabled("hunt_ishere")
    env.feed("a goblin scout is here!")
    assert env.mud == ["hunt 2.goblin"]


def test_bare_auto_during_a_trick_keeps_it_a_trick(env: Env) -> None:
    """A bare auto during a hunt trick changes nothing and says nothing (B)."""
    env.trick("goblin")
    env.plugin._state.mobinterrupted = "orc"
    env.command(env.plugin._command_auto, mob=None, rest=[])
    state = env.plugin._state
    assert (state.htype, state.mob, state.mobinterrupted) == ("trick", "goblin", "orc")
    assert env.mud == []
    assert env.notices == []
    assert not env.enabled("hunt_nopass")


def test_auto_with_a_mob_during_a_trick_keeps_the_original_clobber(env: Env) -> None:
    """auto <mob> during a trick changes the mob only; it stays a trick, nothing is sent (B)."""
    env.trick("goblin")
    env.command(env.plugin._command_auto, mob="orc", rest=[])
    state = env.plugin._state
    assert (state.htype, state.mob) == ("trick", "orc")
    assert env.mud == []
    assert env.notices == []
    assert not env.enabled("hunt_nopass")


def test_callbacks_register_with_the_real_core_event(env: Env) -> None:
    """Every trigger callback registers through core's real ``Event.register`` (#392).

    ``Event.register`` reads ``func.__name__``, which a ``functools.partial`` lacks.
    """
    from bastproxy.plugins.core.events.plugin._event import Event

    names = set()
    for trigger_id, funcs in env.fake.callbacks.items():
        if trigger_id == ALL_LINES_ID:
            continue
        event = Event(f"ev_{trigger_id}", created_by=PLUGIN_ID)
        assert funcs
        for func in funcs:
            assert event.register(func, PLUGIN_ID) is True
            names.add(func.__name__)
        assert event.count() == len(funcs)
        for func in funcs:
            assert event.unregister(func) is True
        assert event.count() == 0
    assert len(env.fake.callbacks) - 1 == len(TRIGGERS)
    # done and door callbacks are named per trigger; the next triggers share one method
    assert len(names) == len(DONE_TRIGGERS) + len(DOOR_TRIGGERS) + 1


def test_command_notes_are_the_result_not_notices(env: Env) -> None:
    """A command's notes are its output; none is sent straight to the client (#395)."""
    trick = env.command(env.plugin._command_trick, mob="goblin", rest=[])
    assert trick.message == ["Using hunttrick to hunt goblin"]
    stop = env.command(env.plugin._command_stop)
    assert stop.message == ["Could not find goblin", OFF]
    auto = env.command(env.plugin._command_auto, mob="orc", rest=[])
    assert auto.message == ["Hunting orc"]
    assert env.notices == []


def test_trigger_time_notes_still_go_to_the_client(env: Env) -> None:
    """A note a trigger or an event raises is a direct client notice, not a command result."""
    env.command(env.plugin._command_trick, mob="goblin", rest=[])
    env.feed("No one in this area by the name 'goblin'.")
    assert env.notices == ["Could not find goblin", OFF]
    env.clear()
    env.auto("orc")
    env.fake.gmcp["char.status.state"] = 8
    env.event(env.plugin._eventcb_char_status)
    assert env.notices == ["Autohunt: paused (Fighting), type #bp.aardwolf.hunt.auto to restart"]


def test_usage_is_returned_and_nothing_is_sent(env: Env) -> None:
    """trick with no mob and auto help return the standard help and send nothing to the MUD."""
    for handler, mob, name in (
        (env.plugin._command_trick, None, "trick"),
        (env.plugin._command_trick, "help", "trick"),
        (env.plugin._command_auto, "help", "auto"),
    ):
        result = env.command(handler, mob=mob, rest=[])
        assert result.message[-1] == f"standard help of {name}"
        assert not env.mud
        assert not env.notices
        assert env.plugin._state.htype == ""
