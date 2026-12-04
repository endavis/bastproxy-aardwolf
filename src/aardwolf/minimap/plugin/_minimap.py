"""Aardwolf minimap plugin: capture the map block and show it in a web client window."""

import logging
from collections.abc import Callable
from typing import Any

from bastproxy.libs.logger import get_logger, log_to
from bastproxy.libs.webview import ViewBuilder
from bastproxy.plugins._baseplugin import BasePlugin, RegisterPluginHook
from bastproxy.plugins.core.events import RegisterToEvent

from ..libs import (
    ALL_LINES_ID,
    API_A102_OPTION_TOGGLE,
    API_COLORCODE_STRIP,
    API_COLORCODE_TO_TOKENS,
    API_GMCP_VALUE,
    EVENT_DISCONNECT,
    EVENT_GMCP_ROOM,
    GMCP_ROOM_NAME,
    MAP_END_REGEX,
    MAP_END_TAG,
    MAP_HINTS,
    MAP_OPTION,
    MAP_START_REGEX,
    MAP_START_TAG,
    MAX_MAP_LINES,
    PROVIDER_MAP,
    SETTING_GAG,
    TRIGGER_END,
    TRIGGER_START,
    WEB_PROVIDER_ADD,
    WEB_PROVIDER_CHANGED,
    build_map_view,
    center_map,
    line_text,
)


class MinimapPlugin(BasePlugin):
    """Keep the latest map block of the MUD and offer it as a web data provider."""

    @RegisterPluginHook("__init__")
    def _phook_init_plugin(self) -> None:
        """Start with no map."""
        # the latest complete map, one colour-coded string for each line
        self.map_lines: list[str] = []
        self._buffer: list[str] = []
        self._capturing = False
        self._gag_on = True
        self._maptags_on = False
        self._web_providers: set[str] = set()
        self.attributes_to_save_on_reload = ["map_lines", "_maptags_on"]

    @RegisterPluginHook("after_load")
    def _phook_initialize(self) -> None:
        """Add the setting, the triggers and the provider, and ask for the map tags."""
        self.api("plugins.core.settings:setting.add")(
            self.plugin_id,
            SETTING_GAG,
            True,
            bool,
            "hide the map lines from the client, so the map shows only in the window",
        )
        self._gag_on = self._gag()
        self._add_trigger(TRIGGER_START, MAP_START_REGEX, self._trigger_start)
        self._add_trigger(TRIGGER_END, MAP_END_REGEX, self._trigger_end)
        # the built-in all-lines trigger sees every line, blank ones too; registered once, and
        # only the capturing flag changes (registering during a trigger event is out of order)
        self.api("plugins.core.triggers:trigger.register")(ALL_LINES_ID, self._all_line)
        self._add_web_providers()
        if not self._maptags_on:
            self.api(API_A102_OPTION_TOGGLE)(MAP_OPTION, True)
            self._maptags_on = True

    # Runs before the base uninitialize hook (priority 100).
    @RegisterPluginHook("uninitialize", priority=10)
    def _phook_uninitialize(self) -> None:
        """On a real unload, release the map tags; a reload keeps them, to not resend commands."""
        if self.is_reloading_f or not self._maptags_on:
            return
        self._maptags_on = False
        self._abort()
        self.api(API_A102_OPTION_TOGGLE)(MAP_OPTION, False)

    def _gag(self) -> bool:
        """Return True when the map lines are hidden from the client."""
        return bool(self.api("plugins.core.settings:setting.get")(self.plugin_id, SETTING_GAG))

    def _add_trigger(self, name: str, regex: str, func: Callable[[], None]) -> None:
        """Add a tag trigger and register its callback."""
        result = self.api("plugins.core.triggers:trigger.add")(name, regex, omit=self._gag_on)
        if not result.success:
            get_logger(self.plugin_id).error("could not add the %s trigger", name)
            return
        self.api("plugins.core.triggers:trigger.register")(result.trigger.trigger_id, func)

    def _abort(self) -> None:
        """Drop a block in progress and stop looking at lines; the last map stays."""
        self._capturing = False
        self._buffer = []

    def _add_web_providers(self) -> None:
        """Offer the map as a web data provider."""
        self._web_providers = set()
        if self.api(WEB_PROVIDER_ADD)(
            self.plugin_id, PROVIDER_MAP, self._provider_map, kind="view", hints=MAP_HINTS
        ):
            self._web_providers.add(PROVIDER_MAP)

    def _provider_map(self) -> dict[str, Any] | None:
        """The map view, padded so the player's marker is the centre, or None before a map."""
        if not self.map_lines:
            return None
        builder = ViewBuilder(self.api("plugins.core.colors:colorcode.to.spans"))
        centred = center_map(
            self.map_lines, self.api(API_COLORCODE_STRIP), self.api(API_COLORCODE_TO_TOKENS)
        )
        return build_map_view(builder, centred, self.api(API_GMCP_VALUE)(GMCP_ROOM_NAME))

    def _provider_changed(self, name: str) -> None:
        """Tell the web plugin a provider changed, when it was accepted."""
        if name in self._web_providers:
            self.api(WEB_PROVIDER_CHANGED)(self.plugin_id, name)

    def _record(self) -> dict[str, Any]:
        """Return the record of the current event."""
        return dict(self.api("plugins.core.events:event.current.record.get")() or {})

    def _trigger_start(self) -> None:
        """A map block starts: begin again and look at its lines."""
        self._buffer = []
        self._capturing = True

    def _all_line(self) -> None:
        """Keep a line of the block, blank ones included, and hide it when the gag is on."""
        if not self._capturing:
            return
        line = self._record().get("line")
        text = line_text(line)
        if text is None or text in (MAP_START_TAG, MAP_END_TAG):
            return
        if self._gag_on and line is not None:
            line.send = False
        self._buffer.append(text)
        if len(self._buffer) > MAX_MAP_LINES:
            log_to(
                [self.plugin_id],
                logging.WARNING,
                "map block over %s lines, dropped; the end tag was probably lost",
                MAX_MAP_LINES,
            )
            self._abort()

    def _trigger_end(self) -> None:
        """The block ends: keep it as the map when it holds lines."""
        was_capturing = self._capturing
        lines = self._buffer
        self._abort()
        if not was_capturing or not lines:
            return
        self.map_lines = lines
        self._provider_changed(PROVIDER_MAP)

    @RegisterToEvent(event_name=EVENT_DISCONNECT)
    def _eventcb_disconnect(self) -> None:
        """The mud disconnected: a block cut short must not leave the group on."""
        self._abort()

    @RegisterToEvent(event_name=EVENT_GMCP_ROOM)
    def _eventcb_room_info(self) -> None:
        """The room changed: refresh the view so its name is not one room behind."""
        if self.map_lines:
            self._provider_changed(PROVIDER_MAP)

    @RegisterToEvent(event_name="ev_{plugin_id}_var_gag_modified")
    def _eventcb_gag_modified(self) -> None:
        """The gag setting changed: hide the map lines or show them."""
        flag = bool(self._record().get("newvalue"))
        self._gag_on = flag
        for name in (TRIGGER_START, TRIGGER_END):
            self.api("plugins.core.triggers:trigger.toggle.omit")(name, flag)
