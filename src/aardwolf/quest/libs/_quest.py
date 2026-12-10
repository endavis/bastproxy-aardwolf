"""Constants and the state helper of the quest plugin. No bastproxy imports."""

import copy
from collections.abc import Callable, Mapping, Sequence
from typing import Any, Protocol

EVENT_GMCP_QUEST = "ev_libs.net.mud_gmcp_comm.quest"
# the mapper raises this on every arrival, with the room uid; used by name, never imported
EVENT_ROOM_ARRIVED = "ev_plugins.client.mapper_room_arrived"

# the core mapper APIs the quest plugin reads, used by name only when they exist
MAPPER_AREA_LIST = "plugins.client.mapper:area.list"
MAPPER_AREA_GET = "plugins.client.mapper:area.get"
MAPPER_ROOM_LIST = "plugins.client.mapper:room.list"
MAPPER_ROOM_GET = "plugins.client.mapper:room.get"
MAPPER_ROOM_CURRENT_GET = "plugins.client.mapper:room.current.get"
MAPPER_APIS = (
    MAPPER_AREA_LIST,
    MAPPER_AREA_GET,
    MAPPER_ROOM_LIST,
    MAPPER_ROOM_GET,
    MAPPER_ROOM_CURRENT_GET,
)

# core's published-value APIs
STATE_VALUE_SET = "libs.state:state.value.set"
STATE_VALUE_REMOVE = "libs.state:state.value.remove"
# the values the quest plugin publishes, as suffixes of its namespace
VALUE_STATE = "state"
VALUE_TARGET_ROOM = "target_room"
VALUE_IN_TARGET_ROOM = "in_target_room"
STATE_NONE = "none"
STATE_ACTIVE = "active"
STATE_KILLED = "killed"
STATE_COMPLETED = "completed"

# the values are event suffixes; the plugin builds the full names from its plugin id
ACTION_EVENTS: dict[str, str] = {
    "ready": "ready",
    "start": "start",
    "killed": "killed",
    "comp": "comp",
    "fail": "failed",
    "timeout": "failed",
    "status": "status",
    "warning": "warning",
    "reset": "reset",
}

# the suffix of the event raised when the quest view changed
SUFFIX_VIEW_CHANGED = "view_changed"
# the default colours of the "You can quest again!" line
DEFAULT_AVAILABLE_COLOUR = "@x000@z001"

# the quest statuses ``quest_status`` returns
STATUS_NONE = "none"
STATUS_AVAILABLE = "available"
STATUS_WAITING = "waiting"
STATUS_ACTIVE = "active"
STATUS_KILLED = "killed"

# the saved keys of the time between quests; never part of an event payload
BETWEEN_KEYS = ("between", "nextquest")
BETWEEN_WAITING = "waiting"
BETWEEN_AVAILABLE = "available"

_STATE_KEYS = {
    "starttime": "the time the quest started, in seconds since the epoch",
    "finishtime": "the time the quest ended, or -1",
    "killedtime": "the time the target was killed, or -1",
    "mobname": "the name of the target",
    "mobarea": "the area of the target",
    "mobroom": "the room of the target",
    "stimer": "the timer of the quest from the start message, in minutes",
    "level": "the total level of the character when the quest started",
    "failed": "1 when the quest failed, else 0",
    "outcome_unknown": "1 when a status message showed the quest ended, so the outcome is unknown",
}

_COMP_KEYS = {
    "action": "the GMCP action, comp",
    "qp": "the quest points of the comp message",
    "double": "the double quest point part of the comp message",
    "daily": "the daily part of the comp message",
    "totqp": "the total quest points of the comp message",
    "gold": "the gold of the comp message",
    "tierqp": "the tier quest point part of the comp message",
    "mccp": "the MCCP part of the comp message",
    "lucky": "the lucky part of the comp message",
    "opk": "the open PK part of the comp message",
    "hardcore": "the hardcore part of the comp message",
    "tp": "the trivia points of the comp message",
    "trains": "the trains of the comp message",
    "pracs": "the practices of the comp message",
    "completed": "the number of quests the character has completed, from the comp message",
    "wait": "the minutes until the next quest can be taken, from the comp message",
}

