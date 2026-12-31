"""Tests for the Aardwolf eq plugin, with a stubbed API that drives its triggers."""

import copy
import re
from collections.abc import Callable, Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any
from unittest.mock import MagicMock

import pytest
from event_keys import assert_raised_described
from mudcmds_support import CoreHide

import aardwolf
from aardwolf._libs.itemu import WEARLOCS
from aardwolf.eq.libs import EVENTS as SUFFIX_EVENTS
from aardwolf.eq.libs import (
    HIDE_MAX_LINES,
)
from aardwolf.eqdb.libs import ItemStore

if TYPE_CHECKING:
    from bastproxy.libs.records import NetworkData
    from bastproxy.plugins.core.commands import CommandResult

    from aardwolf.eq.plugin._eq import EqPlugin

PLUGIN_ID = "plugins.aardwolf.eq"
EVENT_INVENTORY_ADDED = f"ev_{PLUGIN_ID}_inventory_added"
EVENT_INVENTORY_REMOVED = f"ev_{PLUGIN_ID}_inventory_removed"
EVENT_PUT = f"ev_{PLUGIN_ID}_put"
EVENT_REMOVED = f"ev_{PLUGIN_ID}_removed"
EVENT_TAKEN = f"ev_{PLUGIN_ID}_taken"
EVENT_WORN = f"ev_{PLUGIN_ID}_worn"
EVENTS = {f"ev_{PLUGIN_ID}_{suffix}": info for suffix, info in SUFFIX_EVENTS.items()}
GROUP = f"{PLUGIN_ID}.data"
PROMPT = "[201/201hp 176/176mn 630/630mv 13qt 773tnl] >"
SWORD = "1001,KG,a test sword,25,5,0,24,-1"
CLOAK = "1002,,a test cloak,10,7,0,7,-1"
POTION = "2001,,a test potion,5,8,0,-1,-1"
BAG = "2002,K,a test bag,1,11,0,-1,-1"
GEM = "3001,,a test gem,1,6,0,-1,-1"
KEY = "4001,,a test key,1,13,0,-1,-1"
RING = "5001,,a test ring,1,6,0,-1,-1"
EQDATA = ["{eqdata}", SWORD, CLOAK, "{/eqdata}"]
INVDATA = ["{invdata}", POTION, BAG, "{/invdata}"]
BAGDATA = ["{invdata 2002}", GEM, "{/invdata}"]
KEYDATA = ["{keyring}", KEY, "{/keyring}"]
VAULTDATA = ["{vault}", RING, "{/vault}"]
COUNTS = "{vaultcounts}1,1,50{/vaultcounts}"
NO_VAULT = "You do not have a vault. See 'help vault' for how to acquire one."


class FakeApi:
    """A stand-in for the bastproxy API that records the calls and drives the triggers."""

    def __init__(self) -> None:
        self.gmcp: dict[str, Any] = {}
        self.events_added: list[str] = []
        self.types: dict[str, dict[str, Any]] = {}
        self.removed_types: list[str] = []
        self.started: list[str] = []
        self.finished: list[str] = []
        self.queued: list[str] = []
        self.raised: list[tuple[str, dict[str, Any]]] = []
        self.triggers: dict[str, dict[str, Any]] = {}
        self.callbacks: dict[str, Callable[..., Any]] = {}
        self.group_toggles: list[tuple[str, bool]] = []
        self.a102: list[tuple[str, bool]] = []
        self.core = CoreHide(lambda: self.record)
        self.shown: list[str] = []
        self.hidden: list[str] = []
        self.record: dict[str, Any] = {}
        self.args: dict[str, Any] = {}
        self.existing: set[str] = set()
        self.saved: list[dict[str, Any]] = []
        self.tasks: list[Any] = []
        self.aliases: dict[str, dict[str, Any]] = {}

    def __call__(self, name: str) -> Callable[..., Any]:
        """Return the fake for an API name."""
        table: dict[str, Callable[..., Any]] = {
            "plugins.core.events:event.add": lambda ev, by, **kw: self.events_added.append(ev),
            "plugins.core.events:event.raise": self._event_raise,
            "plugins.core.events:event.current.record.get": lambda: self.record,
            "plugins.core.mudcmds:type.add": self._type_add,
            "plugins.core.mudcmds:type.remove": self.removed_types.append,
            "plugins.core.mudcmds:command.queue": self.queued.append,
            "plugins.core.mudcmds:command.start": self.started.append,
            "plugins.core.mudcmds:command.finish": self._command_finish,
            "plugins.core.triggers:trigger.add": self._trigger_add,
            "plugins.core.triggers:trigger.register": self._trigger_register,
            "plugins.core.triggers:group.toggle.enable": self._group_toggle,
            "plugins.aardwolf.a102:option.toggle": self._a102_toggle,
            "plugins.core.colors:colorcode.strip": lambda text: re.sub(
                r"@x\d{1,3}|@[A-Za-z]", "", text
            ),
            "plugins.core.commands:command.current.args.get": lambda: self.args,
            "libs.net.protocols:gmcp.value.get": self.gmcp.get,
            "libs.api:api.exists": lambda api_name: api_name in self.existing,
            "plugins.aardwolf.eqdb:item.save": self._item_save,
            "libs.asynch:task.add": lambda coro, _name: self.tasks.append(coro),
            "plugins.core.commands:command.prefix.get": lambda: "#bp",
            "plugins.client.aliases:alias.add": self._alias_add,
            "plugins.client.aliases:alias.get": lambda alias: self.aliases.get(alias),
            "plugins.client.aliases:alias.remove": lambda alias: bool(self.aliases.pop(alias, 0)),
        }
        return table[name]

    def _alias_add(self, alias: str, expansion: str, group: str = "") -> bool:
        self.aliases[alias] = {"expansion": expansion, "group": group}
        return True

    def _event_raise(self, name: str, event_args: dict[str, Any] | None = None) -> None:
        self.raised.append((name, event_args or {}))

    def _item_save(self, item: dict[str, Any]) -> bool:
        self.saved.append(item)
        return True

    def _type_add(self, cmdtype: str, cmd: str, regex: str, **kwargs: object) -> None:
        self.types[cmdtype] = {"cmd": cmd, "regex": regex, **kwargs}
        self.core.add_type(cmdtype, cmd, regex, **kwargs)

    def _command_finish(self, cmdtype: str) -> None:
        self.finished.append(cmdtype)
        self.core.finished(cmdtype)

    def _trigger_add(self, name: str, regex: str, **kwargs: object) -> SimpleNamespace:
        self.triggers[name] = {
            "regex": regex,
            "enabled": kwargs.get("enabled", True),
            "group": kwargs.get("group"),
            "omit": kwargs.get("omit", False),
        }
        return SimpleNamespace(success=True, trigger=SimpleNamespace(trigger_id=name))

    def _trigger_register(self, trigger_id: str, func: Callable[..., Any]) -> bool:
        self.callbacks[trigger_id] = func
        return True

    def _a102_toggle(self, name: str, flag: bool) -> bool:
        self.a102.append((name, flag))
        return True

    def _group_toggle(self, group: str, flag: bool) -> bool:
        assert any(t["group"] == group for t in self.triggers.values()), f"unknown group {group}"
        self.group_toggles.append((group, flag))
        for trigger in self.triggers.values():
            if trigger["group"] == group:
                trigger["enabled"] = flag
        return True

    def feed(
        self,
        lines: list[str],
        prompt: bool = False,
        colored: dict[str, str] | None = None,
    ) -> None:
        """Run each line through the triggers, as the triggers plugin does."""
        for index, text in enumerate(lines):
            marked = prompt and index == len(lines) - 1
            line = SimpleNamespace(
                noansi=text,
                colorcoded=(colored or {}).get(text, text),
                is_prompt=marked,
                send=True,
                internal=False,
            )
            self.record = {"matches": {}, "line": line}
            self.core.line()
            for name, trigger in list(self.triggers.items()):
                if not trigger["enabled"]:
                    continue
                match = re.match(trigger["regex"], text)
                if match and name in self.callbacks:
                    if trigger.get("omit"):
                        line.send = False
                    self.record = {"matches": match.groupdict(), "line": line}
                    self.callbacks[name]()
            (self.shown if line.send else self.hidden).append(text)

    def enabled(self) -> set[str]:
        """The names of the enabled triggers."""
        return {name for name, trigger in self.triggers.items() if trigger["enabled"]}


