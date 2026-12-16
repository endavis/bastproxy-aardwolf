"""Tests for the chatwin plugin, with a stubbed API, one per branch of the original.

The colour helpers of the fake are those of the core colors plugin, so the colour tests are
real. The chat text and the names are made up.
"""

import argparse
import ast
import dataclasses
import json
import re
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any
from unittest.mock import MagicMock

import pytest

import aardwolf
from aardwolf.chatwin.libs import (
    CHAT_HINTS,
    DATE_FORMATS,
    INIT_CHANNEL_KEYS,
    INIT_NONCHANNEL_KEYS,
    NONCHANNEL_TRIGGERS,
    NOT_FOUND,
)

if TYPE_CHECKING:
    from bastproxy.plugins.core.commands import CommandResult

    from aardwolf.chatwin.plugin import _chatwin

PLUGIN_ID = "plugins.aardwolf.chatwin"
STAMP = "[S] "
TRIGGER_NAMES = {name for name, _ in NONCHANNEL_TRIGGERS}


def to_spans(text: str) -> list[dict[str, Any]]:
    """Convert colour codes with the core colour plugin's own tokenizer."""
    from bastproxy.plugins.core.colors.libs._spans import line_spans
    from bastproxy.plugins.core.colors.libs._tokenizer import tokenize

    return [dataclasses.asdict(span) for span in line_spans(tokenize(text))]


def to_tokens(text: str) -> list[tuple[str, str]]:
    """The (raw, visible) pairs of a text."""
    from bastproxy.plugins.core.colors.libs._tokenizer import tokenize

    return [(token.raw, token.visible) for token in tokenize(text)]


def strip(text: str) -> str:
    """Remove the colour codes with the core tokenizer."""
    from bastproxy.plugins.core.colors.libs._tokenizer import strip_colorcodes

    return strip_colorcodes(text)


class FakeApi:
    """A stand-in for the bastproxy API that records the calls and drives the triggers."""

    def __init__(self) -> None:
        self.settings: dict[str, Any] = {}
        self.setting_defs: dict[str, tuple[Any, ...]] = {}
        self.sets: list[tuple[str, Any]] = []
        self.record: dict[str, Any] = {}
        self.args: dict[str, Any] = {}
        self.modules: list[list[str]] = []
        self.triggers: dict[str, dict[str, Any]] = {}
        self.callbacks: dict[str, Callable[..., Any]] = {}
        self.provider_accepts = True
        self.provider_adds: list[tuple[object, ...]] = []
        self.provider_kwargs: list[dict[str, object]] = []
        self.changes: list[tuple[str, str]] = []
        self.on_set: Callable[[], None] | None = None
        # the chatecho plugin's API: present, a recorder of the hiding calls, the muted names
        self.echo_loaded = True
        self.hiding: list[tuple[bool, str]] = []
        self.muted: set[str] = set()

    def __call__(self, name: str) -> Callable[..., Any]:
        """Return the fake for an API name."""
        table: dict[str, Callable[..., Any]] = {
            "plugins.core.settings:setting.add": self._setting_add,
            "plugins.core.settings:setting.get": lambda pid, key: self.settings[key],
            "plugins.core.settings:setting.set": self._setting_set,
            "plugins.core.events:event.current.record.get": lambda: self.record,
            "plugins.core.commands:command.current.args.get": lambda: self.args,
            "libs.net.protocols:gmcp.modules.add": self.modules.append,
            "plugins.core.triggers:trigger.add": self._trigger_add,
            "plugins.core.triggers:trigger.register": self._trigger_register,
            "plugins.core.triggers:trigger.toggle.enable": self._trigger_enable,
            "plugins.core.web:web.provider.add": self._provider_add,
            "plugins.core.web:web.provider.changed.raise": lambda pid, name: self.changes.append(
                (pid, name)
            ),
            "plugins.core.colors:colorcode.to.spans": to_spans,
            "plugins.core.colors:colorcode.to.tokens": to_tokens,
            "plugins.core.colors:colorcode.strip": strip,
            "libs.api:api.exists": lambda name: self.echo_loaded,
            "plugins.aardwolf.chatecho:enable.hiding": lambda flag, pid: self.hiding.append(
                (flag, pid)
            ),
            "plugins.aardwolf.chatecho:check.if.muted": lambda player: player.lower() in self.muted,
        }
        return table[name]

    def _setting_add(
        self, pid: str, name: str, default: object, stype: object, *rest: object, **kw: object
    ) -> None:
        self.setting_defs[name] = (default, stype, rest, kw)
        self.settings[name] = default

    def _setting_set(self, pid: str, name: str, value: object) -> bool:
        self.sets.append((name, value))
        self.settings[name] = value
        if self.on_set:
            self.on_set()
        return True

    def _trigger_add(self, name: str, regex: str, **kwargs: object) -> SimpleNamespace:
        self.triggers[name] = {"regex": regex, "enabled": kwargs.get("enabled", True)}
        return SimpleNamespace(success=True, trigger=SimpleNamespace(trigger_id=name))

    def _trigger_register(self, trigger_id: str, func: Callable[..., Any]) -> bool:
        self.callbacks[trigger_id] = func
        return True

    def _trigger_enable(self, name: str, flag: bool) -> bool:
        self.triggers[name]["enabled"] = flag
        return True

    def _provider_add(self, *args: object, **kwargs: object) -> bool:
        self.provider_adds.append(args)
        self.provider_kwargs.append(kwargs)
        return self.provider_accepts

    def enabled(self) -> set[str]:
        """The names of the enabled triggers."""
        return {name for name, trigger in self.triggers.items() if trigger["enabled"]}


class Env:
    """The plugin under test with its fake API."""

    def __init__(self, plugin: "_chatwin.ChatwinPlugin", fake: FakeApi, home: Path) -> None:
        self.plugin = plugin
        self.fake = fake
        self.home = home

    def comm(self, msg: object, chan: object = "say", **extra: object) -> None:
        """A GMCP comm.channel message arrives."""
        self.fake.record = {"data": {"msg": msg, "chan": chan, "player": "Zed", **extra}}
        self.plugin._eventcb_comm()

    def feed(self, text: str) -> SimpleNamespace:
        """A line arrives: run the enabled triggers whose regex matches its plain text."""
        line = SimpleNamespace(colorcoded=text, noansi=strip(text), send=True)
        for name, trigger in list(self.fake.triggers.items()):
            if trigger["enabled"] and re.match(trigger["regex"], line.noansi):
                self.fake.record = {"line": line, "trigger_name": name}
                self.fake.callbacks[name]()
        return line

    def run(self, command: str, *words: str) -> "CommandResult":
        """Parse the words with the command's declared arguments, then run it."""
        method = getattr(self.plugin, f"_command_{command}")
        parser = argparse.ArgumentParser(exit_on_error=False)
        for item in method.command_data.arguments:
            parser.add_argument(*item["args"], **item["kwargs"])
        self.fake.args = vars(parser.parse_args(list(words)))
        result: CommandResult = method()
        return result

    def lines(self, index: int = 0) -> list[str]:
        """The scrollback of a tab."""
        return list(self.plugin.tabs[index].lines)

    def log(self) -> str:
        """The text of the log file."""
        return (self.home / "ChatLog.txt").read_text(encoding="utf-8")


