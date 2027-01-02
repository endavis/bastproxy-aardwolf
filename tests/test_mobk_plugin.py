"""Tests for the Aardwolf mobk plugin, with a stubbed API that drives its triggers."""

import logging
import re
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any, cast
from unittest.mock import MagicMock

import pytest
from event_keys import assert_raised_described
from statdb_support import make_db

import aardwolf
from aardwolf._libs.aardu import actual_level
from aardwolf.mobk.libs import ALL_LINES_ID, DAMAGE_COLUMNS, EQ_WORN_API, TRIGGERS
from aardwolf.mobk.libs import EVENTS as SUFFIX_EVENTS

if TYPE_CHECKING:
    from aardwolf.mobk.plugin._mobk import MobkPlugin

PLUGIN_ID = "plugins.aardwolf.mobk"
EVENT_KILL = f"ev_{PLUGIN_ID}_kill"
EVENTS = {f"ev_{PLUGIN_ID}_{suffix}": info for suffix, info in SUFFIX_EVENTS.items()}
GMCP: dict[str, Any] = {
    "char.status.level": 50,
    "char.base.remorts": 1,
    "char.base.tier": 0,
    "char.base.redos": 0,
    "room.info.num": 4321,
}
XP = "You receive 100 experience points."
SAC = "Mocktar gives you 5 gold coins for the corpse of A rat."
GOLD = "You get 1,234 gold coins from the corpse of A rat."
HIT = "[2] Your slash hits A rat! [30]"


class FakeApi:
    """A stand-in for the bastproxy API that records the calls and drives the triggers."""

    def __init__(self) -> None:
        self.gmcp: dict[str, Any] = dict(GMCP)
        self.events_added: dict[str, dict[str, Any]] = {}
        self.raised: list[tuple[str, dict[str, Any]]] = []
        self.triggers: dict[str, str] = {}
        self.argtypes: dict[str, dict[str, Callable[[str], Any]]] = {}
        self.trigger_cbs: dict[str, list[Callable[..., Any]]] = {ALL_LINES_ID: []}
        self.add_ok = True
        self.record: dict[str, Any] = {}
        self.eq_items: dict[int, Any] | None = None
        self.eq_calls: list[int] = []
        self.tables: list[tuple[str, list[dict[str, str]], list[dict[str, str]]]] = []
        self.table: dict[str, Callable[..., Any]] = {
            "plugins.core.events:event.add": self._event_add,
            "plugins.core.events:event.raise": self._event_raise,
            "plugins.core.events:event.current.record.get": lambda: self.record,
            "plugins.core.triggers:trigger.add": self._trigger_add,
            "plugins.core.triggers:trigger.register": self._trigger_register,
            "plugins.core.triggers:trigger.unregister": self._trigger_unregister,
            "plugins.core.colors:colorcode.strip": lambda text: re.sub(r"@[a-zA-Z]", "", text),
            "plugins.core.utils:table.format": self._table_format,
            "libs.net.protocols:gmcp.value.get": self.gmcp.get,
            "libs.api:api.exists": lambda name: name == EQ_WORN_API and self.eq_items is not None,
            EQ_WORN_API: self._eq_worn,
        }

    def __call__(self, name: str) -> Callable[..., Any]:
        """Return the fake for an API name; an unknown name is a KeyError."""
        return self.table[name]

    def _table_format(
        self, title: str, data: Iterable[dict[str, str]], columns: list[dict[str, str]]
    ) -> list[str]:
        """Record a table.format call and return its title as the lines."""
        self.tables.append((title, list(data), columns))
        return [title]

    def _eq_worn(self, slot: int) -> object:
        self.eq_calls.append(slot)
        assert self.eq_items is not None
        return self.eq_items.get(slot)

    def _event_add(self, name: str, created_by: str, **kwargs: object) -> None:
        self.events_added[name] = kwargs

    def _event_raise(self, name: str, event_args: dict[str, Any] | None = None) -> None:
        self.raised.append((name, event_args or {}))

    def _trigger_add(self, name: str, regex: str, **kwargs: object) -> SimpleNamespace:
        self.triggers[name] = regex
        self.argtypes[name] = cast("dict[str, Callable[[str], Any]]", kwargs.get("argtypes") or {})
        self.trigger_cbs.setdefault(name, [])
        return SimpleNamespace(success=self.add_ok, trigger=SimpleNamespace(trigger_id=name))

    def _trigger_register(self, trigger_id: str, func: Callable[..., Any]) -> bool:
        assert trigger_id in self.trigger_cbs, f"unknown trigger {trigger_id}"
        self.trigger_cbs[trigger_id].append(func)
        return True

    def _trigger_unregister(self, trigger_id: str, func: Callable[..., Any]) -> bool:
        self.trigger_cbs[trigger_id].remove(func)
        return True

    def feed(self, *lines: str, prompt: bool = False) -> None:
        """Run each line through the triggers, then the every-line callbacks."""
        for line in lines:
            for name, regex in list(self.triggers.items()):
                match = re.match(regex, line)
                if not match:
                    continue
                groups = match.groupdict()
                for arg, argtype in self.argtypes[name].items():
                    groups[arg] = argtype(groups[arg])
                self.record = {"matches": groups, "line": SimpleNamespace(noansi=line)}
                for func in list(self.trigger_cbs[name]):
                    func()
            line_obj = SimpleNamespace(noansi=line, is_prompt=prompt)
            self.record = {"matches": {}, "line": line_obj}
            for func in list(self.trigger_cbs[ALL_LINES_ID]):
                func()

    def kills(self) -> list[dict[str, Any]]:
        """The payloads of the raised kills."""
        assert all(name == EVENT_KILL for name, _ in self.raised)
        return [payload for _, payload in self.raised]


