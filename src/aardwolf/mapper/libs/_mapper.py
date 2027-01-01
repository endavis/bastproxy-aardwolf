"""Constants and helpers of the mapper plugin. No bastproxy imports."""

import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol
from urllib.parse import urlencode

MAPPER = "plugins.client.mapper"
EVENT_GMCP_ROOM = "ev_libs.net.mud_gmcp_room.info"
EVENT_GMCP_AREA = "ev_libs.net.mud_gmcp_room.area"
EVENT_GMCP_STATUS = "ev_libs.net.mud_gmcp_char.status"
EVENT_MOVE_ROOM = "ev_plugins.aardwolf.move_room"
EVENT_ROOM_MISMATCH = "ev_plugins.client.mapper_room_mismatch"
EVENT_DISCONNECT = "ev_libs.net.mud_muddisconnect"
EVENT_WALK_FAILED = "ev_plugins.client.mapper_walk_failed"
EVENT_WALK_STEP = "ev_plugins.client.mapper_walk_step"
EVENT_WALK_DONE = "ev_plugins.client.mapper_walk_done"
EVENT_WALK_STARTED = "ev_plugins.client.mapper_walk_started"
EVENT_TRAVEL_STOPPED = "ev_plugins.client.mapper_travel_stopped"
EVENT_ROOM_CHANGED = "ev_plugins.client.mapper_room_changed"
EVENT_MAP_CHANGED = "ev_plugins.client.mapper_map_changed"
GMCP_ROOM = "room.info"
GMCP_LEVEL = "char.status.level"
GMCP_TIER = "char.base.tier"
GMCP_STATE = "char.status.state"
# the char.status state of a character that is running
STATE_RUNNING = 12
NOPORTAL_REGEX = r"^Magic walls bounce you back\.$"
# door lines, read only while a walk is walking; the first two can be cleared by opening the door
DOOR_CLOSED_REGEX = r"^The (?P<door>.+) is closed\.$"
DOOR_WARDS_REGEX = r"^Magical wards around the (?P<door>.+) bounce you back\.$"
DOOR_LOCKED_KEY_REGEX = r"^The (?P<door>.+) is locked and you do not have a key\.$"
DOOR_LOCKED_OTHER_REGEX = r"^The (?P<door>.+) is locked from the other side\.$"
# the exits tag, as in `{exits}[ Exits: (east) west ]`; a closed exit is in parentheses
EXITS_REGEX = r"^\{exits\}\[ Exits: (?P<exits>.*?) ?\]$"
GROUP_DOORS = "doors"
REFUSAL_CLOSED = "closed"
REFUSAL_BLOCKED = "blocked"
# the skills plugin is a soft dependency, used by name and only when it exists
API_SKILL_IS_AFFECTED = "plugins.aardwolf.skills:skill.is.affected"
SKILL_PASS_DOOR = "pass door"  # nosec B105  # a skill name, not a password
DIRECTION_LETTERS = {
    "north": "n",
    "south": "s",
    "east": "e",
    "west": "w",
    "up": "u",
    "down": "d",
}
NORECALL_REGEX = r"^You cannot (recall|return home) from this room\."
# the direction of an exit from * that uses a portal item, followed by the item serial
PORTAL_PREFIX = "eqportal:"
# the file in the plugin data directory with the destinations learned by portal item name
PORTAL_FILE = "portals.txt"
PORTAL_NAMES = "names"
PORTAL_MIGRATED = "migrated"
# the events of the eq plugin the mapper listens to, by name
EVENT_EQ_PORTALS_CARRIED_CHANGED = "ev_plugins.aardwolf.eq_portals_carried_changed"
EVENT_EQ_PORTAL_USED = "ev_plugins.aardwolf.eq_portal_used"
# the eq plugin is a soft dependency: its APIs are used by name, and only when they exist
API_EQ_ITEM_GET = "plugins.aardwolf.eq:item.get"
API_EQ_PORTAL_USE = "plugins.aardwolf.eq:portal.use"
API_EQ_PORTAL_RESTORE = "plugins.aardwolf.eq:portal.restore"
API_EQ_ITEM_UNEQUIP = "plugins.aardwolf.eq:item.unequip"
API_EQ_PORTAL_LIST_CARRIED = "plugins.aardwolf.eq:portal.list.carried"
API_EQ = (
    API_EQ_ITEM_GET,
    API_EQ_PORTAL_LIST_CARRIED,
    API_EQ_PORTAL_USE,
    API_EQ_PORTAL_RESTORE,
)
FLAG_NOPORTAL = "noportal"
FLAG_NORECALL = "norecall"
# mirrors the core mapper's IGNORE_EXITS_FLAG, which a plugin cannot import
FLAG_IGNORE_EXITS = "ignoreexits"
MAZE_DETAIL = "maze"
# core's published-value APIs
STATE_VALUE_SET = "libs.state:state.value.set"
STATE_VALUE_REMOVE = "libs.state:state.value.remove"
# the values published for the current room, as suffixes of the plugin's namespace
VALUE_ROOM_UID = "room.uid"
# value suffix -> the room detail item that makes it true
ROOM_VALUE_DETAILS: dict[str, str] = {
    "room.is_shop": "shop",
    "room.is_bank": "bank",
    "room.is_healer": "healer",
    "room.is_trainer": "trainer",
    "room.is_questor": "questor",
    "room.is_pk": "pk",
    "room.is_graffiti": "graffiti",
    "room.is_maze": MAZE_DETAIL,
}
# value suffix -> the room flag that makes it true
ROOM_VALUE_FLAGS: dict[str, str] = {
    "room.is_noportal": FLAG_NOPORTAL,
    "room.is_norecall": FLAG_NORECALL,
}
PLAIN_DIRECTIONS = ("n", "s", "e", "w", "u", "d")
DIRECTION_WORDS = {
    "north": "n",
    "south": "s",
    "east": "e",
    "west": "w",
    "up": "u",
    "down": "d",
}
ANYWHERE = ("*", "**")
UNKNOWN_UID = "-1"
DEFAULT_LEVEL = 201
DEFAULT_TIER = 0
TIER_LEVELS = 10
SEARCHES: dict[str, tuple[str, ...]] = {
    "shops": ("shop", "bank"),
    "train": ("trainer",),
    "quest": ("questor",),
}
COMMAND_SEPARATOR = ";"
WAIT_REGEX = r"^wait\((\d*\.?\d+)\)$"
WAIT_PREFIX_REGEX = r"^wait\(.*\)$"
CEXIT_TIMEOUT = 5
CEXIT_MIN_TIMEOUT = 2
CEXIT_MAX_TIMEOUT = 40
# the name of the setting that defaults to CEXIT_TIMEOUT
SETTING_CEXIT_TIMEOUT = "cexittimeout"
MAX_WAIT = 40
# seconds an item portal has to bring a new room
PORTAL_ARRIVAL_TIMEOUT = 5.0
RECALL_COMMANDS = ("recall", "home", "hom")
IMPORT_SLICE = 0.05
# most rows of one map.batch.add call; mirrors the core mapper's BATCH_LIMIT, which a plugin
# cannot import, and a call over it is refused
IMPORT_BATCH = 1000
WEB_ROUTE_ADD = "plugins.core.web:web.route.add"
WEB_ROUTE_REMOVE = "plugins.core.web:web.route.remove"
# the pages of the core client mapper that a room or area cell links to
CORE_ROOM_PAGE = "/client/mapper/room"
CORE_AREA_PAGE = "/client/mapper/area"
PLACE_KINDS = (*SEARCHES, "notes")
# room detail item -> the marker drawn in the room box on the core area map; the order of this
# table is the order of a room's markers, and every marker is distinct
ROOM_MARKERS: dict[str, str] = {
    "shop": "$",
    "bank": "B",
    "healer": "H",
    "trainer": "T",
    "questor": "Q",
    "pk": "P",
    "graffiti": "G",
}
# room detail items that name what a room is, in the order the first one found is the room's kind
ROOM_KINDS: tuple[str, ...] = ("shop", "healer", "guild", "trainer", "questor", "bank", "safe")
# Aardwolf terrain -> map colour. They are chosen to be close to the MUSHclient mapper's where
# known and are otherwise reasonable picks, not sourced from a reference.
TERRAIN_COLORS: dict[str, str] = {
    "air": "#87ceeb",
    "cave": "#6b5b4b",
    "city": "#a9a9a9",
    "desert": "#e6c875",
    "dungeon": "#4b4b5a",
    "field": "#9acd32",
    "forest": "#228b22",
    "hills": "#8f9f5f",
    "inside": "#c8b89a",
    "jungle": "#006400",
    "lava": "#ff4500",
    "mountain": "#8b7d7b",
    "road": "#d2b48c",
    "sand": "#f0e68c",
    "shore": "#e0d0a0",
    "swamp": "#556b2f",
    "underwater": "#1e5aa0",
    "water": "#4169e1",
}
# longest `area` query value a page accepts; a real area id is far shorter
MAX_AREA_ARG = 100
PORTAL_COLUMNS: list[dict[str, str]] = [
    {"name": "number", "label": "#", "type": "int", "long": "Portal number"},
    {"name": "kind", "label": "Kind", "type": "text"},
    {"name": "area", "label": "Area", "type": "text"},
    {"name": "name", "label": "Name", "type": "text"},
    {"name": "to", "label": "To", "type": "text", "long": "Destination room"},
    {"name": "command", "label": "Command", "type": "text"},
    {"name": "level", "label": "Level", "type": "int", "long": "Required level"},
]
CEXIT_COLUMNS: list[dict[str, str]] = [
    {"name": "uid", "label": "Room", "type": "text"},
    {"name": "name", "label": "Name", "type": "text"},
    {"name": "area", "label": "Area", "type": "text"},
    {"name": "command", "label": "Command", "type": "text"},
    {"name": "to", "label": "To", "type": "text", "long": "Destination room"},
    {"name": "level", "label": "Level", "type": "int", "long": "Required level"},
]
PLACE_COLUMNS: list[dict[str, str]] = [
    {"name": "uid", "label": "Room", "type": "text"},
    {"name": "name", "label": "Name", "type": "text"},
    {"name": "area", "label": "Area", "type": "text"},
    {"name": "found", "label": "Found", "type": "text"},
]

