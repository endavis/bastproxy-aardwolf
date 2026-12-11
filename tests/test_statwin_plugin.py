"""Tests for the statwin plugin, with a stubbed API and the real view builder."""

import copy
import dataclasses
import functools
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import TYPE_CHECKING, Any
from unittest.mock import MagicMock

import pytest

import aardwolf
from aardwolf.statwin.libs import (
    EVENT_DISCONNECT,
    EVENTS_GMCP,
    STATS_HINTS,
    colour_defaults,
    colour_settings,
)

if TYPE_CHECKING:
    from bastproxy.libs.webview import ViewBuilder

    from aardwolf.statwin.plugin._statwin import StatwinPlugin

PLUGIN_ID = "plugins.aardwolf.statwin"

CHAR: dict[str, dict[str, Any]] = {
    "char.vitals": {"hp": 5280, "mana": 4390, "moves": 5185},
    "char.stats": {
        "str": 233,
        "int": 177,
        "wis": 213,
        "dex": 329,
        "con": 181,
        "luck": 245,
        "hr": 309,
        "dr": 371,
        "saves": 51,
    },
    "char.maxstats": {
        "maxhp": 5280,
        "maxmana": 4390,
        "maxmoves": 5185,
        "maxstr": 110,
        "maxint": 100,
        "maxwis": 131,
        "maxdex": 182,
        "maxcon": 108,
        "maxluck": 157,
    },
    "char.worth": {"gold": 322802, "bank": 0, "qp": 5257, "tp": 2, "trains": 1, "pracs": 3},
    "char.status": {
        "level": 180,
        "tnl": 1428,
        "align": 74,
        "pos": "Fighting",
        "enemy": "a mountain cyclops",
        "enemypct": 12,
    },
}


def to_spans(text: str) -> list[dict[str, Any]]:
    """Convert colour codes with the core colour plugin's own tokenizer."""
    from bastproxy.plugins.core.colors.libs._spans import line_spans
    from bastproxy.plugins.core.colors.libs._tokenizer import tokenize

    return [dataclasses.asdict(span) for span in line_spans(tokenize(text))]


@functools.cache
def builder() -> "ViewBuilder":
    """A core ViewBuilder with the real colour conversion, made on first use."""
    from bastproxy.libs.webview import ViewBuilder

    return ViewBuilder(to_spans)


def is_colour_code(colour: str) -> bool:
    """The check of the core colour plugin: the text is exactly one colour code."""
    from bastproxy.plugins.core.colors.libs._tokenizer import TokenKind, tokenize

    tokens = tokenize(colour)
    return len(tokens) == 1 and tokens[0].kind in (
        TokenKind.COLOR,
        TokenKind.XTERM_FG,
        TokenKind.XTERM_BG,
    )


def visible(spans: list[dict[str, Any]]) -> str:
    """The text of spans."""
    return "".join(span["text"] for span in spans)


class FakeApi:
    """A stand-in for the bastproxy API with the GMCP cache and the settings as data."""

    def __init__(self) -> None:
        self.settings: dict[str, object] = {}
        self.settings_added: list[tuple[Any, ...]] = []
        self.provider_adds: list[tuple[object, ...]] = []
        self.provider_kwargs: list[dict[str, object]] = []
        self.changes: list[tuple[str, str]] = []
        self.registered: list[tuple[str, Callable[..., Any]]] = []
        self.gmcp: dict[str, Any] = {}
        self.args: dict[str, Any] = {}
        self.set_calls: list[tuple[str, str, object]] = []

    def __call__(self, name: str) -> Callable[..., Any]:
        """Return the fake for an API name."""
        table: dict[str, Callable[..., Any]] = {
            "plugins.core.settings:setting.add": lambda *args: self.settings_added.append(args),
            "plugins.core.settings:setting.get": lambda pid, key: self.settings[key],
            "plugins.core.settings:setting.set": self._set,
            "plugins.core.web:web.provider.add": self._provider_add,
            "plugins.core.web:web.provider.changed.raise": lambda pid, key: self.changes.append(
                (pid, key)
            ),
            "plugins.core.events:event.register": lambda event, cb: self.registered.append(
                (event, cb)
            ),
            "plugins.core.colors:colorcode.to.spans": to_spans,
            "plugins.core.colors:colorcode.is.valid": is_colour_code,
            "plugins.core.commands:command.current.args.get": lambda: self.args,
            "libs.net.protocols:gmcp.value.get": lambda path: self.gmcp.get(path),
        }
        return table[name]

    def _set(self, plugin_id: str, name: str, value: object) -> bool:
        self.set_calls.append((plugin_id, name, value))
        self.settings[name] = value
        return True

    def _provider_add(self, *args: object, **kwargs: object) -> bool:
        self.provider_adds.append(args)
        self.provider_kwargs.append(kwargs)
        return True


