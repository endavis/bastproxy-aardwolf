"""Pure helpers for the chatwin plugin: the tabs, the chat text, the log and the view."""

import hashlib
import json
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, NamedTuple, Protocol

# the GMCP event of a chat message; copied, because a plugin never imports another
EVENT_GMCP_COMM = "ev_libs.net.mud_gmcp_comm.channel"
GMCP_MODULES = ["Comm 1"]

WEB_PROVIDER_ADD = "plugins.core.web:web.provider.add"
WEB_PROVIDER_CHANGED = "plugins.core.web:web.provider.changed.raise"
PROVIDER_CHAT = "chat"
CHAT_HINTS: dict[str, Any] = {
    "title": "Communication Log",
    "open_on_change": True,
    "empty": "No chats yet",
}

# the API of the chatecho plugin, which chatwin depends on; it never imports it
API_EXISTS = "libs.api:api.exists"
API_ENABLE_HIDING = "plugins.aardwolf.chatecho:enable.hiding"
API_CHECK_MUTED = "plugins.aardwolf.chatecho:check.if.muted"
ECHO_COMMAND_PREFIX = "#bp.aardwolf.chatecho."

API_SPANS = "plugins.core.colors:colorcode.to.spans"
API_STRIP = "plugins.core.colors:colorcode.strip"
API_TOKENS = "plugins.core.colors:colorcode.to.tokens"

# the 51 channels of the original, in its order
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
    "debate",
    "dtell",
    "epics",
    "ftalk",
    "gametalk",
    "gclan",
    "gossip",
    "grapevine",
    "gratz",
    "group",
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
    "sports",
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
INIT_NONCHANNEL_KEYS = (
    "info",
    "raidinfo",
    "claninfo",
    "clan_donations",
    "global_quest",
    "warfare",
    "remort_auction",
    "remote_socials",
)
NONCHANNEL_LABELS: dict[str, str] = {
    "warfare": "WARFARE:",
    "info": "INFO:",
    "raidinfo": "RAIDINFO:",
    "claninfo": "CLANINFO:",
    "global_quest": "Global Quest:",
    "remort_auction": "Remort Auction:",
    "clan_donations": "Clan Donations",
    "remote_socials": "Remote Socials",
}

# the trigger of each non-channel chat: its name is the key a message is stored under
TRIGGER_REMOTE_SOCIALS = "remote_socials"
NONCHANNEL_TRIGGERS = (
    ("remort_auction", r"^Remort Auction:.+$"),
    ("global_quest", r"^Global Quest:.+$"),
    ("info", r"^INFO:.+$"),
    ("raidinfo", r"^RAIDINFO:.+$"),
    ("claninfo", r"^CLANINFO:.+$"),
    ("warfare", r"^(WARFARE|GENOCIDE):.+$"),
    (TRIGGER_REMOTE_SOCIALS, r"^\*\S(?!.*[\]\*] *$).+$"),
)
# lines that look like a remote social and are not one
NOT_RSOCIALS = (
    re.compile(r"^\*Crash\*, the .* smashes open\.$"),
    re.compile(
        r"^\*CRACK\* of a whip\. Giant slabs of unidentified rocks are being hewn from the ?$"
    ),
    re.compile(r"^\*Purchase using 'buy <keywords without spaces>'$"),
)
DONATION_RE = re.compile(r"^CLAN ANNOUNCEMENT: [A-Za-z]+ has donated")
# the colour indexes of the first style of a remote social: normal white, dark cyan, bright magenta
WHITE_FG = (None, 7)
DARK_CYAN_FG = 6
BRIGHT_MAGENTA_FG = 13


class DateFormat(NamedTuple):
    """A timestamp format: the strftime pattern, an example of it and the note of choosing it."""

    format: str
    example: str
    note: str


def _enabled(example: str) -> str:
    return f"Timestamps in communication window ENABLED using format like '{example}'."


