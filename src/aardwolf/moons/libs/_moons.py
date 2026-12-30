"""Constants and pure helpers of the moons plugin.

The moon model, the union search and the countdown are those of ``miniwin_moons.xml`` of the
original; a moon whose position is not known is None, and ``0`` is a real position.
"""

import re
from collections.abc import Callable, Mapping, Sequence
from typing import Any, Protocol

# Copies of core's `bastproxy.libs.webview` constants: a libs module imports no bastproxy, so
# collecting its tests needs no BASTPROXY_HOME; a test checks the copies against core.
PROMPT_COLOUR_PATTERN = r"@(?:[krgybmcwDRGYBMCW]|x(?:[01][0-9]{2}|2[0-4][0-9]|25[0-5]))"
PROMPT_COLOUR_RE = re.compile(PROMPT_COLOUR_PATTERN)
MAX_WINDOW_LINES = 1000
WINDOW_POSITIONS = (
    "top_left",
    "top",
    "top_right",
    "left",
    "center",
    "right",
    "bottom_left",
    "bottom",
    "bottom_right",
)

# the trigger regexes: Aardwolf's current rise and fall lines (the original's wording is gone); the
# (ea|we) group is unused, as in the original
TRIGGER_SETTING = "moons_moonsetting"
TRIGGER_RISING = "moons_moonrising"
SETTING_REGEX = r"^You notice the (black|grey|white) moon starting to fall to the (ea|we)st\.$"
RISING_REGEX = r"^You see the (black|grey|white) moon rise in the (ea|we)st\.$"

GMCP_MODULES = ["Comm 1"]
EVENT_TICK = "ev_libs.net.mud_gmcp_comm.tick"
EVENT_CONNECT = "ev_libs.net.mud_mudconnect"
# raised by the iceage plugin when an ice age ends; the MUD connection stays open through one
EVENT_ICEAGE_PASSED = "ev_plugins.aardwolf.iceage_passed"

WEB_PROVIDER_ADD = "plugins.core.web:web.provider.add"
WEB_PROVIDER_CHANGED = "plugins.core.web:web.provider.changed.raise"
WEB_WINDOW_ACTION = "plugins.core.web:web.window.action.send"
PROVIDER_WINDOW = "window"
UNKNOWN_TEXT = "The cycle of one or more moons is unknown."
# a window that opens the first time it has data; the user's shown or hidden state stands after
MOONS_HINTS: dict[str, Any] = {"title": "Moons", "open_on_first_view": True}

# the moons in the order of the rows; the cycles and ticks up are measured on the current Aardwolf
# (the original had 50/13, 30/8 and 65/17)
MOONS: tuple[str, ...] = ("black", "grey", "white")
CYCLE: dict[str, int] = {"black": 48, "grey": 28, "white": 60}
UP: dict[str, int] = {"black": 13, "grey": 8, "white": 16}
TOOLTIPS: dict[str, str] = {"black": "Black moon", "grey": "Grey moon", "white": "White moon"}

SETTING_PLOTLENGTH = "plotlength"
SETTING_REPORTCHAN = "reportchan"
DEFAULT_PLOTLENGTH = 66
MAX_PLOTLENGTH = 80
DEFAULT_REPORTCHAN = "gt"
# the colour settings: the key of the colours mapping, the setting name, its default, its help
COLOUR_SETTINGS: dict[str, tuple[str, str, str]] = {
    "black": ("black_colour", "@x017", "the colour for the black moon"),
    "white": ("white_colour", "@W", "the colour for the white moon"),
    "grey": ("grey_colour", "@x242", "the colour for the grey moon"),
    "three": ("three_colour", "@G", "the colour for when three moons are up"),
    "three_bg": (
        "three_bg_colour",
        "",
        "the background colour (@z and a number from 000 to 255) for when three moons are up, "
        "empty for none",
    ),
}
# the window text colour of the original (gold)
TEXT_COLOUR = "@x220"
# an orange for the reset note
RESET_COLOUR = "@x214"
NOTE_COLOUR = "@G"
RESET_LINES = ["", f"{RESET_COLOUR}Moonbot reset@w", ""]
ICEAGE_NOTE = "moonbot: the ice age reset the moons"

BG_RE = re.compile(r"@z(?:[01][0-9]{2}|2[0-4][0-9]|25[0-5])")
MAX_MENU_TEXT = 128

