"""Pure state, constants and helpers of the hunt plugin. No bastproxy imports.

``HuntState`` holds every branch of the hunt. Its methods change the state and return
``Effects``: what to send to the MUD, what to tell the client, which trigger groups to turn on or
off and what else to do. The plugin wires triggers, events and commands to it and carries the
effects out. Truthiness follows the Lua it was ported from: an empty string is a value, so a test
is ``is not None`` or ``is not False``, never ``if value:``.
"""

import re
import shlex
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any, NamedTuple

# the events the plugin listens to; copied, because a plugin never imports another
EVENT_DISCONNECT = "ev_libs.net.mud_muddisconnect"
EVENT_GMCP_STATUS = "ev_libs.net.mud_gmcp_char.status"
EVENT_GMCP_ROOM = "ev_libs.net.mud_gmcp_room.info"
EVENT_GMCP_WRONGDIR = "ev_libs.net.mud_gmcp_room.wrongdir"
EVENT_TO_MUD_READ = "ev_to_mud_data_read"
EVENT_WALK_STARTED = "ev_plugins.client.mapper_walk_started"
EVENT_GOTO_STARTED = "ev_plugins.client.mapper_goto_started"
EVENT_POST_STARTUP = "ev_bastproxy.libs.plugins.loader_post_startup_plugins_loaded"
EVENT_ALIASES_LOADED = "ev_plugins.client.aliases_loaded"

# the APIs of other plugins and of the framework
API_EXISTS = "libs.api:api.exists"
API_LINE_RUN = "plugins.core.commands:command.line.run"
API_ROOM_LIST = "plugins.client.mapper:room.list"
API_ALIAS_ADD = "plugins.client.aliases:alias.add"
API_ALIAS_GET = "plugins.client.aliases:alias.get"
API_ALIAS_REMOVE = "plugins.client.aliases:alias.remove"
MAPPER = "plugins.client.mapper"
MAPPER_FIND = "find"
GMCP_STATE = "char.status.state"
GMCP_ROOM_NUM = "room.info.num"

# the id of the triggers plugin trigger that matches every line
ALL_LINES_ID = "t_plugins.core.triggers_all"

SETTING_AUTOMAPPER = "automapper"
SETTING_MAXSENDS = "maxsends"
AUTOMAPPER_HELP = "after a hunttrick finds the mob, run the mapper find of the room it is in"
MAXSENDS_DEFAULT = 200
MAXSENDS_MIN = 10
MAXSENDS_MAX = 1000
MAXSENDS_HELP = "the most commands one hunt sends to the MUD before it stops, 10 to 1000"

GROUP_HUNT = "hunt"
GROUP_DOOR = "huntdoor"

ALIAS_GROUP = "aardwolf_hunt"
ALIAS_TRICK = "ht"
ALIAS_AUTO = "ha"
COMMAND_TAIL = ".aardwolf.hunt"
ALIAS_TAILS: Mapping[str, str] = {
    ALIAS_TRICK: f"{COMMAND_TAIL}.trick",
    ALIAS_AUTO: f"{COMMAND_TAIL}.auto",
}

# the Aardwolf character state while fighting
STATE_FIGHTING = 8

# The exits of Aardwolf: the six names the mapper plugin uses, and their one-letter abbreviations.
# Only these are sent to the MUD as a direction.
EXIT_NAMES: frozenset[str] = frozenset(
    {"north", "south", "east", "west", "up", "down", "n", "s", "e", "w", "u", "d"}
)

# the column the room name starts in on a line of the where command
WHERE_ROOM_COLUMN = 29

# the mob to hunt and the one remembered while paused hold a str, or False for none (Lua false)
Mob = str | bool


class TriggerSpec(NamedTuple):
    """A trigger the plugin adds: its name, regex, group and whether it starts on."""

    name: str
    regex: str
    group: str
    enabled: bool = False


