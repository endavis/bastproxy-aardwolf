"""Aardwolf statwin plugin: show the character's stats from GMCP in a web client window."""

from typing import Any

from bastproxy.libs.logger import get_logger
from bastproxy.libs.webview import ViewBuilder
from bastproxy.plugins._baseplugin import BasePlugin, RegisterPluginHook
from bastproxy.plugins.core.commands import AddArgument, AddCommand, AddParser, CommandResult

from ..libs import (
    API_GMCP_VALUE,
    COLOUR_KINDS,
    EVENT_DISCONNECT,
    EVENTS_GMCP,
    FIELDS,
    GMCP_PACKAGES,
    PROVIDER_STATS,
    SETTING_COMMAS,
    SETTING_STACKED,
    STATS_HINTS,
    WEB_PROVIDER_ADD,
    WEB_PROVIDER_CHANGED,
    MalformedStatsError,
    build_menu,
    build_placeholder_view,
    build_stats_view,
    colour_defaults,
    colour_settings,
    flat_lines,
    have_all,
    stacked_lines,
)


class StatwinPlugin(BasePlugin):
    """Offer the stats, vitals, worth and foe of the character as one web window."""

    @RegisterPluginHook("__init__")
    def _phook_init_plugin(self) -> None:
        """Nothing was pushed yet."""
        self._pushed: dict[str, Any] | None = None
        self._provider_added = False
        self._warned = False

    @property
    def _setting_names(self) -> list[str]:
        """The names of the 40 settings."""
        return [
            SETTING_STACKED,
            SETTING_COMMAS,
            *(name for name, _ in colour_defaults()),
        ]

    @RegisterPluginHook("after_load")
    def _phook_initialize(self) -> None:
        """Add the settings and the provider, and watch the GMCP data and the settings."""
        add = self.api("plugins.core.settings:setting.add")
        add(
            self.plugin_id,
            SETTING_STACKED,
            False,
            bool,
            "show the two-column layout (Flip Orientation)",
        )
        add(self.plugin_id, SETTING_COMMAS, False, bool, "show commas in the gold")
        for name, default in colour_defaults():
            kind = "label" if name.endswith("_label_colour") else "data"
            add(self.plugin_id, name, default, "color", f"the {kind} colour of a field")
        self._provider_added = bool(
            self.api(WEB_PROVIDER_ADD)(
                self.plugin_id,
                PROVIDER_STATS,
                self._provider_stats,
                kind="view",
                hints=STATS_HINTS,
            )
        )
        register = self.api("plugins.core.events:event.register")
        for event in EVENTS_GMCP:
            register(event, self._eventcb_refresh)
        for name in self._setting_names:
            register(f"ev_{self.plugin_id}_var_{name}_modified", self._eventcb_refresh)
        register(EVENT_DISCONNECT, self._eventcb_refresh)

    def _setting(self, name: str) -> object:
        """Return the value of a setting of the plugin."""
        return self.api("plugins.core.settings:setting.get")(self.plugin_id, name)

    def _char(self) -> dict[str, object]:
        """Return the five cached GMCP packages, None for one that is not there."""
        get = self.api(API_GMCP_VALUE)
        return {package.split(".")[1]: get(package) for package in GMCP_PACKAGES}

    def _build(self) -> dict[str, Any]:
        """Build the view; the placeholder until the data is there or when it is malformed."""
        builder = ViewBuilder(self.api("plugins.core.colors:colorcode.to.spans"))
        stacked = bool(self._setting(SETTING_STACKED))
        commas_on = bool(self._setting(SETTING_COMMAS))
        menu = build_menu(
            builder,
            stacked,
            commas_on,
            f"#bp.{self.plugin_id.removeprefix('plugins.')}.set",
            f"#bp.{self.plugin_id.removeprefix('plugins.')}.reset",
        )
        char = self._char()
        if not have_all(char):
            return build_placeholder_view(builder, menu)
        colours = {name: str(self._setting(name)) for name, _ in colour_defaults()}
        try:
            lines = (stacked_lines if stacked else flat_lines)(char, colours, commas_on)
        except MalformedStatsError as exc:
            if not self._warned:
                self._warned = True
                get_logger(self.plugin_id).warning("the character data is not usable: %s", exc)
            return self._pushed or build_placeholder_view(builder, menu)
        self._warned = False
        return build_stats_view(builder, lines, menu)

    def _provider_stats(self) -> dict[str, Any]:
        """The stats view."""
        return self._build()

    def _refresh(self) -> None:
        """Build the view and tell the web plugin when it changed."""
        view = self._build()
        if view == self._pushed:
            return
        self._pushed = view
        if self._provider_added:
            self.api(WEB_PROVIDER_CHANGED)(self.plugin_id, PROVIDER_STATS)

    def _eventcb_refresh(self) -> None:
        """The character data or a setting changed, or the MUD link dropped: build again."""
        self._refresh()

    @AddCommand()
    @AddParser(description="set the label or data colour of every field")
    @AddArgument("kind", choices=list(COLOUR_KINDS), help="the colours to set: labels or data")
    @AddArgument("colour", help="an @ colour code, ex. @R")
    def _command_colours(self) -> CommandResult:
        """Set the label or data colour of all 19 fields."""
        args = self.api("plugins.core.commands:command.current.args.get")() or {}
        kind = str(args.get("kind") or "")
        colour = str(args.get("colour") or "")
        if kind not in COLOUR_KINDS:
            return CommandResult(False, [f"{kind!r} is not one of {', '.join(COLOUR_KINDS)}"])
        if not self.api("plugins.core.colors:colorcode.is.valid")(colour):
            return CommandResult(False, [f"{colour!r} is not a colour code"])
        set_setting = self.api("plugins.core.settings:setting.set")
        for name in colour_settings(kind):
            set_setting(self.plugin_id, name, colour)
        shown = colour.replace("@", "@@")
        return CommandResult(True, [f"Set the {kind} colour of {len(FIELDS)} fields to {shown}"])