# the column lists of the text tables: the header of a column and the key of its cell
PLACE_TEXT_COLUMNS: list[dict[str, str]] = [
    {"name": "uid", "key": "uid"},
    {"name": "name", "key": "name"},
    {"name": "area", "key": "area"},
    {"name": "found", "key": "found"},
]
CEXIT_TEXT_COLUMNS: list[dict[str, str]] = [
    {"name": "uid", "key": "uid"},
    {"name": "name", "key": "name"},
    {"name": "area", "key": "area"},
    {"name": "command", "key": "command"},
    {"name": "to", "key": "to"},
    {"name": "level", "key": "level"},
]
EXIT_TEXT_COLUMNS: list[dict[str, str]] = [
    {"name": "exit", "key": "exit"},
    {"name": "to", "key": "to"},
    {"name": "level", "key": "level"},
]
DOOR_TEXT_COLUMNS: list[dict[str, str]] = [
    {"name": "exit", "key": "exit"},
    {"name": "to", "key": "to"},
    {"name": "warded", "key": "warded"},
]
PORTAL_TEXT_COLUMNS: list[dict[str, str]] = [
    {"name": "#", "key": "number"},
    {"name": "kind", "key": "kind"},
    {"name": "area", "key": "area"},
    {"name": "name", "key": "name"},
    {"name": "to", "key": "to"},
    {"name": "command", "key": "command"},
    {"name": "level", "key": "level"},
]


