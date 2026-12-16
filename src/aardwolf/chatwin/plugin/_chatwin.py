"""Aardwolf chatwin plugin: keep the chats in the tabs of a web client window."""

import time
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from bastproxy.libs.api import AddAPI
from bastproxy.libs.logger import get_logger
from bastproxy.libs.persistentdict import PersistentDict
from bastproxy.libs.records import NetworkData, NetworkDataLine, SendDataDirectlyToClient
from bastproxy.libs.webview import ViewBuilder
from bastproxy.plugins._baseplugin import BasePlugin, RegisterPluginHook
from bastproxy.plugins.core.commands import AddArgument, AddCommand, AddParser, CommandResult
from bastproxy.plugins.core.events import RegisterToEvent

from aardwolf._libs.validate import int_validator

from ..libs import (
    API_CHECK_MUTED,
    API_ENABLE_HIDING,
    API_EXISTS,
    API_SPANS,
    API_STRIP,
    API_TOKENS,
    CHAT_HINTS,
    DATE_FORMATS,
    DEFAULT_DATE_FORMAT,
    DEFAULT_SAVED_LINES,
    EVENT_GMCP_COMM,
    GMCP_MODULES,
    LOG_NAME,
    MAX_LINES,
    MAX_TAB_NAME,
    NONCHANNEL_LABELS,
    NONCHANNEL_TRIGGERS,
    NOT_FOUND,
    PROVIDER_CHAT,
    SCROLLBACK_NAME,
    SCROLLBACK_VERSION,
    SETTING_DATE_FORMAT,
    SETTING_LOG,
    SETTING_LOG_COLOURS,
    SETTING_LOG_SIZE,
    SETTING_LOG_TIMESTAMPS,
    SETTING_SAVED_LINES,
    STORE_SCROLLBACK,
    TRIGGER_REMOTE_SOCIALS,
    WEB_PROVIDER_ADD,
    WEB_PROVIDER_CHANGED,
    Tab,
    add_default_channels,
    add_lines,
    add_new_channel,
    build_capture_menu,
    build_echo_menu,
    build_menu,
    build_tab_menu,
    build_view,
    capture_choices,
    capture_digest,
    capture_tab_options,
    captured_channels,
    echo_cmd,
    find_command_tab,
    find_tab,
    from_store,
    is_donation,
    is_remote_social,
    log_size_text,
    log_text,
    name_tab,
    neighbour_index,
    new_tab,
    next_tab_number,
    nonchannel_captured,
    pick_selected,
    remove_controls,
    scrollback_from_store,
    scrollback_to_store,
    should_split,
    split_message,
    split_name,
    stamp,
    to_store,
    trim_to_fit,
)

STORE_TABS = "tabs"
STORE_NEXT_ID = "next_id"
STORE_SELECTED = "selected"
MAX_SHOWN = 16
TAB_TOO_LONG = f"A tab name is at most {MAX_TAB_NAME} characters."


