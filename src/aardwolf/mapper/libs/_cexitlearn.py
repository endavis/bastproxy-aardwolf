"""Learn custom exits from the commands a client typed. No bastproxy imports.

A client command that is not a known MUD command starts a watch from the room it was sent in.
The next room change inside the window is one sighting (from, command, to). Two sightings with
the same result make a custom exit; the plugin only wires events, settings and the exit store.
"""

import re
from collections.abc import Iterable, MutableMapping
from dataclasses import dataclass
from typing import Any

EVENT_TO_MUD_READ = "ev_to_mud_data_read"
SETTING_CEXIT_LEARN = "cexitlearn"
SETTING_CEXIT_LEARN_WINDOW = "cexitlearnwindow"
SETTING_CEXIT_LEARN_IGNORE = "cexitlearnignore"
SETTING_CEXIT_LEARN_KEEP = "cexitlearnkeep"
# seconds a room change may follow a command and still count as its result
CEXIT_LEARN_WINDOW = 2
CEXIT_LEARN_MIN_WINDOW = 1
CEXIT_LEARN_MAX_WINDOW = 10
# the file in the plugin data directory with the candidates seen once
CEXIT_PENDING_FILE = "cexitpending.txt"
# the file with the exits the learner added, and the file with the commands it gave up on
CEXIT_LEARNED_FILE = "cexitlearned.txt"
CEXIT_UNRELIABLE_FILE = "cexitunreliable.txt"
# the most candidates kept; the oldest go first
MAX_PENDING = 100
CEXIT_PENDING_TEXT_COLUMNS: list[dict[str, str]] = [
    {"name": "uid", "key": "uid"},
    {"name": "command", "key": "command"},
    {"name": "to", "key": "to"},
]
CEXIT_UNRELIABLE_TEXT_COLUMNS: list[dict[str, str]] = [
    {"name": "uid", "key": "uid"},
    {"name": "command", "key": "command"},
    {"name": "to", "key": "to"},
    {"name": "landed", "key": "landed"},
]

# what record_sighting returns
SIGHT_KNOWN = "known"
SIGHT_PENDING = "pending"
SIGHT_CONFIRMED = "confirmed"
SIGHT_CONFLICT = "conflict"
SIGHT_UNRELIABLE = "unreliable"
SIGHT_MISMATCH = "mismatch"

DIRECTIONS = frozenset(
    {
        "n",
        "s",
        "e",
        "w",
        "u",
        "d",
        "ne",
        "nw",
        "se",
        "sw",
        "north",
        "south",
        "east",
        "west",
        "up",
        "down",
        "northeast",
        "northwest",
        "southeast",
        "southwest",
    }
)
# MUD commands that still lead somewhere often enough to learn
LEARN_KEEP: tuple[str, ...] = (
    "enter",
    "sleep",
    "wake",
    "rest",
    "sit",
    "stand",
    "say",
    "give",
    "buy",
    "put",
    "drop",
    "drink",
    "pour",
    "fill",
    "read",
    "listen",
    "ring",
    "pick",
    "fly",
    "land",
)

