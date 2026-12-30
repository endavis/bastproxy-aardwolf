"""Aardwolf moons plugin: track the three moons and show their timers in a window."""

from collections.abc import Callable
from typing import Any

from bastproxy.libs.logger import get_logger
from bastproxy.libs.records import (
    NetworkData,
    NetworkDataLine,
    SendDataDirectlyToClient,
    SendDataDirectlyToMud,
)
from bastproxy.libs.webview import ViewBuilder
from bastproxy.plugins._baseplugin import BasePlugin, RegisterPluginHook
from bastproxy.plugins.core.commands import AddArgument, AddCommand, AddParser, CommandResult
from bastproxy.plugins.core.events import RegisterToEvent

from aardwolf._libs.validate import int_validator

from ..libs import (
    COLOUR_SETTINGS,
    DEFAULT_PLOTLENGTH,
    DEFAULT_REPORTCHAN,
    EVENT_CONNECT,
    EVENT_ICEAGE_PASSED,
    EVENT_TICK,
    GMCP_MODULES,
    ICEAGE_NOTE,
    MAX_PLOTLENGTH,
    MOONS,
    MOONS_HINTS,
    NOTE_COLOUR,
    PROVIDER_WINDOW,
    RESET_LINES,
    RISING_REGEX,
    SETTING_PLOTLENGTH,
    SETTING_REGEX,
    SETTING_REPORTCHAN,
    TRIGGER_RISING,
    TRIGGER_SETTING,
    UNKNOWN_TEXT,
    WEB_PROVIDER_ADD,
    WEB_PROVIDER_CHANGED,
    WEB_WINDOW_ACTION,
    Moons,
    advance,
    all_known,
    apply_rise,
    apply_set,
    background_error,
    build_menu,
    build_moons_view,
    colour_error,
    lost_note,
    max_lines_value,
    new_moons,
    next_union,
    plain_plot,
    position_value,
    step_countdown,
    union_line,
    union_message,
    zero_moons,
)

GROUP = "Moons"


