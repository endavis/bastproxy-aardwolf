"""Tests for the minimap plugin, with a stubbed API."""

import ast
import re
from collections.abc import Callable, Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any
from unittest.mock import MagicMock

import pytest

import aardwolf
from aardwolf.minimap.libs import (
    MAP_END_REGEX,
    MAP_HINTS,
    MAP_START_REGEX,
    MAX_MAP_LINES,
)

if TYPE_CHECKING:
    from aardwolf.minimap.plugin._minimap import MinimapPlugin

PLUGIN_ID = "plugins.aardwolf.minimap"
GROUP = f"{PLUGIN_ID}.map"


class FakeApi:
    """A stand-in for the bastproxy API that records what the plugin calls."""

    def __init__(self) -> None:
        self.settings: dict[str, object] = {"gag": True}
        self.record: dict[str, Any] = {}
        self.settings_added: list[tuple[Any, ...]] = []
        self.trigger_adds: list[tuple[str, str, dict[str, object]]] = []
        self.trigger_regs: dict[str, Callable[..., Any]] = {}
        self.toggles: list[tuple[str, bool]] = []
        self.omits: list[tuple[str, bool]] = []
        self.option_toggles: list[tuple[str, bool]] = []
        self.provider_accepts = True
        self.provider_adds: list[tuple[object, ...]] = []
        self.provider_kwargs: list[dict[str, object]] = []
        self.changes: list[tuple[str, str]] = []
        self.spans_seen: list[str] = []
        self.gmcp: dict[str, object] = {}

    def __call__(self, name: str) -> Callable[..., Any]:
        """Return the fake for an API name."""
        table: dict[str, Callable[..., Any]] = {
            "plugins.core.settings:setting.add": lambda *args: self.settings_added.append(args),
            "plugins.core.settings:setting.get": lambda pid, key: self.settings[key],
            "plugins.core.events:event.current.record.get": lambda: self.record,
            "plugins.core.triggers:trigger.add": self._trigger_add,
            "plugins.core.triggers:trigger.register": self._trigger_register,
            "plugins.core.triggers:group.toggle.enable": lambda group, flag: self.toggles.append(
                (group, flag)
            ),
            "plugins.core.triggers:trigger.toggle.omit": lambda trigger, flag: self.omits.append(
                (trigger, flag)
            ),
            "plugins.aardwolf.a102:option.toggle": self._option_toggle,
            "plugins.core.web:web.provider.add": self._provider_add,
            "plugins.core.web:web.provider.changed.raise": lambda pid, name: self.changes.append(
                (pid, name)
            ),
            "libs.net.protocols:gmcp.value.get": lambda path: self.gmcp.get(path),
            "plugins.core.colors:colorcode.to.spans": self._to_spans,
            "plugins.core.colors:colorcode.to.tokens": lambda text: [
                (part, "" if re.fullmatch(r"@[a-zA-Z]", part) else part)
                for part in re.findall(r"@[a-zA-Z]|[^@]+|@@", text)
            ],
            "plugins.core.colors:colorcode.strip": lambda text: re.sub(
                r"@(@|[a-zA-Z])", lambda m: "@" if m.group(1) == "@" else "", text
            ),
        }
        return table[name]

    def _to_spans(self, text: str) -> list[dict[str, Any]]:
        self.spans_seen.append(text)
        return [{"text": text, "fg": None, "bg": None, "bold": False}]

    def _option_toggle(self, name: str, enable: bool) -> bool:
        self.option_toggles.append((name, enable))
        return True

    def _provider_add(self, *args: object, **kwargs: object) -> bool:
        self.provider_adds.append(args)
        self.provider_kwargs.append(kwargs)
        return self.provider_accepts

    def _trigger_add(self, name: str, regex: str, **kwargs: object) -> SimpleNamespace:
        self.trigger_adds.append((name, regex, kwargs))
        return SimpleNamespace(success=True, trigger=SimpleNamespace(trigger_id=name))

    def _trigger_register(self, trigger_id: str, func: Callable[..., Any]) -> bool:
        self.trigger_regs[trigger_id] = func
        return True