def to_int(value: object) -> int:
    """Return a value as an int, or 0 when it is missing or not numeric."""
    if isinstance(value, (bool, int, float, str, bytes)):
        try:
            return int(value)
        except (ValueError, OverflowError):
            return 0
    return 0


def _maybe_int(value: object) -> int | None:
    """Return a value as an int, or None when it is not numeric."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str, bytes)):
        return None
    try:
        return int(value)
    except (ValueError, OverflowError):
        return None


def is_running(state: object) -> bool | None:
    """Return whether a char.status state is running, or None when it is missing or not numeric."""
    number = _maybe_int(state)
    if number is None:
        return None
    return number == STATE_RUNNING


def room_uid(info: object) -> str | None:
    """Return the uid of a room.info message, or None for a nomap room or a bad message."""
    if not isinstance(info, dict):
        return None
    num = _maybe_int(info.get("num"))
    if num is None or num in (0, -1):
        return None
    return str(num)


def room_unmappable(info: object) -> bool:
    """Return True when a room.info message says the room has no number (``num`` 0 or -1)."""
    if not isinstance(info, dict):
        return False
    return _maybe_int(info.get("num")) in (0, -1)


def _exit_uid(value: object) -> str:
    """Return the uid of an exit target; anything not a real room is unexplored."""
    num = _maybe_int(value)
    if num is None or num in (0, -1):
        return UNKNOWN_UID
    return str(num)


def room_from_gmcp(info: Mapping[str, Any], name: str, flags: list[str]) -> dict[str, Any]:
    """Return the core room dict of a room.info message; name is already stripped of colours."""
    coord = info.get("coord")
    coord = coord if isinstance(coord, dict) else {}
    exits = info.get("exits")
    exits = exits if isinstance(exits, dict) else {}
    # Only a continent (cont == 1) has real coordinates; other rooms share their area's.
    on_continent = coord.get("cont") == 1
    room_flags = list(flags)
    # A maze room's exits change by design, so the core mapper must not compare or hold them.
    if FLAG_IGNORE_EXITS not in room_flags and detail_matches(
        {"details": info.get("details")}, [MAZE_DETAIL]
    ):
        room_flags.append(FLAG_IGNORE_EXITS)
    return {
        "uid": room_uid(info),
        "name": name,
        "area": info.get("zone"),
        "terrain": info.get("terrain"),
        "x": _maybe_int(coord.get("x")) if on_continent else None,
        "y": _maybe_int(coord.get("y")) if on_continent else None,
        "z": 0,
        "details": {
            "details": info.get("details"),
            "coord_id": coord.get("id"),
            "cont": coord.get("cont"),
        },
        "flags": room_flags,
        "exits": {str(direction): _exit_uid(value) for direction, value in exits.items()},
    }


def room_values(room: object) -> dict[str, Any]:
    """Return the values to publish for a room, keyed by suffix, from a core room dict.

    ``room`` is the dict given to ``room.add``: its ``uid``, the comma separated
    ``details["details"]`` text and its ``flags``. The uid is a text and each other value a
    bool. Anything that is not a dict with a uid gives an empty dict.
    """
    if not isinstance(room, dict) or room.get("uid") in (None, ""):
        return {}
    flags = room.get("flags")
    flag_list = flags if isinstance(flags, list | tuple) else []
    values: dict[str, Any] = {VALUE_ROOM_UID: str(room["uid"])}
    for suffix, detail in ROOM_VALUE_DETAILS.items():
        values[suffix] = bool(detail_matches(room.get("details"), [detail]))
    for suffix, flag in ROOM_VALUE_FLAGS.items():
        values[suffix] = flag in flag_list
    return values


def area_from_gmcp(data: object) -> dict[str, Any] | None:
    """Return the area.add keyword arguments of a room.area message, or None."""
    if not isinstance(data, dict):
        return None
    uid = data.get("id")
    if uid is None or str(uid) == "":
        return None
    flags = data.get("flags")
    flag_list = [f.strip() for f in flags.split(",") if f.strip()] if isinstance(flags, str) else []
    return {
        "uid": str(uid),
        "name": str(data.get("name", "")),
        "flags": flag_list,
        "details": {k: v for k, v in data.items() if k not in ("id", "name", "flags")},
    }


def serial_arg(text: object) -> int | None:
    """Return the serial a portal command names: a single word of digits above 0, else None."""
    if not isinstance(text, str):
        return None
    word = text.strip()
    if not (word.isascii() and word.isdecimal()):
        return None
    serial = int(word)
    return serial if serial > 0 else None


def portal_marker(serial: int) -> str:
    """Return the exit direction that stands for the portal item with this serial."""
    return f"{PORTAL_PREFIX}{serial}"


def portal_serial(direction: object) -> int | None:
    """Return the serial of an item portal direction, or None for any other direction."""
    if not isinstance(direction, str) or not direction.startswith(PORTAL_PREFIX):
        return None
    return serial_arg(direction[len(PORTAL_PREFIX) :])


def portal_requirement(serial: int, level: int) -> dict[str, Any]:
    """Return the requirement of an item portal; the level is left out when 0 or less.

    The serial rides in the requirement because the core mapper asks the requirement
    callback only for an exit that has one.
    """
    requirement: dict[str, Any] = {"serial": serial}
    if level > 0:
        requirement["level"] = level
    return requirement


def portal_exit_changes(
    records: Mapping[str, Mapping[str, Any]],
    carried: Iterable[Mapping[str, Any]],
    exits: Iterable[Mapping[str, Any]],
) -> tuple[list[dict[str, Any]], list[tuple[str, str]]]:
    """Return the item portal exits to add and the ones to remove, as (fromuid, dir) pairs.

    ``records`` maps an item name to ``{"touid", "level"}``, the level only when it was set by
    hand. ``carried`` holds ``{serial, name, level}`` per carried portal, ``exits`` the exits
    now stored from ``*`` and ``**``; only the ones with an item portal direction count. Each
    carried portal whose name has a record gets an exit from ``*`` to the room, with the record's
    level or else the item's. An exit already as wanted is left alone.
    """
    wanted: dict[tuple[str, str], dict[str, Any]] = {}
    for item in carried:
        record = records.get(str(item.get("name")))
        serial = to_int(item.get("serial"))
        if record is None or not record.get("touid") or serial <= 0:
            continue
        level = to_int(record["level"]) if "level" in record else to_int(item.get("level"))
        exit_dict = {
            "fromuid": ANYWHERE[0],
            "dir": portal_marker(serial),
            "touid": str(record["touid"]),
            "cost": 1,
            "requirement": portal_requirement(serial, level),
        }
        wanted[(ANYWHERE[0], portal_marker(serial))] = exit_dict
    stored = {
        (str(e.get("fromuid")), str(e.get("dir"))): e
        for e in exits
        if portal_serial(e.get("dir")) is not None
    }
    remove = [key for key in stored if key not in wanted]
    add = []
    for key, exit_dict in wanted.items():
        old = stored.get(key)
        if old is None or any(old.get(f) != exit_dict[f] for f in exit_dict):
            add.append(exit_dict)
    return add, remove


DOOR_KEY = "door"
WARDED_KEY = "warded"


def door_flags(requirement: object) -> tuple[bool, bool]:
    """Return (door, warded) from an exit requirement; both False when it holds neither."""
    if not isinstance(requirement, dict):
        return False, False
    warded = requirement.get(WARDED_KEY) is True
    return requirement.get(DOOR_KEY) is True or warded, warded


def with_door(requirement: object, *, warded: bool = False) -> dict[str, Any] | None:
    """Return a copy of the requirement flagged as a door, or None when nothing changes.

    None also covers a requirement that is neither a dict nor None: it is left alone.
    """
    if requirement is not None and not isinstance(requirement, dict):
        return None
    current_door, current_warded = door_flags(requirement)
    if current_door and (current_warded or not warded):
        return None
    updated: dict[str, Any] = dict(requirement) if isinstance(requirement, dict) else {}
    updated[DOOR_KEY] = True
    if warded:
        updated[WARDED_KEY] = True
    return updated


def keep_door_flags(new: Mapping[str, Any] | None, old: object) -> dict[str, Any] | None:
    """Return the new requirement with the door and warded flags of the old one kept."""
    if not isinstance(old, dict):
        return None if new is None else dict(new)
    merged: dict[str, Any] = dict(new) if new else {}
    for key in (DOOR_KEY, WARDED_KEY):
        if old.get(key) is True:
            merged[key] = True
    return merged or None


def requirement_allowed(
    requirement: object,
    exit_dict: Mapping[str, Any],
    level: int | None,
    tier: int | None,
) -> bool:
    """Return True when a character of this level and tier may use the exit."""
    if not isinstance(requirement, dict):
        return False
    wanted: list[int] = []
    for key in ("level", "tier"):
        value = requirement.get(key, 0)
        if isinstance(value, bool) or not isinstance(value, int):
            return False
        wanted.append(value)
    wanted_level, wanted_tier = wanted
    have_tier = DEFAULT_TIER if tier is None else tier
    have_level = DEFAULT_LEVEL if level is None else level
    if exit_dict.get("fromuid") in ANYWHERE:
        have_level += TIER_LEVELS * have_tier
    return have_tier >= wanted_tier and have_level >= wanted_level


def _run_command(run: list[str]) -> str:
    """Return the command that walks plain directions: one direction, or a `run` speedwalk."""
    if len(run) == 1:
        return run[0]
    body = ""
    index = 0
    while index < len(run):
        end = index
        while end < len(run) and run[end] == run[index]:
            end += 1
        count = end - index
        body += (str(count) if count > 1 else "") + run[index]
        index = end
    return f"run {body}"


def split_command(text: str) -> list[str | float]:
    """Split a command on `;` into commands and waits; a `wait(N)` becomes the float N.

    This is the lenient form used when walking: a segment that is not a valid wait is sent
    as text, empty segments are dropped, and a wait over MAX_WAIT is capped.
    """
    parts: list[str | float] = []
    for segment in text.split(COMMAND_SEPARATOR):
        segment = segment.strip()
        if not segment:
            continue
        match = re.match(WAIT_REGEX, segment, re.IGNORECASE)
        if match:
            parts.append(min(float(match.group(1)), float(MAX_WAIT)))
        else:
            parts.append(segment)
    return parts


def parse_command(text: str) -> list[str | float] | None:
    """Split a command for storing; None for an empty command or a bad wait.

    A bad wait is any `wait(...)` segment that is not a number over 0 and at most MAX_WAIT.
    """
    parts = split_command(text)
    if not parts:
        return None
    for segment in text.split(COMMAND_SEPARATOR):
        segment = segment.strip()
        if not re.match(WAIT_PREFIX_REGEX, segment, re.IGNORECASE):
            continue
        match = re.match(WAIT_REGEX, segment, re.IGNORECASE)
        if match is None or not 0 < float(match.group(1)) <= MAX_WAIT:
            return None
    return parts


def total_wait(parts: Iterable[str | float]) -> float:
    """Return the seconds a split command waits in total."""
    return sum(part for part in parts if isinstance(part, float))


def command_chunks(parts: Iterable[str | float]) -> list[tuple[float, list[str]]]:
    """Group commands into (delay seconds, commands) chunks; each wait starts a new chunk."""
    chunks: list[tuple[float, list[str]]] = []
    delay = 0.0
    commands: list[str] = []
    seen = False
    for part in parts:
        seen = True
        if isinstance(part, float):
            chunks.append((delay, commands))
            delay, commands = part, []
        else:
            commands.append(part)
    if seen:
        chunks.append((delay, commands))
    return chunks


def movement_chunks(steps: list[dict[str, Any]]) -> list[tuple[float, list[str]]]:
    """Turn walk steps into (delay seconds, commands) chunks.

    Plain directions are joined into `run` speedwalks. Any other direction is split on `;`,
    and each `wait(N)` starts a chunk that is sent N seconds after the one before it.
    """
    parts: list[str | float] = []
    run: list[str] = []
    for step in steps:
        direction = str(step.get("dir", ""))
        if direction in PLAIN_DIRECTIONS and step.get("fromuid") not in ANYWHERE:
            run.append(direction)
            continue
        if run:
            parts.append(_run_command(run))
            run.clear()
        parts.extend(split_command(direction))
    if run:
        parts.append(_run_command(run))
    return command_chunks(parts)


@dataclass(frozen=True)
class PortalStep:
    """A walk step that uses the portal item with this serial.

    `touid` is the room the portal leads to. `entry` is the room the step before it leads to,
    None when the portal is the first step. Either is None when it is not known.
    """

    serial: int
    touid: str | None = None
    entry: str | None = None


def _step_touid(step: Mapping[str, Any]) -> str | None:
    """Return the room a walk step leads to, or None when it is not known."""
    touid = step.get("touid")
    return None if touid is None or str(touid) == UNKNOWN_UID else str(touid)


def step_portal_serial(step: Mapping[str, Any]) -> int | None:
    """Return the serial of the item portal a walk step uses, or None for any other step."""
    return portal_serial(step.get("dir")) if step.get("fromuid") in ANYWHERE else None


def step_has_wait(step: Mapping[str, Any]) -> bool:
    """Return True when the step's command has a `wait(N)` part, even one of 0 seconds."""
    return any(isinstance(part, float) for part in split_command(str(step.get("dir", ""))))


