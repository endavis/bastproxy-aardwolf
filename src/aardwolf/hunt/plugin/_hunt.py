"""Aardwolf hunt plugin: auto hunt a mob, or find its room with the hunt trick."""

import logging
from collections.abc import Callable
from typing import Any

from bastproxy.libs.logger import get_logger, log_to
from bastproxy.libs.records import (
    NetworkData,
    NetworkDataLine,
    SendDataDirectlyToClient,
)
from bastproxy.plugins._baseplugin import BasePlugin, RegisterPluginHook
from bastproxy.plugins.core.commands import AddArgument, AddCommand, AddParser, CommandResult
from bastproxy.plugins.core.events import RegisterToEvent

from aardwolf._libs.validate import int_validator

from ..libs import (
    ALIAS_GROUP,
    ALIAS_TAILS,
    ALL_LINES_ID,
    API_ALIAS_ADD,
    API_ALIAS_GET,
    API_ALIAS_REMOVE,
    API_EXISTS,
    API_HELP_FORMAT,
    API_LINE_RUN,
    API_ROOM_LIST,
    AUTOMAPPER_HELP,
    DONE_NAMES,
    DONE_TRIGGERS,
    DOOR_NAMES,
    DOOR_TRIGGERS,
    EVENT_ALIASES_LOADED,
    EVENT_DISCONNECT,
    EVENT_GMCP_ROOM,
    EVENT_GMCP_STATUS,
    EVENT_GMCP_WRONGDIR,
    EVENT_GOTO_STARTED,
    EVENT_POST_STARTUP,
    EVENT_TO_MUD_READ,
    EVENT_WALK_STARTED,
    GMCP_ROOM_NUM,
    GMCP_STATE,
    GROUP_HUNT,
    MAPPER,
    MAPPER_FIND,
    MAXSENDS_DEFAULT,
    MAXSENDS_HELP,
    MAXSENDS_MAX,
    MAXSENDS_MIN,
    NEXT_TRIGGERS,
    SETTING_AUTOMAPPER,
    SETTING_MAXSENDS,
    Effects,
    HuntState,
    TriggerSpec,
    find_arguments,
    our_alias,
    unsafe_send,
)

GROUP = "Hunt"