class Env:
    """The plugin under test with its fake API and clock."""

    def __init__(self, plugin: "MobkPlugin", fake: FakeApi) -> None:
        self.plugin = plugin
        self.fake = fake
        self.clock = {"now": 1000.0}

    def gmcp_enemy(self, enemy: str) -> None:
        """A GMCP char.status message with an enemy."""
        self.fake.gmcp["char.status.enemy"] = enemy
        self.plugin._eventcb_char_status()

    def kill(self) -> None:
        """An ordinary kill: damage, xp, gold and the sacrifice."""
        self.fake.feed(HIT, XP, GOLD, SAC)


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Env]:
    """Build a MobkPlugin with a fake API and load it."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from aardwolf.mobk.plugin import _mobk

    clock = {"now": 1000.0}
    monkeypatch.setattr(_mobk.MobkPlugin, "_now", staticmethod(lambda: clock["now"]))
    fake = FakeApi()
    plugin = _mobk.MobkPlugin.__new__(_mobk.MobkPlugin)
    plugin.plugin_id = PLUGIN_ID
    plugin.api = MagicMock(side_effect=fake)
    plugin._phook_init_plugin()
    plugin._phook_initialize()
    result = Env(plugin, fake)
    result.clock = clock
    yield result
    assert_raised_described(fake.raised, EVENTS)


def test_plugin_is_discovered(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The loader's discovery finds the plugin, with its dependencies, without errors."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from bastproxy.libs.plugins.imputils import find_packages_and_plugins

    result = find_packages_and_plugins(Path(aardwolf.__file__).resolve().parent, "aardwolf.")
    assert not result.errors
    assert "aardwolf.mobk" in {p["plugin_id"] for p in result.plugins}
    from aardwolf import mobk

    for dependency in (
        "plugins.aardwolf.connect",
        "plugins.core.triggers",
        "plugins.core.events",
        "plugins.core.colors",
        "plugins.core.utils",
    ):
        assert dependency in mobk.PLUGIN_DEPENDENCIES


def test_after_load(env: Env) -> None:
    """after_load adds the event with every key described, and every trigger with a callback."""
    fake = env.fake
    assert list(fake.events_added) == [EVENT_KILL]
    assert set(fake.events_added[EVENT_KILL]["arg_descriptions"]) == set(
        EVENTS[EVENT_KILL]["arg_descriptions"]
    )
    assert set(fake.triggers) == {spec.name for spec in TRIGGERS}
    assert all(fake.trigger_cbs[name] for name in fake.triggers)
    assert len(fake.trigger_cbs["mobk_slit"]) == 1


def test_failed_trigger_add_registers_nothing(env: Env, caplog: pytest.LogCaptureFixture) -> None:
    """A failed trigger.add logs an error and registers no callback."""
    fake = env.fake
    fake.add_ok = False
    fake.trigger_cbs.clear()
    fake.triggers.clear()
    with caplog.at_level(logging.ERROR):
        env.plugin._phook_initialize()
    assert all(not cbs for cbs in fake.trigger_cbs.values())
    assert "could not add the mobk_xp trigger" in caplog.text


def test_ordinary_kill(env: Env) -> None:
    """A kill raises once, with the xp, gold, name, room, level and times."""
    fake = env.fake
    env.gmcp_enemy("@RA rat@w")
    fake.feed(HIT, "[1] Your slash misses A rat. [0]", HIT)
    env.clock["now"] = 1010.0
    fake.feed(XP, GOLD, SAC)
    assert len(fake.kills()) == 1
    kill = fake.kills()[0]
    assert kill["name"] == "A rat"
    assert (kill["xp"], kill["gold"], kill["totalxp"]) == (100, 1234, 100)
    assert kill["room_id"] == 4321
    assert kill["level"] == actual_level(50, 1, 0, 0)
    assert kill["starttime"] == 1000.0
    assert kill["finishtime"] == 1010.0
    assert kill["time"] == 1010.0
    assert kill["damage"]["slash"] == {
        "hits": 4,
        "misses": 1,
        "damage": 60,
        "crits": 0,
        "critdamage": 0,
    }


def test_summed_experience(env: Env) -> None:
    """123+45 is 168, not the last term and not dropped (old bug)."""
    env.fake.feed(
        "You receive 123+45 experience points.",
        GOLD,
        SAC,
    )
    assert env.fake.kills()[0]["xp"] == 168


def test_bonus_experience(env: Env) -> None:
    """Rare, bonus and blessing experience go to their own keys and add up."""
    fake = env.fake
    fake.feed(
        XP,
        "You receive 50 'rare kill' experience bonus.",
        "You receive 20 bonus experience points from your daily blessing.",
        "You receive 30 bonus experience points from the double event.",
        GOLD,
        SAC,
    )
    kill = fake.kills()[0]
    assert (kill["rarexp"], kill["blessingxp"], kill["bonusxp"]) == (50, 20, 30)
    assert kill["totalxp"] == 200


def test_blessing_line_is_not_a_bonus(env: Env) -> None:
    """The blessing line sets blessingxp only."""
    env.fake.feed(XP, "You receive 20 bonus experience points from your daily blessing.", GOLD, SAC)
    kill = env.fake.kills()[0]
    assert kill["blessingxp"] == 20
    assert kill["bonusxp"] == 0


def test_no_experience(env: Env) -> None:
    """A don't receive line sets noexp, and a pointless kill has xp 0 and still raises."""
    env.fake.feed("You don't receive 100 experience points.", GOLD, SAC)
    assert env.fake.kills()[0]["noexp"] == 1
    env.fake.feed("That was a pointless no experience kill!", GOLD, SAC)
    kill = env.fake.kills()[1]
    assert kill["xp"] == 0
    assert kill["noexp"] == 0


@pytest.mark.parametrize(
    ("line", "key"),
    [
        ("Deep magic stirs within your weapon. It seems to have a life of its own.", "vorpal"),
        ("You assassinate A rat with cold efficiency.", "assassinate"),
        ("Your death blow CLEAVES A rat in two!", "deathblow"),
    ],
)
def test_special_kill_flags(env: Env, line: str, key: str) -> None:
    """A vorpal, assassination or death blow sets its flag, and the sacrifice raises it."""
    env.fake.feed(line, XP, GOLD, SAC)
    kill = env.fake.kills()[0]
    assert kill[key] == 1
    assert kill["name"] == "A rat"


@pytest.mark.parametrize(
    ("line", "key"),
    [
        ("You sneak behind A rat and slit its throat.", "slit"),
        ("You have disintegrated A rat!", "disintegrate"),
        ("You look at A rat very strangely.", "banishment"),
    ],
)
def test_finishers_raise_at_once(env: Env, line: str, key: str) -> None:
    """A slit, disintegration or banishment raises at once, with its flag and name."""
    env.fake.feed(XP, line)
    assert len(env.fake.kills()) == 1
    assert env.fake.kills()[0][key] == 1
    assert env.fake.kills()[0]["name"] == "A rat"
    env.fake.feed(SAC)
    assert len(env.fake.kills()) == 1


