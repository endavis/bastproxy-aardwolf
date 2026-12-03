"""Constants and pure helpers of the minimap plugin. No bastproxy imports."""

from collections.abc import Sequence
from typing import Any, Protocol

GROUP_MAP = "map"

TRIGGER_START = "minimap_start"
TRIGGER_LINE = "minimap_line"
TRIGGER_END = "minimap_end"
MAP_START_REGEX = r"^<MAPSTART>$"
MAP_END_REGEX = r"^<MAPEND>$"
# any line except the two tags
MAP_LINE_REGEX = r"^(?!<MAPSTART>$|<MAPEND>$).*$"
# a block longer than this is not a map: the end tag was lost
MAX_MAP_LINES = 60

# declared here, not imported from the a102 plugin: plugins do not import plugins
API_A102_OPTION_TOGGLE = "plugins.aardwolf.a102:option.toggle"
MAP_OPTION = "MAPTAGS"
EVENT_DISCONNECT = "ev_libs.net.mud_muddisconnect"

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


class _ViewBuilder(Protocol):
    """The part of the core ViewBuilder the map view uses."""

    def text(self, *lines: str) -> dict[str, Any]:
        """A text node, one line for each argument."""
        ...

    def view(self, *body: dict[str, Any]) -> dict[str, Any]:
        """The root of a view."""
        ...


def line_text(line: object) -> str | None:
    """Return the colour-coded text of a line, or None when the line holds no text (bytes).

    The colour-coded text already writes a literal ``@`` as ``@@``, so it is not escaped again.
    """
    text = getattr(line, "colorcoded", None)
    return text if isinstance(text, str) else None


def build_map_view(builder: _ViewBuilder, lines: Sequence[str]) -> dict[str, Any]:
    """Return the map as a view: one text line for each map line."""
    return builder.view(builder.text(*lines))
