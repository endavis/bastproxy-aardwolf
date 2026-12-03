"""Read the ``areas keywords`` reply and merge it into the mapper's areas. No bastproxy imports."""

import re
from dataclasses import dataclass
from typing import Any

AREAS_TYPE = "mapperareas"
AREAS_COMMAND = "areas keywords"
AREAS_COMMAND_REGEX = r"^areas keywords$"
# the first line of the reply (the MUD indents it); the mudcmds hide window starts here
AREAS_START_REGEX = r"^\s*\[ Listing all areas in range \d+ to \d+ \]\s*$"
AREAS_HEADER_REGEX = r"^\s*From\s+To\s+Lock\s+(?P<fourth>\S+)\s+Area Name\s*$"
AREAS_ROW_REGEX = (
    r"^\s*(?P<from>\d+)\s+(?P<to>\d+)\s+(?:(?P<lock>\d+)\s+)?(?P<keyword>\S+)\s+(?P<name>\S.*?)\s*$"
)
AREAS_DASHES_REGEX = r"^\s*-{63}\s*$"
AREAS_END_REGEX = r"^\s*'Lock' means you cannot enter until you are that level or higher\.\s*$"
# the most lines the reader takes, counted from the first line it is given
AREAS_MAX_LINES = 600
# seconds mudcmds waits for the reply before it frees the queue
AREAS_TIMEOUT = 20
# seconds between two automatic reads
AREAS_COOLDOWN = 600
SETTING_AUTO_AREAS = "autoareas"
# the built-in trigger that sees every line
ALL_LINES_ID = "t_plugins.core.triggers_all"
AREAS_TIMEOUT_EVENT = f"cmd_{AREAS_TYPE}_timeout"
# the details keys a read adds to an area
LEVEL_KEYS = ("from", "to", "lock")

# the MUD cuts some long names; these are the full names
AREA_NAME_FIXES: dict[str, str] = {
    "The Abyssal Caverns of Sahuagi": "The Abyssal Caverns of Sahuagin",
    "The Darkside of the Fractured": "The Darkside of the Fractured Lands",
}

_START = re.compile(AREAS_START_REGEX)
_HEADER = re.compile(AREAS_HEADER_REGEX)
_ROW = re.compile(AREAS_ROW_REGEX)
_DASHES = re.compile(AREAS_DASHES_REGEX)
_END = re.compile(AREAS_END_REGEX)


@dataclass(frozen=True)
class AreaRow:
    """One line of the area list."""

    keyword: str
    name: str
    from_level: int
    to_level: int
    lock: int


def fix_area_name(name: str) -> str:
    """Return the full name for a name the MUD cut short, else the name."""
    return AREA_NAME_FIXES.get(name, name)


class AreasReader:
    """Read the reply of ``areas keywords``, one line at a time.

    Lines before the ``[ Listing all areas ...`` line are ignored but count toward the cap. Rows
    count after the header and before the dashed line. The ``'Lock' means`` line ends the read
    when the header was seen; a prompt before that fails the read unless the dashed line came.
    """

    def __init__(self) -> None:
        """Start with no read."""
        self.start()

    def start(self) -> None:
        """Forget the last read."""
        self.rows: list[AreaRow] = []
        self.ok = False
        self.reason = ""
        self.finished = False
        self._lines = 0
        self._listing = False
        self._header = False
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
            return self._fail("no areas in the reply")
        self.ok = True
        return True

    def feed(self, text: str, is_prompt: bool = False) -> bool:
        """Take a line; return True when it ended the read."""
        if self.finished:
            return False
        self._lines += 1
        if self._lines > AREAS_MAX_LINES:
            return self._fail(f"more than {AREAS_MAX_LINES} lines")
        if not self._listing:
            if not is_prompt and _START.match(text):
                self._listing = True
            return False
        if is_prompt:
            if self._dashes:
                return self._done()
            return self._fail("the reply ended before the list did")
        if not self._header:
            match = _HEADER.match(text)
            if match:
                if match.group("fourth").lower() != "keyword":
                    return self._fail(f"the fourth column is {match.group('fourth')}, not keyword")
                self._header = True
            return False
        if _END.match(text):
            return self._done()
        if self._dashes:
            return False
        if _DASHES.match(text):
            self._dashes = True
            return False
        row = _ROW.match(text)
        if row:
            self.rows.append(
                AreaRow(
                    keyword=row.group("keyword"),
                    name=fix_area_name(row.group("name")),
                    from_level=int(row.group("from")),
                    to_level=int(row.group("to")),
                    lock=int(row.group("lock") or 0),
                )
            )
        return False


def area_needs_name(area: dict[str, Any] | None) -> bool:
    """Return True when the stored area is missing or has no name."""
    return area is None or not str(area.get("name") or "").strip()


def merge_area_row(row: AreaRow, stored: dict[str, Any] | None) -> dict[str, Any]:
    """Return the ``area.add`` arguments for a row: the stored name and flags win, the details
    gain the level range."""
    stored = stored or {}
    stored_name = str(stored.get("name") or "")
    name = stored_name if stored_name.strip() else row.name
    details = dict(stored.get("details") or {})
    details.update({"from": row.from_level, "to": row.to_level, "lock": row.lock})
    return {
        "uid": row.keyword,
        "name": name,
        "flags": list(stored.get("flags") or []),
        "details": details,
    }


def keep_level_details(details: dict[str, Any], stored: dict[str, Any] | None) -> dict[str, Any]:
    """Return the details of a GMCP area with the level range of the stored area carried over."""
    kept = dict(details)
    stored_details = (stored or {}).get("details") or {}
    for key in LEVEL_KEYS:
        if key not in kept and key in stored_details:
            kept[key] = stored_details[key]
    return kept
