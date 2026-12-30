"""Aardwolf iceage plugin: raise events for Ice Age and reboot countdowns and an Ice Age ending."""

import logging
from collections.abc import Callable
from typing import Any

from bastproxy.libs.logger import get_logger, log_to
from bastproxy.plugins._baseplugin import BasePlugin, RegisterPluginHook

from aardwolf._libs.eventu import own_event, own_events

from ..libs import EVENTS, SUFFIX_ICEAGE, SUFFIX_PASSED, SUFFIX_REBOOT, TRIGGERS, minutes


class IceAgePlugin(BasePlugin):
    """Raise an event for each Ice Age and reboot countdown line, and when an Ice Age passes."""

    @RegisterPluginHook("after_load")
    def _phook_initialize(self) -> None:
        """Add the events and the triggers."""
        add_event = self.api("plugins.core.events:event.add")
        for event_name, info in own_events(self.plugin_id, EVENTS).items():
            add_event(
                event_name,
                self.plugin_id,
                description=info["description"],
                arg_descriptions=info["arg_descriptions"],
            )
        callbacks: dict[str, Callable[[], None]] = {
            SUFFIX_ICEAGE: self._trigger_iceage,
            SUFFIX_REBOOT: self._trigger_reboot,
            SUFFIX_PASSED: self._trigger_passed,
        }
        for spec in TRIGGERS:
            kwargs: dict[str, Any] = {"argtypes": {"minutes": int}} if spec.has_minutes else {}
            result = self.api("plugins.core.triggers:trigger.add")(spec.name, spec.regex, **kwargs)
            if not result.success:
                get_logger(self.plugin_id).error("could not add the %s trigger", spec.name)
                continue
            self.api("plugins.core.triggers:trigger.register")(
                result.trigger.trigger_id, callbacks[spec.event]
            )

    def _matches(self) -> dict[str, Any]:
        """Return the groups the current trigger matched."""
        record = self.api("plugins.core.events:event.current.record.get")() or {}
        return dict(record.get("matches") or {})

    def _raise(self, suffix: str, what: str) -> None:
        """Raise an event with the minutes of the current match, when they are valid."""
        left = minutes(self._matches().get("minutes"))
        if left is None:
            log_to([self.plugin_id], logging.DEBUG, "%s line without valid minutes", what)
            return
        log_to([self.plugin_id], logging.DEBUG, "%s imminent: %d minutes", what, left)
        self.api("plugins.core.events:event.raise")(
            own_event(self.plugin_id, suffix), event_args={"minutes": left}
        )

    def _trigger_iceage(self) -> None:
        """An Ice Age countdown line."""
        self._raise(SUFFIX_ICEAGE, "Ice Age")

    def _trigger_reboot(self) -> None:
        """A reboot countdown line."""
        self._raise(SUFFIX_REBOOT, "Reboot")

    def _trigger_passed(self) -> None:
        """The line that ends an Ice Age."""
        log_to([self.plugin_id], logging.DEBUG, "Ice Age passed")
        self.api("plugins.core.events:event.raise")(
            own_event(self.plugin_id, SUFFIX_PASSED), event_args={}
        )
