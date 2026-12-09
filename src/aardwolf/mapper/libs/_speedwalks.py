"""Read the ``speedwalks`` reply, store routes and split them into steps. No bastproxy imports."""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from ._areas import fix_area_name

SPEEDWALKS_TYPE = "mapperspeedwalks"
SPEEDWALKS_COMMAND = "speedwalks"
SPEEDWALKS_COMMAND_REGEX = r"^speedwalks$"
# the first line of the reply (the MUD centres it); the mudcmds hide window starts here
SPEEDWALKS_START_REGEX = r"^\s*Directions from Aylor recall\s*$"
SPEEDWALKS_HEADER_REGEX = r"^\s*Area Name\s+Speedwalk\s*$"
SPEEDWALKS_DASHES_REGEX = r"^\s*-{30}\s+-+\s*$"
# the most lines the reader takes, counted from the first line it is given
SPEEDWALKS_MAX_LINES = 600
# seconds mudcmds waits for the reply before it frees the queue
SPEEDWALKS_TIMEOUT = 20
SPEEDWALKS_TIMEOUT_EVENT = f"cmd_{SPEEDWALKS_TYPE}_timeout"
# the file in the plugin data directory with the routes, and the key they are kept under
SPEEDWALKS_FILE = "speedwalks.txt"
SPEEDWALKS_ENTRIES = "entries"
# a row is the area name in this many characters, two spaces, then the route
NAME_WIDTH = 30
ROW_GAP = "  "
# the Aylor recall room on the owner's map; the mapper has no other source for it
AYLOR_RECALL_UID = "32418"
# seconds the walk to the Aylor recall room may take before the speedwalk gives up
SPEEDWALK_RECALL_TIMEOUT = 20.0
# the most one number in a run may repeat a step
MAX_RUN_COUNT = 99
SPEEDWALK_TEXT_COLUMNS: list[dict[str, str]] = [
    {"name": "area", "key": "area"},
    {"name": "name", "key": "name"},
    {"name": "route", "key": "route"},
]

STEP_MOVE = "move"
STEP_DOOR = "door"
STEP_OTHER = "other"

_START = re.compile(SPEEDWALKS_START_REGEX)
_HEADER = re.compile(SPEEDWALKS_HEADER_REGEX)
_DASHES = re.compile(SPEEDWALKS_DASHES_REGEX)
_RUN_SEGMENT = re.compile(r"^run\s+\S", re.IGNORECASE)
_RUN = re.compile(r"^run\s+(?P<body>\S+)$", re.IGNORECASE)
_RUN_BODY = re.compile(r"^(?:\d*[nsewud])+$", re.IGNORECASE)
_RUN_TOKEN = re.compile(r"(\d*)([nsewud])", re.IGNORECASE)
_DOOR = re.compile(r"^(?:open|op)\s+\S+$", re.IGNORECASE)
_DIRECTIONS = {
    "n": "n",
    "s": "s",
    "e": "e",
    "w": "w",
    "u": "u",
    "d": "d",
    "north": "n",
    "south": "s",
    "east": "e",
    "west": "w",
    "up": "u",
    "down": "d",
}


@dataclass(frozen=True)
class SpeedwalkRow:
    """One row of the reply: the area name and the text next to it."""

    name: str
    text: str


@dataclass(frozen=True)
class Speedwalk:
    """What is stored for one row.

    ``key`` is the area keyword when the name matched one area, else the name, with ``#1``,
    ``#2`` ... after a name the reply lists more than once. ``route`` is None for a row that
    is a note.
    """

    key: str
    name: str
    keyword: str | None
    route: tuple[str, ...] | None
    note: str

    def to_dict(self) -> dict[str, Any]:
        """Return the form that is stored."""
        return {
            "name": self.name,
            "keyword": self.keyword,
            "route": list(self.route) if self.route is not None else None,
            "note": self.note,
        }

    @classmethod
    def from_dict(cls, key: str, data: Mapping[str, Any]) -> "Speedwalk":
        """Return an entry from its stored form."""
        route = data.get("route")
        keyword = data.get("keyword")
        return cls(
            key=key,
            name=str(data.get("name") or ""),
            keyword=str(keyword) if keyword is not None else None,
            route=tuple(str(part) for part in route) if isinstance(route, list) else None,
            note=str(data.get("note") or ""),
        )

    def text(self) -> str:
        """Return the route joined with ``;``, or the note."""
        return "; ".join(self.route) if self.route is not None else self.note


@dataclass(frozen=True)
class Step:
    """One command of a route: a move, a door command or any other command."""

    kind: str
    command: str


class SpeedwalksReader:
    """Read the reply of ``speedwalks``, one line at a time.

    Lines before the ``Directions from Aylor recall`` line are ignored but count toward the cap.
    Then come the column header and the dashed line; every line after the dashes is a row until
    a line that is not one (blank) or a prompt. A prompt before the dashes fails the read.
    """

    def __init__(self) -> None:
        """Start with no read."""
        self.start()

    def start(self) -> None:
        """Forget the last read."""
        self.rows: list[SpeedwalkRow] = []
        self.ok = False
        self.reason = ""
        self.finished = False
        self._lines = 0
        self._listing = False
        self._dashes = False

    def _fail(self, reason: str) -> bool:
        """End the read as failed."""
        self.finished = True
        self.ok = False
        self.reason = reason
        return True

    def _done(self) -> bool:
        """End the read, as ok when it found rows."""
        self.finished = True
        if not self.rows:
            return self._fail("no speedwalks in the reply")
        self.ok = True
        return True

    def feed(self, text: str, is_prompt: bool = False) -> bool:
        """Take a line; return True when it ended the read."""
        if self.finished:
            return False
        self._lines += 1
        if self._lines > SPEEDWALKS_MAX_LINES:
            return self._fail(f"more than {SPEEDWALKS_MAX_LINES} lines")
        if not self._listing:
            if not is_prompt and _START.match(text):
                self._listing = True
            return False
        if is_prompt:
            if self._dashes:
                return self._done()
            return self._fail("the reply ended before the list did")
        if not self._dashes:
            if _DASHES.match(text):
                self._dashes = True
            elif not _HEADER.match(text) and text.strip():
                return self._fail("the column header or the dashed line is missing")
            return False
        row = parse_row(text)
        if row is None:
            return self._done()
        self.rows.append(row)
        return False