class Env:
    """The plugin under test with its fake API and the commands it sent."""

    def __init__(self, plugin: "EqPlugin", fake: FakeApi, sent: list[str]) -> None:
        self.plugin = plugin
        self.fake = fake
        self.sent = sent

    def queued_read(self, cmdtype: str) -> None:
        """mudcmds sends a queued data command: run its beforef, then arm its hide window."""
        spec = self.fake.types[cmdtype]
        spec["beforef"]()
        self.fake.core.sent(cmdtype, spec["cmd"])

    def fill(self) -> None:
        """Read worn, inventory, bag, keyring and vault, typed, so everything is shown."""
        for block in (EQDATA, INVDATA, BAGDATA, KEYDATA, VAULTDATA):
            self.fake.feed(block)
        self.fake.feed([COUNTS])
        self.fake.raised.clear()
        self.fake.queued.clear()
        self.sent.clear()

    def invmon(self, action: int, serial: int, container: int = -1, location: int = -1) -> None:
        """Feed one invmon line."""
        self.fake.feed([f"{{invmon}}{action},{serial},{container},{location}"])

    def disconnect(self) -> None:
        """The MUD link closes."""
        self.plugin._eventcb_disconnect()
        self.fake.core.disconnect()


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Env]:
    """Build an EqPlugin with a fake API and load it."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from aardwolf.eq.plugin import _eq

    sent: list[str] = []

    class FakeSend:
        def __init__(self, message: "NetworkData") -> None:
            self.message = message

        def __call__(self) -> None:
            sent.extend(str(item.line) for item in self.message)

    monkeypatch.setattr(_eq, "SendDataDirectlyToMud", FakeSend)
    fake = FakeApi()
    plugin = _eq.EqPlugin.__new__(_eq.EqPlugin)
    plugin.plugin_id = PLUGIN_ID
    plugin.api = MagicMock(side_effect=fake)
    plugin._phook_init_plugin()
    plugin._phook_initialize()
    yield Env(plugin, fake, sent)


# loading


def test_plugin_is_discovered(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The loader's discovery finds the plugin without errors."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from bastproxy.libs.plugins.imputils import find_packages_and_plugins

    result = find_packages_and_plugins(Path(aardwolf.__file__).resolve().parent, "aardwolf.")
    assert not result.errors
    assert "aardwolf.eq" in {p["plugin_id"] for p in result.plugins}


def test_dependencies_leave_out_other_plugins() -> None:
    """The plugin depends on core and connect, and not on eqdb or another feature plugin."""
    from aardwolf import eq

    assert "plugins.aardwolf.connect" in eq.PLUGIN_DEPENDENCIES
    assert not any(dep.endswith("eqdb") for dep in eq.PLUGIN_DEPENDENCIES)


def test_after_load(env: Env) -> None:
    """after_load adds the events, the four types and the triggers; only the line trigger is off."""
    fake = env.fake
    assert set(fake.events_added) == set(EVENTS)
    assert set(fake.types) == {"eq_worn", "eq_inventory", "eq_keyring", "eq_vault"}
    worn = fake.types["eq_worn"]
    assert (worn["cmd"], worn["regex"]) == ("eqdata", r"^eqdata$")
    assert worn["hide_output"] is True
    assert worn["hide_start"] == r"^\{eqdata\}$"
    # no hide_end on any type: the window closes at the prompt after finish
    assert all("hide_end" not in spec for spec in fake.types.values())
    assert worn["hide_max"] == HIDE_MAX_LINES + 2
    vault = fake.types["eq_vault"]
    assert vault["cmd"] == "vault data"
    assert re.match(vault["hide_start"], "{vault}")
    assert re.match(vault["hide_start"], NO_VAULT)
    assert fake.types["eq_keyring"]["cmd"] == "keyring data"
    assert fake.types["eq_inventory"]["regex"] == r"^invdata$"
    assert set(fake.triggers) == {
        "eq_invmon",
        "eq_invitem",
        "eq_data_start",
        "eq_data_end",
        "eq_vaultcounts",
        "eq_no_vault",
        "eq_dead",
        "eq_portal_refused",
        "eq_data_line",
    }
    assert fake.enabled() == set(fake.triggers) - {"eq_data_line"}
    assert fake.triggers["eq_data_line"]["group"] == GROUP
    assert set(fake.callbacks) == set(fake.triggers)


def test_character_active_queues_worn_inventory_keyring(env: Env) -> None:
    """Outside a bank the vault is left out."""
    env.plugin._phook_character_active()
    assert env.fake.queued == ["eq_worn", "eq_inventory", "eq_keyring"]


def test_character_active_in_a_bank_queues_the_vault(env: Env) -> None:
    env.fake.gmcp["room.info.details"] = "bank,safe"
    env.plugin._phook_character_active()
    assert env.fake.queued == ["eq_worn", "eq_inventory", "eq_keyring", "eq_vault"]


def test_character_active_without_gmcp_does_not_raise(env: Env) -> None:
    """A missing room is not a bank."""
    env.fake.gmcp.clear()
    env.plugin._phook_character_active()
    assert "eq_vault" not in env.fake.queued
    env.fake.gmcp["room.info.details"] = None
    env.plugin._phook_character_active()
    assert "eq_vault" not in env.fake.queued


# the data commands


def test_queued_eqdata_fills_the_state_and_is_hidden(env: Env) -> None:
    fake = env.fake
    env.queued_read("eq_worn")
    fake.feed(EQDATA)
    fake.feed([PROMPT], prompt=True)
    assert env.plugin.state.worn[24] == 1001
    assert env.plugin.state.worn[7] == 1002
    assert fake.started == ["eq_worn"]
    assert fake.finished == ["eq_worn"]
    # the prompt after the end tag is hidden too, then the window is closed
    assert fake.hidden == [*EQDATA, PROMPT]
    assert fake.shown == []
    fake.feed(["Someone tells you 'hello'"])
    assert fake.shown == ["Someone tells you 'hello'"]
    assert not fake.enabled() & {"eq_data_line"}


def test_data_line_trigger_is_on_only_inside_a_block(env: Env) -> None:
    fake = env.fake
    fake.feed([SWORD])
    assert env.plugin.state.items == {}
    fake.feed(["{eqdata}"])
    assert "eq_data_line" in fake.enabled()
    fake.feed([SWORD, "{/eqdata}"])
    assert "eq_data_line" not in fake.enabled()
    assert fake.group_toggles == [(GROUP, True), (GROUP, False)]


def test_typed_eqdata_is_parsed_and_shown(env: Env) -> None:
    fake = env.fake
    fake.feed(EQDATA)
    fake.feed([PROMPT], prompt=True)
    assert env.plugin.state.worn[24] == 1001
    assert fake.shown == [*EQDATA, PROMPT]
    assert fake.hidden == []
    # only a queued command starts timing, so a typed one never trips mudcmds' start check
    assert fake.started == []


def test_queued_invdata_adds_the_bag_type_and_queues_it(env: Env) -> None:
    fake = env.fake
    env.queued_read("eq_inventory")
    fake.feed(INVDATA)
    assert env.plugin.state.serials("Inventory") == [2001, 2002]
    assert fake.types["eq_container_2002"]["cmd"] == "invdata 2002"
    assert fake.types["eq_container_2002"]["regex"] == r"^invdata 2002$"
    assert fake.types["eq_container_2002"]["hide_start"] == r"^\{invdata 2002\}$"
    assert fake.queued == ["eq_container_2002"]


def test_bag_block_fills_the_bag_and_is_hidden(env: Env) -> None:
    fake = env.fake
    fake.feed(INVDATA)
    fake.core.disconnect()
    env.queued_read("eq_container_2002")
    fake.shown.clear()
    fake.feed(BAGDATA)
    fake.feed([PROMPT], prompt=True)
    assert env.plugin.state.serials("2002") == [3001]
    assert fake.finished[-1] == "eq_container_2002"
    assert fake.hidden[-len(BAGDATA) :] == BAGDATA
    assert fake.shown == [PROMPT]


def test_second_inventory_read_does_not_add_the_bag_type_again(env: Env) -> None:
    fake = env.fake
    fake.feed(INVDATA)
    fake.feed(INVDATA)
    assert list(fake.types).count("eq_container_2002") == 1
    assert fake.queued == ["eq_container_2002"]


def test_a_typed_block_for_an_unknown_bag_gets_a_type_for_later(env: Env) -> None:
    env.fake.feed(["{invdata 777}", GEM, "{/invdata}"])
    assert env.plugin.state.serials("777") == [3001]
    assert "eq_container_777" in env.fake.types
    # no start for a type that did not exist; mudcmds ignores a finish that is not current
    assert env.fake.started == []


def test_queued_vault_hides_through_the_next_prompt_and_stores_int_counts(env: Env) -> None:
    fake = env.fake
    env.queued_read("eq_vault")
    fake.feed(VAULTDATA)
    fake.feed([COUNTS])
    fake.feed([PROMPT], prompt=True)
    fake.feed(["a later line"])
    assert fake.hidden == [*VAULTDATA, COUNTS, PROMPT]
    assert fake.shown == ["a later line"]
    assert env.plugin.state.serials("Vault") == [5001]
    assert env.plugin.state.vault_counts == {"items": 1, "total": 1, "max": 50}


def test_queued_vault_with_no_vault_finishes_and_is_hidden(env: Env) -> None:
    """Aardwolf's no-vault answer ends the queued read at once, and it and its prompt are hidden."""
    fake = env.fake
    env.fill()
    fake.finished.clear()
    fake.shown.clear()
    env.queued_read("eq_vault")
    fake.feed([NO_VAULT, ""])
    fake.feed([PROMPT], prompt=True)
    fake.feed(["a later line"])
    assert fake.finished == ["eq_vault"]
    assert fake.hidden == [NO_VAULT, "", PROMPT]
    assert fake.shown == ["a later line"]
    assert env.plugin.state.serials("Vault") == []
    assert env.plugin.state.vault_counts is None


