"""Constants, regexes and state helpers of the cp plugin. No bastproxy imports."""

import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Any, NamedTuple, Protocol

from aardwolf._libs import aardu

# the suffixes of the events this plugin raises; the plugin builds the full names from its plugin id
SUFFIX_MOBSORIG = "mobsorig"
SUFFIX_MOBSLEFT = "mobsleft"
SUFFIX_COMP = "comp"
SUFFIX_FAILED = "failed"
SUFFIX_VIEW_CHANGED = "view_changed"

EVENT_MOBK_KILL = "ev_plugins.aardwolf.mobk_kill"
EVENT_CHAR_ACTIVE = "ev_libs.api_character_active"
EVENT_LEVEL_GAIN = "ev_plugins.aardwolf.level_gain"
EVENT_DISCONNECT = "ev_libs.net.mud_muddisconnect"
# the questmasters come from the aardwolf config plugin; its API and event are used by name,
# because a plugin never imports another plugin's package
EVENT_QUESTMASTERS_CHANGED = "ev_plugins.aardwolf.config_questmasters_changed"
API_QUESTMASTERS_GET = "plugins.aardwolf.config:questmasters.get"
# the noexp plugin's APIs, events and command, used by name: a plugin never imports another
API_NOEXP_STATE = "plugins.aardwolf.noexp:state.get"
API_NOEXP_AUTO = "plugins.aardwolf.noexp:auto.get"
EVENT_NOEXP_CHANGED = "ev_plugins.aardwolf.noexp_changed"
EVENT_NOEXP_AUTO_MODIFIED = "ev_plugins.aardwolf.noexp_var_auto_modified"
NOEXP_SET_COMMAND = "#bp.aardwolf.noexp.set"
# the id of the core trigger that fires for every line, which belongs to plugins.core.triggers
ALL_LINES_ID = "t_plugins.core.triggers_all"
# the most lines hidden after the opening line; enough for an info with many targets.
# mudcmds counts the opening line too, so the command type gets HIDE_MAX_LINES + 1
HIDE_MAX_LINES = 60

CMDTYPE = "cpcheck"
CMD = "campaign check"
CMD_REGEX = "^campaign check$"
CMDTYPE_INFO = "cpinfo"
CMD_INFO = "campaign info"
CMD_INFO_REGEX = "^campaign info$"

# What a client may type for the two commands. UNVERIFIED on the MUD: the accepted forms are
# `cp` or a prefix of `campaign` from `camp` up, then any prefix of `check` or of `info`,
# case-insensitive, with nothing else on the line. This is the one place that defines them.
_CAMPAIGN_WORD = "|".join(["cp", *("campaign"[:n] for n in range(8, 3, -1))])
WATCH_CHECK_NAME = "cp_check"
_CHECK_WORD = "c|ch|che|chec|check"  # codespell:ignore chec
WATCH_CHECK_REGEX = rf"(?i)^\s*(?:{_CAMPAIGN_WORD})\s+(?:{_CHECK_WORD})\s*$"
WATCH_INFO_NAME = "cp_info"
WATCH_INFO_REGEX = rf"(?i)^\s*(?:{_CAMPAIGN_WORD})\s+(?:i|in|inf|info)\s*$"

GROUP_CHECK = "cpcheck"
GROUP_IN = "cpin"
GROUP_REW = "cprew"
GROUP_DONE = "cpdone"
GROUP_INFO = "cpinfo"

# the default colours of the campaign view: a dead mob and a level other than the current one
DEFAULT_DEAD_COLOUR = "@D"
DEFAULT_NOTLEVEL_COLOUR = "@C"

# a campaign lasts 7 days from the moment it is taken
CP_DURATION = 7 * 24 * 3600

BONUS_REGEX = (
    r"^You receive (?P<bonus>\d+) quest points bonus for your first campaign completed today.$"
)
COUNT_REGEX = r"^You have completed (\d+) campaigns? today\.$"
# the time-left line of a campaign check, the last line of a check on a campaign
TIME_REGEX = "^You have (?P<time>.*) to finish this campaign.$"