EVENTS: dict[str, dict[str, Any]] = {
    "ready": {
        "description": ["raised when the MUD says a quest can be taken"],
        "arg_descriptions": {},
    },
    "start": {
        "description": ["raised when a quest starts, with the reset quest state"],
        "arg_descriptions": dict(_STATE_KEYS),
    },
    "killed": {
        "description": ["raised when the target of the quest is killed, with the quest state"],
        "arg_descriptions": dict(_STATE_KEYS),
    },
    "comp": {
        "description": ["raised when a quest is completed, with the quest state"],
        "arg_descriptions": {**_STATE_KEYS, **_COMP_KEYS},
    },
    "failed": {
        "description": ["raised when a quest fails or times out, with the quest state"],
        "arg_descriptions": dict(_STATE_KEYS),
    },
    "status": {
        "description": [
            "raised with the GMCP status message of the quest",
            "the message also updates the saved quest, see "
            "https://www.aardwolf.com/wiki/index.php/Clients/GMCP (comm.quest)",
        ],
        "arg_descriptions": {
            "action": "the GMCP action, status",
            "status": "the status of the quest, as the MUD reports it",
            "wait": "the minutes until the next quest can be taken, from the status message",
            "targ": "the name of the quest target mob, as in the status message",
            "room": "the name of the room of the quest target, as in the status message",
            "area": "the name of the area of the quest target, as in the status message",
            "time": "the minutes remaining on the quest once the target is killed, "
            "from the status message",
            "timer": "the minutes remaining on the quest, from the status message",
            "target": "killed when the quest target is dead, from the status message",
        },
    },
    "warning": {
        "description": [
            "raised when the MUD warns that the quest is about to run out, and the saved "
            "quest end is moved to now plus the minutes left, see "
            "https://www.aardwolf.com/wiki/index.php/Clients/GMCP (comm.quest)",
        ],
        "arg_descriptions": {
            "action": "the GMCP action, warning",
            "time": "the minutes left on the quest, from the warning message",
        },
    },
    "reset": {
        "description": ["raised when the MUD resets the quest timer"],
        "arg_descriptions": {},
    },
    SUFFIX_VIEW_CHANGED: {
        "description": [
            "raised when what the quest view shows changed, for a window that shows it"
        ],
        "arg_descriptions": {},
    },
}


def start_state(data: Mapping[str, Any], now: float, level: int) -> dict[str, Any]:
    """Return the quest state for a start message, without changing the message."""
    return {
        "starttime": now,
        "finishtime": -1,
        "killedtime": -1,
        "mobname": data.get("targ", ""),
        "mobarea": data.get("area", ""),
        "mobroom": data.get("room", ""),
        "stimer": data.get("timer", -1),
        "level": level,
        "failed": 0,
    }


def _minutes(data: Mapping[str, Any], killed: bool) -> float | None:
    """Return the minutes left from a status message, or None when it has none."""
    for key in ("timer", "time") if killed else ("timer",):
        value = data.get(key)
        if isinstance(value, int | float) and not isinstance(value, bool):
            return float(value)
    return None


def _end_in(state: Mapping[str, Any], minutes: float, now: float) -> float:
    """Return the ``stimer`` that makes the quest end ``minutes`` after ``now``."""
    start = state.get("starttime") or now
    return minutes + (now - start) / 60


def _ended(state: Mapping[str, Any], now: float) -> dict[str, Any]:
    """Return a copy of the state with the quest ended and its outcome unknown."""
    new = dict(state)
    new["finishtime"] = now
    new["outcome_unknown"] = 1
    return new


