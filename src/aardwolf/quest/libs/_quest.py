"""Constants and the state helper of the quest plugin. No bastproxy imports."""

from collections.abc import Mapping
from typing import Any, Protocol

EVENT_GMCP_QUEST = "ev_libs.net.mud_gmcp_comm.quest"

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

# the core web plugin APIs, used by name because a plugin never imports another plugin
WEB_PROVIDER_ADD = "plugins.core.web:web.provider.add"
WEB_PROVIDER_CHANGED = "plugins.core.web:web.provider.changed.raise"
PROVIDER_CURRENT = "current"
# display hints for socket clients; the fields and the countdown are part of the view
CURRENT_HINTS: dict[str, Any] = {
    "title": "Quest",
    "open_on_change": True,
    "empty": "No quest",
}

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
        new = dict(state)
        new["finishtime"] = now
        new["outcome_unknown"] = 1
        return new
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
    if current.get("killed"):
        lines.append({"spans": builder.spans("@GTarget killed")})
    return builder.view({"type": "text", "lines": lines})
