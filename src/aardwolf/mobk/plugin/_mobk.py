"""Aardwolf mobk plugin: follow the combat output and raise an event for each kill."""

import copy
import logging
import time
from collections.abc import Callable, Mapping
from typing import Any

from bastproxy.libs.logger import get_logger, log_to
from bastproxy.plugins._baseplugin import BasePlugin, RegisterPluginHook
from bastproxy.plugins.core.commands import AddCommand, AddParser, CommandResult
from bastproxy.plugins.core.events import RegisterToEvent

from aardwolf._libs import aardu
from aardwolf._libs.eventu import own_event, own_events

from ..libs import (
    ALL_LINES_ID,
    DAMAGE_COLUMNS,
    EQ_WORN_API,
    EVENT_DISCONNECT,
    EVENT_GMCP_STATUS,
    EVENTS,
    SECOND_SLOT,
    SUFFIX_KILL,
    TRIGGERS,
    WIELDED_SLOT,
    TriggerSpec,
    add_to_damage,
    damage_default,
    damage_table_data,
    new_kill,
    parse_gold,
    sum_xp,
    to_int,
    total_xp,
)

# the special-kill flags of a kill, shown by the last command when set
SPECIAL_FLAGS = (
    "tp",
    "vorpal",
    "assassinate",
    "deathblow",
    "slit",
    "disintegrate",
    "banishment",
)


