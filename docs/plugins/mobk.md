---
title: The mobk Plugin
description: Follow the combat output of Aardwolf and raise an event for each mob kill
audience:
  - users
  - contributors
tags:
  - aardwolf
  - plugin
  - mobk
---

# The mobk Plugin

The `mobk` plugin follows the combat output of Aardwolf and GMCP `char.status`, collects the facts of
a kill (experience, gold, damage, special kills) and raises one event with a copy for each kill. The [statdb plugin](statdb.md) listens to `mobk_kill` and records the kills.

## Loading

The plugin id is `plugins.aardwolf.mobk`:

```text
#bp.core.pluginm.load plugins.aardwolf.mobk
```

It depends on the events, triggers and colors core plugins and on the [connect plugin](connect.md),
which asks the MUD for the GMCP `char` module. Loading the plugin loads `connect` too.

## Behaviour

- **Triggers.** All are always on, and their names carry a `mobk_` prefix because trigger names are
  global: `mobk_xp`, `mobk_rarexp`, `mobk_blessxp`, `mobk_bonusxp`, `mobk_xpptless`, `mobk_switch`,
  `mobk_flee`, `mobk_retreat`, `mobk_gold`, `mobk_splitgold`, `mobk_corpseget`, `mobk_sac`,
  `mobk_consume`, `mobk_trivia`, `mobk_trivia2`, `mobk_vorpal`, `mobk_assassin`, `mobk_deathblow`,
  `mobk_slit`, `mobk_disintegrate`, `mobk_banish`, `mobk_damage`, `mobk_damage2` and
  `mobk_bsincombat`.
- **Experience.** `mobk_xp` sets `xp` to the sum of a line such as `123+45` (168) and marks the kill
  as worth raising; a `don't receive` line also sets `noexp` to 1. `mobk_xpptless` sets `xp` to 0
  and marks the kill too. `mobk_rarexp`, `mobk_blessxp` and `mobk_bonusxp` set `rarexp`,
  `blessingxp` and `bonusxp`. `totalxp` is the sum of the four when the kill is raised.
- **Blessing and bonus.** The daily blessing line also reads like a bonus line. `mobk_bonusxp` has a
  negative lookahead for ` from your daily blessing`, so each line reaches one trigger and no
  trigger needs a priority or stops the evaluation of the others.
- **When a kill is open.** A kill is open while a fight is going on, or while it is pending (see
  below). A fight begins with the first of a GMCP enemy, a `mobk_switch` line, a damage line, an
  in-combat backstab, a vorpal or a finisher. Opening a kill, by a fight or by an experience line
  with no fight, drops the name and gold of anything looted before it. A flee, a
  retreat, a disconnect or an empty GMCP enemy ends the fight without a kill (see **A fight with no
  kill**).
- **A fight with no kill.** The mob may leave, you may die or recall, or someone else may get the
  kill. The game then reports no enemy. The fight does not end at once: it ends at the next prompt.
    - An experience or finisher line before that prompt makes it a normal kill, with its name, gold,
      flags and damage. Within one prompt the order of the empty enemy and that line does
      not matter. An experience line after that prompt is a kill with no fight: it gets its name
      from the corpse.
    - The same enemy reported again before the prompt keeps the fight open.
    - Another enemy reported before the prompt is the next fight. It opens at the prompt, with the
      damage already seen on that mob.
    - This applies only when GMCP named an enemy in the fight. Other fights stay open. So does a
      fight whose mob leaves while GMCP goes straight to the name of another enemy.

  The ended fight's gold and flags are dropped. Its damage, immunities and start time are set
  aside. If the next named mob has the same name, ignoring case, they count for it too, so a mob
  you chase down keeps its damage. A fight that gets the name of another mob, a raised kill, a flee, a retreat or a
  disconnect drops them.
