"""Pure helpers for the chatecho plugin: the echo tables, the mute list and the messages."""

import math
import re
from collections.abc import Callable, Mapping
from typing import Any

# the GMCP events of a chat message and of the character status; copied, because a plugin
# never imports another
EVENT_GMCP_COMM = "ev_libs.net.mud_gmcp_comm.channel"
EVENT_GMCP_STATUS = "ev_libs.net.mud_gmcp_char.status"
EVENT_TO_MUD_READ = "ev_to_mud_data_read"
EVENT_PLUGIN_UNLOADED = "ev_plugin_unloaded"
GMCP_MODULES = ["Comm 1", "Char 1"]

API_COLOR_ANSI = "plugins.core.colors:colorcode.to.ansicode"
API_COLOR_STRIP = "plugins.core.colors:colorcode.strip"
API_GMCP_SEND = "libs.net.protocols:gmcp.send"
API_GMCP_VALUE = "libs.net.protocols:gmcp.value.get"
API_GROUP_TOGGLE = "plugins.core.triggers:group.toggle.enable"
API_MUD_CONNECTED = "plugins.core.proxy:mud.is.connected"

STORE_CHANNELS = "channels"
STORE_NONCHANNELS = "nonchannels"
STORE_MUTES = "mutes"

# the 47 channels of the original (L320), in its order
INIT_CHANNEL_KEYS = (
    "answer",
    "auction",
    "barter",
    "cant",  # codespell:ignore cant
    "chant",
    "claninfo",
    "clantalk",
    "commune",
    "curse",
    "dtell",
    "ftalk",
    "gametalk",
    "gclan",
    "gossip",
    "grapevine",
    "gratz",
    "gtell",
    "helper",
    "immtalk",
    "inform",
    "lasertag",
    "ltalk",
    "mafiainfo",
    "market",
    "mchat",
    "mobsay",
    "music",
    "newbie",
    "pchat",
    "pokerinfo",
    "ptell",
    "question",
    "racetalk",
    "rauction",
    "restores",
    "rp",
    "say",
    "snewbie",
    "spouse",
    "tech",
    "telepathy",
    "tell",
    "tiertalk",
    "trivia",
    "wangrp",
    "wardrums",
    "yell",
)
# the seven non-channel chats of the original (L318)
INIT_NONCHANNEL_KEYS = (
    "info",
    "raidinfo",
    "claninfo",
    "clan_donations",
    "global_quest",
    "warfare",
    "remort_auction",
)
NONCHANNEL_LABELS: dict[str, str] = {
    "warfare": "WARFARE:",
    "info": "INFO:",
    "raidinfo": "RAIDINFO:",
    "claninfo": "CLANINFO:",
    "global_quest": "Global Quest:",
    "remort_auction": "Remort Auction:",
    "clan_donations": "Clan Donations",
}
# the six untagged chats that have a trigger (clan_donations has none)
NONCHANNEL_TRIGGERS = (
    ("warfare", r"^(WARFARE|GENOCIDE):.+$"),
    ("remort_auction", r"^Remort Auction:.+$"),
    ("global_quest", r"^Global Quest:.+$"),
    ("info", r"^INFO:.+$"),
    ("raidinfo", r"^RAIDINFO:.+$"),
    ("claninfo", r"^CLANINFO:.+$"),
)
TRIGGER_END_GAG_OMIT = "end_gag_omit"
TRIGGER_END_GAG_KEEP = "end_gag_keep"
TRIGGER_IGNORE_LIMIT = "ignoreLimit"
TRIGGER_IGNORE_START = "ignoreStart"
TRIGGER_IGNORE_END = "ignoreEnd"
IGNORE_LIMIT_REGEX = r"^You are already ignoring 10 people\.$"
IGNORE_START_REGEX = r"^You are (?:not ignoring anyone\.|ignoring:)$"
IGNORE_END_REGEX = r"^$"

DONATION_RE = re.compile(r"^CLAN ANNOUNCEMENT: [A-Za-z]+ has donated")
IG_RE = re.compile(r"^ig(n|no|nor|nore)?( +\w+)?$", re.IGNORECASE)  # codespell:ignore nore
NAME_RE = re.compile(r"\w+", re.ASCII)
MUTE_FOOTER = "(Muted players are not ignored in game, only removed from your channel output.)"
STATE_NOTE = (
    'Note: This does not affect "other" (non-channel) messages, which must be toggled separately.'
)

# a mute is the epoch second it ends, or True until removed
Mutes = dict[str, float | bool]


def lua_round(value: float) -> int:
    """Round as the original's commas.lua does: halves go away from zero."""
    if value >= 0:
        return math.floor(value + 0.5)
    return math.ceil(value - 0.5)


def convert_time(secs: float) -> str:
    """Return a duration in its short form, as the original's commas.lua does."""
    sign = ""
    if secs < 0:
        secs = abs(secs)
        sign = "-"
    if secs >= 60 * 60 * 24 * 6.5:
        return f"{sign}{lua_round(secs / (60 * 60 * 24 * 7))} w"
    if secs >= 60 * 60 * 23.5:
        return f"{sign}{lua_round(secs / (60 * 60 * 24))} d"
    if secs >= 60 * 59.5:
        return f"{sign}{lua_round(secs / (60 * 60))} h"
    if secs >= 59.5:
        return f"{sign}{lua_round(secs / 60)} m"
    return f"{sign}{lua_round(secs)} s"