# The commands of the MUD, in the order its abbreviation matching walks them. It is close to
# alphabetical but not exact (down, look and north lead their letters; cast precedes campaign).
AARD_COMMANDS: tuple[str, ...] = (
    "account",
    "accept",
    "activate",
    "affects",
    "aflags",
    "affected",
    "afk",
    "afkmsg",
    "allspells",
    "alias",
    "align",
    "allowbeep",
    "ansi",
    "appraise",
    "areas",
    "areadeaths",
    "areakills",
    "areaquests",
    "ask",
    "attributes",
    "attack",
    "autolist",
    "auction",
    "autoassist",
    "autoconsume",
    "autodesc",
    "autoeq",
    "autoexit",
    "autogold",
    "autokeep",
    "autoloot",
    "automap",
    "autonosummon",
    "autopk",
    "autorecall",
    "autosac",
    "autosavemsg",
    "autoshare",
    "autoskill",
    "autoswing",
    "autotick",
    "adopt",
    "buy",
    "battlespam",
    "battlecry",
    "beacons",
    "bid",
    "bj",
    "blackjack",
    "blessing",
    "blindmode",
    "boards",
    "bond",
    "bonusloot",
    "bounty",
    "bprompt",
    "brief",
    "bug",
    "bypass",
    "cast",
    "campaign",
    "catchtells",
    "channels",
    "challenge",
    "chat",
    "checklength",
    "checkname",
    "clantalk",
    "clanadmin",
    "clanallies",
    "clandonate",
    "claninfo",
    "clanmotd",
    "clanqpdonate",
    "clantags",
    "clantrans",
    "classchange",
    "clear",
    "clients",
    "clist",
    "close",
    "cls",
    "cmp",
    "consider",
    "color",
    "colorpaths",
    "colorset",
    "colour",
    "commands",
    "combat",
    "compare",
    "compact",
    "compress",
    "config",
    "consent",
    "consume",
    "contents",
    "cooldowns",
    "coordinates",
    "count",
    "cp",
    "down",
    "damage",
    "daily",
    "date",
    "description",
    "deaf",
    "decline",
    "decoy",
    "defend",
    "delete",
    "deposit",
    "destroy",
    "dice",
    "directions",
    "disband",
    "disenchant",
    "domains",
    "donate",
    "double",
    "drink",
    "drankings",
    "drop",
    "dtell",
    "dtrack",
    "duel",
    "east",
    "eat",
    "echo",
    "echocommands",
    "echodeaths",
    "effects",
    "emote",
    "email",
    "empty",
    "enter",
    "enrune",
    "equipment",
    "eqcheck",
    "eqdata",
    "eqsearch",
    "evict",
    "exits",
    "examine",
    "exitlist",
    "exlist",
    "exp",
    "explored",
    "exprate",
    "exptable",
    "eye",
    "fill",
    "faster",
    "fence",
    "fightsim",
    "find",
    "findcorpse",
    "findmob",
    "findowned",
    "finger",
    "flee",
    "flist",
    "fly",
    "follow",
    "followers",
    "followme",
    "forget",
    "forgetskill",
    "forgetspell",
    "forums",
    "freeze",
    "friend",
    "from",
    "get",
    "gamestat",
    "gdonate",
    "give",
    "glance",
    "goals",
    "gold",
    "gquest",
    "group",
    "graffiti",
    "groupgive",
    "groupspam",
    "gtrivia",
    "gulp",
    "gain",
    "help",
    "haste",
    "hardcore",
    "heal",
    "healtype",
    "hearfriends",
    "heel",
    "hidepflags",
    "hold",
    "home",
    "hp",
    "hunger",
    "inventory",
    "identify",
    "ignore",
    "ignoreauction",
    "index",
    "info",
    "instinct",
    "invade",
    "invdata",
    "invdetails",
    "invite",
    "invmon",
    "invsort",
    "ivoted",
    "junk",
    "kill",
    "keep",
    "keyloot",
    "keyring",
    "kflag",
    "look",
    "land",
    "lasertag",
    "laserinfo",
    "laserstatus",
    "lastkills",
    "lastquests",
    "lauction",
    "lbid",
    "learned",
    "level",
    "levelhints",
    "list",
    "listen",
    "locate",
    "lock",
    "lootnext",
    "lottery",
    "lstat",
    "map",
    "mafia",
    "maprun",
    "maptags",
    "maptype",
    "market",
    "masteries",
    "mastery",
    "mazeinfo",
    "mccp",
    "metarank",
    "mlist",
    "mobdeaths",
    "mobflags",
    "mobkills",
    "mobquests",
    "mrankings",
    "mstat",
    "murder",
    "mwhere",
    "myrank",
    "mstatus",
    "north",
    "newwhere",
    "nocancel",
    "nochallenge",
    "nocurse",
    "nodeliver",
    "noexp",
    "nofollow",
    "nofriends",
    "nogive",
    "nograce",
    "nogroup",
    "nohealamt",
    "nohelp",
    "noinfo",
    "noloot",
    "nonightvision",
    "noobjlevels",
    "nopretitles",
    "nopage",
    "nopassdoor",
    "nopeek",
    "noprefix",
    "noprivacy",
    "nosummon",
    "nospam",
    "nospellupspam",
    "nostatus",
    "note",
    "noteformat",
    "notify",
    "notitles",
    "nowar",
    "nowarinfo",
    "noweather",
    "open",
    "objflags",
    "offhand",
    "oldgroup",
    "oldspells",
    "olist",
    "online",
    "opk",
    "order",
    "ostat",
    "outfit",
    "output",
    "ownedwhere",
    "ownedcarry",
    "p",
    "password",
    "page",
    "pageprompt",
    "pagerepeat",
    "pagesize",
    "party",
    "passwd",
    "pcheck",
    "pets",
    "pick",
    "pkinfo",
    "pkoff",
    "pkstats",
    "potential",
    "potsearch",
    "pour",
    "practice",
    "pretitle",
    "prompt",
    "promptflags",
    "propose",
    "protocols",
    "ptell",
    "put",
    "quest",
    "qp",
    "qreset",
    "qspells",
    "quaff",
    "quickskill",
    "quickspell",
    "quietspells",
    "quit",
    "remove",
    "raceinfo",
    "raidstats",
    "raidparty",
    "random",
    "rankings",
    "rauction",
    "rbid",
    "read",
    "ready",
    "realtime",
    "rebuild",
    "recite",
    "recall",
    "recoveries",
    "recovery",
    "recreate",
    "relay",
    "reown",
    "report",
    "reply",
    "replay",
    "rest",
    "reset",
    "resists",
    "retell",
    "retier",
    "reunion",
    "rget",
    "ring",
    "rlist",
    "rlook",
    "roster",
    "room",
    "rsocial",
    "rstat",
    "rt",
    "run",
    "rules",
    "ruler",
    "runprefix",
    "runto",
    "south",
    "say",
    "saffects",
    "save",
    "savesupgrade",
    "savetells",
    "score",
    "scan",
    "scroll",
    "sell",
    "searcheq",
    "second",
    "seegray",
    "send",
    "setweight",
    "setalign",
    "setcoords",
    "setflags",
    "setrace",
    "setskill",
    "showskill",
    "share",
    "shelp",
    "shoot",
    "shortflags",
    "shortmap",
    "showdesc",
    "showpkstats",
    "showspell",
    "sit",
    "skills",
    "skillforget",
    "skipnextloot",
    "sleep",
    "slist",
    "slow",
    "slower",
    "smote",
    "socials",
    "spells",
    "spamreduce",
    "speak",
    "speedwalks",
    "spellup",
    "split",
    "stand",
    "startwar",
    "stat",
    "statmon",
    "stats",
    "status",
    "story",
    "stop",
    "strictpager",
    "strictsocials",
    "strlen",
    "study",
    "subscribe",
    "subclass",
    "suicide",
    "superhero",
    "suspend",
    "swho",
    "tell",
    "tags",
    "take",
    "talk",
    "tasks",
    "tasklist",
    "think",
    "time",
    "tickinfo",
    "tierpin",
    "tierstats",
    "timer",
    "title",
    "topspells",
    "totems",
    "tpspend",
    "tpenchant",
    "tpupgrade",
    "train",
    "trains",
    "translocate",
    "typo",
    "up",
    "unlock",
    "unalias",
    "uncurse",
    "unequip",
    "unkeep",
    "unoutcast",
    "unwish",
    "uptime",
    "use",
    "value",
    "vault",
    "vimode",
    "visible",
    "vistells",
    "visto",
    "vote",
    "west",
    "wake",
    "warinfo",
    "warstatus",
    "warsituation",
    "wear",
    "wearable",
    "weather",
    "web",
    "weight",
    "wflag",
    "who",
    "where",
    "whisper",
    "whois",
    "wield",
    "wimpy",
    "wish",
    "wishstats",
    "withdraw",
    "wizlist",
    "worth",
    "wrankings",
    "wset",
    "wtype",
    "www",
    "x",
    "xterm",
    "yell",
    "yrankings",
    "zap",
)