- **The mob.** GMCP `char.status.enemy` sets the name when none is set and the kill is not pending (once the
  mob is dead, the enemy is already the next mob). It replaces a name taken from loot
  between fights. The string carries `@`
  colour codes (the connect plugin turns on `rawcolor`), so the plugin strips them with
  `plugins.core.colors:colorcode.strip`. `mobk_switch` sets the name and resets the damage;
  `mobk_flee` and `mobk_retreat` clear the name and the damage. A fight that GMCP names also gets
  any cached damage of that mob. A damage line with no name set
  takes the enemy from the line. A gold line that counts (see **Gold**) sets the name from the
  corpse when none is set.
- **Damage.** `mobk_damage` and `mobk_damage2` parse the line with
  `aardwolf._libs.aardu.parse_damage_line` and add it to `damage`, by damage type, as `hits`, `misses`,
  `damage`, `crits` and `critdamage`. A critical hit (a `*` on the line) adds its hits to `crits` and its damage to `critdamage`; a missed critical counts as a miss only. A critical hit has a leading `*`, which both triggers accept (before `Your`, and for
  the counted form before or after the `[n]`). A live fight gave `*Your stab ERADICATES a lazy pupil.
  [40]` next to `Your stab mars a lazy pupil. [26]`; both add to the `stab` damage. The first damage
  line sets `starttime`. Damage to an enemy other than the current
  mob goes to a cache; when the plugin switches to that enemy, the cache entry is added to its damage.
  `mobk_bsincombat` adds `damage["backstab"]` with `incombat` set to true.
- **Gold.** `mobk_gold` takes the gold from a corpse, `mobk_splitgold` the share of a split. A value
  that is not a number is logged at debug level and the old value stays. Which lines count:
    - **During a fight, before the experience line:** a corpse line counts when the corpse has the
      kill's name, ignoring case, or the kill has no name yet. A split share counts only after a
      corpse line of the kill set its gold. Any other line is logged at debug level and ignored.
    - **While the kill is pending:** every gold line counts, with any corpse name.
    - **With no kill open:** the line is kept only until the next kill opens, which drops it.
- **Special kills.** `mobk_trivia` and `mobk_trivia2` set `tp`; `mobk_vorpal`, `mobk_assassin` and
  `mobk_deathblow` set their flags. `mobk_corpseget` (`You get ... corpse of`) only logs at debug
  level.
- **When a kill is raised.** A kill is pending once an experience line was seen, or a slit,
  disintegrate or banish line. A pending kill is raised at the first of these:
    - `mobk_sac` or `mobk_consume`, so an autosacrifice before the prompt still counts, with the
      gold of the corpse. A sacrifice with no pending kill, such as one typed after the prompt,
      raises nothing and leaves the next fight's data alone.
    - The next prompt, when the corpse was not sacrificed. The plugin watches every line for the
      prompt only while a kill is pending.
    - The start of another kill before the prompt: an experience line (`mobk_xp`, `mobk_xpptless`)
      or a finisher (`mobk_assassin`, `mobk_deathblow`, `mobk_slit`, `mobk_disintegrate`,
      `mobk_banish`) of another mob, or one whose flag is already set, raises the pending kill
      first. Each mob of an area attack gets its own event and data.

  `mobk_slit`, `mobk_disintegrate` and `mobk_banish` make the kill pending and raise it at once,
  without an experience line. The kill is then reset, so a kill raises once. The plugin sends no
  commands to the MUD.
- **Disconnect.** When the link to the MUD drops, the plugin forgets the open or pending kill and
  the cached damage, and raises nothing for it. The last raised kill is kept.
- **Weapons.** `wielded_weapon` and `second_weapon` are the serials of the items in slots 24 and 25.
  The [eq plugin](eq.md) provides `plugins.aardwolf.eq:eq.worn.get`. The plugin calls it only when
  `libs.api:api.exists` says it exists, and leaves the serials empty otherwise. The API name is the
  constant `EQ_WORN_API` of the `mobk` libs, which the eq plugin matches.
  The result may be an object with a `serial` attribute or a mapping with a `serial` key.
- **Room and level.** `room_id` is GMCP `room.info.num`, -1 when it is missing. `level` is the
  total level from `aardwolf._libs.aardu.actual_level_from_gmcp`.