def test_typed_vault_data_with_no_vault_is_shown(env: Env) -> None:
    fake = env.fake
    fake.feed([NO_VAULT, ""])
    fake.feed([PROMPT], prompt=True)
    assert fake.shown == [NO_VAULT, "", PROMPT]
    assert env.plugin.state.serials("Vault") == []


def test_queued_keyring_is_hidden(env: Env) -> None:
    env.queued_read("eq_keyring")
    env.fake.feed(KEYDATA)
    env.fake.feed([PROMPT], prompt=True)
    assert env.plugin.state.serials("Keyring") == [4001]
    assert env.fake.hidden == [*KEYDATA, PROMPT]
    assert env.fake.shown == []


def test_mismatched_end_tag_does_not_commit(env: Env) -> None:
    fake = env.fake
    fake.feed(["{eqdata}", SWORD, "{/keyring}"])
    assert env.plugin.state.worn[24] is None
    fake.feed(["{/eqdata}"])
    assert env.plugin.state.worn[24] == 1001


def test_a_bad_line_inside_a_block_is_skipped(env: Env) -> None:
    env.fake.feed(["{eqdata}", "12,not,an,item", SWORD, "{/eqdata}"])
    assert env.plugin.state.serials("Worn") == [1001]


def test_a_block_end_without_a_start_is_ignored(env: Env) -> None:
    env.fake.feed(["{/eqdata}"])
    assert env.fake.finished == []


# invmon


def test_invmon_wear_raises_a_deep_copied_item(env: Env) -> None:
    env.fill()
    env.invmon(2, 2001, location=5)
    name, payload = env.fake.raised[0]
    assert name == EVENT_WORN
    assert payload["location"] == 5
    assert payload["item"]["serial"] == 2001
    payload["item"]["name"] = "changed"
    assert env.plugin.state.items[2001]["name"] == "a test potion"
    assert env.plugin.state.worn[5] == 2001
    assert_raised_described(env.fake.raised, EVENTS)


def test_invmon_remove_raises_removed(env: Env) -> None:
    env.fill()
    env.invmon(1, 1001, location=24)
    assert [n for n, _ in env.fake.raised] == [EVENT_REMOVED]
    assert env.plugin.state.serials("Inventory")[0] == 1001


def test_invmon_put_in_a_bag_raises_put_with_serial_and_container(env: Env) -> None:
    env.fill()
    env.invmon(6, 2001, container=2002)
    name, payload = env.fake.raised[0]
    assert name == EVENT_PUT
    assert payload["serial"] == 2001
    assert payload["container"] == "2002"
    assert env.plugin.state.serials("2002")[0] == 2001
    assert_raised_described(env.fake.raised, EVENTS)


def test_invmon_all_actions_raise_only_described_keys(env: Env) -> None:
    env.fill()
    for action, serial, container in (
        (5, 3001, 2002),
        (11, 2001, -1),
        (12, 4001, -1),
        (9, 2001, -1),
        (10, 5001, -1),
        (4, 1001, -1),
        (3, 3001, -1),
    ):
        env.invmon(action, serial, container)
    names = {name for name, _ in env.fake.raised}
    assert {EVENT_TAKEN, EVENT_PUT, EVENT_INVENTORY_REMOVED} <= names
    assert_raised_described(env.fake.raised, EVENTS)


def test_invmon_added_unknown_item_refreshes_the_inventory(env: Env) -> None:
    env.fill()
    env.invmon(4, 9999)
    assert env.fake.raised == [
        (EVENT_PUT, {"serial": 9999, "container": "Inventory", "item": None})
    ]
    assert env.fake.queued == ["eq_inventory"]


def test_invitem_then_invmon_added_raises_inventory_added(env: Env) -> None:
    env.fill()
    env.fake.feed(["{invitem}6001,,a new thing,3,6,0,-1,-1"])
    assert env.plugin.state.items[6001]["name"] == "a new thing"
    env.invmon(4, 6001)
    assert [n for n, _ in env.fake.raised] == [EVENT_INVENTORY_ADDED, EVENT_PUT]


def test_invmon_removed_bag_removes_its_type(env: Env) -> None:
    env.fill()
    env.invmon(3, 2002)
    assert env.fake.removed_types == ["eq_container_2002"]
    assert env.plugin.state.container_copy(2002) is None


def test_invmon_bad_data_matches_nothing(env: Env) -> None:
    env.fill()
    env.fake.feed(["{invmon}x,1,2,3", "{invmon}1,2,3"])
    assert env.fake.raised == []
    assert env.fake.queued == []


def test_invmon_callback_with_bad_data_logs_and_returns(env: Env) -> None:
    env.fill()
    env.fake.record = {"matches": {"action": "x", "serial": "1", "container": "2"}}
    env.plugin._trigger_invmon()
    assert env.fake.raised == []


def test_invmon_unknown_bag_put_queues_the_new_bag_and_inventory(env: Env) -> None:
    env.fill()
    env.invmon(6, 2001, container=777)
    assert "eq_container_777" in env.fake.types
    assert env.fake.queued == ["eq_container_777", "eq_inventory"]


def test_invmon_vault_refresh_only_in_a_bank(env: Env) -> None:
    env.fill()
    env.invmon(10, 9999)
    assert env.fake.queued == ["eq_inventory"]
    env.fake.queued.clear()
    env.fake.gmcp["room.info.details"] = "bank"
    env.invmon(10, 9999)
    assert env.fake.queued == ["eq_vault", "eq_inventory"]


# invitem


def test_invitem_adds_and_updates_with_cname_from_colorcoded(env: Env) -> None:
    fake = env.fake
    colored = {
        "{invitem}7001,K,a red thing,3,6,0,-1,-1": "{invitem}7001,K,@Ra red thing@w,3,6,0,-1,-1"
    }
    fake.feed(["{invitem}7001,K,a red thing,3,6,0,-1,-1"], colored=colored)
    item = env.plugin.state.items[7001]
    assert item["cname"] == "@Ra red thing@w"
    assert item["name"] == "a red thing"
    fake.feed(["{invitem}7001,K,a red thing,4,6,0,-1,-1"])
    assert env.plugin.state.items[7001]["level"] == 4
    fake.feed(["{invitem}garbage"])
    assert len(env.plugin.state.items) == 1


# disconnect


def test_disconnect_clears_state_group_and_bag_types(env: Env) -> None:
    env.fill()
    assert env.plugin.state.items
    env.disconnect()
    assert env.plugin.state.items == {}
    assert env.fake.removed_types == ["eq_container_2002"]
    env.fake.feed(["{eqdata}"])
    env.disconnect()
    assert "eq_data_line" not in env.fake.enabled()
    env.fake.feed([SWORD])
    env.fake.feed(["{/eqdata}"])
    assert env.plugin.state.items == {}