def test_raised_once_per_kill(env: Env) -> None:
    """A second sacrifice, and a sacrifice with no xp line, raise nothing."""
    env.kill()
    env.fake.feed(SAC)
    assert len(env.fake.kills()) == 1
    env.fake.feed(HIT, SAC)
    assert len(env.fake.kills()) == 1


def test_consume(env: Env) -> None:
    """Consuming the corpse raises like a sacrifice."""
    env.fake.feed(HIT, XP, "You bury your fangs deep into the corpse of A rat, drinking thirstily.")
    assert len(env.fake.kills()) == 1


def test_flee_and_retreat(env: Env) -> None:
    """Fleeing or retreating clears the name and damage, so a later sacrifice raises nothing."""
    for line in ("You flee from combat!", "You retreat from the combat!"):
        env.fake.feed(HIT, line, SAC)
        assert env.plugin.kill["name"] == ""
        assert env.plugin.kill["damage"] == {}
    assert env.fake.kills() == []


def test_switch_targets(env: Env) -> None:
    """Switching sets the new name and resets the damage."""
    env.fake.feed(HIT, "You switch targets and direct your attacks at A bat!.")
    assert env.plugin.kill["name"] == "A bat"
    assert env.plugin.kill["damage"] == {}
    assert env.plugin.kill["starttime"] is None


def test_damage_cache(env: Env) -> None:
    """Damage to another enemy is cached, and becomes the damage after a switch."""
    plugin = env.plugin
    env.fake.feed("You switch targets and direct your attacks at A rat!.", HIT)
    env.fake.feed("[1] Your slash hits A bat! [10]")
    assert plugin.mobdamcache == {
        "A bat": {"slash": {"hits": 1, "misses": 0, "damage": 10, "crits": 0, "critdamage": 0}}
    }
    assert plugin.kill["damage"]["slash"]["damage"] == 30
    env.fake.feed("You switch targets and direct your attacks at A bat!.")
    env.fake.feed("[1] Your slash hits A bat! [5]")
    assert plugin.mobdamcache == {}
    assert plugin.kill["damage"]["slash"] == {
        "hits": 2,
        "misses": 0,
        "damage": 15,
        "crits": 0,
        "critdamage": 0,
    }


def test_damage_sets_the_name(env: Env) -> None:
    """A damage line with no name set takes the enemy from the line."""
    env.fake.feed("Your slash misses A rat. [0]")
    assert env.plugin.kill["name"] == "A rat"
    assert env.plugin.kill["damage"]["slash"]["misses"] == 1


def test_backstab(env: Env) -> None:
    """An in-combat backstab marks the damage."""
    env.fake.feed(
        "You spin around A rat, catching it off guard, and execute a vicious double backstab."
    )
    assert env.plugin.kill["damage"]["backstab"]["incombat"] is True
    env.fake.feed(
        "You spin around A rat, catching it off guard, and execute a vicious double backstab."
    )
    assert env.plugin.kill["damage"]["backstab"]["hits"] == 0