class MoonsPlugin(BasePlugin):
    """Follow the moons of the MUD and offer their timers as a web view."""

    @RegisterPluginHook("__init__")
    def _phook_init_plugin(self) -> None:
        """Start with no moon known."""
        self.now: Moons = new_moons()
        self.countdown: int | None = None
        self.countdowndur: int | None = None
        self._topic: str | None = None
        self._web_providers: set[str] = set()
        # the moon state survives a plugin reload; a proxy restart or a new session forgets it
        self.attributes_to_save_on_reload = ["now", "countdown", "countdowndur"]

    @RegisterPluginHook("after_load")
    def _phook_initialize(self) -> None:
        """Add the settings, ask for the Comm module, add the triggers and the provider."""
        add = self.api("plugins.core.settings:setting.add")
        add(
            self.plugin_id,
            SETTING_PLOTLENGTH,
            DEFAULT_PLOTLENGTH,
            int,
            "the length of the moon plot",
            validator=int_validator(0, MAX_PLOTLENGTH),
        )
        add(
            self.plugin_id,
            SETTING_REPORTCHAN,
            DEFAULT_REPORTCHAN,
            str,
            "the default channel to report the moons to",
        )
        for key, (name, default, text) in COLOUR_SETTINGS.items():
            add(
                self.plugin_id,
                name,
                default,
                str,
                text,
                nocolor=True,
                validator=background_error if key == "three_bg" else colour_error,
            )
        self.api("libs.net.protocols:gmcp.modules.add")(GMCP_MODULES)
        self._add_trigger(TRIGGER_SETTING, SETTING_REGEX, self._trigger_set)
        self._add_trigger(TRIGGER_RISING, RISING_REGEX, self._trigger_rise)
        self._web_providers = set()
        self._topic = self.api(WEB_PROVIDER_ADD)(
            self.plugin_id,
            PROVIDER_WINDOW,
            self._provider_window,
            kind="view",
            hints=MOONS_HINTS,
        )
        if self._topic:
            self._web_providers.add(PROVIDER_WINDOW)

    # helpers

    def _add_trigger(self, name: str, regex: str, func: Callable[[], None]) -> None:
        """Add a trigger and register its callback."""
        result = self.api("plugins.core.triggers:trigger.add")(name, regex)
        if not result.success:
            get_logger(self.plugin_id).error("could not add the %s trigger", name)
            return
        self.api("plugins.core.triggers:trigger.register")(result.trigger.trigger_id, func)

    def _record(self) -> dict[str, Any]:
        """Return the record of the current event."""
        return dict(self.api("plugins.core.events:event.current.record.get")() or {})

    def _args(self) -> dict[str, Any]:
        """Return the arguments of the running command."""
        args = self.api("plugins.core.commands:command.current.args.get")()
        return dict(args) if args else {}

    def _setting(self, name: str) -> object:
        """Return a setting of the plugin."""
        return self.api("plugins.core.settings:setting.get")(self.plugin_id, name)

    def _colours(self) -> dict[str, str]:
        """Return the colour settings by key."""
        return {key: str(self._setting(name)) for key, (name, _, _) in COLOUR_SETTINGS.items()}

    def _cmd(self, name: str) -> str:
        """Return the full command of one of the plugin's commands."""
        return f"#bp.{self.plugin_id.removeprefix('plugins.')}.{name}"

    def _client(self, lines: list[str]) -> None:
        """Send note lines to the clients."""
        data = NetworkData(
            [NetworkDataLine(line, preamble=False) for line in lines],
            owner_id=f"{self.plugin_id}:notice",
        )
        SendDataDirectlyToClient(data)()

    def _send_to_mud(self, line: str) -> None:
        """Send a line straight to the mud."""
        SendDataDirectlyToMud(NetworkData([line], owner_id=f"{self.plugin_id}:_send_to_mud"))()

    def _changed(self) -> None:
        """Tell the web plugin the window changed, when the provider was accepted."""
        if PROVIDER_WINDOW in self._web_providers:
            self.api(WEB_PROVIDER_CHANGED)(self.plugin_id, PROVIDER_WINDOW)

    def _provider_window(self) -> dict[str, Any]:
        """Return the window: the plot and the union line, or the empty-state line."""
        builder = ViewBuilder(self.api("plugins.core.colors:colorcode.to.spans"))
        colours = self._colours()
        menu = build_menu(
            builder,
            self._cmd,
            {key: self._setting(name) for key, (name, _, _) in COLOUR_SETTINGS.items()},
        )
        length = int(str(self._setting(SETTING_PLOTLENGTH)))
        return build_moons_view(builder, self.now, length, colours, menu)

    def _reset(self) -> None:
        """Forget the moons and the countdown, and empty the window."""
        self.now = new_moons()
        self.countdown = None
        self.countdowndur = None
        self._changed()

    # the moon lines

    def _moon(self) -> str | None:
        """Return the moon of the line the trigger matched, or None."""
        groups = self._record().get("groups") or ()
        if groups and groups[0] in MOONS:
            return str(groups[0])
        return None

    def _moon_line(self, apply: Callable[[Moons, str], tuple[bool, bool]]) -> None:
        """Apply a moon line to the state; redraw when it changed, tell when a moon was lost.

        A moon that moved clears the countdown, so the next tick recomputes it from the moons and
        the note agrees with the window (owner-approved, replaces the original's stale countdown).
        """
        moon = self._moon()
        if moon is None:
            return
        changed, lost = apply(self.now, moon)
        if lost:
            self._client([lost_note(moon)])
        if changed:
            self.countdown = None
            self.countdowndur = None
            self._changed()

    def _trigger_set(self) -> None:
        """A moon is falling: it is at its last tick up."""
        self._moon_line(apply_set)

    def _trigger_rise(self) -> None:
        """A moon is rising: it is at tick 0."""
        self._moon_line(apply_rise)

    # events

    @RegisterToEvent(event_name=EVENT_TICK)
    def _eventcb_tick(self) -> None:
        """A tick: move the moons on, step the countdown, tell about a union and redraw."""
        advance(self.now)
        self.countdown, self.countdowndur, announce = step_countdown(
            self.now, self.countdown, self.countdowndur
        )
        if announce is not None:
            self._client([f"{NOTE_COLOUR}{union_message(announce)}@w"])
        if all_known(self.now):
            self._changed()

    @RegisterToEvent(event_name=EVENT_CONNECT)
    def _eventcb_connect(self) -> None:
        """A new session began: the moons are not known."""
        self._reset()
        self._client(list(RESET_LINES))

    @RegisterToEvent(event_name=EVENT_ICEAGE_PASSED)
    def _eventcb_iceage_passed(self) -> None:
        """An ice age ended: the moons are at 0; the next tick computes the countdown again."""
        zero_moons(self.now)
        self.countdown = None
        self.countdowndur = None
        self._changed()
        self._client([ICEAGE_NOTE])

    @RegisterToEvent(event_name="ev_{plugin_id}_var_plotlength_modified")
    @RegisterToEvent(event_name="ev_{plugin_id}_var_black_colour_modified")
    @RegisterToEvent(event_name="ev_{plugin_id}_var_grey_colour_modified")
    @RegisterToEvent(event_name="ev_{plugin_id}_var_white_colour_modified")
    @RegisterToEvent(event_name="ev_{plugin_id}_var_three_colour_modified")
    @RegisterToEvent(event_name="ev_{plugin_id}_var_three_bg_colour_modified")
    def _eventcb_setting_modified(self) -> None:
        """A setting that shows in the window changed: redraw."""
        self._changed()

    # commands

    @AddCommand(group=GROUP)
    @AddParser(description="plot the moons")
    def _command_plot(self) -> CommandResult:
        """Show the plot of the moons."""
        if not all_known(self.now):
            return CommandResult(True, [UNKNOWN_TEXT])
        length = int(str(self._setting(SETTING_PLOTLENGTH)))
        return CommandResult(True, plain_plot(self.now, length))

    @AddCommand(group=GROUP)
    @AddParser(description="show the next moons union")
    def _command_union(self) -> CommandResult:
        """Show the offset and the duration of the next union, or nil nil."""
        offset, duration = next_union(self.now)
        shown = ("nil" if value is None else str(value) for value in (offset, duration))
        return CommandResult(True, ["\t".join(shown)])

    @AddCommand(group=GROUP)
    @AddParser(description="print the current moon phase numbers")
    def _command_print(self) -> CommandResult:
        """Show the position of each moon."""
        parts = (
            f"{moon.capitalize()}={'nil' if self.now[moon] is None else self.now[moon]}"
            for moon in MOONS
        )
        return CommandResult(True, [" ".join(parts)])

    @AddCommand(group=GROUP)
    @AddParser(description="report the position of the moons to a channel")
    @AddArgument(
        "channel",
        help="the channel to report to, the reportchan setting when empty",
        default="",
        nargs="?",
    )
    def _command_report(self) -> CommandResult:
        """Send the next union to a channel."""
        channel = str(self._args().get("channel") or "") or str(self._setting(SETTING_REPORTCHAN))
        offset, duration = next_union(self.now)
        if offset is None or duration is None:
            return CommandResult(True, ["The position of one or more moons is unknown"])
        self._send_to_mud(f"{channel} {union_line(offset, duration)}")
        return CommandResult(True, [])

    @AddCommand(group=GROUP)
    @AddParser(description="reset the moons")
    def _command_mreset(self) -> CommandResult:
        """Forget the moons and empty the window."""
        self._reset()
        return CommandResult(True, list(RESET_LINES))

    @AddCommand(group=GROUP)
    @AddParser(description="restore the colours, the plot length and the report channel")
    def _command_defaults(self) -> CommandResult:
        """Reset the settings of the plugin to their defaults."""
        reset = self.api("plugins.core.settings:setting.reset")
        names = [SETTING_PLOTLENGTH, SETTING_REPORTCHAN]
        names += [name for name, _, _ in COLOUR_SETTINGS.values()]
        for name in names:
            reset(self.plugin_id, name)
        return CommandResult(True, ["The moons settings are back to their defaults"])

    # window actions

    def _window_action(self, action: str, value: object = None) -> bool:
        """Send a window action for the plugin's own window to the clients."""
        if self._topic is None:
            return False
        return bool(self.api(WEB_WINDOW_ACTION)(self.plugin_id, self._topic, action, value))

    def _action_result(self, action: str, value: object = None) -> CommandResult:
        """Send a window action and report the outcome."""
        if self._window_action(action, value):
            return CommandResult(True, [f"Sent {action} to the Moons window"])
        return CommandResult(False, [f"Could not send {action} to the Moons window"])

    @AddCommand(group=GROUP)
    @AddParser(description="show the Moons window in the connected web clients")
    def _command_show(self) -> CommandResult:
        """Show the window."""
        return self._action_result("show")

    @AddCommand(group=GROUP)
    @AddParser(description="hide the Moons window in the connected web clients")
    def _command_hide(self) -> CommandResult:
        """Hide the window."""
        return self._action_result("hide")

    @AddCommand(group=GROUP)
    @AddParser(description="show or hide the Moons window in the connected web clients")
    def _command_toggle(self) -> CommandResult:
        """Toggle the window."""
        return self._action_result("toggle")

    @AddCommand(group=GROUP)
    @AddParser(description="shade the Moons window, or unshade it, in the connected web clients")
    @AddArgument("state", help="on or off; empty toggles", default="", nargs="?")
    def _command_shade(self) -> CommandResult:
        """Shade, unshade or toggle the shade of the window."""
        state = str(self._args().get("state") or "").lower()
        if state not in ("", "on", "off"):
            return CommandResult(False, ["Use shade, shade on or shade off"])
        return self._action_result("shade", None if not state else state == "on")

    @AddCommand(group=GROUP)
    @AddParser(description="move the Moons window to a place in the connected web clients")
    @AddArgument("position", help="where to put the window", default="", nargs="?")
    def _command_position(self) -> CommandResult:
        """Move the window to one of nine places."""
        position = position_value(self._args().get("position"))
        if position is None:
            return CommandResult(
                False,
                [
                    "The position must be one of: top_left, top, top_right, left, center, "
                    "right, bottom_left, bottom, bottom_right"
                ],
            )
        return self._action_result("position", position)

    @AddCommand(group=GROUP)
    @AddParser(description="set the most lines the Moons window keeps in the web clients")
    @AddArgument("lines", help="a number from 0 to 1000", default="", nargs="?")
    def _command_maxlines(self) -> CommandResult:
        """Set the number of lines the window keeps."""
        lines = max_lines_value(self._args().get("lines"))
        if lines is None:
            return CommandResult(False, ["The number of lines must be a whole number, 0 to 1000"])
        return self._action_result("max_lines", lines)