# in the order of the original's menu
DATE_FORMATS = (
    DateFormat("", "", "Timestamps in communication window DISABLED."),
    DateFormat("[%Y-%m-%d %H:%M:%S] ", "2023-08-30 13:20:12", _enabled("2023-08-30 13:20:12")),
    DateFormat(
        "[%Y-%m-%d %I:%M:%S %p] ", "2023-08-30 01:20:12 PM", _enabled("2023-08-30 01:20:12 PM")
    ),
    DateFormat("[%d %b %H:%M:%S] ", "30 Aug 13:29:49", _enabled("30 Aug 13:29:49")),
    DateFormat("[%d %b %I:%M:%S %p] ", "30 Aug 01:20:12 PM", _enabled("30 Aug 01:20:12 PM")),
    DateFormat("[%H:%M:%S] ", "13:29:08", _enabled("13:29:08")),
    DateFormat("[%I:%M:%S %p] ", "01:22:06 PM", _enabled("01:22:06 PM")),
)
DEFAULT_DATE_FORMAT = "[%d %b %H:%M:%S] "

MAX_LINES = 1000
LOG_NAME = "ChatLog.txt"
NOT_FOUND = "CommLog Error 404: Tab not found."
# the window may not be larger than the web plugin allows; keep room for what it adds
MAX_VIEW_BYTES = 262_144
VIEW_MARGIN = 16_384
MAX_MENU_ITEMS = 32
MAX_MENU_LABEL = 64
# a capture item that would take more than this of a view is display-only, so the scrollback
# always has room
CAPTURE_ITEM_BUDGET = MAX_VIEW_BYTES // 3
# the core's limits of a prompt: text of a field, choices of a dropdown
MAX_PROMPT_TEXT = 128
MAX_PROMPT_CHOICES = 64
# a multi-select list holds more: the core allows 256 choices
MAX_CAPTURE_CHOICES = 256
MAX_TAB_NAME = 128
BYTES_PER_MB = 1048576

SETTING_DATE_FORMAT = "date_format"
SETTING_LOG = "log_to_file"
SETTING_LOG_COLOURS = "log_colour_codes"
SETTING_LOG_TIMESTAMPS = "log_timestamps"
SETTING_LOG_SIZE = "log_file_size"
SETTING_SAVED_LINES = "saved_lines"
DEFAULT_SAVED_LINES = MAX_LINES
SCROLLBACK_NAME = "scrollback.txt"
SCROLLBACK_VERSION = 1
STORE_SCROLLBACK = "tabs"

_CODE_COLOUR_LETTERS = "krgybmcwDRGYBMCW"
_CONTROLS_RE = re.compile(r"[\x00-\x1f\x7f]")
_XTERM_RE = re.compile(r"@([xz])\d{1,3}")


@dataclass
class Tab:
    """One tab: what it captures, its scrollback and its unread count."""

    id: str
    name: str | None = None
    channels: dict[str, bool] = field(default_factory=dict)
    nonchannels: dict[str, bool] = field(default_factory=dict)
    lines: list[str] = field(default_factory=list)
    unread: int = 0


def new_tab(next_id: int) -> Tab:
    """Return an empty tab with the stable id ``t<next_id>``."""
    return Tab(id=f"t{next_id}")


def next_tab_number(tabs: Sequence[Tab], stored: object) -> int:
    """Return the number for the next tab id: past the stored counter and every id in use."""
    number = stored if isinstance(stored, int) and not isinstance(stored, bool) else 1
    for tab in tabs:
        match = re.fullmatch(r"t(\d+)", tab.id)
        if match:
            number = max(number, int(match.group(1)) + 1)
    return max(number, 1)


def to_store(tabs: Sequence[Tab]) -> list[dict[str, Any]]:
    """Return the tabs as plain data to persist; scrollback and unread counts are not kept here.

    They go to ``scrollback.txt`` instead; see ``scrollback_to_store``.
    """
    return [
        {
            "id": tab.id,
            "name": tab.name,
            "channels": dict(tab.channels),
            "nonchannels": dict(tab.nonchannels),
        }
        for tab in tabs
    ]


def _flags(data: object) -> dict[str, bool]:
    """Return a stored capture set; anything that is not a mapping of flags is dropped."""
    if not isinstance(data, Mapping):
        return {}
    return {str(key): bool(value) for key, value in data.items()}


def from_store(data: object) -> list[Tab]:
    """Return the tabs of persisted data; an entry that is not a mapping with an id is skipped."""
    tabs: list[Tab] = []
    if not isinstance(data, list):
        return tabs
    seen: set[str] = set()
    for entry in data:
        if not isinstance(entry, Mapping):
            continue
        ident = entry.get("id")
        if not isinstance(ident, str) or not re.fullmatch(r"[a-z0-9_-]+", ident) or ident in seen:
            continue
        seen.add(ident)
        name = entry.get("name")
        tabs.append(
            Tab(
                id=ident,
                name=name if isinstance(name, str) and name else None,
                channels=_flags(entry.get("channels")),
                nonchannels=_flags(entry.get("nonchannels")),
            )
        )
    return tabs