_STATE_KEYS = {
    "oncp": "True while the character is on a campaign",
    "cantake": "True or False once a limit line is seen this campaign, else None",
    "shtime": "the time until the next campaign can be taken, or None",
    "mobs": "the mobs of the campaign when it was first checked",
    "mobsleft": "the mobs left, each with name, nocolorname, location and mobdead",
    "trains": "the trains rewarded",
    "pracs": "the practices rewarded",
    "gold": "the gold rewarded",
    "tp": "the trivia points rewarded",
    "qp": "the quest points rewarded",
    "bonusqp": "the bonus quest points for the first campaign of the day, else 0",
    "failed": "1 when the campaign was cleared, else 0",
    "starttime": "the time the campaign started, in seconds since the epoch",
    "finishtime": "the time the campaign finished, 0 until then",
    "level": "the total level of the character when the campaign started",
    "completeby": "the Complete By time of the campaign in server time, used as its identity",
}

EVENTS: dict[str, dict[str, Any]] = {
    SUFFIX_MOBSORIG: {
        "description": ["raised the first time the mobs of a campaign are known, with a copy"],
        "arg_descriptions": {"mobsleft": _STATE_KEYS["mobsleft"]},
    },
    SUFFIX_MOBSLEFT: {
        "description": ["raised when the mobs left of a campaign are known or change"],
        "arg_descriptions": {"mobsleft": _STATE_KEYS["mobsleft"]},
    },
    SUFFIX_COMP: {
        "description": ["raised when a campaign is complete and its rewards are known"],
        "arg_descriptions": dict(_STATE_KEYS),
    },
    SUFFIX_FAILED: {
        "description": ["raised when a campaign is cleared, with a copy of the state"],
        "arg_descriptions": dict(_STATE_KEYS),
    },
    SUFFIX_VIEW_CHANGED: {
        "description": [
            "raised when what the campaign view shows changed, for a window that shows it"
        ],
        "arg_descriptions": {},
    },
}


NEW_TRIGGER = "cp_new"
# matches nothing: used when there are no questmasters
NEVER_REGEX = r"(?!)"
_NEW_TEXT = r" tells you 'Type 'campaign info' to see what you must kill\.'$"
_DEFAULT_QUESTMASTERS = ("Commander Barcett", "A QuestoR", "Questor")


def new_campaign_regex(questmasters: Iterable[str]) -> str:
    """Return the regex of the new-campaign tell, which only the given questmasters send."""
    names = [re.escape(name) for name in questmasters if name]
    if not names:
        return NEVER_REGEX
    return "^(?:" + "|".join(names) + ")" + _NEW_TEXT


class TriggerSpec(NamedTuple):
    """A trigger the plugin adds: its name, regex, group suffix, state, omit and argtypes.

    No trigger omits its line: a typed ``cp check`` or ``cp info`` enables the groups through a
    watch and must show its output. ``omit`` only marks the lines that open the mudcmds hide
    window of a queued command (see ``_hide_start``); that window hides the output.
    """

    name: str
    regex: str
    group: str | None
    enabled: bool
    omit: bool
    argtypes: dict[str, Callable[[str], Any]] | None


_DASHES = "^" + "-" * 62 + "$"
_INFO_DASHES = "^" + "-" * 74 + "$"