def make_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, provider_accepts: bool = True) -> Env:
    """Build a ChatwinPlugin with a fake API and load it."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    # importing bastproxy needs BASTPROXY_HOME, so the plugin module is imported here
    from aardwolf.chatwin.plugin import _chatwin

    fake = FakeApi()
    fake.provider_accepts = provider_accepts
    plugin = _chatwin.ChatwinPlugin.__new__(_chatwin.ChatwinPlugin)
    plugin.plugin_id = PLUGIN_ID
    plugin.plugin_info = SimpleNamespace(data_directory=tmp_path)  # type: ignore[assignment]
    plugin.api = MagicMock(side_effect=fake)
    plugin._phook_init_plugin()
    plugin._phook_initialize()
    fake.on_set = plugin._eventcb_setting_modified
    fake.changes.clear()
    return Env(plugin, fake, tmp_path)


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Env]:
    """The plugin loaded, with a fixed timestamp."""
    monkeypatch.setattr(time, "strftime", lambda fmt, *a: STAMP if fmt else "")
    yield make_env(monkeypatch, tmp_path)


def test_plugin_is_discovered(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The loader's discovery finds the plugin without errors."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from bastproxy.libs.plugins.imputils import find_packages_and_plugins

    result = find_packages_and_plugins(Path(aardwolf.__file__).resolve().parent, "aardwolf.")
    assert not result.errors
    assert "aardwolf.chatwin" in {p["plugin_id"] for p in result.plugins}


def test_plugin_imports_no_other_plugin() -> None:
    """A plugin reaches another through its API: only aardwolf._libs and its own package."""
    root = Path(aardwolf.__file__).resolve().parent / "chatwin"
    own = ("aardwolf._libs", "aardwolf.chatwin")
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


# capture


def test_after_load_requests_comm_and_adds_settings_triggers_provider(env: Env) -> None:
    fake = env.fake
    assert fake.modules == [["Comm 1"]]
    defaults = {name: definition[:2] for name, definition in fake.setting_defs.items()}
    assert defaults == {
        "date_format": ("[%d %b %H:%M:%S] ", str),
        "log_to_file": (False, bool),
        "log_colour_codes": (True, bool),
        "log_timestamps": (True, bool),
        "log_file_size": (0.0, float),
        "saved_lines": (1000, int),
    }
    assert fake.setting_defs["date_format"][3]["choices"] == [f.format for f in DATE_FORMATS]
    assert fake.setting_defs["date_format"][3]["nocolor"] is True
    assert {name: t["regex"] for name, t in fake.triggers.items()} == dict(NONCHANNEL_TRIGGERS)
    assert set(fake.callbacks) == TRIGGER_NAMES
    # added disabled, then enabled because every default tab captures every chat
    assert fake.enabled() == TRIGGER_NAMES
    assert fake.provider_adds == [(PLUGIN_ID, "chat", env.plugin._provider_chat)]
    assert fake.provider_kwargs == [{"kind": "view", "hints": CHAT_HINTS}]
    assert CHAT_HINTS == {
        "title": "Communication Log",
        "open_on_change": True,
        "empty": "No chats yet",
    }


def test_triggers_are_added_disabled(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    seen: list[object] = []
    original = FakeApi._trigger_add

    def add(self: FakeApi, name: str, regex: str, **kwargs: object) -> SimpleNamespace:
        seen.append(kwargs.get("enabled"))
        return original(self, name, regex, **kwargs)

    monkeypatch.setattr(FakeApi, "_trigger_add", add)
    make_env(monkeypatch, tmp_path)
    assert seen == [False] * 7


def test_gmcp_channel_message_is_stored_in_capturing_tabs(env: Env) -> None:
    env.run("tab_add")
    env.plugin.tabs[1].channels["say"] = False
    env.comm("@Rhello there")
    assert env.lines(0) == [f"@w{STAMP}@Rhello there"]
    assert env.lines(1) == []
    assert env.plugin.tabs[0].unread == 1


def test_gmcp_bad_data_is_ignored(env: Env) -> None:
    for data in (None, "text", ["a"], 5):
        env.fake.record = {"data": data}
        env.plugin._eventcb_comm()
    assert env.lines() == []
    assert env.fake.changes == []


def test_gmcp_empty_msg_is_stored_as_a_stamped_empty_line(env: Env) -> None:
    # Lua truthiness: "" is truthy in the original, so an empty msg is stored (L943)
    env.comm("")
    assert env.lines() == ["@w" + STAMP]
    env.fake.record = {"data": {"chan": "say"}}
    env.plugin._eventcb_comm()
    assert env.lines() == ["@w" + STAMP, "@w" + STAMP]


def test_donation_dropped_when_no_tab_captures_clan_donations(env: Env) -> None:
    env.plugin.tabs[0].nonchannels["clan_donations"] = False
    env.comm("CLAN ANNOUNCEMENT: Zed has donated 5 gold", "claninfo")
    env.comm("@RCLAN ANNOUNCEMENT: Zed has donated 5 gold", "claninfo")
    assert env.lines() == []
    env.comm("CLAN ANNOUNCEMENT: Zed2 has donated 5 gold", "claninfo")
    assert len(env.lines()) == 1


def test_donation_kept_when_a_tab_captures_clan_donations(env: Env) -> None:
    env.run("tab_add")
    env.plugin.tabs[0].nonchannels["clan_donations"] = False
    env.comm("CLAN ANNOUNCEMENT: Zed has donated 5 gold", "claninfo")
    assert len(env.lines(0)) == 1
    assert len(env.lines(1)) == 1


def test_channel_captured_by_no_tab_is_logged_but_stored_nowhere(env: Env) -> None:
    env.fake.settings["log_to_file"] = True
    env.plugin.tabs[0].channels["say"] = False
    env.comm("quiet words", "say")
    assert env.lines() == []
    assert env.log() == f"@w{STAMP}quiet words\n"
    assert env.plugin.tabs[0].channels["say"] is False


def test_channel_off_in_one_tab_still_goes_to_capturing_tab(env: Env) -> None:
    env.run("tab_add")
    env.plugin.tabs[0].channels["gossip"] = False
    env.comm("news", "gossip")
    assert env.lines(0) == []
    assert env.lines(1) == [f"@w{STAMP}news"]


def test_unseen_channel_added_to_every_tab_captured(env: Env) -> None:
    env.run("tab_add")
    env.comm("hi", "zorkchat")
    assert [tab.channels["zorkchat"] for tab in env.plugin.tabs] == [True, True]
    assert len(env.lines(0)) == len(env.lines(1)) == 1


def test_new_tab_gets_default_but_not_learned_channels_until_next_message(env: Env) -> None:
    env.comm("hi", "zorkchat")
    env.run("tab_add")
    new = env.plugin.tabs[1]
    assert set(INIT_CHANNEL_KEYS) <= set(new.channels)
    assert "zorkchat" not in new.channels
    env.comm("again", "zorkchat")
    assert new.channels["zorkchat"] is True
    assert env.lines(1) == [f"@w{STAMP}again"]


def test_nonchannel_trigger_enabled_only_while_some_tab_captures(env: Env) -> None:
    env.run("tab_add")
    env.run("tab_nonchannels", "1", "info", "off")
    assert "info" in env.fake.enabled()
    env.run("tab_nonchannels", "2", "info", "off")
    assert "info" not in env.fake.enabled()
    assert env.fake.enabled() == TRIGGER_NAMES - {"info"}
    env.run("tab_nonchannels", "2", "info", "on")
    assert "info" in env.fake.enabled()


def test_genocide_line_stored_under_warfare(env: Env) -> None:
    env.run("tab_add")
    env.plugin.tabs[0].nonchannels["warfare"] = False
    env.feed("GENOCIDE: Zed has declared genocide on goblins")
    env.feed("WARFARE: a war begins")
    assert env.lines(0) == []
    assert env.lines(1) == [
        f"@w{STAMP}GENOCIDE: Zed has declared genocide on goblins",
        f"@w{STAMP}WARFARE: a war begins",
    ]


@pytest.mark.parametrize(
    ("text", "key"),
    [
        ("Remort Auction: a sword", "remort_auction"),
        ("Global Quest: begins", "global_quest"),
        ("INFO: something", "info"),
        ("RAIDINFO: a raid", "raidinfo"),
        ("CLANINFO: a clan thing", "claninfo"),
    ],
)
def test_each_nonchannel_trigger_stores_under_its_key(env: Env, text: str, key: str) -> None:
    env.run("tab_add")
    for tab in env.plugin.tabs[:1]:
        tab.nonchannels[key] = False
    env.feed(text)
    assert env.lines(0) == []
    assert env.lines(1) == [f"@w{STAMP}{text}"]


def test_nonchannel_line_is_not_omitted(env: Env) -> None:
    line = env.feed("INFO: something")
    assert line.send is True
    assert len(env.lines()) == 1


def test_remote_social_plain_white_single_style_accepted(env: Env) -> None:
    env.feed("*Zed waves at you.")
    assert env.lines() == [f"@w{STAMP}*Zed waves at you."]


def test_remote_social_dark_cyan_first_accepted(env: Env) -> None:
    env.feed("@c*Zed waves at @Ryou.")
    assert len(env.lines()) == 1


def test_remote_social_bright_magenta_first_accepted(env: Env) -> None:
    env.feed("@M*Zed waves at @Gyou.")
    assert len(env.lines()) == 1


def test_remote_social_other_colour_rejected(env: Env) -> None:
    env.feed("@R*Zed waves at you.")
    assert env.lines() == []


def test_remote_social_multi_style_white_rejected(env: Env) -> None:
    env.feed("*Zed waves at @Ryou.")
    assert env.lines() == []


def test_remote_social_known_false_match_rejected(env: Env) -> None:
    env.feed("@c*Crash*, the old door smashes open.")
    assert env.lines() == []


def test_remote_socials_trigger_gated_like_others(env: Env) -> None:
    assert "remote_socials" in env.fake.enabled()
    env.run("tab_nonchannels", "1", "remote_socials", "off")
    assert "remote_socials" not in env.fake.enabled()
    env.feed("*Zed waves at you.")
    assert env.lines() == []


def test_trigger_with_a_line_that_has_no_text_is_ignored(env: Env) -> None:
    env.fake.record = {"line": SimpleNamespace(colorcoded=None), "trigger_name": "info"}
    env.fake.callbacks["info"]()
    env.fake.callbacks["remote_socials"]()
    assert env.lines() == []


def test_control_characters_are_removed(env: Env) -> None:
    env.comm("a\x07b\tc")
    assert env.lines() == [f"@w{STAMP}abc"]


@pytest.mark.parametrize("index", range(len(DATE_FORMATS)))
def test_timestamp_command_sets_each_allowed_format(env: Env, index: int) -> None:
    result = env.run("timestamp", str(index))
    assert result.success
    assert env.fake.sets[-1] == ("date_format", DATE_FORMATS[index].format)
    assert result.message == [DATE_FORMATS[index].note]


def test_timestamp_command_rejects_out_of_range(env: Env) -> None:
    result = env.run("timestamp", "7")
    assert not result.success
    assert env.fake.sets == []
    with pytest.raises(argparse.ArgumentError):
        env.run("timestamp", "x")


def test_timestamp_command_lists_the_formats(env: Env) -> None:
    result = env.run("timestamp")
    assert len(result.message) == 7
    assert result.message[3].startswith("* 3: 30 Aug 13:29:49")


def test_no_timestamp_with_empty_format(env: Env) -> None:
    env.fake.settings["date_format"] = ""
    env.comm("plain")
    assert env.lines() == ["plain"]


# tabs


def test_tab_add_with_defaults(env: Env) -> None:
    result = env.run("tab_add")
    assert result.success
    assert [tab.id for tab in env.plugin.tabs] == ["t1", "t2"]
    assert env.plugin.tabs[1].name is None
    assert env.plugin.tabs[1].nonchannels == dict.fromkeys(env.plugin.tabs[0].nonchannels, True)


def test_tab_add_named_existing_returns_it(env: Env) -> None:
    env.run("tab_add", "Clan")
    assert env.plugin.tabs[1].name == "Clan"
    result = env.run("tab_add", "clan")
    assert len(env.plugin.tabs) == 2
    assert result.message == ["Tab 2 already has that name."]
    env.run("tab_add", "2")
    assert len(env.plugin.tabs) == 2


def test_tab_ids_are_not_reused_after_a_removal(env: Env) -> None:
    env.run("tab_add")
    env.run("tab_remove", "1")
    env.run("tab_add")
    assert [tab.id for tab in env.plugin.tabs] == ["t2", "t3"]


def test_tab_name_trims_and_empty_clears(env: Env) -> None:
    env.run("tab_name", "1", "  My", "chats ")
    assert env.plugin.tabs[0].name == "My chats"
    env.run("tab_name", "1")
    assert env.plugin.tabs[0].name is None


def test_tab_name_unknown_not_found(env: Env) -> None:
    result = env.run("tab_name", "9", "x")
    assert (result.success, result.message) == (False, [NOT_FOUND])


def test_tab_remove_refused_below_two(env: Env) -> None:
    result = env.run("tab_remove", "1")
    assert not result.success
    assert len(env.plugin.tabs) == 1


def test_tab_remove_leaves_the_triggers_as_they_were(env: Env) -> None:
    # removeTab (L408-423) does not enable or disable triggers, unlike the capture edits
    env.run("tab_add")
    env.run("tab_nonchannels", "1", "info", "off")
    assert "info" in env.fake.enabled()
    env.run("tab_remove", "2")
    assert [tab.id for tab in env.plugin.tabs] == ["t1"]
    assert "info" in env.fake.enabled()


def test_tab_remove_unknown_not_found(env: Env) -> None:
    env.run("tab_add")
    result = env.run("tab_remove", "nope")
    assert (result.success, result.message) == (False, [NOT_FOUND])
    assert len(env.plugin.tabs) == 2


def test_tab_clear_clears_one_tab(env: Env) -> None:
    env.run("tab_add")
    env.comm("hi")
    env.run("tab_clear", "1")
    assert env.lines(0) == []
    assert env.plugin.tabs[0].unread == 0
    assert env.lines(1) == [f"@w{STAMP}hi"]


def test_tab_clear_unknown_not_found_text(env: Env) -> None:
    result = env.run("tab_clear", "9")
    assert not result.success
    assert result.message == ["CommLog Error 404: Tab not found."]


def test_tab_read_clears_one(env: Env) -> None:
    env.run("tab_add")
    env.comm("hi")
    env.run("tab_read", "1")
    assert [tab.unread for tab in env.plugin.tabs] == [0, 1]


def test_tab_read_without_arg_clears_all(env: Env) -> None:
    env.run("tab_add")
    env.comm("hi")
    env.run("tab_read")
    assert [tab.unread for tab in env.plugin.tabs] == [0, 0]


def test_tab_read_unknown_not_found(env: Env) -> None:
    assert env.run("tab_read", "9").message == [NOT_FOUND]


def test_tab_channels_list_and_set_recomputes_gate(env: Env) -> None:
    listing = env.run("tab_channels", "1")
    assert len(listing.message) == len(INIT_CHANNEL_KEYS)
    assert "on   say" in listing.message
    assert env.run("tab_channels", "1", "say", "off").message == ["Channel say is off."]
    assert env.plugin.tabs[0].channels["say"] is False
    assert env.run("tab_channels", "1", "say").message == ["Channel say is off."]
    env.comm("lost", "say")
    assert env.lines() == []


def test_tab_channels_unknown_channel_refused(env: Env) -> None:
    result = env.run("tab_channels", "1", "nosuch", "off")
    assert not result.success
    assert "nosuch" not in env.plugin.tabs[0].channels
    assert env.run("tab_channels", "9").message == [NOT_FOUND]


def test_tab_nonchannels_lists_with_labels(env: Env) -> None:
    listing = env.run("tab_nonchannels", "1").message
    assert "on   warfare  (WARFARE:)" in listing
    assert len(listing) == 8
    assert env.run("tab_nonchannels", "1", "nosuch").success is False
    assert env.run("tab_nonchannels", "9").message == [NOT_FOUND]


def test_log_commands_toggle_and_set(env: Env) -> None:
    assert env.run("log").message == ["Logging to file is now ENABLED."]
    assert env.fake.settings["log_to_file"] is True
    assert env.run("log").message == ["Logging to file is now DISABLED."]
    assert env.run("log", "on").message == ["Logging to file is now ENABLED."]
    assert env.run("log", "off").message == ["Logging to file is now DISABLED."]
    assert env.run("log_colours").message == ["Color codes will be stripped from the log file."]
    assert env.run("log_colours", "on").message == ["Color codes will be included in the log file."]
    assert env.run("log_timestamps").message == ["Timestamps will not be included in the log file."]
    assert env.run("log_timestamps", "on").message == [
        "Timestamps will be included in the log file."
    ]
    assert env.run("log_split", "0").message == ["Log file will not be split."]
    assert env.run("log_split", "2.5").message == ["Log files will be split at 2.5 MB."]
    assert env.fake.settings["log_file_size"] == 2.5


def test_log_split_rejects_non_number(env: Env) -> None:
    with pytest.raises(argparse.ArgumentError):
        env.run("log_split", "big")
    assert env.fake.sets == []


def test_show_lists_tabs_and_settings(env: Env) -> None:
    env.run("tab_name", "1", "Main")
    env.comm("hi")
    lines = env.run("show").message
    assert "  1  t1  Main  lines 1  unread 1" in lines
    assert "Channels captured by some tab: 51" in lines
    assert "Timestamp: 30 Aug 13:29:49" in lines
    assert "Log to file: off" in lines
    assert "Log with color codes: on" in lines
    assert "Log with timestamps: on" in lines
    assert "Log split size: None" in lines
    assert f"Log file: {env.home / 'ChatLog.txt'}" in lines


# persistence


def test_tab_state_persists_across_reload_but_unsaved_scrollback_does_not(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(time, "strftime", lambda fmt, *a: STAMP if fmt else "")
    first = make_env(monkeypatch, tmp_path)
    first.run("tab_add", "Clan")
    first.run("tab_channels", "2", "say", "off")
    first.run("tab_nonchannels", "2", "info", "off")
    first.comm("hi", "tell")
    assert first.lines(0)
    second = make_env(monkeypatch, tmp_path)
    assert [tab.id for tab in second.plugin.tabs] == ["t1", "t2"]
    assert second.plugin.tabs[1].name == "Clan"
    assert second.plugin.tabs[1].channels["say"] is False
    assert second.plugin.tabs[1].nonchannels["info"] is False
    assert second.lines(0) == []
    assert second.plugin.tabs[0].unread == 0
    assert second.plugin.next_id == 3


# logging


def test_log_written_when_on_with_timestamp_prefix(env: Env) -> None:
    env.fake.settings["log_to_file"] = True
    env.comm("@Rone\ntwo")
    env.comm("three")
    assert env.log() == f"@w{STAMP}@Rone\n@Rtwo\n@w{STAMP}three\n"


def test_log_off_writes_nothing(env: Env) -> None:
    env.comm("hi")
    assert not (env.home / "ChatLog.txt").exists()


def test_log_stripped_keeps_at_w_prefix(env: Env) -> None:
    env.fake.settings["log_to_file"] = True
    env.fake.settings["log_colour_codes"] = False
    env.comm("@Rhi")
    assert env.log() == f"@w{STAMP}hi\n"


def test_log_without_timestamps(env: Env) -> None:
    env.fake.settings["log_to_file"] = True
    env.fake.settings["log_timestamps"] = False
    env.comm("@Rhi")
    assert env.log() == "@Rhi\n"


def test_log_split_renames_file(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    env.fake.settings["log_to_file"] = True
    env.fake.settings["log_file_size"] = 0.000001
    monkeypatch.setattr(time, "time", lambda: 1700000000.4)
    env.comm("hi")
    assert not (env.home / "ChatLog.txt").exists()
    assert (env.home / "1700000000-ChatLog.txt").read_text(encoding="utf-8") == f"@w{STAMP}hi\n"
    env.comm("again")
    assert not (env.home / "ChatLog.txt").exists()
    # the same epoch again: the second split must not replace the first file
    assert (env.home / "1700000000-ChatLog.txt").read_text(encoding="utf-8") == f"@w{STAMP}hi\n"
    assert (env.home / "1700000000-1-ChatLog.txt").read_text(
        encoding="utf-8"
    ) == f"@w{STAMP}again\n"
    env.comm("third")
    assert (env.home / "1700000000-2-ChatLog.txt").read_text(
        encoding="utf-8"
    ) == f"@w{STAMP}third\n"


def test_log_not_split_below_the_size(env: Env) -> None:
    env.fake.settings["log_to_file"] = True
    env.fake.settings["log_file_size"] = 5.0
    env.comm("hi")
    assert (env.home / "ChatLog.txt").exists()


def test_log_write_failure_logs_error(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    from aardwolf.chatwin.plugin import _chatwin

    sent: list[Any] = []

    class FakeClient:
        def __init__(self, data: list[Any]) -> None:
            sent.append(data)

        def __call__(self) -> None:
            sent.append("sent")

    logger = MagicMock()
    monkeypatch.setattr(_chatwin, "get_logger", lambda name: logger)
    monkeypatch.setattr(_chatwin, "SendDataDirectlyToClient", FakeClient)
    env.fake.settings["log_to_file"] = True
    (env.home / "ChatLog.txt").mkdir()
    env.comm("hi")
    logger.error.assert_called_once()
    assert "COMMUNICATION LOG ERROR" in logger.error.call_args.args[0]
    # the clients get the original's three notes (L755-757), white on red, with no preamble
    assert sent[-1] == "sent"
    lines = [str(line.line) for line in sent[0]]
    assert len(lines) == 3
    assert lines[0].startswith("@x015@z001COMMUNICATION LOG ERROR: Failed to access")
    assert lines[2].endswith("Communication Log plugin.@w")
    assert not any(line.preamble for line in sent[0])
    # the chat is still shown
    assert len(env.lines()) == 1


# the API


def test_store_api_default_tab_1(env: Env) -> None:
    env.run("tab_add")
    env.fake.changes.clear()
    assert env.plugin._api_store("@Rnote") is True
    assert env.lines(0) == [f"@w{STAMP}@Rnote"]
    assert env.lines(1) == []
    assert env.fake.changes == [(PLUGIN_ID, "chat")]


def test_store_api_named_tab(env: Env) -> None:
    env.run("tab_add", "Clan")
    assert env.plugin._api_store("note", "clan") is True
    assert env.plugin._api_store("two", "2") is True
    assert env.plugin._api_store("three", 2) is True
    assert env.lines(1) == [f"@w{STAMP}note", f"@w{STAMP}two", f"@w{STAMP}three"]


def test_store_api_unknown_name_false(env: Env) -> None:
    env.fake.settings["log_to_file"] = True
    assert env.plugin._api_store("note", "nosuch") is False
    assert env.lines() == []
    assert not (env.home / "ChatLog.txt").exists()


def test_store_api_out_of_range_false_but_logged(env: Env) -> None:
    env.fake.settings["log_to_file"] = True
    assert env.plugin._api_store("note", 5) is False
    assert env.plugin._api_store("zero", 0) is False
    assert env.lines() == []
    assert env.log() == f"@w{STAMP}note\n@w{STAMP}zero\n"


def test_store_api_no_timestamp(env: Env) -> None:
    env.plugin._api_store("note", add_timestamp=False)
    assert env.lines() == ["note"]


def test_store_api_omit_log(env: Env) -> None:
    env.fake.settings["log_to_file"] = True
    env.plugin._api_store("note", omit_log=True)
    assert env.lines() == [f"@w{STAMP}note"]
    assert not (env.home / "ChatLog.txt").exists()


# multi-line messages


def test_multiline_message_stores_each_line_stamp_on_first(env: Env) -> None:
    env.comm("@Rone\ntwo@w\nthree")
    assert env.lines() == [f"@w{STAMP}@Rone", "@Rtwo@w", "@wthree"]
    assert env.plugin.tabs[0].unread == 1


# the window


def test_provider_changes_raised_on_store_and_commands(env: Env) -> None:
    env.comm("hi")
    env.feed("INFO: x")
    assert env.fake.changes == [(PLUGIN_ID, "chat")] * 2
    env.fake.changes.clear()
    env.run("tab_add")
    env.run("tab_name", "2", "x")
    env.run("tab_read")
    env.run("tab_clear", "1")
    env.run("tab_channels", "1", "say", "off")
    env.run("tab_nonchannels", "1", "info", "off")
    env.run("tab_remove", "2")
    assert env.fake.changes == [(PLUGIN_ID, "chat")] * 7
    env.fake.changes.clear()
    env.run("timestamp", "2")
    env.run("log")
    assert env.fake.changes == [(PLUGIN_ID, "chat")] * 2


def test_refused_provider_raises_no_change(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(time, "strftime", lambda fmt, *a: STAMP if fmt else "")
    env = make_env(monkeypatch, tmp_path, provider_accepts=False)
    env.comm("hi")
    env.run("tab_add")
    assert env.fake.changes == []


def test_provider_builds_a_real_view(env: Env) -> None:
    env.comm("@Rhello")
    view = env.plugin._provider_chat()
    tabs = view["body"][0]
    assert tabs["type"] == "tabs"
    assert tabs["tabs"][0]["label"] == "1 (1)"
    spans = tabs["tabs"][0]["body"][0]["lines"][0]["spans"]
    assert [span["text"] for span in spans] == [STAMP, "hello"]
    top = {item["label"]: item for item in view["menu"]}
    stamps = {item["label"]: item for item in top["Timestamp"]["items"]}
    assert stamps["Timestamp: 30 Aug 13:29:49"]["checked"] is True
    assert top["Logging to File"]["items"][0] == {
        "label": "Enable",
        "command": "#bp.aardwolf.chatwin.log",
        "args": "on",
    }
    assert tabs["selected"] == "t1"


def test_provider_trims_an_oversized_scrollback(env: Env) -> None:
    for tab_number in range(3):
        if tab_number:
            env.run("tab_add")
    for tab in env.plugin.tabs:
        tab.lines = ["y" * 900 for _ in range(1000)]
    view = env.plugin._provider_chat()
    assert len(view["body"][0]["tabs"]) == 3
    assert all(0 < len(tab.lines) < 1000 for tab in env.plugin.tabs)


def test_settings_change_refreshes_the_window(env: Env) -> None:
    env.plugin._eventcb_setting_modified()
    assert env.fake.changes == [(PLUGIN_ID, "chat")]


# the chatecho plugin (#404)


def test_b22_muted_sender_is_not_stored(env: Env) -> None:
    env.fake.muted.add("zed")
    env.comm("hello")
    assert env.lines() == []
    assert env.fake.changes == []


def test_b22_mute_applies_without_hiding_and_unmuted_senders_are_stored(env: Env) -> None:
    """Muted senders are dropped whatever the hiding state; others are stored."""
    assert env.fake.hiding[-1] == (True, PLUGIN_ID)
    env.fake.muted.add("zed")
    env.comm("hello")
    env.fake.muted.clear()
    env.comm("hello again")
    assert [line.endswith("hello again") for line in env.lines()] == [True]


def test_b10_after_load_enables_hiding(env: Env) -> None:
    assert env.fake.hiding == [(True, PLUGIN_ID)]


def test_b10_uninitialize_disables_hiding(env: Env) -> None:
    env.plugin._phook_uninitialize()
    assert env.fake.hiding[-1] == (False, PLUGIN_ID)


def test_b10_missing_chatecho_api_is_harmless(env: Env) -> None:
    env.fake.echo_loaded = False
    env.fake.hiding.clear()
    env.fake.muted.add("zed")
    env.plugin._phook_uninitialize()
    env.comm("hello")
    assert env.fake.hiding == []
    assert len(env.lines()) == 1


def test_d13_provider_menu_ends_with_the_echo_items(env: Env) -> None:
    view = env.plugin._provider_chat()
    labels = [item["label"] for item in view["menu"]]
    assert labels[-1:] == ["Chat Echo settings"]
    assert labels[-4:-1] == ["Add new tab", "Mark all tabs read", "Show settings"]
    assert len(labels) <= 32


# the tab menu, the selected tab and the open tabs (#412)


def selected(env: Env) -> str:
    """The id of the tab the view asks clients to show."""
    return str(env.plugin._provider_chat()["body"][0]["selected"])


def test_selected_starts_on_the_first_tab(env: Env) -> None:
    assert selected(env) == "t1"


def test_selected_moves_on_each_real_add(env: Env) -> None:
    env.run("tab_add")
    assert selected(env) == "t2"
    env.run("tab_add", "Clan")
    assert selected(env) == "t3"


def test_selected_not_moved_by_other_changes(env: Env) -> None:
    env.run("tab_add")
    env.run("tab_add", "Clan")
    env.run("tab_read", "t1")
    env.run("tab_name", "t1", "Main")
    env.run("tab_clear", "t1")
    env.run("tab_add", "clan")
    env.run("tab_remove", "t2")
    env.comm("hi")
    assert selected(env) == "t3"
    env.plugin.selected_tab = "t1"
    env.run("tab_add", "Clan")
    env.run("tab_name", "t3", "x")
    env.run("tab_read")
    env.comm("hi again")
    assert selected(env) == "t1"


def test_selected_persists_and_bad_stored_id_falls_back(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(time, "strftime", lambda fmt, *a: STAMP if fmt else "")
    first = make_env(monkeypatch, tmp_path)
    first.run("tab_add")
    assert selected(make_env(monkeypatch, tmp_path)) == "t2"
    first.plugin.store["selected"] = "gone"
    first.plugin.store.sync()
    assert selected(make_env(monkeypatch, tmp_path)) == "t1"


def test_commands_accept_tab_ids(env: Env) -> None:
    env.run("tab_add")
    env.run("tab_name", "t2", "Clan")
    assert env.plugin.tabs[1].name == "Clan"
    env.plugin.tabs[1].lines.append("x")
    env.run("tab_clear", "t2")
    assert env.lines(1) == []
    assert env.run("tab_remove", "t2").success
    assert [tab.id for tab in env.plugin.tabs] == ["t1"]


def test_long_names_are_refused(env: Env) -> None:
    long = "x" * 129
    assert not env.run("tab_name", "t1", long).success
    assert env.plugin.tabs[0].name is None
    assert not env.run("tab_add", long).success
    assert len(env.plugin.tabs) == 1
    assert env.run("tab_name", "t1", "x" * 128).success
    assert env.run("tab_add", "y" * 128).success


def test_blank_name_clears_the_name(env: Env) -> None:
    env.run("tab_name", "t1", "Main")
    env.run("tab_name", "t1", "")
    assert env.plugin.tabs[0].name is None


def test_last_tab_is_not_removed(env: Env) -> None:
    assert not env.run("tab_remove", "t1").success
    assert len(env.plugin.tabs) == 1


def test_menu_follows_renames_and_greys_remove(env: Env) -> None:
    def items() -> dict[str, Any]:
        return {item["label"]: item for item in env.plugin._provider_chat()["menu"]}

    assert "command" not in items()["Remove This Tab"]
    env.run("tab_add")
    env.run("tab_name", "t2", "Clan")
    menu = items()
    choices = menu["Name This Tab"]["prompt"][0]["choices"]
    assert choices[1] == {"value": "t2", "label": "Clan", "fill": "Clan"}
    assert menu["Remove This Tab"]["command"] == "#bp.aardwolf.chatwin.tab_remove"
    env.run("tab_remove", "t2")
    assert "command" not in items()["Remove This Tab"]
    assert len(items()["Name This Tab"]["prompt"][0]["choices"]) == 1


def check_view(env: Env) -> None:
    """The view passes core's validation, which refuses a ``selected`` naming no tab."""
    from bastproxy.libs.webview import validate_view

    validate_view(env.plugin._provider_chat())


