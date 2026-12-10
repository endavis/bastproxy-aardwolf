"""Constants, regexes and helpers of the daily plugin. No bastproxy imports."""

import re
import time
from collections.abc import Mapping, Sequence
from typing import Any, NamedTuple

# the suffixes of the events this plugin raises; the plugin builds the full names from its plugin id
SUFFIX_AVAILABLE = "available"
SUFFIX_RECEIVED = "received"

EVENTS: dict[str, dict[str, Any]] = {
    SUFFIX_AVAILABLE: {
        "description": ["raised when the daily blessing can be received"],
        "arg_descriptions": {},
    },
    SUFFIX_RECEIVED: {
        "description": [
            "raised when the character receives the daily blessing, with what it gave",
        ],
        "arg_descriptions": {
            "time": "the time the blessing was received, as epoch seconds",
            "rows": (
                "the timed blessings, a list of dicts with kind, text, count (an int or None) "
                "and left (the seconds of time left)"
            ),
            "rewards": (
                "the one-time rewards, a list of dicts with kind, text and amount (an int or None)"
            ),
        },
    },
}

# the built-in trigger that sees every line, and the disconnect event, listened to by name
ALL_LINES_ID = "t_plugins.core.triggers_all"
EVENT_DISCONNECT = "ev_libs.net.mud_muddisconnect"

WAIT_REGEX = r"^You can receive a new daily blessing in (?P<wait>.+)\.$"
READY_REGEX = r"^You are ready to receive a new daily blessing\.$"
TOOK_REGEX = r"^You bow your head to Ayla and receive your daily blessing\.$"
TABLE_REGEX = r"^You have the following daily blessings active:$"
# a remaining line; the NOEXP form leads with "Daily bonus exp not used." and does not lower it
LEFT_REGEX = (
    r"^(?:Daily bonus exp not used\. )?You have (?P<count>\d+|no) "
    r"(?:daily blessing )?bonus (?P<what>experience kill|gold kill|quest)s? remaining\.$"
)
LEVEL_USED_REGEX = r"^You have used your daily blessing free level\.$"

TRIGGER_WAIT = "dailywait"
TRIGGER_READY = "dailynow"
TRIGGER_TOOK = "tookdaily"
TRIGGER_TABLE = "dailytable"
TRIGGER_LEFT = "dailyleft"
TRIGGER_LEVEL_USED = "dailylevelused"

DAILY_CMD = "daily"
ACTIVE_STATE = 3
# the wait after receiving a blessing, verified against the mud: a blessing taken at
# 2026-11-23 13:06:26 UTC was followed on 2026-11-24 at 11:09:39 by "You can receive a new daily
# blessing in 56 minutes and 47 seconds", which puts the next one at 12:06:26, 23 hours later
BLESSING_WAIT = 23 * 60 * 60
# a table read is a receive only when it starts this many seconds after the took line
RECEIVE_WINDOW = 5
# the most lines a table read takes before it gives up
MAX_TABLE_LINES = 50
TIME_FORMAT = "%a, %d %b %Y %H:%M:%S"
# the name of the setting that defaults to TIME_FORMAT
SETTING_TIME_FORMAT = "timeformat"
TIMER_NAME = "dailyblessing"

_UNIT_SECONDS = {"hour": 3600, "minute": 60, "second": 1}
_PART = re.compile(r"(?P<count>\d+) (?P<unit>hour|minute|second)s?")
_SEPARATOR = re.compile(r",\s*|\s+and\s+")


class TriggerSpec(NamedTuple):
    """A trigger the plugin adds: its name and regex."""

    name: str
    regex: str


TRIGGERS: tuple[TriggerSpec, ...] = (
    TriggerSpec(TRIGGER_WAIT, WAIT_REGEX),
    TriggerSpec(TRIGGER_READY, READY_REGEX),
    TriggerSpec(TRIGGER_TOOK, TOOK_REGEX),
    TriggerSpec(TRIGGER_TABLE, TABLE_REGEX),
    TriggerSpec(TRIGGER_LEFT, LEFT_REGEX),
    TriggerSpec(TRIGGER_LEVEL_USED, LEVEL_USED_REGEX),
)

KIND_EXPKILLS = "expkills"
KIND_QUESTS = "quests"
KIND_GOLDKILLS = "goldkills"
KIND_LEVELTRAINS = "leveltrains"
KIND_INSTANTLEVEL = "instantlevel"
KIND_CPTRIVIA = "cptrivia"
KIND_UNKNOWN = "unknown"

KIND_LABELS: dict[str, str] = {
    KIND_EXPKILLS: "Double experience kills",
    KIND_QUESTS: "Double quest point quests",
    KIND_GOLDKILLS: "Bonus gold kills",
    KIND_LEVELTRAINS: "Bonus train levels or powerups",
    KIND_INSTANTLEVEL: "Instant levels or powerups",
    KIND_CPTRIVIA: "Campaign trivia point",
}

# the kind each "remaining" line counts
_LEFT_KINDS = {
    "experience kill": KIND_EXPKILLS,
    "gold kill": KIND_GOLDKILLS,
    "quest": KIND_QUESTS,
}