def status_state(
    state: Mapping[str, Any], data: Mapping[str, Any], now: float, level: int
) -> dict[str, Any] | None:
    """Return the quest state a GMCP status message gives, or None when nothing changes.

    The message meanings are from the comm.quest page of
    https://www.aardwolf.com/wiki/index.php/Clients/GMCP. A message without ``targ``,
    ``target``, ``timer`` and ``time`` (for example ``status: ready``) ends an active
    quest with ``outcome_unknown`` set, as the proxy did not see how it ended. A message
    with minutes left keeps the saved quest when it is the same one, moving only ``stimer``
    so the end is now plus the minutes, or starts a quest from the message when none is
    saved or the target differs (the real start time is unknown, so ``starttime`` is now).
    The arguments are not changed.
    """
    active = bool(quest_current(state, now)["active"])
    killed = data.get("target") == "killed"
    if not any(key in data for key in ("targ", "target", "timer", "time")):
        if not active:
            return None
        return _ended(state, now)
    minutes = _minutes(data, killed)
    if minutes is None:
        return None
    targ = data.get("targ")
    named = isinstance(targ, str) and targ not in ("", "missing")
    if active and (not named or targ == state.get("mobname")):
        new = dict(state)
        new["stimer"] = _end_in(state, minutes, now)
        if killed and state.get("killedtime", -1) == -1:
            new["killedtime"] = now
        return new
    if not named:
        return None
    new = start_state(data, now, level)
    new["stimer"] = minutes
    if killed:
        new["killedtime"] = now
    return new


def warning_state(
    state: Mapping[str, Any], data: Mapping[str, Any], now: float
) -> dict[str, Any] | None:
    """Return the quest state a GMCP warning message gives, or None when nothing changes.

    The message (``{"action": "warning", "time": 5}``) is on the comm.quest page of
    https://www.aardwolf.com/wiki/index.php/Clients/GMCP. With an active saved quest and
    numeric ``time`` (minutes left), only ``stimer`` moves so the end is now plus the minutes.
    The arguments are not changed.
    """
    if not quest_current(state, now)["active"]:
        return None
    minutes = data.get("time")
    if not isinstance(minutes, int | float) or isinstance(minutes, bool):
        return None
    new = dict(state)
    new["stimer"] = _end_in(state, float(minutes), now)
    return new


def quest_current(state: Mapping[str, Any], now: float) -> dict[str, Any]:
    """Return the current quest for the web page: target, area, room, end and the outcome.

    ``active`` is True from the start message until the quest is completed or fails. The end
    time is the start plus the timer of the start message, and the time left only counts
    while the quest is active. An empty state gives None values and False flags.
    """
    name = state.get("mobname") or None
    failed = bool(state.get("failed"))
    finished = state.get("finishtime", -1) != -1
    active = name is not None and not finished and not failed
    starttime = state.get("starttime") or None
    stimer = state.get("stimer", -1)
    endtime = None
    if starttime is not None and isinstance(stimer, int | float) and stimer >= 0:
        endtime = starttime + stimer * 60
    return {
        "active": active,
        "target": name,
        "area": (state.get("mobarea") or None) if name else None,
        "room": (state.get("mobroom") or None) if name else None,
        "starttime": starttime,
        "endtime": endtime,
        "timeleft": max(0, int(endtime - now)) if active and endtime is not None else None,
        "killed": state.get("killedtime", -1) != -1,
        "complete": finished and not failed and not state.get("outcome_unknown"),
        "failed": failed,
    }


def _wait_minutes(data: Mapping[str, Any]) -> float | None:
    """Return the numeric ``wait`` (minutes) of a message, or None."""
    value = data.get("wait")
    if isinstance(value, int | float) and not isinstance(value, bool):
        return float(value)
    return None