# The triggers match with ``re.match``, so a pattern that was not anchored at the start of the
# line carries a lazy ``.*?`` in front, which finds the same leftmost match a search would.
# The huntnext triggers, in file order; group 1 is the mob and group 2 the direction.
NEXT_TRIGGERS: tuple[TriggerSpec, ...] = (
    TriggerSpec(
        "hunt_next1",
        r"^You are confident that (.*?) passed through here, heading (.*?)\.$",
        GROUP_HUNT,
    ),
    TriggerSpec(
        "hunt_next2",
        r"^The trail of (.*?) is confusing, but you're reasonably sure .*? headed (.*?)\.$",
        GROUP_HUNT,
    ),
    TriggerSpec(
        "hunt_next3",
        r"^The trail of (.*?) is confusing, but you're reasonably sure .*? is (.*?)\.$",
        GROUP_HUNT,
    ),
    TriggerSpec(
        "hunt_next4", r"^You are almost certain that (.*?) is (.*?) from here\.$", GROUP_HUNT
    ),
    TriggerSpec("hunt_next5", r"^You are certain that (.*?) is (.*?) from here\.$", GROUP_HUNT),
    TriggerSpec(
        "hunt_next6",
        r"^You have no idea what you're doing, but maybe (.*?) is (.*?)\?$",
        GROUP_HUNT,
    ),
    TriggerSpec(
        "hunt_next7",
        r"^You have no idea what you're doing, but maybe (.*?) left (.*?)\?$",
        GROUP_HUNT,
    ),
    TriggerSpec(
        "hunt_next8",
        r".*?There are traces of (.*?) having been here. Perhaps they lead (.*?)\?$",
        GROUP_HUNT,
    ),
)

# the huntdone triggers: the trigger name maps to the name huntdone is given; every one is in the
# hunt group, so ishere is on only while a hunt runs
DONE_TRIGGERS: tuple[TriggerSpec, ...] = (
    TriggerSpec("hunt_ishere", r"^(.*?) is here\!$", GROUP_HUNT),
    TriggerSpec("hunt_nopath", r"^You couldn't find a path to (.*?) from here\.$", GROUP_HUNT),
    TriggerSpec(
        "hunt_cpmob", r".*?You seem unable to hunt that target for some reason\.$", GROUP_HUNT
    ),
    TriggerSpec("hunt_notinarea", r"^No one in this area by the name '(.*)'\.$", GROUP_HUNT),
)
DONE_NAMES: Mapping[str, str] = {
    "hunt_ishere": "ishere",
    "hunt_nopath": "nopath",
    "hunt_cpmob": "cpmob",
    "hunt_notinarea": "notinarea",
}

# the door triggers: the trigger name maps to the name opendoor is given
DOOR_TRIGGERS: tuple[TriggerSpec, ...] = (
    TriggerSpec("hunt_nopass", r"^Magical wards around .* bounce you back\.$", GROUP_DOOR),
    TriggerSpec("hunt_doorclose", r"^.* is closed\.$", GROUP_DOOR),
    TriggerSpec("hunt_nokey", r"^The .* is locked and you do not have a key\.$", GROUP_DOOR),
    TriggerSpec("hunt_dooropen", r"^You open .*\.$", GROUP_DOOR),
)
DOOR_NAMES: Mapping[str, str] = {
    "hunt_nopass": "nopass",
    "hunt_doorclose": "doorclose",
    "hunt_nokey": "nokey",
    "hunt_dooropen": "dooropen",
}

# every hunt trigger in file order
TRIGGERS: tuple[TriggerSpec, ...] = NEXT_TRIGGERS + DONE_TRIGGERS + DOOR_TRIGGERS

_MOBNUM = re.compile(r"[0-9]*\.*(.*)", re.DOTALL)

HELP_RULE = "-" * 47


def strip_mobnum(mob: str) -> str:
    """Return the mob name without a leading ``N.`` count, as ``2.goblin`` gives ``goblin``."""
    match = _MOBNUM.match(mob)
    return match.group(1) if match else mob


def name_matches(mobname: str, wanted: str) -> bool:
    """Return True when the mob the MUD named holds the wanted name, ignoring case."""
    return wanted.lower() in mobname.lower()


def where_room(line: str) -> str:
    """Return the room name of a line of the where command."""
    return line[WHERE_ROOM_COLUMN:].strip()


def find_arguments(room: str) -> str:
    """Return the arguments of the mapper find command for a room name, in the current area.

    ``--area=`` is the area flag with its empty value, which the command reads as the current
    area; ``--`` then ends the options, so a room name that starts with ``-`` is text.
    """
    return f"--area= -- {shlex.quote(room)}"