## Commands

| Command | What it does |
| :--- | :--- |
| `#bp.aard.mobk.last` | show the last kill the plugin raised |

`last` shows the mob name, room, level, xp (normal, rare, bonus, blessing and total), gold, the
special-kill flags that are set, the fight time and the damage table (type, hits, misses, damage), which is printed through the core
`table.format`.
The plugin keeps a copy of the last raised kill in memory only, so it is gone when the plugin
unloads. With no kill since the plugin loaded, the command says so.

## Events

| Event | When | Payload keys |
| :--- | :--- | :--- |
| `ev_plugins.aardwolf.mobk_kill` | a kill is raised (sacrifice, next kill, prompt, slit, disintegrate or banish) | `name`, `xp`, `rarexp`, `bonusxp`, `blessingxp`, `totalxp`, `noexp`, `gold`, `tp`, `time`, `vorpal`, `banishment`, `assassinate`, `slit`, `disintegrate`, `deathblow`, `wielded_weapon`, `second_weapon`, `room_id`, `level`, `damage`, `immunities`, `starttime`, `finishtime` |

The payload is a deep copy; changing it does not change the next kill. statdb stores the columns of
its `mobkills` table and ignores the keys it has no column for (`damage`, `immunities`, `starttime`
and `finishtime`). `immunities` is always empty: the old plugin could fill it, but no trigger called
it.

## From the old plugin

| Old | New |
| :--- | :--- |
| event `aard_mobkill` | `ev_plugins.aardwolf.mobk_kill` |
| `GMCP:char.status` | `ev_libs.net.mud_gmcp_char.status` |
| `aardu.parsedamageline`, `aardu.getactuallevel` and `GMCP.getv` | `aardwolf._libs.aardu.parse_damage_line`, `actual_level_from_gmcp` and `libs.net.protocols:gmcp.value.get` |
| `colors.stripansi` on GMCP | `plugins.core.colors:colorcode.strip` |
| `eq.getworn` | `plugins.aardwolf.eq:eq.worn.get`, when it exists |
| `send.msg` echoes | debug log lines |
| the `raised` key | a plugin attribute; it is not in the payload |

Differences from the old plugin, approved in
[#439](https://github.com/endavis/bastproxy-aardwolf/issues/439). The old plugin took a name and
gold from any such line, and kept the kill across a disconnect.

- Gold looted by hand after the prompt is dropped.
- Gold from the corpse of another mob during a fight, before the experience line, is ignored.
- A split share during a fight, before the gold of the kill's own corpse, is ignored. Shares after
  the experience line count.
- A kill still waiting for the prompt at a disconnect is dropped.

One more difference, from [#493](https://github.com/endavis/bastproxy-aardwolf/issues/493). The old
plugin kept a fight open when the mob left, so the next kill got its name and damage.

- A fight ends at the prompt after the game reports no enemy. Its gold and flags are dropped.
- Its damage is kept only for a mob of the same name fought next.

Fixes in the port:

- **Unsacrificed kills.** The old plugin raised only at the sacrifice or consume, so a corpse left
  to decompose raised nothing and [cp](cp.md) and [gq](gq.md) kept the mob in their windows. The
  kill is now raised at the next prompt or when another kill starts (#285).
- **Summed experience.** `123+45` was added up and then thrown away. It is now `xp`, and the kill is
  marked as worth raising.
- **Immunity.** The `immunity` handler is dropped: no trigger called it.
- **Settings.** `instatext` and `instaback` are dropped; nothing used them.
- **Blessing line.** The old trigger used `priority=99` and `stopevaluating`, which also hid the
  line from every other plugin. A lookahead in `mobk_bonusxp` replaces it.
- **Changed: damage line ending.** `aardwolf._libs.aardu.parse_damage_line` takes a line ending
  in `!` or `.`. The old regex, `[!|\.]`, also accepted `|`, because a `|` inside a
  character class is a literal.
