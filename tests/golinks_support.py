"""Shared helpers for the Go column tests. Not a test module; it imports nothing from bastproxy
at import time."""

import re
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from aardwolf._libs.golinks import GoLinks


class GoTable:
    """A stand-in for table.format that pads the cells and caps the lines like the real one."""

    def __init__(self, width: int = 0) -> None:
        self.width = width  # the width of the last column; 0 is as wide as its cells

    def __call__(
        self, title: str, data: list[dict[str, str]], columns: list[dict[str, str]]
    ) -> list[str]:
        rows = [{c["key"]: c["name"] for c in columns}, *data]
        widths = [max(len(row[c["key"]]) for row in rows) for c in columns]
        if self.width:
            widths[-1] = self.width
        lines = [title]
        for row in rows:
            cells = [row[c["key"]].ljust(w) for c, w in zip(columns, widths, strict=True)]
            if self.width and cells[-1].strip() == "(w) (g)" and self.width < 7:
                blank = [" " * len(cell) for cell in cells[:-1]]
                lines.append(
                    "@G|@w " + " | ".join([*cells[:-1], "(w)".ljust(self.width)]) + " @G|@w"
                )
                lines.append("@G|@w " + " | ".join([*blank, "(g)".ljust(self.width)]) + " @G|@w")
                continue
            lines.append("@G|@w " + " | ".join(cells) + " @G|@w")
        return lines


def real_links() -> "GoLinks":
    """Return the link helpers of bastproxy."""
    from bastproxy.libs.outputlink import OutputLink, link_line

    from aardwolf._libs.golinks import GoLinks

    return GoLinks(OutputLink, link_line)


def visible(line: str) -> str:
    """Return a raw table line without its colour codes."""
    return re.sub(r"@(?:x\d{1,3}|.)", "", str(line))


def linked(lines: list[Any]) -> list[tuple[str, str, list[str]]]:
    """Every link of every line as (text, command, args)."""
    from bastproxy.libs.outputlink import LinkedText

    return [
        (a.text, a.command, list(a.args or ()))
        for line in lines
        if isinstance(line, LinkedText)
        for a in line.links
    ]
