"""Pure helpers for the chatecho plugin: the echo tables, the mute list and the messages."""

import math
import re
from collections.abc import Callable, Mapping, Sequence
from typing import Any, Protocol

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

API_SPANS = "plugins.core.colors:colorcode.to.spans"
WEB_PROVIDER_ADD = "plugins.core.web:web.provider.add"
WEB_PROVIDER_CHANGED = "plugins.core.web:web.provider.changed.raise"
PROVIDER_ECHO = "echo"
ECHO_HINTS: dict[str, Any] = {
    "title": "Chat Echo",
    "open_on_change": True,
    "empty": "No chat echo settings",
}
TAB_CHANNELS = "channels"
TAB_NONCHANNELS = "nonchannels"
TAB_MUTES = "mutes"
EDIT_TABS = (TAB_CHANNELS, TAB_NONCHANNELS, TAB_MUTES)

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
MUTE_MINUTES_HINT = "blank means forever until removed"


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


def mute_rows(mutes: Mutes, now: float) -> list[tuple[str, str]]:
    """Return a (name, duration) pair for each mute not expired, in the order of the list."""
    rows = []
    for name in sorted_mute_list(mutes, now):
        until = mutes[name.lower()]
        rows.append(
            (name, "forever" if until is True else f"about {convert_time(float(until) - now)}")
        )
    return rows


# the Chat Echo view


class _ViewBuilder(Protocol):
    """The part of the core ViewBuilder the Chat Echo view uses."""

    def spans(
        self,
        text: str,
        *,
        link: Mapping[str, Any] | None = None,
        tooltip: str | None = None,
    ) -> list[dict[str, Any]]:
        """The spans of a text with ``@`` codes."""
        ...

    def prompt_field(
        self,
        name: str,
        label: str,
        *,
        placeholder: str | None = None,
        default: str | None = None,
        required: bool = True,
    ) -> dict[str, Any]:
        """A field of a prompt."""
        ...

    def link(
        self,
        command: str,
        args: str | Sequence[str] | None = None,
        prompt: Sequence[Mapping[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """A link."""
        ...

    def text(self, *lines: str) -> dict[str, Any]:
        """A text node; each argument is one line."""
        ...

    def tab(self, _ident: str, _label: str, /, *body: Mapping[str, Any]) -> dict[str, Any]:
        """One tab of a tabs node."""
        ...

    def tabs(self, *tabs: Mapping[str, Any], selected: str | None = None) -> dict[str, Any]:
        """A tabs node."""
        ...

    def menu_item(
        self,
        label: str,
        command: str | None = None,
        args: str | Sequence[str] | None = None,
        *,
        prompt: Sequence[Mapping[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """A window menu item."""
        ...

    def view(
        self, *body: Mapping[str, Any], menu: Sequence[Mapping[str, Any]] | None = None
    ) -> dict[str, Any]:
        """The root of a view."""
        ...


def _echo_rows(
    builder: _ViewBuilder,
    table: Mapping[str, bool],
    labels: Mapping[str, str] | None,
    command: str,
) -> dict[str, Any]:
    """Return a text node: a line for each key with its echo state as a link that flips it."""
    lines = []
    for key in sorted(table):
        state = table[key]
        label = f"  ({labels[key]})" if labels and key in labels else ""
        spans = builder.spans(f"{key:<18}")
        spans += builder.spans(
            "@Gon @w" if state else "@Roff@w",
            link=builder.link(command, [key, "off" if state else "on"]),
            tooltip=f"Click to turn {key} {'off' if state else 'on'}",
        )
        if label:
            spans += builder.spans(label)
        lines.append({"spans": spans})
    return {"type": "text", "lines": lines}


def _mute_prompt(builder: _ViewBuilder) -> list[dict[str, Any]]:
    """Return the prompt of the mute menu item and link: the player, then the minutes."""
    return [
        builder.prompt_field("player", "Player"),
        builder.prompt_field("minutes", "Minutes", placeholder=MUTE_MINUTES_HINT, required=False),
    ]


def build_echo_view(
    builder: _ViewBuilder,
    cmd: Callable[[str], str],
    channels: Mapping[str, bool],
    nonchannels: Mapping[str, bool],
    mutes: list[tuple[str, str]],
    selected: str | None = None,
) -> dict[str, Any]:
    """Return the Chat Echo view: tabs for the channels, the other chats and the mutes.

    Each echo state is a link that runs ``channels`` or ``nonchannels`` to flip it, and each mute
    has an ``unmute`` link. ``cmd`` gives the full command of a command name.
    """
    add_mute = builder.spans(
        "Add mute",
        link=builder.link(cmd("mute"), [], _mute_prompt(builder)),
        tooltip="Click to mute a player; leave the minutes blank to mute until removed",
    )
    add_line = {"spans": add_mute}
    if mutes:
        lines = []
        for number, (name, duration) in enumerate(mutes, start=1):
            spans = builder.spans(f"{number:3d}) {name} ({duration})  ")
            spans += builder.spans(
                "unmute",
                link=builder.link(cmd("unmute"), [name]),
                tooltip=f"Click to stop muting {name}",
            )
            lines.append({"spans": spans})
        lines.append(add_line)
        mute_node: dict[str, Any] = {"type": "text", "lines": lines}
    else:
        mute_node = builder.text("You are not currently muting anyone.")
        mute_node["lines"].append(add_line)
    tabs = builder.tabs(
        builder.tab(TAB_CHANNELS, "Channels", _echo_rows(builder, channels, None, cmd("channels"))),
        builder.tab(
            TAB_NONCHANNELS,
            "Non-channels",
            _echo_rows(builder, nonchannels, NONCHANNEL_LABELS, cmd("nonchannels")),
        ),
        builder.tab(
            TAB_MUTES,
            f"Mutes ({len(mutes)})",
            mute_node,
            builder.text("", MUTE_FOOTER),
        ),
        selected=selected,
    )
    menu = [
        builder.menu_item("Echo All", cmd("echo"), "on"),
        builder.menu_item("Echo None", cmd("echo"), "off"),
        builder.menu_item("Add player to Mute List", cmd("mute"), [], prompt=_mute_prompt(builder)),
        builder.menu_item("Clear mute list", cmd("mute_clear")),
    ]
    return builder.view(tabs, menu=menu)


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
