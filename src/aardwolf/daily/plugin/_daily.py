"""Aardwolf daily plugin: raise an event when the daily blessing is available."""

import copy
import logging
import time
from collections.abc import Callable
from typing import Any

from bastproxy.libs.logger import get_logger, log_to
from bastproxy.libs.records import NetworkData, SendDataDirectlyToMud
from bastproxy.plugins._baseplugin import BasePlugin, RegisterPluginHook
from bastproxy.plugins.core.commands import AddCommand, AddParser, CommandResult
from bastproxy.plugins.core.events import RegisterToEvent

from aardwolf._libs.eventu import own_event, own_events
from aardwolf._libs.validate import time_format_error

from ..libs import (
    ALL_LINES_ID,
    BLESSING_WAIT,
    DAILY_CMD,
    EVENT_DISCONNECT,
    EVENTS,
    KIND_INSTANTLEVEL,
    RECEIVE_WINDOW,
    SETTING_TIME_FORMAT,
    SUFFIX_AVAILABLE,
    SUFFIX_RECEIVED,
    TIME_FORMAT,
    TIMER_NAME,
    TRIGGER_LEFT,
    TRIGGER_LEVEL_USED,
    TRIGGER_READY,
    TRIGGER_TABLE,
    TRIGGER_TOOK,
    TRIGGER_WAIT,
    TRIGGERS,
    BlessingReader,
    active_lines,
    is_active_state,
    next_message,
    parse_wait,
    remaining_from_groups,
)

EVENT_CHAR_ACTIVE = "ev_libs.api_character_active"
STATE_PATH = "char.status.state"


