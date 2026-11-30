"""Assumed exits on the continent grids: the uid formula and the provider data. Pure.

A continent area numbers its cells ``base + y * width + x``. The plugin derives ``base`` and
``width`` from the stored rooms, builds an immutable snapshot and gives the core path search a
provider that reads only that snapshot (it runs in a worker thread). No bastproxy imports.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from ._grid import GRID_STEPS, grid_cell

UNEXPLORED = "-1"


@dataclass(frozen=True)
class ContinentRoom:
    """A stored continent room: its numeric uid, area and cell."""

    uid: int
    area: str
    x: int
    y: int


@dataclass(frozen=True)
class ContinentGrid:
    """The uid formula of one continent area, and the box of cells known for it."""

    area: str
    base: int
    width: int
    min_x: int
    max_x: int
    min_y: int
    max_y: int

    def uid_of(self, x: int, y: int) -> int:
        """Return the uid of a cell."""
        return self.base + y * self.width + x

    @property
    def span(self) -> tuple[int, int]:
        """Return the lowest and highest uid the box can hold."""
        return (self.uid_of(self.min_x, self.min_y), self.uid_of(self.max_x, self.max_y))

    def cell_of(self, uid: int) -> tuple[int, int] | None:
        """Return the cell of a uid inside the box, or None."""
        row = (uid - self.base - self.min_x) // self.width
        column = uid - self.base - row * self.width
        if not (self.min_y <= row <= self.max_y and self.min_x <= column <= self.max_x):
            return None
        return (column, row)


@dataclass(frozen=True)
class StoredExits:
    """The plain directions a stored room has an exit in, and those still unexplored."""

    known: frozenset[str] = frozenset()
    unexplored: frozenset[str] = frozenset()


@dataclass(frozen=True)
class ContinentSnapshot:
    """What a path search reads: the accepted grids, stored cells, and impassable cells."""

    grids: tuple[ContinentGrid, ...] = ()
    stored: Mapping[str, StoredExits] | None = None
    impassable: frozenset[str] = frozenset()


def _whole(value: str) -> int | None:
    """Return the number a plain digit string holds, or None."""
    if not (value.isascii() and value.isdecimal()):
        return None
    return int(value)


def continent_room(room: Mapping[str, Any] | None) -> ContinentRoom | None:
    """Return the continent room a stored room dict is, or None.

    It needs a numeric uid, an area and whole-number coordinates.
    """
    cell = grid_cell(room)
    if room is None or cell is None:
        return None
    uid = room.get("uid")
    area = room.get("area")
    if not isinstance(uid, str) or not isinstance(area, str) or not area:
        return None
    number = _whole(uid)
    if number is None:
        return None
    return ContinentRoom(number, area, cell[0], cell[1])


def derive_grid(area: str, rooms: Iterable[ContinentRoom]) -> ContinentGrid | None:
    """Derive the uid formula of an area from its stored rooms, or None when it does not fit.

    The lowest uid is the reference; the first room on another row gives the width. Every room
    must fit the formula and the stored columns must be narrower than the width.
    """
    ordered = sorted(rooms, key=lambda r: r.uid)
    if not ordered:
        return None
    ref = ordered[0]
    width: int | None = None
    for room in ordered:
        if room.y != ref.y:
            offset = (room.uid - ref.uid) - (room.x - ref.x)
            rows = room.y - ref.y
            if offset % rows:
                return None
            width = offset // rows
            break
    if width is None or width <= 0:
        return None
    base = ref.uid - ref.y * width - ref.x
    if any(base + r.y * width + r.x != r.uid for r in ordered):
        return None
    min_x = min(r.x for r in ordered)
    max_x = max(r.x for r in ordered)
    if max_x - min_x >= width:
        return None
    return ContinentGrid(
        area,
        base,
        width,
        min_x,
        max_x,
        min(r.y for r in ordered),
        max(r.y for r in ordered),
    )


def _plain_exits(exits: Mapping[str, str] | None) -> StoredExits:
    """Return the n/s/e/w directions of a room's exits (direction to touid)."""
    if not exits:
        return StoredExits()
    known = frozenset(d for d in exits if d in GRID_STEPS)
    return StoredExits(known, frozenset(d for d in known if exits[d] == UNEXPLORED))