class Env:
    """The plugin under test with its fake API."""

    def __init__(self, plugin: "MinimapPlugin", fake: FakeApi) -> None:
        self.plugin = plugin
        self.fake = fake

    def start(self) -> None:
        """Run the start trigger."""
        self.line("<MAPSTART>")
        self.plugin._trigger_start()

    def line(self, text: object) -> SimpleNamespace:
        """Run the all-lines callback on a line with this colour-coded text; return the line."""
        line = SimpleNamespace(colorcoded=text, send=True)
        self.fake.record = {"line": line}
        self.plugin._all_line()
        return line

    def end(self) -> None:
        """Run the end trigger."""
        self.line("<MAPEND>")
        self.plugin._trigger_end()

    def block(self, *lines: str) -> None:
        """Run a whole map block."""
        self.start()
        for text in lines:
            self.line(text)
        self.end()


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Env]:
    """Build a MinimapPlugin with a fake API."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from aardwolf.minimap.plugin import _minimap

    fake = FakeApi()
    plugin = _minimap.MinimapPlugin.__new__(_minimap.MinimapPlugin)
    plugin.plugin_id = PLUGIN_ID
    plugin.api = MagicMock(side_effect=fake)
    plugin._phook_init_plugin()
    yield Env(plugin, fake)


def test_plugin_is_discovered(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The loader's discovery finds the plugin without errors."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from bastproxy.libs.plugins.imputils import find_packages_and_plugins

    result = find_packages_and_plugins(Path(aardwolf.__file__).resolve().parent, "aardwolf.")
    assert not result.errors
    assert "aardwolf.minimap" in {p["plugin_id"] for p in result.plugins}


def test_after_load(env: Env) -> None:
    """after_load adds the gag setting, the triggers and the provider."""
    env.plugin._phook_initialize()
    assert env.fake.settings_added == [
        (PLUGIN_ID, "gag", True, bool, env.fake.settings_added[0][4])
    ]
    adds = {name: (regex, kwargs) for name, regex, kwargs in env.fake.trigger_adds}
    assert [name for name, _, _ in env.fake.trigger_adds] == ["minimap_start", "minimap_end"]
    assert adds["minimap_start"] == (MAP_START_REGEX, {"omit": True})
    assert adds["minimap_end"] == (MAP_END_REGEX, {"omit": True})
    assert set(env.fake.trigger_regs) == set(adds) | {"t_plugins.core.triggers_all"}
    assert env.fake.provider_adds == [(PLUGIN_ID, "map", env.plugin._provider_map)]
    assert env.fake.provider_kwargs == [{"kind": "view", "hints": MAP_HINTS}]


def test_gag_off_does_not_omit(env: Env) -> None:
    """With the gag setting off no trigger omits."""
    env.fake.settings["gag"] = False
    env.plugin._phook_initialize()
    assert [kwargs["omit"] for _, _, kwargs in env.fake.trigger_adds] == [False, False]


def test_after_load_requests_maptags_once(env: Env) -> None:
    """after_load asks for MAPTAGS; a restored flag (reload) does not ask again."""
    env.plugin._phook_initialize()
    assert env.fake.option_toggles == [("MAPTAGS", True)]
    assert env.plugin._maptags_on is True
    env.plugin._phook_initialize()
    assert env.fake.option_toggles == [("MAPTAGS", True)]


def test_reload_keeps_map_and_flag(env: Env) -> None:
    """The map and the flag are saved across a reload."""
    assert env.plugin.attributes_to_save_on_reload == ["map_lines", "_maptags_on"]


def test_unload_releases_maptags(env: Env) -> None:
    """A real unload releases the option once and clears the flag, and twice does nothing."""
    env.plugin._phook_initialize()
    env.plugin.is_reloading_f = False
    env.plugin._phook_uninitialize()
    env.plugin._phook_uninitialize()
    assert env.fake.option_toggles == [("MAPTAGS", True), ("MAPTAGS", False)]
    assert env.plugin._maptags_on is False


def test_reload_releases_nothing(env: Env) -> None:
    """A reload leaves the option on."""
    env.plugin._phook_initialize()
    env.plugin.is_reloading_f = True
    env.plugin._phook_uninitialize()
    assert env.fake.option_toggles == [("MAPTAGS", True)]
    assert env.plugin._maptags_on is True


def test_unload_without_request_releases_nothing(env: Env) -> None:
    """Without an earlier request an unload calls nothing."""
    env.plugin.is_reloading_f = False
    env.plugin._phook_uninitialize()
    assert env.fake.option_toggles == []


def test_capture_keeps_exact_lines(env: Env) -> None:
    """A block becomes the map, with its spaces and doubled @ kept."""
    env.plugin._phook_initialize()
    env.block("  @g#@w  ", "", " a@@b ")
    assert env.plugin.map_lines == ["  @g#@w  ", "", " a@@b "]


def test_group_toggles_around_a_block(env: Env) -> None:
    """The start turns capturing on and the end turns it off."""
    env.plugin._phook_initialize()
    env.start()
    assert env.plugin._capturing is True
    env.line("x")
    env.end()
    assert env.fake.toggles == []
    assert env.plugin._capturing is False


def test_one_change_for_each_map(env: Env) -> None:
    """Each finished map raises one provider change, and lines raise none."""
    env.plugin._phook_initialize()
    env.start()
    env.line("a")
    env.line("b")
    assert env.fake.changes == []
    env.end()
    assert env.fake.changes == [(PLUGIN_ID, "map")]
    env.block("c")
    assert env.fake.changes == [(PLUGIN_ID, "map")] * 2


def test_new_map_replaces_the_old(env: Env) -> None:
    """The latest block is the map."""
    env.plugin._phook_initialize()
    env.block("a", "b")
    env.block("c")
    assert env.plugin.map_lines == ["c"]


def test_empty_block_keeps_the_old_map(env: Env) -> None:
    """A block with no lines changes nothing and raises no change."""
    env.plugin._phook_initialize()
    env.block("a")
    env.block()
    assert env.plugin.map_lines == ["a"]
    assert len(env.fake.changes) == 1


def test_restart_drops_the_partial_block(env: Env) -> None:
    """A start inside a block begins again."""
    env.plugin._phook_initialize()
    env.start()
    env.line("old")
    env.block("new")
    assert env.plugin.map_lines == ["new"]


def test_overflow_aborts(env: Env) -> None:
    """A block over the cap is dropped, the group goes off and the old map stays."""
    env.plugin._phook_initialize()
    env.block("keep")
    env.fake.toggles.clear()
    env.start()
    for _ in range(MAX_MAP_LINES + 1):
        env.line("x")
    assert env.plugin._capturing is False
    assert env.plugin._buffer == []
    assert env.fake.toggles == []
    assert env.plugin.map_lines == ["keep"]
    env.end()
    assert env.plugin.map_lines == ["keep"]
    assert len(env.fake.changes) == 1


def test_block_at_the_cap_is_kept(env: Env) -> None:
    """A block of exactly the cap is a map."""
    env.plugin._phook_initialize()
    env.block(*["x"] * MAX_MAP_LINES)
    assert len(env.plugin.map_lines) == MAX_MAP_LINES


def test_disconnect_clears_buffer_keeps_map(env: Env) -> None:
    """A disconnect in a block turns the group off and drops the partial block only."""
    env.plugin._phook_initialize()
    env.block("keep")
    env.start()
    env.line("partial")
    env.fake.toggles.clear()
    env.plugin._eventcb_disconnect()
    assert env.fake.toggles == []
    assert env.plugin._buffer == []
    assert env.plugin._capturing is False
    assert env.plugin.map_lines == ["keep"]


def test_bytes_line_is_skipped(env: Env) -> None:
    """A line with bytes text is not added."""
    env.plugin._phook_initialize()
    env.start()
    env.line(b"raw")
    env.line("a")
    env.end()
    assert env.plugin.map_lines == ["a"]


def test_line_outside_a_block_is_ignored(env: Env) -> None:
    """A line when no block is open adds nothing."""
    env.plugin._phook_initialize()
    env.line("a")
    assert env.plugin._buffer == []


def test_gag_modified_toggles_omit(env: Env) -> None:
    """Changing the setting sets the omit flag of the three triggers."""
    env.plugin._phook_initialize()
    env.fake.record = {"newvalue": False, "oldvalue": True}
    env.plugin._eventcb_gag_modified()
    assert env.fake.omits == [("minimap_start", False), ("minimap_end", False)]
    env.fake.omits.clear()
    env.fake.record = {"newvalue": True, "oldvalue": False}
    env.plugin._eventcb_gag_modified()
    assert [flag for _, flag in env.fake.omits] == [True, True]


def test_provider_before_and_after(env: Env) -> None:
    """No map gives None; a map gives a valid view, with the colours left to to_spans."""
    from bastproxy.libs.webview import validate_view

    env.plugin._phook_initialize()
    assert env.plugin._provider_map() is None
    env.block("@g  #@@  ", "@Rx")
    view = env.plugin._provider_map()
    assert view is not None
    validate_view(view)
    assert env.fake.spans_seen == ["@g  #@@  ", "@Rx"]
    texts = [s["text"] for line in view["body"][0]["lines"] for s in line["spans"]]
    assert texts == ["@g  #@@  ", "@Rx"]


def test_refused_provider_raises_no_change(env: Env) -> None:
    """When the web plugin refuses the provider, a map raises no change."""
    env.fake.provider_accepts = False
    env.plugin._phook_initialize()
    env.block("a")
    assert env.plugin.map_lines == ["a"]
    assert env.fake.changes == []


def test_imports_no_other_plugin() -> None:
    """The plugin never imports another plugin."""
    root = Path(aardwolf.__file__).resolve().parent / "minimap"
    for path in root.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                names = [node.module]
            for name in names:
                assert not name.startswith("aardwolf.") or name.startswith("aardwolf.minimap")
                assert not name.startswith("bastproxy.plugins.") or name in (
                    "bastproxy.plugins._baseplugin",
                    "bastproxy.plugins.core.events",
                )


def test_provider_view_is_centred_but_map_lines_are_not(env: Env) -> None:
    """The view pads the marker to the centre; the stored map stays as received."""
    from bastproxy.libs.webview import validate_view

    env.plugin._phook_initialize()
    env.block("@g[#]", "ab")
    assert env.plugin.map_lines == ["@g[#]", "ab"]
    view = env.plugin._provider_map()
    assert view is not None
    validate_view(view)
    lines = ["".join(s["text"] for s in line["spans"]) for line in view["body"][0]["lines"]]
    assert len(lines) == 7
    assert lines[3] == "@g[#]"
    assert lines[4] == "ab "


def test_blank_rows_are_kept_in_map_and_view(env: Env) -> None:
    """Empty lines inside a block stay in map_lines and in the view."""
    env.plugin._phook_initialize()
    env.block("ab", "", "[#]", "")
    assert env.plugin.map_lines == ["ab", "", "[#]", ""]
    view = env.plugin._provider_map()
    assert view is not None
    lines = ["".join(s["text"] for s in line["spans"]) for line in view["body"][0]["lines"]]
    assert lines[3] == "[#]"
    assert lines[2] == "   "
    assert lines[1] == "ab "


def test_blank_rows_are_gagged_when_gag_is_on(env: Env) -> None:
    """With the gag on, blank and text rows are hidden from the client."""
    env.plugin._phook_initialize()
    env.start()
    assert env.line("").send is False
    assert env.line("x").send is False


def test_rows_are_shown_when_gag_is_off(env: Env) -> None:
    """With the gag off no captured row is hidden."""
    env.fake.settings["gag"] = False
    env.plugin._phook_initialize()
    env.start()
    assert env.line("").send is True
    assert env.line("x").send is True


def test_gag_change_applies_to_captured_rows(env: Env) -> None:
    """A gag change is honoured by the next captured row."""
    env.plugin._phook_initialize()
    env.fake.record = {"newvalue": False, "oldvalue": True}
    env.plugin._eventcb_gag_modified()
    env.start()
    assert env.line("").send is True


def test_tag_lines_are_not_captured(env: Env) -> None:
    """The tag lines never become map lines."""
    env.plugin._phook_initialize()
    env.start()
    env.line("a")
    env.line("<MAPSTART>")
    env.line("")
    env.end()
    assert env.plugin.map_lines == ["a", ""]


def test_lines_outside_a_block_are_not_gagged(env: Env) -> None:
    """A line outside a block, blank or not, is neither kept nor hidden."""
    env.plugin._phook_initialize()
    assert env.line("").send is True
    assert env.line("a").send is True
    assert env.plugin._buffer == []


def header_texts(view: dict[str, Any]) -> list[str]:
    """Return the text of each header line of a view."""
    return ["".join(s["text"] for s in line["spans"]) for line in view.get("header", [])]


def test_view_has_the_room_name_first_with_colours(env: Env) -> None:
    """The room name is the header, colour codes kept for to_spans; the map is unchanged."""
    from bastproxy.libs.webview import validate_view

    env.plugin._phook_initialize()
    env.fake.gmcp["room.info.name"] = "@GThe Hall@w"
    env.block("@g[#]", "ab")
    view = env.plugin._provider_map()
    assert view is not None
    validate_view(view)
    assert header_texts(view) == ["@GThe Hall@w"]
    assert "@GThe Hall@w" in env.fake.spans_seen
    lines = ["".join(s["text"] for s in line["spans"]) for line in view["body"][0]["lines"]]
    assert len(lines) == 7
    assert lines[3] == "@g[#]"
    assert lines[4] == "ab "


@pytest.mark.parametrize("name", [None, "", "   ", 12, ["x"]])
def test_view_without_a_usable_room_name_has_an_empty_two_row_header(
    env: Env, name: object
) -> None:
    """A missing, empty or non-text name gives an empty header of two rows, with no error."""
    from bastproxy.libs.webview import validate_view

    env.plugin._phook_initialize()
    if name is not None:
        env.fake.gmcp["room.info.name"] = name
    env.block("@g[#]", "ab")
    view = env.plugin._provider_map()
    assert view is not None
    validate_view(view)
    assert view["header"] == []
    assert view["header_rows"] == 2


def test_no_map_is_none_even_with_a_room_name(env: Env) -> None:
    """The provider stays empty until a map exists."""
    env.plugin._phook_initialize()
    env.fake.gmcp["room.info.name"] = "Hall"
    assert env.plugin._provider_map() is None


def test_room_info_after_the_map_refreshes_the_view(env: Env) -> None:
    """room.info arriving after the map block re-raises the provider with the new name."""
    env.plugin._phook_initialize()
    env.fake.gmcp["room.info.name"] = "Old"
    env.block("@g[#]")
    env.fake.changes.clear()
    env.fake.gmcp["room.info.name"] = "New"
    env.plugin._eventcb_room_info()
    assert env.fake.changes == [(PLUGIN_ID, "map")]
    view = env.plugin._provider_map()
    assert view is not None
    assert header_texts(view) == ["New"]


def test_room_info_before_the_map_uses_the_name_at_map_time(env: Env) -> None:
    """room.info before the block raises nothing (no map yet); the map then carries the name."""
    env.plugin._phook_initialize()
    env.fake.gmcp["room.info.name"] = "Hall"
    env.plugin._eventcb_room_info()
    assert env.fake.changes == []
    env.block("@g[#]")
    assert env.fake.changes == [(PLUGIN_ID, "map")]
    view = env.plugin._provider_map()
    assert view is not None
    assert header_texts(view) == ["Hall"]
