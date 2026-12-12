"""Aardwolf chatecho plugin: hide chats from the main output, and mute players."""

import re
import time
from collections.abc import Callable, Mapping
from typing import Any

from bastproxy.libs.api import AddAPI
from bastproxy.libs.logger import get_logger
from bastproxy.libs.persistentdict import PersistentDict
from bastproxy.libs.records import (
    NetworkData,
    NetworkDataLine,
    Originated,
    ProcessDataToClient,
    SendDataDirectlyToClient,
)
from bastproxy.libs.webview import ViewBuilder
from bastproxy.plugins._baseplugin import BasePlugin, RegisterPluginHook
from bastproxy.plugins.core.commands import AddArgument, AddCommand, AddParser, CommandResult
from bastproxy.plugins.core.events import RegisterToEvent

from ..libs import (
    API_COLOR_ANSI,
    API_COLOR_STRIP,
    API_GMCP_SEND,
    API_GMCP_VALUE,
    API_GROUP_TOGGLE,
    API_MUD_CONNECTED,
    API_SPANS,
    ECHO_HINTS,
    EDIT_TABS,
    EVENT_GMCP_COMM,
    EVENT_GMCP_STATUS,
    EVENT_PLUGIN_UNLOADED,
    EVENT_TO_MUD_READ,
    GMCP_MODULES,
    IG_RE,
    IGNORE_END_REGEX,
    IGNORE_LIMIT_REGEX,
    IGNORE_START_REGEX,
    INIT_CHANNEL_KEYS,
    INIT_NONCHANNEL_KEYS,
    NONCHANNEL_LABELS,
    NONCHANNEL_TRIGGERS,
    PROVIDER_ECHO,
    STATE_NOTE,
    STORE_CHANNELS,
    STORE_MUTES,
    STORE_NONCHANNELS,
    TAB_CHANNELS,
    TRIGGER_END_GAG_KEEP,
    TRIGGER_END_GAG_OMIT,
    TRIGGER_IGNORE_END,
    TRIGGER_IGNORE_LIMIT,
    TRIGGER_IGNORE_START,
    WEB_PROVIDER_ADD,
    WEB_PROVIDER_CHANGED,
    apply_mute,
    apply_unmute,
    build_echo_view,
    channels_from_store,
    check_muted,
    echo_all,
    echo_status_lines,
    is_valid_name,
    mute_list_lines,
    mute_rows,
    mutes_from_store,
    mutes_to_store,
    prune_mutes,
    rejection_lines,
    should_echo,
    skip_donation,
    split_echo,
)

GROUP_END_GAG = "end_gag"
REPLAY_NOTE = "Replaying all channel messages received while in note writing mode..."