class Env:
    """The plugin under test with its fake API."""

    def __init__(self, plugin: "StatwinPlugin", fake: FakeApi, logger: MagicMock) -> None:
        self.plugin = plugin
        self.fake = fake
        self.logger = logger

    def view(self) -> dict[str, Any]:
        """The view the plugin pushed last, validated."""
        view = self.plugin._pushed
        assert view is not None
        from bastproxy.libs.webview import validate_view

        validate_view(view)
        return view

    def lines(self) -> list[str]:
        """The visible lines of the last view."""
        return [visible(line["spans"]) for line in self.view()["body"][0]["lines"]]

    def fill(self, **overrides: dict[str, Any]) -> None:
        """Put the character data in the cache, a package changed."""
        self.fake.gmcp = copy.deepcopy(CHAR)
        for package, values in overrides.items():
            self.fake.gmcp[f"char.{package}"].update(values)

    def callback(self, event: str) -> Callable[..., Any]:
        """The callback registered to an event."""
        found = [cb for name, cb in self.fake.registered if name == event]
        assert len(found) == 1, event
        return found[0]


DEFAULT_SETTINGS: dict[str, object] = {
    "stacked": False,
    "commas_in_gold": False,
    **dict(colour_defaults()),
}


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Env]:
    """Build a StatwinPlugin with a fake API, after load."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from aardwolf.statwin.plugin import _statwin

    logger = MagicMock()
    monkeypatch.setattr(_statwin, "get_logger", lambda name: logger)
    fake = FakeApi()
    fake.settings = dict(DEFAULT_SETTINGS)
    plugin = _statwin.StatwinPlugin.__new__(_statwin.StatwinPlugin)
    plugin.plugin_id = PLUGIN_ID
    plugin.api = MagicMock(side_effect=fake)
    plugin._phook_init_plugin()
    plugin._phook_initialize()
    yield Env(plugin, fake, logger)


def test_plugin_is_discovered(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The loader's discovery finds the plugin without errors."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from bastproxy.libs.plugins.imputils import find_packages_and_plugins

    result = find_packages_and_plugins(Path(aardwolf.__file__).resolve().parent, "aardwolf.")
    assert not result.errors
    assert "aardwolf.statwin" in {p["plugin_id"] for p in result.plugins}


def test_after_load_adds_settings(env: Env) -> None:
    """40 settings: two booleans and 38 colours of the stype color, with the defaults."""
    added = {args[1]: args[2:4] for args in env.fake.settings_added}
    assert len(added) == 40
    assert {args[0] for args in env.fake.settings_added} == {PLUGIN_ID}
    assert added["stacked"] == (False, bool)
    assert added["commas_in_gold"] == (False, bool)
    colours = {name: value for name, value in added.items() if name.endswith("_colour")}
    assert len(colours) == 38
    assert all(stype == "color" for _, stype in colours.values())
    assert added["strength_label_colour"] == ("@w", "color")
    assert added["strength_data_colour"] == ("@W", "color")
    assert added["gold_data_colour"] == ("@Y", "color")


def test_after_load_adds_provider_with_hints(env: Env) -> None:
    """The provider is a view with the hints, and the window does not open on its own (D11)."""
    assert env.fake.provider_adds == [(PLUGIN_ID, "stats", env.plugin._provider_stats)]
    assert env.fake.provider_kwargs == [{"kind": "view", "hints": STATS_HINTS}]
    assert STATS_HINTS["title"] == "Statmon"
    assert "open_on_change" not in STATS_HINTS


def test_the_hints_pass_the_core_check(env: Env) -> None:
    """The hints are accepted by the core web plugin's check."""
    from bastproxy.plugins.core.web.libs._store import read_hints

    assert read_hints(STATS_HINTS) == STATS_HINTS