TRIGGERS: tuple[TriggerSpec, ...] = (
    TriggerSpec(
        NEW_TRIGGER,
        new_campaign_regex(_DEFAULT_QUESTMASTERS),
        None,
        True,
        False,
        None,
    ),
    TriggerSpec(
        "cp_none",
        "^You are not currently on a campaign.$",
        GROUP_CHECK,
        False,
        True,
        None,
    ),
    TriggerSpec(
        "cp_time",
        TIME_REGEX,
        GROUP_CHECK,
        False,
        True,
        None,
    ),
    TriggerSpec(
        "cp_mob",
        r"^You still have to kill \* (?P<mob>.*) \((?P<location>.*?)(?P<dead> - Dead|)\)$",
        GROUP_CHECK,
        False,
        True,
        None,
    ),
    TriggerSpec(
        "cp_scramble",
        "Note: One or more target names in this campaign might be slightly scrambled.$",
        GROUP_CHECK,
        False,
        True,
        None,
    ),
    TriggerSpec(
        "cp_needtolevel",
        "^You will have to level before you can go on another campaign.$",
        GROUP_IN,
        False,
        False,
        None,
    ),
    TriggerSpec(
        "cp_cantake",
        "^You may take a campaign at this level.$",
        GROUP_IN,
        False,
        False,
        None,
    ),
    TriggerSpec(
        "cp_shnext",
        "^You cannot take another campaign for (?P<time>.*).$",
        GROUP_IN,
        False,
        False,
        None,
    ),
    TriggerSpec(
        "cp_mobdead",
        "^Congratulations, that was one of your CAMPAIGN mobs!$",
        None,
        True,
        False,
        None,
    ),
    TriggerSpec(
        "cp_complete",
        "^CONGRATULATIONS! You have completed your campaign.$",
        GROUP_IN,
        False,
        False,
        None,
    ),
    TriggerSpec("cp_clear", "^Campaign cleared.$", GROUP_IN, False, False, None),
    TriggerSpec(
        "cp_reward",
        r"^\s*Reward of (?P<amount>\d+) (?P<type>.+) .+ added.$",
        GROUP_REW,
        False,
        False,
        {"amount": int},
    ),
    TriggerSpec("cp_compdone", _DASHES, GROUP_DONE, False, False, None),
    TriggerSpec(
        "cp_info_header",
        r"^-+\[ YOUR CURRENT CAMPAIGN \]-+$",
        GROUP_INFO,
        False,
        True,
        None,
    ),
    TriggerSpec(
        "cp_info_completeby",
        r"^Complete By\.+: \[ (?P<completeby>.+?) \]$",
        GROUP_INFO,
        False,
        True,
        None,
    ),
    TriggerSpec(
        "cp_info_timeleft",
        r"^Time Left\s*\.+: \[ (?P<timeleft>.+?) \]$",
        GROUP_INFO,
        False,
        True,
        None,
    ),
    TriggerSpec(
        "cp_info_level",
        r"^Level Taken\.+: \[\s*(?P<level>\d+) \]$",
        GROUP_INFO,
        False,
        True,
        {"level": int},
    ),
    TriggerSpec(
        "cp_info_rewards",
        r"^(?:Quest Points|Gold Coins)\.+: \[\s*\d+ \]$",
        GROUP_INFO,
        False,
        True,
        None,
    ),
    TriggerSpec(
        "cp_info_victims",
        r"^-+\[ Campaign Victims \]-+$",
        GROUP_INFO,
        False,
        True,
        None,
    ),
    TriggerSpec(
        "cp_info_targets",
        "^The targets for this campaign are:$",
        GROUP_INFO,
        False,
        True,
        None,
    ),
    TriggerSpec(
        "cp_info_mob",
        r"^Find and kill (?P<count>\d+) \* (?P<mob>.*) \((?P<location>[^()]*)\)$",
        GROUP_INFO,
        False,
        True,
        {"count": int},
    ),
    TriggerSpec("cp_info_dashes", _INFO_DASHES, GROUP_INFO, False, True, None),
    TriggerSpec(
        "cp_info_end",
        r"^Use 'cp check' to see only targets that you still need to kill\.$",
        GROUP_INFO,
        False,
        True,
        None,
    ),
    TriggerSpec(
        "cp_info_none",
        "^You are not currently on a campaign.$",
        GROUP_INFO,
        False,
        True,
        None,
    ),
    TriggerSpec(
        "cp_info_cantake",
        "^You may take a campaign at this level.$",
        GROUP_INFO,
        False,
        False,
        None,
    ),
    TriggerSpec(
        "cp_info_needtolevel",
        "^You will have to level before you can go on another campaign.$",
        GROUP_INFO,
        False,
        False,
        None,
    ),
)


def _hide_start(group: str) -> str:
    """Return one regex matching the first line of any omit-flagged trigger of a group.

    These lines open the mudcmds hide window of a queued command, which hides the output. The
    triggers themselves omit nothing, so a typed command is shown.

    The named groups become plain groups, so alternatives that share a group name still compile.
    """
    parts = [
        re.sub(r"\(\?P<\w+>", "(?:", spec.regex)
        for spec in TRIGGERS
        if spec.group == group and spec.omit
    ]
    return "(?:" + "|".join(parts) + ")"


