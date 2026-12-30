"""Tests for the moons plugin, with a stubbed API."""

import ast
import re
from collections.abc import Callable, Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any, cast
from unittest.mock import MagicMock

import pytest

import aardwolf
from aardwolf.moons.libs import (
    COLOUR_SETTINGS,
    EVENT_ICEAGE_PASSED,
    ICEAGE_NOTE,
    MOONS_HINTS,
    RESET_LINES,
    RISING_REGEX,
    SETTING_REGEX,
    UNKNOWN_TEXT,
)

if TYPE_CHECKING:
    from bastproxy.libs.records import NetworkData
    from bastproxy.plugins.core.commands import CommandResult

    from aardwolf.moons.plugin._moons import MoonsPlugin

PLUGIN_ID = "plugins.aardwolf.moons"
TOPIC = "aardwolf.moons.window"


class FakeApi:
    """A stand-in for the bastproxy API that records what the plugin calls."""

    def __init__(self) -> None:
        self.settings: dict[str, object] = {
            "plotlength": 66,
            "reportchan": "gt",
            **{name: default for name, default, _ in COLOUR_SETTINGS.values()},
        }
        self.settings_added: list[tuple[Any, ...]] = []
        self.settings_kwargs: dict[str, dict[str, object]] = {}
        self.setting_sets: list[tuple[str, object]] = []
        self.setting_resets: list[str] = []
        self.record: dict[str, Any] = {}
        self.args: dict[str, Any] = {}
        self.gmcp_modules: list[list[str]] = []
        self.trigger_adds: list[tuple[str, str]] = []
        self.trigger_regs: dict[str, Callable[..., Any]] = {}
        self.provider_accepts = True
        self.provider_adds: list[tuple[object, ...]] = []
        self.provider_kwargs: list[dict[str, object]] = []
        self.snapshot: Callable[[], Any] | None = None
        self.changes: list[tuple[str, str]] = []
        self.actions: list[tuple[str, str, str, object]] = []
        self.action_ok = True

    def __call__(self, name: str) -> Callable[..., Any]:
        """Return the fake for an API name."""
        table: dict[str, Callable[..., Any]] = {
            "plugins.core.settings:setting.add": self._setting_add,
            "plugins.core.settings:setting.get": lambda pid, key: self.settings[key],
            "plugins.core.settings:setting.set": self._setting_set,
            "plugins.core.settings:setting.reset": self._setting_reset,
            "plugins.core.events:event.current.record.get": lambda: self.record,
            "plugins.core.commands:command.current.args.get": lambda: self.args,
            "libs.net.protocols:gmcp.modules.add": self.gmcp_modules.append,
            "plugins.core.triggers:trigger.add": self._trigger_add,
            "plugins.core.triggers:trigger.register": self._trigger_register,
            "plugins.core.web:web.provider.add": self._provider_add,
            "plugins.core.web:web.provider.changed.raise": lambda pid, name: self.changes.append(
                (pid, name)
            ),
            "plugins.core.web:web.window.action.send": self._action,
            "plugins.core.colors:colorcode.to.spans": lambda text: [
                {"text": text, "fg": None, "bg": None, "bold": False}
            ],
        }
        return table[name]

    def _setting_add(self, *args: object, **kwargs: object) -> None:
        self.settings_added.append(args)
        self.settings_kwargs[str(args[1])] = kwargs

    def _setting_set(self, pid: str, name: str, value: object) -> bool:
        self.setting_sets.append((name, value))
        self.settings[name] = value
        return True

    def _setting_reset(self, pid: str, name: str) -> None:
        self.setting_resets.append(name)

    def _trigger_add(self, name: str, regex: str, **kwargs: object) -> SimpleNamespace:
        self.trigger_adds.append((name, regex))
        return SimpleNamespace(success=True, trigger=SimpleNamespace(trigger_id=name))

    def _trigger_register(self, trigger_id: str, func: Callable[..., Any]) -> bool:
        self.trigger_regs[trigger_id] = func
        return True

    def _provider_add(self, *args: object, **kwargs: object) -> str | None:
        self.provider_adds.append(args)
        self.provider_kwargs.append(kwargs)
        self.snapshot = args[2]  # type: ignore[assignment]
        return TOPIC if self.provider_accepts else None

    def _action(self, owner: str, topic: str, action: str, value: object = None) -> bool:
        self.actions.append((owner, topic, action, value))
        return self.action_ok