Moons = dict[str, int | None]


class _ViewBuilder(Protocol):
    """The part of the core ViewBuilder the moons view uses."""

    def line(
        self, text: str, align: str | None = None, *, tooltip: str | None = None
    ) -> dict[str, Any]:
        """One line of text."""
        ...

    def view(
        self,
        *body: Mapping[str, Any],
        title: str | None = None,
        menu: Sequence[Mapping[str, Any]] | None = None,
        badge: str | None = None,
    ) -> dict[str, Any]:
        """The root of a view."""
        ...

    def prompt_field(
        self,
        name: str,
        label: str,
        *,
        placeholder: str | None = None,
        default: str | None = None,
        required: bool = True,
        choices: Sequence[tuple[str, str]] | None = None,
        kind: str | None = None,
    ) -> dict[str, Any]:
        """A field of a prompt."""
        ...

    def menu_item(
        self,
        label: str,
        command: str | None = None,
        args: str | Sequence[str] | None = None,
        checked: bool | None = None,
        *,
        items: Sequence[Mapping[str, Any]] | None = None,
        prompt: Sequence[Mapping[str, Any]] | None = None,
        window_action: str | None = None,
        window_value: bool | int | str | None = None,
    ) -> dict[str, Any]:
        """A window menu item, or a submenu with ``items``."""
        ...


def new_moons() -> Moons:
    """Return the moons, none of them known."""
    return dict.fromkeys(MOONS)


def all_known(now: Mapping[str, int | None]) -> bool:
    """Return True when the position of every moon is known."""
    return all(now[moon] is not None for moon in MOONS)


def is_up(moon: str, now: int, offset: int) -> bool:
    """Return True when the moon is up ``offset`` ticks after the position ``now``."""
    return (now + offset) % CYCLE[moon] < UP[moon]


def _up_all(now: Mapping[str, int | None], offset: int) -> bool:
    """Return True when every moon is up ``offset`` ticks from now; all must be known."""
    return all(is_up(moon, now[moon] or 0, offset) for moon in MOONS)


def apply_set(now: Moons, moon: str) -> tuple[bool, bool]:
    """Apply a "moon falling" line: the moon is at its last tick up.

    Returns ``(changed, lost)``; ``lost`` is True when the moon was known and elsewhere.
    """
    last = UP[moon] - 1
    current = now[moon]
    lost = current is not None and current != last
    changed = current != last
    now[moon] = last
    return changed, lost


def apply_rise(now: Moons, moon: str) -> tuple[bool, bool]:
    """Apply a "moon rising" line: the moon is at tick 0 (a known 0 is a real position)."""
    current = now[moon]
    lost = current is not None and current != 0
    changed = current != 0
    now[moon] = 0
    return changed, lost


def lost_note(moon: str) -> str:
    """Return the note for a moon that was not where it was expected."""
    return f"moonbot: lost the {moon} moon, had to reset"


def zero_moons(now: Moons) -> None:
    """Put every moon at position 0 in place, whether its position was known or not."""
    for moon in MOONS:
        now[moon] = 0


def advance(now: Moons) -> None:
    """Move every known moon one tick on; an unknown moon stays unknown."""
    for moon in MOONS:
        current = now[moon]
        if current is not None:
            now[moon] = (current + 1) % CYCLE[moon]


def next_union(now: Mapping[str, int | None]) -> tuple[int | None, int | None]:
    """Return the offset of the first tick all three moons are up and for how long, or Nones."""
    if not all_known(now):
        return None, None
    offset = 0
    while not _up_all(now, offset):
        offset += 1
    duration = 1
    while _up_all(now, offset + duration):
        duration += 1
    return offset, duration


def union_message(duration: int) -> str:
    """Return the note shown while the three moons are up."""
    return f"Three moons are up for {duration} ticks!"


def step_countdown(
    now: Mapping[str, int | None], countdown: int | None, duration: int | None
) -> tuple[int | None, int | None, int | None]:
    """Return the countdown after a tick, as ``ontick`` of the original does (moons advanced).

    Returns ``(countdown, duration, announce)``; ``announce`` is the remaining ticks of a union
    to tell the player about, or None.
    """
    announce: int | None = None
    if countdown is None or duration is None:
        countdown, duration = next_union(now)
        if countdown == 0 and duration is not None and duration > 0:
            announce = duration
        return countdown, duration, announce
    if countdown == 0:
        duration -= 1
    else:
        countdown -= 1
    if countdown == 0 and duration > 0:
        announce = duration
    elif duration == 0:
        countdown, duration = next_union(now)
    return countdown, duration, announce