# the lines that open the hide window of a queued ``campaign check`` and ``campaign info``
CHECK_HIDE_START = _hide_start(GROUP_CHECK)
INFO_HIDE_START = _hide_start(GROUP_INFO)


def new_state(now: float, level: int) -> dict[str, Any]:
    """Return the state of a new campaign: nothing rewarded, no mobs, on a campaign."""
    return {
        "mobs": [],
        "mobsleft": [],
        "trains": 0,
        "pracs": 0,
        "gold": 0,
        "tp": 0,
        "qp": 0,
        "bonusqp": 0,
        "failed": 0,
        "level": level,
        "completeby": "",
        "starttime": now,
        "finishtime": 0,
        "oncp": True,
        "cantake": None,
        "shtime": None,
    }


def level_allows_campaign(campaign_level: object, current_level: object) -> bool:
    """Return True when the character is above the level the campaign was taken at.

    Aardwolf allows one campaign per level. Anything that is not an int (a missing level) is False.
    """
    if not isinstance(campaign_level, int) or not isinstance(current_level, int):
        return False
    return current_level > campaign_level


def new_mob(name: str, location: str, dead: object) -> dict[str, Any]:
    """Return a mob of the campaign; the trigger matches the name without colour."""
    return {"name": name, "nocolorname": name, "location": location, "mobdead": bool(dead)}


# the columns of the mobs left table: the header of a column and the key of its cell
MOBS_LEFT_COLUMNS: list[dict[str, str]] = [
    {"name": "Mob Name", "key": "name"},
    {"name": "Area/Room", "key": "location"},
]


def mobs_left_table_data(mobs: Iterable[Mapping[str, Any]]) -> list[dict[str, str]]:
    """Return the mobs left as one dict of coloured text cells per mob, in order.

    Each cell starts with ``@R`` for a dead mob and ``@w`` for a live one, because the table
    resets the colour after every cell.
    """
    rows: list[dict[str, str]] = []
    for mob in mobs:
        color = "@R" if mob.get("mobdead") else "@w"
        rows.append(
            {
                "name": f"{color}{mob.get('name', '')}",
                "location": f"{color}{mob.get('location', '')}",
            }
        )
    return rows


def parse_time_left(text: str) -> int | None:
    """Return the seconds in a time left such as ``6 days, 23 hours and 59 minutes``, or None."""
    units = {"day": 86400, "hour": 3600, "minute": 60, "second": 1}
    found = re.findall(r"(\d+) (day|hour|minute|second)s?\b", text)
    if not found:
        return None
    return sum(int(amount) * units[unit] for amount, unit in found)


def info_starttime(now: float, time_left: int | None) -> float:
    """Return when a campaign started: ``now`` minus what has passed of its 7 days."""
    if time_left is None:
        return now
    return now - (CP_DURATION - time_left)


def info_mobs(count: int, name: str, location: str) -> list[dict[str, Any]]:
    """Return the mobs of a ``Find and kill`` line: one entry for each of its count."""
    return [new_mob(name, location, "") for _ in range(max(count, 1))]


def remove_mob(mobs: list[dict[str, Any]], name: str) -> bool:
    """Delete the first mob called ``name``; return False when there is none.

    The old plugin removed the last match, and skipped the mob at index 0 because it tested
    the index for truth. The kill carries only the name, not the location, so neither first
    nor last is right in general; the first is kept, as gq does, and the plugin queues a
    check when the name is at several locations (see ``name_has_several_locations``).
    """
    found: int | None = None
    for index, mob in enumerate(mobs):
        if mob.get("name") == name:
            found = index
            break
    if found is None:
        return False
    del mobs[found]
    return True


def name_has_several_locations(mobs: list[dict[str, Any]], name: str) -> bool:
    """Return True when the mobs called ``name`` are at more than one distinct location."""
    locations = {str(mob.get("location", "")) for mob in mobs if mob.get("name") == name}
    return len(locations) > 1


def reward_key(rtype: str) -> str | None:
    """Return the state key of a reward type, or None when the type is unknown."""
    return aardu.REWARDTABLE.get(rtype)


