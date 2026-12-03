---
title: The scanh Plugin
description: Highlight the campaign, global quest and quest mobs in the Aardwolf scan output
audience:
  - users
  - contributors
tags:
  - aardwolf
  - plugin
  - scanh
---

# The scanh Plugin

The `scanh` plugin rewrites the lines of the `scan` output that end with a campaign, global quest or
quest mob, so the targets stand out. It is ported from the `scanh` plugin of the old bastproxy.

## Loading

The plugin id is `plugins.aardwolf.scanh`:

```text
#bp.core.pluginm.load plugins.aardwolf.scanh
```

It loads with `aardwolf` too. It depends on the events, triggers, settings and colors core plugins and on
[a102](a102.md), which turns the MUD's `SCAN` tag on. It needs none of the [cp](cp.md), [gq](gq.md) or [quest](quest.md) plugins: it learns the
targets from their events, so it works with any subset of them loaded. It also uses, when they exist, the GMCP values
`room.info.zone` and `room.area` and the mapper APIs `plugins.client.mapper:area.get`, `area.list`
and `room.list`, to tell which area a target is in. It works without the mapper.

## Behaviour

- **Scan tag.** After load the plugin asks a102 for the `SCAN` tag (`tags scan on`, sent once the
  character is active), so Aardwolf sends the `{scan}` and `{/scan}` lines. A real unload releases
  it, which turns it off, so a user who had it on before loses it; a reload leaves it on.
- **Scan lines.** The trigger `scanh_start` matches `{scan}` and turns on the trigger group
  `plugins.aardwolf.scanh.scan`. Its triggers match each line that starts with a space and the
  closing `{/scan}`, which turns the group off. Outside a scan the group is off and costs nothing.
- **Matching.** A line is lower-cased and stripped, and must end with the name of a target. The
  character before the name must be the start of the text or not a letter, so the target `rat` does
  not highlight `pirat`. An empty name never matches.
- **Area.** A target is highlighted only when it can be in the area the character is in. Each
  target keeps its location (the campaign and gquest `location`, the quest `mobarea`). The current
  area is the `name` of the `room.area` GMCP value when its `id` is the `room.info.zone`, else the
  name of that zone in the mapper (`area.get`). Names are compared in full, trimmed and
  case-insensitive. The location of a target resolves to an area as follows; every step that cannot
  tell leaves the target matched by name, as before:
    - Quest: `mobarea` is an area name and is compared directly.
    - Campaign and gquest, in order: the location equals the current area; it equals the name of an
      area in `area.list`; it equals the name of rooms in `room.list` that all lie in one area
      (several areas are ambiguous, so unresolved); or no room has that name and another location
      of the same campaign or gquest is an area by the first two rules, so this one is taken as an
      area name too. That last rule is an inference, not measured: a campaign or gquest lists only
      areas or only rooms.
    - An unknown current area (for example just after connecting) matches every target by name, with
      no mapper calls.
    - A limit: the mapper only knows the areas it has received from `room.area`. A campaign with one
      area the character has never entered, and no other area the mapper knows, cannot tell the
      area from a room, so that target is matched by name.
  The result is worked out on the first scan line after the targets change or a `{scan}` starts,
  with at most one `area.list` call and one `room.list` call for each location.
- **Output.** The line becomes `<text><back><line> - (CP) (Quest)@x`: the plain text of the line in
  the colours of the first source that matched, then one tag for each source that matched, in the
  order CP, GQ, Quest. A literal `@` in a mob name stays literal.
- **Left alone.** A line with MXP mode set. The `{scan}` and `{/scan}` lines are omitted: the
  triggers hide them from the client.
- **Debug output.** It goes to the plugin's log at DEBUG, never to the client.

## Targets

The targets are kept in memory and start empty after a restart.

| Event | Effect |
| :--- | :--- |
| `ev_plugins.aardwolf.cp_mobsleft` | Replaces the cp targets with the `mobsleft` mobs. |
| `ev_plugins.aardwolf.gq_mobsleft` | Replaces the gq targets with the `mobsleft` mobs. |
| `ev_plugins.aardwolf.quest_start` | Sets the quest target to `mobname`, in the area `mobarea`. |
| `ev_plugins.aardwolf.cp_comp`, `cp_failed` | Clear the cp targets. |
| `ev_plugins.aardwolf.gq_done`, `gq_won`, `gq_completed`, `gq_cancelled` | Clear the gq targets. |
| `ev_plugins.aardwolf.quest_killed`, `quest_comp`, `quest_failed`, `quest_reset` | Clear the quest target. |
| `{scan}` (the `scanh_start` trigger) while `plugins.aardwolf.cp:oncp` is False or cp is not loaded | Clears the cp targets. |
| `ev_libs.net.mud_muddisconnect` | Turns the scan group off. |

Names come from `nocolorname`, or `name` when there is none; locations come from `location`. When the cp plugin is loaded before
scanh, the plugin reads the campaign mobs left from the `plugins.aardwolf.cp:mobs.left.get` API at
load, only while `plugins.aardwolf.cp:oncp` is True. When cp loads later the targets stay empty until the next `cp_mobsleft`, which cp raises on
every check and kill.

## Settings

Six colour settings, changed with `#bp.aardwolf.scanh.set <name> <value>`:

| Setting | Default |
| :--- | :--- |
| `cptextcolor` | `@x0` |
| `cpbackcolor` | `@z14` |
| `gqtextcolor` | `@x0` |
| `gqbackcolor` | `@z9` |
| `questtextcolor` | `@x0` |
| `questbackcolor` | `@z13` |

## Events

The plugin raises no events. It listens to the events in the table above.

## Changes from the old plugin

- **Scan tag.** The plugin turns the `SCAN` tag on itself and hides the tag lines.
- **Name match.** The old plugin compared the tail of the line by length, so `rat` matched `pirat`.
  The character before the name must now not be a letter.
- **More than one tag.** The old plugin replaced the line for each source, so only the last tag
  showed. All the tags show now, with the colours of the first source.
- **gq completed and won.** The old plugin set the targets again on `gq_completed` and `gq_won`
  instead of clearing them. They clear now, and `gq_cancelled` clears too.
- **Quest killed and reset.** The old plugin kept the quest mob after `quest_killed` and
  `quest_reset`. They clear it now.
- **Help text.** The text colour settings said "background color". They say "text color".
- **Debug output.** The old plugin sent its debug messages to the client. They go to the log.
- **cp mobs.** The old plugin called the cp plugin for the mobs on each line. The plugin keeps them
  from `cp_mobsleft`. It reads `plugins.aardwolf.cp:oncp` once at each scan start, not once per
  line, and reads the mobs from the cp API once at load.
- **Scan group.** The old plugin registered a handler for every line of output during a scan. A
  disabled trigger group is turned on for the scan instead, and a disconnect turns it off.
- **Area.** The old plugin highlighted a name in any area. A target whose location resolves to
  another area than the current one is not highlighted now; see Behaviour.