def test_registers_the_five_gmcp_events_only(env: Env) -> None:
    """Row 37: the five packages the original watched, and no other GMCP event."""
    gmcp = [name for name, _ in env.fake.registered if name.startswith("ev_libs.net.mud_gmcp")]
    assert sorted(gmcp) == sorted(
        f"ev_libs.net.mud_gmcp_char.{p}" for p in ("stats", "maxstats", "vitals", "worth", "status")
    )
    assert set(gmcp) == set(EVENTS_GMCP)
    assert all(cb == env.plugin._eventcb_refresh for _, cb in env.fake.registered)


def test_registers_each_setting_modified_event(env: Env) -> None:
    """Each of the 40 settings refreshes the window when it changes."""
    events = {name for name, _ in env.fake.registered}
    for setting in DEFAULT_SETTINGS:
        assert f"ev_{PLUGIN_ID}_var_{setting}_modified" in events
    assert EVENT_DISCONNECT in events
    assert len(env.fake.registered) == 5 + 40 + 1


def test_placeholder_until_all_five_packages(env: Env) -> None:
    """Rows 1-2: the placeholder shows until every package is there."""
    env.plugin._refresh()
    assert env.lines() == ["Stats will appear ", "when play begins."]
    assert env.view()["center"] is True
    env.fill()
    del env.fake.gmcp["char.maxstats"]
    env.callback("ev_libs.net.mud_gmcp_char.vitals")()
    assert env.lines() == ["Stats will appear ", "when play begins."]
    env.fill()
    env.callback("ev_libs.net.mud_gmcp_char.maxstats")()
    assert env.lines()[0] == "Str : [233/110]"


def test_stats_view_when_all_present_flat_default(env: Env) -> None:
    """Row 25: the layout is flat, 23 lines, by default."""
    env.fill()
    env.plugin._refresh()
    lines = env.lines()
    assert len(lines) == 23
    assert lines[19] == "Hp  : [5280/5280]"
    assert lines[22] == "Foe : (12%) a mountain cyclops"


def test_flip_setting_gives_stacked(env: Env) -> None:
    """Row 41: the stacked setting gives the 12 line layout."""
    env.fill()
    env.fake.settings["stacked"] = True
    env.callback(f"ev_{PLUGIN_ID}_var_stacked_modified")()
    lines = env.lines()
    assert len(lines) == 12
    assert lines[0] == "Str : [233/110]     Hp  : [  5280/  5280]"


def test_commas_setting_changes_gold(env: Env) -> None:
    """Row 27: commas_in_gold puts commas in the gold."""
    env.fill()
    env.plugin._refresh()
    assert env.lines()[11] == "Gold  : [322802]"
    env.fake.settings["commas_in_gold"] = True
    env.callback(f"ev_{PLUGIN_ID}_var_commas_in_gold_modified")()
    assert env.lines()[11] == "Gold  : [322,802]"


def test_colour_setting_changes_view(env: Env) -> None:
    """Rows 33-34: a colour setting reaches the span of its field."""
    env.fill()
    env.plugin._refresh()
    env.fake.settings["strength_label_colour"] = "@R"
    env.callback(f"ev_{PLUGIN_ID}_var_strength_label_colour_modified")()
    first = env.view()["body"][0]["lines"][0]["spans"][0]
    assert (first["text"], first["fg"]) == ("Str", 9)


def test_pushes_only_on_change(env: Env) -> None:
    """The web plugin is told only when the view differs from the last one pushed."""
    env.fill()
    env.plugin._refresh()
    env.plugin._refresh()
    assert env.fake.changes == [(PLUGIN_ID, "stats")]
    env.fill(vitals={"hp": 5000})
    env.callback("ev_libs.net.mud_gmcp_char.vitals")()
    assert env.fake.changes == [(PLUGIN_ID, "stats")] * 2