def between_state(
    state: Mapping[str, Any], data: Mapping[str, Any], now: float
) -> dict[str, Any] | None:
    """Return the state with the time between quests a GMCP message gives, or None.

    The message meanings are from the comm.quest page of
    https://www.aardwolf.com/wiki/index.php/Clients/GMCP. ``comp``, ``fail`` and ``timeout``
    (and a ``status`` with a ``wait``) start the wait: ``between`` is ``waiting`` and
    ``nextquest`` is now plus ``wait`` minutes, or -1 when ``wait`` is not a number. ``ready``
    and ``status: ready`` make ``between`` ``available``; an active saved quest is ended with
    ``outcome_unknown`` first. Any other message, and a ``status`` with quest keys, gives None.
    The arguments are not changed.
    """
    action = data.get("action")
    waiting = action in ("comp", "fail", "timeout") or (
        action == "status" and _wait_minutes(data) is not None
    )
    if waiting:
        minutes = _wait_minutes(data)
        new = dict(state)
        new["between"] = BETWEEN_WAITING
        new["nextquest"] = -1 if minutes is None else now + minutes * 60
        return new
    if action == "ready" or (action == "status" and data.get("status") == "ready"):
        new = dict(state)
        if quest_current(state, now)["active"]:
            new = _ended(state, now)
        new["between"] = BETWEEN_AVAILABLE
        new.pop("nextquest", None)
        return new
    return None


def quest_between(state: Mapping[str, Any], now: float) -> dict[str, Any] | None:
    """Return the time between quests for the window, or None when it is not known.

    The result has ``between`` (``waiting`` or ``available``) and ``endtime`` (epoch seconds
    the next quest can be taken, None when unknown). An active quest always gives None.
    """
    if quest_current(state, now)["active"]:
        return None
    value = state.get("between")
    if value == BETWEEN_WAITING:
        end = state.get("nextquest", -1)
        known = isinstance(end, int | float) and not isinstance(end, bool) and end >= 0
        return {"between": value, "endtime": end if known else None}
    if value == BETWEEN_AVAILABLE:
        return {"between": value, "endtime": None}
    return None


def event_state(state: Mapping[str, Any]) -> dict[str, Any]:
    """Return a deep copy of the state without the between-quests keys, for an event payload."""
    return {k: copy.deepcopy(v) for k, v in state.items() if k not in BETWEEN_KEYS}


class _ViewBuilder(Protocol):
    """The part of the core ViewBuilder the quest view uses."""

    def spans(self, text: str) -> list[dict[str, Any]]:
        """The spans of one line of text."""
        ...

    def countdown(self, end: float, text: str = "") -> dict[str, Any]:
        """One span that shows the time left until ``end``."""
        ...

    def view(self, *body: Mapping[str, Any]) -> dict[str, Any]:
        """The root of a view."""
        ...


def build_current_view(builder: _ViewBuilder, current: Mapping[str, Any]) -> dict[str, Any]:
    """Return the quest window as a view, from a ``quest_current`` result.

    ``builder`` is a core ``ViewBuilder``, passed in so this module imports nothing. The MUD's
    text is escaped so it cannot add colour codes. A quest with an end time shows the time left
    as a countdown, else a dash.
    """

    def label(name: str, value: str) -> dict[str, Any]:
        text = str(value).replace("@", "@@")
        return {"spans": builder.spans(f"@Y{name}: @w{text}")}

    if current.get("killed"):
        return builder.view(
            {"type": "text", "lines": [{"spans": builder.spans("@GQuest Complete - Hand it in")}]}
        )
    lines = [
        label("Target", current.get("target") or "-"),
        label("Area", current.get("area") or "-"),
        label("Room", current.get("room") or "-"),
    ]
    endtime = current.get("endtime")
    time_left = builder.spans("@YTime left: @w")
    if endtime is None:
        time_left += builder.spans("@w-")
    else:
        time_left.append(builder.countdown(endtime, "@Gtime is up"))
    lines.append({"spans": time_left})
    return builder.view({"type": "text", "lines": lines})


def build_between_view(
    builder: _ViewBuilder,
    between: Mapping[str, Any],
    available_colour: str = DEFAULT_AVAILABLE_COLOUR,
) -> dict[str, Any]:
    """Return the window between quests as a view, from a ``quest_between`` result.

    Waiting shows the next quest as a countdown (``any moment`` once it is due, a dash when the
    end is unknown); available shows ``You can quest again!`` in ``available_colour`` (black on
    red by default).
    """
    if between.get("between") == BETWEEN_AVAILABLE:
        line = builder.spans(f"{available_colour}You can quest again!")
    else:
        line = builder.spans("@YNext quest: @w")
        endtime = between.get("endtime")
        if endtime is None:
            line += builder.spans("@w-")
        else:
            line.append(builder.countdown(endtime, "@Gany moment"))
    return builder.view({"type": "text", "lines": [{"spans": line}]})


