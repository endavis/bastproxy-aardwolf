"""Tests for the Aardwolf setupchar plugin, with a stubbed API."""

import ast
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any
from unittest.mock import MagicMock

import pytest

import aardwolf

if TYPE_CHECKING:
    from bastproxy.libs.records import NetworkData

    from aardwolf.setupchar.plugin._setupchar import SetupCharPlugin

PLUGIN_ID = "plugins.aardwolf.setupchar"


class FakeApi:
    """A stand-in for the bastproxy API that records the calls."""

    def __init__(self) -> None:
        self.record: dict[str, Any] = {"is_character_active": True}
        self.name: object = "Testchar"
        self.settings: dict[str, Any] = {}
        self.added: dict[str, tuple[object, type]] = {}
        self.table: dict[str, Callable[..., Any]] = {
            "plugins.core.settings:setting.add": self._setting_add,
            "plugins.core.settings:setting.get": lambda pid, name: self.settings[name],
            "plugins.core.events:event.current.record.get": lambda: self.record,
            "libs.net.protocols:gmcp.value.get": self._gmcp,
        }

    def __call__(self, name: str) -> Callable[..., Any]:
        """Return the fake for an API name; an unknown name is a KeyError."""
        return self.table[name]

    def _setting_add(
        self, pid: str, name: str, default: object, stype: type, *a: object, **kw: object
    ) -> None:
        self.settings.setdefault(name, default)
        self.added[name] = (default, stype)

    def _gmcp(self, path: str) -> object:
        assert path == "char.base.name"
        return self.name


class Env:
    """The plugin under test with its fake API and the lines sent to the mud."""

    def __init__(self, plugin: "SetupCharPlugin", fake: FakeApi, mud: list[str]) -> None:
        self.plugin = plugin
        self.fake = fake
        self.mud = mud


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Env:
    """A loaded plugin with an active-character record."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from aardwolf.setupchar.plugin import _setupchar

    mud: list[str] = []

    class FakeSend:
        def __init__(self, message: "NetworkData") -> None:
            self.message = message

        def __call__(self) -> None:
            mud.extend(str(item.line) for item in self.message)

    monkeypatch.setattr(_setupchar, "SendDataDirectlyToMud", FakeSend)
    fake = FakeApi()
    plugin = _setupchar.SetupCharPlugin.__new__(_setupchar.SetupCharPlugin)
    plugin.plugin_id = PLUGIN_ID
    plugin.api = MagicMock(side_effect=fake)
    plugin._phook_initialize()
    return Env(plugin, fake, mud)


def test_plugin_is_discovered(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The loader's discovery finds the plugin without errors."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from bastproxy.libs.plugins.imputils import find_packages_and_plugins

    result = find_packages_and_plugins(Path(aardwolf.__file__).resolve().parent, "aardwolf.")
    assert not result.errors
    assert "aardwolf.setupchar" in {p["plugin_id"] for p in result.plugins}


def test_plugin_imports_no_other_plugin() -> None:
    """A plugin reaches another through its API: only aardwolf._libs and its own package."""
    root = Path(aardwolf.__file__).resolve().parent / "setupchar"
    own = ("aardwolf._libs", "aardwolf.setupchar")
    for path in root.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                if node.module.startswith("aardwolf."):
                    assert node.module.startswith(own), path
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    assert not alias.name.startswith("aardwolf.") or alias.name.startswith(own), (
                        path
                    )


def test_metadata() -> None:
    """The plugin is optional and depends on events, settings and connect."""
    from aardwolf import setupchar

    assert setupchar.PLUGIN_REQUIRED is False
    assert set(setupchar.PLUGIN_DEPENDENCIES) == {
        "plugins.core.events",
        "plugins.core.settings",
        "plugins.aardwolf.connect",
    }


def test_settings_are_added_with_defaults(env: Env) -> None:
    """skill is a str defaulting to backstab, group a bool defaulting to on."""
    assert env.fake.added["skill"] == ("backstab", str)
    assert env.fake.added["group"] == (True, bool)


def test_first_active_sends_both_in_order(env: Env) -> None:
    """dtrack then group are sent once."""
    env.plugin._eventcb_character_active()
    assert env.mud == ["dtrack skill backstab", "group create Testchar! private"]


def test_changed_skill_is_used(env: Env) -> None:
    """The skill setting is read when the event fires."""
    env.fake.settings["skill"] = "hide"
    env.plugin._eventcb_character_active()
    assert env.mud[0] == "dtrack skill hide"


@pytest.mark.parametrize("skill", ["", "   "])
def test_empty_skill_skips_dtrack(env: Env, skill: str) -> None:
    """An empty skill sends no dtrack but still the group."""
    env.fake.settings["skill"] = skill
    env.plugin._eventcb_character_active()
    assert env.mud == ["group create Testchar! private"]


def test_group_off_skips_group(env: Env) -> None:
    """With group off only dtrack is sent."""
    env.fake.settings["group"] = False
    env.plugin._eventcb_character_active()
    assert env.mud == ["dtrack skill backstab"]


@pytest.mark.parametrize("name", [None, "", "  ", 7])
def test_bad_name_skips_group(env: Env, name: object) -> None:
    """A missing, empty or non-str name sends no group."""
    env.fake.name = name
    env.plugin._eventcb_character_active()
    assert env.mud == ["dtrack skill backstab"]


def test_name_is_stripped(env: Env) -> None:
    """Spaces around the GMCP name are dropped."""
    env.fake.name = "  Testchar "
    env.plugin._eventcb_character_active()
    assert env.mud[1] == "group create Testchar! private"


@pytest.mark.parametrize("record", [{"is_character_active": False}, {}])
def test_inactive_event_sends_nothing(env: Env, record: dict[str, Any]) -> None:
    """Only the transition to active sends commands."""
    env.fake.record = record
    env.plugin._eventcb_character_active()
    assert env.mud == []