def is_valid_name(name: str) -> bool:
    """Return True when a name to mute is made of word characters."""
    return NAME_RE.fullmatch(name) is not None


def skip_donation(never_hide: bool, donations_echo: bool, plain_msg: str) -> bool:
    """Return True when a clan donation message is dropped (the original's L430, negated)."""
    if never_hide or donations_echo:
        return False
    return DONATION_RE.match(plain_msg) is not None


def should_echo(never_hide: bool, channel_echo: bool, muted: bool) -> bool:
    """Return True when a chat is echoed to the main output (the original's L434)."""
    return never_hide or (channel_echo and not muted)


def split_echo(ansi_text: str, compact: bool) -> list[str]:
    """Return the lines of an echo: the message lines, then a blank unless compact is on."""
    lines = re.split(r"\r?\n", ansi_text)
    if not compact:
        lines.append("")
    return lines


def echo_all(table: dict[str, bool], flag: bool) -> None:
    """Set the echo of every entry of a table."""
    for key in table:
        table[key] = flag


def echo_status_lines(channels: Mapping[str, bool]) -> list[str]:
    """Return the lines of the echo status: each channel sorted, its state lime or red."""
    lines = ["@YCurrent channel echo status: @w"]
    for key in sorted(channels):
        colour = "@G" if channels[key] else "@R"
        lines.append(f"@Y{key} {colour}{'true' if channels[key] else 'false'}@w")
    lines.append("")
    return lines


def rejection_lines(cmd: Callable[[str], str]) -> list[str]:
    """Return the message shown when hiding is asked for with no capture plugin loaded."""
    return [
        "",
        f'@YYou can\'t hide messages with "{cmd("echo")} on" or "{cmd("channels")}" unless you '
        "have at least one secondary capture plugin active.@w",
        "@YIf you want to disable certain channels, do it with the available in-game commands.@w",
        "@YOtherwise at least one capture plugin, such as chatwin, must be loaded before "
        "disabling chat display in the client is allowed.@w",
        "",
    ]


# the mute list


def check_muted(mutes: Mutes, player: str, now: float) -> tuple[bool, bool]:
    """Return (muted, changed) for a player; an expired mute is deleted, which changes."""
    key = player.lower()
    value = mutes.get(key)
    if value is None:
        return False, False
    if value is True:
        return True, False
    if float(value) > now:
        return True, False
    del mutes[key]
    return False, True


def prune_mutes(mutes: Mutes, now: float) -> bool:
    """Delete the expired mutes; return True when some were deleted."""
    changed = False
    for key in list(mutes):
        changed = check_muted(mutes, key, now)[1] or changed
    return changed


def sorted_mute_list(mutes: Mutes, now: float) -> list[str]:
    """Return the names of the mutes not expired, first letter upper-cased, sorted."""
    names = []
    for key, value in mutes.items():
        if value is True or float(value) > now:
            names.append(key[:1].upper() + key[1:])
    return sorted(names)


def apply_mute(mutes: Mutes, name: str, minutes: int | None, now: float) -> str:
    """Mute a player for some minutes, or until removed, and return the message."""
    mutes[name.lower()] = True if minutes is None else int(now) + minutes * 60
    if minutes is None:
        return f"Muting {name} until removed."
    return f"Muting {name} for {minutes} minutes."


def apply_unmute(mutes: Mutes, name: str, now: float) -> str:
    """Remove a player from the mutes and return the message."""
    muted, _ = check_muted(mutes, name, now)
    if muted:
        del mutes[name.lower()]
        return f"Removing {name} from your muted list."
    return f"{name} is not currently muted."


def mute_list_lines(mutes: Mutes, now: float) -> list[str]:
    """Return the lines of the mute list."""
    names = sorted_mute_list(mutes, now)
    lines: list[str] = []
    if names:
        lines.append("You are muting:")
        for number, name in enumerate(names, start=1):
            until = mutes[name.lower()]
            duration = "forever" if until is True else f"about {convert_time(float(until) - now)}"
            lines.append(f"{number:3d}) - {name} ({duration})")
        lines.append("")
    else:
        lines.append("You are not currently muting anyone.")
    lines.append(MUTE_FOOTER)
    return lines


# the store


def channels_from_store(value: object, keys: tuple[str, ...]) -> dict[str, bool]:
    """Return an echo table from its saved form; every key of ``keys`` is there, on if new."""
    table: dict[str, bool] = {}
    if isinstance(value, Mapping):
        table = {str(key): bool(flag) for key, flag in value.items()}
    for key in keys:
        table.setdefault(key, True)
    return table


def mutes_to_store(mutes: Mutes) -> list[list[Any]]:
    """Return the mutes as pairs, which the store keeps whatever the name looks like."""
    return [[key, value] for key, value in sorted(mutes.items())]


def mutes_from_store(value: object) -> Mutes:
    """Return the mutes from their saved form, skipping what is not a pair."""
    mutes: Mutes = {}
    if not isinstance(value, list):
        return mutes
    for item in value:
        if not (isinstance(item, list | tuple) and len(item) == 2 and isinstance(item[0], str)):
            continue
        until = item[1]
        if until is True:
            mutes[item[0]] = True
        elif isinstance(until, int | float) and not isinstance(until, bool):
            mutes[item[0]] = until
    return mutes