# APIs


def test_read_apis_return_copies_and_accept_text(env: Env) -> None:
    env.fill()
    plugin = env.plugin
    item = plugin._api_item_get("1001")
    assert item is not None
    item["name"] = "changed"
    assert plugin._api_item_get(1001)["name"] == "a test sword"
    assert plugin._api_item_get("nope") is None
    assert plugin._api_item_get(404) is None
    assert [i["serial"] for i in plugin._api_item_find_by_name("test sw")] == [1001]
    assert plugin._api_container_get("2002") == plugin._api_container_get(2002)
    assert plugin._api_container_get(2002)["items"] == [3001]
    assert plugin._api_container_get("none") is None


def test_eq_worn_get_serves_mobk(env: Env) -> None:
    """mobk calls eq.worn.get(24) and reads the serial; it never raises."""
    from aardwolf.mobk.libs import EQ_WORN_API

    assert f"{PLUGIN_ID}:eq.worn.get" == EQ_WORN_API
    env.fill()
    worn = env.plugin._api_eq_worn_get(24)
    assert worn is not None
    assert worn["serial"] == 1001
    assert env.plugin._api_eq_worn_get(25) is None
    assert env.plugin._api_eq_worn_get("wielded")["serial"] == 1001
    assert env.plugin._api_eq_worn_get("24")["serial"] == 1001
    assert env.plugin._api_eq_worn_get("nowhere") is None


def test_item_fetch_sends_the_right_command(env: Env) -> None:
    env.fill()
    plugin = env.plugin
    assert plugin._api_item_fetch(3001)
    assert plugin._api_item_fetch(4001)
    assert plugin._api_item_fetch(5001)
    assert plugin._api_item_fetch(1001)
    assert plugin._api_item_fetch("2001")
    assert env.sent == ["get 3001 2002", "keyring get 4001", "vault get 5001", "remove 1001"]
    assert plugin.state.items[3001]["origcontainer"] == "2002"
    assert plugin.state.items[2001]["origcontainer"] is None


def test_item_fetch_rejects_unknown_and_non_numeric(env: Env) -> None:
    env.fill()
    assert not env.plugin._api_item_fetch(404)
    assert not env.plugin._api_item_fetch("sword")
    assert not env.plugin._api_item_fetch(None)
    assert env.sent == []


def test_item_fetch_of_an_invitem_only_item_sends_nothing(env: Env) -> None:
    env.fake.feed(["{invitem}6001,,a new thing,3,6,0,-1,-1"])
    assert env.plugin._api_item_fetch(6001)
    assert env.sent == []


def test_item_put_without_a_container_uses_origcontainer(env: Env) -> None:
    env.fill()
    plugin = env.plugin
    assert plugin._api_item_put(2001) is None
    assert plugin._api_item_fetch(3001)
    env.invmon(5, 3001, container=2002)
    env.sent.clear()
    assert plugin._api_item_put(3001) == "2002"
    assert env.sent == ["put 3001 2002"]
    env.invmon(6, 3001, container=2002)
    assert plugin.state.items[3001]["origcontainer"] is None
    assert plugin._api_item_put(3001) is None


def test_item_put_fetches_from_another_container_first(env: Env) -> None:
    env.fill()
    assert env.plugin._api_item_put(3001, "Keyring") == "Keyring"
    assert env.sent == ["get 3001 2002", "keyring put 3001"]


def test_item_put_to_worn_uses_the_last_location_name(env: Env) -> None:
    env.fill()
    plugin = env.plugin
    assert plugin._api_item_fetch(1001)
    env.invmon(1, 1001, location=24)
    env.sent.clear()
    assert plugin._api_item_put(1001) == "Worn"
    assert env.sent == ["wear 1001 wielded"]


def test_item_put_to_worn_with_a_location(env: Env) -> None:
    env.fill()
    assert env.plugin._api_item_put(2001, "Worn", "hold") == "Worn"
    assert env.plugin._api_item_put(2001, "Worn", 4) == "Worn"
    assert env.plugin._api_item_put(2001, "Worn") == "Worn"
    assert env.sent == ["wear 2001 hold", "wear 2001 rear", "wear 2001"]


def test_item_put_to_inventory_sends_only_the_fetch(env: Env) -> None:
    env.fill()
    assert env.plugin._api_item_put(3001, "Inventory") == "Inventory"
    assert env.sent == ["get 3001 2002"]


def test_item_put_to_where_it_is_or_to_nothing_sends_nothing(env: Env) -> None:
    env.fill()
    assert env.plugin._api_item_put(2001, "Inventory") == "Inventory"
    assert env.plugin._api_item_put(2001, "nowhere") is None
    assert env.plugin._api_item_put(404, "Keyring") is None
    assert env.plugin._api_item_put("x", "Keyring") is None
    assert env.sent == []


def test_item_equip_and_lastworn(env: Env) -> None:
    env.fill()
    plugin = env.plugin
    assert plugin._api_item_equip(2001, "hold")
    assert plugin._api_item_equip(2001)
    assert not plugin._api_item_equip(404)
    assert plugin._api_item_fetch(1001)
    env.invmon(1, 1001, location=24)
    env.sent.clear()
    assert plugin._api_item_equip(1001, "lastworn")
    assert env.sent == ["wear 1001 wielded"]


def test_item_unequip(env: Env) -> None:
    env.fill()
    assert env.plugin._api_item_unequip(1001)
    assert env.sent == ["remove 1001"]
    assert not env.plugin._api_item_unequip(2001)
    assert not env.plugin._api_item_unequip("x")
    assert not env.plugin._api_item_unequip(404)
    assert env.sent == ["remove 1001"]


def test_identify_add_merges_and_saves_only_when_eqdb_exists(env: Env) -> None:
    env.fill()
    plugin = env.plugin
    assert plugin._api_item_identify_add(1001, {"material": "test", "serial": 5})
    item = plugin.state.items[1001]
    assert item["material"] == "test"
    assert item["serial"] == 1001
    assert item["hasbeenided"] is True
    assert env.fake.saved == []
    env.fake.existing.add("plugins.aardwolf.eqdb:item.save")
    assert plugin._api_item_identify_add("1001", {"score": 12})
    assert len(env.fake.saved) == 1
    assert env.fake.saved[0]["score"] == 12
    env.fake.saved[0]["name"] = "changed"
    assert plugin.state.items[1001]["name"] == "a test sword"
    assert not plugin._api_item_identify_add(404, {"score": 1})
    assert len(env.fake.saved) == 1


def test_identify_add_keeps_the_place_and_saves_the_container_detail(env: Env) -> None:
    env.fill()
    plugin = env.plugin
    env.fake.existing.add("plugins.aardwolf.eqdb:item.save")
    detail = {"capacity": 100, "heaviest": 20, "holding": 3, "itemsinside": 2, "totalweight": 30}
    assert plugin._api_item_identify_add(2001, {"container": detail})
    cached = plugin.state.items[2001]
    assert cached["container"] == "Inventory"
    assert cached["origcontainer"] is None
    assert cached["hasbeenided"] is True
    saved = env.fake.saved[0]
    assert saved["container"] == detail
    assert saved["serial"] == 2001
    assert "origcontainer" not in saved
    assert "hasbeenided" not in saved
    assert ItemStore._detail_rows("container", saved["container"]) == [detail]
    plain = plugin.state.items[1001]["container"]
    assert plugin._api_item_identify_add(1001, {"score": 1})
    assert "container" not in env.fake.saved[1]
    assert plugin.state.items[1001]["container"] == plain


# commands


def test_refresh_queues_the_types(env: Env) -> None:
    env.fill()
    result = env.plugin._command_refresh()
    assert result.message == ["Refreshing EQ"]
    assert env.fake.queued == ["eq_worn", "eq_inventory", "eq_keyring", "eq_container_2002"]


def test_icache(env: Env) -> None:
    env.fill()
    env.fake.args = {"item": "1001"}
    lines = env.plugin._command_icache().message
    assert lines[0] == "Item 1001"
    assert "name: a test sword" in lines
    assert lines[1:] == sorted(lines[1:])
    env.fake.args = {"item": "404"}
    assert env.plugin._command_icache().message == ["That item is not in the cache"]
    env.fake.args = {"item": "sword"}
    assert env.plugin._command_icache().message == ["sword is not a serial number"]