class Env:
    """The plugin under test with its fake API and the notes and lines it sent."""

    def __init__(
        self, plugin: "MoonsPlugin", fake: FakeApi, notes: list[str], mud: list[str]
    ) -> None:
        self.plugin = plugin
        self.fake = fake
        self.notes = notes
        self.mud = mud

    def load(self) -> None:
        """Run after_load."""
        self.plugin._phook_initialize()

    def line(self, trigger: str, moon: str) -> None:
        """Deliver a line to a trigger callback, as the trigger event does."""
        self.fake.record = {"groups": (moon, "ea")}
        self.plugin._trigger_set() if trigger == "set" else self.plugin._trigger_rise()

    def command(self, handler: Callable[[], "CommandResult"], **args: object) -> "CommandResult":
        """Run a command handler with these arguments."""
        self.fake.args = dict(args)
        return handler()

    def known(self, black: int, grey: int, white: int) -> None:
        """Set the position of the three moons."""
        self.plugin.now = {"black": black, "grey": grey, "white": white}

    def view(self) -> dict[str, Any]:
        """Return the window as the provider serves it."""
        assert self.fake.snapshot is not None
        view = self.fake.snapshot()
        from bastproxy.libs.webview import validate_view

        validate_view(view)
        assert isinstance(view, dict)
        return view


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Env]:
    """Build a MoonsPlugin with a fake API."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from aardwolf.moons.plugin import _moons

    notes: list[str] = []
    mud: list[str] = []

    class FakeClient:
        def __init__(self, message: "NetworkData") -> None:
            self.message = message

        def __call__(self) -> None:
            notes.extend(str(item.line) for item in self.message)

    class FakeMud:
        def __init__(self, message: "NetworkData") -> None:
            self.message = message

        def __call__(self) -> None:
            mud.extend(str(item.line) for item in self.message)

    monkeypatch.setattr(_moons, "SendDataDirectlyToClient", FakeClient)
    monkeypatch.setattr(_moons, "SendDataDirectlyToMud", FakeMud)
    fake = FakeApi()
    plugin = _moons.MoonsPlugin.__new__(_moons.MoonsPlugin)
    plugin.plugin_id = PLUGIN_ID
    plugin.api = MagicMock(side_effect=fake)
    plugin._phook_init_plugin()
    yield Env(plugin, fake, notes, mud)


def counts(env: Env) -> tuple[int | None, int | None]:
    """Return the countdown and its duration, not narrowed by earlier assignments."""
    return env.plugin.countdown, env.plugin.countdowndur


def validator(env: Env, name: str) -> Callable[[object], str | None]:
    """Return the validator the plugin gave a setting."""
    return cast("Callable[[object], str | None]", env.fake.settings_kwargs[name]["validator"])


def test_plugin_is_discovered(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The loader's discovery finds the plugin without errors."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from bastproxy.libs.plugins.imputils import find_packages_and_plugins

    result = find_packages_and_plugins(Path(aardwolf.__file__).resolve().parent, "aardwolf.")
    assert not result.errors
    assert "aardwolf.moons" in {p["plugin_id"] for p in result.plugins}


def test_imports_no_other_plugin() -> None:
    """The plugin never imports another plugin."""
    root = Path(aardwolf.__file__).resolve().parent / "moons"
    for path in root.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                names = [node.module]
            for name in names:
                assert not name.startswith("aardwolf.") or name.startswith(
                    ("aardwolf.moons", "aardwolf._libs")
                )
                assert not name.startswith("bastproxy.plugins.") or name in (
                    "bastproxy.plugins._baseplugin",
                    "bastproxy.plugins.core.events",
                    "bastproxy.plugins.core.commands",
                )


# loading


def test_after_load_settings(env: Env) -> None:
    """after_load adds the plot length, the report channel and the five colours."""
    env.load()
    added = {args[1]: args for args in env.fake.settings_added}
    assert added["plotlength"][2:4] == (66, int)
    assert added["reportchan"][2:4] == ("gt", str)
    assert added["black_colour"][2] == "@x017"
    assert added["white_colour"][2] == "@W"
    assert added["grey_colour"][2] == "@x242"
    assert added["three_colour"][2] == "@G"
    assert added["three_bg_colour"][2] == ""
    assert len(added) == 7


def test_plotlength_validator(env: Env) -> None:
    """The plot length is 0 to 80."""
    env.load()
    check = validator(env, "plotlength")
    assert check(0) is None
    assert check(80) is None
    assert check(81) is not None
    assert check(-1) is not None


def test_colour_validators(env: Env) -> None:
    """The colours take one foreground code; the background an @z code or nothing."""
    env.load()
    for name in ("black_colour", "white_colour", "grey_colour", "three_colour"):
        check = validator(env, name)
        assert check("@r") is None
        assert check("@z017") is not None
        assert check("") is not None
    background = validator(env, "three_bg_colour")
    assert background("") is None
    assert background("@z017") is None
    assert background("@r") is not None


def test_after_load_gmcp_triggers_and_provider(env: Env) -> None:
    """after_load asks for the Comm module, adds both triggers and the view provider."""
    env.load()
    assert env.fake.gmcp_modules == [["Comm 1"]]
    assert env.fake.trigger_adds == [
        ("moons_moonsetting", SETTING_REGEX),
        ("moons_moonrising", RISING_REGEX),
    ]
    assert env.fake.trigger_regs["moons_moonsetting"] == env.plugin._trigger_set
    assert env.fake.trigger_regs["moons_moonrising"] == env.plugin._trigger_rise
    assert env.fake.provider_adds[0][:2] == (PLUGIN_ID, "window")
    kwargs = env.fake.provider_kwargs[0]
    assert kwargs["kind"] == "view"
    assert kwargs["hints"] == MOONS_HINTS
    assert MOONS_HINTS["open_on_first_view"] is True
    assert "open_on_change" not in MOONS_HINTS


def test_refused_provider_raises_no_change(env: Env) -> None:
    """A provider the web plugin refuses is never told about changes."""
    env.fake.provider_accepts = False
    env.load()
    env.line("set", "black")
    env.plugin._eventcb_tick()
    assert env.fake.changes == []


def test_reload_keeps_the_state(env: Env) -> None:
    """The moons and the countdown are kept over a plugin reload."""
    assert env.plugin.attributes_to_save_on_reload == ["now", "countdown", "countdowndur"]


# the trigger lines


def test_set_from_unknown(env: Env) -> None:
    """A falling moon that was unknown is set, redrawn, with no note."""
    env.load()
    env.line("set", "black")
    assert env.plugin.now["black"] == 12
    assert env.fake.changes == [(PLUGIN_ID, "window")]
    assert env.notes == []


def test_set_equal_does_not_redraw(env: Env) -> None:
    """A falling moon where it is expected changes nothing."""
    env.load()
    env.known(12, 0, 0)
    env.line("set", "black")
    assert env.fake.changes == []
    assert env.notes == []


def test_set_mismatch_notes_the_loss(env: Env) -> None:
    """A falling moon elsewhere is reset, noted and redrawn."""
    env.load()
    env.known(0, 0, 0)
    env.line("set", "grey")
    assert env.plugin.now["grey"] == 7
    assert env.notes == ["moonbot: lost the grey moon, had to reset"]
    assert env.fake.changes == [(PLUGIN_ID, "window")]


def test_rise_from_unknown(env: Env) -> None:
    """A rising moon that was unknown is set to 0 and redrawn."""
    env.load()
    env.line("rise", "white")
    assert env.plugin.now["white"] == 0
    assert env.fake.changes == [(PLUGIN_ID, "window")]
    assert env.notes == []


def test_rise_at_zero_is_known(env: Env) -> None:
    """A moon at 0 is known: rising again changes nothing."""
    env.load()
    env.known(0, 0, 0)
    env.line("rise", "black")
    assert env.fake.changes == []
    assert env.notes == []


def test_rise_mismatch_notes_the_loss(env: Env) -> None:
    """A rising moon elsewhere is reset, noted and redrawn."""
    env.load()
    env.known(5, 5, 5)
    env.line("rise", "black")
    assert env.plugin.now["black"] == 0
    assert env.notes == ["moonbot: lost the black moon, had to reset"]
    assert env.fake.changes == [(PLUGIN_ID, "window")]


def test_trigger_that_changes_nothing_leaves_the_countdown(env: Env) -> None:
    """A line that finds the moon where it was expected does not touch the countdown."""
    env.load()
    env.known(0, 7, 5)
    env.plugin.countdown = 7
    env.plugin.countdowndur = 3
    env.line("rise", "black")
    env.line("set", "grey")
    assert (env.plugin.countdown, env.plugin.countdowndur) == (7, 3)
    assert env.fake.changes == []


def prime_countdown(env: Env, countdown: int, duration: int) -> None:
    """Set the countdown state; a helper so a type checker keeps the attribute type wide."""
    env.plugin.countdown = countdown
    env.plugin.countdowndur = duration


@pytest.mark.parametrize(
    ("trigger", "moon", "known"),
    [
        ("rise", "black", (None, 5, 5)),
        ("set", "grey", (5, None, 5)),
        ("rise", "white", (5, 5, 3)),
        ("set", "black", (5, 5, 5)),
    ],
)
def test_trigger_that_moves_a_moon_clears_the_countdown(
    env: Env, trigger: str, moon: str, known: tuple[int | None, int | None, int | None]
) -> None:
    """A first-time set and a lost-moon reset both clear the countdown."""
    env.load()
    env.plugin.now = dict(zip(("black", "grey", "white"), known, strict=True))
    prime_countdown(env, 7, 3)
    env.line(trigger, moon)
    assert (env.plugin.countdown, env.plugin.countdowndur) == (None, None)
    assert env.fake.changes == [(PLUGIN_ID, "window")]


def test_lost_moon_mid_union_uses_the_recomputed_duration(env: Env) -> None:
    """After a reset in the middle of a union the next tick announces the recomputed length."""
    env.load()
    env.known(3, 3, 3)
    env.plugin.countdown = 0
    env.plugin.countdowndur = 9
    env.line("rise", "black")
    assert env.notes == ["moonbot: lost the black moon, had to reset"]
    env.plugin._eventcb_tick()
    # the moons are at 1, 4 and 4: the grey moon is up for 4 more ticks (4 to 7)
    assert env.plugin.now == {"black": 1, "grey": 4, "white": 4}
    assert (env.plugin.countdown, env.plugin.countdowndur) == (0, 4)
    assert env.notes[-1] == "@GThree moons are up for 4 ticks!@w"
    assert "3 moons are up for 4 ticks" in str(env.view())


def test_trigger_with_no_groups_is_ignored(env: Env) -> None:
    """A record without the moon changes nothing."""
    env.load()
    env.fake.record = {}
    env.plugin._trigger_set()
    env.fake.record = {"groups": ("purple",)}
    env.plugin._trigger_rise()
    assert env.plugin.now == {"black": None, "grey": None, "white": None}
    assert env.fake.changes == []


# the tick


def test_tick_unknown_moon_no_view_and_no_note(env: Env) -> None:
    """With a moon unknown a tick moves the known ones and raises nothing."""
    env.load()
    env.plugin.now = {"black": 3, "grey": None, "white": None}
    env.plugin._eventcb_tick()
    assert env.plugin.now["black"] == 4
    assert env.plugin.countdown is None
    assert env.fake.changes == []
    assert env.notes == []


def test_tick_advances_before_the_countdown(env: Env) -> None:
    """The moons move first, so the countdown sees the new positions."""
    env.load()
    env.known(47, 27, 59)
    env.plugin._eventcb_tick()
    assert env.plugin.now == {"black": 0, "grey": 0, "white": 0}
    assert (env.plugin.countdown, env.plugin.countdowndur) == (0, 8)
    assert env.notes == ["@GThree moons are up for 8 ticks!@w"]
    assert env.fake.changes == [(PLUGIN_ID, "window")]


def test_tick_note_every_union_tick(env: Env) -> None:
    """While the moons are up each tick tells the ticks left."""
    env.load()
    env.known(47, 27, 59)
    env.plugin._eventcb_tick()
    env.plugin._eventcb_tick()
    env.plugin._eventcb_tick()
    assert env.notes == [
        "@GThree moons are up for 8 ticks!@w",
        "@GThree moons are up for 7 ticks!@w",
        "@GThree moons are up for 6 ticks!@w",
    ]


def test_tick_countdown_to_the_union_and_recompute(env: Env) -> None:
    """The countdown reaching 0 announces the union; its end searches the next one."""
    env.load()
    env.known(7, 7, 7)
    env.plugin.countdown = 1
    env.plugin.countdowndur = 1
    env.plugin._eventcb_tick()
    assert (env.plugin.countdown, env.plugin.countdowndur) == (0, 1)
    assert env.notes == ["@GThree moons are up for 1 ticks!@w"]
    env.plugin._eventcb_tick()
    assert (env.plugin.countdown, env.plugin.countdowndur) == (51, 1)


def test_trigger_then_tick_and_tick_then_trigger(env: Env) -> None:
    """A falling line before a tick and one after it leave the moon one tick apart."""
    env.load()
    env.line("set", "black")
    env.plugin._eventcb_tick()
    assert env.plugin.now["black"] == 13
    env.known(12, 0, 0)
    env.plugin._eventcb_tick()
    env.line("set", "black")
    assert env.plugin.now["black"] == 12
    assert env.notes[-1] == "moonbot: lost the black moon, had to reset"


# connect, reset and settings events


def test_connect_resets_and_notes(env: Env) -> None:
    """A new session forgets the moons, empties the view and sends the reset note."""
    env.load()
    env.known(1, 2, 3)
    env.plugin.countdown = 4
    env.plugin.countdowndur = 2
    env.plugin._eventcb_connect()
    assert env.plugin.now == {"black": None, "grey": None, "white": None}
    assert counts(env) == (None, None)
    assert env.notes == RESET_LINES
    assert env.fake.changes == [(PLUGIN_ID, "window")]
    assert env.fake.actions == []


def test_setting_modified_redraws(env: Env) -> None:
    """A change of a setting that shows in the window redraws it."""
    env.load()
    env.plugin._eventcb_setting_modified()
    assert env.fake.changes == [(PLUGIN_ID, "window")]


# the ice age


@pytest.mark.parametrize(
    "start",
    [(5, 20, 33), (None, None, None), (None, 4, None)],
    ids=["known", "unknown", "one known"],
)
def test_iceage_zeroes_the_moons(env: Env, start: tuple[int | None, ...]) -> None:
    """Every moon is at 0 after the event, known before or not."""
    env.load()
    env.fake.changes.clear()
    env.plugin.now = {"black": start[0], "grey": start[1], "white": start[2]}
    env.plugin._eventcb_iceage_passed()
    assert env.plugin.now == {"black": 0, "grey": 0, "white": 0}


def test_iceage_clears_a_stale_countdown_and_the_tick_recomputes(env: Env) -> None:
    """The countdown is cleared; the next tick moves the moons to 1 and computes it again."""
    env.load()
    env.known(10, 10, 10)
    env.plugin.countdown = 4
    env.plugin.countdowndur = 2
    env.plugin._eventcb_iceage_passed()
    assert counts(env) == (None, None)
    env.plugin._eventcb_tick()
    assert env.plugin.now == {"black": 1, "grey": 1, "white": 1}
    # all three are up at 1 until grey goes down at 8: a union now, for 7 ticks
    assert counts(env) == (0, 7)


def test_iceage_one_note_and_one_redraw(env: Env) -> None:
    """One note and one redraw per event; the note is the plain text."""
    env.load()
    env.known(1, 2, 3)
    env.plugin._eventcb_iceage_passed()
    assert env.notes == ["moonbot: the ice age reset the moons"]
    assert env.notes == [ICEAGE_NOTE]
    assert env.fake.changes == [(PLUGIN_ID, "window")]
    assert env.fake.actions == []


def tick_to(env: Env, ticks: int) -> None:
    """Run ticks, as the comm.tick event does."""
    for _ in range(ticks):
        env.plugin._eventcb_tick()


def test_iceage_then_the_falls_of_the_log_note_no_loss(env: Env) -> None:
    """Grey falls 7 ticks, black 12 and white 15 after the event: no lost note."""
    env.load()
    env.plugin._eventcb_iceage_passed()
    env.notes.clear()
    tick_to(env, 7)
    env.line("set", "grey")
    tick_to(env, 5)
    env.line("set", "black")
    tick_to(env, 3)
    env.line("set", "white")
    assert not [note for note in env.notes if "lost" in note]
    assert env.plugin.now == {"black": 15, "grey": 15, "white": 15}


def test_iceage_then_the_long_run_of_the_log_notes_no_loss(env: Env) -> None:
    """Black rises at 1392 ticks, white falls at 1395 and grey rises at 1400: no lost note."""
    env.load()
    env.plugin._eventcb_iceage_passed()
    env.notes.clear()
    tick_to(env, 1392)
    env.line("rise", "black")
    tick_to(env, 3)
    env.line("set", "white")
    tick_to(env, 5)
    env.line("rise", "grey")
    assert not [note for note in env.notes if "lost" in note]


def test_iceage_callback_is_registered_for_the_event() -> None:
    """The callback is registered for the iceage plugin's event, by name."""
    from aardwolf.moons.plugin._moons import MoonsPlugin

    registered = getattr(MoonsPlugin._eventcb_iceage_passed, "event_registration", [])
    assert [item["event_name"] for item in registered] == [EVENT_ICEAGE_PASSED]