def convert_ticks(ticks: int) -> str:
    """Return a number of ticks (30 seconds each) as ``1y:2d:3h:4m:30s``; 0 ticks is empty.

    The largest unit that is not zero starts the text and the units after it are all shown, as
    ``convert_ticks`` of the original does; the seconds are left out when zero.
    """
    total = ticks * 30
    if total == 0:
        return ""
    years, rest = divmod(total, 3600 * 24 * 365)
    days, rest = divmod(rest, 3600 * 24)
    hours, rest = divmod(rest, 3600)
    mins, secs = divmod(rest, 60)
    parts: list[str] = []
    if years:
        parts = [f"{years}y", f"{days}d", f"{hours}h", f"{mins}m"]
    elif days:
        parts = [f"{days}d", f"{hours}h", f"{mins}m"]
    elif hours:
        parts = [f"{hours}h", f"{mins}m"]
    elif mins:
        parts = [f"{mins}m"]
    if secs:
        parts.append(f"{secs}s")
    return ":".join(parts)


def union_line(offset: int, duration: int) -> str:
    """Return the line that says when the union is, as the window and the report show it."""
    if offset == 0:
        return f"3 moons are up for {duration} ticks ({convert_ticks(duration)})!!"
    return (
        f"Next Union in {offset} ticks ({convert_ticks(offset)}) "
        f"for {duration} ticks ({convert_ticks(duration)})."
    )


def badge_text(offset: int, duration: int, colours: Mapping[str, str]) -> str:
    """Return the title-bar badge: ``Moons: D`` in the union colours, or ``Moons: O-D``."""
    if offset == 0:
        return f"{colours['three']}{colours['three_bg']} Moons: {duration} @w"
    return f" Moons: {offset}-{duration} "


def plain_plot(now: Mapping[str, int | None], length: int) -> list[str]:
    """Return one ``[O..] moon`` line for each moon, with no colour; the moons must be known."""
    return [
        "["
        + "".join("O" if is_up(moon, now[moon] or 0, i) else "." for i in range(length + 1))
        + f"] {moon}"
        for moon in MOONS
    ]


def build_plot_lines(
    now: Mapping[str, int | None], length: int, colours: Mapping[str, str]
) -> list[tuple[str, str]]:
    """Return ``(moon, colour coded line)`` for each moon: ``length + 1`` cells in brackets.

    An ``O`` is a moon that is up in the colour of the moon; where all three are up it is in the
    union colour, on the union background when that is not empty. A ``.`` has the text colour.
    """
    result: list[tuple[str, str]] = []
    for moon in MOONS:
        cells = [f"{TEXT_COLOUR}["]
        for i in range(length + 1):
            if not is_up(moon, now[moon] or 0, i):
                cells.append(f"{TEXT_COLOUR}.")
            elif _up_all(now, i):
                cells.append(f"{colours['three']}{colours['three_bg']}O@w")
            else:
                cells.append(f"{colours[moon]}O")
        cells.append(f"{TEXT_COLOUR}]")
        result.append((moon, "".join(cells)))
    return result