def build_snapshot(
    rooms: Iterable[ContinentRoom], exits: Mapping[str, Mapping[str, str]]
) -> ContinentSnapshot:
    """Build the snapshot: derive each area's grid, drop areas whose uid spans overlap.

    ``exits`` maps a room uid to its exits as direction to touid.
    """
    by_area: dict[str, list[ContinentRoom]] = {}
    for room in rooms:
        by_area.setdefault(room.area, []).append(room)
    derived = [
        (grid, members)
        for area, members in sorted(by_area.items())
        if (grid := derive_grid(area, members)) is not None
    ]
    accepted: list[tuple[ContinentGrid, list[ContinentRoom]]] = []
    for grid, members in derived:
        low, high = grid.span
        overlaps = any(
            other is not grid and low <= other.span[1] and other.span[0] <= high
            for other, _ in derived
        )
        if not overlaps:
            accepted.append((grid, members))
    stored: dict[str, StoredExits] = {}
    for _, members in accepted:
        for room in members:
            stored[str(room.uid)] = _plain_exits(exits.get(str(room.uid)))
    grids = tuple(grid for grid, _ in accepted)
    return ContinentSnapshot(grids, stored, _impassable(grids, stored))


def _impassable(
    grids: tuple[ContinentGrid, ...], stored: Mapping[str, StoredExits]
) -> frozenset[str]:
    """Return the unstored cells a stored room has no exit toward (a documented heuristic)."""
    found: set[str] = set()
    for grid in grids:
        low, high = grid.span
        for uid, room_exits in stored.items():
            number = int(uid)
            cell = grid.cell_of(number) if low <= number <= high else None
            if cell is None or not room_exits.known:
                continue
            for direction, (dx, dy) in GRID_STEPS.items():
                if direction in room_exits.known:
                    continue
                nx, ny = cell[0] + dx, cell[1] + dy
                if not (grid.min_x <= nx <= grid.max_x and grid.min_y <= ny <= grid.max_y):
                    continue
                other = str(grid.uid_of(nx, ny))
                if other not in stored:
                    found.add(other)
    return frozenset(found)


def assumed_exits(snapshot: ContinentSnapshot, uid: str) -> list[dict[str, Any]]:
    """Return the assumed exits from a uid as ``{"dir", "touid"}`` dicts.

    A uid outside every grid box has none. A stored room offers only the directions its stored
    exit leaves unexplored. Cells outside the box and impassable cells are not offered.
    """
    number = _whole(uid)
    if number is None:
        return []
    stored = snapshot.stored or {}
    for grid in snapshot.grids:
        cell = grid.cell_of(number)
        if cell is None:
            continue
        here = stored.get(uid)
        directions = sorted(GRID_STEPS) if here is None else sorted(here.unexplored)
        result: list[dict[str, Any]] = []
        for direction in directions:
            dx, dy = GRID_STEPS[direction]
            nx, ny = cell[0] + dx, cell[1] + dy
            if not (grid.min_x <= nx <= grid.max_x and grid.min_y <= ny <= grid.max_y):
                continue
            target = str(grid.uid_of(nx, ny))
            if target in snapshot.impassable:
                continue
            result.append({"dir": direction, "touid": target})
        return result
    return []


class ContinentIndex:
    """The continent rooms and their exits, kept by the plugin; builds snapshots on demand."""

    def __init__(self) -> None:
        """Start empty."""
        self._rooms: dict[str, ContinentRoom] = {}
        self._exits: dict[str, dict[str, str]] = {}
        self._version = 0
        self._built = -1
        self._snapshot = ContinentSnapshot()

    def set_room(self, room: ContinentRoom, exits: Mapping[str, str]) -> None:
        """Add a room or replace it, with its exits as direction to touid."""
        self._rooms[str(room.uid)] = room
        self._exits[str(room.uid)] = dict(exits)
        self._version += 1

    def discard(self, uid: str) -> None:
        """Forget a room."""
        if self._rooms.pop(uid, None) is not None:
            self._exits.pop(uid, None)
            self._version += 1

    def snapshot(self) -> ContinentSnapshot:
        """Return the snapshot, rebuilt only when the index changed since the last one."""
        if self._built != self._version:
            self._snapshot = build_snapshot(self._rooms.values(), self._exits)
            self._built = self._version
        return self._snapshot
