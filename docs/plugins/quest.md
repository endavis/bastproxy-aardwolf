---
title: The quest Plugin
description: Turn the GMCP quest messages of Aardwolf into quest events and keep the current quest
audience:
  - users
  - contributors
tags:
  - aardwolf
  - plugin
  - quest
---

# The quest Plugin

The `quest` plugin reads the GMCP `comm.quest` messages of Aardwolf, keeps the current quest in a
saved state and raises one event per action. The [statdb plugin](statdb.md) listens to the
completed and failed events and records the quests.

## Loading

The plugin id is `plugins.aardwolf.quest`:

```text
#bp.core.pluginm.load plugins.aardwolf.quest
```

It depends on the events and web core plugins and on the [connect plugin](connect.md), which sets
up GMCP, so loading it loads `connect` too.

## Behaviour

The plugin registers to `ev_libs.net.mud_gmcp_comm.quest` and reads the `action` of the message.

- **ready.** Raises `quest_ready` with no data and makes the next quest available (see
  **Between quests** below).
- **start.** Clears the state and sets it from the message: `mobname`, `mobarea`, `mobroom` and
  `stimer` from `targ`, `area`, `room` and `timer`, `starttime` to now, `finishtime` and
  `killedtime` to -1, `failed` to 0 and `level` to the total level from GMCP
  (`aardwolf._libs.aardu.actual_level_from_gmcp`). Raises `quest_start`.
- **killed.** Sets `killedtime` and raises `quest_killed`.
- **comp.** Sets `finishtime`, merges every key of the message into the state and raises
  `quest_comp`.