def build_moons_view(
    builder: _ViewBuilder,
    now: Mapping[str, int | None],
    length: int,
    colours: Mapping[str, str],
    menu: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Return the window: the three rows and the union line, or the empty-state line."""
    if not all_known(now):
        return builder.view({"type": "text", "lines": [builder.line(UNKNOWN_TEXT)]}, menu=menu)
    lines = [
        builder.line(text, tooltip=TOOLTIPS[moon])
        for moon, text in build_plot_lines(now, length, colours)
    ]
    offset, duration = next_union(now)
    assert offset is not None
    assert duration is not None
    text = union_line(offset, duration)
    lines.append(
        builder.line(f"{colours['three']}{text}@w" if offset == 0 else f"{TEXT_COLOUR}{text}")
    )
    return builder.view(
        {"type": "text", "lines": lines},
        menu=menu,
        badge=badge_text(offset, duration, colours),
    )


def colour_error(value: object) -> str | None:
    """Return why a value is not one foreground colour code, or None (a setting validator)."""
    if isinstance(value, str) and PROMPT_COLOUR_RE.fullmatch(value):
        return None
    return "the value must be one colour code: one of krgybmcwDRGYBMCW after @, or @x000 to @x255"


def background_error(value: object) -> str | None:
    """Return why a value is not a background code or empty, or None (a setting validator)."""
    if value == "" or (isinstance(value, str) and BG_RE.fullmatch(value)):
        return None
    return "the value must be empty or a background code: @z000 to @z255"


def menu_colour(value: object, default: str) -> str:
    """Return the colour code a prompt starts on: the stored one, or the default when invalid."""
    return value if isinstance(value, str) and PROMPT_COLOUR_RE.fullmatch(value) else default


def max_lines_value(text: object) -> int | None:
    """Return the number of lines from text, or None when it is not a whole number in range."""
    if not isinstance(text, str) or not re.fullmatch(r"[0-9]{1,4}", text):
        return None
    number = int(text)
    return number if number <= MAX_WINDOW_LINES else None


def position_value(text: object) -> str | None:
    """Return the window position when it is one of the nine anchors, else None."""
    return text if isinstance(text, str) and text in WINDOW_POSITIONS else None


def position_label(position: str) -> str:
    """Return the label of an anchor in the dropdown."""
    return position.replace("_", " ").title()


def build_menu(
    builder: _ViewBuilder, cmd: Callable[[str], str], values: Mapping[str, object]
) -> list[dict[str, Any]]:
    """Return the window menu: 25 entries counting the submenu heads (core allows 32).

    ``cmd`` gives the full command of a plugin command name; ``values`` holds the stored
    colour settings by their key. A stored colour that is not a valid code starts its prompt on
    the setting's default, and an empty background has no default.
    """
    colour_items: list[dict[str, Any]] = []
    labels = {
        "black": "Black",
        "grey": "Grey",
        "white": "White",
        "three": "Three moons",
    }
    for key, label in labels.items():
        name, default, _ = COLOUR_SETTINGS[key]
        colour_items.append(
            builder.menu_item(
                label,
                cmd("set"),
                [name],
                prompt=[
                    builder.prompt_field(
                        "colour",
                        f"{label} colour",
                        kind="colour",
                        default=menu_colour(values.get(key), default),
                    )
                ],
            )
        )
    background = values.get("three_bg")
    colour_items.append(
        builder.menu_item(
            "Three moons background",
            cmd("set"),
            [COLOUR_SETTINGS["three_bg"][0]],
            prompt=[
                builder.prompt_field(
                    "background",
                    "Background code (@z000 to @z255)",
                    placeholder="@z017",
                    default=background if isinstance(background, str) and background else None,
                )
            ],
        )
    )
    commands = [
        builder.menu_item(label, cmd(name))
        for label, name in (
            ("plot", "plot"),
            ("union", "union"),
            ("print", "print"),
            ("report", "report"),
        )
    ]
    commands.append(
        builder.menu_item(
            "report to channel",
            cmd("report"),
            [],
            prompt=[builder.prompt_field("channel", "Channel")],
        )
    )
    commands.append(builder.menu_item("mreset", cmd("mreset")))
    toggles = [
        builder.menu_item(label, window_action=action)
        for label, action in (
            ("Title bar", "titlebar"),
            ("Tab line", "tabline"),
            ("Resize hotspots", "resize"),
            ("Lock", "lock"),
            ("Shade", "shade"),
            ("Shade with header", "header_shade"),
        )
    ]
    other = [
        builder.menu_item(
            "Position...",
            cmd("position"),
            [],
            prompt=[
                builder.prompt_field(
                    "position",
                    "Position",
                    choices=[(name, position_label(name)) for name in WINDOW_POSITIONS],
                )
            ],
        ),
        builder.menu_item(
            "Max lines...",
            cmd("maxlines"),
            [],
            prompt=[
                builder.prompt_field("lines", "Max lines", placeholder=f"0-{MAX_WINDOW_LINES}")
            ],
        ),
    ]
    return [
        builder.menu_item("Colours", items=colour_items),
        builder.menu_item("Commands", items=commands),
        builder.menu_item("Toggle", items=toggles),
        builder.menu_item("Other", items=other),
        builder.menu_item("Reset", cmd("defaults")),
        builder.menu_item("Help", cmd("help")),
    ]