def scrollback_to_store(tabs: Sequence[Tab], keep: int) -> list[dict[str, Any]]:
    """Return the unread count and the newest ``keep`` lines of each tab as plain data."""
    return [
        {
            "id": tab.id,
            "unread": tab.unread,
            "lines": tab.lines[-keep:] if keep > 0 else [],
        }
        for tab in tabs
    ]


def scrollback_from_store(tabs: Sequence[Tab], data: object) -> None:
    """Fill the lines and unread counts of the tabs from saved data, in place.

    Anything malformed is ignored: a non-list, an entry that is not a mapping, an id that is
    missing, not a str, unknown or repeated, lines that are not a list and items that are not
    strings. Control characters are removed and at most ``MAX_LINES`` lines are kept.
    """
    if not isinstance(data, list):
        return
    by_id = {tab.id: tab for tab in tabs}
    seen: set[str] = set()
    for entry in data:
        if not isinstance(entry, Mapping):
            continue
        ident = entry.get("id")
        if not isinstance(ident, str) or ident not in by_id or ident in seen:
            continue
        seen.add(ident)
        lines = entry.get("lines")
        if not isinstance(lines, list):
            continue
        tab = by_id[ident]
        tab.lines = [remove_controls(line) for line in lines if isinstance(line, str)][-MAX_LINES:]
        unread = entry.get("unread")
        tab.unread = 0
        if isinstance(unread, int) and not isinstance(unread, bool) and unread >= 0:
            tab.unread = unread


# the captures


def add_new_channel(tabs: Sequence[Tab], chan: str) -> None:
    """Capture a channel in every tab that does not know it yet (addNewChannel)."""
    for tab in tabs:
        tab.channels.setdefault(chan, True)


def add_default_nonchannels(tabs: Sequence[Tab]) -> None:
    """Give every tab the non-channel keys it lacks, captured (addDefaultNonChannels)."""
    for tab in tabs:
        for key in INIT_NONCHANNEL_KEYS:
            tab.nonchannels.setdefault(key, True)


def add_default_channels(tabs: Sequence[Tab]) -> None:
    """Give every tab the default channels and non-channels it lacks (addDefaultChannels)."""
    for key in INIT_CHANNEL_KEYS:
        add_new_channel(tabs, key)
    add_default_nonchannels(tabs)


def captured_channels(tabs: Sequence[Tab]) -> set[str]:
    """Return the channels some tab captures (reduce_diverse_channels)."""
    return {chan for tab in tabs for chan, flag in tab.channels.items() if flag}


def nonchannel_captured(tabs: Sequence[Tab], key: str) -> bool:
    """Return True when some tab captures a non-channel key (check_nonchannel_trigger)."""
    return any(tab.nonchannels.get(key, False) for tab in tabs)


def find_tab(tabs: Sequence[Tab], name_or_number: str | int) -> int | None:
    """Return the index of a tab by name (any case) first, then by its 1-based number."""
    wanted = str(name_or_number)
    for index, tab in enumerate(tabs):
        if tab.name and tab.name.upper() == wanted.upper():
            return index
    for index in range(len(tabs)):
        if str(index + 1) == wanted:
            return index
    return None


def find_command_tab(tabs: Sequence[Tab], wanted: str) -> int | None:
    """Return the index of the tab a command names: its id first, then name, then number."""
    for index, tab in enumerate(tabs):
        if tab.id == wanted:
            return index
    return find_tab(tabs, wanted)


def pick_selected(tabs: Sequence[Tab], value: object) -> str:
    """Return ``value`` when it is the id of a tab, else the id of the first tab."""
    if isinstance(value, str) and any(tab.id == value for tab in tabs):
        return value
    return tabs[0].id


def neighbour_index(length: int, index: int) -> int:
    """Return the index to show after removing the tab at ``index``, of ``length`` tabs left.

    It is the tab that took the place of the removed one, else the new last tab.
    """
    return index if index < length else length - 1


def name_tab(tab: Tab, name: str) -> None:
    """Name a tab; the name is trimmed and an empty one clears it."""
    tab.name = name.strip() or None


def tab_label(tab: Tab, number: int) -> str:
    """Return the label of a tab: its name or number, and the unread count when there is one."""
    base = tab.name or str(number)
    return f"{base} ({tab.unread})" if tab.unread > 0 else base