def test_get_with_a_known_serial_fetches(env: Env) -> None:
    env.fill()
    env.fake.args = {"item": "3001", "otherargs": []}
    result = env.plugin._command_get()
    assert result.message == []
    assert env.sent == ["get 3001 2002"]


def test_get_with_unknown_words_sends_them_quoted(env: Env) -> None:
    env.fill()
    env.fake.args = {"item": "two words", "otherargs": ["bag"]}
    env.plugin._command_get()
    assert env.sent == ["get 'two words' bag"]
    env.sent.clear()
    env.fake.args = {"item": "9999", "otherargs": []}
    env.plugin._command_get()
    assert env.sent == ["get 9999"]


def test_put_with_a_known_item_and_bag(env: Env) -> None:
    env.fill()
    env.fake.args = {"item": "2001", "otherargs": ["2002"]}
    assert env.plugin._command_put().message == []
    assert env.sent == ["put 2001 2002"]


def test_put_without_a_destination_goes_back_or_says_why(env: Env) -> None:
    env.fill()
    env.fake.args = {"item": "2001", "otherargs": []}
    assert "no container" in env.plugin._command_put().message[0]
    assert env.sent == []
    assert env.plugin._api_item_fetch(3001)
    env.invmon(5, 3001, container=2002)
    env.sent.clear()
    env.fake.args = {"item": "3001", "otherargs": []}
    env.plugin._command_put()
    assert env.sent == ["put 3001 2002"]


def test_put_fallback_sends_the_item_once(env: Env) -> None:
    env.fill()
    env.fake.args = {"item": "backpack", "otherargs": ["big bag"]}
    env.plugin._command_put()
    assert env.sent == ["put backpack 'big bag'"]
    env.sent.clear()
    env.fake.args = {"item": "2001", "otherargs": ["unknownbag"]}
    env.plugin._command_put()
    assert env.sent == ["put 2001 unknownbag"]


def test_state_is_not_shared_between_events_payloads(env: Env) -> None:
    env.fill()
    env.invmon(2, 2001, location=5)
    before = copy.deepcopy(env.plugin.state.items[2001])
    env.fake.raised[0][1]["item"]["level"] = 99
    assert env.plugin.state.items[2001] == before


# the invmon tags


def test_after_load_asks_option_102_for_the_invmon_tags(env: Env) -> None:
    """Nothing is tracked without the invmon tags, so the plugin turns them on."""
    assert env.fake.a102 == [("INVMONTAGS", True)]


def test_uninitialize_takes_the_invmon_request_back_once(env: Env) -> None:
    env.plugin._phook_uninitialize()
    env.plugin._phook_uninitialize()
    assert env.fake.a102 == [("INVMONTAGS", True), ("INVMONTAGS", False)]


def test_eq_depends_on_a102() -> None:
    from aardwolf import eq

    assert "plugins.aardwolf.a102" in eq.PLUGIN_DEPENDENCIES


def test_invmon_and_invitem_lines_are_kept_from_the_client(env: Env) -> None:
    """The tags are for the plugin: they are parsed and hidden, and other lines are shown."""
    fake = env.fake
    assert fake.triggers["eq_invmon"]["omit"] is True
    assert fake.triggers["eq_invitem"]["omit"] is True
    env.fill()
    fake.shown.clear()
    fake.hidden.clear()
    fake.feed(["{invmon}2,2001,-1,24", "{invitem}6001,,a new thing,3,6,0,-1,-1", "a later line"])
    assert fake.hidden == ["{invmon}2,2001,-1,24", "{invitem}6001,,a new thing,3,6,0,-1,-1"]
    assert fake.shown == ["a later line"]
    assert env.plugin.state.items[6001]["name"] == "a new thing"


# the eq and inv commands


def run_inv(env: Env, container: str = "Inventory", **flags: bool) -> list[str]:
    """Run the inv command with the arguments it would get and return its lines."""
    env.fake.args = {
        "container": container,
        "noflags": False,
        "score": False,
        "serial": False,
        "nogroup": False,
        **flags,
    }
    result = env.plugin._command_inv()
    assert result.success is True
    return [str(line) for line in result.message]


def test_eq_lists_worn_items_with_each_flag(env: Env) -> None:
    env.fill()
    for flags in ({}, {"noflags": True}, {"score": True}, {"serial": True}):
        env.fake.args = {"noflags": False, "score": False, "serial": False, **flags}
        result = env.plugin._command_eq()
        assert result.success is True
        lines = [str(line) for line in result.message]
        assert any("wielded" in line and "a test sword" in line for line in lines)
        assert any("back" in line and "a test cloak" in line for line in lines)
    assert any("1001" in line for line in lines)


def test_inv_shows_inventory_with_keyring_and_vault_counts(env: Env) -> None:
    env.fill()
    text = "\n".join(run_inv(env))
    assert "a test potion" in text
    assert "a test bag" in text
    assert "** Item(s) on Keyring **" in text
    assert "@Y1@w of @Y50@w items stored in your vault" in text


def test_inv_bag_keyring_and_worn(env: Env) -> None:
    env.fill()
    assert "a test gem" in "\n".join(run_inv(env, "2002"))
    keyring = run_inv(env, "keyring")
    assert keyring[0] == "Items in Keyring:"
    assert "a test key" in "\n".join(keyring)
    assert run_inv(env, "Worn")[0] == "You are using:"


def test_inv_vault_before_and_after_a_read(env: Env) -> None:
    assert "#bp.aardwolf.eq.refresh" in "\n".join(run_inv(env, "Vault"))
    env.fake.feed([NO_VAULT])
    lines = run_inv(env, "vault")
    assert "You have nothing in Vault" in lines
    assert not any("stored in your vault" in line for line in lines)


def test_inv_vault_with_items_shows_counts(env: Env) -> None:
    env.fill()
    text = "\n".join(run_inv(env, "Vault"))
    assert "a test ring" in text
    assert "stored in your vault" in text


def test_inv_unknown_container(env: Env) -> None:
    env.fill()
    assert run_inv(env, "9999") == ["container 9999 does not exist"]
    assert run_inv(env, "nothing") == ["container nothing does not exist"]


def test_inv_empty_bag(env: Env) -> None:
    env.fake.feed(["{invdata}", BAG, "{/invdata}"])
    env.fake.feed(["{invdata 2002}", "{/invdata}"])
    assert "You have nothing in 2002" in run_inv(env, "2002")


def test_inv_grouping_and_nogroup(env: Env) -> None:
    twin = "2003,,a test potion,5,8,0,-1,-1"
    env.fake.feed(["{invdata}", POTION, twin, "{/invdata}"])
    grouped = run_inv(env)
    assert len([line for line in grouped if "a test potion" in line]) == 1
    assert any(line.startswith("(  2) ") for line in grouped)
    ungrouped = run_inv(env, nogroup=True)
    assert len([line for line in ungrouped if "a test potion" in line]) == 2


# bags seen in any block (#146)

WORN_BAG = "5001,,a test worn bag,1,11,0,24,-1"
VAULT_BAG = "5002,,a test vault bag,1,11,0,-1,-1"


def test_a_worn_bag_gets_a_container_and_is_read(env: Env) -> None:
    env.fake.feed(["{eqdata}", WORN_BAG, "{/eqdata}"])
    assert "eq_container_5001" in env.fake.types
    assert "eq_container_5001" in env.fake.queued
    env.fake.args = {"container": "5001"}
    assert "does not exist" not in " ".join(env.plugin._command_inv().message)


def test_a_vault_bag_gets_a_container_and_is_read(env: Env) -> None:
    env.fake.feed(["{vault}", VAULT_BAG, "{/vault}"])
    assert "eq_container_5002" in env.fake.types
    assert "eq_container_5002" in env.fake.queued
    env.fake.args = {"container": "5002"}
    assert "does not exist" not in " ".join(env.plugin._command_inv().message)


# death (#147)


def test_death_forgets_what_is_carried_keeps_the_vault_and_reads_again(env: Env) -> None:
    env.fill()
    env.fake.feed(["{vault}", VAULT_BAG, "{/vault}"])
    env.fake.queued.clear()
    env.fake.feed(["You die."])
    state = env.plugin.state
    assert state.serials("Inventory") == []
    assert state.serials("Worn") == []
    assert state.serials("Vault") == [5002]
    assert state.vault_read is True
    assert env.fake.removed_types == ["eq_container_2002"]
    assert env.fake.queued == ["eq_worn", "eq_inventory", "eq_keyring", "eq_container_5002"]
    assert "You die." in env.fake.shown