# a row of the table: its text, then the time left as H:MM:SS
_ROW = re.compile(r"^(?P<text>.*\S)\s+(?P<left>\d+:\d{2}:\d{2})\s*$")
_LEFT = re.compile(r"^(?P<h>\d+):(?P<m>\d{2}):(?P<s>\d{2})$")
# each known row text, with its count when it has one (an uncounted form counts as one)
_ROW_KINDS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        KIND_EXPKILLS,
        re.compile(r"^Next (?:(?P<n>\d+) mobs|mob) killed will reward double experience$"),
    ),
    (
        KIND_QUESTS,
        re.compile(r"^Next (?:(?P<n>\d+) quests|quest) completed will reward double quest points$"),
    ),
    (
        KIND_GOLDKILLS,
        re.compile(r"^Next (?:(?P<n>\d+) mobs|mob) killed will reward bonus gold$"),
    ),
    (
        KIND_LEVELTRAINS,
        re.compile(
            r"^Next (?:(?P<n>\d+) regular levels or powerups|regular level or powerup) "
            r"will add bonus trains$"
        ),
    ),
    (
        KIND_INSTANTLEVEL,
        re.compile(
            r"^(?:(?P<n>\d+) instant levels? or powerups?|Instant level or powerup)\. "
            r"Type 'level up' to use\.$"
        ),
    ),
    (
        KIND_CPTRIVIA,
        re.compile(r"^Next campaign requested will include a trivia point reward$"),
    ),
)
_COUNTED_KINDS = frozenset(
    {KIND_EXPKILLS, KIND_QUESTS, KIND_GOLDKILLS, KIND_LEVELTRAINS, KIND_INSTANTLEVEL}
)

_REWARD = re.compile(r"^Ayla blesses you with (?P<what>.+?)[.!]$")
_REWARD_KINDS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("gold", re.compile(r"^(?P<n>\d[\d,]*) additional gold$")),
    ("trains", re.compile(r"^(?P<n>\d+|a) bonus training sessions?$")),
    ("instinct", re.compile(r"^a free point of instinct in (?P<skill>.+)$")),
    ("trivia", re.compile(r"^a trivia point$")),
    ("lottery", re.compile(r"^(?P<n>\d+|a) free Aardwolf lottery tickets?$")),
)

_HEADER = re.compile(r"^Blessing\s+Time Left$")
_DASHES = re.compile(r"^-+(?:\s+-+)*$")


class BlessingRow(NamedTuple):
    """A timed blessing of the table: its kind, text, count (or None) and seconds left.

    The count is ``number`` here because a tuple has a ``count`` method; the event dict calls it
    ``count``.
    """

    kind: str
    text: str
    number: int | None
    left: int

    def as_dict(self) -> dict[str, Any]:
        """Return the row as the dict of the received event."""
        return {"kind": self.kind, "text": self.text, "count": self.number, "left": self.left}


class BlessingReward(NamedTuple):
    """A one-time reward: its kind, text and amount (or None)."""

    kind: str
    text: str
    amount: int | None

    def as_dict(self) -> dict[str, Any]:
        """Return the reward as the dict of the received event."""
        return {"kind": self.kind, "text": self.text, "amount": self.amount}


def parse_wait(text: object) -> int | None:
    """Return the seconds in a wait such as ``1 hour, 5 minutes and 7 seconds``.

    Any of hours, minutes and seconds may be missing, each is used once, and a bad
    text (or a non-str) gives None.
    """
    if not isinstance(text, str):
        return None
    seen: set[str] = set()
    total = 0
    for part in _SEPARATOR.split(text.strip()):
        found = _PART.fullmatch(part)
        if not found or found["unit"] in seen:
            return None
        seen.add(found["unit"])
        total += int(found["count"]) * _UNIT_SECONDS[found["unit"]]
    return total


def is_active_state(state: object) -> bool:
    """Return True when the GMCP character state is the active one (not a bool)."""
    return not isinstance(state, bool) and state == ACTIVE_STATE


def next_message(next_time: float | None, available: bool, time_format: str = TIME_FORMAT) -> str:
    """Return the line the ``next`` command shows, with the time in ``time_format``."""
    if available:
        return "Your daily blessing is ready"
    if next_time is None:
        return "Please type daily to update plugin"
    return "Your next daily is at: " + time.strftime(time_format, time.localtime(next_time))


def parse_left(text: object) -> int | None:
    """Return the seconds in a time left such as ``18:00:00``, or None for a bad text."""
    if not isinstance(text, str):
        return None
    found = _LEFT.fullmatch(text.strip())
    if not found:
        return None
    return int(found["h"]) * 3600 + int(found["m"]) * 60 + int(found["s"])


def parse_row(text: str) -> BlessingRow | None:
    """Return the row a table line holds, or None when it does not end in a time left.

    A row whose description is not known is kept whole as the ``unknown`` kind.
    """
    found = _ROW.match(text)
    left = parse_left(found["left"]) if found else None
    if not found or left is None:
        return None
    description = found["text"]
    for kind, pattern in _ROW_KINDS:
        match = pattern.match(description)
        if match:
            count = None
            if kind in _COUNTED_KINDS:
                count = int(match["n"]) if match["n"] else 1
            return BlessingRow(kind, description, count, left)
    return BlessingRow(KIND_UNKNOWN, description, None, left)


