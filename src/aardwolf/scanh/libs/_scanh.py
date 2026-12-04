"""Constants and pure helpers of the scan highlight plugin. No bastproxy imports."""

import re
from collections.abc import Callable, Mapping, Sequence
from typing import NamedTuple

GROUP_SCAN = "scan"

TRIGGER_START = "scanh_start"
TRIGGER_END = "scanh_end"
TRIGGER_LINE = "scanh_line"
SCAN_START_REGEX = r"^\{scan\}$"
SCAN_END_REGEX = r"^\{/scan\}$"
SCAN_LINE_REGEX = r"^ "

# declared here, not imported from the cp, gq and quest plugins: plugins do not import plugins
EVENT_CP_MOBSLEFT = "ev_plugins.aardwolf.cp_mobsleft"
EVENT_CP_COMP = "ev_plugins.aardwolf.cp_comp"
EVENT_CP_FAILED = "ev_plugins.aardwolf.cp_failed"
EVENT_GQ_MOBSLEFT = "ev_plugins.aardwolf.gq_mobsleft"
EVENT_GQ_DONE = "ev_plugins.aardwolf.gq_done"
EVENT_GQ_WON = "ev_plugins.aardwolf.gq_won"
EVENT_GQ_COMPLETED = "ev_plugins.aardwolf.gq_completed"
EVENT_GQ_CANCELLED = "ev_plugins.aardwolf.gq_cancelled"
EVENT_QUEST_START = "ev_plugins.aardwolf.quest_start"
EVENT_QUEST_KILLED = "ev_plugins.aardwolf.quest_killed"
EVENT_QUEST_COMP = "ev_plugins.aardwolf.quest_comp"
EVENT_QUEST_FAILED = "ev_plugins.aardwolf.quest_failed"
EVENT_QUEST_RESET = "ev_plugins.aardwolf.quest_reset"
EVENT_DISCONNECT = "ev_libs.net.mud_muddisconnect"

API_A102_TAG_TOGGLE = "plugins.aardwolf.a102:tag.toggle"
SCAN_TAG = "SCAN"
CP_MOBS_API = "plugins.aardwolf.cp:mobs.left.get"
CP_ONCP_API = "plugins.aardwolf.cp:oncp"
GMCP_VALUE_API = "libs.net.protocols:gmcp.value.get"
GMCP_ZONE = "room.info.zone"
GMCP_AREA = "room.area"
MAPPER_AREA_GET_API = "plugins.client.mapper:area.get"
MAPPER_AREA_LIST_API = "plugins.client.mapper:area.list"
MAPPER_ROOM_LIST_API = "plugins.client.mapper:room.list"


_PREFIX_RE = re.compile(r"(?:\s|-|\([^)]*\)|\[[^\]]*\])*")


class Source(NamedTuple):
    """A source of scan targets: its key, its tag and the names of its colour settings."""

    key: str
    tag: str
    textsetting: str
    backsetting: str


# the order is the order of the tags and of the colours
SOURCES: tuple[Source, ...] = (
    Source("cp", "CP", "cptextcolor", "cpbackcolor"),
    Source("gq", "GQ", "gqtextcolor", "gqbackcolor"),
    Source("quest", "Quest", "questtextcolor", "questbackcolor"),
)

# (name, default, help)
SETTINGS: tuple[tuple[str, str, str], ...] = (
    ("cpbackcolor", "@z14", "the background color for cp mobs"),
    ("gqbackcolor", "@z9", "the background color for gq mobs"),
    ("questbackcolor", "@z13", "the background color for quest mobs"),
    ("cptextcolor", "@x0", "the text color for cp mobs"),
    ("gqtextcolor", "@x0", "the text color for gq mobs"),
    ("questtextcolor", "@x0", "the text color for quest mobs"),
)


def normalise(text: object) -> str:
    """Return the text stripped and case-folded, for comparing names; "" for None."""
    if text is None:
        return ""
    return str(text).strip().casefold()


def mob_targets(mobs: object, location_key: str = "location") -> list[tuple[str, str]]:
    """Return (lower-cased name, normalised location) of mob dicts; skip the empty names.

    The name comes from nocolorname or name; a missing location is "".
    """
    targets: list[tuple[str, str]] = []
    if not isinstance(mobs, Sequence) or isinstance(mobs, str):
        return targets
    for mob in mobs:
        if not isinstance(mob, dict):
            continue
        name = str(mob.get("nocolorname") or mob.get("name") or "").lower().strip()
        if name:
            targets.append((name, normalise(mob.get(location_key))))
    return targets


def mob_names(mobs: object) -> list[str]:
    """Return the lower-cased names of mob dicts, from nocolorname or name; skip the empty."""
    return [name for name, _ in mob_targets(mobs)]


def area_name_set(areas: object) -> set[str]:
    """Return the normalised, non-empty names of area dicts."""
    names: set[str] = set()
    if not isinstance(areas, Sequence) or isinstance(areas, str):
        return names
    for area in areas:
        if isinstance(area, dict):
            name = normalise(area.get("name"))
            if name:
                names.add(name)
    return names


def room_area_uids(rooms: object, location: str) -> set[str]:
    """Return the area uids of the rooms whose normalised name equals the location.

    The room list matches a part of a name, so the rooms are filtered for the exact name.
    """
    uids: set[str] = set()
    wanted = normalise(location)
    if not wanted or not isinstance(rooms, Sequence) or isinstance(rooms, str):
        return uids
    for room in rooms:
        if isinstance(room, dict) and normalise(room.get("name")) == wanted:
            uids.add(str(room.get("area")))
    return uids


def targets_in_area(
    targets: Mapping[str, Sequence[tuple[str, str]]],
    area: str | None,
    resolve: Callable[[str, str], str | None],
) -> dict[str, list[str]]:
    """Return the target names of each source that can be in the area.

    ``resolve(source, location)`` gives the normalised area name of a location, or None when it
    cannot tell. An unknown area, an empty location and an unresolved one keep the name; a
    location that resolves to another area drops it. A name at several locations is kept when
    any of them passes, once, in order.
    """
    result: dict[str, list[str]] = {}
    for source, pairs in targets.items():
        names: list[str] = []
        for name, location in pairs:
            if name in names:
                continue
            if area is None or not location:
                names.append(name)
                continue
            resolved = resolve(source, location)
            if resolved is None or resolved == area:
                names.append(name)
        result[source] = names
    return result


def name_ends_line(line: str, name: str) -> bool:
    """Return True when the line is the name, with only a dash and flag groups before it.

    The line and the name are lower-cased and stripped. The line must end with the name, and the
    text before the name must be empty once whitespace, dashes and ``(...)`` or ``[...]`` flag
    groups are removed, so ``- (Hostile) a big rat`` matches ``a big rat`` but ``- baby a big rat``
    does not. An empty name never matches.
    """
    text = line.lower().strip()
    wanted = name.lower().strip()
    if not wanted or not text.endswith(wanted):
        return False
    return _PREFIX_RE.fullmatch(text[: len(text) - len(wanted)]) is not None


def matching_sources(line: str, targets: Mapping[str, Sequence[str]]) -> list[Source]:
    """Return the sources with a target the line ends with, in the order of SOURCES."""
    return [
        source
        for source in SOURCES
        if any(name_ends_line(line, name) for name in targets.get(source.key, ()))
    ]


def highlight(escaped_line: str, sources: Sequence[Source], textcolor: str, backcolor: str) -> str:
    """Return the line in the colours, followed by the tag of each source."""
    tags = " ".join(f"({source.tag})" for source in sources)
    return f"{textcolor}{backcolor}{escaped_line} - {tags}@x"