class ChatechoPlugin(BasePlugin):
    """Hide chats from the main output while a capture plugin shows them, and mute players."""

    @RegisterPluginHook("__init__")
    def _phook_init_plugin(self) -> None:
        """Load the echo tables and the mute list."""
        self.store = PersistentDict(
            self.plugin_id, self.plugin_info.data_directory / "chatecho.txt", "c"
        )
        self.channels = channels_from_store(self.store.get(STORE_CHANNELS), INIT_CHANNEL_KEYS)
        self.nonchannels = channels_from_store(
            self.store.get(STORE_NONCHANNELS), INIT_NONCHANNEL_KEYS
        )
        self.mutes = mutes_from_store(self.store.get(STORE_MUTES))
        # the plugins that want chats hidden; with none, nothing is hidden
        self.enablers: set[str] = set()
        # the chats received while the character writes a note
        self.msg_buffer: list[str] = []
        # the name of the last ``ig`` the client typed
        self.ignore_name = ""
        self._groups_ready = False
        self._provider_added = False
        # the tab the Chat Echo window shows; the ``edit`` command changes it
        self.edit_tab = TAB_CHANNELS
        self.attributes_to_save_on_reload = ["enablers", "msg_buffer"]

    @RegisterPluginHook("after_load")
    def _phook_initialize(self) -> None:
        """Ask for the GMCP modules and add the triggers."""
        self.api("libs.net.protocols:gmcp.modules.add")(GMCP_MODULES)
        for name, regex in NONCHANNEL_TRIGGERS:
            self._add_trigger(
                name,
                regex,
                self._trigger_untagged,
                enabled=False,
                omit=True,
                priority=101,
                stopevaluating=True,
            )
        group = self._group()
        self._add_trigger(
            TRIGGER_END_GAG_OMIT,
            r"^$",
            self._trigger_end_gag,
            enabled=False,
            omit=True,
            group=group,
        )
        self._add_trigger(
            TRIGGER_END_GAG_KEEP,
            r".",
            self._trigger_end_gag,
            enabled=False,
            priority=101,
            group=group,
        )
        self._groups_ready = True
        self._add_trigger(
            TRIGGER_IGNORE_LIMIT, IGNORE_LIMIT_REGEX, self._trigger_ignore_limit, enabled=False
        )
        self._add_trigger(
            TRIGGER_IGNORE_START, IGNORE_START_REGEX, self._trigger_ignore_start, enabled=False
        )
        self._add_trigger(
            TRIGGER_IGNORE_END, IGNORE_END_REGEX, self._trigger_ignore_end, enabled=False
        )
        self._sync_triggers()
        self._save()
        # reloaded while playing: no character_active hook follows
        if self.api("libs.api:character.is.active")():
            self._gmcp_on()
        self._provider_added = bool(
            self.api(WEB_PROVIDER_ADD)(
                self.plugin_id, PROVIDER_ECHO, self._provider_echo, kind="view", hints=ECHO_HINTS
            )
        )

    @RegisterPluginHook("character_active")
    def _phook_character_active(self) -> None:
        """The character is in the game: ask the MUD for the chats and the status."""
        self._gmcp_on()

    # Runs before the base uninitialize hook (priority 100).
    @RegisterPluginHook("uninitialize", priority=10)
    def _phook_gmcp_off(self) -> None:
        """On a real unload, tell the MUD to stop sending the chats; a reload keeps them on."""
        if self.is_reloading_f:
            return
        if self.api(API_MUD_CONNECTED)():
            self.api(API_GMCP_SEND)("gmcpchannels off")

    @RegisterPluginHook("save")
    def _phook_save(self) -> None:
        """Save the tables and the mutes."""
        self.store.sync()

    # helpers

    def _gmcp_on(self) -> None:
        """Ask the MUD for the chats and the character status."""
        self.api(API_GMCP_SEND)("gmcpchannels on")
        self.api(API_GMCP_SEND)("request char")

    def _group(self) -> str:
        """Return the end_gag group name; group names are global, so it carries the plugin id."""
        return f"{self.plugin_id}.{GROUP_END_GAG}"

    def _cmd(self, name: str) -> str:
        """Return the full command of one of the plugin's commands."""
        return f"#bp.{self.plugin_id.removeprefix('plugins.')}.{name}"

    def _record(self) -> dict[str, Any]:
        """Return the record of the current event."""
        return dict(self.api("plugins.core.events:event.current.record.get")() or {})

    def _args(self) -> dict[str, Any]:
        """Return the arguments of the running command."""
        args = self.api("plugins.core.commands:command.current.args.get")()
        return dict(args) if args else {}

    @property
    def never_hide(self) -> bool:
        """True while no plugin wants chats hidden."""
        return not self.enablers

    def _now(self) -> int:
        """Return the epoch second, as the original's os.time."""
        return int(time.time())

    def _changed(self) -> None:
        """Tell the web plugin the Chat Echo window changed, when it was accepted."""
        if self._provider_added:
            self.api(WEB_PROVIDER_CHANGED)(self.plugin_id, PROVIDER_ECHO)

    def _provider_echo(self) -> dict[str, Any]:
        """The Chat Echo view: the channels, the other chats and the mutes."""
        builder = ViewBuilder(self.api(API_SPANS))
        return build_echo_view(
            builder,
            self._cmd,
            self.channels,
            self.nonchannels,
            mute_rows(self.mutes, self._now()),
            self.edit_tab,
        )

    def _save(self) -> None:
        """Save the tables; the mutes only when some are left after the expired ones go."""
        prune_mutes(self.mutes, self._now())
        self.store[STORE_CHANNELS] = dict(self.channels)
        self.store[STORE_NONCHANNELS] = dict(self.nonchannels)
        if self.mutes:
            self.store[STORE_MUTES] = mutes_to_store(self.mutes)
        else:
            self.store.pop(STORE_MUTES, None)
        self.store.sync()
        self._changed()

    def _add_trigger(
        self, name: str, regex: str, func: Callable[[], None], **kwargs: object
    ) -> None:
        """Add a trigger and register its callback."""
        result = self.api("plugins.core.triggers:trigger.add")(name, regex, **kwargs)
        if not result.success:
            get_logger(self.plugin_id).error("could not add the %s trigger", name)
            return
        self.api("plugins.core.triggers:trigger.register")(result.trigger.trigger_id, func)

    def _toggle(self, name: str, flag: bool) -> None:
        """Turn a trigger of the plugin on or off."""
        self.api("plugins.core.triggers:trigger.toggle.enable")(name, flag)

    def _other_should_echo(self, key: str) -> bool:
        """Return True when a non-channel chat stays in the main output."""
        return self.never_hide or self.nonchannels.get(key, True)

    def _sync_triggers(self) -> None:
        """Turn each untagged trigger on only while hiding is enabled and its echo is off."""
        for name, _ in NONCHANNEL_TRIGGERS:
            self._toggle(name, not self._other_should_echo(name))

    def _note(self, lines: list[str]) -> None:
        """Show local lines to the clients, as the original's Note."""
        data = NetworkData(
            [NetworkDataLine(line, preamble=False) for line in lines],
            owner_id=f"{self.plugin_id}:note",
        )
        SendDataDirectlyToClient(data)()

    def _arm_end_gag(self) -> None:
        """Gag the blank line that follows."""
        if self._groups_ready:
            self.api(API_GROUP_TOGGLE)(self._group(), True)

    def _echo_msg(self, msg: str) -> None:
        """Show a chat in the main output as MUD text, so the triggers see it."""
        ansi = self.api(API_COLOR_ANSI)(msg)
        compact = self.api(API_GMCP_VALUE)("config.compact") == "YES"
        lines = [
            NetworkDataLine(text, originated=Originated.MUD) for text in split_echo(ansi, compact)
        ]
        ProcessDataToClient(NetworkData(lines, owner_id=f"{self.plugin_id}:echo"))()
        self._arm_end_gag()

    def _writing_note(self) -> bool:
        """Return True while the character is in note writing mode (state 5)."""
        return str(self.api(API_GMCP_VALUE)("char.status.state")) == "5"

    def _is_muted(self, player: str) -> bool:
        """Return True when a player is muted; an expired mute is deleted and saved."""
        muted, changed = check_muted(self.mutes, player, self._now())
        if changed:
            self._save()
        return muted

    # the hooks and the triggers

    @RegisterToEvent(event_name=EVENT_GMCP_COMM)
    def _eventcb_comm(self) -> None:
        """A GMCP comm.channel message: echo it, buffer it while writing a note, or drop it."""
        data = self._record().get("data")
        if not isinstance(data, Mapping):
            return
        msg = str(data.get("msg") or "")
        chan = str(data.get("chan") or "")
        player = str(data.get("player") or "")
        plain = self.api(API_COLOR_STRIP)(msg)
        if skip_donation(self.never_hide, self.nonchannels.get("clan_donations", True), plain):
            return
        self.channels.setdefault(chan, True)
        if not should_echo(self.never_hide, self.channels[chan], self._is_muted(player)):
            return
        if self._writing_note():
            self.msg_buffer.append(msg)
        else:
            self._echo_msg(msg)

    @RegisterToEvent(event_name=EVENT_GMCP_STATUS)
    def _eventcb_status(self) -> None:
        """The character status changed: replay what came while a note was written."""
        if self._writing_note() or not self.msg_buffer:
            return
        self._note([REPLAY_NOTE])
        buffered, self.msg_buffer = self.msg_buffer, []
        for msg in buffered:
            self._echo_msg(msg)

    @RegisterToEvent(event_name=EVENT_PLUGIN_UNLOADED)
    def _eventcb_plugin_unloaded(self) -> None:
        """A plugin was unloaded: it no longer wants chats hidden."""
        plugin_id = self._record().get("plugin_id")
        if plugin_id in self.enablers:
            self.enablers.discard(str(plugin_id))
            self._apply_hiding()

    @RegisterToEvent(event_name=EVENT_TO_MUD_READ)
    def _eventcb_mud_sent(self) -> None:
        """A line the client typed goes to the MUD: watch the ``ig`` command."""
        line = self._record().get("line")
        if line is None or not getattr(line, "is_io", False):
            return
        if getattr(line, "fromclient", False) is not True:
            return
        raw = getattr(line, "line", None)
        if not isinstance(raw, str):
            return
        found = IG_RE.match(raw.rstrip("\r\n"))
        if found is None:
            return
        self.ignore_name = (found.group(2) or "").strip()
        self._toggle(TRIGGER_IGNORE_LIMIT, True)
        self._toggle(TRIGGER_IGNORE_START, True)

    def _trigger_untagged(self) -> None:
        """A non-channel chat line was hidden: gag the blank line that follows."""
        self._arm_end_gag()

    def _trigger_end_gag(self) -> None:
        """The line after a hidden chat: it was omitted if blank, kept otherwise; stop gagging."""
        self.api(API_GROUP_TOGGLE)(self._group(), False)

    def _trigger_ignore_limit(self) -> None:
        """The MUD says the ignore limit is met: offer the mute list."""
        self._toggle(TRIGGER_IGNORE_LIMIT, False)
        if not self._is_muted(self.ignore_name):
            self._note(
                [
                    "Maybe you'd like to just mute channel messages from them instead with "
                    f"`{self._cmd('mute')} {self.ignore_name}`?"
                ]
            )
        self.ignore_name = ""

    def _trigger_ignore_start(self) -> None:
        """The ignore list starts: its end is the next blank line."""
        self._toggle(TRIGGER_IGNORE_START, False)
        self._toggle(TRIGGER_IGNORE_LIMIT, False)
        self._toggle(TRIGGER_IGNORE_END, True)

    def _trigger_ignore_end(self) -> None:
        """The ignore list ended: show the mute list."""
        self._toggle(TRIGGER_IGNORE_END, False)
        self._note(["", *self._mute_lines()])

    # hiding

    def _apply_hiding(self) -> None:
        """Follow the enablers: default the non-channel echoes, and set the triggers."""
        if self.enablers:
            for key in INIT_NONCHANNEL_KEYS:
                self.nonchannels.setdefault(key, True)
        self._sync_triggers()

    @AddAPI("enable.hiding", description="ask for chats to be hidden from the main output")
    def _api_enable_hiding(self, enabled: bool, enabler_id: str) -> None:
        """Register or drop a plugin that shows the chats itself, so they can be hidden."""
        if enabled:
            self.enablers.add(enabler_id)
        else:
            self.enablers.discard(enabler_id)
        self._apply_hiding()

    @AddAPI("check.if.muted", description="check if a player is muted")
    def _api_check_if_muted(self, player: str) -> bool:
        """Return True when a player is muted; an expired mute is deleted and saved."""
        return self._is_muted(player)

    # commands

    def _mute_lines(self) -> list[str]:
        """Return the lines of the mute list."""
        return mute_list_lines(self.mutes, self._now())

    def _name_result(self, name: str) -> CommandResult | None:
        """Return an error result when a name is not made of word characters."""
        if name and not is_valid_name(name):
            return CommandResult(False, [f"{name} is not a player name."])
        return None

    @AddCommand()
    @AddParser(description="open the Chat Echo window on its channels, other chats or mutes tab")
    @AddArgument(
        "section",
        help="the tab to show",
        nargs="?",
        default=TAB_CHANNELS,
        choices=list(EDIT_TABS),
    )
    def _command_edit(self) -> CommandResult:
        """Open the Chat Echo window, where each echo and each mute can be changed."""
        self.edit_tab = str(self._args().get("section") or TAB_CHANNELS)
        self._changed()
        return CommandResult(True, [f"The Chat Echo window shows the {self.edit_tab} tab."])

    @AddCommand()
    @AddParser(description="mute a player's chats (not an ignore); with no name, list the mutes")
    @AddArgument("who", help="the player", nargs="?", default="")
    @AddArgument("minutes", help="the minutes to mute, else until removed", nargs="?", default="")
    def _command_mute(self) -> CommandResult:
        """Mute a player, or list the mutes."""
        args = self._args()
        name = str(args.get("who") or "")
        minutes = str(args.get("minutes") or "")
        if (error := self._name_result(name)) is not None:
            return error
        if minutes and not re.fullmatch(r"\d+", minutes, re.ASCII):
            return CommandResult(False, [f"{minutes} is not a number of minutes."])
        lines = [""]
        if name:
            now = self._now()
            check_muted(self.mutes, name, now)
            lines.append(apply_mute(self.mutes, name, int(minutes) if minutes else None, now))
            self._save()
        return CommandResult(True, lines + self._mute_lines())

    @AddCommand()
    @AddParser(description="stop muting a player; with no name, list the mutes")
    @AddArgument("who", help="the player", nargs="?", default="")
    @AddArgument("minutes", help="ignored", nargs="?", default="")
    def _command_unmute(self) -> CommandResult:
        """Unmute a player, or list the mutes."""
        name = str(self._args().get("who") or "")
        if (error := self._name_result(name)) is not None:
            return error
        lines = [""]
        if name:
            lines.append(apply_unmute(self.mutes, name, self._now()))
            self._save()
        return CommandResult(True, lines + self._mute_lines())

    @AddCommand()
    @AddParser(description="clear the mute list")
    def _command_mute_clear(self) -> CommandResult:
        """Clear the mute list."""
        self.mutes = {}
        self._save()
        return CommandResult(True, ["Mute list cleared."])

    @AddCommand()
    @AddParser(description="show every chat in the main output or hide them; none lists them")
    @AddArgument("state", help="on or off", nargs="?", default=None, choices=["on", "off"])
    def _command_echo(self) -> CommandResult:
        """Show or hide all the channels, or list the echo of each."""
        state = str(self._args().get("state") or "")
        if not state:
            return CommandResult(True, echo_status_lines(self.channels))
        if state == "off" and self.never_hide:
            return CommandResult(False, rejection_lines(self._cmd))
        flag = state == "on"
        echo_all(self.channels, flag)
        self._save()
        colour, word = ("@G", "shown") if flag else ("@R", "hidden")
        return CommandResult(
            True,
            [
                f"@YAll chats are now{colour} {word} @Yin the main window.@w",
                f"@Y{STATE_NOTE}@w",
                "",
            ],
        )

    def _edit_echo(
        self, table: dict[str, bool], labels: Mapping[str, str] | None, noun: str
    ) -> list[str] | None:
        """List an echo table, show one key or set one from the arguments; None for no key."""
        args = self._args()
        key = str(args.get("key") or "")
        state = str(args.get("state") or "")
        if not key:
            return [
                f"{'on ' if table[name] else 'off'}  {name}"
                + (f"  ({labels[name]})" if labels and name in labels else "")
                for name in sorted(table)
            ]
        if key not in table:
            return None
        if state:
            table[key] = state == "on"
        return [f"{noun} {key} is {'on' if table[key] else 'off'}."]

    @AddCommand()
    @AddParser(description="list which channels show in the main output, or turn one on or off")
    @AddArgument("key", help="the channel", nargs="?", default="")
    @AddArgument("state", help="on or off", nargs="?", default=None, choices=["on", "off"])
    def _command_channels(self) -> CommandResult:
        """Edit the echo of the channels."""
        result = self._edit_echo(self.channels, None, "Channel")
        if result is None:
            return CommandResult(False, [f"Unknown channel: {self._args().get('key')}"])
        if self._args().get("state"):
            self._save()
        return CommandResult(True, result)

    @AddCommand()
    @AddParser(description="list which other chats show in the main output, or turn one on or off")
    @AddArgument("key", help="the chat, as listed", nargs="?", default="")
    @AddArgument("state", help="on or off", nargs="?", default=None, choices=["on", "off"])
    def _command_nonchannels(self) -> CommandResult:
        """Edit the echo of the non-channel chats."""
        result = self._edit_echo(self.nonchannels, NONCHANNEL_LABELS, "Chat")
        if result is None:
            return CommandResult(False, [f"Unknown chat: {self._args().get('key')}"])
        if self._args().get("state"):
            self._sync_triggers()
            self._save()
        return CommandResult(True, result)