def quest_status(state: Mapping[str, Any], now: float) -> dict[str, Any]:
    """Return the quest status for a window: ``status`` and ``nextquest``.

    ``status`` is ``killed`` or ``active`` while a quest runs, else ``available`` or ``waiting``
    from the time between quests, else ``none``. ``nextquest`` is the epoch second the next
    quest can be taken while ``waiting``, None when it is not known or not waiting.
    """
    current = quest_current(state, now)
    if current["active"]:
        return {
            "status": STATUS_KILLED if current["killed"] else STATUS_ACTIVE,
            "nextquest": None,
        }
    between = quest_between(state, now)
    if between is None:
        return {"status": STATUS_NONE, "nextquest": None}
    if between["between"] == BETWEEN_AVAILABLE:
        return {"status": STATUS_AVAILABLE, "nextquest": None}
    return {"status": STATUS_WAITING, "nextquest": between["endtime"]}


def quest_state_name(current: Mapping[str, Any]) -> str:
    """Return the published quest state of a ``quest_current`` result.

    ``active`` while the quest runs, ``killed`` from the kill of the target (the ``killed``
    action, or a status message that says the target is dead) until the quest ends, and
    ``completed`` once the comp message arrived (it stays until the next start). A failed or
    timed out quest, a quest that ended with an unknown outcome and no quest at all are ``none``.
    """
    if current.get("active"):
        return STATE_KILLED if current.get("killed") else STATE_ACTIVE
    if current.get("complete"):
        return STATE_COMPLETED
    return STATE_NONE


def same_name(left: object, right: object) -> bool:
    """Whether two area or room names are the same text, ignoring case and outer spaces.

    A name that is not text, or is empty, matches nothing.
    """
    if not isinstance(left, str) or not isinstance(right, str):
        return False
    first = left.strip().casefold()
    return first != "" and first == right.strip().casefold()


def single_match[T](items: Sequence[T]) -> T | None:
    """Return the only item, or None when there are none or several."""
    return items[0] if len(items) == 1 else None


def quest_target(
    current: Mapping[str, Any], target_room: str | None, strip: Callable[[str], str]
) -> dict[str, Any]:
    """Return the quest target: ``state``, ``mob``, ``area``, ``room`` and ``room_uid``.

    ``current`` is a ``quest_current`` result and ``target_room`` the uid of the target room,
    or None when it is not known. The names have their colour codes taken off with ``strip``;
    one that is missing or empty is None. A quest that is none of active, killed or completed
    gives an empty dict, as ``quest_values`` publishes no target for it.
    """
    state = quest_state_name(current)
    if state == STATE_NONE:
        return {}

    def clean(value: object) -> str | None:
        return strip(str(value)) or None if value else None

    return {
        "state": state,
        "mob": clean(current.get("target")),
        "area": clean(current.get("area")),
        "room": clean(current.get("room")),
        "room_uid": target_room,
    }


def quest_values(
    current: Mapping[str, Any], target_room: str | None, in_target_room: bool
) -> dict[str, Any]:
    """Return the values to publish, keyed by suffix.

    ``target_room`` is left out when it is None, so it is removed once the target is unknown.
    A quest that is none of active, killed or completed (none, failed, timed out, unknown outcome)
    publishes no ``target_room`` and a False ``in_target_room``; a completed quest keeps both,
    so an action can wait for ``state=completed`` in the old target room.
    """
    name = quest_state_name(current)
    known = name != STATE_NONE
    values: dict[str, Any] = {
        VALUE_STATE: name,
        VALUE_IN_TARGET_ROOM: bool(in_target_room and known),
    }
    if target_room is not None and known:
        values[VALUE_TARGET_ROOM] = target_room
    return values
