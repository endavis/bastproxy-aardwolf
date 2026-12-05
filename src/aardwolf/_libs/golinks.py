"""A trailing Go column of walk and goto links for a table of rooms.

The statdb mob kill list and the mapper room lists share this code. A row's ``go`` cell holds
the plain text ``(w) (g)`` when the row has a real room; once ``table.format`` has laid the table
out, ``link_go_lines`` swaps that text for links that run ``client.mapper.walkto`` and
``client.mapper.goto`` with the room. A client without links sees the same aligned text.

This module imports nothing from bastproxy: the link helpers come in through ``GoLinks``.
"""

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

GO_COLUMN: dict[str, str] = {"name": "Go", "key": "go"}
GO_TEXT = "(w) (g)"
WALK_TEXT = "(w)"
GOTO_TEXT = "(g)"
WALK_COMMAND = "client.mapper.walkto"
GOTO_COMMAND = "client.mapper.goto"
# a colour code (``@x123`` or ``@G``) in a raw table line
_COLOR_CODE = re.compile(r"@(?:x\d{1,3}|.)")


@dataclass(frozen=True)
class GoLinks:
    """The link helpers of bastproxy that the Go column needs.

    Attributes:
        output_link: Makes a link from its text, command and args,
            ``bastproxy.libs.outputlink.OutputLink``.
        link_line: Builds a line with links from its parts, ``bastproxy.libs.outputlink.link_line``.
    """

    output_link: Callable[[str, str, list[str]], Any]
    link_line: Callable[..., str]


def real_room(value: object) -> int:
    """Return the room number, or 0 when it is not a real room (empty, 0, -1 or not a number)."""
    try:
        room = int(str(value).strip())
    except ValueError:
        return 0
    return room if room > 0 else 0


def go_cell(room: object) -> str:
    """Return the text of a row's ``go`` cell: the link text for a real room, else empty."""
    return GO_TEXT if real_room(room) else ""


def _go_link(line: str, room: int, links: GoLinks) -> str | None:
    """Return ``line`` with its last cell linked, or None when the last cell is not link text."""
    for text in (GO_TEXT, WALK_TEXT, GOTO_TEXT):
        start = line.rfind(text)
        if start < 0:
            continue
        end = start + len(text)
        # only padding and the table's right edge may follow the last cell
        if _COLOR_CODE.sub("", line[end:]).strip(" ") != "|":
            continue
        walk = links.output_link(WALK_TEXT, WALK_COMMAND, [str(room)])
        goto = links.output_link(GOTO_TEXT, GOTO_COMMAND, [str(room)])
        parts: dict[str, list[Any]] = {
            GO_TEXT: [walk, " ", goto],
            WALK_TEXT: [walk],
            GOTO_TEXT: [goto],
        }
        return links.link_line(line[:start], *parts[text], line[end:])
    return None


def link_go_lines(lines: list[str], rooms: Sequence[int], links: GoLinks | None) -> list[str]:
    """Make the walk and goto links of the table lines; ``rooms`` are those of the linked rows.

    A row's ``go`` cell sits in the last column, so a line whose last cell is the link text is
    one of that row's lines; the cell may be wrapped in two lines. The rows are matched with
    those lines in order. If they do not match (the table was squeezed so a cell broke inside a
    word) or there are no link helpers, the lines are returned unchanged, with no links.
    """
    if links is None:
        return lines
    out: list[str] = []
    index = 0
    walked = False
    for line in lines:
        room = rooms[index] if index < len(rooms) else 0
        linked = _go_link(line, room, links) if room else None
        if linked is None:
            out.append(line)
            continue
        out.append(linked)
        if GO_TEXT in line or (walked and GOTO_TEXT in line):
            walked = False
            index += 1
        elif WALK_TEXT in line:
            walked = True
        else:
            return lines
    if index != len(rooms) or walked:
        return lines
    return out


def go_table(
    table: Callable[[str, list[dict[str, str]], list[dict[str, str]]], list[str]],
    title: str,
    data: list[dict[str, str]],
    columns: list[dict[str, str]],
    rooms: Sequence[object],
    links: GoLinks | None,
) -> list[str]:
    """Format a table with a trailing Go column and link its rows.

    ``data`` and ``rooms`` are in the same order, one room per row. With ``links`` None the table
    is formatted as given, with no Go column. Each row gets a ``go`` cell and the rows with a
    real room get walk and goto links.
    """
    if links is None:
        return list(table(title, data, columns))
    if len(rooms) != len(data):
        raise ValueError(f"{len(rooms)} rooms for {len(data)} rows")
    rows = [{**row, GO_COLUMN["key"]: go_cell(room)} for row, room in zip(data, rooms, strict=True)]
    lines = list(table(title, rows, [*columns, GO_COLUMN]))
    return link_go_lines(lines, [r for r in map(real_room, rooms) if r], links)