def test_malformed_keeps_last_view_and_warns_once(env: Env) -> None:
    """D13: a malformed value keeps the last good view and logs one warning."""
    env.fill()
    env.plugin._refresh()
    good = env.view()
    env.fill(vitals={"hp": None})
    env.callback("ev_libs.net.mud_gmcp_char.vitals")()
    env.callback("ev_libs.net.mud_gmcp_char.vitals")()
    assert env.view() == good
    assert env.logger.warning.call_count == 1
    assert env.fake.changes == [(PLUGIN_ID, "stats")]


def test_malformed_before_any_view_gives_placeholder(env: Env) -> None:
    """D13: with no good view yet, a malformed value gives the placeholder."""
    env.fill(stats={"str": "abc"})
    env.plugin._refresh()
    assert env.lines() == ["Stats will appear ", "when play begins."]
    assert env.logger.warning.call_count == 1


def test_disconnect_rebuilds_to_placeholder(env: Env) -> None:
    """D12: when the MUD link drops the cache is empty and the placeholder shows."""
    env.fill()
    env.plugin._refresh()
    assert len(env.lines()) == 23
    env.fake.gmcp = {}
    env.callback(EVENT_DISCONNECT)()
    assert env.lines() == ["Stats will appear ", "when play begins."]


def test_menu_present_on_placeholder_and_stats(env: Env) -> None:
    """The three menu items are on the placeholder too, and follow the settings."""
    env.plugin._refresh()
    labels = ["Flip Orientation", "Commas in Gold", "Reset Defaults"]
    assert [item["label"] for item in env.view()["menu"]] == labels
    env.fill()
    env.fake.settings["stacked"] = True
    env.fake.settings["commas_in_gold"] = True
    env.plugin._refresh()
    menu = env.view()["menu"]
    assert [item["label"] for item in menu] == labels
    assert menu[0]["command"] == "#bp.aardwolf.statwin.set"
    assert menu[0]["args"] == ["stacked", "false"]
    assert menu[1]["checked"] is True
    assert menu[2]["command"] == "#bp.aardwolf.statwin.reset"


def test_every_view_validates(env: Env) -> None:
    """Every view the plugin pushes passes the core view check."""
    from bastproxy.libs.webview import validate_view

    env.plugin._refresh()
    validate_view(env.view())
    env.fill()
    for stacked in (False, True):
        env.fake.settings["stacked"] = stacked
        env.plugin._refresh()
        validate_view(env.view())
    env.fill(status={"enemy": ""})
    env.plugin._refresh()
    validate_view(env.view())
    validate_view(env.plugin._provider_stats())


def test_colours_command_sets_all_labels(env: Env) -> None:
    """Row 43: ``colours labels @R`` sets the 19 label colours and leaves the data."""
    env.fake.args = {"kind": "labels", "colour": "@R"}
    result = env.plugin._command_colours()
    assert result.success
    assert [name for _, name, _ in env.fake.set_calls] == colour_settings("labels")
    assert all(value == "@R" for _, _, value in env.fake.set_calls)
    assert all(env.fake.settings[name] == "@R" for name in colour_settings("labels"))
    assert all(
        env.fake.settings[name] == DEFAULT_SETTINGS[name] for name in colour_settings("data")
    )


def test_colours_command_message_escapes_the_code(env: Env) -> None:
    """The message shows the code: its ``@`` is doubled so the colour converter keeps it."""
    env.fake.args = {"kind": "labels", "colour": "@G"}
    result = env.plugin._command_colours()
    assert result.message[0].endswith("fields to @@G")


def test_colours_command_sets_all_data(env: Env) -> None:
    """Row 43: ``colours data @G`` sets the 19 data colours, gold included."""
    env.fake.args = {"kind": "data", "colour": "@G"}
    assert env.plugin._command_colours().success
    assert [name for _, name, _ in env.fake.set_calls] == colour_settings("data")
    assert env.fake.settings["gold_data_colour"] == "@G"
    assert all(
        env.fake.settings[name] == DEFAULT_SETTINGS[name] for name in colour_settings("labels")
    )


def test_colours_command_rejects_invalid_colour(env: Env) -> None:
    """An invalid code fails and changes no setting."""
    env.fake.args = {"kind": "labels", "colour": "red"}
    result = env.plugin._command_colours()
    assert not result.success
    assert env.fake.set_calls == []
    assert env.fake.settings == DEFAULT_SETTINGS