def movement_plan(
    steps: list[dict[str, Any]],
    before: Mapping[tuple[str, str], list[str]] | None = None,
) -> list[tuple[float, list[str]] | PortalStep]:
    """Turn walk steps into (delay seconds, commands) chunks and the portal item steps.

    The steps between two item portals are turned into chunks as `movement_chunks` does.
    `before` maps (str(fromuid), str(dir)) to commands sent in a chunk of their own just
    before that step; with None the plan is the same as without it.
    """
    plan: list[tuple[float, list[str]] | PortalStep] = []
    segment: list[dict[str, Any]] = []
    entry: str | None = None
    for step in steps:
        touid = _step_touid(step)
        serial = step_portal_serial(step)
        if serial is None:
            extra = before.get((str(step.get("fromuid")), str(step.get("dir")))) if before else None
            if extra:
                plan.extend(movement_chunks(segment))
                segment = []
                plan.append((0.0, list(extra)))
            segment.append(step)
            entry = touid
            continue
        plan.extend(movement_chunks(segment))
        segment = []
        plan.append(PortalStep(serial, touid, entry))
        entry = touid
    plan.extend(movement_chunks(segment))
    return plan


def steps_to_commands(steps: list[dict[str, Any]]) -> list[str]:
    """Turn walk steps into commands, joining plain directions into `run` speedwalks.

    The waits of a custom exit are left out; `movement_chunks` keeps them.
    """
    return [command for _, commands in movement_chunks(steps) for command in commands]