_SPACES = re.compile(r"\s+")
_WORD_SEPARATORS = re.compile(r"[\s,;]+")


def word_list(value: object) -> list[str]:
    """Return a setting value as a list of lowercase words without repeats, in order.

    A string is split on spaces, commas and semicolons; a list or tuple keeps its items.
    Anything else raises ValueError, which the settings plugin reports.
    """
    if isinstance(value, str):
        items: list[Any] = [part for part in _WORD_SEPARATORS.split(value) if part]
    elif isinstance(value, list | tuple):
        items = list(value)
    else:
        raise ValueError(f"expected a list of words, not {type(value).__name__}")
    words: list[str] = []
    for item in items:
        if not isinstance(item, str):
            raise ValueError(f"expected a word, not {item!r}")
        word = item.strip().lower()
        if word and word not in words:
            words.append(word)
    return words


def normalize_command(text: str) -> str:
    """Return a command as typed, stripped and with each run of spaces made one space."""
    return _SPACES.sub(" ", text.strip())


def first_word(text: str) -> str:
    """Return the first word of a command, lowercased; empty when there is none."""
    words = normalize_command(text).split(" ", 1)
    return words[0].lower()


def resolve_command(word: str) -> str | None:
    """Return the MUD command a typed word stands for, or None when it is no command.

    The first name in MUD order that starts with the word wins (`s` is south, `ca` is cast).
    """
    word = word.strip().lower()
    if not word:
        return None
    for name in AARD_COMMANDS:
        if name.startswith(word):
            return name
    return None


def is_learnable(command: str, ignore: Iterable[str], keep: Iterable[str]) -> bool:
    """Return True when a typed command may be learned as a custom exit.

    Directions never are. The keep list wins over the ignore list; the resolved name or the raw
    first word in the ignore list makes a command ignored; any other word is learnable.
    """
    word = first_word(command)
    if not word:
        return False
    resolved = resolve_command(word)
    if word in DIRECTIONS or resolved in DIRECTIONS:
        return False
    names = {word, resolved} - {None}
    if names & set(keep):
        return True
    return not names & set(ignore)