def test_gold(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    """Split gold sets gold, bad gold keeps the old value, and corpse gold sets the name."""
    plugin = env.plugin
    env.fake.feed("Bob splits 100 gold coins. Your share is 50 gold.")
    assert plugin.kill["gold"] == 50
    assert plugin.kill["name"] == ""
    from aardwolf.mobk.plugin import _mobk

    log = MagicMock()
    monkeypatch.setattr(_mobk, "log_to", log)
    env.fake.feed("You get many gold coins from the corpse of A rat.")
    assert plugin.kill["gold"] == 50
    assert all(call.args[:2] == ([PLUGIN_ID], logging.DEBUG) for call in log.call_args_list)
    assert any("invalid gold" in call.args[2] for call in log.call_args_list)
    assert plugin.kill["name"] == "A rat"
    env.fake.feed("You get 7 gold coins from the corpse of A bat.")
    assert plugin.kill["gold"] == 7
    assert plugin.kill["name"] == "A rat"


def test_corpse_get_changes_nothing(env: Env) -> None:
    """Taking an item from a corpse is only logged."""
    env.fake.feed("You get a sword from the corpse of A rat.")
    assert env.plugin.kill["name"] == ""
    assert env.fake.kills() == []


@pytest.mark.parametrize(
    "line",
    [
        "You killed a Triv bonus mob!! Triv point added.",
        "You killed a Trivia Point bonus mob!! Trivia point added.",
    ],
)
def test_trivia(env: Env, line: str) -> None:
    """Either trivia line sets tp."""
    env.fake.feed(line, XP, GOLD, SAC)
    assert env.fake.kills()[0]["tp"] == 1


def test_gmcp_enemy(env: Env) -> None:
    """GMCP sets the name when none is set, ignores an empty enemy, never overrides."""
    env.gmcp_enemy("")
    assert env.plugin.kill["name"] == ""
    env.gmcp_enemy("@RA rat@w")
    assert env.plugin.kill["name"] == "A rat"
    env.gmcp_enemy("@RA bat@w")
    assert env.plugin.kill["name"] == "A rat"


def test_no_eq_plugin(env: Env) -> None:
    """With no eq API, the weapons are empty and the API is never called."""
    env.kill()
    kill = env.fake.kills()[0]
    assert (kill["wielded_weapon"], kill["second_weapon"]) == ("", "")
    assert env.fake.eq_calls == []


def test_eq_plugin(env: Env) -> None:
    """With an eq API, the serials of slots 24 and 25 are used, and a missing item is empty."""
    env.fake.eq_items = {24: SimpleNamespace(serial="111"), 25: {"serial": 222}}
    env.kill()
    env.fake.eq_items = {24: SimpleNamespace(serial="333")}
    env.kill()
    first, second = env.fake.kills()
    assert (first["wielded_weapon"], first["second_weapon"]) == ("111", "222")
    assert (second["wielded_weapon"], second["second_weapon"]) == ("333", "")
    assert env.fake.eq_calls == [24, 25, 24, 25]


def test_missing_room(env: Env) -> None:
    """With no GMCP room, the room is -1."""
    del env.fake.gmcp["room.info.num"]
    env.kill()
    assert env.fake.kills()[0]["room_id"] == -1


def test_room_zero(env: Env) -> None:
    """Room 0 is a room, not a missing one."""
    env.fake.gmcp["room.info.num"] = 0
    env.kill()
    assert env.fake.kills()[0]["room_id"] == 0


def test_payload_is_a_copy(env: Env) -> None:
    """Changing the payload leaves the next kill alone, and no old keys are in it."""
    env.kill()
    payload = env.fake.kills()[0]
    payload["damage"]["slash"]["hits"] = -1
    payload["xp"] = -1
    env.kill()
    assert env.fake.kills()[1]["xp"] == 100
    assert env.fake.kills()[1]["damage"]["slash"]["hits"] == 2
    assert not {"raised", "instatext", "instaback"} & set(payload)


def test_unknown_name(env: Env) -> None:
    """A kill with no name raised by a finisher says Unknown."""
    env.plugin._pending = True
    env.plugin._raise_kill()
    assert env.fake.kills()[0]["name"] == "Unknown"


def test_payload_is_saved_by_statdb(env: Env, tmp_path: Path) -> None:
    """The mobk_kill payload feeds statdb's save_mobkill."""
    from aardwolf.statdb.libs import StatStore

    env.kill()
    database = make_db(tmp_path / "db")
    try:
        store = StatStore(database)
        store.save_mobkill(env.fake.kills()[0])
        row = database.select("SELECT * FROM mobkills")[0]
        assert row["name"] == "A rat"
        assert row["xp"] == 100
        assert row["gold"] == 1234
        assert row["room_id"] == 4321
        assert row["totalxp"] == 100
    finally:
        database.close()


def test_raised_keys_are_all_described(env: Env) -> None:
    """A kill raises only keys its event describes in arg_descriptions (#43)."""
    env.kill()
    assert len(env.fake.kills()) == 1
    assert_raised_described(env.fake.raised, EVENTS)


def test_last_without_a_kill(env: Env) -> None:
    """The last command says so when no kill was raised."""
    result = env.plugin._command_last()
    assert result.success
    assert result.message == ["No kill since the plugin loaded"]
    assert env.fake.tables == []


def test_last_shows_the_kill(env: Env) -> None:
    """The last command shows the fields of the last raised kill."""
    fake = env.fake
    env.gmcp_enemy("@RA rat@w")
    fake.feed(HIT, "[1] Your slash misses A rat. [0]", HIT)
    env.clock["now"] = 1010.0
    fake.feed(
        XP,
        "You receive 7 bonus experience points.",
        GOLD,
        "You assassinate A rat with cold efficiency.",
        SAC,
    )
    result = env.plugin._command_last()
    assert result.success
    text = "\n".join(result.message)
    assert "Mob: A rat" in text
    assert "Room: 4321" in text
    assert "total 107" in text
    assert "Special kills: assassinate" in text
    assert "Gold: 1234" in text
    assert "Fight time: 10.0s" in text
    assert fake.tables == [
        (
            "Damage",
            [{"damtype": "slash", "hits": "4", "misses": "1", "damage": "60"}],
            DAMAGE_COLUMNS,
        )
    ]
    assert result.message[-1] == "Damage"


def test_last_without_damage_still_makes_one_table_call(env: Env) -> None:
    """A last kill with no damage still prints the damage table, with no rows."""
    env.fake.feed(XP, GOLD, SAC)
    assert env.plugin.last_kill is not None
    env.plugin.last_kill["damage"] = {}
    result = env.plugin._command_last()
    assert result.success
    assert env.fake.tables == [("Damage", [], DAMAGE_COLUMNS)]


def test_last_is_a_copy_kept_after_reset(env: Env) -> None:
    """The kept kill is not the live one, so the next kill does not change it."""
    env.kill()
    env.plugin.kill["name"] = "Other"
    assert env.plugin.last_kill is not None
    assert env.plugin.last_kill["name"] == "A rat"


CRIT = "*Your stab ERADICATES a lazy pupil. [40]"
NORMAL = "Your stab mars a lazy pupil. [26]"


@pytest.mark.parametrize(
    "crit",
    [
        CRIT,
        "*[2] Your stab ERADICATES a lazy pupil. [40]",
        "[2] *Your stab ERADICATES a lazy pupil. [40]",
    ],
)
def test_critical_hit_is_added_to_the_damage(env: Env, crit: str) -> None:
    """A critical hit (leading star) is matched and added, with the normal hit, by type."""
    env.fake.feed(NORMAL, crit)
    stab = env.plugin.kill["damage"]["stab"]
    assert stab["damage"] == 66
    assert stab["hits"] == 1 + (1 if crit == CRIT else 2)
    assert env.plugin.kill["name"] == "a lazy pupil"


def test_kill_with_only_a_critical_hit_has_damage(env: Env) -> None:
    """A kill whose only hit was a critical one is raised with a damage table and a start time."""
    fake = env.fake
    fake.feed(CRIT, XP, "Mocktar gives you 5 gold coins for the corpse of a lazy pupil.")
    kill = fake.kills()[0]
    assert kill["damage"] == {
        "stab": {"hits": 1, "misses": 0, "damage": 40, "crits": 1, "critdamage": 40}
    }
    assert kill["starttime"]


PROMPT = "<100/100hp 100/100mn 100/100mv>"
XP2 = "You receive 200 experience points."
XP3 = "You receive 300 experience points."


def gold_line(name: str, amount: int) -> str:
    """The line of the gold taken from a corpse."""
    return f"You get {amount} gold coins from the corpse of {name}."


def sac_line(name: str) -> str:
    """The line of an autosacrifice."""
    return f"Mocktar gives you 5 gold coins for the corpse of {name}."


def test_kill_with_autosac_raises_once_with_the_gold(env: Env) -> None:
    """An autosac before the prompt raises the kill with its gold; the prompt adds nothing."""
    env.fake.feed(HIT, XP, GOLD, SAC)
    assert len(env.fake.kills()) == 1
    assert env.fake.kills()[0]["gold"] == 1234
    assert env.fake.trigger_cbs[ALL_LINES_ID] == []
    env.fake.feed(PROMPT, prompt=True)
    assert len(env.fake.kills()) == 1


def test_kill_without_a_sac_raises_at_the_prompt(env: Env) -> None:
    """With no sacrifice, the kill is raised at the prompt, not before."""
    env.fake.feed(HIT, XP, GOLD)
    assert env.fake.kills() == []
    env.fake.feed("A line that is not a prompt")
    assert env.fake.kills() == []
    env.fake.feed(PROMPT, prompt=True)
    assert len(env.fake.kills()) == 1
    kill = env.fake.kills()[0]
    assert (kill["name"], kill["xp"], kill["gold"]) == ("A rat", 100, 1234)
    assert env.fake.trigger_cbs[ALL_LINES_ID] == []
    assert env.plugin._pending is False


def test_two_kills_before_one_prompt_with_gold(env: Env) -> None:
    """Each mob gets its own event, name, gold and xp."""
    env.fake.feed(
        HIT,
        XP,
        gold_line("A rat", 10),
        "You get 20 gold coins from the corpse of A bat.",
        "[1] Your slash hits A bat! [5]",
        XP2,
        gold_line("A bat", 20),
    )
    assert len(env.fake.kills()) == 1
    env.fake.feed(PROMPT, prompt=True)
    first, second = env.fake.kills()
    assert (first["name"], first["xp"]) == ("A rat", 100)
    assert (second["name"], second["xp"]) == ("A bat", 200)
    assert second["gold"] == 20


def test_two_kills_before_one_prompt_without_gold(env: Env) -> None:
    """With no gold line, the damage names each kill and the xp is not mixed."""
    env.fake.feed(
        HIT,
        XP,
        "You receive 7 bonus experience points.",
        XP2,
    )
    env.fake.feed(PROMPT, prompt=True)
    first, second = env.fake.kills()
    assert (first["xp"], first["bonusxp"]) == (100, 7)
    assert (second["xp"], second["bonusxp"]) == (200, 0)
    assert first["name"] == "A rat"


def test_three_kills_before_one_prompt(env: Env) -> None:
    """Three kills give three events in order, each with its own xp and gold."""
    env.fake.feed(
        "[1] Your slash hits A rat! [5]",
        XP,
        gold_line("A rat", 1),
        "[1] Your slash hits A bat! [5]",
        XP2,
        gold_line("A bat", 2),
        "[1] Your slash hits A cat! [5]",
        XP3,
        gold_line("A cat", 3),
    )
    assert len(env.fake.kills()) == 2
    env.fake.feed(PROMPT, prompt=True)
    kills = env.fake.kills()
    assert [k["name"] for k in kills] == ["A rat", "A bat", "A cat"]
    assert [k["xp"] for k in kills] == [100, 200, 300]
    assert [k["gold"] for k in kills] == [1, 2, 3]


def test_sac_after_the_prompt_raises_nothing(env: Env) -> None:
    """A manual sac after the prompt adds nothing and keeps the next fight's data."""
    env.fake.feed(HIT, XP, GOLD)
    env.fake.feed(PROMPT, prompt=True)
    assert len(env.fake.kills()) == 1
    env.fake.feed("[1] Your slash hits A bat! [5]")
    env.fake.feed(SAC)
    assert len(env.fake.kills()) == 1
    assert env.plugin.kill["name"] == "A bat"
    assert env.plugin.kill["damage"]["slash"]["damage"] == 5


def test_gmcp_enemy_does_not_name_a_pending_kill(env: Env) -> None:
    """With a kill pending the enemy is the next mob: it names the next kill only."""
    env.fake.feed(XP)
    env.gmcp_enemy("@RA bat@w")
    assert env.plugin.kill["name"] == ""
    env.fake.feed(PROMPT, prompt=True)
    assert env.fake.kills()[0]["name"] == "Unknown"
    env.gmcp_enemy("@RA bat@w")
    assert env.plugin.kill["name"] == "A bat"


def test_finisher_raises_the_pending_kill_first(env: Env) -> None:
    """A finisher for another mob raises the pending kill, then raises its own."""
    env.fake.feed(XP, gold_line("A rat", 5), "You have disintegrated A bat!")
    first, second = env.fake.kills()
    assert (first["name"], first["disintegrate"]) == ("A rat", 0)
    assert (second["name"], second["disintegrate"]) == ("A bat", 1)


@pytest.mark.parametrize(
    ("line", "key"),
    [
        ("You assassinate A bat with cold efficiency.", "assassinate"),
        ("Your death blow CLEAVES A bat in two!", "deathblow"),
    ],
)
def test_flagged_finisher_for_another_mob_raises_the_pending_kill(
    env: Env, line: str, key: str
) -> None:
    """An assassination or death blow of another mob does not land on the pending kill."""
    env.fake.feed(XP, gold_line("A rat", 5), line, XP2)
    env.fake.feed(PROMPT, prompt=True)
    first, second = env.fake.kills()
    assert (first["name"], first[key], first["xp"]) == ("A rat", 0, 100)
    assert (second["name"], second[key], second["xp"]) == ("A bat", 1, 200)


def test_prompt_with_nothing_pending_raises_nothing(env: Env) -> None:
    """A prompt with no pending kill raises nothing and drops the every-line callback."""
    env.fake.feed(XP)
    assert len(env.fake.trigger_cbs[ALL_LINES_ID]) == 1
    env.plugin._pending = False
    env.fake.feed(PROMPT, prompt=True)
    assert env.fake.kills() == []
    assert env.fake.trigger_cbs[ALL_LINES_ID] == []
    env.fake.feed(PROMPT, prompt=True)
    assert env.fake.kills() == []


def test_kill_counts_crits_and_crit_damage_per_type(env: Env) -> None:
    """A kill carries the crit count and crit damage of each damage type."""
    fake = env.fake
    fake.feed(
        "*[3] Your stab ERADICATES a lazy pupil. [90]",
        NORMAL,
        "[2] Your slash hits a lazy pupil. [30]",
        XP,
        "Mocktar gives you 5 gold coins for the corpse of a lazy pupil.",
    )
    damage = fake.kills()[0]["damage"]
    assert damage["stab"]["crits"] == 3
    assert damage["stab"]["critdamage"] == 90
    assert damage["stab"]["damage"] == 116
    assert damage["slash"]["crits"] == 0
    assert damage["slash"]["critdamage"] == 0


GOBLIN_HIT = "[2] Your slash hits a goblin! [30]"
SPLIT = "Bob splits 9 gold coins. Your share is 7 gold."


def summary(kill: dict[str, Any]) -> tuple[str, int, int, list[str]]:
    """The name, gold, experience and damage types of a kill."""
    return kill["name"], kill["gold"], kill["xp"], sorted(kill["damage"])


def loot_after_the_prompt(env: Env) -> None:
    """A kill raised at the prompt, then its corpse looted by hand."""
    env.gmcp_enemy("A rat")
    env.fake.feed(HIT, XP)
    env.fake.feed(PROMPT, prompt=True)
    env.fake.feed(gold_line("A rat", 12))


def test_loot_after_the_prompt_does_not_name_the_next_kill(env: Env) -> None:
    """The next fight's enemy replaces the looted name, and the looted gold is dropped (#439)."""
    loot_after_the_prompt(env)
    env.gmcp_enemy("a goblin")
    env.fake.feed(GOBLIN_HIT, XP)
    env.fake.feed(PROMPT, prompt=True)
    assert summary(env.fake.kills()[1]) == ("a goblin", 0, 100, ["slash"])


@pytest.mark.parametrize(
    "opener",
    [
        GOBLIN_HIT,
        "You switch targets and direct your attacks at a goblin!.",
        "Deep magic stirs within your weapon. It seems to have a life of its own.",
    ],
)
def test_a_line_that_opens_a_fight_drops_older_loot(env: Env, opener: str) -> None:
    """A damage line, a switch or a vorpal opens the kill without the looted name and gold."""
    loot_after_the_prompt(env)
    env.fake.feed(opener, GOBLIN_HIT, XP)
    env.fake.feed(PROMPT, prompt=True)
    assert summary(env.fake.kills()[1]) == ("a goblin", 0, 100, ["slash"])


@pytest.mark.parametrize(
    "line",
    [
        "You sneak behind a goblin and slit its throat.",
        "You have disintegrated a goblin!",
        "You look at a goblin very strangely.",
        "You assassinate a goblin with cold efficiency.",
        "Your death blow CLEAVES a goblin in two!",
    ],
)
def test_a_finisher_drops_older_loot(env: Env, line: str) -> None:
    """Every finisher opens its own kill without the looted gold."""
    loot_after_the_prompt(env)
    env.fake.feed(line)
    env.fake.feed(XP)
    env.fake.feed(PROMPT, prompt=True)
    assert summary(env.fake.kills()[1])[:2] == ("a goblin", 0)


def test_a_backstab_drops_older_loot(env: Env) -> None:
    """An in-combat backstab opens the kill without the looted name and gold."""
    loot_after_the_prompt(env)
    env.fake.feed(
        "You spin around a goblin, catching it off guard, and execute a vicious double backstab."
    )
    assert (env.plugin.kill["name"], env.plugin.kill["gold"]) == ("", 0)


@pytest.mark.parametrize("line", [XP, "That was a pointless no experience kill!"])
def test_experience_with_no_fight_ignores_older_loot(env: Env, line: str) -> None:
    """A kill with no fight seen is Unknown, with no gold of an earlier loot."""
    loot_after_the_prompt(env)
    env.fake.feed(line)
    env.fake.feed(PROMPT, prompt=True)
    assert summary(env.fake.kills()[1])[:2] == ("Unknown", 0)


def test_split_line_with_no_fight_is_dropped(env: Env) -> None:
    """A split line between fights does not set the next kill's gold."""
    env.fake.feed("Bob splits 5 gold coins. Your share is 999999 gold.")
    env.gmcp_enemy("a goblin")
    env.fake.feed(GOBLIN_HIT, XP)
    env.fake.feed(PROMPT, prompt=True)
    assert summary(env.fake.kills()[0]) == ("a goblin", 0, 100, ["slash"])


def test_another_corpse_looted_during_a_fight_is_ignored(env: Env) -> None:
    """Gold and split of another mob's corpse, before the experience, do not count."""
    env.gmcp_enemy("a goblin")
    env.fake.feed(GOBLIN_HIT, gold_line("A rat", 12), SPLIT)
    assert (env.plugin.kill["name"], env.plugin.kill["gold"]) == ("a goblin", 0)
    env.fake.feed(XP)
    env.fake.feed(PROMPT, prompt=True)
    assert summary(env.fake.kills()[0]) == ("a goblin", 0, 100, ["slash"])


@pytest.mark.parametrize("corpse", ["a goblin", "A Goblin"])
def test_own_corpse_and_split_before_the_experience(env: Env, corpse: str) -> None:
    """The kill's own corpse gold, in any case, lets the split share count."""
    env.gmcp_enemy("a goblin")
    env.fake.feed(GOBLIN_HIT, gold_line(corpse, 12), SPLIT, XP)
    env.fake.feed(PROMPT, prompt=True)
    assert summary(env.fake.kills()[0]) == ("a goblin", 7, 100, ["slash"])


def test_split_during_a_fight_without_own_gold_is_ignored(env: Env) -> None:
    """Another player's split before the kill's own gold does not count."""
    env.fake.feed(GOBLIN_HIT, SPLIT, XP)
    env.fake.feed(PROMPT, prompt=True)
    assert env.fake.kills()[0]["gold"] == 0


def test_gold_of_a_pending_kill_counts(env: Env) -> None:
    """Between the experience and the prompt the share is kept, and any corpse name counts."""
    env.fake.feed(GOBLIN_HIT, XP, gold_line("A rat", 12), SPLIT)
    env.fake.feed(PROMPT, prompt=True)
    assert summary(env.fake.kills()[0]) == ("a goblin", 7, 100, ["slash"])


def test_split_after_an_autosacrifice_is_not_on_the_next_kill(env: Env) -> None:
    """A split line after the sacrifice raised the kill does not reach the next one."""
    env.fake.feed(HIT, XP, GOLD, SAC, SPLIT, GOBLIN_HIT, XP)
    env.fake.feed(PROMPT, prompt=True)
    assert [k["gold"] for k in env.fake.kills()] == [1234, 0]


def test_two_sacrificed_mobs_keep_their_own_gold(env: Env) -> None:
    """Each mob with experience, gold and sacrifice before one prompt has its own gold."""
    env.fake.feed(HIT, XP, gold_line("A rat", 10), sac_line("A rat"))
    env.fake.feed(GOBLIN_HIT, XP2, gold_line("a goblin", 20), sac_line("a goblin"))
    env.fake.feed(PROMPT, prompt=True)
    assert [(k["name"], k["gold"]) for k in env.fake.kills()] == [("A rat", 10), ("a goblin", 20)]


@pytest.mark.parametrize("line", ["You flee from combat!", "You retreat from the combat!"])
def test_gold_of_a_fled_fight_is_dropped(env: Env, line: str) -> None:
    """Gold accepted before a flee or retreat is not on the next fight's kill."""
    env.fake.feed(HIT, GOLD, line, GOBLIN_HIT, XP)
    env.fake.feed(PROMPT, prompt=True)
    assert summary(env.fake.kills()[0]) == ("a goblin", 0, 100, ["slash"])


def test_disconnect_during_a_fight(env: Env) -> None:
    """A disconnect drops the fight and the cached damage."""
    env.gmcp_enemy("A rat")
    env.fake.feed(HIT, "[1] Your stab hits A bat! [5]")
    assert env.plugin.mobdamcache
    env.plugin._eventcb_disconnect()
    assert env.plugin.mobdamcache == {}
    env.gmcp_enemy("a goblin")
    env.fake.feed(XP)
    env.fake.feed(PROMPT, prompt=True)
    assert summary(env.fake.kills()[0]) == ("a goblin", 0, 100, [])


def test_disconnect_drops_a_pending_kill(env: Env) -> None:
    """A pending kill is not raised after a disconnect, and the last kill is kept."""
    env.kill()
    env.fake.feed(GOBLIN_HIT, XP)
    env.plugin._eventcb_disconnect()
    assert env.fake.trigger_cbs[ALL_LINES_ID] == []
    env.fake.feed(PROMPT, prompt=True)
    assert len(env.fake.kills()) == 1
    assert env.plugin.last_kill is not None
    assert env.plugin.last_kill["name"] == "A rat"


def test_disconnect_handler_is_registered() -> None:
    """The disconnect handler is declared for the MUD disconnect event."""
    from aardwolf.mobk.libs import EVENT_DISCONNECT

    path = Path(aardwolf.__file__).resolve().parent / "mobk" / "plugin" / "_mobk.py"
    assert "RegisterToEvent(event_name=EVENT_DISCONNECT)" in path.read_text(encoding="utf-8")
    assert EVENT_DISCONNECT == "ev_libs.net.mud_muddisconnect"


STAB = "[1] Your stab hits a goblin! [5]"
VORPAL = "Deep magic stirs within your weapon. It seems to have a life of its own."
SWITCH_RAT = "You switch targets and direct your attacks at A rat!."


def prompt(env: Env) -> None:
    """A prompt line."""
    env.fake.feed(PROMPT, prompt=True)


def mob_leaves(env: Env, *between: str) -> None:
    """A fight with A rat, which leaves without a kill."""
    env.gmcp_enemy("A rat")
    env.fake.feed(HIT)
    env.gmcp_enemy("")
    prompt(env)
    env.fake.feed(*between)


@pytest.mark.parametrize("between", [(), (gold_line("A rat", 12),), ("You die.",)])
def test_a_mob_that_left_is_not_on_the_next_kill(env: Env, between: tuple[str, ...]) -> None:
    """The next mob is killed with its own name and damage, and no old gold (#493)."""
    mob_leaves(env, *between)
    env.gmcp_enemy("a goblin")
    env.fake.feed(STAB, XP)
    prompt(env)
    assert [summary(k) for k in env.fake.kills()] == [("a goblin", 0, 100, ["stab"])]
    assert env.plugin.mobdamcache == {}


@pytest.mark.parametrize("empty_first", [True, False])
def test_empty_enemy_around_the_experience_keeps_the_kill(env: Env, empty_first: bool) -> None:
    """The order of the empty enemy and the experience line does not matter for a kill."""
    env.gmcp_enemy("A rat")
    env.fake.feed(HIT, VORPAL)
    if empty_first:
        env.gmcp_enemy("")
        env.fake.feed(XP, gold_line("A rat", 5))
    else:
        env.fake.feed(XP, gold_line("A rat", 5))
        env.gmcp_enemy("")
    prompt(env)
    prompt(env)
    (kill,) = env.fake.kills()
    assert summary(kill) == ("A rat", 5, 100, ["slash"])
    assert (kill["vorpal"], kill["damage"]["slash"]["damage"]) == (1, 30)


@pytest.mark.parametrize("stab_first", [False, True])
def test_another_enemy_before_the_prompt_is_the_next_kill(env: Env, stab_first: bool) -> None:
    """The old fight ends at the prompt and the new mob keeps the damage seen before it."""
    env.gmcp_enemy("A rat")
    env.fake.feed(HIT)
    env.gmcp_enemy("")
    if stab_first:
        env.fake.feed(STAB)
        env.gmcp_enemy("a goblin")
    else:
        env.gmcp_enemy("a goblin")
        env.fake.feed(STAB)
    prompt(env)
    assert env.plugin.mobdamcache == {}
    env.fake.feed(XP)
    prompt(env)
    (kill,) = env.fake.kills()
    assert summary(kill) == ("a goblin", 0, 100, ["stab"])
    assert (kill["damage"]["stab"]["damage"], kill["starttime"]) == (5, 1000.0)


def test_damage_before_the_prompt_waits_for_the_enemy_name(env: Env) -> None:
    """Damage on the next mob counts when GMCP names it only after the prompt."""
    env.gmcp_enemy("A rat")
    env.fake.feed(HIT)
    env.gmcp_enemy("")
    env.fake.feed(STAB)
    prompt(env)
    env.gmcp_enemy("a goblin")
    env.fake.feed(XP)
    prompt(env)
    assert summary(env.fake.kills()[0]) == ("a goblin", 0, 100, ["stab"])
    assert env.plugin.mobdamcache == {}


def test_first_kill_keeps_its_data_with_another_enemy_before_the_prompt(env: Env) -> None:
    """An experience line after the next enemy still belongs to the first mob."""
    env.gmcp_enemy("A rat")
    env.fake.feed(HIT)
    env.gmcp_enemy("")
    env.gmcp_enemy("a goblin")
    env.fake.feed(STAB, XP)
    prompt(env)
    assert [summary(k) for k in env.fake.kills()] == [("A rat", 0, 100, ["slash"])]
    env.gmcp_enemy("a goblin")
    env.fake.feed(STAB, XP)
    prompt(env)
    assert env.fake.kills()[1]["damage"]["stab"]["damage"] == 10


@pytest.mark.parametrize("opener", ["gmcp", "damage", "switch"])
def test_the_same_mob_again_keeps_its_damage(env: Env, opener: str) -> None:
    """A mob of the same name, in any case, adds to the damage and keeps the start time."""
    mob_leaves(env)
    env.clock["now"] = 1050.0
    if opener == "gmcp":
        env.gmcp_enemy("a rat")
    elif opener == "switch":
        env.fake.feed(SWITCH_RAT)
    # the damage lines of a fight use the case of its GMCP name
    env.fake.feed(HIT.replace("A rat", "a rat") if opener == "gmcp" else HIT, XP)
    prompt(env)
    (kill,) = env.fake.kills()
    assert (kill["name"].casefold(), kill["damage"]["slash"]["damage"]) == ("a rat", 60)
    assert (kill["damage"]["slash"]["hits"], kill["starttime"]) == (4, 1000.0)


def test_the_same_mob_by_a_finisher_keeps_its_damage(env: Env) -> None:
    """A finisher on the mob that left carries its earlier damage."""
    mob_leaves(env)
    env.fake.feed("You have disintegrated A rat!")
    assert env.fake.kills()[0]["damage"]["slash"]["damage"] == 30


def test_another_mob_in_between_drops_the_damage_set_aside(env: Env) -> None:
    """After a fight with another mob, the same name starts clean."""
    mob_leaves(env)
    env.gmcp_enemy("a goblin")
    env.gmcp_enemy("")
    prompt(env)
    env.gmcp_enemy("A rat")
    env.fake.feed(HIT, XP)
    prompt(env)
    assert env.fake.kills()[0]["damage"]["slash"]["damage"] == 30


def test_the_same_enemy_again_before_the_prompt_goes_on(env: Env) -> None:
    """An empty enemy followed by the same enemy does not end the fight."""
    env.gmcp_enemy("A rat")
    env.fake.feed(HIT, VORPAL)
    env.gmcp_enemy("")
    env.gmcp_enemy("a rat")
    prompt(env)
    assert env.fake.trigger_cbs[ALL_LINES_ID] == []
    assert (env.plugin.kill["name"], env.plugin.kill["vorpal"]) == ("A rat", 1)


def test_empty_enemy_without_a_gmcp_name_keeps_the_fight(env: Env) -> None:
    """A fight GMCP never named stays open on an empty enemy."""
    env.fake.feed(HIT)
    env.gmcp_enemy("")
    prompt(env)
    assert env.plugin.kill["name"] == "A rat"
    assert env.plugin.kill["damage"]["slash"]["damage"] == 30


@pytest.mark.parametrize("line", ["You flee from combat!", "You retreat from the combat!", None])
def test_flee_retreat_and_disconnect_drop_what_was_set_aside(env: Env, line: str | None) -> None:
    """The same mob starts clean after a flee, a retreat or a disconnect."""
    mob_leaves(env)
    if line is None:
        env.plugin._eventcb_disconnect()
    else:
        env.fake.feed(line)
    env.gmcp_enemy("A rat")
    env.fake.feed(HIT, XP)
    prompt(env)
    assert env.fake.kills()[0]["damage"]["slash"]["damage"] == 30


@pytest.mark.parametrize("line", ["You flee from combat!", "You retreat from the combat!"])
def test_flee_after_an_empty_enemy_sets_nothing_aside(env: Env, line: str) -> None:
    """A flee before the prompt drops the fight, and the prompt stops the callback."""
    env.gmcp_enemy("A rat")
    env.fake.feed(HIT)
    env.gmcp_enemy("")
    env.fake.feed(line)
    prompt(env)
    assert env.fake.trigger_cbs[ALL_LINES_ID] == []
    env.fake.feed(HIT, XP)
    prompt(env)
    assert env.fake.kills()[0]["damage"]["slash"]["damage"] == 30


def test_empty_enemy_registers_the_prompt_callback_once(env: Env) -> None:
    """The every-line callback is registered once and removed at the prompt."""
    env.gmcp_enemy("A rat")
    env.gmcp_enemy("")
    env.gmcp_enemy("")
    assert len(env.fake.trigger_cbs[ALL_LINES_ID]) == 1
    env.fake.feed(HIT)
    assert len(env.fake.trigger_cbs[ALL_LINES_ID]) == 1
    prompt(env)
    assert env.fake.trigger_cbs[ALL_LINES_ID] == []


def test_flags_and_gold_of_an_ended_fight_are_dropped(env: Env) -> None:
    """The next kill of the same mob has no gold or flag of the fight that ended."""
    env.gmcp_enemy("A rat")
    env.fake.feed(HIT, VORPAL, gold_line("A rat", 9))
    env.gmcp_enemy("")
    prompt(env)
    env.gmcp_enemy("A rat")
    env.fake.feed(HIT, XP)
    prompt(env)
    (kill,) = env.fake.kills()
    assert (kill["gold"], kill["vorpal"]) == (0, 0)


@pytest.mark.parametrize("last", [gold_line("A rat", 7), sac_line("A rat")])
def test_a_corpse_gives_the_damage_set_aside_back(env: Env, last: str) -> None:
    """An experience line after the fight ended is named by the corpse, with the damage."""
    mob_leaves(env)
    env.fake.feed(XP, last)
    prompt(env)
    (kill,) = env.fake.kills()
    assert (kill["name"], list(kill["damage"])) == ("A rat", ["slash"])
    assert kill["damage"]["slash"]["damage"] == 30


def test_loot_between_fights_leaves_the_damage_set_aside(env: Env) -> None:
    """Loot with no kill open does not put the old damage on the next mob."""
    mob_leaves(env, gold_line("A rat", 12))
    assert env.plugin.kill["damage"] == {}
    env.fake.feed("[1] Your stab hits A bat! [5]", XP)
    prompt(env)
    (kill,) = env.fake.kills()
    assert summary(kill) == ("A bat", 0, 100, ["stab"])


def test_a_finisher_does_not_take_cached_damage(env: Env) -> None:
    """Damage cached for a mob of this name in an older fight is not on a finisher kill."""
    env.gmcp_enemy("A rat")
    env.fake.feed(HIT, "[1] Your stab hits A bat! [5]", XP)
    prompt(env)
    env.fake.feed("You have disintegrated A bat!")
    assert summary(env.fake.kills()[1]) == ("A bat", 0, 0, [])
