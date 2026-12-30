---
title: Plugins
description: The Aardwolf plugins this package adds to bastproxy, and how to load them
audience:
  - users
  - contributors
tags:
  - aardwolf
  - plugin
---

# Plugins

`bastproxy-aardwolf` is a bastproxy plugin source. It registers itself in the `bastproxy.plugins`
entry-point group (`aardwolf = "aardwolf"` in `pyproject.toml`), so bastproxy discovers its plugins
and gives them IDs of the form `plugins.aardwolf.<name>`.

## Loading a plugin

From a client connected to the proxy:

```text
#bp.core.pluginm.load plugins.aardwolf.<name>
```

The command takes several names at once, and `aardwolf` (or `plugins.aardwolf`) loads every
Aardwolf plugin that is not loaded yet, with its dependencies:

```text
#bp.core.pluginm.load aardwolf
```

A loaded plugin is remembered and loaded again when bastproxy starts. `#bp.core.pluginm.list`
lists every discovered plugin, loaded or not.

## Available plugins

| Plugin | ID | Description |
| :--- | :--- | :--- |
| [config](config.md) | `plugins.aardwolf.config` | Keeps the settings several Aardwolf plugins share, starting with the list of questmasters. |
| [connect](connect.md) | `plugins.aardwolf.connect` | Sets up Aardwolf GMCP, presses return at login prompts and detects when the character is first active. |
| [a102](a102.md) | `plugins.aardwolf.a102` | Toggles Aardwolf telnet option 102 features and MUD tags with shared counts and publishes the MUD's option 102 reports. |
| [statdb](statdb.md) | `plugins.aardwolf.statdb` | Records character stats, quests, campaigns, global quests, levels and mob kills in a database, and reports on them. |
| [eqdb](eqdb.md) | `plugins.aardwolf.eqdb` | Keeps the character's identified items in a database and lets other plugins save and get an item. |
| [eq](eq.md) | `plugins.aardwolf.eq` | Tracks the items the character wears, carries, keeps on the keyring and stores in the vault, and raises the changes as events. |
| [itemid](itemid.md) | `plugins.aardwolf.itemid` | Identifies an item with `invdetails` and `identify`, saves the result through eq and eqdb, and shows it as an item box with the `id` command. |
| [itemkeep](itemkeep.md) | `plugins.aardwolf.itemkeep` | Keeps items of chosen types with a hidden `keep` when they reach the inventory. |
| [aarch](aarch.md) | `plugins.aardwolf.aarch` | Lists the Aarchaeology pieces still needed to complete the set, from the items eq has cached. |
| [idle](idle.md) | `plugins.aardwolf.idle` | Sends a command (default `look`) when Aardwolf warns that the character is idle, so it is not disconnected. |
| [noexp](noexp.md) | `plugins.aardwolf.noexp` | Tracks whether noexp is on, and with the `auto` setting turns it on after a level and back off when a campaign is taken. |
| [hunger](hunger.md) | `plugins.aardwolf.hunger` | Drinks from a chosen container when the character is hungry or thirsty, and fills it at a stored liquid source. |
| [hunt](hunt.md) | `plugins.aardwolf.hunt` | Hunts a mob from room to room with `auto`, or finds the room it is in with the hunt trick, and stops itself on a fight, a typed command, a walk or a cap on commands. |
| [daily](daily.md) | `plugins.aardwolf.daily` | Raises an event when the daily blessing can be received and when one is received (with its rows and rewards), shows when the next one is with `next` and what is active with `blessings`. |
| [afk](afk.md) | `plugins.aardwolf.afk` | Sets an AFK title and keeps the tells while no client that can play is connected. |
| [aflags](aflags.md) | `plugins.aardwolf.aflags` | Keeps the character's affect flags from the `aflags` command and raises the flags added and removed. |
| [quest](quest.md) | `plugins.aardwolf.quest` | Turns the GMCP quest messages into quest events and keeps the current quest. |
| [whois](whois.md) | `plugins.aardwolf.whois` | Parses the output of the `whois` command into a saved state and raises it as an event. |
| [level](level.md) | `plugins.aardwolf.level` | Detects levels, powerups, hero, superhero, remort and tier from the MUD output and raises them as events. |
| [mobk](mobk.md) | `plugins.aardwolf.mobk` | Follows the combat output and raises an event for each mob kill, with its experience, gold, damage and special kills. |
| [ct](ct.md) | `plugins.aardwolf.ct` | Shows a table of the damage done, by damage type, after each mob kill. |
| [cp](cp.md) | `plugins.aardwolf.cp` | Follows the campaigns of the character and raises the mobs left, the completion and the failure as events. |
| [gq](gq.md) | `plugins.aardwolf.gq` | Follows the global quests of the character and raises the declaration, the mobs left and the end as events. |
| [events](events.md) | `plugins.aardwolf.events` | Shows the quest, the campaign and the global quest as the tabs of one web client window. |
| [promptfix](promptfix.md) | `plugins.aardwolf.promptfix` | Makes the prompt and the battle prompt end in `%c`, so the next line from the MUD never sticks to them, and marks the prompt lines as prompts. |
| [setupchar](setupchar.md) | `plugins.aardwolf.setupchar` | Tracks a skill with `dtrack` and creates a private group named for the character when it is first active. |
| [scanh](scanh.md) | `plugins.aardwolf.scanh` | Highlights the campaign, global quest and quest mobs in the `scan` output. |
| [move](move.md) | `plugins.aardwolf.move` | Raises an event when the character moves to another room, with the rooms and the direction. |
| [mapper](mapper.md) | `plugins.aardwolf.mapper` | Feeds the core mapper with Aardwolf rooms, areas, room flags and walking rules. |
| [minimap](minimap.md) | `plugins.aardwolf.minimap` | Captures the map block and shows it in a web client window. |
| [chatecho](chatecho.md) | `plugins.aardwolf.chatecho` | Hides chats from the main output while a capture plugin shows them, and keeps the mute list. |
| [chatwin](chatwin.md) | `plugins.aardwolf.chatwin` | Keeps the channels and other chats in the tabs of a Communication Log web client window, with unread counts and an optional log file. |
| [statwin](statwin.md) | `plugins.aardwolf.statwin` | Shows the character's stats and its recent levels, quests, campaigns, global quests and kills in a Stats web client window. |
| [skills](skills.md) | `plugins.aardwolf.skills` | Keeps the character's skills, spells and recoveries up to date from `slist` and raises events when an affect or recovery turns on or off. |
| [su](su.md) | `plugins.aardwolf.su` | Casts the spellups on the character again when they wear off, one at a time, while a cast can work. |
| [repop](repop.md) | `plugins.aardwolf.repop` | Sends a message to a channel when an area repops, from GMCP `comm.repop`. |
| [moons](moons.md) | `plugins.aardwolf.moons` | Tracks the three moons from the moon lines and GMCP `comm.tick` and shows their timers and the next union in a Moons web client window. |
| [iceage](iceage.md) | `plugins.aardwolf.iceage` | Raises an event for each Ice Age and reboot countdown line, with the minutes left, and when an Ice Age passes. |
| [statmn](statmn.md) | `plugins.aardwolf.statmn` | Shows a report of the recent quests, campaigns, global quests and mob kills, and a message when a quest, campaign, global quest or level ends. |

Libraries that plugins share, such as `aardwolf._libs.aardu` and `aardwolf._libs.itemu`, are documented in the
[API Reference](../reference/api.md).

## Adding a plugin

A new or migrated plugin gets its own page in this section. See
[Adding a Plugin](../development/adding-a-plugin.md).