def three_tabs(env: Env) -> None:
    env.run("tab_add")
    env.run("tab_add")
    env.plugin.selected_tab = "t1"


def test_removing_a_tab_that_is_not_selected_leaves_selected_alone(env: Env) -> None:
    three_tabs(env)
    env.plugin.selected_tab = "t3"
    env.run("tab_remove", "t2")
    assert selected(env) == "t3"
    env.run("tab_remove", "t1")
    assert selected(env) == "t3"


def test_removing_the_selected_middle_tab_selects_the_neighbour(env: Env) -> None:
    three_tabs(env)
    env.plugin.selected_tab = "t2"
    env.run("tab_remove", "t2")
    assert selected(env) == "t3"
    check_view(env)


def test_removing_the_selected_last_tab_selects_the_new_last(env: Env) -> None:
    three_tabs(env)
    env.plugin.selected_tab = "t3"
    env.run("tab_remove", "t3")
    assert selected(env) == "t2"
    check_view(env)


def test_removing_the_selected_first_tab_selects_the_one_after(env: Env) -> None:
    three_tabs(env)
    env.run("tab_remove", "t1")
    assert selected(env) == "t2"
    check_view(env)


def test_a_remove_changes_selected_only_when_it_named_the_removed_tab(env: Env) -> None:
    three_tabs(env)
    for removed in ("t2", "t3"):
        before = selected(env)
        env.run("tab_remove", removed)
        assert selected(env) == before


