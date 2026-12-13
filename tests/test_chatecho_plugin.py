"""Tests for the chatecho plugin, with a stubbed API, one per branch of the original.

The original is ``aard_chat_echo.xml`` of the old plugin. The colour helpers of the fake are
those of the core colors plugin, and the records are real ones. The names and the chat text are
made up.
"""

import argparse
import ast
import json
import re
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any, ClassVar
from unittest.mock import MagicMock

import pytest

import aardwolf
from aardwolf.chatecho.libs import (
    INIT_CHANNEL_KEYS,
    INIT_NONCHANNEL_KEYS,
    NONCHANNEL_TRIGGERS,
)

if TYPE_CHECKING:
    from bastproxy.plugins.core.commands import CommandResult

    from aardwolf.chatecho.plugin import _chatecho

PLUGIN_ID = "plugins.aardwolf.chatecho"
GROUP = f"{PLUGIN_ID}.end_gag"
UNTAGGED = [name for name, _ in NONCHANNEL_TRIGGERS]
NOW = 1_700_000_000


def strip(text: str) -> str:
    """Remove the colour codes with the core tokenizer."""
    from bastproxy.plugins.core.colors.libs._tokenizer import strip_colorcodes

    return strip_colorcodes(text)


def to_spans(text: str) -> list[dict[str, Any]]:
    """Convert colour codes to spans with the core colors plugin's own tokenizer."""
    import dataclasses

    from bastproxy.plugins.core.colors.libs._spans import line_spans
    from bastproxy.plugins.core.colors.libs._tokenizer import tokenize

    return [dataclasses.asdict(span) for span in line_spans(tokenize(text))]


def to_ansi(text: str) -> str:
    """Convert colour codes as the core colors plugin does."""
    from bastproxy.plugins.core.colors.libs._tokenizer import tokenize
    from bastproxy.plugins.core.colors.plugin._colors import _to_ansicode

    return text if "@" not in text else _to_ansicode(tokenize(text))


class FakeProcess:
    """A stand-in for ProcessDataToClient: it keeps the data it is given."""

    runs: ClassVar[list[Any]] = []

    def __init__(self, message: object) -> None:
        self.message = message

    def __call__(self) -> None:
        FakeProcess.runs.append(self.message)


class FakeSend:
    """A stand-in for SendDataDirectlyToClient: it keeps the note lines."""

    runs: ClassVar[list[list[str]]] = []

    def __init__(self, message: Iterable[Any]) -> None:
        self.message = message

    def __call__(self) -> None:
        FakeSend.runs.append([str(line.line) for line in self.message])


class FakeApi:
    """A stand-in for the bastproxy API that records the calls and drives the triggers."""

    def __init__(self) -> None:
        self.record: dict[str, Any] = {}
        self.args: dict[str, Any] = {}
        self.modules: list[list[str]] = []
        self.sent: list[str] = []
        self.gmcp: dict[str, Any] = {}
        self.connected = True
        self.active = False
        self.triggers: dict[str, dict[str, Any]] = {}
        self.callbacks: dict[str, Callable[..., Any]] = {}
        self.groups: list[tuple[str, bool]] = []
        self.provider_added: list[tuple[str, str, Any]] = []
        self.changed: list[tuple[str, str]] = []
        self.provider: Callable[[], dict[str, Any]] = dict

    def __call__(self, name: str) -> Callable[..., Any]:
        """Return the fake for an API name."""
        table: dict[str, Callable[..., Any]] = {
            "plugins.core.events:event.current.record.get": lambda: self.record,
            "plugins.core.commands:command.current.args.get": lambda: self.args,
            "libs.net.protocols:gmcp.modules.add": self.modules.append,
            "libs.net.protocols:gmcp.send": lambda package, data=None: self.sent.append(package),
            "libs.net.protocols:gmcp.value.get": lambda path, default=None: self.gmcp.get(
                path, default
            ),
            "libs.api:character.is.active": lambda: self.active,
            "plugins.core.proxy:mud.is.connected": lambda: self.connected,
            "plugins.core.triggers:trigger.add": self._trigger_add,
            "plugins.core.triggers:trigger.register": self._trigger_register,
            "plugins.core.triggers:trigger.toggle.enable": self._trigger_enable,
            "plugins.core.triggers:group.toggle.enable": self._group_enable,
            "plugins.core.colors:colorcode.to.ansicode": to_ansi,
            "plugins.core.colors:colorcode.strip": strip,
            "plugins.core.colors:colorcode.to.spans": to_spans,
            "plugins.core.web:web.provider.add": self._provider_add,
            "plugins.core.web:web.provider.changed.raise": self._provider_changed,
        }
        return table[name]

    def _provider_changed(self, owner: str, name: str) -> bool:
        self.changed.append((owner, name))
        return True

    def _provider_add(
        self, owner: str, name: str, func: Callable[..., Any], **kwargs: object
    ) -> bool:
        self.provider_added.append((owner, name, kwargs))
        self.provider = func
        return True

    def _trigger_add(self, name: str, regex: str, **kwargs: object) -> SimpleNamespace:
        self.triggers[name] = {
            "regex": regex,
            "enabled": kwargs.get("enabled", True),
            "omit": kwargs.get("omit", False),
            "priority": kwargs.get("priority", 100),
            "stop": kwargs.get("stopevaluating", False),
            "group": kwargs.get("group"),
        }
        return SimpleNamespace(success=True, trigger=SimpleNamespace(trigger_id=name))

    def _trigger_register(self, trigger_id: str, func: Callable[..., Any]) -> bool:
        self.callbacks[trigger_id] = func
        return True

    def _trigger_enable(self, name: str, flag: bool) -> bool:
        self.triggers[name]["enabled"] = flag
        return True

    def _group_enable(self, group: str, flag: bool) -> bool:
        self.groups.append((group, flag))
        for trigger in self.triggers.values():
            if trigger["group"] == group:
                trigger["enabled"] = flag
        return True

    def enabled(self) -> set[str]:
        """The names of the enabled triggers."""
        return {name for name, trigger in self.triggers.items() if trigger["enabled"]}


