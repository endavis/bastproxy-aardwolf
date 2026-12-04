"""Aardwolf noexp plugin: follow the noexp state and toggle it around levels and campaigns."""

import copy
from collections.abc import Callable
from typing import Any

from bastproxy.libs.api import AddAPI
from bastproxy.libs.logger import get_logger
from bastproxy.libs.persistentdict import PersistentDict
from bastproxy.libs.records import NetworkData, SendDataDirectlyToMud
from bastproxy.plugins._baseplugin import BasePlugin, RegisterPluginHook
from bastproxy.plugins.core.events import RegisterToEvent

from aardwolf._libs.eventu import own_event, own_events

from ..libs import (
    API_CHARACTER_ACTIVE,
    EVENT_CAMPAIGN_START,
    EVENT_DISCONNECT,
    EVENT_LEVEL_GAIN,
    EVENTS,
    NOEXP_CMD,
    SETTING_AUTO,
    SUFFIX_CHANGED,
    TRIGGERS,
    should_send_on_campaign,
    should_send_on_level,
)


class NoexpPlugin(BasePlugin):
    """Follow the noexp state from the MUD lines and toggle it when the auto setting is on."""

    @RegisterPluginHook("__init__")
    def _phook_init_plugin(self) -> None:
        """Load the saved state."""
        self.state = PersistentDict(
            self.plugin_id, self.plugin_info.data_directory / "noexp.txt", "c"
        )
        # True from a sent noexp until the next noexp line or disconnect
        self._pending = False

    @RegisterPluginHook("after_load")
    def _phook_initialize(self) -> None:
        """Add the event, the setting and the triggers; forget a state from an old session."""
        add_event = self.api("plugins.core.events:event.add")
        for event_name, info in own_events(self.plugin_id, EVENTS).items():
            add_event(
                event_name,
                self.plugin_id,
                description=info["description"],
                arg_descriptions=info["arg_descriptions"],
            )
        self.api("plugins.core.settings:setting.add")(
            self.plugin_id,
            SETTING_AUTO,
            False,
            bool,
            "turn noexp on after a level, and off when a campaign is taken",
        )
        callbacks = self._trigger_callbacks()
        for spec in TRIGGERS:
            result = self.api("plugins.core.triggers:trigger.add")(spec.name, spec.regex)
            if not result.success:
                get_logger(self.plugin_id).error("could not add the %s trigger", spec.name)
                continue
            self.api("plugins.core.triggers:trigger.register")(
                result.trigger.trigger_id, callbacks[spec.name]
            )
        if not self.api(API_CHARACTER_ACTIVE)():
            self._reset()

    def _trigger_callbacks(self) -> dict[str, Callable[[], None]]:
        """Return the callback of each trigger, by trigger name."""
        return {spec.name: self._state_callback(spec.noexp) for spec in TRIGGERS}

    def _state_callback(self, noexp: bool) -> Callable[[], None]:
        """Return a callback that sets the state to ``noexp``."""

        def callback() -> None:
            self._set_state(noexp)

        return callback

    def _auto(self) -> bool:
        """Return the auto setting."""
        return bool(self.api("plugins.core.settings:setting.get")(self.plugin_id, SETTING_AUTO))

    def _raise_changed(self) -> None:
        """Raise the changed event with the current state."""
        self.api("plugins.core.events:event.raise")(
            own_event(self.plugin_id, SUFFIX_CHANGED),
            event_args=copy.deepcopy({"noexp": self.state.get("noexp")}),
        )

    def _set_state(self, noexp: bool | None) -> None:
        """Set the state from a MUD line; raise the event only when it changed."""
        self._pending = False
        changed = self.state.get("noexp") is not noexp
        self.state["noexp"] = noexp
        if noexp is not True:
            self.state["byauto"] = False
        self.state.sync()
        if changed:
            self._raise_changed()

    def _reset(self) -> None:
        """Forget the state: it is unknown until the next noexp line."""
        self._set_state(None)

    def _send_noexp(self) -> None:
        """Send one noexp straight to the mud and wait for its reply line."""
        self._pending = True
        SendDataDirectlyToMud(NetworkData([NOEXP_CMD], owner_id=f"{self.plugin_id}:_send_noexp"))()

    def _record(self) -> dict[str, Any]:
        """Return the record of the current event."""
        return dict(self.api("plugins.core.events:event.current.record.get")() or {})

    # events

    @RegisterToEvent(event_name=EVENT_LEVEL_GAIN)
    def _eventcb_level_gain(self) -> None:
        """A level was gained: turn noexp on, once, when it is known off."""
        kind = self._record().get("type")
        if should_send_on_level(self._auto(), kind, self.state.get("noexp"), self._pending):
            self.state["byauto"] = True
            self.state.sync()
            self._send_noexp()

    @RegisterToEvent(event_name=EVENT_CAMPAIGN_START)
    def _eventcb_campaign_start(self) -> None:
        """A campaign was taken: turn experience back on, once, when this plugin turned it off."""
        if should_send_on_campaign(
            self._auto(),
            self.state.get("noexp"),
            bool(self.state.get("byauto")),
            self._pending,
        ):
            self._send_noexp()

    @RegisterToEvent(event_name=EVENT_DISCONNECT)
    def _eventcb_disconnect(self) -> None:
        """The MUD link closed: the state is unknown until a line arrives."""
        self._reset()

    # APIs

    @AddAPI("state.get", description="return True when noexp is on, False when off, else None")
    def _api_state_get(self) -> bool | None:
        """Return True when noexp is on, False when off, None when unknown."""
        value = self.state.get("noexp")
        return None if value is None else bool(value)

    @AddAPI("auto.get", description="return True when the auto noexp setting is on")
    def _api_auto_get(self) -> bool:
        """Return True when the auto noexp setting is on."""
        return self._auto()

    @RegisterPluginHook("save")
    def _phook_save(self) -> None:
        """Save the state."""
        self.state.sync()