def test_view_validates_after_add_rename_remove(env: Env) -> None:
    env.run("tab_add", "Clan")
    env.run("tab_name", "t1", "n" * 128)
    env.run("tab_remove", "t2")
    assert selected(env) == "t1"


# the tab capture dialogs


def dialog(env: Env, nonchannel: bool = False) -> tuple[list[str], list[str]]:
    """The fixed args and the listed values of a dialog, as the window menu offers them."""
    view = env.plugin._provider_chat()
    submenu = next(item for item in view["menu"] if item["label"] == "Tab Capture Settings")
    item = submenu["items"][1 if nonchannel else 0]
    values = [choice["value"] for choice in item["prompt"][1]["choices"]]
    return list(item["args"]), values


def apply(env: Env, tab: str, *keys: str, nonchannel: bool = False) -> "CommandResult":
    """Run the dialog's command as a client does: fixed args, then the tab, then the ticks."""
    args, _ = dialog(env, nonchannel)
    name = "tab_set_nonchannels" if nonchannel else "tab_set_channels"
    return env.run(name, *args, tab, *keys)


def test_menu_has_the_capture_submenu(env: Env) -> None:
    view = env.plugin._provider_chat()
    labels = [item["label"] for item in view["menu"]]
    assert labels.index("Tab Capture Settings") == labels.index("Name This Tab") + 1
    assert labels[labels.index("Tab Capture Settings") + 1 :][:2] == [
        "Remove This Tab",
        "Clear Tab",
    ]
    submenu = view["menu"][labels.index("Tab Capture Settings")]
    assert [item["label"] for item in submenu["items"]] == [
        "Edit Channel Captures",
        "Edit Non-channel Captures",
    ]
    assert submenu["items"][0]["command"] == "#bp.aardwolf.chatwin.tab_set_channels"
    assert submenu["items"][1]["command"] == "#bp.aardwolf.chatwin.tab_set_nonchannels"