def prompt_text(text: str) -> str:
    """Return a text fit for a prompt: control characters (line breaks too) as spaces, cut."""
    return _CONTROLS_RE.sub(" ", text)[:MAX_PROMPT_TEXT]


# the text of a message


def _carry_code(raw: str, fg: str, bg: str) -> tuple[str, str]:
    """Return the foreground and background codes in force after a colour code."""
    xterm = _XTERM_RE.fullmatch(raw)
    if xterm:
        return (raw, bg) if xterm.group(1) == "x" else (fg, raw)
    if len(raw) == 2 and raw[1] in _CODE_COLOUR_LETTERS:
        # @w is the general reset: it clears the background too
        return raw, "" if raw == "@w" else bg
    return fg, bg


def split_message(text: str, tokens: Callable[[str], list[tuple[str, str]]]) -> list[str]:
    """Split a colour-coded message at its newlines.

    Core spans reset the colour on every line, where the original's styles carry across, so
    each line after the first starts with the colour codes in force at the end of the one before.
    ``tokens`` gives the ``(raw, visible)`` pairs of a text, as ``colorcode.to.tokens`` does.
    """
    lines: list[str] = []
    current = ""
    fg = bg = ""
    for raw, visible in tokens(text):
        if visible and "\n" in raw and raw == visible:
            first, *rest = raw.split("\n")
            current += first
            for part in rest:
                lines.append(current)
                current = bg + fg + part
            continue
        if not visible and raw.startswith("@"):
            fg, bg = _carry_code(raw, fg, bg)
        current += raw
    lines.append(current)
    return lines


def remove_controls(line: str) -> str:
    """Remove the control characters of a line."""
    return _CONTROLS_RE.sub("", line)


def stamp(lines: list[str], timestamp: str) -> list[str]:
    """Return the lines with the timestamp, in normal white, before the first; none when empty."""
    if not timestamp or not lines:
        return list(lines)
    return ["@w" + timestamp + lines[0], *lines[1:]]


def log_text(
    lines: Sequence[str],
    timestamp: str,
    colours: bool,
    timestamps: bool,
    strip: Callable[[str], str],
) -> str:
    """Return the text of a message for the log file, before it is stamped.

    The ``@w`` before a timestamp stays in a log with the colour codes stripped, as the original
    writes it.
    """
    text = "\n".join(lines)
    if not colours:
        text = strip(text)
    if timestamps:
        text = "@w" + timestamp + text
    return text


def should_split(size: int, mb: float) -> bool:
    """Return True when a log file of ``size`` bytes has reached the split size in MB."""
    return mb > 0 and size / BYTES_PER_MB >= mb


def split_name(epoch: int, counter: int = 0) -> str:
    """Return the name a full log file is renamed to.

    The first choice is ``<epoch>-ChatLog.txt``; a ``counter`` above 0 gives
    ``<epoch>-<counter>-ChatLog.txt``, for an epoch that was already used.
    """
    if counter > 0:
        return f"{epoch}-{counter}-{LOG_NAME}"
    return f"{epoch}-{LOG_NAME}"


# what a line is


def is_donation(stripped: str) -> bool:
    """Return True for a clan donation announcement; ``stripped`` has no colour codes."""
    return DONATION_RE.match(stripped) is not None


def is_remote_social(spans: Sequence[Mapping[str, Any]], stripped: str) -> bool:
    """Return True when a line is a remote social.

    Its text is one style in normal white, or its first style is dark cyan or bright magenta,
    and no known false match fits. ``spans`` are those of ``colorcode.to.spans``.
    """
    if not spans:
        return False
    first = spans[0]["fg"]
    colour_ok = (len(spans) == 1 and first in WHITE_FG) or first in (
        DARK_CYAN_FG,
        BRIGHT_MAGENTA_FG,
    )
    if not colour_ok:
        return False
    return not any(pattern.match(stripped) for pattern in NOT_RSOCIALS)


# the scrollback and the view


def add_lines(tab: Tab, lines: Sequence[str]) -> None:
    """Add a message to a tab: keep the newest lines and count it as unread."""
    tab.lines.extend(lines)
    if len(tab.lines) > MAX_LINES:
        del tab.lines[: len(tab.lines) - MAX_LINES]
    tab.unread += 1