def is_cexit(exit_dict: Mapping[str, Any]) -> bool:
    """Return True for a custom exit: not a plain direction and not a portal or recall."""
    return exit_dict.get("fromuid") not in ANYWHERE and exit_dict.get("dir") not in PLAIN_DIRECTIONS


def requirement_level(requirement: object) -> int:
    """Return the level of an exit requirement for display; 0 when it has none."""
    if not isinstance(requirement, dict):
        return 0
    return to_int(requirement.get("level"))


def is_recall_command(command: str) -> bool:
    """Return True when a portal command is the recall command."""
    return command.strip().lower() in RECALL_COMMANDS


def portal_sort_key(portal: Mapping[str, Any], room: Mapping[str, Any] | None) -> tuple[Any, ...]:
    """Return the sort key of a portal: the area of its room, the room number, the command."""
    area = str(room.get("area") or "") if room else ""
    touid = str(portal.get("touid"))
    return (area, to_int(touid), touid, str(portal.get("dir")))


def resolve_portal(portals: Sequence[Mapping[str, Any]], ref: str) -> Mapping[str, Any] | None:
    """Return the portal a `#N` number or an exact command names, or None."""
    ref = ref.strip()
    if ref.startswith("#"):
        number = _maybe_int(ref[1:])
        if number is None or not 1 <= number <= len(portals):
            return None
        return portals[number - 1]
    for portal in portals:
        if portal.get("dir") == ref:
            return portal
    return None