class MobkPlugin(BasePlugin):
    """Collect the facts of a kill and raise it once: at the sacrifice, prompt or a finisher."""

    @RegisterPluginHook("__init__")
    def _phook_init_plugin(self) -> None:
        """Start with an empty kill."""
        self.kill: dict[str, Any] = new_kill()
        # True once an xp line was seen for the kill, so it is worth raising
        self._pending = False
        # True once a line or GMCP showed a fight for the kill
        self._fighting = False
        # True while the prompt callback is registered on every line
        self._waiting_prompt = False
        # True once GMCP named an enemy in the open fight
        self._enemy_seen = False
        # True when GMCP then reported no enemy: the fight ends at the prompt, unless xp came
        self._enemy_gone = False
        # the name, damage, immunities and starttime of a fight that ended without a kill
        self._left: dict[str, Any] | None = None
        # a copy of the last raised kill, kept in memory only
        self.last_kill: dict[str, Any] | None = None
        self.mobdamcache: dict[str, dict[str, Any]] = {}

    @RegisterPluginHook("after_load")
    def _phook_initialize(self) -> None:
        """Add the event and the triggers."""
        add_event = self.api("plugins.core.events:event.add")
        for event_name, info in own_events(self.plugin_id, EVENTS).items():
            add_event(
                event_name,
                self.plugin_id,
                description=info["description"],
                arg_descriptions=info["arg_descriptions"],
            )
        callbacks = self._trigger_callbacks()
        for spec in TRIGGERS:
            self._add_trigger(spec, callbacks.get(spec.name))

    def _trigger_callbacks(self) -> dict[str, Callable[[], None]]:
        """Return the callback of each trigger, by trigger name."""
        return {
            "mobk_xp": self._trigger_xp,
            "mobk_rarexp": self._trigger_rarexp,
            "mobk_blessxp": self._trigger_blessxp,
            "mobk_bonusxp": self._trigger_bonusxp,
            "mobk_xpptless": self._trigger_pointless,
            "mobk_switch": self._trigger_switch,
            "mobk_flee": self._trigger_none,
            "mobk_retreat": self._trigger_none,
            "mobk_gold": self._trigger_gold,
            "mobk_splitgold": self._trigger_gold,
            "mobk_corpseget": self._trigger_corpseget,
            "mobk_sac": self._trigger_corpse,
            "mobk_consume": self._trigger_corpse,
            "mobk_trivia": self._trigger_trivia,
            "mobk_trivia2": self._trigger_trivia,
            "mobk_vorpal": self._trigger_vorpal,
            "mobk_assassin": self._trigger_assassinate,
            "mobk_deathblow": self._trigger_deathblow,
            "mobk_slit": self._trigger_slit,
            "mobk_disintegrate": self._trigger_disintegrate,
            "mobk_banish": self._trigger_banish,
            "mobk_damage": self._trigger_damage,
            "mobk_damage2": self._trigger_damage,
            "mobk_bsincombat": self._trigger_backstab,
        }

    def _add_trigger(self, spec: TriggerSpec, func: Callable[[], None] | None) -> None:
        """Add a trigger and register its callback."""
        kwargs: dict[str, Any] = {}
        if spec.argtypes:
            kwargs["argtypes"] = spec.argtypes
        result = self.api("plugins.core.triggers:trigger.add")(spec.name, spec.regex, **kwargs)
        if not result.success:
            get_logger(self.plugin_id).error("could not add the %s trigger", spec.name)
            return
        if func is not None:
            self.api("plugins.core.triggers:trigger.register")(result.trigger.trigger_id, func)

    @staticmethod
    def _now() -> float:
        """Return the current time."""
        return time.time()

    def _gmcp_value(self, path: str) -> object:
        """Return the cached GMCP value at a dotted path, or None."""
        return self.api("libs.net.protocols:gmcp.value.get")(path)

    def _record(self) -> dict[str, Any]:
        """Return the record of the current trigger event."""
        return dict(self.api("plugins.core.events:event.current.record.get")() or {})

    def _matches(self) -> dict[str, Any]:
        """Return the groups the current trigger matched."""
        return dict(self._record().get("matches") or {})

    def _line_text(self) -> str:
        """Return the current line without colour."""
        line = self._record().get("line")
        return str(getattr(line, "noansi", line)) if line is not None else ""

    def _strip_colour(self, text: str) -> str:
        """Remove the colour codes of the text; GMCP strings carry them."""
        return str(self.api("plugins.core.colors:colorcode.strip")(text))

    def _reset_kill(self) -> None:
        """Start a new kill and stop waiting for the prompt."""
        self.kill = new_kill()
        self._pending = False
        self._fighting = False
        self._enemy_seen = False
        self._enemy_gone = False
        self._stop_waiting_prompt()

    def _mark_pending(self) -> None:
        """The kill is worth raising: wait for the prompt, once, to raise it."""
        self._pending = True
        self._wait_for_prompt()

    def _wait_for_prompt(self) -> None:
        """Look at every line for the prompt, registering the callback once."""
        if self._waiting_prompt:
            return
        registered = self.api("plugins.core.triggers:trigger.register")(
            ALL_LINES_ID, self._after_kill_line
        )
        self._waiting_prompt = bool(registered)

    def _stop_waiting_prompt(self) -> None:
        """Stop looking at every line for the prompt."""
        if self._waiting_prompt:
            self.api("plugins.core.triggers:trigger.unregister")(
                ALL_LINES_ID, self._after_kill_line
            )
            self._waiting_prompt = False

    def _after_kill_line(self) -> None:
        """At the prompt, raise the pending kill, or end a fight whose enemy is gone."""
        line = self._record().get("line")
        if not getattr(line, "is_prompt", False):
            return
        if self._pending:
            self._raise_kill()
        elif self._enemy_gone:
            self._end_fight()
            # a new enemy may have been named before this prompt
            self._eventcb_char_status()
        else:
            self._stop_waiting_prompt()

    def _end_fight(self) -> None:
        """End a fight without a kill: set the damage of its mob aside and drop the rest."""
        if self.kill["name"]:
            keys = ("name", "damage", "immunities", "starttime")
            self._left = {key: self.kill[key] for key in keys}
        self._reset_kill()

    def _raise_pending(self) -> None:
        """Raise the kill that is pending, before the lines of the next kill touch it."""
        if self._pending:
            self._raise_kill()

    def _start_fight(self) -> None:
        """Open the kill, dropping the name and gold that were looted before it."""
        if self._fighting or self._pending:
            return
        self._fighting = True
        self.kill["name"] = ""
        self.kill["gold"] = 0

    def _gold_counts(self, name: str | None) -> bool:
        """Return True when a gold line belongs to the kill; a split line has no name.

        Only a fight before its experience line refuses a line: a corpse of another mob, or a
        split share before any gold of the kill's own corpse.
        """
        if self._pending or not self._fighting:
            return True
        if name is None:
            return bool(self.kill["gold"])
        known = self.kill["name"]
        return not known or known.casefold() == name.casefold()

    def _finisher_starts_new_kill(self, flag: str, name: str) -> bool:
        """Return True when a finisher line belongs to a new kill, not the pending one."""
        if not self._pending:
            return False
        known = self.kill["name"]
        return bool((known and known != name) or self.kill[flag])

    def _name_mob(self, name: str) -> None:
        """Set the mob of the kill; one with no name yet gets the damage of a mob that got away."""
        unnamed = not self.kill["name"]
        self.kill["name"] = name
        if not unnamed or not name:
            return
        left, self._left = self._left, None
        if left is not None and left["name"].casefold() == name.casefold():
            self._add_damage(left["damage"])
            self.kill["immunities"].update(left["immunities"])
            self.kill["starttime"] = left["starttime"] or self.kill["starttime"]

    def _take_cached(self, name: str) -> None:
        """Move the cached damage of a mob to the kill."""
        if name in self.mobdamcache:
            self._add_damage(self.mobdamcache.pop(name))
            self.kill["starttime"] = self.kill["starttime"] or self._now()

    def _add_damage(self, damage: Mapping[str, Mapping[str, Any]]) -> None:
        """Add a damage table to the damage of the kill."""
        for damtype, counts in damage.items():
            entry = self.kill["damage"].setdefault(damtype, damage_default())
            for key, value in counts.items():
                # incombat of a backstab is a flag, not a count
                entry[key] = value if isinstance(value, bool) else entry.get(key, 0) + value

    def _reset_damage(self) -> None:
        """Forget the damage and the times of the kill."""
        self.kill["damage"] = {}
        self.kill["immunities"] = {}
        self.kill["starttime"] = None
        self.kill["finishtime"] = None

    # experience

    def _trigger_xp(self) -> None:
        """The experience of the kill."""
        matches = self._matches()
        self._raise_pending()
        self._start_fight()
        self.kill["xp"] = sum_xp(str(matches.get("xp", "")))
        self._mark_pending()
        if matches.get("dont"):
            self.kill["noexp"] = 1

    def _trigger_rarexp(self) -> None:
        """The rare kill bonus."""
        self.kill["rarexp"] = to_int(self._matches().get("xp"))

    def _trigger_blessxp(self) -> None:
        """The bonus of the daily blessing."""
        self.kill["blessingxp"] = to_int(self._matches().get("xp"))

    def _trigger_bonusxp(self) -> None:
        """Any other bonus."""
        self.kill["bonusxp"] = to_int(self._matches().get("xp"))

    def _trigger_pointless(self) -> None:
        """A kill with no experience."""
        self._raise_pending()
        self._start_fight()
        self.kill["xp"] = 0
        self._mark_pending()

    # the mob

    def _trigger_switch(self) -> None:
        """The character switched targets."""
        self._start_fight()
        self._enemy_gone = False
        self._reset_damage()
        self._name_mob(self._matches().get("name", ""))

    def _trigger_none(self) -> None:
        """The character fled or retreated: forget the mob."""
        self.kill["name"] = ""
        self._fighting = False
        self._enemy_seen = False
        self._enemy_gone = False
        self._left = None
        self._reset_damage()

    def _trigger_gold(self) -> None:
        """The gold of the kill."""
        matches = self._matches()
        if not self._gold_counts(matches.get("name")):
            log_to([self.plugin_id], logging.DEBUG, "gold is not from this kill: %s", matches)
            return
        gold = parse_gold(str(matches.get("gold", "")))
        if gold is None:
            log_to([self.plugin_id], logging.DEBUG, "invalid gold in mobk_gold: %s", matches)
        else:
            self.kill["gold"] = gold
        if self.kill["name"]:
            return
        name = matches.get("name", "")
        if self._fighting or self._pending:
            self._name_mob(name)
        else:
            # loot with no kill open: the next kill drops the name
            self.kill["name"] = name

    def _trigger_corpseget(self) -> None:
        """Something was taken from a corpse; only the sacrifice or consume ends the kill."""
        log_to(
            [self.plugin_id], logging.DEBUG, "got from a corpse of %s", self._matches().get("name")
        )

    def _trigger_corpse(self) -> None:
        """The corpse was sacrificed or consumed: raise the pending kill, if any."""
        if not self._pending:
            return
        if not self.kill["name"]:
            self._name_mob(self._matches().get("name", ""))
        self._raise_kill()

    def _trigger_trivia(self) -> None:
        """A trivia point mob."""
        self.kill["tp"] = 1

    def _trigger_vorpal(self) -> None:
        """A vorpal kill."""
        self._start_fight()
        self.kill["vorpal"] = 1

    def _trigger_assassinate(self) -> None:
        """An assassination."""
        name = self._matches().get("name", "")
        if self._finisher_starts_new_kill("assassinate", name):
            self._raise_kill()
        self._start_fight()
        self._name_mob(name)
        self.kill["assassinate"] = 1

    def _trigger_deathblow(self) -> None:
        """A death blow."""
        name = self._matches().get("name", "")
        if self._finisher_starts_new_kill("deathblow", name):
            self._raise_kill()
        self._start_fight()
        self._name_mob(name)
        self.kill["deathblow"] = 1

    def _trigger_slit(self) -> None:
        """A slit throat."""
        self._finisher("slit")

    def _trigger_disintegrate(self) -> None:
        """A disintegration."""
        self._finisher("disintegrate")

    def _trigger_banish(self) -> None:
        """A banishment."""
        self._finisher("banishment")

    def _finisher(self, flag: str) -> None:
        """A kill with no corpse, which is raised at once."""
        name = self._matches().get("name", "")
        if self._finisher_starts_new_kill(flag, name):
            self._raise_kill()
        self._start_fight()
        self._name_mob(name)
        self.kill[flag] = 1
        self._mark_pending()
        self._raise_kill()

    # damage

    def _trigger_damage(self) -> None:
        """A damage line."""
        self._start_fight()
        tdam = aardu.parse_damage_line(self._line_text())
        if not self.kill["starttime"]:
            self.kill["starttime"] = self._now()
        enemy = tdam["enemy"]
        if enemy and self.kill["name"] and enemy != self.kill["name"]:
            add_to_damage(tdam, self.mobdamcache.setdefault(enemy, {}))
            return
        self._take_cached(enemy)
        add_to_damage(tdam, self.kill["damage"])
        if not self.kill["name"]:
            self._name_mob(enemy)

    def _trigger_backstab(self) -> None:
        """A backstab in combat."""
        self._start_fight()
        log_to([self.plugin_id], logging.DEBUG, "saw a backstab in combat")
        self.kill["damage"].setdefault("backstab", damage_default())["incombat"] = True

    @RegisterToEvent(event_name=EVENT_GMCP_STATUS)
    def _eventcb_char_status(self) -> None:
        """Follow the enemy of GMCP char.status: open and name a fight, or see the enemy gone.

        A pending kill is never named here: its mob is dead, so the enemy is the next mob.
        An empty enemy does not end the fight at once, as the xp line may still come.
        """
        enemy = self._gmcp_value("char.status.enemy")
        if not isinstance(enemy, str) or self._pending:
            return
        if not enemy:
            if self._fighting and self._enemy_seen:
                self._enemy_gone = True
                self._wait_for_prompt()
            return
        self._start_fight()
        self._enemy_seen = True
        name = self._strip_colour(enemy)
        if not self.kill["name"]:
            self._reset_damage()
            self._name_mob(name)
            self._take_cached(name)
        elif name.casefold() == self.kill["name"].casefold():
            self._enemy_gone = False

    @RegisterToEvent(event_name=EVENT_DISCONNECT)
    def _eventcb_disconnect(self) -> None:
        """Drop the open or pending kill and the cached damage; the last kill is kept."""
        self._reset_kill()
        self._left = None
        self.mobdamcache = {}

    # the kill

    def _weapon_serials(self) -> tuple[str, str]:
        """Return the serials of the wielded and the second weapon; empty without an eq plugin."""
        if not self.api("libs.api:api.exists")(EQ_WORN_API):
            return "", ""
        worn = self.api(EQ_WORN_API)
        return self._serial(worn(WIELDED_SLOT)), self._serial(worn(SECOND_SLOT))

    @staticmethod
    def _serial(item: object) -> str:
        """Return the serial of a worn item, empty when there is none."""
        if item is None:
            return ""
        if isinstance(item, Mapping):
            return str(item.get("serial", ""))
        return str(getattr(item, "serial", ""))

    def _raise_kill(self) -> None:
        """Raise the kill, when an xp line was seen, and start a new one."""
        now = self._now()
        self.kill["finishtime"] = now
        self.kill["time"] = now
        room = self._gmcp_value("room.info.num")
        self.kill["room_id"] = -1 if room is None else to_int(room)
        self.kill["level"] = aardu.actual_level_from_gmcp(self._gmcp_value)
        wielded, second = self._weapon_serials()
        self.kill["wielded_weapon"] = wielded
        self.kill["second_weapon"] = second
        if self._pending:
            self._left = None
            if not self.kill["name"]:
                self.kill["name"] = "Unknown"
            self.kill["totalxp"] = total_xp(self.kill)
            log_to([self.plugin_id], logging.DEBUG, "raising a mobkill: %s", self.kill)
            self.last_kill = copy.deepcopy(dict(self.kill))
            self.api("plugins.core.events:event.raise")(
                own_event(self.plugin_id, SUFFIX_KILL), event_args=copy.deepcopy(dict(self.kill))
            )
        self._reset_kill()

    # commands

    @AddCommand()
    @AddParser(description="show the last kill")
    def _command_last(self) -> CommandResult:
        """Show the last raised kill."""
        kill = self.last_kill
        if kill is None:
            return CommandResult(True, ["No kill since the plugin loaded"])
        flags = [name for name in SPECIAL_FLAGS if kill.get(name)]
        start, finish = kill.get("starttime"), kill.get("finishtime")
        fight = f"{finish - start:.1f}s" if start is not None and finish is not None else "unknown"
        lines = [
            f"Mob: {kill.get('name', '')}",
            f"Room: {kill.get('room_id', -1)}  Level: {kill.get('level', -1)}",
            f"XP: normal {kill.get('xp', 0)}, rare {kill.get('rarexp', 0)}, "
            f"bonus {kill.get('bonusxp', 0)}, blessing {kill.get('blessingxp', 0)}, "
            f"total {kill.get('totalxp', 0)}",
            f"Gold: {kill.get('gold', 0)}",
            f"Special kills: {', '.join(flags) if flags else 'none'}",
            f"Fight time: {fight}",
        ]
        lines.extend(
            self.api("plugins.core.utils:table.format")(
                "Damage", damage_table_data(kill.get("damage", {})), DAMAGE_COLUMNS
            )
        )
        return CommandResult(True, lines)
