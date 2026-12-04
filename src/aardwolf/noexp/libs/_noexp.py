"""Pure constants and helpers of the noexp plugin, with no bastproxy imports."""

from typing import Any, NamedTuple

# the suffix of the event this plugin raises; the plugin builds the full name from its plugin id
SUFFIX_CHANGED = "changed"

EVENT_LEVEL_GAIN = "ev_plugins.aardwolf.level_gain"
# raised by the cp plugin once per campaign, when its mobs are first known
EVENT_CAMPAIGN_START = "ev_plugins.aardwolf.cp_mobsorig"
EVENT_DISCONNECT = "ev_libs.net.mud_muddisconnect"
API_CHARACTER_ACTIVE = "libs.api:character.is.active"

SETTING_AUTO = "auto"
NOEXP_CMD = "noexp"
# the type of a level_gain event that is a level, not a powerup
GAIN_TYPE_LEVEL = "level"

EVENTS: dict[str, dict[str, Any]] = {
    SUFFIX_CHANGED: {
        "description": ["raised when the noexp state changes, including back to unknown"],
        "arg_descriptions": {"noexp": "True when noexp is on, False when off, None when unknown"},
    },
}


class TriggerSpec(NamedTuple):
    """A trigger the plugin adds: its name, regex and the noexp state its line sets."""

    name: str
    regex: str
    noexp: bool


TRIGGERS: tuple[TriggerSpec, ...] = (
    TriggerSpec(
        "noexp_on_msg",
        r"^You will no longer receive experience\. Happy questing!$",
        True,
    ),
    TriggerSpec(
        "noexp_on_set",
        r"^You have set your character to receive no experience points!$",
        True,
    ),
    TriggerSpec(
        "noexp_off",
        r"^You will now receive experience\. Happy leveling!$",
        False,
    ),
)


def should_send_on_level(auto: bool, kind: object, noexp: bool | None, pending: bool) -> bool:
    """Return True when a gain should send ``noexp`` to turn it on.

    Only a level counts, not a powerup. The state must be known off: ``noexp`` is a toggle, so
    sending it with the state unknown or on could turn experience off or on the wrong way. A
    command still waiting for its reply line blocks a second one.
    """
    return auto and kind == GAIN_TYPE_LEVEL and noexp is False and not pending


def should_send_on_campaign(auto: bool, noexp: bool | None, byauto: bool, pending: bool) -> bool:
    """Return True when a new campaign should send ``noexp`` to turn experience back on.

    Only when the state is known on and this plugin turned it on.
    """
    return auto and noexp is True and byauto and not pending