class Env:
    """The plugin under test with its fake API."""

    def __init__(self, plugin: "_chatecho.ChatechoPlugin", fake: FakeApi, home: Path) -> None:
        self.plugin = plugin
        self.fake = fake
        self.home = home

    def comm(self, msg: object, chan: object = "say", player: object = "Alice") -> None:
        """A GMCP comm.channel message arrives."""
        self.fake.record = {"data": {"msg": msg, "chan": chan, "player": player}}
        self.plugin._eventcb_comm()

    def status(self, state: object) -> None:
        """A GMCP char.status message arrives."""
        self.fake.gmcp["char.status.state"] = state
        self.plugin._eventcb_status()

    def feed(self, text: str) -> bool:
        """A MUD line arrives: run the enabled triggers; return True when it is omitted."""
        omitted = False
        walk = sorted(
            (name for name, t in self.fake.triggers.items() if t["enabled"]),
            key=lambda name: self.fake.triggers[name]["priority"],
        )
        for name in walk:
            trigger = self.fake.triggers[name]
            if not trigger["enabled"] or not re.match(trigger["regex"], text):
                continue
            self.fake.record = {"line": SimpleNamespace(noansi=text), "trigger_name": name}
            self.fake.callbacks[name]()
            omitted = omitted or bool(trigger["omit"])
            if trigger["stop"]:
                break
        return omitted

    def typed(self, text: str, fromclient: bool = True) -> None:
        """A line goes to the MUD."""
        line = SimpleNamespace(line=text + "\r\n", is_io=True, fromclient=fromclient)
        self.fake.record = {"line": line}
        self.plugin._eventcb_mud_sent()

    def run(self, command: str, *words: str) -> "CommandResult":
        """Parse the words with the command's declared arguments, then run it."""
        method = getattr(self.plugin, f"_command_{command}")
        parser = argparse.ArgumentParser(exit_on_error=False)
        for item in method.command_data.arguments:
            parser.add_argument(*item["args"], **item["kwargs"])
        self.fake.args = vars(parser.parse_args(list(words)))
        result: CommandResult = method()
        return result

    def echoed(self) -> list[list[str]]:
        """The text of each echo run through the client data path."""
        return [[str(line.line) for line in data] for data in FakeProcess.runs]

    def saved(self) -> dict[str, Any]:
        """The file the plugin saved."""
        text = (self.home / "chatecho.txt").read_text(encoding="utf-8")
        result: dict[str, Any] = json.loads(text)
        return result


def make_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, active: bool = False) -> Env:
    """Build a ChatechoPlugin with a fake API and load it."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    # importing bastproxy needs BASTPROXY_HOME, so the plugin module is imported here
    from aardwolf.chatecho.plugin import _chatecho

    FakeProcess.runs = []
    FakeSend.runs = []
    monkeypatch.setattr(_chatecho, "ProcessDataToClient", FakeProcess)
    monkeypatch.setattr(_chatecho, "SendDataDirectlyToClient", FakeSend)
    monkeypatch.setattr(_chatecho.time, "time", lambda: float(NOW))
    fake = FakeApi()
    fake.active = active
    plugin = _chatecho.ChatechoPlugin.__new__(_chatecho.ChatechoPlugin)
    plugin.plugin_id = PLUGIN_ID
    plugin.plugin_info = SimpleNamespace(data_directory=tmp_path)  # type: ignore[assignment]
    plugin.api = MagicMock(side_effect=fake)
    plugin.is_reloading_f = False
    plugin._phook_init_plugin()
    plugin._phook_initialize()
    return Env(plugin, fake, tmp_path)


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Env]:
    """The plugin loaded, with no plugin asking for hiding."""
    yield make_env(monkeypatch, tmp_path)


@pytest.fixture
def hiding(env: Env) -> Env:
    """The plugin with a capture plugin asking for hiding."""
    env.plugin._api_enable_hiding(True, "plugins.aardwolf.chatwin")
    return env


def never_hide(env: Env) -> bool:
    """The plugin's never_hide, read afresh so mypy keeps no narrowing between reads."""
    return env.plugin.never_hide