class _ViewBuilder(Protocol):
    """The part of the core ViewBuilder the chat view uses."""

    def text(self, *lines: str) -> dict[str, Any]:
        """A text node; each argument is one line."""
        ...

    def tab(self, _ident: str, _label: str, /, *body: Mapping[str, Any]) -> dict[str, Any]:
        """One tab of a tabs node."""
        ...

    def tabs(self, *tabs: Mapping[str, Any], selected: str | None = None) -> dict[str, Any]:
        """A tabs node."""
        ...

    def prompt_field(
        self,
        name: str,
        label: str,
        *,
        placeholder: str | None = None,
        default: str | Sequence[str] | None = None,
        required: bool = True,
        choices: Sequence[
            tuple[str, str]
            | tuple[str, str, str | Sequence[str]]
            | tuple[str, str, str | Sequence[str] | None, Sequence[str]]
        ]
        | None = None,
        default_selected_tab: bool = False,
        default_from: str | None = None,
        multiple: bool = False,
    ) -> dict[str, Any]:
        """A field of a prompt."""
        ...

    def menu_item(
        self,
        label: str,
        command: str | None = None,
        args: str | Sequence[str] | None = None,
        checked: bool | None = None,
        *,
        items: Sequence[Mapping[str, Any]] | None = None,
        prompt: Sequence[Mapping[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """A window menu item, or a submenu with ``items``."""
        ...

    def view(
        self,
        *body: Mapping[str, Any],
        menu: Sequence[Mapping[str, Any]] | None = None,
        follow_end: bool = False,
    ) -> dict[str, Any]:
        """The root of a view."""
        ...


def build_view(
    builder: _ViewBuilder,
    tabs: Sequence[Tab],
    menu: Sequence[Mapping[str, Any]],
    selected: str | None = None,
) -> dict[str, Any]:
    """Return the view: a tabs node, even for one tab, and the window menu.

    ``selected`` is the id of the tab a client should show; a client applies it when it changes.

    The view asks a client to keep the bottom of a tab in view as messages arrive.
    """
    nodes = [
        builder.tab(tab.id, tab_label(tab, number), builder.text(*tab.lines))
        for number, tab in enumerate(tabs, start=1)
    ]
    return builder.view(builder.tabs(*nodes, selected=selected), menu=menu, follow_end=True)


def view_size(view: Mapping[str, Any]) -> int:
    """Return the size of a view as the core measures it."""
    return len(json.dumps(view, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))


def trim_to_fit(tabs: Sequence[Tab], build: Callable[[], dict[str, Any]]) -> dict[str, Any]:
    """Build the view; while it is too large, drop the oldest lines of the largest tab.

    The core refuses a view over its limits with a ``ValueError``; a view within a margin of the
    byte limit also counts as too large, as the web plugin adds to what it sends. Dropped lines
    leave the stored scrollback too. A ``ValueError`` with nothing left to drop is raised.
    """
    while True:
        try:
            view = build()
            if view_size(view) <= MAX_VIEW_BYTES - VIEW_MARGIN:
                return view
            error = ValueError(f"the view is over {MAX_VIEW_BYTES - VIEW_MARGIN} bytes")
        except ValueError as exc:
            error = exc
        largest = max(tabs, key=lambda tab: len(tab.lines))
        if not largest.lines:
            raise error
        del largest.lines[: max(1, len(largest.lines) // 10)]


def log_size_text(size: float) -> str:
    """Return the split size as shown: None, or a number of MB."""
    return "None" if size <= 0 else f"{size:g} MB"


def build_menu(
    builder: _ViewBuilder,
    cmd: Callable[[str], str],
    date_format: str,
    log_on: bool,
    log_colours: bool,
    log_timestamps: bool,
    log_size: float,
    *,
    tab_items: Sequence[Mapping[str, Any]] = (),
) -> list[dict[str, Any]]:
    """Return the window menu: two submenus, the tab items and three actions.

    The Timestamp submenu has the timestamp formats. The Logging to File submenu has the
    Enable/Disable switch, the color and timestamp toggles and the split size. The ``tab_items``
    (``build_tab_menu``), Add new tab, Mark all tabs read and Show settings follow at the top
    level. ``cmd`` gives the full command of a plugin command name. The items stay within the
    core's 32 items (nested items count) and 64 characters.
    """
    stamps = [
        builder.menu_item(
            "Timestamp: " + (fmt.example or "none"),
            cmd("timestamp"),
            str(index),
            checked=fmt.format == date_format,
        )
        for index, fmt in enumerate(DATE_FORMATS)
    ]
    logging = [
        builder.menu_item("Disable" if log_on else "Enable", cmd("log"), "off" if log_on else "on"),
    ]
    for label, name, flag in (
        ("Log with Color Codes", "log_colours", log_colours),
        ("Log with Timestamps", "log_timestamps", log_timestamps),
    ):
        logging.append(builder.menu_item(label, cmd(name), "off" if flag else "on", checked=flag))
    logging.append(builder.menu_item(f"Log split size: {log_size_text(log_size)}"))
    return [
        builder.menu_item("Timestamp", items=stamps),
        builder.menu_item("Logging to File", items=logging),
        *(dict(item) for item in tab_items),
        builder.menu_item(
            "Add new tab",
            cmd("tab_add"),
            [],
            prompt=[builder.prompt_field("name", "Name", required=False)],
        ),
        builder.menu_item("Mark all tabs read", cmd("tab_read")),
        builder.menu_item("Show settings", cmd("show")),
    ]


def tab_choices(
    tabs: Sequence[Tab], fill: bool = False
) -> list[tuple[str, str] | tuple[str, str, str]]:
    """Return the dropdown choices of the tabs: the id, the name or number, and the fill.

    At most ``MAX_PROMPT_CHOICES`` tabs are offered. The fill, when asked for, is the label, which
    a later field of the prompt can start on.
    """
    choices: list[tuple[str, str] | tuple[str, str, str]] = []
    for number, tab in enumerate(tabs[:MAX_PROMPT_CHOICES], start=1):
        label = prompt_text(tab.name or str(number))
        choices.append((tab.id, label, label) if fill else (tab.id, label))
    return choices


def build_tab_menu(
    builder: _ViewBuilder, cmd: Callable[[str], str], tabs: Sequence[Tab]
) -> list[dict[str, Any]]:
    """Return the menu items that name, remove and clear a tab, each asking for the tab.

    The dropdown of each starts on the tab the client shows. Name This Tab has a name field that
    starts on the name of the chosen tab, and may be left blank to clear the name. Remove This Tab
    is display-only while there is one tab.
    """

    def pick(fill: bool = False) -> dict[str, Any]:
        return builder.prompt_field(
            "tab",
            "Tab",
            choices=tab_choices(tabs, fill),
            default_selected_tab=True,
        )

    name_item = builder.menu_item(
        "Name This Tab",
        cmd("tab_name"),
        [],
        prompt=[
            pick(True),
            builder.prompt_field("name", "Name", required=False, default_from="tab"),
        ],
    )
    if len(tabs) < 2:
        remove_item = builder.menu_item("Remove This Tab")
    else:
        remove_item = builder.menu_item("Remove This Tab", cmd("tab_remove"), [], prompt=[pick()])
    clear_item = builder.menu_item("Clear Tab", cmd("tab_clear"), [], prompt=[pick()])
    return [name_item, remove_item, clear_item]


def _valid_key(key: str) -> bool:
    """Return True when a capture key can be a prompt value: one line of 1 to 128 characters."""
    return bool(key) and prompt_text(key) == key


def capture_choices(tabs: Sequence[Tab], nonchannel: bool) -> list[tuple[str, str]]:
    """Return the ``(key, label)`` choices of the capture list: the keys of every tab.

    Channels are sorted by key; non-channels by label, any case, and show their label. A key a
    prompt cannot carry is left out, and at most ``MAX_CAPTURE_CHOICES`` are kept.
    """
    keys = {
        key
        for tab in tabs
        for key in (tab.nonchannels if nonchannel else tab.channels)
        if _valid_key(key)
    }
    if not nonchannel:
        return [(key, key) for key in sorted(keys)][:MAX_CAPTURE_CHOICES]
    labelled = [(key, prompt_text(NONCHANNEL_LABELS.get(key, key)) or key) for key in keys]
    labelled.sort(key=lambda pair: (pair[1].casefold(), pair[0]))
    return labelled[:MAX_CAPTURE_CHOICES]


def choices_digest(values: Sequence[object]) -> str:
    """Return 12 hex characters naming a list, to tell a stale dialog from a fresh one."""
    return hashlib.sha256(json.dumps(list(values)).encode("utf-8")).hexdigest()[:12]


def capture_tab_options(
    tabs: Sequence[Tab], values: Sequence[str], nonchannel: bool
) -> dict[str, list[str]]:
    """Return, for each tab the dropdown offers, the listed keys the tab has, in list order."""
    options: dict[str, list[str]] = {}
    for tab in tabs[:MAX_PROMPT_CHOICES]:
        captures = tab.nonchannels if nonchannel else tab.channels
        options[tab.id] = [value for value in values if value in captures]
    return options


def capture_digest(values: Sequence[str], options: Mapping[str, Sequence[str]]) -> str:
    """Return the digest of a dialog: its list of keys and the keys each tab shows."""
    return choices_digest([list(values), [[ident, list(keys)] for ident, keys in options.items()]])


def capture_tab_choices(
    tabs: Sequence[Tab], values: Sequence[str], nonchannel: bool
) -> list[tuple[str, str, Sequence[str], Sequence[str]]]:
    """Return the dropdown choices of the tabs.

    Each has the keys the tab captures as its fill (what is ticked) and the keys the tab has as its
    ``options`` (what the list shows), so a tick can never add a key the tab lacks.
    """
    options = capture_tab_options(tabs, values, nonchannel)
    choices: list[tuple[str, str, Sequence[str], Sequence[str]]] = []
    for number, tab in enumerate(tabs[:MAX_PROMPT_CHOICES], start=1):
        captures = tab.nonchannels if nonchannel else tab.channels
        fill = [value for value in options[tab.id] if captures.get(value, False)]
        choices.append((tab.id, prompt_text(tab.name or str(number)), fill, options[tab.id]))
    return choices


def build_capture_menu(
    builder: _ViewBuilder, cmd: Callable[[str], str], tabs: Sequence[Tab]
) -> list[dict[str, Any]]:
    """Return the Tab Capture Settings submenu: dialogs that set the captures of one tab.

    Each dialog has a Tab dropdown and a multi-select list of the channels, or of the non-channel
    chats. The list holds every key some tab has, but each tab choice carries ``options``, the keys
    that tab has, so the dialog shows only the chosen tab's own keys, ticked as it captures them.
    The fixed args are the digest of the dialog, which the plugin maps back to the keys each tab
    showed, and ``--``, so a key that starts with
    ``-`` is not an option. An item with nothing to list is display-only. One that would take more
    than ``CAPTURE_ITEM_BUDGET`` is display-only too, with a line that says why and gives the
    typed command.
    """
    items: list[dict[str, Any]] = []
    for label, name, nonchannel in (
        ("Edit Channel Captures", "tab_set_channels", False),
        ("Edit Non-channel Captures", "tab_set_nonchannels", True),
    ):
        choices = capture_choices(tabs, nonchannel)
        values = [value for value, _ in choices]
        item = [builder.menu_item(label)]
        if choices:
            options = capture_tab_options(tabs, values, nonchannel)
            full = builder.menu_item(
                label,
                cmd(name),
                ["--listed", capture_digest(values, options), "--"],
                prompt=[
                    builder.prompt_field(
                        "tab",
                        "Tab",
                        choices=capture_tab_choices(tabs, values, nonchannel),
                        default_selected_tab=True,
                    ),
                    builder.prompt_field(
                        "keys",
                        "Non-channel chats" if nonchannel else "Channels",
                        required=False,
                        choices=choices,
                        default_from="tab",
                        multiple=True,
                    ),
                ],
            )
            if view_size(full) <= CAPTURE_ITEM_BUDGET:
                item = [full]
            else:
                noun = "chats" if nonchannel else "channels"
                item = [
                    builder.menu_item(f"{label}: too many tabs or {noun}"),
                    builder.menu_item(f"Type {cmd(name)}"),
                ]
        items.extend(item)
    return [builder.menu_item("Tab Capture Settings", items=items)]


def echo_cmd(name: str) -> str:
    """Return the full command of a command of the chatecho plugin."""
    return f"{ECHO_COMMAND_PREFIX}{name}"


def build_echo_menu(builder: _ViewBuilder, cmd: Callable[[str], str]) -> list[dict[str, Any]]:
    """Return the menu items of the chatecho plugin: one item that opens its window.

    ``cmd`` gives the full command of a chatecho command name. "Chat Echo settings" runs ``edit``
    with no tab, which opens the Chat Echo window; the echo and the mutes are changed there.
    """
    return [builder.menu_item("Chat Echo settings", cmd("edit"))]