def test_set_channels_sets_exactly_the_ticked_ones(env: Env) -> None:
    result = apply(env, "t1", "say", "tell")
    assert result.success
    channels = env.plugin.tabs[0].channels
    assert {key for key, flag in channels.items() if flag} == {"say", "tell"}
    assert all(key in channels for key in INIT_CHANNEL_KEYS)
    assert env.fake.changes == [(PLUGIN_ID, "chat")]
    env.comm("lost", "gossip")
    env.comm("kept", "say")
    assert len(env.lines()) == 1


def test_set_channels_leaves_other_tabs_untouched(env: Env) -> None:
    env.run("tab_add")
    before = dict(env.plugin.tabs[1].channels)
    apply(env, "t1", "say")
    assert env.plugin.tabs[1].channels == before


def test_set_channels_with_nothing_ticked_turns_all_off(env: Env) -> None:
    assert apply(env, "t1").success
    assert not any(env.plugin.tabs[0].channels.values())


def test_set_channels_unknown_key_refuses_everything(env: Env) -> None:
    before = dict(env.plugin.tabs[0].channels)
    result = apply(env, "t1", "say", "nosuch")
    assert not result.success
    assert env.plugin.tabs[0].channels == before
    assert env.fake.changes == []


def test_set_channels_applies_only_the_keys_the_dialog_showed(env: Env) -> None:
    args, _ = dialog(env)
    env.comm("hello", "newchan")
    assert env.plugin.tabs[0].channels["newchan"] is True
    result = env.run("tab_set_channels", *args, "t1", "say")
    assert result.success
    channels = env.plugin.tabs[0].channels
    # the channel learned while the dialog was open keeps its default
    assert channels["newchan"] is True
    assert channels["say"] is True
    assert channels["tell"] is False
    # a fresh dialog lists the new channel, and OK without a tick turns it off
    assert "newchan" in dialog(env)[1]
    assert apply(env, "t1", "say").success
    assert env.plugin.tabs[0].channels["newchan"] is False