def test_plugin_depends_on_iceage() -> None:
    """The plugin that raises the event is loaded with the moons."""
    from aardwolf import moons

    assert "plugins.aardwolf.iceage" in moons.PLUGIN_DEPENDENCIES


# the window


def test_window_unknown_has_empty_line_and_menu(env: Env) -> None:
    """With the moons unknown the window holds the empty-state line and the menu."""
    env.load()
    view = env.view()
    assert view["body"][0]["lines"][0]["spans"][0]["text"] == UNKNOWN_TEXT
    assert "badge" not in view
    assert len(view["menu"]) == 6


def test_window_known(env: Env) -> None:
    """With the moons known the window has the three rows, the union line and a badge."""
    env.load()
    env.known(0, 0, 0)
    view = env.view()
    assert len(view["body"][0]["lines"]) == 4
    assert view["badge"][0]["text"] == "@G Moons: 8 @w"
    row = view["body"][0]["lines"][0]["spans"][0]["text"]
    assert len(re.findall(r"@x220\.|@x017O|@GO@w", row)) == 67


def test_window_uses_the_settings(env: Env) -> None:
    """The plot length and the colours come from the settings."""
    env.load()
    env.known(0, 0, 0)
    env.fake.settings.update(plotlength=0, black_colour="@r", three_bg_colour="@z017")
    view = env.view()
    row = view["body"][0]["lines"][0]["spans"][0]["text"]
    assert row == "@x220[@G@z017O@w@x220]"
    env.known(20, 20, 20)
    row = env.view()["body"][0]["lines"][0]["spans"][0]["text"]
    assert row == "@x220[@x220.@x220]"