def test_plugin_is_discovered(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The loader's discovery finds the plugin without errors."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from bastproxy.libs.plugins.imputils import find_packages_and_plugins

    result = find_packages_and_plugins(Path(aardwolf.__file__).resolve().parent, "aardwolf.")
    assert not result.errors
    assert "aardwolf.chatecho" in {p["plugin_id"] for p in result.plugins}


def test_plugin_imports_no_other_plugin() -> None:
    """A plugin reaches another through its API: only aardwolf._libs and its own package."""
    root = Path(aardwolf.__file__).resolve().parent / "chatecho"
    own = ("aardwolf._libs", "aardwolf.chatecho")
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


# b1: GMCP on and off


def test_b1_after_load_asks_for_the_modules(env: Env) -> None:
    assert env.fake.modules == [["Comm 1", "Char 1"]]


def test_b1_character_active_turns_the_chats_on(env: Env) -> None:
    env.plugin._phook_character_active()
    assert env.fake.sent == ["gmcpchannels on", "request char"]


def test_b1_loaded_while_the_character_plays_turns_the_chats_on(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    env = make_env(monkeypatch, tmp_path, active=True)
    assert env.fake.sent == ["gmcpchannels on", "request char"]


def test_b1_not_active_at_load_sends_nothing(env: Env) -> None:
    assert env.fake.sent == []


def test_b1_unload_while_connected_turns_the_chats_off(env: Env) -> None:
    env.plugin._phook_gmcp_off()
    assert env.fake.sent == ["gmcpchannels off"]


def test_b1_unload_while_disconnected_sends_nothing(env: Env) -> None:
    env.fake.connected = False
    env.plugin._phook_gmcp_off()
    assert env.fake.sent == []


def test_b1_reload_keeps_the_chats_on(env: Env) -> None:
    env.plugin.is_reloading_f = True
    env.plugin._phook_gmcp_off()
    assert env.fake.sent == []


# b2 to b8: the chats


def test_b2_donation_dropped_while_hiding_with_donations_off(hiding: Env) -> None:
    hiding.run("nonchannels", "clan_donations", "off")
    hiding.comm("@RCLAN ANNOUNCEMENT: Bob has donated 5 gold", chan="claninfo")
    assert hiding.echoed() == []


def test_b2_donation_echoed_when_never_hide(env: Env) -> None:
    env.comm("CLAN ANNOUNCEMENT: Bob has donated 5 gold", chan="claninfo")
    assert len(env.echoed()) == 1


def test_b2_donation_echoed_when_donations_on(hiding: Env) -> None:
    hiding.comm("CLAN ANNOUNCEMENT: Bob has donated 5 gold", chan="claninfo")
    assert len(hiding.echoed()) == 1


def test_b2_other_clan_announcement_is_not_a_donation(hiding: Env) -> None:
    hiding.run("nonchannels", "clan_donations", "off")
    hiding.comm("CLAN ANNOUNCEMENT: Bob has left", chan="claninfo")
    assert len(hiding.echoed()) == 1


def test_b3_unknown_channel_is_added_with_echo_on(env: Env) -> None:
    env.comm("hi", chan="newchan")
    assert env.plugin.channels["newchan"] is True


def test_b3_empty_channel_is_added_too(env: Env) -> None:
    env.comm("hi", chan="")
    assert env.plugin.channels[""] is True
    assert len(env.echoed()) == 1


def test_b3_known_channel_keeps_its_echo(hiding: Env) -> None:
    hiding.run("channels", "say", "off")
    hiding.comm("hi", chan="say")
    assert hiding.plugin.channels["say"] is False
    assert hiding.echoed() == []


def test_b4_echo_off_channel_is_hidden_while_hiding(hiding: Env) -> None:
    hiding.run("channels", "gossip", "off")
    hiding.comm("hi", chan="gossip")
    assert hiding.echoed() == []


def test_b4_echo_on_channel_is_shown_while_hiding(hiding: Env) -> None:
    hiding.comm("hi", chan="gossip")
    assert len(hiding.echoed()) == 1


def test_b4_muted_sender_is_hidden_while_hiding(hiding: Env) -> None:
    hiding.run("mute", "Alice")
    hiding.comm("hi", player="Alice")
    hiding.comm("hi", player="Bob")
    assert len(hiding.echoed()) == 1


def test_b4_muted_sender_is_shown_while_never_hide(env: Env) -> None:
    env.run("mute", "Alice")
    env.comm("hi", player="Alice")
    assert len(env.echoed()) == 1


def test_b4_never_hide_shows_a_channel_echoed_off(env: Env) -> None:
    env.run("channels", "gossip", "off")
    env.comm("hi", chan="gossip")
    assert len(env.echoed()) == 1


def test_b4_empty_message_is_echoed(env: Env) -> None:
    env.comm("")
    assert env.echoed() == [["", ""]]


def test_b4_message_with_no_fields_is_echoed(env: Env) -> None:
    env.fake.record = {"data": {}}
    env.plugin._eventcb_comm()
    assert env.echoed() == [["", ""]]


def test_b4_not_a_mapping_is_ignored(env: Env) -> None:
    env.fake.record = {"data": "junk"}
    env.plugin._eventcb_comm()
    assert env.echoed() == []


def test_b5_state_5_buffers_the_chat(env: Env) -> None:
    env.fake.gmcp["char.status.state"] = "5"
    env.comm("hi Alice")
    assert env.echoed() == []
    assert env.plugin.msg_buffer == ["hi Alice"]


def test_b5_other_state_echoes_now(env: Env) -> None:
    env.fake.gmcp["char.status.state"] = "3"
    env.comm("hi Bob")
    assert len(env.echoed()) == 1 and env.plugin.msg_buffer == []


def test_b5_number_5_is_state_5_too(env: Env) -> None:
    env.fake.gmcp["char.status.state"] = 5
    env.comm("hi")
    assert env.plugin.msg_buffer == ["hi"]


def test_b6_leaving_note_mode_replays_the_buffer(env: Env) -> None:
    env.fake.gmcp["char.status.state"] = "5"
    env.comm("one")
    env.comm("two")
    env.status("5")
    assert env.echoed() == [] and FakeSend.runs == []
    env.status("3")
    assert FakeSend.runs == [
        ["Replaying all channel messages received while in note writing mode..."]
    ]
    assert env.echoed() == [["one", ""], ["two", ""]]
    assert env.plugin.msg_buffer == []


def test_b6_empty_buffer_replays_nothing(env: Env) -> None:
    env.status("3")
    assert FakeSend.runs == [] and env.echoed() == []


def test_b7_echo_is_mud_originated_and_converted(env: Env) -> None:
    from bastproxy.libs.records import Originated

    env.comm("@Rhello@w there")
    (data,) = FakeProcess.runs
    assert data.owner_id == f"{PLUGIN_ID}:echo"
    assert [line.originated for line in data] == [Originated.MUD] * 2
    assert [str(line.line) for line in data] == [to_ansi("@Rhello@w there"), ""]
    assert "@" not in str(data[0].line)


def test_b7_compact_yes_adds_no_blank_line(env: Env) -> None:
    env.fake.gmcp["config.compact"] = "YES"
    env.comm("hi")
    assert env.echoed() == [["hi"]]


def test_b7_compact_not_yes_adds_a_blank_line(env: Env) -> None:
    env.fake.gmcp["config.compact"] = "NO"
    env.comm("hi")
    assert env.echoed() == [["hi", ""]]


def test_b7_multiline_message_is_one_line_each(env: Env) -> None:
    env.comm("one\r\ntwo\nthree")
    assert env.echoed() == [["one", "two", "three", ""]]


def test_b7_beep_is_kept(env: Env) -> None:
    env.comm("ding\a")
    assert env.echoed() == [["ding\a", ""]]


def test_b7_echo_arms_the_end_gag(env: Env) -> None:
    env.comm("hi")
    assert env.fake.groups == [(GROUP, True)]
    assert {"end_gag_omit", "end_gag_keep"} <= env.fake.enabled()


def test_b8_end_gag_triggers_are_added_off_in_a_global_group(env: Env) -> None:
    omit = env.fake.triggers["end_gag_omit"]
    keep = env.fake.triggers["end_gag_keep"]
    assert (omit["regex"], omit["omit"], omit["enabled"], omit["group"]) == (
        r"^$",
        True,
        False,
        GROUP,
    )
    assert (keep["regex"], keep["omit"], keep["enabled"], keep["group"]) == (
        r".",
        False,
        False,
        GROUP,
    )


def test_b8_blank_line_after_an_echo_is_omitted_then_the_group_is_off(env: Env) -> None:
    env.comm("hi")
    assert env.feed("") is True
    assert {"end_gag_omit", "end_gag_keep"}.isdisjoint(env.fake.enabled())
    assert env.fake.groups[-1] == (GROUP, False)
    assert env.feed("") is False


def test_b8_other_line_after_an_echo_is_kept_then_the_group_is_off(env: Env) -> None:
    env.comm("hi")
    assert env.feed("You see a door.") is False
    assert {"end_gag_omit", "end_gag_keep"}.isdisjoint(env.fake.enabled())


# b9: the six untagged triggers


@pytest.mark.parametrize(
    ("name", "line"),
    [
        ("warfare", "WARFARE: Alice attacks"),
        ("warfare", "GENOCIDE: Alice begins"),
        ("remort_auction", "Remort Auction: Bob bids"),
        ("global_quest", "Global Quest: starts"),
        ("info", "INFO: Alice levels"),
        ("raidinfo", "RAIDINFO: a raid"),
        ("claninfo", "CLANINFO: Alice joins"),
    ],
)
def test_b9_each_trigger_omits_its_line_and_arms_the_end_gag(
    hiding: Env, name: str, line: str
) -> None:
    hiding.run("nonchannels", name, "off")
    assert hiding.feed(line) is True
    assert hiding.fake.groups[-1] == (GROUP, True)


def test_b9_triggers_are_added_with_the_original_regexes_priority_and_stop(env: Env) -> None:
    for name, regex in NONCHANNEL_TRIGGERS:
        trigger = env.fake.triggers[name]
        assert trigger["regex"] == regex
        assert trigger["omit"] is True
        assert trigger["priority"] == 101
        assert trigger["stop"] is True
    assert "clan_donations" not in env.fake.triggers


def test_b9_triggers_are_off_while_never_hide(env: Env) -> None:
    assert set(UNTAGGED).isdisjoint(env.fake.enabled())
    assert env.feed("INFO: Alice levels") is False


def test_b9_triggers_are_off_while_hiding_with_every_echo_on(hiding: Env) -> None:
    assert set(UNTAGGED).isdisjoint(hiding.fake.enabled())


def test_b9_trigger_is_on_only_while_hiding_and_its_echo_is_off(hiding: Env) -> None:
    hiding.run("nonchannels", "info", "off")
    assert hiding.fake.enabled() & set(UNTAGGED) == {"info"}
    hiding.plugin._api_enable_hiding(False, "plugins.aardwolf.chatwin")
    assert set(UNTAGGED).isdisjoint(hiding.fake.enabled())


# b10: the registry


def test_b10_never_hide_with_no_enabler(env: Env) -> None:
    assert env.plugin.never_hide is True


def test_b10_any_enabler_stops_never_hide_and_adds_the_defaults(env: Env) -> None:
    del env.plugin.nonchannels["info"]
    env.plugin._api_enable_hiding(True, "plugins.aardwolf.chatwin")
    assert env.plugin.never_hide is False
    assert env.plugin.nonchannels["info"] is True


def test_b10_the_last_enabler_dropping_restores_never_hide_and_the_triggers_off(
    hiding: Env,
) -> None:
    hiding.plugin._api_enable_hiding(True, "plugins.aardwolf.other")
    hiding.run("nonchannels", "info", "off")
    hiding.plugin._api_enable_hiding(False, "plugins.aardwolf.chatwin")
    assert not never_hide(hiding)
    assert "info" in hiding.fake.enabled()
    hiding.plugin._api_enable_hiding(False, "plugins.aardwolf.other")
    assert never_hide(hiding)
    assert set(UNTAGGED).isdisjoint(hiding.fake.enabled())


def test_b10_dropping_an_unknown_enabler_is_harmless(env: Env) -> None:
    env.plugin._api_enable_hiding(False, "plugins.aardwolf.nobody")
    assert env.plugin.never_hide is True


def test_b10_unloading_an_enabler_drops_it(hiding: Env) -> None:
    hiding.fake.record = {"plugin_id": "plugins.aardwolf.chatwin"}
    hiding.plugin._eventcb_plugin_unloaded()
    assert hiding.plugin.never_hide is True


def test_b10_unloading_another_plugin_changes_nothing(hiding: Env) -> None:
    hiding.fake.record = {"plugin_id": "plugins.aardwolf.other"}
    hiding.plugin._eventcb_plugin_unloaded()
    assert hiding.plugin.never_hide is False


def test_b10_enablers_and_buffer_survive_a_reload(env: Env) -> None:
    assert env.plugin.attributes_to_save_on_reload == ["enablers", "msg_buffer"]


# b11, b22: checkIfMuted


def test_b11_api_check_if_muted_is_case_insensitive(env: Env) -> None:
    env.run("mute", "Alice")
    assert env.plugin._api_check_if_muted("ALICE") is True
    assert env.plugin._api_check_if_muted("Bob") is False


def test_b11_timed_mute_ends_and_is_saved_out(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    env.run("mute", "Alice", "1")
    assert env.plugin._api_check_if_muted("Alice") is True
    monkeypatch.setattr("time.time", lambda: float(NOW + 61))
    assert env.plugin._api_check_if_muted("Alice") is False
    assert env.plugin.mutes == {}
    assert "mutes" not in env.saved()


def test_b22_empty_player_is_not_muted(env: Env) -> None:
    env.run("mute", "Alice")
    assert env.plugin._api_check_if_muted("") is False
    env.comm("hi", player="")
    assert len(env.echoed()) == 1


# b12: mute and unmute


def test_b12_mute_forever(env: Env) -> None:
    result = env.run("mute", "Alice")
    assert result.success is True
    assert result.message[:2] == ["", "Muting Alice until removed."]
    assert env.plugin.mutes == {"alice": True}


def test_b12_mute_minutes_is_a_number(env: Env) -> None:
    result = env.run("mute", "Alice", "05")
    assert result.message[1] == "Muting Alice for 5 minutes."
    assert env.plugin.mutes == {"alice": NOW + 300}


def test_b12_mute_zero_minutes_expires_at_once(env: Env) -> None:
    result = env.run("mute", "Alice", "0")
    assert result.message[1] == "Muting Alice for 0 minutes."
    assert env.plugin._api_check_if_muted("Alice") is False


def test_b12_remute_overwrites(env: Env) -> None:
    env.run("mute", "Alice", "5")
    env.run("mute", "ALICE")
    assert env.plugin.mutes == {"alice": True}


def test_b12_unmute(env: Env) -> None:
    env.run("mute", "Alice")
    result = env.run("unmute", "Alice")
    assert result.message[:2] == ["", "Removing Alice from your muted list."]
    assert env.run("unmute", "Alice").message[1] == "Alice is not currently muted."


def test_b12_minutes_are_ignored_on_unmute(env: Env) -> None:
    env.run("mute", "Alice")
    assert env.run("unmute", "Alice", "9").message[1] == "Removing Alice from your muted list."


def test_b12_mute_saves(env: Env) -> None:
    env.run("mute", "Alice")
    assert env.saved()["mutes"] == [["alice", True]]


def test_b12_bad_name_is_refused(env: Env) -> None:
    result = env.run("mute", "Al-ice")
    assert result.success is False and env.plugin.mutes == {}
    assert env.run("unmute", "Al ice").success is False


def test_b12_bad_minutes_are_refused(env: Env) -> None:
    result = env.run("mute", "Alice", "soon")
    assert result.success is False and env.plugin.mutes == {}


def test_b12_no_name_only_lists(env: Env) -> None:
    result = env.run("mute")
    assert result.message == [
        "",
        "You are not currently muting anyone.",
        "(Muted players are not ignored in game, only removed from your channel output.)",
    ]
    assert env.run("unmute").message == result.message


# b13: the list


def test_b13_list_shows_rows_after_the_message(env: Env) -> None:
    env.run("mute", "bob")
    result = env.run("mute", "Alice", "120")
    assert result.message == [
        "",
        "Muting Alice for 120 minutes.",
        "You are muting:",
        "  1) - Alice (about 2 h)",
        "  2) - Bob (forever)",
        "",
        "(Muted players are not ignored in game, only removed from your channel output.)",
    ]


# b14: mute_clear


def test_b14_mute_clear(env: Env) -> None:
    env.run("mute", "Alice")
    result = env.run("mute_clear")
    assert result.message == ["Mute list cleared."]
    assert env.plugin.mutes == {}
    assert "mutes" not in env.saved()


# b15 to b17: echo


def test_b15_echo_status_lists_each_channel(env: Env) -> None:
    env.plugin.channels["say"] = False
    lines = env.run("echo").message
    assert lines[0] == "@YCurrent channel echo status: @w"
    assert "@Ysay @Rfalse@w" in lines and "@Yyell @Gtrue@w" in lines
    assert lines[-1] == ""
    names = [line.split()[0] for line in lines[1:-1]]
    assert names == sorted(names)


def test_b16_echo_on_needs_no_enabler_and_saves(env: Env) -> None:
    env.plugin.channels["say"] = False
    result = env.run("echo", "on")
    assert result.message == [
        "@YAll chats are now@G shown @Yin the main window.@w",
        '@YNote: This does not affect "other" (non-channel) messages, which must be '
        "toggled separately.@w",
        "",
    ]
    assert all(env.plugin.channels.values())
    assert env.saved()["channels"]["say"] is True


def test_b17_echo_off_while_never_hide_is_refused_and_not_saved(env: Env) -> None:
    env.plugin.channels["say"] = False  # unsaved: a save would write it
    result = env.run("echo", "off")
    assert result.success is False
    assert "such as chatwin" in "\n".join(result.message)
    assert env.plugin.channels["say"] is False and env.plugin.channels["yell"] is True
    assert env.saved()["channels"]["say"] is True


def test_b17_echo_off_while_hiding(hiding: Env) -> None:
    result = hiding.run("echo", "off")
    assert result.success is True
    assert result.message[0] == "@YAll chats are now@R hidden @Yin the main window.@w"
    assert not any(hiding.plugin.channels.values())
    assert hiding.saved()["channels"]["say"] is False


# b18: channels and nonchannels


def test_b18_channels_lists_and_sets(env: Env) -> None:
    lines = env.run("channels").message
    assert len(lines) == len(INIT_CHANNEL_KEYS)
    assert lines[0] == "on   answer"
    assert env.run("channels", "say", "off").message == ["Channel say is off."]
    assert env.plugin.channels["say"] is False
    assert env.saved()["channels"]["say"] is False
    assert env.run("channels", "say").message == ["Channel say is off."]


def test_b18_unknown_channel_is_refused(env: Env) -> None:
    result = env.run("channels", "nope", "off")
    assert result.success is False and result.message == ["Unknown channel: nope"]


def test_b18_nonchannels_lists_and_sets_and_follows_the_triggers(hiding: Env) -> None:
    lines = hiding.run("nonchannels").message
    assert len(lines) == len(INIT_NONCHANNEL_KEYS)
    assert "on   clan_donations  (Clan Donations)" in lines
    assert "info" not in hiding.fake.enabled()
    assert hiding.run("nonchannels", "info", "off").message == ["Chat info is off."]
    assert "info" in hiding.fake.enabled()
    assert hiding.saved()["nonchannels"]["info"] is False
    hiding.run("nonchannels", "info", "on")
    assert "info" not in hiding.fake.enabled()


def test_b18_unknown_nonchannel_is_refused(env: Env) -> None:
    result = env.run("nonchannels", "nope", "off")
    assert result.success is False and result.message == ["Unknown chat: nope"]


# b19, b20: ig and the ignore list


def test_b19_ig_enables_the_ignore_triggers(env: Env) -> None:
    assert {"ignoreLimit", "ignoreStart"}.isdisjoint(env.fake.enabled())
    env.typed("ignore Alice")
    assert {"ignoreLimit", "ignoreStart"} <= env.fake.enabled()
    assert env.plugin.ignore_name == "Alice"


def test_b19_ig_variants_and_case(env: Env) -> None:
    for text in ("ig Alice", "ign Alice", "IGNOR Alice", "ig"):
        env.plugin.ignore_name = ""
        env.typed(text)
        assert env.plugin.ignore_name == ("" if text == "ig" else "Alice")


def test_b19_other_lines_are_ignored(env: Env) -> None:
    for text in ("look", "igx Alice", "ignored Alice", "ig Alice Bob"):
        env.typed(text)
    env.typed("ig Alice", fromclient=False)
    env.fake.record = {"line": SimpleNamespace(line="ig Alice", is_io=False, fromclient=True)}
    env.plugin._eventcb_mud_sent()
    env.fake.record = {"line": None}
    env.plugin._eventcb_mud_sent()
    env.fake.record = {"line": SimpleNamespace(line=b"ig Alice", is_io=True, fromclient=True)}
    env.plugin._eventcb_mud_sent()
    assert {"ignoreLimit", "ignoreStart"}.isdisjoint(env.fake.enabled())


def test_b19_the_ig_line_is_not_resent(env: Env) -> None:
    env.typed("ig Alice")
    assert env.fake.sent == []


def test_b19_ignore_limit_off_until_an_ig_and_hints_the_mute(env: Env) -> None:
    assert env.feed("You are already ignoring 10 people.") is False
    assert FakeSend.runs == []
    env.typed("ig Alice")
    env.feed("You are already ignoring 10 people.")
    assert FakeSend.runs == [
        [
            "Maybe you'd like to just mute channel messages from them instead with "
            "`#bp.aardwolf.chatecho.mute Alice`?"
        ]
    ]
    assert "ignoreLimit" not in env.fake.enabled()
    assert env.plugin.ignore_name == ""


def test_b19_no_hint_when_the_name_is_muted(env: Env) -> None:
    env.run("mute", "Alice")
    env.typed("ig alice")
    env.feed("You are already ignoring 10 people.")
    assert FakeSend.runs == []


def test_b19_ig_with_no_name_hints_with_an_empty_name(env: Env) -> None:
    env.typed("ig")
    env.feed("You are already ignoring 10 people.")
    assert len(FakeSend.runs) == 1


def test_b20_ignore_start_arms_the_end_and_the_list_follows(env: Env) -> None:
    env.run("mute", "Alice")
    env.typed("ig Bob")
    assert env.feed("You are ignoring:") is False
    assert env.fake.enabled() & {"ignoreStart", "ignoreLimit", "ignoreEnd"} == {"ignoreEnd"}
    env.feed("")
    assert "ignoreEnd" not in env.fake.enabled()
    assert FakeSend.runs == [
        [
            "",
            "You are muting:",
            "  1) - Alice (forever)",
            "",
            "(Muted players are not ignored in game, only removed from your channel output.)",
        ]
    ]


def test_b20_start_matches_the_empty_ignore_list(env: Env) -> None:
    env.typed("ig Bob")
    env.feed("You are not ignoring anyone.")
    assert "ignoreEnd" in env.fake.enabled()


def test_b20_ignore_triggers_do_not_omit(env: Env) -> None:
    for name in ("ignoreLimit", "ignoreStart", "ignoreEnd"):
        assert env.fake.triggers[name]["omit"] is False


# b21: the defaults and the store


def test_b21_defaults(env: Env) -> None:
    assert len(env.plugin.channels) == 47 and all(env.plugin.channels.values())
    assert set(env.plugin.nonchannels) == set(INIT_NONCHANNEL_KEYS)
    assert all(env.plugin.nonchannels.values())


def test_d10_store_round_trip(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    first = make_env(monkeypatch, tmp_path)
    first.run("channels", "say", "off")
    first.run("mute", "Alice")
    first.run("mute", "Bob", "5")
    first.plugin._api_enable_hiding(True, "plugins.aardwolf.chatwin")
    first.run("nonchannels", "info", "off")
    second = make_env(monkeypatch, tmp_path)
    assert second.plugin.channels["say"] is False
    assert second.plugin.nonchannels["info"] is False
    assert second.plugin.mutes == {"alice": True, "bob": NOW + 300}


def test_d10_save_drops_expired_mutes_and_the_key_when_empty(
    env: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    env.run("mute", "Alice", "1")
    assert "mutes" in env.saved()
    monkeypatch.setattr("time.time", lambda: float(NOW + 120))
    env.run("channels", "say", "off")
    assert "mutes" not in env.saved()


# the Chat Echo view (the owner's follow-up in #404: the edit items open a window that edits)


def view_lines(view: dict[str, Any], tab: str) -> list[dict[str, Any]]:
    """The lines of a tab of the view."""
    tabs = view["body"][0]["tabs"]
    node = next(t for t in tabs if t["id"] == tab)
    return [line for body in node["body"] for line in body["lines"]]


def link_of(line: dict[str, Any]) -> dict[str, Any] | None:
    """The link of a line, when one of its spans has one."""
    return next((span["link"] for span in line["spans"] if "link" in span), None)


def line_text(line: dict[str, Any]) -> str:
    """The plain text of a line."""
    return "".join(span["text"] for span in line["spans"])


def test_view_provider_is_added_with_hints(env: Env) -> None:
    owner, name, kwargs = env.fake.provider_added[0]
    assert (owner, name) == (PLUGIN_ID, "echo")
    assert kwargs["kind"] == "view"
    assert kwargs["hints"]["title"] == "Chat Echo"
    assert kwargs["hints"]["open_on_change"] is True


def test_view_lists_every_channel_sorted_with_a_toggle_link(env: Env) -> None:
    env.run("channels", "say", "off")
    lines = view_lines(env.fake.provider(), "channels")
    assert [line_text(line).split()[0] for line in lines] == sorted(env.plugin.channels)
    say = next(line for line in lines if line_text(line).startswith("say "))
    assert line_text(say).split()[1] == "off"
    assert link_of(say) == {"command": "#bp.aardwolf.chatecho.channels", "args": ["say", "on"]}
    gossip = next(line for line in lines if line_text(line).startswith("gossip"))
    assert link_of(gossip) == {
        "command": "#bp.aardwolf.chatecho.channels",
        "args": ["gossip", "off"],
    }


def test_view_lists_the_non_channels_with_their_labels(env: Env) -> None:
    lines = view_lines(env.fake.provider(), "nonchannels")
    assert [line_text(line).split()[0] for line in lines] == sorted(INIT_NONCHANNEL_KEYS)
    info = next(line for line in lines if line_text(line).startswith("info "))
    assert link_of(info) == {
        "command": "#bp.aardwolf.chatecho.nonchannels",
        "args": ["info", "off"],
    }
    assert "INFO:" in line_text(info)


def test_view_toggle_runs_the_existing_command_and_the_view_follows(env: Env) -> None:
    """A click is the channels command with the link's args; the next view shows the new state."""
    link = link_of(
        next(
            line
            for line in view_lines(env.fake.provider(), "channels")
            if line_text(line).startswith("tell ")
        )
    )
    assert link is not None
    env.run("channels", *link["args"])
    assert env.plugin.channels["tell"] is False
    tell = next(
        line
        for line in view_lines(env.fake.provider(), "channels")
        if line_text(line).startswith("tell ")
    )
    assert link_of(tell) == {"command": "#bp.aardwolf.chatecho.channels", "args": ["tell", "on"]}


def test_view_non_channel_toggle_turns_the_trigger_on(hiding: Env) -> None:
    link = link_of(
        next(
            line
            for line in view_lines(hiding.fake.provider(), "nonchannels")
            if line_text(line).startswith("info ")
        )
    )
    assert link is not None
    hiding.run("nonchannels", *link["args"])
    assert hiding.plugin.nonchannels["info"] is False
    assert "info" in hiding.fake.enabled()


def test_view_mutes_tab_has_an_unmute_link_and_the_duration(env: Env) -> None:
    env.run("mute", "Alice")
    env.run("mute", "Bob", "30")
    lines = view_lines(env.fake.provider(), "mutes")
    texts = [line_text(line) for line in lines]
    assert "Alice (forever)" in texts[0] and "Bob (about 30 m)" in texts[1]
    assert link_of(lines[0]) == {"command": "#bp.aardwolf.chatecho.unmute", "args": ["Alice"]}
    env.run("unmute", *link_of(lines[1])["args"])  # type: ignore[index]
    assert "bob" not in env.plugin.mutes


def test_view_mutes_tab_when_nobody_is_muted(env: Env) -> None:
    lines = view_lines(env.fake.provider(), "mutes")
    assert line_text(lines[0]) == "You are not currently muting anyone."


def test_view_expired_mutes_are_not_listed(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    env.run("mute", "Alice", "1")
    monkeypatch.setattr("time.time", lambda: float(NOW + 120))
    monkeypatch.setattr("aardwolf.chatecho.plugin._chatecho.time.time", lambda: float(NOW + 120))
    assert "Alice" not in "".join(
        line_text(item) for item in view_lines(env.fake.provider(), "mutes")
    )


def test_view_menu_has_echo_all_none_mute_prompt_and_clear(env: Env) -> None:
    menu = env.fake.provider()["menu"]
    assert [(item["label"], item["command"], item.get("args")) for item in menu] == [
        ("Echo All", "#bp.aardwolf.chatecho.echo", "on"),
        ("Echo None", "#bp.aardwolf.chatecho.echo", "off"),
        ("Add player to Mute List", "#bp.aardwolf.chatecho.mute", []),
        ("Clear mute list", "#bp.aardwolf.chatecho.mute_clear", None),
    ]
    assert [(f["name"], f["label"], f.get("required", True)) for f in menu[2]["prompt"]] == [
        ("player", "Player", True),
        ("minutes", "Minutes", False),
    ]
    assert "prompt" not in menu[3]


def test_view_mutes_tab_add_mute_link_with_and_without_mutes(env: Env) -> None:
    def add_link() -> dict[str, Any]:
        lines = view_lines(env.fake.provider(), "mutes")
        found = [line for line in lines if line_text(line) == "Add mute"]
        assert len(found) == 1
        link = link_of(found[0])
        assert link is not None
        return link

    empty = add_link()
    env.run("mute", "Alice")
    full = add_link()
    assert empty == full
    assert full["command"] == "#bp.aardwolf.chatecho.mute" and full["args"] == []
    assert [(f["name"], f.get("required", True)) for f in full["prompt"]] == [
        ("player", True),
        ("minutes", False),
    ]
    assert full["prompt"] == env.fake.provider()["menu"][2]["prompt"]


def test_view_with_the_mute_prompts_passes_core_validation(env: Env) -> None:
    from bastproxy.libs.webview import validate_view

    validate_view(env.fake.provider())
    env.run("mute", "Alice")
    validate_view(env.fake.provider())


def test_mute_with_prompt_style_values(env: Env) -> None:
    """A client sends the typed values as positional arguments; Cancel sends nothing."""
    timed = env.run("mute", "Ann", "5")
    assert env.plugin.mutes == {"ann": NOW + 300}
    assert timed.message[1] == "Muting Ann for 5 minutes."
    forever = env.run("mute", "Bob")  # blank minutes are dropped: forever
    assert forever.message[1] == "Muting Bob until removed."
    assert env.plugin.mutes["bob"] is True


def test_mute_with_prompt_values_rejects_bad_minutes(env: Env) -> None:
    result = env.run("mute", "Ann", "soon")
    assert result.success is False and result.message == ["soon is not a number of minutes."]
    assert env.plugin.mutes == {}


@pytest.mark.parametrize(
    "words",
    [
        ("echo", "on"),
        ("channels", "say", "off"),
        ("nonchannels", "info", "off"),
        ("mute", "Alice"),
        ("unmute", "Alice"),
        ("mute_clear",),
    ],
)
def test_view_is_refreshed_when_settings_or_mutes_change(env: Env, words: tuple[str, ...]) -> None:
    env.fake.changed.clear()
    env.run(*words)
    assert env.fake.changed == [(PLUGIN_ID, "echo")]


def test_edit_command_selects_the_tab_and_refreshes(env: Env) -> None:
    env.fake.changed.clear()
    result = env.run("edit", "mutes")
    assert result.success
    assert env.fake.provider()["body"][0]["selected"] == "mutes"
    assert env.fake.changed == [(PLUGIN_ID, "echo")]
    env.run("edit")
    assert env.fake.provider()["body"][0]["selected"] == "channels"


def test_edit_command_refuses_an_unknown_section(env: Env) -> None:
    with pytest.raises(argparse.ArgumentError):
        env.run("edit", "bogus")


def test_view_without_an_accepted_provider_is_not_announced(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    env = make_env(monkeypatch, tmp_path)
    env.plugin._provider_added = False
    env.fake.changed.clear()
    env.run("echo", "on")
    assert env.fake.changed == []