def test_set_channels_with_an_unremembered_digest_uses_the_current_list(env: Env) -> None:
    env.comm("hello", "newchan")
    assert env.run("tab_set_channels", "--listed", "000000000000", "--", "t1", "say").success
    channels = env.plugin.tabs[0].channels
    assert channels["newchan"] is False
    assert channels["say"] is True


def test_remembered_dialog_lists_are_bounded(env: Env) -> None:
    for number in range(40):
        env.comm("hi", f"chan{number}")
        env.plugin._provider_chat()
    assert len(env.plugin.shown[False]) <= 16


def test_set_channels_key_starting_with_a_dash_goes_through_the_separator(env: Env) -> None:
    env.comm("hi", "-x")
    assert "-x" in dialog(env)[1]
    assert apply(env, "t1", "-x", "say").success
    channels = env.plugin.tabs[0].channels
    assert channels["-x"] is True
    assert channels["say"] is True
    assert channels["tell"] is False


def second_tab_without_say_and_tell(env: Env) -> None:
    env.run("tab_add")
    del env.plugin.tabs[1].channels["say"]
    del env.plugin.tabs[1].channels["tell"]


def test_dialog_lists_only_the_keys_each_tab_has(env: Env) -> None:
    second_tab_without_say_and_tell(env)
    view = env.plugin._provider_chat()
    submenu = next(item for item in view["menu"] if item["label"] == "Tab Capture Settings")
    tab_field, keys_field = submenu["items"][0]["prompt"]
    options = {c["value"]: c["options"] for c in tab_field["choices"]}
    assert "say" in options["t1"]
    assert "say" not in options["t2"]
    assert "tell" not in options["t2"]
    assert "gossip" in options["t2"]
    # the list itself is the union, and every fill is one of the tab's own options
    assert "say" in [c["value"] for c in keys_field["choices"]]
    assert all(set(c["fill"]) <= set(c["options"]) for c in tab_field["choices"])