def _number(text: str) -> int:
    """Return the number in a reward amount, which may have thousands separators or be ``a``."""
    return 1 if text == "a" else int(text.replace(",", ""))


def parse_reward(text: str) -> BlessingReward | None:
    """Return the one-time reward an ``Ayla blesses you with`` line holds, or None."""
    found = _REWARD.match(text.strip())
    if not found:
        return None
    what = found["what"]
    for kind, pattern in _REWARD_KINDS:
        match = pattern.match(what)
        if not match:
            continue
        if kind == "instinct":
            return BlessingReward(kind, match["skill"], 1)
        if kind == "trivia":
            return BlessingReward(kind, what, 1)
        return BlessingReward(kind, what, _number(match["n"]))
    return BlessingReward("other", what, None)


def remaining_from_groups(count: str, what: str) -> tuple[str, int] | None:
    """Return the kind and count of a "remaining" line from its ``count`` and ``what`` groups."""
    kind = _LEFT_KINDS.get(what)
    if kind is None or not (count == "no" or count.isdigit()):
        return None
    return kind, 0 if count == "no" else int(count)


def remaining_update(text: str) -> tuple[str, int] | None:
    """Return the kind and the count a "remaining" line reports, or None for another line."""
    found = re.match(LEFT_REGEX, text)
    if not found:
        return None
    return remaining_from_groups(found["count"], found["what"])


class BlessingReader:
    """Read the blessing table and the rewards that follow it, one line at a time.

    ``start`` begins a read, which the trigger on the table's first line does. The header line,
    the column header, the dashed line and an Aardwolf ``{`` tag line are skipped, each row and
    reward is kept, and anything else ends the read: a prompt, a blank line once the table has
    started, any other line, or more than ``MAX_TABLE_LINES`` lines.
    """

    def __init__(self) -> None:
        """Start with no read."""
        self.rows: list[BlessingRow] = []
        self.rewards: list[BlessingReward] = []
        self.received = False
        self.active = False
        self._seen = False
        self._lines = 0

    def start(self, received: bool = False) -> None:
        """Begin a read; ``received`` is True when it follows the receive line."""
        self.rows = []
        self.rewards = []
        self.received = received
        self.active = True
        self._seen = False
        self._lines = 0

    def feed(self, text: str, is_prompt: bool = False) -> bool:
        """Take a line; return True when it ended the read."""
        if not self.active:
            return False
        self._lines += 1
        if self._lines > MAX_TABLE_LINES or is_prompt:
            return self._end()
        stripped = text.strip()
        if not stripped:
            return self._end() if self._seen else False
        if stripped.startswith("{") or re.match(TABLE_REGEX, stripped) or _HEADER.match(stripped):
            return False
        if _DASHES.match(stripped):
            self._seen = True
            return False
        row = parse_row(text)
        if row:
            self._seen = True
            self.rows.append(row)
            return False
        reward = parse_reward(stripped)
        if reward:
            self._seen = True
            self.rewards.append(reward)
            return False
        return self._end()

    def _end(self) -> bool:
        """Finish the read."""
        self.active = False
        return True


def _clock(seconds: float) -> str:
    """Return seconds as H:MM:SS, never below zero."""
    whole = max(int(seconds), 0)
    return f"{whole // 3600}:{whole % 3600 // 60:02d}:{whole % 60:02d}"


def reward_text(kind: str, text: str, amount: int | None) -> str:
    """Return the words that say what a one-time reward gave."""
    if kind == "gold" and amount is not None:
        return f"{amount:,} gold"
    if kind == "trains" and amount is not None:
        return f"{amount} bonus training session{'s' if amount != 1 else ''}"
    if kind == "instinct":
        return f"a free point of instinct in {text}"
    if kind == "lottery" and amount is not None:
        return f"{amount} free lottery ticket{'s' if amount != 1 else ''}"
    return text


def active_lines(
    active: Sequence[Mapping[str, Any]], last_rewards: Sequence[Mapping[str, Any]], now: float
) -> list[str]:
    """Return the lines the ``blessings`` command shows.

    Each active row is a mapping with ``kind``, ``text``, ``count`` and ``expires`` (epoch
    seconds); the last rewards are mappings with ``kind``, ``text`` and ``amount``.
    """
    if not active:
        lines = ["No daily blessing is active"]
    else:
        lines = ["Active daily blessings:"]
        for row in active:
            label = KIND_LABELS.get(str(row.get("kind")), str(row.get("text", "")))
            count = row.get("count")
            shown = f"{label}: {count}" if count is not None else label
            lines.append(f"  {shown} ({_clock(float(row.get('expires', now)) - now)} left)")
    if last_rewards:
        lines.append("The last blessing also gave:")
        lines.extend(
            "  " + reward_text(str(r.get("kind")), str(r.get("text", "")), r.get("amount"))
            for r in last_rewards
        )
    return lines