def test_window_menu_validates_with_background_set(env: Env) -> None:
    """The menu is within the cap and validates with an invalid stored colour."""
    env.load()
    env.fake.settings["black_colour"] = "nonsense"
    view = env.view()
    count = len(view["menu"]) + sum(len(item.get("items", [])) for item in view["menu"])
    assert count == 25
    from bastproxy.libs.webview import MAX_MENU_ITEMS

    assert count <= MAX_MENU_ITEMS


# commands


def test_command_plot(env: Env) -> None:
    """plot shows one line per moon, or the unknown text."""
    env.load()
    result = env.command(env.plugin._command_plot)
    assert result.message == [UNKNOWN_TEXT]
    env.known(12, 7, 15)
    env.fake.settings["plotlength"] = 3
    result = env.command(env.plugin._command_plot)
    assert result.message == ["[O...] black", "[O...] grey", "[O...] white"]


def test_command_union(env: Env) -> None:
    """union shows the offset and the duration, or nil nil."""
    env.load()
    assert env.command(env.plugin._command_union).message == ["nil\tnil"]
    env.known(8, 8, 8)
    assert env.command(env.plugin._command_union).message == ["52\t1"]
    env.known(0, 0, 0)
    assert env.command(env.plugin._command_union).message == ["0\t8"]