def test_set_channels_from_a_dialog_cannot_add_a_key_the_tab_lacks(env: Env) -> None:
    second_tab_without_say_and_tell(env)
    result = apply(env, "t2", "say", "gossip")
    assert not result.success
    assert result.message == ["Unknown channel: say"]
    assert "say" not in env.plugin.tabs[1].channels
    assert apply(env, "t2", "gossip").success
    channels = env.plugin.tabs[1].channels
    assert channels["gossip"] is True
    assert channels["chant"] is False
    assert "say" not in channels
    assert "tell" not in channels


def test_set_channels_typed_may_add_a_key_the_tab_lacks(env: Env) -> None:
    second_tab_without_say_and_tell(env)
    assert env.run("tab_set_channels", "t2", "say").success
    assert env.plugin.tabs[1].channels["say"] is True


def test_set_channels_each_tab_is_applied_against_its_own_shown_keys(env: Env) -> None:
    second_tab_without_say_and_tell(env)
    args, _ = dialog(env)
    assert env.run("tab_set_channels", *args, "t1", "say").success
    assert env.run("tab_set_channels", *args, "t2", "gossip").success
    assert env.plugin.tabs[0].channels["say"] is True
    assert env.plugin.tabs[0].channels["gossip"] is False
    assert env.plugin.tabs[1].channels["gossip"] is True
    assert "say" not in env.plugin.tabs[1].channels


def test_set_channels_untouched_dialog_changes_nothing(env: Env) -> None:
    env.run("tab_add")
    tab = env.plugin.tabs[1]
    tab.channels["say"] = False
    del tab.channels["tell"]
    view = env.plugin._provider_chat()
    submenu = next(item for item in view["menu"] if item["label"] == "Tab Capture Settings")
    fills = {c["value"]: c["fill"] for c in submenu["items"][0]["prompt"][0]["choices"]}
    before = dict(tab.channels)
    assert apply(env, "t2", *fills["t2"]).success
    assert tab.channels == before
    assert "say" not in fills["t2"]
    assert "tell" not in tab.channels