def _pair(value: object) -> tuple[object, object] | None:
    """Return an (old, new) pair, or None when the value is not one."""
    if isinstance(value, (tuple, list)) and len(value) == 2:
        return value[0], value[1]
    return None


def _shown(value: object, escape: Callable[[str], str]) -> str:
    """Return a value as client text: None is ``none``, anything else is escaped."""
    return "none" if value is None else escape(str(value))


def mismatch_lines(
    uid: str, differences: Mapping[str, Any], escape: Callable[[str], str] = str
) -> list[str]:
    """Return the client lines that report a room mismatch.

    ``differences`` is the core mapper's ``room_mismatch`` payload. A malformed entry is
    ignored, since the payload comes from another plugin. ``escape`` makes a value safe to show.
    """
    lines = [f"Mapper: room {uid} differs from the map"]
    for key in ("name", "terrain", "x", "y", "z"):
        pair = _pair(differences.get(key))
        if pair:
            lines.append(f"  {key}: {_shown(pair[0], escape)} -> {_shown(pair[1], escape)}")
    details = differences.get("details")
    if isinstance(details, Mapping):
        for key, value in details.items():
            pair = _pair(value)
            if pair:
                lines.append(
                    f"  details {escape(str(key))}: "
                    f"{_shown(pair[0], escape)} -> {_shown(pair[1], escape)}"
                )
    area = _pair(differences.get("area"))
    if area:
        lines.append(f"  area {_shown(area[0], escape)} -> {_shown(area[1], escape)}")
    held_exit = False
    exits = differences.get("exits")
    if isinstance(exits, Mapping):
        for direction, value in exits.items():
            pair = _pair(value)
            if pair:
                held_exit = held_exit or pair[0] is not None
                lines.append(
                    f"  exit {escape(str(direction))}: "
                    f"{_shown(pair[0], escape)} -> {_shown(pair[1], escape)}"
                )
    if area or held_exit:
        lines.append(f"  to accept the held changes: #bp.client.mapper.accept {uid}")
    if area:
        lines.append(f"  to drop the old area: #bp.client.mapper.purge -a {area[0]}")
    if held_exit:
        lines.append(f"  if this room's exits vary: #bp.client.mapper.ignoreexits {uid}")
    return lines


