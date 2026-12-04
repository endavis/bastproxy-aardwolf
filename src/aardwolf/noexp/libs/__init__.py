"""Pure constants and helpers for the noexp plugin."""

from ._noexp import (
    API_CHARACTER_ACTIVE,
    EVENT_CAMPAIGN_START,
    EVENT_DISCONNECT,
    EVENT_LEVEL_GAIN,
    EVENTS,
    GAIN_TYPE_LEVEL,
    NOEXP_CMD,
    SETTING_AUTO,
    SUFFIX_CHANGED,
    TRIGGERS,
    TriggerSpec,
    should_send_on_campaign,
    should_send_on_level,
)

__all__ = [
    "API_CHARACTER_ACTIVE",
    "EVENTS",
    "EVENT_CAMPAIGN_START",
    "EVENT_DISCONNECT",
    "EVENT_LEVEL_GAIN",
    "GAIN_TYPE_LEVEL",
    "NOEXP_CMD",
    "SETTING_AUTO",
    "SUFFIX_CHANGED",
    "TRIGGERS",
    "TriggerSpec",
    "should_send_on_campaign",
    "should_send_on_level",
]