def bonus_qp(line: str) -> int | None:
    """Return the bonus quest points of the first-campaign-of-the-day line, else None."""
    match = re.match(BONUS_REGEX, line)
    return int(match.group("bonus")) if match else None


def is_count_line(line: str) -> bool:
    """Return True for the line that counts the campaigns completed today."""
    return re.match(COUNT_REGEX, line) is not None


def is_tail_lead(line: str) -> bool:
    """Return True for the line the reply's last text line follows: the count or time-left line."""
    return is_count_line(line) or re.match(TIME_REGEX, line) is not None


def tail_step(lead_seen: bool, text: str, is_prompt: bool) -> tuple[bool, bool]:
    """Return (lead_seen, end) after one line of a queued check or info reply.

    A prompt always ends the reply. After the lead line (count or time left) the first
    non-blank line is the reply's last text line and ends it.
    """
    if is_prompt:
        return lead_seen, True
    if lead_seen and text.strip():
        return True, True
    return lead_seen or is_tail_lead(text), False


def cp_summary(state: Mapping[str, Any], now: float) -> dict[str, Any]:
    """Return the campaign level, start, end, time left and mob count for the web page.

    Off a campaign ``oncp`` is False, the other values are None and ``mobsleft`` is 0.
    """
    if not state.get("oncp"):
        return {
            "oncp": False,
            "level": None,
            "completeby": None,
            "starttime": None,
            "endtime": None,
            "timeleft": None,
            "mobsleft": 0,
        }
    starttime = state.get("starttime")
    endtime = starttime + CP_DURATION if starttime else None
    return {
        "oncp": True,
        "level": state.get("level"),
        "completeby": state.get("completeby") or None,
        "starttime": starttime or None,
        "endtime": endtime,
        "timeleft": max(0, int(endtime - now)) if endtime is not None else None,
        "mobsleft": len(state.get("mobsleft", [])),
    }


class _ViewBuilder(Protocol):
    """The part of the core ViewBuilder the campaign view uses."""

    def spans(self, text: str, *, link: Mapping[str, Any] | None = None) -> list[dict[str, Any]]:
        """The spans of one line of text, each with the link when one is given."""
        ...

    def countdown(self, end: float, text: str = "", *, format: str | None = None) -> dict[str, Any]:
        """One span that shows the time left until ``end``."""
        ...

    def link(self, command: str, args: str | list[str] | None = None) -> dict[str, Any]:
        """A link a client runs on a click."""
        ...

    def menu_item(
        self,
        label: str,
        command: str | None = None,
        args: str | list[str] | None = None,
        checked: bool | None = None,
    ) -> dict[str, Any]:
        """A window menu item; without ``command`` it is display-only."""
        ...

    def column(self, _id: str, _header: str, /) -> dict[str, Any]:
        """A table column."""
        ...

    def row(self, *cells: str) -> dict[str, Any]:
        """A table row."""
        ...

    def table(self, columns: list[dict[str, Any]], rows: list[dict[str, Any]]) -> dict[str, Any]:
        """A table node."""
        ...

    def view(
        self,
        *body: Mapping[str, Any],
        header: list[Mapping[str, Any]] | None = None,
        footer: list[Mapping[str, Any]] | None = None,
        menu: Sequence[Mapping[str, Any]] | None = None,
        badge: str | None = None,
    ) -> dict[str, Any]:
        """The root of a view."""
        ...


def _escape(value: object) -> str:
    """Return MUD text with each ``@`` doubled, so it cannot add colour codes."""
    return str(value).replace("@", "@@")


def _text(builder: _ViewBuilder, spans: list[dict[str, Any]]) -> dict[str, Any]:
    """Return a text node of one line."""
    return {"type": "text", "lines": [{"spans": spans}]}


