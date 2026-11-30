"""Constants and pure helpers of the continent grid walk. No bastproxy imports."""

from collections.abc import Collection, Iterable, Mapping
from typing import Any

Cell = tuple[int, int]

EVENT_ARGS_MODIFY = "ev_plugins.core.commands_args_modify"
# the commands of the core mapper the grid walk watches, and those that cancel it
GRID_WATCHED_COMMANDS = ("walkto", "next")
GRID_CANCEL_COMMANDS = ("walkto", "next", "goto", "resume", "stop")
GRID_GOTO_COMMAND = "goto"
GROUP_GRID = "grid"
# unverified against the live MUD; water and no-boat texts are unknown, so a timeout also counts
GRID_REFUSAL_REGEX = r"^Alas, you cannot go that way\.$"
GRID_CANDIDATES = 5
GRID_MOVE_TIMEOUT = 5.0
GRID_MAX_RESTARTS = 5
GRID_SLACK = 10
# the y axis grows downwards, as in the core map: north is (0, -1); not confirmed from stored rooms
GRID_STEPS: dict[str, Cell] = {"n": (0, -1), "s": (0, 1), "e": (1, 0), "w": (-1, 0)}
NOPORTALS_FLAG = "--noportals"


def _coordinate(value: object) -> int | None:
    """Return a stored coordinate, or None when it is not a whole number."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def grid_cell(room: Mapping[str, Any] | None) -> Cell | None:
    """Return the (x, y) of a stored room on a continent, or None for any other room."""
    if not room:
        return None
    x = _coordinate(room.get("x"))
    y = _coordinate(room.get("y"))
    if x is None or y is None:
        return None
    return (x, y)


def manhattan(a: Cell, b: Cell) -> int:
    """Return the number of grid moves between two cells."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def nearest_cells(rooms: Iterable[Mapping[str, Any]], origin: Cell, limit: int) -> list[str]:
    """Return the uids of the rooms with a cell nearest to origin, nearest first, ties by uid.

    A room on the origin cell is left out, as is a room without a cell or a uid.
    """
    found: list[tuple[int, str]] = []
    for room in rooms:
        cell = grid_cell(room)
        uid = room.get("uid")
        if cell is None or cell == origin or not isinstance(uid, str) or not uid:
            continue
        found.append((manhattan(origin, cell), uid))
    found.sort()
    return [uid for _, uid in found[: max(limit, 0)]]


def next_grid_move(cell: Cell, goal: Cell, refused: Collection[tuple[Cell, str]]) -> str | None:
    """Return the direction of the next move toward goal, x before y, skipping refused moves.

    ``refused`` holds (cell, direction) pairs. The result is None at the goal, or when every
    move toward it from this cell was refused.
    """
    dx = goal[0] - cell[0]
    dy = goal[1] - cell[1]
    options: list[str] = []
    if dx:
        options.append("e" if dx > 0 else "w")
    if dy:
        options.append("s" if dy > 0 else "n")
    for direction in options:
        if (cell, direction) not in refused:
            return direction
    return None


def step_cell(cell: Cell, direction: str) -> Cell:
    """Return the cell one move in a direction leads to."""
    dx, dy = GRID_STEPS[direction]
    return (cell[0] + dx, cell[1] + dy)


def opposite_cell(cell: Cell, direction: str) -> Cell:
    """Return the cell on the opposite side of a move, which the move should never reach."""
    dx, dy = GRID_STEPS[direction]
    return (cell[0] - dx, cell[1] - dy)


def noportals_arg(args: str) -> bool:
    """Return True when a command's argument string has -n or --noportals (or an abbreviation)."""
    for word in args.split():
        if word == "-n":
            return True
        if word.startswith("--") and len(word) > 2 and NOPORTALS_FLAG.startswith(word):
            return True
    return False


def first_positional(args: str) -> str | None:
    """Return the first word of an argument string that is not an option, or None."""
    for word in args.split():
        if not word.startswith("-"):
            return word
    return None