@dataclass(frozen=True)
class Sighting:
    """One result of a command: it was sent in ``fromuid`` and ``touid`` followed."""

    fromuid: str
    command: str
    touid: str

    @property
    def key(self) -> str:
        """Return the key of the candidate; a room uid has no ``|``."""
        return f"{self.fromuid}|{self.command}"


class CexitLearner:
    """Watch the command a client sent and pair it with the next room change."""

    def __init__(self) -> None:
        self._watch: tuple[str, str, float] | None = None

    @property
    def watching(self) -> bool:
        """Return True when a command waits for its room change."""
        return self._watch is not None

    def sent(self, command: str, fromuid: str | None, now: float) -> None:
        """Start the watch for a learnable command, replacing any earlier one."""
        text = normalize_command(command)
        self._watch = (fromuid, text, now) if fromuid and text else None

    def clear(self) -> None:
        """Drop the watch: another line went to the MUD, or the character stopped here."""
        self._watch = None

    def arrived(self, uid: str, now: float, window: float) -> Sighting | None:
        """Return the sighting a room change makes, or None.

        The same room as the watch's does nothing. The watch is used up by the first other room,
        in time or not. Nothing here looks at the MUD's prompt; the window is the only limit.
        """
        watch = self._watch
        if watch is None or uid == watch[0]:
            return None
        self._watch = None
        fromuid, command, at = watch
        if now - at > window:
            return None
        return Sighting(fromuid, command, uid)


def learned_key(fromuid: str, command: str) -> str:
    """Return the key of a learned exit or a candidate; a room uid has no ``|``."""
    return f"{fromuid}|{command}"


def remember_learned(learned: MutableMapping[str, Any], sighting: Sighting) -> None:
    """Record that the learner added the exit of this sighting."""
    learned[sighting.key] = {
        "fromuid": sighting.fromuid,
        "command": sighting.command,
        "touid": sighting.touid,
    }


def check_learned(learned: MutableMapping[str, Any], sighting: Sighting, exit_touid: str) -> str:
    """Judge a sighting that met an existing exit of that name; return known or mismatch.

    The exit counts as learned only when a record exists and its ``touid`` is the exit's. A
    landing elsewhere then is a mismatch. A record that no longer matches the exit (it was
    edited by hand) is dropped and the exit left alone, as is an exit with no record.
    """
    found = learned.get(sighting.key)
    if found is None:
        return SIGHT_KNOWN
    if str(found.get("touid")) != str(exit_touid):
        del learned[sighting.key]
        return SIGHT_KNOWN
    if sighting.touid != str(exit_touid):
        return SIGHT_MISMATCH
    return SIGHT_KNOWN


def record_sighting(
    pending: MutableMapping[str, Any],
    sighting: Sighting,
    has_exit: bool,
    unreliable: MutableMapping[str, Any] | None = None,
) -> str:
    """Count a sighting; return what it made: known, unreliable, pending, confirmed or conflict.

    ``has_exit`` is True when the room already has an exit with that name; it is never changed.
    A command in ``unreliable`` is never learned again: its candidate is dropped.
    A second sighting with the same result confirms the candidate; one with another result
    discards it.
    """
    key = sighting.key
    if has_exit:
        pending.pop(key, None)
        return SIGHT_KNOWN
    if unreliable is not None and key in unreliable:
        pending.pop(key, None)
        return SIGHT_UNRELIABLE
    found = pending.get(key)
    if found is None:
        pending[key] = {
            "fromuid": sighting.fromuid,
            "command": sighting.command,
            "touid": sighting.touid,
        }
        while len(pending) > MAX_PENDING:
            del pending[next(iter(pending))]
        return SIGHT_PENDING
    del pending[key]
    if str(found.get("touid")) == sighting.touid:
        return SIGHT_CONFIRMED
    return SIGHT_CONFLICT


def pending_rows(pending: MutableMapping[str, Any]) -> list[tuple[str, str, str]]:
    """Return the (uid, command, to) rows of the candidates, oldest first."""
    return [
        (str(item.get("fromuid")), str(item.get("command")), str(item.get("touid")))
        for item in pending.values()
        if isinstance(item, dict)
    ]


def unreliable_rows(unreliable: MutableMapping[str, Any]) -> list[tuple[str, str, str, str]]:
    """Return the (uid, command, to, landed) rows of the commands given up on."""
    return [
        (
            str(item.get("fromuid")),
            str(item.get("command")),
            str(item.get("touid")),
            str(item.get("landed")),
        )
        for item in unreliable.values()
        if isinstance(item, dict)
    ]