def test_set_channels_keys_outside_the_list_are_untouched(
    env: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    from aardwolf.chatwin.libs import _chatwin as libs

    monkeypatch.setattr(libs, "MAX_CAPTURE_CHOICES", 3)
    assert dialog(env)[1] == ["answer", "auction", "barter"]
    assert apply(env, "t1", "auction").success
    channels = env.plugin.tabs[0].channels
    assert (channels["answer"], channels["auction"], channels["barter"]) == (False, True, False)
    assert channels["say"] is True
    assert channels["gossip"] is True
    assert not apply(env, "t1", "say").success


def test_set_channels_unknown_tab_not_found(env: Env) -> None:
    args, _ = dialog(env)
    assert env.run("tab_set_channels", *args, "t9", "say").message == [NOT_FOUND]


def test_set_channels_saves(env: Env) -> None:
    apply(env, "t1", "say")
    env.plugin.store.sync()
    stored = env.plugin.store["tabs"][0]["channels"]
    assert stored["say"] is True
    assert stored["tell"] is False


def test_set_nonchannels_sets_exactly_the_ticked_ones_and_triggers_follow(env: Env) -> None:
    _, values = dialog(env, nonchannel=True)
    assert set(values) == set(INIT_NONCHANNEL_KEYS)
    assert apply(env, "t1", "info", "warfare", nonchannel=True).success
    assert {k for k, flag in env.plugin.tabs[0].nonchannels.items() if flag} == {"info", "warfare"}
    assert env.fake.enabled() == {"info", "warfare"}
    assert env.fake.changes == [(PLUGIN_ID, "chat")]


def test_set_nonchannels_untouched_other_tab_keeps_triggers(env: Env) -> None:
    env.run("tab_add")
    apply(env, "t1", nonchannel=True)
    assert env.fake.enabled() == TRIGGER_NAMES
    assert all(env.plugin.tabs[1].nonchannels.values())


def test_set_nonchannels_unknown_key_refused_and_unremembered_digest_uses_the_current_list(
    env: Env,
) -> None:
    before = dict(env.plugin.tabs[0].nonchannels)
    assert not apply(env, "t1", "nosuch", nonchannel=True).success
    assert env.plugin.tabs[0].nonchannels == before
    args, _ = dialog(env, nonchannel=True)
    assert env.run("tab_set_nonchannels", *args, "t1", "info").success
    assert env.plugin.tabs[0].nonchannels != before
    assert env.run("tab_set_nonchannels", "--listed", "000000000000", "--", "t1", "warfare").success
    assert env.plugin.tabs[0].nonchannels["warfare"] is True
    assert env.plugin.tabs[0].nonchannels["info"] is False


def test_set_commands_work_typed_without_listed(env: Env) -> None:
    assert env.run("tab_set_channels", "t1", "say").success
    channels = env.plugin.tabs[0].channels
    assert channels["say"] is True
    assert channels["tell"] is False


# the saved scrollback (#410)


def scrollback_file(home: Path) -> Path:
    """The saved scrollback of the plugin."""
    return home / "scrollback.txt"


def saved(home: Path) -> dict[str, Any]:
    """The saved scrollback as written to disk."""
    data: dict[str, Any] = json.loads(scrollback_file(home).read_text(encoding="utf-8"))
    return data


def is_dirty(env: Env) -> bool:
    """Whether the saved copy of the scrollback is out of date."""
    dirty: bool = env.plugin._scrollback_dirty
    return dirty


def two_tab_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Env:
    """An env with two tabs, tab 2 capturing only the ``tell`` channel."""
    monkeypatch.setattr(time, "strftime", lambda fmt, *a: STAMP if fmt else "")
    env = make_env(monkeypatch, tmp_path)
    env.run("tab_add", "Clan")
    for key in INIT_CHANNEL_KEYS:
        if key != "tell":
            env.run("tab_channels", "2", key, "off")
    return env


def test_scrollback_survives_a_restart_after_a_save(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    first = two_tab_env(monkeypatch, tmp_path)
    first.comm("@Rone", "say")
    first.comm("two", "say")
    first.comm("three", "tell")
    first.plugin._phook_save()
    second = make_env(monkeypatch, tmp_path)
    assert second.lines(0) == first.lines(0)
    assert second.lines(1) == first.lines(1)
    assert [tab.unread for tab in second.plugin.tabs] == [3, 1]
    assert second.lines(0)[0] == f"@w{STAMP}@Rone"


def test_scrollback_without_a_save_is_not_kept(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    first = two_tab_env(monkeypatch, tmp_path)
    first.comm("hi", "say")
    second = make_env(monkeypatch, tmp_path)
    assert second.lines(0) == []


def test_save_without_a_change_writes_nothing(env: Env) -> None:
    env.comm("hi")
    env.plugin._phook_save()
    assert env.plugin._scrollback_dirty is False
    spy = MagicMock(wraps=env.plugin.scrollback.sync)
    env.plugin.scrollback.sync = spy  # type: ignore[method-assign]
    env.plugin._phook_save()
    spy.assert_not_called()
    env.comm("again")
    env.plugin._phook_save()
    spy.assert_called_once()


def test_saved_lines_caps_only_the_saved_copy(env: Env) -> None:
    env.fake.settings["saved_lines"] = 3
    for number in range(10):
        env.comm(f"m{number}")
    env.plugin._phook_save()
    assert len(env.lines()) == 10
    kept = saved(env.home)["tabs"][0]["lines"]
    assert kept == env.lines()[-3:]


def test_saved_lines_zero_saves_no_lines(env: Env) -> None:
    env.fake.settings["saved_lines"] = 0
    env.comm("hi")
    env.plugin._phook_save()
    assert saved(env.home)["tabs"][0] == {"id": "t1", "unread": 1, "lines": []}


def test_changing_saved_lines_marks_the_copy_dirty(env: Env) -> None:
    env.plugin._phook_save()
    assert not is_dirty(env)
    env.plugin._eventcb_saved_lines_modified()
    assert is_dirty(env)
    assert env.fake.changes == []


def test_saved_lines_setting_is_validated(env: Env) -> None:
    validator = env.fake.setting_defs["saved_lines"][3]["validator"]
    assert validator(0) is None
    assert validator(1000) is None
    assert validator(-1) is not None
    assert validator(1001) is not None
    assert validator(True) is not None


def test_tab_clear_writes_at_once(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    first = two_tab_env(monkeypatch, tmp_path)
    first.comm("a", "say")
    first.comm("b", "tell")
    first.plugin._phook_save()
    first.run("tab_clear", "1")
    second = make_env(monkeypatch, tmp_path)
    assert second.lines(0) == []
    assert second.plugin.tabs[0].unread == 0
    assert second.lines(1) == first.lines(1)
    assert second.plugin.tabs[1].unread == 1


def test_tab_remove_writes_at_once(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    first = two_tab_env(monkeypatch, tmp_path)
    first.comm("a", "tell")
    first.plugin._phook_save()
    first.run("tab_remove", "t2")
    assert [entry["id"] for entry in saved(tmp_path)["tabs"]] == ["t1"]


def test_lines_of_an_unknown_tab_are_ignored_and_dropped_at_the_next_save(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(time, "strftime", lambda fmt, *a: STAMP if fmt else "")
    first = make_env(monkeypatch, tmp_path)
    first.comm("hi")
    first.plugin._phook_save()
    data = saved(tmp_path)
    data["tabs"].append({"id": "t9", "unread": 2, "lines": ["ghost"]})
    scrollback_file(tmp_path).write_text(json.dumps(data), encoding="utf-8")
    second = make_env(monkeypatch, tmp_path)
    assert [tab.id for tab in second.plugin.tabs] == ["t1"]
    assert second.lines(0) == first.lines(0)
    second.comm("more")
    second.plugin._phook_save()
    assert [entry["id"] for entry in saved(tmp_path)["tabs"]] == ["t1"]


def test_tab_read_is_saved(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    first = two_tab_env(monkeypatch, tmp_path)
    first.comm("a", "say")
    first.plugin._phook_save()
    first.run("tab_read", "1")
    assert first.plugin._scrollback_dirty is True
    first.plugin._phook_save()
    assert make_env(monkeypatch, tmp_path).plugin.tabs[0].unread == 0
    first.comm("b", "say")
    first.plugin._phook_save()
    first.run("tab_read")
    first.plugin._phook_save()
    assert make_env(monkeypatch, tmp_path).plugin.tabs[0].unread == 0


def test_a_corrupt_scrollback_file_is_set_aside(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    first = two_tab_env(monkeypatch, tmp_path)
    first.comm("a", "say")
    first.plugin._phook_save()
    scrollback_file(tmp_path).write_text("this is not json {", encoding="utf-8")
    second = make_env(monkeypatch, tmp_path)
    assert [tab.id for tab in second.plugin.tabs] == ["t1", "t2"]
    assert second.lines(0) == []
    assert list(tmp_path.glob("scrollback.txt.corrupt-*"))


@pytest.mark.parametrize(
    "content",
    [
        {"version": 2, "tabs": [{"id": "t1", "unread": 1, "lines": ["a"]}]},
        {"tabs": [{"id": "t1", "unread": 1, "lines": ["a"]}]},
        {"version": 1, "tabs": {"id": "t1", "lines": ["a"]}},
        {"version": 1, "tabs": "x"},
    ],
)
def test_a_wrong_version_or_shape_loads_no_lines(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, content: object
) -> None:
    monkeypatch.setattr(time, "strftime", lambda fmt, *a: STAMP if fmt else "")
    make_env(monkeypatch, tmp_path)
    scrollback_file(tmp_path).write_text(json.dumps(content), encoding="utf-8")
    second = make_env(monkeypatch, tmp_path)
    assert second.lines(0) == []
    assert second.plugin.tabs[0].unread == 0


def test_a_trim_marks_the_copy_dirty_and_the_saved_lines_match(env: Env) -> None:
    env.run("tab_add")
    env.run("tab_add")
    for tab in env.plugin.tabs:
        tab.lines = ["y" * 900 for _ in range(1000)]
    env.plugin._phook_save()
    env.plugin._provider_chat()
    assert env.plugin._scrollback_dirty is True
    env.plugin._phook_save()
    counts = [len(entry["lines"]) for entry in saved(env.home)["tabs"]]
    assert counts == [len(tab.lines) for tab in env.plugin.tabs]
    assert all(count < 1000 for count in counts)


def test_a_window_refresh_shows_the_same_lines_twice(env: Env) -> None:
    env.comm("@Rone")
    env.comm("two")
    first = env.plugin._provider_chat()
    lines = env.lines()
    second = env.plugin._provider_chat()
    assert first == second
    assert env.lines() == lines
    assert len(lines) == 2


def test_a_plugin_reload_keeps_the_lines_in_memory(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    first = two_tab_env(monkeypatch, tmp_path)
    first.comm("a", "say")
    first.comm("b", "say")
    kept = [list(tab.lines) for tab in first.plugin.tabs]
    unread = [tab.unread for tab in first.plugin.tabs]
    # no save: the file has nothing, as in a reload that follows the cache restore
    plugin = first.plugin
    saved_tabs = plugin.tabs
    plugin._phook_init_plugin()
    plugin.tabs = saved_tabs
    plugin._phook_initialize()
    assert [tab.lines for tab in plugin.tabs] == kept
    assert [tab.unread for tab in plugin.tabs] == unread


def test_show_lists_the_saved_lines(env: Env) -> None:
    lines = env.run("show").message
    assert "Saved lines per tab: 1000" in lines
    assert f"Saved scrollback: {env.home / 'scrollback.txt'}" in lines


def test_a_failed_write_keeps_the_copy_dirty(env: Env) -> None:
    env.comm("hi")
    env.plugin.scrollback.sync = MagicMock(side_effect=OSError("disk full"))  # type: ignore[method-assign]
    env.plugin._phook_save()
    assert env.plugin._scrollback_dirty is True