class HuntPlugin(BasePlugin):
    """Hunt a mob to its room, or use the hunt trick to find which room it is in."""

    @RegisterPluginHook("__init__")
    def _phook_init_plugin(self) -> None:
        """Create the empty state."""
        self._state = HuntState()
        self._listening = False
        # the line a hunt trigger already took, so one line starts one action only
        self._claimed: object | None = None
        self._groups_ready = False
        # the commands the hunt sent that the to-MUD handler has not seen yet
        self._own_sends: list[str] = []

    @RegisterPluginHook("after_load")
    def _phook_initialize(self) -> None:
        """Add the settings, triggers and aliases; every trigger but ``ishere`` starts off."""
        add = self.api("plugins.core.settings:setting.add")
        add(self.plugin_id, SETTING_AUTOMAPPER, False, bool, AUTOMAPPER_HELP)
        add(
            self.plugin_id,
            SETTING_MAXSENDS,
            MAXSENDS_DEFAULT,
            int,
            MAXSENDS_HELP,
            validator=int_validator(MAXSENDS_MIN, MAXSENDS_MAX),
        )
        self._state.command = f"{self._prefix()}.{self.plugin_id.removeprefix('plugins.')}"
        for spec in NEXT_TRIGGERS:
            self._add_trigger(spec, self._trigger_next)
        callbacks = self._trigger_callbacks()
        for spec in (*DONE_TRIGGERS, *DOOR_TRIGGERS):
            self._add_trigger(spec, callbacks[spec.name])
        # aliases may already be loaded, so no later event would add them
        self._add_aliases()

    @RegisterPluginHook("uninitialize", priority=10)
    def _phook_uninitialize(self) -> None:
        """On an unload, forget the hunt, stop reading every line and remove the aliases."""
        self._apply(self._state.disconnect())
        self._remove_aliases()

    # helpers

    def _group(self, suffix: str) -> str:
        """Return the trigger group name; group names are global, so it carries the plugin id."""
        return f"{self.plugin_id}.{suffix}"

    def _prefix(self) -> str:
        """Return the prefix of a command, such as ``#bp``."""
        return str(self.api("plugins.core.commands:command.prefix.get")())

    def _separator(self) -> str:
        """Return the command separator of the proxy, or an empty string when it has none."""
        separator = getattr(self.api, "command_separator", "")
        return separator if isinstance(separator, str) else ""

    def _trigger_callbacks(self) -> dict[str, Callable[[], None]]:
        """Return the callback of each done and door trigger, by trigger name.

        They are bound methods, so core knows their owner and removes them on an unload.
        """
        return {
            "hunt_ishere": self._trigger_ishere,
            "hunt_nopath": self._trigger_nopath,
            "hunt_cpmob": self._trigger_cpmob,
            "hunt_notinarea": self._trigger_notinarea,
            "hunt_nopass": self._trigger_nopass,
            "hunt_doorclose": self._trigger_doorclose,
            "hunt_nokey": self._trigger_nokey,
            "hunt_dooropen": self._trigger_dooropen,
        }

    def _add_trigger(self, spec: TriggerSpec, func: Callable[[], None]) -> None:
        """Add a trigger in its group and register its callback."""
        result = self.api("plugins.core.triggers:trigger.add")(
            spec.name, spec.regex, enabled=spec.enabled, group=self._group(spec.group)
        )
        if not result.success:
            get_logger(self.plugin_id).error("could not add the %s trigger", spec.name)
            return
        self.api("plugins.core.triggers:trigger.register")(result.trigger.trigger_id, func)
        self._groups_ready = True

    def _record(self) -> dict[str, Any]:
        """Return the record of the current event."""
        return dict(self.api("plugins.core.events:event.current.record.get")() or {})

    def _args(self) -> dict[str, Any]:
        """Return the arguments of the running command."""
        args = self.api("plugins.core.commands:command.current.args.get")()
        return dict(args) if args else {}

    def _setting(self, name: str) -> object:
        """Return a setting of the plugin."""
        return self.api("plugins.core.settings:setting.get")(self.plugin_id, name)

    def _gmcp(self, path: str) -> object:
        """Return a GMCP value."""
        return self.api("libs.net.protocols:gmcp.value.get")(path)

    def _client(self, lines: list[str]) -> None:
        """Send lines to the clients."""
        data = NetworkData(
            [NetworkDataLine(line, preamble=False) for line in lines],
            owner_id=f"{self.plugin_id}:notice",
        )
        SendDataDirectlyToClient(data)()

    def _mud(self, commands: list[str]) -> None:
        """Send commands through the normal input path, so other plugins see them.

        Each line runs as if typed (``command.line.run``), so it reaches the to-MUD handlers of
        the other plugins: the mapper's can't-move stop and cexit learning. The hunt remembers
        what it sent, so its own handler does not take a send for a typed line.
        """
        run = self.api(API_LINE_RUN)
        prefix, separator = self._prefix(), self._separator()
        for command in commands:
            # the final guard: nothing that holds a command character reaches the input path
            if unsafe_send(command, prefix, separator):
                get_logger(self.plugin_id).warning(
                    "refused to send a command that holds a command character"
                )
                continue
            self._own_sends.append(command)
            run(command)

    def _own_line(self, line: object) -> bool:
        """Return True when a line going to the MUD is one the hunt itself sent or typed.

        Measured on a live proxy: the line the to-MUD read event carries already ends in
        ``\\r\\n``, so the text is compared without its line ending. The owner of a line sent
        through ``command.line.run`` is the core commands plugin, not the caller, so the owner
        check only matches lines the hunt owns directly; the sent-text match covers the rest.
        """
        owner = str(getattr(getattr(line, "parent", None), "owner_id", ""))
        if owner == self.plugin_id or owner.startswith(f"{self.plugin_id}:"):
            return True
        raw = getattr(line, "line", None)
        if not isinstance(raw, str):
            return False
        text = raw.rstrip("\r\n")
        if text in self._own_sends:
            self._own_sends.remove(text)
            return True
        # the hunt's own aliases and commands, such as ``#bp.aardwolf.hunt.auto goblin``
        return text == self._state.command or text.startswith(f"{self._state.command}.")

    def _sync(self) -> HuntState:
        """Give the state what it needs from the settings and the mapper, and return it."""
        state = self._state
        state.automapper = bool(self._setting(SETTING_AUTOMAPPER))
        raw = self._setting(SETTING_MAXSENDS)
        state.maxsends = (
            raw if isinstance(raw, int) and not isinstance(raw, bool) else MAXSENDS_DEFAULT
        )
        state.prefix = self._prefix()
        state.separator = self._separator()
        state.mapper_installed = bool(self.api(API_EXISTS)(API_ROOM_LIST))
        return state

    def _toggle(self, group: str, flag: bool) -> None:
        """Turn a trigger group on or off, when the triggers exist."""
        if self._groups_ready:
            self.api("plugins.core.triggers:group.toggle.enable")(self._group(group), flag)

    def _listen(self, flag: bool) -> None:
        """Start or stop looking at every line for the reply of the where command."""
        if flag and not self._listening:
            self._listening = bool(
                self.api("plugins.core.triggers:trigger.register")(ALL_LINES_ID, self._where_line)
            )
        elif not flag and self._listening:
            self.api("plugins.core.triggers:trigger.unregister")(ALL_LINES_ID, self._where_line)
            self._listening = False

    def _apply(self, fx: Effects) -> None:
        """Carry out what a state change asks for."""
        for group, flag in fx.groups:
            if group == GROUP_HUNT and not flag:
                self._own_sends.clear()
            self._toggle(group, flag)
        if fx.where is not None:
            self._listen(fx.where)
        for error in fx.errors:
            get_logger(self.plugin_id).error(error)
        for warning in fx.warnings:
            get_logger(self.plugin_id).warning(warning)
        if fx.notes:
            self._client(fx.notes)
        if fx.sends:
            self._mud(fx.sends)
        if fx.find_room is not None:
            self._find(fx.find_room)

    def _find(self, room: str) -> None:
        """Show the rooms of the current area that match a room name, through the mapper."""
        success, lines = self.api("plugins.core.commands:command.run")(
            MAPPER, MAPPER_FIND, find_arguments(room)
        )
        if success is None:
            log_to([self.plugin_id], logging.DEBUG, "the mapper has no find command")
        if lines:
            self._client(list(lines))

    def _claim(self) -> bool:
        """Return True when this is the first hunt trigger to see the current line.

        The triggers of the original share one sequence number, so it ran the first one that
        matched a line and no other.
        """
        line = self._record().get("line")
        if line is not None and line is self._claimed:
            return False
        self._claimed = line
        return True

    # triggers

    def _trigger_next(self) -> None:
        """A hunt line named a mob and a direction."""
        if not self._claim():
            return
        groups: tuple[object, ...] = tuple(self._record().get("groups") or ())
        if len(groups) < 2:
            return
        self._apply(self._sync().huntnext(str(groups[0]), str(groups[1])))

    def _trigger_done(self, name: str) -> None:
        """A line that ends the hunt, or moves the hunt trick to the next mob."""
        if self._claim():
            self._apply(self._sync().huntdone(name))

    def _trigger_door(self, name: str) -> None:
        """A door line."""
        if self._claim():
            self._apply(self._sync().opendoor(name))

    def _trigger_ishere(self) -> None:
        """The mob is here."""
        self._trigger_done(DONE_NAMES["hunt_ishere"])

    def _trigger_nopath(self) -> None:
        """There is no path to the mob."""
        self._trigger_done(DONE_NAMES["hunt_nopath"])

    def _trigger_cpmob(self) -> None:
        """The mob cannot be hunted."""
        self._trigger_done(DONE_NAMES["hunt_cpmob"])

    def _trigger_notinarea(self) -> None:
        """The mob is not in the area."""
        self._trigger_done(DONE_NAMES["hunt_notinarea"])

    def _trigger_nopass(self) -> None:
        """Magical wards block the way."""
        self._trigger_door(DOOR_NAMES["hunt_nopass"])

    def _trigger_doorclose(self) -> None:
        """A door is closed."""
        self._trigger_door(DOOR_NAMES["hunt_doorclose"])

    def _trigger_nokey(self) -> None:
        """A door is locked and there is no key."""
        self._trigger_door(DOOR_NAMES["hunt_nokey"])

    def _trigger_dooropen(self) -> None:
        """A door was opened."""
        self._trigger_door(DOOR_NAMES["hunt_dooropen"])

    def _where_line(self) -> None:
        """A line while the where reply is awaited."""
        line = self._record().get("line")
        text = str(getattr(line, "noansi", line)) if line is not None else ""
        self._apply(self._sync().where(text))

    # events

    @RegisterToEvent(event_name=EVENT_DISCONNECT)
    def _eventcb_disconnect(self) -> None:
        """The connection dropped: forget the hunt."""
        self._apply(self._sync().disconnect())

    @RegisterToEvent(event_name=EVENT_GMCP_STATUS)
    def _eventcb_char_status(self) -> None:
        """The character state changed."""
        self._apply(self._sync().char_status(self._gmcp(GMCP_STATE)))

    @RegisterToEvent(event_name=EVENT_GMCP_ROOM)
    def _eventcb_room_info(self) -> None:
        """A room arrived."""
        self._apply(self._sync().room_info(self._gmcp(GMCP_ROOM_NUM)))

    @RegisterToEvent(event_name=EVENT_GMCP_WRONGDIR)
    def _eventcb_wrongdir(self) -> None:
        """The MUD said the last move went the wrong way."""
        self._apply(self._sync().wrongdir())

    @RegisterToEvent(event_name=EVENT_TO_MUD_READ)
    def _eventcb_mud_sent(self) -> None:
        """A line goes to the MUD: one a client typed stops an auto hunt.

        The hunt's own sends go through the input path as client lines, and the hunt's own
        aliases and commands are client lines too: none of them stop it.
        """
        line = self._record().get("line")
        if line is None or not getattr(line, "is_io", False):
            return
        if getattr(line, "fromclient", False) is True and not self._own_line(line):
            self._apply(self._sync().user_command())

    @RegisterToEvent(event_name=EVENT_WALK_STARTED)
    @RegisterToEvent(event_name=EVENT_GOTO_STARTED)
    def _eventcb_walk_started(self) -> None:
        """A mapper walk or goto started: it stops an auto hunt."""
        self._apply(self._sync().walk_started())

    # the aliases

    @RegisterToEvent(event_name=EVENT_ALIASES_LOADED)
    @RegisterToEvent(event_name=EVENT_POST_STARTUP)
    def _eventcb_add_aliases(self) -> None:
        """The aliases plugin may be loaded now: add the ``ht`` and ``ha`` aliases."""
        self._add_aliases()

    def _add_aliases(self) -> None:
        """Add ``ht`` and ``ha`` when aliases is loaded; one the user made is left alone."""
        if not self.api(API_EXISTS)(API_ALIAS_ADD):
            return
        prefix = self._prefix()
        for name, tail in ALIAS_TAILS.items():
            existing = self.api(API_ALIAS_GET)(name)
            if existing is not None and not our_alias(name, existing):
                log_to(
                    [self.plugin_id],
                    logging.DEBUG,
                    "the %s alias is the user's, so the hunt alias is not added",
                    name,
                )
                continue
            self.api(API_ALIAS_ADD)(name, f"{prefix}{tail}", ALIAS_GROUP)

    def _remove_aliases(self) -> None:
        """Remove the aliases on an unload, when they are still the ones this plugin added."""
        if not self.api(API_EXISTS)(API_ALIAS_ADD) or self.is_reloading_f:
            return
        for name in ALIAS_TAILS:
            if our_alias(name, self.api(API_ALIAS_GET)(name)):
                self.api(API_ALIAS_REMOVE)(name)

    # commands

    @AddCommand(group=GROUP)
    @AddParser(description="hunt a mob from room to room until it is found")
    @AddArgument(
        "mob",
        help="the mob to hunt, one word or a quoted name; none hunts the mob a fight paused",
        nargs="?",
        default=None,
    )
    @AddArgument("rest", help="ignored: only the first word is the mob", nargs="*", default=[])
    def _command_auto(self) -> CommandResult:
        """Start an auto hunt."""
        return self._finish(self._sync().auto(self._args().get("mob")), "auto")

    @AddCommand(group=GROUP)
    @AddParser(description="use the hunt trick to find the room a mob is in")
    @AddArgument("mob", help="the mob to find, one word or a quoted name", nargs="?", default=None)
    @AddArgument("rest", help="ignored: only the first word is the mob", nargs="*", default=[])
    def _command_trick(self) -> CommandResult:
        """Start the hunt trick."""
        return self._finish(self._sync().trick(self._args().get("mob")), "trick")

    @AddCommand(group=GROUP)
    @AddParser(description="stop the hunt")
    def _command_stop(self) -> CommandResult:
        """Stop the hunt."""
        return self._finish(self._sync().stop())

    @AddCommand(group=GROUP)
    @AddParser(description="stop the hunt")
    def _command_off(self) -> CommandResult:
        """Stop the hunt."""
        return self._finish(self._sync().stop())

    def _finish(self, fx: Effects, command: str | None = None) -> CommandResult:
        """Carry out a command's effects; its notes are the command's output.

        Notes raised by a trigger or an event go to the client through ``_apply``. The notes a
        command raises are taken out first and returned as the command's own lines, so they sit
        inside the command block. A command that asks for its usage returns the standard help of
        ``command``, the same text as ``-h``.
        """
        notes = list(fx.notes)
        fx.notes.clear()
        self._apply(fx)
        if fx.usage and command is not None:
            help_text = str(self.api(API_HELP_FORMAT)(self.plugin_id, command))
            notes.extend(help_text.splitlines())
        return CommandResult(True, notes)