def test_command_print_shows_zero(env: Env) -> None:
    """print shows nil for an unknown moon and 0 for a moon at 0."""
    env.load()
    env.plugin.now = {"black": 0, "grey": None, "white": 12}
    result = env.command(env.plugin._command_print)
    assert result.message == ["Black=0 Grey=nil White=12"]


def test_command_report_with_channel(env: Env) -> None:
    """report with a channel sends the union text to it."""
    env.load()
    env.known(8, 8, 8)
    result = env.command(env.plugin._command_report, channel="clan")
    assert result.success
    assert result.message == []
    assert env.mud == ["clan Next Union in 52 ticks (26m) for 1 ticks (30s)."]


def test_command_report_default_channel_and_now(env: Env) -> None:
    """report with no channel uses the reportchan setting; at offset 0 it says up now."""
    env.load()
    env.known(0, 0, 0)
    env.command(env.plugin._command_report, channel="")
    env.fake.settings["reportchan"] = "gossip"
    env.command(env.plugin._command_report)
    assert env.mud == [
        "gt 3 moons are up for 8 ticks (4m)!!",
        "gossip 3 moons are up for 8 ticks (4m)!!",
    ]


def test_command_report_unknown_sends_nothing(env: Env) -> None:
    """report with a moon unknown tells the user and sends nothing."""
    env.load()
    result = env.command(env.plugin._command_report, channel="gt")
    assert result.message == ["The position of one or more moons is unknown"]
    assert env.mud == []