def test_death_in_a_bank_reads_the_vault_too(env: Env) -> None:
    env.fill()
    env.fake.gmcp["room.info.details"] = "bank"
    env.fake.feed(["You die."])
    assert env.fake.queued == ["eq_worn", "eq_inventory", "eq_keyring", "eq_vault"]


def test_death_in_the_middle_of_a_block_drops_it(env: Env) -> None:
    env.fill()
    env.fake.feed(["{eqdata}", "You die."])
    assert "eq_data_line" not in env.fake.enabled()
    env.fake.feed([SWORD, "{/eqdata}"])
    assert env.plugin.state.serials("Worn") == []


# refreshing one container (#148)


def test_container_refresh_queues_one_read(env: Env) -> None:
    env.fill()
    assert env.plugin._api_container_refresh("inventory") is True
    assert env.plugin._api_container_refresh(2002) is True
    assert env.plugin._api_container_refresh("2002") is True
    assert env.plugin._api_container_refresh("Worn") is True
    assert env.fake.queued == ["eq_inventory", "eq_container_2002", "eq_container_2002", "eq_worn"]


def test_container_refresh_refuses_what_it_cannot_read(env: Env) -> None:
    env.fill()
    assert env.plugin._api_container_refresh("nosuch") is False
    assert env.plugin._api_container_refresh(9999) is False
    assert env.plugin._api_container_refresh("Vault") is False
    assert env.fake.queued == []
    env.fake.gmcp["room.info.details"] = "bank"
    assert env.plugin._api_container_refresh("Vault") is True
    assert env.fake.queued == ["eq_vault"]


# commands without an item (#149)


def test_item_is_optional_for_icache_get_and_put(env: Env) -> None:
    import argparse

    for command in (env.plugin._command_icache, env.plugin._command_get, env.plugin._command_put):
        parser = argparse.ArgumentParser(exit_on_error=False)
        for argument in command.command_data.arguments:
            parser.add_argument(*argument["args"], **argument["kwargs"])
        parsed = parser.parse_args([])
        assert parsed.item == ""


def test_bare_get_and_put_are_sent_without_a_trailing_space(env: Env) -> None:
    env.fake.args = {"item": "", "otherargs": []}
    env.plugin._command_get()
    env.plugin._command_put()
    assert env.sent == ["get", "put"]


def test_bare_icache_shows_the_cache_size(env: Env) -> None:
    env.fill()
    env.fake.args = {"item": ""}
    count = len(env.plugin.state.items)
    assert env.plugin._command_icache().message == [
        f"{count} items in the cache; give a serial to show one"
    ]


# the portal command and APIs (#311)

PORTAL_CANYON = "6001,,a swirling portal to the canyon,50,20,0,-1,-1"
PORTAL_CANDLE = "6002,,a candlelit portal,60,20,0,-1,-1"
PORTAL_BAGGED = "6003,,a portal in a bag,70,20,0,-1,-1"
ALIAS_API = "plugins.client.aliases:alias.add"
ENTER = "enter"
PORTAL_SLOT = WEARLOCS.index("portal")


def stock_portals(env: Env) -> None:
    """Fill the state, then add two portals to the inventory and one to the bag."""
    env.fill()
    env.fake.feed(["{invdata}", POTION, BAG, PORTAL_CANYON, PORTAL_CANDLE, "{/invdata}"])
    env.fake.feed(["{invdata 2002}", GEM, PORTAL_BAGGED, "{/invdata}"])
    env.fake.raised.clear()
    env.sent.clear()


def run_portal(env: Env, *words: str) -> "CommandResult":
    """Run the portal command with the given words."""
    env.fake.args = {"keywords": list(words)}
    result: CommandResult = env.plugin._command_portal()
    return result


def pending(env: Env) -> dict[str, Any] | None:
    """Return the portal that waits for a new room."""
    taken: dict[str, Any] | None = env.plugin._portal_taken
    return taken


def taken_of(env: Env) -> dict[str, Any]:
    """Return the portal that waits for a new room; there must be one."""
    taken = pending(env)
    assert taken is not None
    return taken


def arrive(env: Env, num: int) -> None:
    """The GMCP room event for a room."""
    env.fake.record = {"data": {"num": num}}
    env.plugin._eventcb_room_info()


def wear(env: Env, serial: int, slot: int) -> None:
    """eq sees an item worn at a slot."""
    env.invmon(2, serial, location=slot)


def test_portal_apis_use_and_restore(env: Env) -> None:
    stock_portals(env)
    result = env.plugin._api_portal_use(6003)
    assert result["error"] is None
    assert result["taken"]["serial"] == 6003
    assert result["taken"]["container"] == "2002"
    assert env.sent == ["get 6003 2002", "wear 6003", ENTER]
    # eq has not seen the portal move, so the portal is assumed held and sent back
    assert env.plugin._api_portal_restore(result["taken"]) is False
    assert env.sent == ["get 6003 2002", "wear 6003", ENTER, "remove 6003", "put 6003 2002"]


def test_portal_restore_unseen_swap_wears_the_noted_items_back(env: Env) -> None:
    stock_portals(env)
    result = env.plugin._api_portal_use(6003)
    taken = dict(result["taken"])
    taken["previous"] = {"portal": None, "hold": 6001, "second": 6002, "shield": None}
    env.sent.clear()
    assert env.plugin._api_portal_restore(taken) is False
    assert env.sent == ["remove 6003", "put 6003 2002", "wear 6001 hold", "wear 6002 second"]


def test_portal_restore_unseen_swap_from_the_inventory_only_removes(env: Env) -> None:
    stock_portals(env)
    result = env.plugin._api_portal_use(6001)
    env.sent.clear()
    assert env.plugin._api_portal_restore(result["taken"]) is False
    assert env.sent == ["remove 6001"]


def test_portal_restore_api_puts_the_portal_back_after_it_was_worn(env: Env) -> None:
    stock_portals(env)
    result = env.plugin._api_portal_use(6001)
    wear(env, 6001, PORTAL_SLOT)
    env.sent.clear()
    assert env.plugin._api_portal_restore(result["taken"]) is True
    assert env.sent == ["remove 6001"]


def test_portal_use_sends_enter_through_the_given_callable(env: Env) -> None:
    stock_portals(env)
    sent: list[list[str]] = []
    result = env.plugin._api_portal_use("6001", sent.append)
    assert result["error"] is None
    assert sent == [[ENTER]]
    assert ENTER not in env.sent


def test_portal_use_with_an_unknown_or_bad_serial(env: Env) -> None:
    stock_portals(env)
    assert env.plugin._api_portal_use(999)["error"] == "eq does not know item 999"
    assert env.plugin._api_portal_use("x")["error"] == "x is not a serial number"
    assert env.sent == []


def test_portal_by_name_wears_enters_and_restores_on_a_new_room(env: Env) -> None:
    stock_portals(env)
    env.fake.gmcp["room.info.num"] = 100
    result = run_portal(env, "canyon")
    assert result.success
    assert "6001" in result.message[0]
    assert env.sent[-1] == ENTER
    assert pending(env) is not None
    assert len(env.fake.tasks) == 1
    env.fake.tasks[0].close()
    wear(env, 6001, PORTAL_SLOT)
    env.sent.clear()
    arrive(env, 101)
    assert pending(env) is None
    assert env.sent == ["remove 6001"]


def test_portal_with_the_same_room_does_not_restore(env: Env) -> None:
    stock_portals(env)
    env.fake.gmcp["room.info.num"] = 100
    run_portal(env, "canyon")
    env.fake.tasks[0].close()
    env.sent.clear()
    arrive(env, 100)
    assert pending(env) is not None
    assert env.sent == []


def test_portal_room_event_without_a_pending_portal_does_nothing(env: Env) -> None:
    stock_portals(env)
    arrive(env, 5)
    env.fake.record = {"data": None}
    env.plugin._eventcb_room_info()
    assert env.sent == []