def parse_row(text: str) -> SpeedwalkRow | None:
    """Return the row of a line, or None for a line that is not one (blank, or no gap)."""
    text = text.rstrip()
    if not text.strip():
        return None
    if len(text) <= NAME_WIDTH:
        return SpeedwalkRow(text.strip(), "")
    if text[NAME_WIDTH : NAME_WIDTH + len(ROW_GAP)] != ROW_GAP:
        return None
    return SpeedwalkRow(text[:NAME_WIDTH].strip(), text[NAME_WIDTH:].strip())


def split_route(text: str) -> list[str]:
    """Split a route on ``;``; each command is stripped and empty ones are dropped."""
    return [part.strip() for part in text.split(";") if part.strip()]


def classify(text: str) -> tuple[tuple[str, ...] | None, str]:
    """Return (route, note) for the text next to an area.

    It is a route when one of its commands is a ``run``; anything else is a note.
    """
    parts = split_route(text)
    if any(_RUN_SEGMENT.match(part) for part in parts):
        return tuple(parts), ""
    return None, text.strip()


def expand_route(route: Sequence[str]) -> list[Step] | None:
    """Turn a route into single steps, or None when a ``run`` cannot be read.

    ``run 2s8e`` becomes ten moves. ``open n`` and ``op n`` are door steps, a bare direction is a
    move, and anything else (``sleep``, ``enter hole``) is an other step.
    """
    steps: list[Step] = []
    for part in route:
        run = _RUN.match(part)
        if run is None and _RUN_SEGMENT.match(part):
            return None
        if run is not None:
            body = run.group("body")
            if not _RUN_BODY.match(body):
                return None
            for count, letter in _RUN_TOKEN.findall(body):
                repeat = int(count) if count else 1
                if repeat > MAX_RUN_COUNT:
                    return None
                steps.extend(Step(STEP_MOVE, letter.lower()) for _ in range(repeat))
        elif part.lower() in _DIRECTIONS:
            steps.append(Step(STEP_MOVE, _DIRECTIONS[part.lower()]))
        elif _DOOR.match(part):
            steps.append(Step(STEP_DOOR, part))
        else:
            steps.append(Step(STEP_OTHER, part))
    return steps or None


def match_rows(rows: Sequence[SpeedwalkRow], areas: Mapping[str, str]) -> list[Speedwalk]:
    """Return an entry for each row, keyed by the area keyword of its name.

    ``areas`` maps keyword to name. A name that one row has and one area has is stored under
    the keyword. Any other name, listed twice (``The School of Horror``), listed once but
    shared by areas, or unknown, is stored under the name, with ``#1``, ``#2`` ... after a
    repeated one, and no keyword.
    """
    by_name: dict[str, list[str]] = {}
    for area_keyword, area_name in areas.items():
        by_name.setdefault(fix_area_name(area_name).casefold(), []).append(area_keyword)
    names = [fix_area_name(row.name) for row in rows]
    totals: dict[str, int] = {}
    for name in names:
        totals[name.casefold()] = totals.get(name.casefold(), 0) + 1
    seen: dict[str, int] = {}
    entries: list[Speedwalk] = []
    for row, name in zip(rows, names, strict=True):
        folded = name.casefold()
        route, note = classify(row.text)
        keywords = by_name.get(folded, [])
        keyword: str | None = None
        key = name
        if totals[folded] > 1:
            seen[folded] = seen.get(folded, 0) + 1
            key = f"{name}#{seen[folded]}"
        elif len(keywords) == 1:
            keyword = keywords[0]
            key = keyword
        entries.append(Speedwalk(key, name, keyword, route, note))
    return entries


def lookup(entries: Mapping[str, Speedwalk], ref: str) -> Speedwalk | None:
    """Return the entry a key, keyword or name points at, or None.

    The key is tried first, then the name, then a part of a name that only one entry has.
    """
    wanted = ref.strip().casefold()
    if not wanted:
        return None
    for entry in entries.values():
        if entry.key.casefold() == wanted or (entry.keyword or "").casefold() == wanted:
            return entry
    named = [entry for entry in entries.values() if entry.name.casefold() == wanted]
    if len(named) == 1:
        return named[0]
    partial = [entry for entry in entries.values() if wanted in entry.name.casefold()]
    return partial[0] if len(partial) == 1 and not named else None


def filter_entries(entries: Mapping[str, Speedwalk], part: str) -> list[Speedwalk]:
    """Return the entries whose key or name has the text, in name order."""
    wanted = part.strip().casefold()
    found = [
        entry
        for entry in entries.values()
        if not wanted or wanted in entry.key.casefold() or wanted in entry.name.casefold()
    ]
    return sorted(found, key=lambda entry: (entry.name.casefold(), entry.key))