def test_command_mreset(env: Env) -> None:
    """mreset forgets everything and empties the view; it does not hide the window."""
    env.load()
    env.known(1, 2, 3)
    env.plugin.countdown = 3
    env.plugin.countdowndur = 1
    result = env.command(env.plugin._command_mreset)
    assert result.message == RESET_LINES
    assert env.plugin.now == {"black": None, "grey": None, "white": None}
    assert counts(env) == (None, None)
    assert env.fake.changes == [(PLUGIN_ID, "window")]
    assert env.fake.actions == []
    assert env.view()["body"][0]["lines"][0]["spans"][0]["text"] == UNKNOWN_TEXT


def test_command_defaults_resets_every_setting(env: Env) -> None:
    """The reset item restores the colours, the plot length and the report channel."""
    env.load()
    env.command(env.plugin._command_defaults)
    assert env.fake.setting_resets == [
        "plotlength",
        "reportchan",
        "black_colour",
        "white_colour",
        "grey_colour",
        "three_colour",
        "three_bg_colour",
    ]


# window actions


@pytest.mark.parametrize("name", ["show", "hide", "toggle"])
def test_plain_window_commands(env: Env, name: str) -> None:
    """show, hide and toggle send their action for the plugin's own topic."""
    env.load()
    result = env.command(getattr(env.plugin, f"_command_{name}"))
    assert result.success
    assert env.fake.actions == [(PLUGIN_ID, TOPIC, name, None)]