def test_portal_timeout_restores_when_no_room_arrives(
    env: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    import asyncio

    stock_portals(env)
    env.fake.gmcp["room.info.num"] = 100
    run_portal(env, "canyon")
    wear(env, 6001, PORTAL_SLOT)
    env.sent.clear()

    async def no_wait(_seconds: float) -> None:
        return None

    monkeypatch.setattr(asyncio, "sleep", no_wait)
    asyncio.run(env.fake.tasks[0])
    assert pending(env) is None
    assert env.sent == ["remove 6001"]


def test_portal_timeout_of_an_older_command_does_nothing(
    env: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    import asyncio

    stock_portals(env)
    env.fake.gmcp["room.info.num"] = 100
    run_portal(env, "canyon")
    env.plugin._portal_forget()
    env.sent.clear()

    async def no_wait(_seconds: float) -> None:
        return None

    monkeypatch.setattr(asyncio, "sleep", no_wait)
    asyncio.run(env.fake.tasks[0])
    assert env.sent == []


def test_portal_by_serial(env: Env) -> None:
    stock_portals(env)
    result = run_portal(env, "6002")
    assert result.success
    assert taken_of(env)["serial"] == 6002
    env.fake.tasks[0].close()


def test_portal_by_serial_of_an_unknown_or_other_item(env: Env) -> None:
    stock_portals(env)
    assert not run_portal(env, "999").success
    result = run_portal(env, "2001")
    assert not result.success
    assert "not a portal" in result.message[0]
    assert env.sent == []


def test_portal_by_serial_in_the_vault_is_not_carried(env: Env) -> None:
    stock_portals(env)
    env.plugin.state.upsert(
        {"serial": 7000, "name": "a vault portal", "itype": 20, "level": 1, "container": "Vault"}
    )
    result = run_portal(env, "7000")
    assert not result.success
    assert "not carried" in result.message[0]


def test_portal_with_no_match(env: Env) -> None:
    stock_portals(env)
    result = run_portal(env, "nosuch")
    assert not result.success
    assert "nosuch" in result.message[0]
    assert env.sent == []
    assert pending(env) is None


def test_portal_with_several_matches_lists_them(env: Env) -> None:
    stock_portals(env)
    result = run_portal(env, "portal")
    assert not result.success
    assert result.message[0] == "3 portals match; use one of these serials:"
    assert any("#bp.aardwolf.eq.portal 6001" in line for line in result.message)
    assert env.sent == []


def test_portal_already_worn_only_enters(env: Env) -> None:
    stock_portals(env)
    wear(env, 6001, PORTAL_SLOT)
    env.sent.clear()
    result = run_portal(env, "canyon")
    assert result.success
    assert env.sent == [ENTER]
    assert pending(env) is None
    assert env.fake.tasks == []


def test_portal_held_with_a_second_weapon_is_restored(env: Env) -> None:
    stock_portals(env)
    env.fake.gmcp["room.info.num"] = 100
    wear(env, 2001, WEARLOCS.index("second"))
    env.sent.clear()
    run_portal(env, "candlelit")
    env.fake.tasks[0].close()
    assert taken_of(env)["previous"]["second"] == 2001
    # the held portal took the hand: the second weapon came off
    wear(env, 6002, WEARLOCS.index("hold"))
    env.invmon(1, 2001, location=WEARLOCS.index("second"))
    env.sent.clear()
    arrive(env, 101)
    assert env.sent == ["remove 6002", "wear 2001 second"]


def test_a_second_portal_command_restores_the_first(env: Env) -> None:
    stock_portals(env)
    env.fake.gmcp["room.info.num"] = 100
    run_portal(env, "canyon")
    wear(env, 6001, PORTAL_SLOT)
    env.sent.clear()
    run_portal(env, "candlelit")
    assert taken_of(env)["serial"] == 6002
    assert env.sent[-1] == ENTER
    assert len(env.fake.tasks) == 2
    for task in env.fake.tasks:
        task.close()


def test_disconnect_forgets_the_taken_portal(env: Env) -> None:
    stock_portals(env)
    run_portal(env, "canyon")
    env.fake.tasks[0].close()
    env.sent.clear()
    env.disconnect()
    assert pending(env) is None
    assert env.sent == []


def test_portal_command_needs_keywords() -> None:
    from aardwolf.eq.plugin._eq import EqPlugin

    names = [a["args"][0] for a in EqPlugin._command_portal.command_data.arguments]
    assert names == ["keywords"]
    assert EqPlugin._command_portal.command_data.arguments[0]["kwargs"]["nargs"] == "+"


# the port alias


def test_alias_is_not_added_without_the_aliases_plugin(env: Env) -> None:
    env.plugin._add_port_alias()
    assert env.fake.aliases == {}


def test_alias_is_added_when_aliases_is_loaded(env: Env) -> None:
    env.fake.existing.add(ALIAS_API)
    env.plugin._add_port_alias()
    assert env.fake.aliases == {
        "port": {"expansion": "#bp.aardwolf.eq.portal", "group": "aardwolf_eq"}
    }
    env.plugin._add_port_alias()
    assert len(env.fake.aliases) == 1


def test_alias_is_added_from_the_late_events(env: Env) -> None:
    env.fake.existing.add(ALIAS_API)
    env.plugin._eventcb_add_port_alias()
    assert "port" in env.fake.aliases


def test_a_users_port_alias_is_kept_and_not_removed(env: Env) -> None:
    env.fake.existing.add(ALIAS_API)
    env.fake.aliases["port"] = {"expansion": "recall", "group": ""}
    env.plugin._add_port_alias()
    assert env.fake.aliases["port"]["expansion"] == "recall"
    env.plugin.is_reloading_f = False
    env.plugin._phook_uninitialize()
    assert env.fake.aliases["port"]["expansion"] == "recall"


def test_unload_removes_our_alias_and_reload_keeps_it(env: Env) -> None:
    env.fake.existing.add(ALIAS_API)
    env.plugin._add_port_alias()
    env.plugin.is_reloading_f = True
    env.plugin._phook_uninitialize()
    assert "port" in env.fake.aliases
    env.plugin._invmon_on = True
    env.plugin.is_reloading_f = False
    env.plugin._phook_uninitialize()
    assert env.fake.aliases == {}


def test_uninitialize_forgets_a_waiting_portal_without_restoring(env: Env) -> None:
    stock_portals(env)
    run_portal(env, "canyon")
    env.fake.tasks[0].close()
    env.sent.clear()
    env.plugin.is_reloading_f = False
    env.plugin._phook_uninitialize()
    assert pending(env) is None
    assert env.sent == []


# portal events and the carried portals API (#318)

EVENT_CARRIED = f"ev_{PLUGIN_ID}_portals_carried_changed"
EVENT_PORTAL_USED = f"ev_{PLUGIN_ID}_portal_used"
PORTAL_BOUNCED = "Magic walls bounce you back."
CANYON = {"serial": 6001, "name": "a swirling portal to the canyon", "level": 50}
CANDLE = {"serial": 6002, "name": "a candlelit portal", "level": 60}
BAGGED = {"serial": 6003, "name": "a portal in a bag", "level": 70}


def carried_events(env: Env) -> list[list[dict[str, Any]]]:
    """Return the portal lists of the carried-changed events raised so far."""
    return [args["portals"] for name, args in env.fake.raised if name == EVENT_CARRIED]


def used_events(env: Env) -> list[dict[str, Any]]:
    """Return the payloads of the portal-used events raised so far."""
    return [args for name, args in env.fake.raised if name == EVENT_PORTAL_USED]


def test_carried_event_and_events_are_declared(env: Env) -> None:
    assert EVENT_CARRIED in env.fake.events_added
    assert EVENT_PORTAL_USED in env.fake.events_added


def test_portal_list_carried_api_leaves_out_vault_and_keyring(env: Env) -> None:
    stock_portals(env)
    env.fake.feed(["{vault}", "7001,,a vault portal,5,20,0,-1,-1", "{/vault}"])
    env.fake.feed(["{keyring}", "7002,,a keyring portal,5,20,0,-1,-1", "{/keyring}"])
    assert env.plugin._api_portal_list_carried() == [CANYON, CANDLE, BAGGED]


def test_a_refresh_raises_the_carried_event_once(env: Env) -> None:
    env.fill()
    block = ["{invdata}", POTION, BAG, PORTAL_CANYON, "{/invdata}"]
    env.fake.feed(block)
    assert carried_events(env) == [[CANYON]]
    assert_raised_described(env.fake.raised, EVENTS)
    env.fake.feed(block)
    assert carried_events(env) == [[CANYON]]


def test_the_carried_event_payload_is_a_copy(env: Env) -> None:
    stock_portals(env)
    env.plugin._carried_portals = []
    env.plugin._check_carried_portals()
    carried_events(env)[0][0]["name"] = "changed"
    assert env.plugin._carried_portals[0]["name"] == CANYON["name"]


def test_a_bag_read_raises_the_carried_event(env: Env) -> None:
    env.fill()
    env.fake.feed(["{invdata 2002}", GEM, PORTAL_BAGGED, "{/invdata}"])
    assert carried_events(env) == [[BAGGED]]


def test_dropping_a_portal_raises_the_carried_event(env: Env) -> None:
    stock_portals(env)
    env.invmon(3, 6001)
    assert carried_events(env) == [[CANDLE, BAGGED]]


def test_picking_up_a_portal_raises_the_carried_event(env: Env) -> None:
    stock_portals(env)
    env.invmon(3, 6001)
    env.fake.raised.clear()
    env.fake.feed(["{invitem}" + PORTAL_CANYON])
    assert carried_events(env) == []
    env.invmon(4, 6001)
    assert carried_events(env) == [[CANYON, CANDLE, BAGGED]]


def test_vault_and_keyring_moves_raise_the_carried_event(env: Env) -> None:
    stock_portals(env)
    env.invmon(9, 6001)
    assert carried_events(env) == [[CANDLE, BAGGED]]
    env.invmon(10, 6001)
    assert carried_events(env)[-1] == [CANYON, CANDLE, BAGGED]
    env.invmon(11, 6002)
    assert carried_events(env)[-1] == [CANYON, BAGGED]
    env.invmon(12, 6002)
    assert carried_events(env)[-1] == [CANYON, CANDLE, BAGGED]
    assert len(carried_events(env)) == 4


def test_a_move_between_carried_places_raises_no_carried_event(env: Env) -> None:
    stock_portals(env)
    env.invmon(6, 6001, container=2002)
    env.invmon(5, 6001, container=2002)
    wear(env, 6001, PORTAL_SLOT)
    assert carried_events(env) == []


def test_disconnect_and_death_give_an_empty_list_once(env: Env) -> None:
    stock_portals(env)
    env.fake.feed(["You die."])
    assert carried_events(env) == [[]]
    env.fake.feed(["You die."])
    assert carried_events(env) == [[]]
    env.fake.feed(["{invdata}", POTION, BAG, PORTAL_CANYON, "{/invdata}"])
    assert carried_events(env) == [[], [CANYON]]
    env.disconnect()
    env.disconnect()
    assert carried_events(env) == [[], [CANYON], []]


def test_an_identify_raises_only_when_a_portal_detail_changed(env: Env) -> None:
    stock_portals(env)
    assert env.plugin._api_item_identify_add(6001, {"name": "a renamed portal"})
    assert carried_events(env) == [[{**CANYON, "name": "a renamed portal"}, CANDLE, BAGGED]]
    env.fake.raised.clear()
    assert env.plugin._api_item_identify_add(6001, {"worth": 5})
    assert carried_events(env) == []


def test_no_vault_does_not_raise_when_nothing_changed(env: Env) -> None:
    stock_portals(env)
    env.fake.feed([NO_VAULT])
    assert carried_events(env) == []


# the portal used event


def test_a_portal_used_by_the_api_reports_the_room_it_led_to(env: Env) -> None:
    stock_portals(env)
    env.fake.gmcp["room.info.num"] = 100
    assert env.plugin._api_portal_use(6001)["error"] is None
    arrive(env, 100)
    assert used_events(env) == []
    arrive(env, 205)
    assert used_events(env) == [
        {"serial": 6001, "name": CANYON["name"], "fromuid": "100", "touid": "205"}
    ]
    assert_raised_described(env.fake.raised, EVENTS)
    arrive(env, 206)
    assert len(used_events(env)) == 1


def test_a_portal_used_by_the_command_raises_the_event_and_still_restores(env: Env) -> None:
    stock_portals(env)
    env.fake.gmcp["room.info.num"] = 100
    run_portal(env, "canyon")
    env.fake.tasks[0].close()
    wear(env, 6001, PORTAL_SLOT)
    env.sent.clear()
    arrive(env, 101)
    assert env.sent == ["remove 6001"]
    assert used_events(env) == [
        {"serial": 6001, "name": CANYON["name"], "fromuid": "100", "touid": "101"}
    ]


def test_an_already_worn_portal_still_reports_the_room(env: Env) -> None:
    stock_portals(env)
    wear(env, 6001, PORTAL_SLOT)
    env.fake.gmcp["room.info.num"] = 100
    env.plugin._api_portal_use(6001)
    arrive(env, 7)
    assert [u["touid"] for u in used_events(env)] == ["7"]


def test_a_portal_noted_too_long_ago_raises_nothing(env: Env) -> None:
    stock_portals(env)
    env.fake.gmcp["room.info.num"] = 100
    env.plugin._api_portal_use(6001)
    assert env.plugin._portal_used is not None
    env.plugin._portal_used["at"] -= 60
    arrive(env, 7)
    assert used_events(env) == []
    assert env.plugin._portal_used is None


def test_a_refused_portal_notes_nothing(env: Env) -> None:
    stock_portals(env)
    env.fake.gmcp["room.info.num"] = 100
    assert env.plugin._api_portal_use(999)["error"]
    assert env.plugin._api_portal_use("x")["error"]
    assert env.plugin._portal_used is None


def test_a_bounced_portal_is_not_reported_with_the_next_room(env: Env) -> None:
    """After the refusal line the next room is a walk, not where the portal leads."""
    stock_portals(env)
    env.fake.gmcp["room.info.num"] = 100
    env.plugin._api_portal_use(6001)
    env.sent.clear()
    env.fake.feed([PORTAL_BOUNCED])
    assert PORTAL_BOUNCED in env.fake.shown
    arrive(env, 101)
    assert used_events(env) == []
    # the caller of the API keeps the handle, so eq moves nothing
    assert env.sent == []


def test_a_portal_used_again_after_a_bounce_is_reported(env: Env) -> None:
    stock_portals(env)
    env.fake.gmcp["room.info.num"] = 100
    env.plugin._api_portal_use(6001)
    env.fake.feed([PORTAL_BOUNCED])
    env.plugin._api_portal_use(6001)
    arrive(env, 205)
    assert [u["touid"] for u in used_events(env)] == ["205"]


def test_a_bounced_portal_command_restores_at_once_and_only_once(env: Env) -> None:
    """The gear goes back on the refusal line; the next room and the timeout add nothing."""
    stock_portals(env)
    env.fake.gmcp["room.info.num"] = 100
    run_portal(env, "canyon")
    env.fake.tasks[0].close()
    wear(env, 6001, PORTAL_SLOT)
    env.sent.clear()
    env.fake.feed([PORTAL_BOUNCED])
    assert env.sent == ["remove 6001"]
    assert pending(env) is None
    arrive(env, 101)
    assert env.sent == ["remove 6001"]
    assert used_events(env) == []


def test_a_bounce_without_a_portal_in_use_sends_nothing(env: Env) -> None:
    stock_portals(env)
    env.sent.clear()
    env.fake.feed([PORTAL_BOUNCED])
    assert env.sent == []


def test_no_gmcp_room_notes_nothing(env: Env) -> None:
    stock_portals(env)
    assert env.plugin._api_portal_use(6001)["error"] is None
    assert env.plugin._portal_used is None
    arrive(env, 7)
    assert used_events(env) == []


def test_disconnect_and_uninitialize_clear_the_portal_used_note(env: Env) -> None:
    stock_portals(env)
    env.fake.gmcp["room.info.num"] = 100
    env.plugin._api_portal_use(6001)
    env.disconnect()
    assert env.plugin._portal_used is None
    env.plugin._api_portal_use(6001)
    env.plugin.is_reloading_f = False
    env.plugin._phook_uninitialize()
    assert env.plugin._portal_used is None


def test_a_second_portal_use_replaces_the_first(env: Env) -> None:
    stock_portals(env)
    env.fake.gmcp["room.info.num"] = 100
    env.plugin._api_portal_use(6001)
    env.fake.gmcp["room.info.num"] = 200
    env.plugin._api_portal_use(6002)
    arrive(env, 300)
    assert used_events(env) == [
        {"serial": 6002, "name": CANDLE["name"], "fromuid": "200", "touid": "300"}
    ]