class DailyPlugin(BasePlugin):
    """Raise an event when the daily blessing can be received, and track what it gave."""

    @RegisterPluginHook("__init__")
    def _phook_init_plugin(self) -> None:
        """Start with nothing known about the daily."""
        self._next_time: float | None = None
        self._available = False
        self._reader = BlessingReader()
        self._listening = False
        # when the took line was seen, until a table read starts
        self._took_at: float | None = None
        # when the current read started, and what the blessing gave
        self._read_time = 0.0
        self._active: list[dict[str, Any]] = []
        self._last_rewards: list[dict[str, Any]] = []

    @RegisterPluginHook("after_load")
    def _phook_initialize(self) -> None:
        """Add the setting, event and triggers, and check the daily when the character is active."""
        self.api("plugins.core.settings:setting.add")(
            self.plugin_id,
            SETTING_TIME_FORMAT,
            TIME_FORMAT,
            str,
            "the strftime pattern of the time the next command shows",
            nocolor=True,
            validator=time_format_error,
        )
        add_event = self.api("plugins.core.events:event.add")
        for event_name, info in own_events(self.plugin_id, EVENTS).items():
            add_event(
                event_name,
                self.plugin_id,
                description=info["description"],
                arg_descriptions=info["arg_descriptions"],
            )
        callbacks: dict[str, Callable[[], None]] = {
            TRIGGER_WAIT: self._trigger_wait,
            TRIGGER_READY: self._trigger_ready,
            TRIGGER_TOOK: self._trigger_took,
            TRIGGER_TABLE: self._trigger_table,
            TRIGGER_LEFT: self._trigger_left,
            TRIGGER_LEVEL_USED: self._trigger_level_used,
        }
        for spec in TRIGGERS:
            result = self.api("plugins.core.triggers:trigger.add")(spec.name, spec.regex)
            if not result.success:
                get_logger(self.plugin_id).error("could not add the %s trigger", spec.name)
                continue
            self.api("plugins.core.triggers:trigger.register")(
                result.trigger.trigger_id, callbacks[spec.name]
            )
        if self.api("libs.api:character.is.active")():
            self._check()

    # scheduling

    def _schedule(self, seconds: int) -> None:
        """Remember when the daily is next available and arm the timer for it."""
        self._remove_timer()
        if seconds < 1:
            self._set_available()
            return
        self._available = False
        self._next_time = time.time() + seconds
        self.api("plugins.core.timers:timer.add")(
            TIMER_NAME, self._timer_available, seconds, onetime=True
        )
        log_to(self.plugin_id, logging.DEBUG, "daily blessing timer set for %d seconds", seconds)

    def _remove_timer(self) -> None:
        """Remove the timer when there is one (timer.remove logs an error for a missing one)."""
        if self.api("plugins.core.timers:timer.exists")(TIMER_NAME):
            self.api("plugins.core.timers:timer.remove")(TIMER_NAME)

    def _set_available(self) -> None:
        """The daily can be received: forget the next time and raise the event."""
        self._remove_timer()
        self._next_time = None
        self._available = True
        self.api("plugins.core.events:event.raise")(own_event(self.plugin_id, SUFFIX_AVAILABLE))

    def _timer_available(self) -> None:
        """The timer fired."""
        self._set_available()

    # triggers

    def _trigger_wait(self) -> None:
        """A line says how long until the next daily."""
        record = self.api("plugins.core.events:event.current.record.get")() or {}
        seconds = parse_wait((record.get("matches") or {}).get("wait"))
        if seconds is None:
            log_to(self.plugin_id, logging.DEBUG, "daily wait line could not be read")
            return
        self._schedule(seconds)

    def _trigger_ready(self) -> None:
        """A line says the daily can be received now."""
        self._set_available()

    def _trigger_took(self) -> None:
        """The daily was received: the next one is after the blessing wait."""
        self._took_at = time.time()
        self._schedule(BLESSING_WAIT)

    def _trigger_table(self) -> None:
        """The blessing table starts: read it, as a receive when the took line just came."""
        now = time.time()
        took = self._took_at
        self._took_at = None
        received = took is not None and now - took <= RECEIVE_WINDOW
        self._read_time = took if received and took is not None else now
        self._reader.start(received)
        self._listen(True)

    def _trigger_left(self) -> None:
        """A line says how many uses of a blessing remain."""
        record = self.api("plugins.core.events:event.current.record.get")() or {}
        matches = record.get("matches") or {}
        update = remaining_from_groups(str(matches.get("count")), str(matches.get("what")))
        if update is None:
            return
        kind, count = update
        for row in list(self._active):
            if row["kind"] != kind:
                continue
            if count < 1:
                self._active.remove(row)
            else:
                row["count"] = count

    def _trigger_level_used(self) -> None:
        """The free level of the blessing was used."""
        for row in list(self._active):
            if row["kind"] != KIND_INSTANTLEVEL:
                continue
            left = (row["count"] or 1) - 1
            if left < 1:
                self._active.remove(row)
            else:
                row["count"] = left

    # reading the table

    def _listen(self, flag: bool) -> None:
        """Start or stop looking at every line."""
        if flag and not self._listening:
            self._listening = bool(
                self.api("plugins.core.triggers:trigger.register")(ALL_LINES_ID, self._line)
            )
        elif not flag and self._listening:
            self.api("plugins.core.triggers:trigger.unregister")(ALL_LINES_ID, self._line)
            self._listening = False

    def _line(self) -> None:
        """Feed a line to the reader; the end of the table ends the read."""
        record = self.api("plugins.core.events:event.current.record.get")() or {}
        line = record.get("line")
        text = str(getattr(line, "noansi", line)) if line is not None else ""
        if self._reader.feed(text, bool(getattr(line, "is_prompt", False))):
            self._end_read()

    def _end_read(self) -> None:
        """The table is complete: replace the active blessings and raise the receive."""
        self._listen(False)
        now = time.time()
        rows = [row.as_dict() for row in self._reader.rows]
        rewards = [reward.as_dict() for reward in self._reader.rewards]
        self._active = [
            {"kind": r["kind"], "text": r["text"], "count": r["count"], "expires": now + r["left"]}
            for r in rows
        ]
        if not self._reader.received:
            return
        self._last_rewards = copy.deepcopy(rewards)
        self.api("plugins.core.events:event.raise")(
            own_event(self.plugin_id, SUFFIX_RECEIVED),
            event_args={"time": int(self._read_time), "rows": rows, "rewards": rewards},
        )

    @RegisterToEvent(event_name=EVENT_DISCONNECT)
    def _eventcb_disconnect(self) -> None:
        """Drop a read in progress and the active blessings."""
        self._listen(False)
        self._reader = BlessingReader()
        self._took_at = None
        self._active = []

    # active character

    @RegisterToEvent(event_name=EVENT_CHAR_ACTIVE)
    def _eventcb_character_active(self) -> None:
        """The character is first active: check the daily."""
        record = self.api("plugins.core.events:event.current.record.get")() or {}
        if record.get("is_character_active"):
            self._check()

    def _check(self) -> None:
        """Send daily when the character is active, nothing is known and it is not available."""
        if self._next_time is not None or self._available:
            return
        state = self.api("libs.net.protocols:gmcp.value.get")(STATE_PATH)
        if is_active_state(state):
            self._send_to_mud(DAILY_CMD)

    def _send_to_mud(self, line: str) -> None:
        """Send a line straight to the mud."""
        SendDataDirectlyToMud(NetworkData([line], owner_id=f"{self.plugin_id}:_send_to_mud"))()

    # commands

    @AddCommand()
    @AddParser(description="show when the next daily is")
    def _command_next(self) -> CommandResult:
        """Show when the next daily is."""
        time_format = str(
            self.api("plugins.core.settings:setting.get")(self.plugin_id, SETTING_TIME_FORMAT)
        )
        return CommandResult(True, [next_message(self._next_time, self._available, time_format)])

    @AddCommand()
    @AddParser(description="show the active daily blessings and what remains")
    def _command_blessings(self) -> CommandResult:
        """Show the active daily blessings and the counts remaining."""
        return CommandResult(True, active_lines(self._active, self._last_rewards, time.time()))