def detail_matches(details: object, wanted: Iterable[str]) -> list[str]:
    """Return the capitalised items of a room's detail list that are in wanted.

    The detail list is the comma separated ``details["details"]`` text; items are compared
    stripped and lowercased. Anything that is not a dict with a text value matches nothing.
    """
    if not isinstance(details, dict):
        return []
    text = details.get("details")
    if not isinstance(text, str):
        return []
    wanted_set = {w.lower() for w in wanted}
    items = (item.strip().lower() for item in text.split(","))
    return [item.capitalize() for item in items if item in wanted_set]


def room_markers(room: object) -> list[str]:
    """Return the markers of a room, one per notable detail, in ROOM_MARKERS order.

    The details are those of ``room["details"]`` (see ``detail_matches``). A room without a
    notable detail, or that is not a dict, gives an empty list.
    """
    if not isinstance(room, dict):
        return []
    found = {item.lower() for item in detail_matches(room.get("details"), ROOM_MARKERS)}
    return [marker for detail, marker in ROOM_MARKERS.items() if detail in found]


def room_kind(room: object) -> str | None:
    """Return the kind of a room: the first ROOM_KINDS item its details hold, else None.

    The details are those of ``room["details"]`` (see ``detail_matches``). A room without a
    kind detail, or that is not a dict, has no kind.
    """
    if not isinstance(room, dict):
        return None
    found = {item.lower() for item in detail_matches(room.get("details"), ROOM_KINDS)}
    return next((kind for kind in ROOM_KINDS if kind in found), None)


def table_data(
    columns: Sequence[Mapping[str, str]], rows: Iterable[Sequence[str]]
) -> list[dict[str, str]]:
    """Return the row tuples as dicts keyed by the ``key`` of each column, in row order.

    A row with more or fewer cells than there are columns raises ``ValueError``.
    """
    keys = [column["key"] for column in columns]
    return [dict(zip(keys, row, strict=True)) for row in rows]


class WebTableQuery(Protocol):
    """The part of the core web plugin's table query that the pages read."""

    @property
    def sort(self) -> str | None:
        """The column to sort by."""

    @property
    def descending(self) -> bool:
        """True for a descending sort."""

    @property
    def filters(self) -> Mapping[str, str | int | float]:
        """The column filters."""

    @property
    def offset(self) -> int:
        """The rows before the page."""

    @property
    def count(self) -> int:
        """The rows of a page."""


class WebRequest(Protocol):
    """The part of the core web plugin's request that the pages read."""

    @property
    def query(self) -> Mapping[str, str]:
        """The first value of each query key."""

    @property
    def table(self) -> WebTableQuery | None:
        """The validated table query of a table route."""


def room_link(uid: str, text: str) -> dict[str, str]:
    """Return a link cell to the core mapper page of a room; `text` is already escaped."""
    return {"text": text, "href": f"{CORE_ROOM_PAGE}?{urlencode({'uid': uid})}"}