@pytest.mark.parametrize(
    ("state", "value"), [("", None), ("on", True), ("off", False), ("ON", True)]
)
def test_command_shade(env: Env, state: str, value: object) -> None:
    """shade toggles with no argument and takes on or off."""
    env.load()
    assert env.command(env.plugin._command_shade, state=state).success
    assert env.fake.actions == [(PLUGIN_ID, TOPIC, "shade", value)]


def test_command_shade_refuses_other_text(env: Env) -> None:
    """shade with another word sends nothing."""
    env.load()
    assert not env.command(env.plugin._command_shade, state="maybe").success
    assert env.fake.actions == []


def test_command_position(env: Env) -> None:
    """position sends the anchor."""
    env.load()
    assert env.command(env.plugin._command_position, position="top_right").success
    assert env.fake.actions == [(PLUGIN_ID, TOPIC, "position", "top_right")]


@pytest.mark.parametrize("value", ["middle", "", "TOP", None])
def test_command_position_refuses(env: Env, value: object) -> None:
    """An unknown anchor is a failure and nothing is sent."""
    env.load()
    result = env.command(env.plugin._command_position, position=value)
    assert not result.success
    assert env.fake.actions == []


def test_command_maxlines(env: Env) -> None:
    """maxlines sends the number as an int."""
    env.load()
    assert env.command(env.plugin._command_maxlines, lines="250").success
    assert env.command(env.plugin._command_maxlines, lines="0").success
    assert env.command(env.plugin._command_maxlines, lines="1000").success
    assert env.fake.actions == [
        (PLUGIN_ID, TOPIC, "max_lines", 250),
        (PLUGIN_ID, TOPIC, "max_lines", 0),
        (PLUGIN_ID, TOPIC, "max_lines", 1000),
    ]


@pytest.mark.parametrize("value", ["-1", "1001", "abc", "", None, "1.5"])
def test_command_maxlines_refuses(env: Env, value: object) -> None:
    """A bad number is a failure and nothing is sent."""
    env.load()
    result = env.command(env.plugin._command_maxlines, lines=value)
    assert not result.success
    assert env.fake.actions == []


def test_window_command_reports_a_refusal(env: Env) -> None:
    """A False from the API is reported as a failure."""
    env.load()
    env.fake.action_ok = False
    result = env.command(env.plugin._command_show)
    assert not result.success
    assert "Could not send show" in result.message[0]


def test_window_command_without_a_provider(env: Env) -> None:
    """With the provider refused no action is sent and the command fails."""
    env.fake.provider_accepts = False
    env.load()
    assert not env.command(env.plugin._command_hide).success
    assert env.fake.actions == []