def noexp_view_options(
    builder: _ViewBuilder, noexp: bool | None, auto_noexp: bool | None
) -> tuple[list[Mapping[str, Any]] | None, str | None]:
    """Return the ``view`` menu and badge for noexp, both None when ``auto_noexp`` is None.

    With the noexp plugin loaded the window menu gets "Auto noexp", a toggle that runs the setting
    command to switch the auto setting, and a display-only "Noexp is on" or "Noexp is off" item.
    The title bar badge is ``@RNOEXP`` only while noexp is on.
    """
    if auto_noexp is None:
        return None, None
    items: list[Mapping[str, Any]] = [
        builder.menu_item(
            "Auto noexp",
            NOEXP_SET_COMMAND,
            ["auto", "false" if auto_noexp else "true"],
            checked=auto_noexp,
        ),
        builder.menu_item(
            "Noexp is on" if noexp is True else "Noexp is off", checked=noexp is True
        ),
    ]
    return items, "@RNOEXP" if noexp is True else None


def build_summary_view(
    builder: _ViewBuilder,
    state: Mapping[str, Any],
    now: float,
    current_level: int | None,
    *,
    noexp: bool | None = None,
    auto_noexp: bool | None = None,
    numbermobs: bool = False,
    dead_colour: str = DEFAULT_DEAD_COLOUR,
    notlevel_colour: str = DEFAULT_NOTLEVEL_COLOUR,
) -> dict[str, Any] | None:
    """Return the campaign window as a view, or None when nothing is known yet.

    ``builder`` is a core ``ViewBuilder``, passed in so this module imports nothing. On a
    campaign the view has the mobs-left header, a table of the mobs (dead ones dimmed) and a
    footer with a countdown to the campaign's end and its level, plus a line saying whether another
    campaign can be taken once ``cantake`` is known. Off a campaign it is one line, with no footer:
    ``cantake`` is checked before ``shtime``, because ``shtime`` is never cleared once set. MUD
    text is escaped. With ``auto_noexp`` not None, ``noexp_view_options`` adds the noexp menu items
    and, while noexp is on, the title bar badge; with None the view is as it was. With
    ``numbermobs`` the table gets a leading ``#`` column (``1)``, ``2)``, ...). ``dead_colour``
    colours a dead mob and ``notlevel_colour`` a campaign level that is not the current one.
    """
    if "oncp" not in state:
        return None
    if not state.get("oncp"):
        if state.get("cantake"):
            line = "@wYou can take a campaign at this level"
        elif state.get("shtime"):
            line = f"@wYou can take a campaign in: {_escape(state['shtime'])}"
        else:
            line = "@wYou may not take a campaign yet"
        menu, badge = noexp_view_options(builder, noexp, auto_noexp)
        return builder.view(_text(builder, builder.spans(line)), menu=menu, badge=badge)
    mobs = list(state.get("mobsleft", []))
    header = {"spans": builder.spans(f"@YCampaign mobs left: @w{len(mobs)}")}
    rows = []
    for number, mob in enumerate(mobs, start=1):
        color = dead_colour if mob.get("mobdead") else "@w"
        cells = [
            f"{color}{_escape(mob.get('name', ''))}",
            f"{color}{_escape(mob.get('location', ''))}",
        ]
        if numbermobs:
            cells.insert(0, f"{color}{number})")
        rows.append(builder.row(*cells))
    columns = [builder.column("mob", "@YMob"), builder.column("location", "@YLocation")]
    if numbermobs:
        columns.insert(0, builder.column("number", "@Y#"))
    table = builder.table(columns, rows)
    footer = builder.spans("@YTime to go: @w")
    starttime = state.get("starttime")
    if starttime:
        footer.append(builder.countdown(starttime + CP_DURATION, "@Gtime is up", format="auto"))
    else:
        footer += builder.spans("@w-")
    level = state.get("level")
    if level is None:
        footer += builder.spans("@Y - Level: @w-")
    else:
        color = "@w" if level == current_level else notlevel_colour
        footer += builder.spans(f"@Y - Level: {color}{level}")
    footer_lines: list[Mapping[str, Any]] = [{"spans": footer}]
    cantake = state.get("cantake")
    if cantake is True:
        footer_lines.append({"spans": builder.spans("@wYou may take a campaign at this level.")})
    elif cantake is False:
        text = "@wYou will have to level before you can go on another campaign."
        footer_lines.append({"spans": builder.spans(text)})
    menu, badge = noexp_view_options(builder, noexp, auto_noexp)
    return builder.view(table, header=[header], footer=footer_lines, menu=menu, badge=badge)