def area_link(uid: str, text: str) -> dict[str, str]:
    """Return a link cell to the core mapper page of an area; `text` is already escaped."""
    return {"text": text, "href": f"{CORE_AREA_PAGE}?{urlencode({'uid': uid})}"}


def area_arg(value: str) -> str | None:
    """Return the `area` query value as an area id, `here` when empty, None when too long."""
    area = value.strip().lower()
    if len(area) > MAX_AREA_ARG:
        return None
    return area or "here"


def _cell_text(cell: object) -> str:
    """Return the text of a cell: the text of a link cell, else the cell as a string."""
    if isinstance(cell, Mapping):
        return str(cell.get("text", ""))
    return str(cell)


def _cell_key(cell: object, kind: str) -> tuple[int, int, str]:
    """Return the sort key of a cell: a number by value, a text of digits (a room number) by
    value before other text, other text by lower case."""
    shown = _cell_text(cell)
    if kind == "int":
        return (0, to_int(cell), "")
    if shown.isascii() and shown.isdigit():
        return (0, int(shown), "")
    return (1, 0, shown.casefold())


def _cell_matches(cell: object, kind: str, wanted: str | int | float) -> bool:
    """Return True when a cell passes a column filter: a number is equal, text is contained."""
    if kind == "text":
        return str(wanted).casefold() in _cell_text(cell).casefold()
    return to_int(cell) == wanted


def table_view(
    rows: Sequence[Sequence[object]],
    columns: Sequence[Mapping[str, str]],
    *,
    sort: str | None,
    descending: bool,
    filters: Mapping[str, str | int | float],
    offset: int,
    count: int,
) -> tuple[list[Sequence[object]], int]:
    """Filter, sort and page rows; return the page and the number of rows that match.

    A link cell is read by its text. The sort is stable, also when descending.
    """
    kinds = {column["name"]: column["type"] for column in columns}
    index = {column["name"]: place for place, column in enumerate(columns)}
    kept = [
        row
        for row in rows
        if all(
            _cell_matches(row[index[name]], kinds[name], wanted) for name, wanted in filters.items()
        )
    ]
    if sort is not None:
        place, kind = index[sort], kinds[sort]
        kept.sort(key=lambda row: _cell_key(row[place], kind), reverse=descending)
    return list(kept[offset : offset + count]), len(kept)


def closed_directions(exits: object) -> frozenset[str]:
    """Return the plain directions shown in parentheses in the text of an exits tag.

    `(east) west` gives {"e"}. A word that is not a plain direction is ignored.
    """
    if not isinstance(exits, str):
        return frozenset()
    found: set[str] = set()
    for match in re.finditer(r"\((?P<name>[^()\s]+)\)", exits):
        letter = DIRECTION_LETTERS.get(match.group("name").lower())
        if letter is not None:
            found.add(letter)
    return frozenset(found)


def exit_directions(exits: object) -> frozenset[str]:
    """Return every plain direction an exits tag text lists, open or closed (in parentheses).

    `(east) west` gives {"e", "w"}. A word that is not a plain direction is ignored.
    """
    if not isinstance(exits, str):
        return frozenset()
    found: set[str] = set()
    for word in re.findall(r"[^()\s\[\],]+", exits):
        letter = DIRECTION_LETTERS.get(word.lower())
        if letter is not None:
            found.add(letter)
    return frozenset(found)


def plain_exit_directions(exits: Iterable[Mapping[str, Any]]) -> frozenset[str]:
    """Return the plain directions of a room's stored exits."""
    return frozenset(str(e["dir"]) for e in exits if e.get("dir") in PLAIN_DIRECTIONS)


def direction_letter(command: object) -> str | None:
    """Return the plain direction letter a command is, or None when it is not a bare direction.

    A letter (n s e w u d) or a word (north south east west up down) counts, in any case.
    """
    if not isinstance(command, str):
        return None
    word = command.strip().lower()
    if word in PLAIN_DIRECTIONS:
        return word
    return DIRECTION_WORDS.get(word)


def door_direction(step: Mapping[str, Any] | None) -> str | None:
    """Return the direction of a walk step a door can be opened in, else None.

    Only a plain direction, or its word, from a real room counts; a custom exit or a portal
    does not. The result is always the plain letter.
    """
    if not step:
        return None
    if step.get("fromuid") in ANYWHERE:
        return None
    return direction_letter(step.get("dir"))


def open_command(direction: str) -> str:
    """Return the command that opens the door in a plain direction."""
    return f"open {direction}"


def route_step(route: Sequence[Mapping[str, Any]], uid: object) -> Mapping[str, Any] | None:
    """Return the first route step a door can be opened in that leaves room uid, else None."""
    for step in route:
        if step.get("fromuid") == uid and door_direction(step) is not None:
            return step
    return None