class ChatwinPlugin(BasePlugin):
    """Capture the chats of the MUD into tabs and offer them as a web data provider."""

    @RegisterPluginHook("__init__")
    def _phook_init_plugin(self) -> None:
        """Load the tabs and their captures, then the saved scrollback."""
        self.store = PersistentDict(
            self.plugin_id, self.plugin_info.data_directory / "tabs.txt", "c"
        )
        self.tabs: list[Tab] = from_store(self.store.get(STORE_TABS))
        self.next_id = next_tab_number(self.tabs, self.store.get(STORE_NEXT_ID))
        if not self.tabs:
            self.tabs.append(new_tab(self.next_id))
            self.next_id += 1
        # the tab a client is asked to show: one value for every client
        self.selected_tab = pick_selected(self.tabs, self.store.get(STORE_SELECTED))
        # the keys of the capture dialogs built lately, by digest: channels, then non-channels
        self.shown: dict[bool, dict[str, dict[str, list[str]]]] = {False: {}, True: {}}
        self._provider_added = False
        # the scrollback is saved apart from the tabs, in the save hook; it survives a reload
        self.scrollback = PersistentDict(
            self.plugin_id, self.plugin_info.data_directory / SCROLLBACK_NAME, "c"
        )
        if self.scrollback.get("version") == SCROLLBACK_VERSION:
            scrollback_from_store(self.tabs, self.scrollback.get(STORE_SCROLLBACK))
        self._scrollback_dirty = False
        self.attributes_to_save_on_reload = ["tabs", "next_id", "selected_tab"]

    @RegisterPluginHook("after_load")
    def _phook_initialize(self) -> None:
        """Add the settings and the triggers, ask for the chat messages and offer the window."""
        add = self.api("plugins.core.settings:setting.add")
        add(
            self.plugin_id,
            SETTING_DATE_FORMAT,
            DEFAULT_DATE_FORMAT,
            str,
            "the strftime pattern of the timestamp of each chat; one of the listed patterns",
            nocolor=True,
            choices=[fmt.format for fmt in DATE_FORMATS],
        )
        add(self.plugin_id, SETTING_LOG, False, bool, "write the chats to ChatLog.txt")
        add(
            self.plugin_id,
            SETTING_LOG_COLOURS,
            True,
            bool,
            "keep the colour codes in the log file",
        )
        add(
            self.plugin_id,
            SETTING_LOG_TIMESTAMPS,
            True,
            bool,
            "put the timestamp in the log file",
        )
        add(
            self.plugin_id,
            SETTING_LOG_SIZE,
            0.0,
            float,
            "the size in MB at which the log file is renamed and a new one starts; 0 for never",
        )
        add(
            self.plugin_id,
            SETTING_SAVED_LINES,
            DEFAULT_SAVED_LINES,
            int,
            "the lines of each tab kept over a proxy restart; 0 keeps none",
            validator=int_validator(0, MAX_LINES),
        )
        self.api("libs.net.protocols:gmcp.modules.add")(GMCP_MODULES)
        add_default_channels(self.tabs)
        callbacks: dict[str, Callable[[], None]] = {
            name: self._trigger_untagged for name, _ in NONCHANNEL_TRIGGERS
        }
        callbacks[TRIGGER_REMOTE_SOCIALS] = self._trigger_rsocial
        for name, regex in NONCHANNEL_TRIGGERS:
            self._add_trigger(name, regex, callbacks[name])
        self._sync_triggers()
        self._provider_added = bool(
            self.api(WEB_PROVIDER_ADD)(
                self.plugin_id, PROVIDER_CHAT, self._provider_chat, kind="view", hints=CHAT_HINTS
            )
        )
        self._save()
        self._enable_hiding(True)

    # Runs before the base uninitialize hook (priority 100).
    @RegisterPluginHook("uninitialize", priority=10)
    def _phook_uninitialize(self) -> None:
        """Stop asking for the chats to be hidden; they would vanish with no window."""
        self._enable_hiding(False)

    @RegisterPluginHook("save")
    def _phook_save(self) -> None:
        """Save the tabs and, when it changed, the scrollback."""
        self.store.sync()
        self._save_scrollback()

    # helpers

    def _setting(self, name: str) -> object:
        """Return a setting of the plugin."""
        return self.api("plugins.core.settings:setting.get")(self.plugin_id, name)

    def _set(self, name: str, value: object) -> None:
        """Change a setting of the plugin."""
        self.api("plugins.core.settings:setting.set")(self.plugin_id, name, value)

    def _cmd(self, name: str) -> str:
        """Return the full command of one of the plugin's commands."""
        return f"#bp.{self.plugin_id.removeprefix('plugins.')}.{name}"

    def _enable_hiding(self, flag: bool) -> None:
        """Tell the chatecho plugin whether this window shows the chats, when it is loaded."""
        if self.api(API_EXISTS)(API_ENABLE_HIDING):
            self.api(API_ENABLE_HIDING)(flag, self.plugin_id)

    def _is_muted(self, player: str) -> bool:
        """Return True when the chatecho plugin says the player is muted."""
        if not self.api(API_EXISTS)(API_CHECK_MUTED):
            return False
        return bool(self.api(API_CHECK_MUTED)(player))

    def _record(self) -> dict[str, Any]:
        """Return the record of the current event."""
        return dict(self.api("plugins.core.events:event.current.record.get")() or {})

    def _args(self) -> dict[str, Any]:
        """Return the arguments of the running command."""
        args = self.api("plugins.core.commands:command.current.args.get")()
        return dict(args) if args else {}

    def _save(self) -> None:
        """Save the tabs and their captures."""
        self.store[STORE_TABS] = to_store(self.tabs)
        self.store[STORE_NEXT_ID] = self.next_id
        self.store[STORE_SELECTED] = pick_selected(self.tabs, self.selected_tab)
        self.store.sync()

    def _scrollback_changed(self) -> None:
        """Note that the saved copy of the scrollback is out of date."""
        self._scrollback_dirty = True

    def _save_scrollback(self, force: bool = False) -> None:
        """Write the scrollback when it changed, or at once when forced; keep the flag on error."""
        if not (force or self._scrollback_dirty):
            return
        keep = int(str(self._setting(SETTING_SAVED_LINES)))
        try:
            self.scrollback["version"] = SCROLLBACK_VERSION
            self.scrollback[STORE_SCROLLBACK] = scrollback_to_store(self.tabs, keep)
            self.scrollback.sync()
        except OSError as exc:
            get_logger(self.plugin_id).error(
                "could not save the scrollback to %s: %s",
                self.plugin_info.data_directory / SCROLLBACK_NAME,
                exc,
            )
            return
        self._scrollback_dirty = False

    def _add_trigger(self, name: str, regex: str, func: Callable[[], None]) -> None:
        """Add a chat trigger, off until a tab captures it, and register its callback."""
        result = self.api("plugins.core.triggers:trigger.add")(name, regex, enabled=False)
        if not result.success:
            get_logger(self.plugin_id).error("could not add the %s trigger", name)
            return
        self.api("plugins.core.triggers:trigger.register")(result.trigger.trigger_id, func)

    def _sync_triggers(self) -> None:
        """Turn each chat trigger on while some tab captures its chat."""
        toggle = self.api("plugins.core.triggers:trigger.toggle.enable")
        for name, _ in NONCHANNEL_TRIGGERS:
            toggle(name, nonchannel_captured(self.tabs, name))

    def _changed(self) -> None:
        """Tell the web plugin the window changed, when it was accepted."""
        if self._provider_added:
            self.api(WEB_PROVIDER_CHANGED)(self.plugin_id, PROVIDER_CHAT)

    def _updated(self, triggers: bool = False) -> None:
        """A tab or a capture changed: save, follow the captures with the triggers, refresh."""
        if triggers:
            self._sync_triggers()
        self._save()
        self._changed()

    # the messages

    def _timestamp(self) -> str:
        """Return the timestamp of now in the chosen format; empty when there is none."""
        pattern = str(self._setting(SETTING_DATE_FORMAT))
        return time.strftime(pattern) if pattern else ""

    def _log(self, lines: list[str], timestamp: str) -> None:
        """Append a message to the log file, and start a new file when it is full."""
        text = log_text(
            lines,
            timestamp,
            bool(self._setting(SETTING_LOG_COLOURS)),
            bool(self._setting(SETTING_LOG_TIMESTAMPS)),
            self.api(API_STRIP),
        )
        path = self.plugin_info.data_directory / LOG_NAME
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as handle:
                handle.write(text + "\n")
            size = path.stat().st_size
            if should_split(size, float(str(self._setting(SETTING_LOG_SIZE)))):
                path.rename(self._free_split_path(path, int(time.time())))
        except OSError as exc:
            get_logger(self.plugin_id).error(
                "COMMUNICATION LOG ERROR: failed to access the log file %s: %s. Fix the "
                "problem or turn off logging to file in the chatwin plugin.",
                path,
                exc,
            )
            # the original's three white on red notes (L755-757), sent to the clients
            self._notify_clients(
                [
                    "COMMUNICATION LOG ERROR: Failed to access your logging file because of "
                    "the following reason:",
                    str(exc),
                    "Fix the problem or disable Logging to File in the Communication Log plugin.",
                ]
            )

    @staticmethod
    def _free_split_path(path: Path, epoch: int) -> Path:
        """Return the first split file name that is free, so a split never replaces a file."""
        counter = 0
        while (target := path.with_name(split_name(epoch, counter))).exists():
            counter += 1
        return target

    def _notify_clients(self, lines: list[str]) -> None:
        """Send error lines, white on red and without the preamble, to the connected clients."""
        data = NetworkData(
            [NetworkDataLine(f"@x015@z001{line}@w", preamble=False) for line in lines],
            owner_id=f"{self.plugin_id}:error",
        )
        SendDataDirectlyToClient(data)()

    def _stamp_and_log(self, text: str, timestamp: str, omit_log: bool = False) -> list[str]:
        """Split a message into lines, drop control characters, log it, then stamp it."""
        lines = [remove_controls(line) for line in split_message(text, self.api(API_TOKENS))]
        if self._setting(SETTING_LOG) and not omit_log:
            self._log(lines, timestamp)
        return stamp(lines, timestamp)

    def _store_message(self, lines: list[str], label: str, channel: bool) -> None:
        """Add a message to every tab that captures its channel or non-channel label."""
        for tab in self.tabs:
            captures = tab.channels if channel else tab.nonchannels
            if captures.get(label, False):
                add_lines(tab, lines)
                self._scrollback_changed()

    def _store_channel(self, text: str, chan: str) -> None:
        """Store a channel message; a channel no tab knows is captured by every tab."""
        lines = self._stamp_and_log(text, self._timestamp())
        add_new_channel(self.tabs, chan)
        self._store_message(lines, chan, True)

    def _store_nonchannel(self, text: str, label: str) -> None:
        """Store a message that is not on a channel."""
        lines = self._stamp_and_log(text, self._timestamp())
        self._store_message(lines, label, False)

    @RegisterToEvent(event_name=EVENT_GMCP_COMM)
    def _eventcb_comm(self) -> None:
        """A GMCP comm.channel message: store it in the tabs that capture its channel."""
        data = self._record().get("data")
        if not isinstance(data, Mapping):
            return
        msg = str(data.get("msg") or "")
        chan = str(data.get("chan") or "")
        if self._is_muted(str(data.get("player") or "")):
            return
        donation = is_donation(self.api(API_STRIP)(msg))
        if donation and not nonchannel_captured(self.tabs, "clan_donations"):
            return
        # an empty message is stored too: "" is truthy in the original (Lua)
        self._store_channel(msg, chan)
        self._changed()

    def _line_text(self) -> str | None:
        """Return the colour-coded text of the line of the current trigger, if it has one."""
        text = getattr(self._record().get("line"), "colorcoded", None)
        return text if isinstance(text, str) else None

    def _trigger_untagged(self) -> None:
        """A non-channel chat line: store it under the name of its trigger."""
        text = self._line_text()
        if text is None:
            return
        self._store_nonchannel(text, str(self._record().get("trigger_name", "")))
        self._changed()

    def _trigger_rsocial(self) -> None:
        """A line that may be a remote social: store it when its colours say it is."""
        text = self._line_text()
        if text is None:
            return
        spans = self.api(API_SPANS)(text)
        if is_remote_social(spans, self.api(API_STRIP)(text)):
            self._store_nonchannel(text, TRIGGER_REMOTE_SOCIALS)
            self._changed()

    @RegisterToEvent(event_name="ev_{plugin_id}_var_saved_lines_modified")
    def _eventcb_saved_lines_modified(self) -> None:
        """The cap of the saved copy changed: write it at the next save; no window refresh."""
        self._scrollback_changed()

    @RegisterToEvent(event_name="ev_{plugin_id}_var_date_format_modified")
    @RegisterToEvent(event_name="ev_{plugin_id}_var_log_to_file_modified")
    @RegisterToEvent(event_name="ev_{plugin_id}_var_log_colour_codes_modified")
    @RegisterToEvent(event_name="ev_{plugin_id}_var_log_timestamps_modified")
    @RegisterToEvent(event_name="ev_{plugin_id}_var_log_file_size_modified")
    def _eventcb_setting_modified(self) -> None:
        """A setting the menu shows changed: refresh the window."""
        self._changed()

    # the window

    def _provider_chat(self) -> dict[str, Any]:
        """The chat view: a tab for each tab, trimmed to what the web plugin accepts."""
        builder = ViewBuilder(self.api(API_SPANS))
        tab_menu = build_tab_menu(builder, self._cmd, self.tabs)
        for nonchannel in (False, True):
            self._remember_shown(nonchannel)
        menu = build_menu(
            builder,
            self._cmd,
            str(self._setting(SETTING_DATE_FORMAT)),
            bool(self._setting(SETTING_LOG)),
            bool(self._setting(SETTING_LOG_COLOURS)),
            bool(self._setting(SETTING_LOG_TIMESTAMPS)),
            float(str(self._setting(SETTING_LOG_SIZE))),
            tab_items=[
                tab_menu[0],
                *build_capture_menu(builder, self._cmd, self.tabs),
                *tab_menu[1:],
            ],
        )
        menu += build_echo_menu(builder, echo_cmd)
        selected = pick_selected(self.tabs, self.selected_tab)
        before = sum(len(tab.lines) for tab in self.tabs)
        view = trim_to_fit(self.tabs, lambda: build_view(builder, self.tabs, menu, selected))
        if sum(len(tab.lines) for tab in self.tabs) != before:
            self._scrollback_changed()
        return view

    def _remember_shown(self, nonchannel: bool) -> None:
        """Remember the keys a dialog built now lists, by digest, for the command of its OK.

        Only the last ``MAX_SHOWN`` lists are kept, so a dialog that is far out of date, or one
        from before a reload, falls back to the current list.
        """
        values = [value for value, _ in capture_choices(self.tabs, nonchannel)]
        options = capture_tab_options(self.tabs, values, nonchannel)
        digest = capture_digest(values, options)
        shown = self.shown[nonchannel]
        shown.pop(digest, None)
        shown[digest] = options
        while len(shown) > MAX_SHOWN:
            del shown[next(iter(shown))]

    def _follow_removed(self, removed: str, index: int) -> None:
        """Keep ``selected`` naming a tab after a removal.

        It changes only when it named the removed tab, and then to the tab that took the removed
        one's place, else the new last tab. The web client shows the neighbour itself, but core
        refuses a ``selected`` that names no tab.
        """
        if self.selected_tab == removed:
            self.selected_tab = self.tabs[neighbour_index(len(self.tabs), index)].id

    # the API

    @AddAPI("store", description="store @-coded text in a chat tab")
    def _api_store(
        self,
        text: str,
        tab: str | int | None = None,
        add_timestamp: bool = True,
        omit_log: bool = False,
    ) -> bool:
        """Store text in a tab and return True when the tab exists.

        ``tab`` is a name, a number or None for the first tab. The text is logged and stamped
        before the tab is looked up by number, so a number past the last tab logs it and
        returns False; an unknown name does neither.
        """
        if tab is None:
            tab = 1
        index: int | None
        if isinstance(tab, str):
            index = find_tab(self.tabs, tab)
            if index is None:
                return False
        else:
            index = tab - 1
        lines = self._stamp_and_log(text, self._timestamp() if add_timestamp else "", omit_log)
        if not 0 <= index < len(self.tabs):
            return False
        add_lines(self.tabs[index], lines)
        self._scrollback_changed()
        self._changed()
        return True

    # commands

    def _tab_arg(self) -> int | None:
        """Return the index of the tab the command names, None when there is none."""
        return find_command_tab(self.tabs, str(self._args().get("tab", "")))

    @staticmethod
    def _not_found() -> CommandResult:
        return CommandResult(False, [NOT_FOUND])

    @AddCommand()
    @AddParser(description="add a tab, or find the tab with the name")
    @AddArgument("name", help="the name of the tab", nargs="?", default="")
    def _command_tab_add(self) -> CommandResult:
        """Add a tab; with a name, return the tab of that name when there is one."""
        name = str(self._args().get("name", "")).strip()
        if len(name) > MAX_TAB_NAME:
            return CommandResult(False, [TAB_TOO_LONG])
        existing = find_tab(self.tabs, name) if name else None
        if existing is not None:
            return CommandResult(True, [f"Tab {existing + 1} already has that name."])
        tab = new_tab(self.next_id)
        self.next_id += 1
        self.tabs.append(tab)
        self.selected_tab = tab.id
        add_default_channels(self.tabs)
        if name:
            name_tab(tab, name)
        self._updated(triggers=True)
        return CommandResult(True, [f"Added tab {len(self.tabs)}."])

    @AddCommand()
    @AddParser(description="remove a tab")
    @AddArgument("tab", help="the id, name or number of the tab")
    def _command_tab_remove(self) -> CommandResult:
        """Remove a tab; the last tab stays."""
        index = self._tab_arg()
        if len(self.tabs) < 2:
            return CommandResult(False, ["The only tab cannot be removed."])
        if index is None:
            return self._not_found()
        removed = self.tabs[index].id
        del self.tabs[index]
        self._follow_removed(removed, index)
        # the original's removeTab (L408-423) leaves the triggers as they were
        self._updated()
        self._save_scrollback(force=True)
        return CommandResult(True, [f"Removed tab {index + 1}."])

    @AddCommand()
    @AddParser(description="name a tab; with no name, clear its name")
    @AddArgument("tab", help="the id, name or number of the tab")
    @AddArgument("name", help="the new name", nargs="*", default=[])
    def _command_tab_name(self) -> CommandResult:
        """Name a tab."""
        index = self._tab_arg()
        if index is None:
            return self._not_found()
        wanted = " ".join(self._args().get("name") or [])
        if len(wanted.strip()) > MAX_TAB_NAME:
            return CommandResult(False, [TAB_TOO_LONG])
        name_tab(self.tabs[index], wanted)
        self._updated()
        name = self.tabs[index].name
        return CommandResult(
            True,
            [f"Tab {index + 1} is now named {name}." if name else f"Tab {index + 1} has no name."],
        )

    @AddCommand()
    @AddParser(description="clear the chats of a tab")
    @AddArgument("tab", help="the id, name or number of the tab")
    def _command_tab_clear(self) -> CommandResult:
        """Clear the scrollback of a tab."""
        index = self._tab_arg()
        if index is None:
            return self._not_found()
        self.tabs[index].lines.clear()
        self.tabs[index].unread = 0
        self._save_scrollback(force=True)
        self._changed()
        return CommandResult(True, [f"Cleared tab {index + 1}."])

    @AddCommand()
    @AddParser(description="mark a tab, or all tabs, read")
    @AddArgument("tab", help="the id, name or number of the tab", nargs="?", default="")
    def _command_tab_read(self) -> CommandResult:
        """Clear the unread count of a tab, or of every tab."""
        if not str(self._args().get("tab", "")):
            for tab in self.tabs:
                tab.unread = 0
            self._scrollback_changed()
            self._changed()
            return CommandResult(True, ["All tabs marked read."])
        index = self._tab_arg()
        if index is None:
            return self._not_found()
        self.tabs[index].unread = 0
        self._scrollback_changed()
        self._changed()
        return CommandResult(True, [f"Tab {index + 1} marked read."])

    def _edit_captures(
        self, captures: dict[str, bool], labels: Mapping[str, str] | None, noun: str
    ) -> list[str] | None:
        """List a capture set, show one key or set one from the arguments; None for no such key."""
        args = self._args()
        key = str(args.get("key", ""))
        state = str(args.get("state") or "")
        if not key:
            return [
                f"{'on ' if captures[name] else 'off'}  {name}"
                + (f"  ({labels[name]})" if labels and name in labels else "")
                for name in sorted(captures)
            ]
        if key not in captures:
            return None
        if state:
            captures[key] = state == "on"
        return [f"{noun} {key} is {'on' if captures[key] else 'off'}."]

    @AddCommand()
    @AddParser(description="list the channels a tab captures, or turn one on or off")
    @AddArgument("tab", help="the id, name or number of the tab")
    @AddArgument("key", help="the channel", nargs="?", default="")
    @AddArgument("state", help="on or off", nargs="?", default=None, choices=["on", "off"])
    def _command_tab_channels(self) -> CommandResult:
        """Edit the channels a tab captures."""
        index = self._tab_arg()
        if index is None:
            return self._not_found()
        result = self._edit_captures(self.tabs[index].channels, None, "Channel")
        if result is None:
            return CommandResult(False, [f"Unknown channel: {self._args().get('key')}"])
        if self._args().get("state"):
            self._updated()
        return CommandResult(True, result)

    @AddCommand()
    @AddParser(description="list the non-channel chats a tab captures, or turn one on or off")
    @AddArgument("tab", help="the id, name or number of the tab")
    @AddArgument("key", help="the chat, as listed", nargs="?", default="")
    @AddArgument("state", help="on or off", nargs="?", default=None, choices=["on", "off"])
    def _command_tab_nonchannels(self) -> CommandResult:
        """Edit the non-channel chats a tab captures."""
        index = self._tab_arg()
        if index is None:
            return self._not_found()
        result = self._edit_captures(self.tabs[index].nonchannels, NONCHANNEL_LABELS, "Chat")
        if result is None:
            return CommandResult(False, [f"Unknown chat: {self._args().get('key')}"])
        if self._args().get("state"):
            self._updated(triggers=True)
        return CommandResult(True, result)

    def _set_captures(self, nonchannel: bool) -> CommandResult:
        """Set the captures of one tab from the ticks of a dialog.

        Only the keys the dialog showed change: a ticked one is on, an unticked one is off. A key
        learned after the dialog was built keeps its capture. A ``--listed`` digest names the list
        the dialog showed; with none, or one no longer remembered, the current list is used. An
        unknown key refuses the whole change.
        """
        index = self._tab_arg()
        if index is None:
            return self._not_found()
        args = self._args()
        current = [value for value, _ in capture_choices(self.tabs, nonchannel)]
        # a dialog shows the keys its tab has; a typed command may name any key of the list
        remembered = self.shown[nonchannel].get(str(args.get("listed") or ""), {})
        values = remembered.get(self.tabs[index].id, current)
        keys = [str(key) for key in args.get("keys") or []]
        unknown = [key for key in keys if key not in values]
        if unknown:
            noun = "chat" if nonchannel else "channel"
            return CommandResult(False, [f"Unknown {noun}: {unknown[0]}"])
        captures = self.tabs[index].nonchannels if nonchannel else self.tabs[index].channels
        ticked = set(keys)
        for value in values:
            if value in ticked:
                captures[value] = True
            elif value in captures:
                captures[value] = False
        self._updated(triggers=nonchannel)
        count = sum(1 for value in values if captures.get(value, False))
        kind = "chats" if nonchannel else "channels"
        return CommandResult(True, [f"Tab {index + 1} captures {count} of {len(values)} {kind}."])

    @AddCommand()
    @AddParser(description="set the channels a tab captures at once; the dialog of the window")
    @AddArgument("--listed", help="the digest of the channels the dialog listed", default="")
    @AddArgument("tab", help="the id, name or number of the tab")
    @AddArgument("keys", help="the channels to capture", nargs="*", default=[])
    def _command_tab_set_channels(self) -> CommandResult:
        """Set the channels a tab captures from the ticks of the window dialog."""
        return self._set_captures(False)

    @AddCommand()
    @AddParser(description="set the non-channel chats a tab captures at once; the window dialog")
    @AddArgument("--listed", help="the digest of the chats the dialog listed", default="")
    @AddArgument("tab", help="the id, name or number of the tab")
    @AddArgument("keys", help="the chats to capture, as listed", nargs="*", default=[])
    def _command_tab_set_nonchannels(self) -> CommandResult:
        """Set the non-channel chats a tab captures from the ticks of the window dialog."""
        return self._set_captures(True)

    @AddCommand()
    @AddParser(description="choose the timestamp format; with no number, list the formats")
    @AddArgument("index", help="the number of the format", nargs="?", type=int, default=None)
    def _command_timestamp(self) -> CommandResult:
        """Choose the timestamp format of the chats."""
        index = self._args().get("index")
        if index is None:
            current = str(self._setting(SETTING_DATE_FORMAT))
            return CommandResult(
                True,
                [
                    f"{'*' if fmt.format == current else ' '} {number}: "
                    f"{fmt.example or 'No timestamps'}"
                    for number, fmt in enumerate(DATE_FORMATS)
                ],
            )
        if not 0 <= int(index) < len(DATE_FORMATS):
            return CommandResult(False, [f"Choose a number from 0 to {len(DATE_FORMATS) - 1}."])
        self._set(SETTING_DATE_FORMAT, DATE_FORMATS[int(index)].format)
        return CommandResult(True, [DATE_FORMATS[int(index)].note])

    def _toggle(self, name: str, texts: tuple[str, str]) -> CommandResult:
        """Turn a boolean setting on or off from the ``state`` argument, or flip it."""
        state = str(self._args().get("state") or "")
        flag = (state == "on") if state else not self._setting(name)
        self._set(name, flag)
        return CommandResult(True, [texts[0] if flag else texts[1]])

    @AddCommand()
    @AddParser(description="turn logging to ChatLog.txt on or off; with no argument, flip it")
    @AddArgument("state", help="on or off", nargs="?", default=None, choices=["on", "off"])
    def _command_log(self) -> CommandResult:
        """Turn logging to file on or off."""
        return self._toggle(
            SETTING_LOG, ("Logging to file is now ENABLED.", "Logging to file is now DISABLED.")
        )

    @AddCommand()
    @AddParser(description="keep the colour codes in the log file, or strip them")
    @AddArgument("state", help="on or off", nargs="?", default=None, choices=["on", "off"])
    def _command_log_colours(self) -> CommandResult:
        """Keep or strip the colour codes of the log file."""
        return self._toggle(
            SETTING_LOG_COLOURS,
            (
                "Color codes will be included in the log file.",
                "Color codes will be stripped from the log file.",
            ),
        )

    @AddCommand()
    @AddParser(description="put the timestamp in the log file, or leave it out")
    @AddArgument("state", help="on or off", nargs="?", default=None, choices=["on", "off"])
    def _command_log_timestamps(self) -> CommandResult:
        """Put the timestamp in the log file, or leave it out."""
        return self._toggle(
            SETTING_LOG_TIMESTAMPS,
            (
                "Timestamps will be included in the log file.",
                "Timestamps will not be included in the log file.",
            ),
        )

    @AddCommand()
    @AddParser(description="split the log file at a size in MB; 0 for never")
    @AddArgument("mb", help="the size in MB; 0 for no split", type=float)
    def _command_log_split(self) -> CommandResult:
        """Set the size at which the log file is renamed."""
        size = float(self._args().get("mb", 0))
        self._set(SETTING_LOG_SIZE, size)
        if size == 0:
            return CommandResult(True, ["Log file will not be split."])
        return CommandResult(True, [f"Log files will be split at {size:g} MB."])

    @AddCommand()
    @AddParser(description="show the tabs, the settings and the log file")
    def _command_show(self) -> CommandResult:
        """Show the tabs and the settings."""
        lines = ["Tabs:"]
        for number, tab in enumerate(self.tabs, start=1):
            lines.append(
                f"  {number}  {tab.id}  {tab.name or '-'}  lines {len(tab.lines)}  "
                f"unread {tab.unread}"
            )
        lines.append(f"Channels captured by some tab: {len(captured_channels(self.tabs))}")
        current = str(self._setting(SETTING_DATE_FORMAT))
        shown = next((fmt.example for fmt in DATE_FORMATS if fmt.format == current), current)
        lines.append(f"Timestamp: {shown or 'none'}")
        lines.append(f"Log to file: {'on' if self._setting(SETTING_LOG) else 'off'}")
        lines.append(
            f"Log with color codes: {'on' if self._setting(SETTING_LOG_COLOURS) else 'off'}"
        )
        lines.append(
            f"Log with timestamps: {'on' if self._setting(SETTING_LOG_TIMESTAMPS) else 'off'}"
        )
        lines.append(
            f"Log split size: {log_size_text(float(str(self._setting(SETTING_LOG_SIZE))))}"
        )
        lines.append(f"Log file: {self.plugin_info.data_directory / LOG_NAME}")
        lines.append(f"Saved lines per tab: {self._setting(SETTING_SAVED_LINES)}")
        lines.append(f"Saved scrollback: {self.plugin_info.data_directory / SCROLLBACK_NAME}")
        return CommandResult(True, lines)
