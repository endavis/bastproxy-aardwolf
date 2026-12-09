"""Aardwolf setupchar plugin: dtrack a skill and create a group when the character is active."""

from bastproxy.libs.records import NetworkData, SendDataDirectlyToMud
from bastproxy.plugins._baseplugin import BasePlugin, RegisterPluginHook
from bastproxy.plugins.core.events import RegisterToEvent

from ..libs import (
    DEFAULT_SKILL,
    EVENT_CHAR_ACTIVE,
    GMCP_NAME_PATH,
    SETTING_GROUP,
    SETTING_SKILL,
    dtrack_command,
    group_command,
)


class SetupCharPlugin(BasePlugin):
    """Track a skill with dtrack and create a private group when the character is first active."""

    @RegisterPluginHook("after_load")
    def _phook_initialize(self) -> None:
        """Add the settings."""
        add = self.api("plugins.core.settings:setting.add")
        add(
            self.plugin_id,
            SETTING_SKILL,
            DEFAULT_SKILL,
            str,
            'the skill to track with dtrack, "" to track none',
        )
        add(
            self.plugin_id,
            SETTING_GROUP,
            True,
            bool,
            "create a private group named for the character",
        )

    @RegisterToEvent(event_name=EVENT_CHAR_ACTIVE)
    def _eventcb_character_active(self) -> None:
        """The character is first active: track the skill and create the group."""
        record = self.api("plugins.core.events:event.current.record.get")() or {}
        if not record.get("is_character_active"):
            return
        get = self.api("plugins.core.settings:setting.get")
        dtrack = dtrack_command(get(self.plugin_id, SETTING_SKILL))
        if dtrack:
            self._send_to_mud(dtrack)
        if get(self.plugin_id, SETTING_GROUP):
            group = group_command(self.api("libs.net.protocols:gmcp.value.get")(GMCP_NAME_PATH))
            if group:
                self._send_to_mud(group)

    def _send_to_mud(self, line: str) -> None:
        """Send a line straight to the mud."""
        SendDataDirectlyToMud(NetworkData([line], owner_id=f"{self.plugin_id}:_send_to_mud"))()
