"""Constants and pure helpers of the minimap plugin. No bastproxy imports."""

from collections.abc import Callable, Sequence
from typing import Any, Protocol

# the id of the built-in trigger raised for every line, empty ones included
ALL_LINES_ID = "t_plugins.core.triggers_all"

TRIGGER_START = "minimap_start"
TRIGGER_END = "minimap_end"
MAP_START_REGEX = r"^<MAPSTART>$"
MAP_END_REGEX = r"^<MAPEND>$"
MAP_START_TAG = "<MAPSTART>"
MAP_END_TAG = "<MAPEND>"
# a block longer than this is not a map: the end tag was lost
MAX_MAP_LINES = 60

# declared here, not imported from the a102 plugin: plugins do not import plugins
API_A102_OPTION_TOGGLE = "plugins.aardwolf.a102:option.toggle"
MAP_OPTION = "MAPTAGS"
EVENT_DISCONNECT = "ev_libs.net.mud_muddisconnect"
# the room name comes from the GMCP cache; room.info raises its own event on every change
API_GMCP_VALUE = "libs.net.protocols:gmcp.value.get"
GMCP_ROOM_NAME = "room.info.name"
EVENT_GMCP_ROOM = "ev_libs.net.mud_gmcp_room.info"

# the core web plugin APIs, used by name
WEB_PROVIDER_ADD = "plugins.core.web:web.provider.add"
WEB_PROVIDER_CHANGED = "plugins.core.web:web.provider.changed.raise"
PROVIDER_MAP = "map"
# display hints for socket clients
MAP_HINTS: dict[str, Any] = {
    "title": "Map",
    "open_on_change": True,
    "empty": "No map yet",
}

SETTING_GAG = "gag"

# the core colour API that strips colour codes; the plugin passes it in, no second parser here
API_COLORCODE_STRIP = "plugins.core.colors:colorcode.strip"
# the core colour API that splits text into (raw, visible) pairs; passed in like the strip
API_COLORCODE_TO_TOKENS = "plugins.core.colors:colorcode.to.tokens"
# the player's marker in the map
MAP_MARKER = "#"
# the colour code the player's marker is drawn in (bright magenta)
MARKER_COLOR = "@M"
# the fewest lines kept above and below the marker, so the view has at least 7 lines
MIN_SIDE_LINES = 3


class _ViewBuilder(Protocol):
    """The part of the core ViewBuilder the map view uses."""

    def text(self, *lines: str) -> dict[str, Any]:
        """A text node, one line for each argument."""
        ...

    def view(
        self,
        *body: dict[str, Any],
        header: Sequence[str] | None = None,
        center: bool = False,
        header_rows: int | None = None,
    ) -> dict[str, Any]:
        """The root of a view; ``header`` lines sit above the body, ``center`` centres the body.

        ``header_rows`` asks a client for a header area exactly that many rows tall.
        """
        ...


def line_text(line: object) -> str | None:
    """Return the colour-coded text of a line, or None when the line holds no text (bytes).

    The colour-coded text already writes a literal ``@`` as ``@@``, so it is not escaped again.
    """
    text = getattr(line, "colorcoded", None)
    return text if isinstance(text, str) else None


def build_map_view(
    builder: _ViewBuilder, lines: Sequence[str], name: object = None
) -> dict[str, Any]:
    """Return the map as a view: one text line for each map line, centred in its window.

    A non-empty ``name`` (the room name, colour-coded) is the first line, above the map. It is the
    view's header, so it is outside the centred body and the map's padding. The header is always
    asked to be two rows tall (``header_rows=2``): with a missing, blank or non-text name it is an
    empty list, so the band keeps its height and the map does not shift when the name changes.
    """
    header = [name] if isinstance(name, str) and name.strip() else []
    return builder.view(builder.text(*lines), header=header, center=True, header_rows=2)


def find_marker(stripped: Sequence[str]) -> tuple[int, int] | None:
    """Return the (line, column) of the player's marker in colour-stripped lines, or None.

    The marker is the first ``#`` with a non-space neighbour on each side (``<#>``, ``[#]``,
    ``[#>``).
    """
    for row, text in enumerate(stripped):
        for col in range(1, len(text) - 1):
            if text[col] == MAP_MARKER and text[col - 1] != " " and text[col + 1] != " ":
                return row, col
    return None


def find_magenta_marker(
    lines: Sequence[str], tokens: Callable[[str], list[tuple[str, str]]]
) -> tuple[int, int] | None:
    """Return the (line, column) of the first ``#`` drawn in ``@M``, or None.

    ``tokens`` splits a line into (raw, visible) pairs: a colour code has an empty visible text and
    a raw text starting with ``@``; ``@@`` is one visible ``@``. The column counts visible chars.
    """
    for row, line in enumerate(lines):
        color = ""
        col = 0
        for raw, visible in tokens(line):
            if not visible:
                if raw.startswith("@"):
                    color = raw
                continue
            if color == MARKER_COLOR:
                index = visible.find(MAP_MARKER)
                if index != -1:
                    return row, col + index
            col += len(visible)
    return None


def center_map(
    lines: Sequence[str],
    strip: Callable[[str], str],
    tokens: Callable[[str], list[tuple[str, str]]] | None = None,
) -> list[str]:
    """Return the map lines padded so the player's marker is the centre line and column.

    ``strip`` removes the colour codes, so columns are measured on the visible text. Padding is
    added at the very start and end of a line, outside every colour code. A map with no marker is
    returned unchanged. With ``tokens`` the marker is the first ``#`` drawn in bright magenta
    (``@M``), as a room's own ``#`` is not; with none, or without ``tokens``, the neighbour rule of
    ``find_marker`` applies.
    """
    stripped = [strip(line) for line in lines]
    found = find_magenta_marker(lines, tokens) if tokens is not None else None
    if found is None:
        found = find_marker(stripped)
    if found is None:
        return list(lines)
    row, col = found
    width = max(len(text) for text in stripped)
    side = max(col, width - 1 - col)
    left = side - col
    result = [
        " " * left + line + " " * (2 * side + 1 - left - len(text))
        for line, text in zip(lines, stripped, strict=True)
    ]
    vside = max(row, len(lines) - 1 - row, MIN_SIDE_LINES)
    blank = " " * (2 * side + 1)
    return [blank] * (vside - row) + result + [blank] * (vside - (len(lines) - 1 - row))