- **fail, timeout.** Set `finishtime` and `failed` to 1 and raise `quest_failed`.
- **status.** Raises `quest_status` with a copy of the message and syncs the saved quest from it
  (message meanings: <https://www.aardwolf.com/wiki/index.php/Clients/GMCP>, comm.quest). The
  `status_state` helper gives the new state, or nothing when the state does not change:
    1. No `targ`, `target`, `timer` or `time` (for example `status: ready`): an active quest ends.
       `finishtime` is set to now and `outcome_unknown` to 1, `failed` stays 0. The proxy did not
       see how it ended, so no comp, failed, start or killed event is raised and statdb and statmn
       count nothing.
    2. No minutes left (`timer`, or `time` once the target is killed): no change.
    3. Same quest (a saved active quest and `targ` absent, `missing` or equal to `mobname`): keeps
       `starttime`, `level`, `mobname`, `mobroom` and `mobarea`, and sets `stimer` so the end is
       now plus the minutes. A killed target sets `killedtime` once.
    4. A new quest (a real `targ` and no active saved quest, or a different target): the state is
       set as for start with `starttime` now, as the real start is unknown, and `stimer` from the
       minutes left. A killed target sets `killedtime`.
    5. Otherwise no change.

  `outcome_unknown` is 1 only after rule 1, and `complete` in the view data is false for such a
  quest. The view changes after every status message. A quest synced from a status is not
  highlighted by scanh until the next quest start, as scanh highlights from `quest_start`. The
  proxy already sends `request quest` after connecting, so a quest running on connect is synced.
- **warning.** Raises `quest_warning` with a copy of the message (`action`, `time`, the minutes
  left; <https://www.aardwolf.com/wiki/index.php/Clients/GMCP>, comm.quest). With an active saved
  quest and a numeric `time`, the saved end moves to now plus `time` minutes (only `stimer`
  changes). With no active quest nothing is saved. The view changes after every warning.
- **reset.** Raises `quest_reset` with no data.
- **Other input.** A message that is not a dict, has no `action` or has an unknown one raises
  nothing. Every message is logged at debug level.
- **Between quests.** The saved state also holds `between` (`waiting` or `available`) and
  `nextquest` (epoch seconds the next quest can be taken, or -1 when unknown). The keys are never
  in an event payload. The `between_state` helper sets them (message meanings:
  <https://www.aardwolf.com/wiki/index.php/Clients/GMCP>, comm.quest):
    - `comp`, `fail`, `timeout` and a `status` with a numeric `wait` (minutes until the next
      quest): `between` is `waiting` and `nextquest` is now plus `wait` minutes. A `wait` that is
      missing or not a number gives -1.
    - `ready` and `status: ready`: `between` is `available` and `nextquest` is removed. An
      active saved quest is ended first as `outcome_unknown`, as for a ready status.
    - `start` clears the state, and a status that starts a quest builds a new one, so both drop
      the keys. An active quest never shows the wait or available view.
  A state saved before this change has no `between` until the next message; the `request quest`
  the proxy sends on connect gets a `status` reply that sets it.
- **Persistence.** The state is a `PersistentDict` in `quest.txt` in the plugin's data directory.
  It is synced after each message and by the `save` hook, which runs on unload and reload.

## Events

| Event | Payload keys |
| :--- | :--- |
| `ev_plugins.aardwolf.quest_ready` | none |
| `ev_plugins.aardwolf.quest_start` | `starttime`, `finishtime`, `killedtime`, `mobname`, `mobarea`, `mobroom`, `stimer`, `level`, `failed` |
| `ev_plugins.aardwolf.quest_killed` | the state keys |
| `ev_plugins.aardwolf.quest_comp` | the state keys plus the keys of the GMCP comp message: `action`, `qp`, `double`, `daily`, `totqp`, `gold`, `tierqp`, `mccp`, `lucky`, `opk`, `hardcore`, `tp`, `trains`, `pracs`, `completed` (quests completed) and `wait` (minutes until the next quest) |
| `ev_plugins.aardwolf.quest_failed` | the state keys, with `failed` 1 |
| `ev_plugins.aardwolf.quest_status` | `action` of the GMCP status message plus its `status`, or `wait` (minutes until the next quest can be taken), and during a quest `targ`, `room`, `area`, `timer`, `time` and `target` |
| `ev_plugins.aardwolf.quest_warning` | `action` and `time` (minutes left on the quest) |
| `ev_plugins.aardwolf.quest_reset` | none |
| `ev_plugins.aardwolf.quest_view_changed` | none; what the quest view shows changed |

Every payload is a plain dict copy; changing it does not change the saved state.

## APIs

| API | Returns |
| :--- | :--- |
| `plugins.aardwolf.quest:target.get` | the quest target |
| `plugins.aardwolf.quest:view.get` | the quest view, or `None`; see [View API](#view-api) |
| `plugins.aardwolf.quest:status.get` | the quest status and the time of the next quest |

`target.get` returns `{"state", "mob", "area", "room", "room_uid"}`. `state` is `active`, `killed`
or `completed`, as the `aardwolf.quest.state` value says. `mob`, `area` and `room` are the names
from the quest with their colour codes taken off, or None when the MUD gave none. `room_uid` is
the uid of the target room, as in the `aardwolf.quest.target_room` value, and None when the mapper
is not there or the room is not found or not the only match. It returns `{}` when there is no
quest, or the quest failed, timed out or ended with an unknown outcome. The result is a new dict
each call.

## View API

The plugin registers no web data provider. The [events](events.md) plugin shows the quest as the
Quest tab of its window and reads it through two read-only APIs:

- `plugins.aardwolf.quest:view.get` returns the quest view, or `None` when nothing is known about the
  quest. Its optional argument `available_colour` (default `@x000@z001`, black on red) is the colour
  code of the `You can quest again!` line.
- `plugins.aardwolf.quest:status.get` returns `{"status", "nextquest"}`. `status` is `active` or
  `killed` while a quest runs, else `available` or `waiting` from the time between quests, else
  `none`. `nextquest` is the epoch second the next quest can be taken while `waiting`, else `None`.

`view.get` is a view. While a quest is active it is the quest view below; once the target is killed
it is the one line `Quest Complete - Hand it in`. Between quests it shows `Next quest:`
with a countdown to `nextquest` (`any moment` once it is due, a dash when unknown) while waiting,
and `You can quest again!` when available. It is `None` only when nothing is known yet.

The quest view is built from this data: `active` (true from the start message until the quest
is completed or fails), `target`, `area`, `room`, `starttime`, `endtime` (the start plus the timer of the start
message, null when the timer is unknown), `timeleft` (seconds, only while active, never below 0),
`killed`, `complete` and `failed`.

Every change raises the event `ev_plugins.aardwolf.quest_view_changed`, with no payload, which the
events plugin follows to refresh its window. Where the plugin used to raise a provider change on a
quest message it now raises this event.

## Published values

The plugin publishes named values that an action condition reads with a `state:` prefix (see the
core documentation of conditions). They are removed when the plugin unloads, not when the MUD
disconnects, because the quest is saved and survives a reconnect.

| Name | Value |
| :--- | :--- |
| `aardwolf.quest.state` | `none`, `active`, `killed` or `completed` |
| `aardwolf.quest.target_room` | The uid of the room of the target; published only when it is known |
| `aardwolf.quest.in_target_room` | `true` when the character is in the room of the target, else `false` |

The GMCP `comm.quest` messages move `state` between its values:

```text
none --start / status (a new quest)--> active
active --killed (or status: target killed)--> killed
killed --comp--> completed
active or killed --fail, timeout--> none
active or killed --status: ready, no quest keys--> none (outcome unknown)
completed --start--> active
```

`active` runs from the start message until the target is killed. `killed` runs from the `killed`
action (or a `status` message that reports the target as dead) until the quest ends, and a later
`status` message of the same quest keeps it `killed`. It becomes `completed` when the MUD sends the
`comp` message, which comes only after you typed `quest complete` at the questor, and stays
`completed` until the next quest starts. A quest that failed or timed out, one that ended with an
unknown outcome (see above) and no quest at all are `none`; a new `start` always begins `active`.

The target room is looked up in the core mapper: the plugin strips the colours of the target's
area and room name, finds the areas with that name and the rooms of exactly that name in them.
When there is exactly one such room, its uid is `target_room`. When there are none or several, or
no mapper is loaded, `target_room` is not published (and removed when it was) and
`in_target_room` compares names instead: it is `true` when the current room has the target's room
name and lies in an area with the target's area name. The lookup runs after each quest message,
when the plugin loads, and on each arrival while a quest is active and the target is unresolved.
`in_target_room` is `false` when there is no active, killed or completed quest, no mapper or no known
current room. The plugin reaches the mapper only through its APIs.

Each value is set only when it changes. This action sends `quest complete` once the target is
killed and you stand in a questor's room:

```
#bp.client.actions.add questdone --when "state:aardwolf.quest.state=killed" --when "state:aardwolf.mapper.room.is_questor=true" -s mud "quest complete"
```

The `aardwolf.mapper.room.is_questor` value comes from the [mapper plugin](mapper.md).

## From the old plugin

| Old | New |
| :--- | :--- |
| events `aard_quest_*` | `ev_plugins.aardwolf.quest_*` |
| `GMCP:comm.quest` | `ev_libs.net.mud_gmcp_comm.quest` |
| `aardu.getactuallevel` and `GMCP.getv` | `aardwolf._libs.aardu.actual_level_from_gmcp` |
| `send.msg` echo of each message | a debug log line |
| `plugin_quest_savestate` | the `save` plugin hook |
| `events.eraise` | `plugins.core.events:event.raise` |

Fixes in the port:

- A message that is not a dict, or has no action, no longer raises an error.
- Every payload is a plain copy of the state; the old `start` and `killed` events got the live
  state.