def clean_direction(text: object) -> str | None:
    """Return a direction the MUD named when it is a known exit name, else None.

    Only surrounding whitespace is removed; the exit name is compared without regard to case.
    """
    if not isinstance(text, str):
        return None
    direction = text.strip()
    return direction if direction.lower() in EXIT_NAMES else None


def unsafe_send(command: str, prefix: str, separator: str) -> bool:
    """Return True when a command must not be sent to the MUD by the hunt.

    A command is refused when it holds a control character or a line break, holds the command
    separator, or starts with the command prefix: such a line would be read by the proxy as
    more than the one MUD command the hunt means to send.
    """
    if not command.isprintable():
        return True
    if separator and separator in command:
        return True
    return bool(prefix) and command.lstrip().startswith(prefix)


def to_num(value: object) -> float | None:
    """Return a value as a number, or None when it is not one (Lua ``tonumber``)."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int | float):
        return value
    if isinstance(value, str):
        try:
            return float(value.strip())
        except ValueError:
            return None
    return None


def our_alias(name: str, alias: Mapping[str, Any] | None) -> bool:
    """Return True when an alias is the one this plugin added under that name."""
    if not alias or name not in ALIAS_TAILS:
        return False
    return alias.get("group") == ALIAS_GROUP and str(alias.get("expansion", "")).endswith(
        ALIAS_TAILS[name]
    )


@dataclass
class Effects:
    """What the plugin does after a state change, in the order it does it."""

    # trigger groups to turn on or off, in order
    groups: list[tuple[str, bool]] = field(default_factory=list)
    # True to look at every line for the where reply, False to stop, None for no change
    where: bool | None = None
    notes: list[str] = field(default_factory=list)
    sends: list[str] = field(default_factory=list)
    # the room name to hand to the mapper find command
    find_room: str | None = None
    # errors to log: a mirror of a run time error of the original
    errors: list[str] = field(default_factory=list)
    # refusals to log as warnings: text from the MUD or a command that was not used
    warnings: list[str] = field(default_factory=list)


class _CapReachedError(Exception):
    """The hunt has sent as many commands as the maxsends setting allows."""


class HuntState:
    """The state of the hunt and every branch that changes it."""

    def __init__(self) -> None:
        self.command = "#bp.aardwolf.hunt"
        # set by the plugin before each call
        self.automapper = False
        self.mapper_installed = False
        self.maxsends = MAXSENDS_DEFAULT
        # the command prefix and separator of the proxy, set by the plugin before each call
        self.prefix = ""
        self.separator = ""
        # the state of the original
        self.htype = ""
        self.mob: Mob = ""
        self.hmob = ""
        self.lastroom: float | None = -1
        self.count = 0
        self.mobnum = 1
        self.lastdir = ""
        self.opening = False
        self.seenhunt = False
        self.mobinterrupted: Mob | None = None
        self.where_on = False
        # the commands the hunt in progress has sent
        self.sends = 0

    # helpers

    def _run(self, action: Callable[[Effects], None]) -> Effects:
        """Run an action; when the cap is reached, stop the hunt and say so."""
        fx = Effects()
        try:
            action(fx)
        except _CapReachedError:
            fx.notes.append(f"Autohunt: stopped after {self.maxsends} commands (maxsends)")
            fx.notes.append("Autohunt: off")
            self._reset(fx)
        return fx

    def _send(self, fx: Effects, command: str) -> None:
        """Send a command to the MUD, counted against the cap.

        A command that holds the separator or a control character, or starts with the command
        prefix, is logged and not sent, and does not count against the cap.
        """
        if unsafe_send(command, self.prefix, self.separator):
            fx.warnings.append("refused to send a command that holds a command character")
            return
        if self.sends >= self.maxsends:
            raise _CapReachedError
        self.sends += 1
        fx.sends.append(command)

    def _refuses_mob(self, fx: Effects, mob: str) -> bool:
        """Return True, with a note, when the hunt of this mob could not be sent as one command."""
        if not unsafe_send(f"hunt {mob}", self.prefix, self.separator):
            return False
        fx.warnings.append("refused a mob name that holds a command character")
        fx.notes.append("Autohunt: that mob name can't be hunted")
        return True

    def _where(self, fx: Effects, flag: bool) -> None:
        """Turn the where catch-all on or off."""
        self.where_on = flag
        fx.where = flag

    def _reset(self, fx: Effects) -> None:
        """Reset the hunt (the original's huntreset); the rest of the state stays."""
        self.htype = ""
        self.count = 0
        self.lastroom = -1
        self.mob = ""
        self.mobnum = 1
        self.sends = 0
        fx.groups.append((GROUP_HUNT, False))
        fx.groups.append((GROUP_DOOR, False))

    def _help(self, fx: Effects, usage: str, what: str, argument: str, rest: str) -> None:
        """Add the help lines; both commands show a header that says trick."""
        fx.notes.extend(
            [
                "",
                "hunt trick",
                HELP_RULE,
                f"Usage: {self.command}.{usage} <mobname>",
                what,
                argument,
                rest,
            ]
        )

    # the original's functions

    def huntreset(self) -> Effects:
        """Reset the hunt."""
        fx = Effects()
        self._reset(fx)
        return fx

    def _huntdone(self, fx: Effects, name: str | None) -> None:
        """The hunt ended, or the hunt trick moves to the next mob."""
        if name == "cpmob" and self.htype == "trick":
            fx.notes.append(f"Found at {self.mobnum}.{self.mob}")
            self._send(fx, f"where {self.mobnum}.{self.mob}")
            if self.mapper_installed and self.automapper:
                self.hmob = str(self.mob)
                self._where(fx, True)
        elif self.htype == "trick" and name not in ("nopath", "ishere"):
            fx.notes.append(f"Could not find {self.mob}")
        elif self.htype == "trick":
            self.mobnum += 1
            self._send(fx, f"hunt {self.mobnum}.{self.mob}")
            return
        fx.notes.append("Autohunt: off")
        self._reset(fx)

    def huntdone(self, name: str | None = None) -> Effects:
        """The hunt ended: a trigger name, or None for a stop."""
        return self._run(lambda fx: self._huntdone(fx, name))

    def huntnext(self, mobname: str, direction: str) -> Effects:
        """A hunt line named a mob and a direction."""

        def action(fx: Effects) -> None:
            if self.mob is False:
                fx.errors.append("huntnext: there is no mob to hunt")
                return
            wanted = strip_mobnum(str(self.mob))
            auto_match = name_matches(mobname, wanted) and self.htype == "auto"
            clean = clean_direction(direction) if auto_match else None
            if auto_match and clean is None:
                # not a known exit name: nothing is sent and nothing changes
                fx.warnings.append("huntnext: ignored a direction that is not an exit name")
                fx.notes.append("Autohunt: ignored an unknown direction")
                return
            self.seenhunt = True
            if auto_match and clean is not None:
                self.lastdir = clean
                self._send(fx, self.lastdir)
            elif self.htype == "trick":
                self.mobnum += 1
                self._send(fx, f"hunt {self.mobnum}.{self.mob}")

        return self._run(action)

    def opendoor(self, name: str) -> Effects:
        """A door line: open the door the last step ran into, or give up."""

        def action(fx: Effects) -> None:
            if name == "nokey" and self.opening:
                self.opening = False
                fx.notes.append("Could not open door")
                self._huntdone(fx, None)
            elif name in ("nopass", "doorclose", "dooropen"):
                # lastdir is empty before a first step, or an exit name; anything else is refused
                if self.lastdir != "" and clean_direction(self.lastdir) is None:
                    fx.warnings.append("opendoor: the last direction is not an exit name")
                    return
                if name == "dooropen":
                    self._send(fx, self.lastdir)
                else:
                    self.opening = True
                    self._send(fx, f"open {self.lastdir}")

        return self._run(action)

    def where(self, line: str) -> Effects:
        """A line while the where reply is awaited."""
        fx = Effects()
        if line != "" and self.hmob.lower() in line.lower():
            self._where(fx, False)
            room = where_room(line)
            if room.isprintable():
                fx.find_room = room
            else:
                fx.warnings.append("where: the room name holds a control character")
        return fx

    # the commands

    def auto(self, arg: str | None) -> Effects:
        """The auto command; ``arg`` is the first word given, or None."""

        def action(fx: Effects) -> None:
            if arg == "help":
                self._help(
                    fx,
                    "auto",
                    "autohunt a mob",
                    "(optional) argument 1 is the mob to hunt",
                    "  if no mob is specified, the plugin will hunt the last mob that was tried",
                )
                return
            if arg is not None and self._refuses_mob(fx, arg):
                return
            if self.htype == "trick":
                # a hunt trick keeps running as a trick: a mob is remembered as the original did
                # (the mob changes, nothing is sent), a bare auto changes nothing
                if arg is not None:
                    self.mob = arg
                return
            running = self.htype != ""
            current = self.mob
            self.mob = False
            if running:
                # a new auto while a hunt runs restarts it, a difference from the original
                self._reset(fx)
            if arg is None and running and isinstance(current, str) and current != "":
                self.mob = current
            elif arg is None and self.mobinterrupted not in (None, False):
                self.mob = self.mobinterrupted
                self.mobinterrupted = None
            elif arg is not None:
                self.mob = arg
            else:
                fx.notes.append("I don't have a mob to hunt!")
            if self.mob is not False:
                fx.notes.append(f"Hunting {self.mob}")
                fx.groups.append((GROUP_HUNT, True))
                fx.groups.append((GROUP_DOOR, True))
                self.htype = "auto"
                self._send(fx, f"hunt {self.mob}")

        return self._run(action)

    def trick(self, arg: str | None) -> Effects:
        """The trick command; ``arg`` is the first word given, or None."""

        def action(fx: Effects) -> None:
            if arg is None or arg == "help":
                self._help(
                    fx,
                    "trick",
                    "use the hunt trick to find the room a mob is in",
                    "(optional) argument 1 is the mob to find",
                    "  if no mob is specified, the plugin will find the last mob that was tried",
                )
                return
            if self._refuses_mob(fx, arg):
                return
            self.mob = arg
            if self.htype != "":
                return
            fx.notes.append(f"Using hunttrick to hunt {self.mob}")
            fx.groups.append((GROUP_HUNT, True))
            self.htype = "trick"
            self._send(fx, f"hunt {self.mob}")

        return self._run(action)

    def stop(self) -> Effects:
        """The stop and off commands."""
        return self.huntdone(None)

    # GMCP

    def char_status(self, state: object) -> Effects:
        """The character state changed: a fight pauses the hunt."""
        fx = Effects()
        if state is None:
            fx.errors.append("char.status: there is no state in the status")
            return fx
        if to_num(state) == STATE_FIGHTING and self.htype != "":
            fx.notes.append(
                f"Autohunt: paused (Fighting), type {self.command}.{self.htype} to restart"
            )
            self.mobinterrupted = self.mob
            self._reset(fx)
        return fx

    def room_info(self, num: object) -> Effects:
        """A room arrived: hunt again from it when a hunt line was seen."""

        def action(fx: Effects) -> None:
            # a room with no usable number is nil, which differs from any lastroom
            room = to_num(num)
            if room != self.lastroom and self.seenhunt:
                if self.htype == "auto":
                    if self.mob is False:
                        fx.errors.append("room.info: there is no mob to hunt")
                        return
                    self._send(fx, f"hunt {self.mob}")
                    self.seenhunt = False
                self.count = 0
            self.lastroom = room

        return self._run(action)

    def wrongdir(self) -> Effects:
        """The MUD said the last move went the wrong way."""

        def action(fx: Effects) -> None:
            self.count += 1
            if self.count > 1 and self.htype == "auto":
                fx.notes.append("Autohunt: haven't moved in 2 hunts, so finishing")
                self._huntdone(fx, None)

        return self._run(action)

    # the rules that keep the hunt from running away

    def disconnect(self) -> Effects:
        """The connection dropped: forget the hunt and stop reading the where reply."""
        fx = Effects()
        self._reset(fx)
        self._where(fx, False)
        return fx

    def user_command(self) -> Effects:
        """The user typed a command: it stops an auto hunt."""
        return self._stop_auto("Autohunt: stopped, you typed a command")

    def walk_started(self) -> Effects:
        """A mapper walk or goto started: it stops an auto hunt."""
        return self._stop_auto("Autohunt: stopped, a walk started")

    def _stop_auto(self, note: str) -> Effects:
        """Stop an auto hunt with a note; any other state is left alone."""

        def action(fx: Effects) -> None:
            if self.htype != "auto":
                return
            fx.notes.append(note)
            self._huntdone(fx, None)

        return self._run(action)
