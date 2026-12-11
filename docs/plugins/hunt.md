---
title: The hunt Plugin
description: Hunt a mob room by room, or find the room it is in with the hunt trick
audience:
  - users
  - contributors
tags:
  - aardwolf
  - plugin
  - hunt
---

# The hunt Plugin

The `hunt` plugin uses Aardwolf's `hunt` command for you. `auto` follows the trail of a mob from
room to room until it reaches it. `trick` uses the hunt trick (`hunt 2.goblin`, `hunt 3.goblin`, ...)
to find which room a mob is in without walking there, and can hand that room to the mapper.

## Loading

The plugin id is `plugins.aardwolf.hunt`:

```text
#bp.core.pluginm.load plugins.aardwolf.hunt
```

It depends on the events, triggers, settings and commands core plugins and on the
[connect plugin](connect.md) (which turns the GMCP on). It never imports another plugin. The
mapper and the aliases plugin are optional and are found with `api.exists`. It is not required, so
it does not load until asked.

## I want to hunt a mob

```text
#bp.aardwolf.hunt.auto goblin
```

The plugin sends `hunt goblin`, reads the direction from the answer, goes that way and hunts again
in each new room. It stops when the mob is here, when the hunt finds no path or no such mob in the
area, after two wrong ways in a row, or at a locked door it cannot open. To stop it yourself:

```text
#bp.aardwolf.hunt.stop
```

Only the first word is the mob. For a name with spaces, quote it:

```text
#bp.aardwolf.hunt.auto "big goblin"
```

With `ha` (see the aliases below) it is shorter: `ha goblin`.

## I want to hunt the mob a fight interrupted

A fight (GMCP `char.status` state 8) pauses a hunt and keeps its mob. The plugin tells you:

```text
Autohunt: paused (Fighting), type #bp.aardwolf.hunt.auto to restart
```

When the fight is over, run `auto` without a mob. It is never restarted by itself:

```text
#bp.aardwolf.hunt.auto
```

## I want to find which room a mob is in

```text
#bp.aardwolf.hunt.trick goblin
```

The plugin sends `hunt goblin`, then `hunt 2.goblin`, `hunt 3.goblin`, and so on, each time the
MUD answers with a trail or says the mob is here or unreachable. When the MUD says
`You seem unable to hunt that target for some reason.`, the plugin takes the number it tried last as
the mob found, tells you `Found at 3.goblin` and sends `where 3.goblin`. When no mob is found it says `Could not find goblin`.

## I want the mapper to show the room the trick found

Turn on `automapper` and have the mapper plugin loaded:

```text
#bp.aardwolf.hunt.set automapper True
#bp.aardwolf.hunt.trick goblin
```

After `where 3.goblin`, the plugin reads the reply, takes the room name from the line that holds the
mob, and runs `#bp.client.mapper.find "<room>" -a` for you, which lists the matching rooms of the
current area. The mapper's output goes to your client.

## I want to set a limit on the commands a hunt sends

```text
#bp.aardwolf.hunt.set maxsends 100
```

See Safety limits below.

## Commands

| Command | Meaning |
| :--- | :--- |
| `#bp.aardwolf.hunt.auto [mob]` | Hunt a mob room by room. With no mob, hunts the one a fight paused. `help` shows the standard usage. |
| `#bp.aardwolf.hunt.trick <mob>` | Use the hunt trick to find the room of a mob. No mob, or `help`, shows the standard usage. |
| `#bp.aardwolf.hunt.stop` | Stop the hunt. |
| `#bp.aardwolf.hunt.off` | The same as `stop`. |
| `#bp.aardwolf.hunt.set <setting> <value>` | Change a setting (core command). |

## Settings

| Setting | Default | Meaning |
| :--- | :--- | :--- |
| `automapper` | `False` | After a hunt trick finds a mob, run the mapper find of the room the mob is in (needs the mapper). |
| `maxsends` | `200` | The most commands one hunt sends to the MUD, 10 to 1000. |

```text
#bp.aardwolf.hunt.set automapper True
#bp.aardwolf.hunt.set maxsends 100
```

## Aliases

When the aliases plugin is loaded, the hunt plugin adds two aliases. They run the command at once:

| Alias | Runs |
| :--- | :--- |
| `ht` | `#bp.aardwolf.hunt.trick` (`ht goblin`; `ht` alone shows the standard usage) |
| `ha` | `#bp.aardwolf.hunt.auto` (`ha goblin`; `ha` alone hunts the mob a fight paused) |

An alias with one of those names that you made yourself is left alone. The plugin removes its own
aliases when it is unloaded, but not when it is reloaded.

## Safety limits

The hunt sends commands to the MUD on its own, so it is kept on a short leash:

- **It starts only on your command**: `auto`, `trick`, `ha` or `ht`. After a fight it never
  restarts itself.
- **It stops on its own** when the mob is found or cannot be found, after two wrong ways in a row,
  at a locked door, or when the connection drops.
- **An auto hunt stops when you type a command** (`Autohunt: stopped, you typed a command`), and
  when a mapper walk or a goto starts (`Autohunt: stopped, a walk started`). The hunt trick does not
  stop on a typed command.
- **`maxsends` caps the hunt.** Every command one hunt sends counts: `hunt`, each direction,
  `open` and `where`. At the cap the plugin sends nothing more, says
  `Autohunt: stopped after 200 commands (maxsends)` and `Autohunt: off`, and resets. The trick does
  not add `Could not find`. The count starts again with each hunt.
- **Unloading the plugin** ends the hunt and sends nothing.

## Changes in the port

The plugin follows the plugin it was ported from line by line; these are the differences, each of
them decided with the owner:

- **Commands.** The old `bh auto|trick|stop|off` become the commands above, with the core help,
  `set` and `reset`, and the core's matching of a shortened command name. The original's own help
  text is dropped: `auto help`, and `trick` with no mob, show the standard usage of the proxy, the
  same text as `-h`, inside the command block.
- **Where the messages appear.** What a command says (`Hunting goblin`, `Using hunttrick to hunt
  goblin`, `Autohunt: off`, `I don't have a mob to hunt!`) is the command's output, inside the
  `Begin Command` and `End Command` block. A message a hunt line or an event raises, such as
  `Found at 1.goblin` or `Autohunt: paused (Fighting)`, is still sent straight to your client.
- **Aliases.** `ht` and `ha` are optional aliases from the aliases plugin and run at once; they are
  not added without that plugin.
- **The mob name.** A hunt line matches the mob you gave as a case insensitive piece of the name
  (`half-orc` matches `A Half-Orc scout`), not as a Lua pattern. The same holds for the where line.
- **Only the first word is the mob.** `#bp.aardwolf.hunt.auto big goblin` hunts `big`; quote
  `"big goblin"` for the whole name.
- **The sends.** The hunt's commands go through the normal input path, as if you had typed them, so
  other plugins see them (the mapper's can't-move stop and exit learning). They are not shown to
  your client. The hunt knows its own sends and its own `ht`, `ha` and `#bp.aardwolf.hunt` lines, so
  they never count as a command you typed.
- **Mapper.** The old `mapper area "<room>"` is the mapper find of the room's name in the current
  area (`#bp.client.mapper.find --area= -- <room>`; the `--` keeps a room name that starts with `-`
  from being read as an option).
- **`auto` while a hunt runs restarts it.** `ha orc` (or `#bp.aardwolf.hunt.auto orc`) while a hunt
  runs resets the hunt and starts an auto hunt on the new mob, with the counters and the `maxsends`
  count reset. `ha` alone restarts on the current mob. The original changed the mob silently and the
  running hunt then chased the new mob by accident. `trick` while a hunt runs keeps the original
  behaviour (below).
- **`auto` during a hunt trick.** A bare `auto` during a hunt trick changes nothing: the trick keeps
  running with its mob, and it is never turned into an auto hunt. `auto <mob>` during a hunt trick
  keeps the original behaviour: the mob changes, the hunt stays a trick, and nothing is sent. The
  original's bare `auto` there cleared the mob, which broke the trick; that is not kept.
- **Only known values are sent.** The direction a hunt line names must be an exit name (`north`,
  `south`, `east`, `west`, `up`, `down` or `n`, `s`, `e`, `w`, `u`, `d`, any case); otherwise
  nothing is sent, the last direction stays and the plugin says
  `Autohunt: ignored an unknown direction`. Every command the hunt sends is also checked: one that
  holds the command separator, a control character or a line break, or starts with the command
  prefix, is logged and not sent, and does not count against `maxsends`. A mob name like that is
  not hunted. The room name of a `where` line goes to the mapper find as one quoted word after `--`.
  The original sent whatever the line said.
- **A room with no number.** A `room.info` with no usable room number is treated as the original's
  nil: it differs from the last room, so an auto hunt that saw a hunt line hunts again. A
  `char.status` with no state writes an error to the log.
- **One trigger per line.** When two hunt triggers match a line, only the first one acts, as in the
  original; the where reader and a hunt trigger both see the line.
- **Fighting.** The `paused (Fighting)` message names `#bp.aardwolf.hunt.<auto|trick>` as the command
  to restart, and reads the state from the GMCP `char.status` event.
- **GMCP errors.** Where the original stopped with a script error, the plugin does nothing when a
  GMCP value is missing. When the mob is `false` (see below), it stops the same step the error
  stopped and writes an error to the log.
- **The `is here!` trigger.** The original had it on from the load, so an idle `<name> is here!`
  line printed `Autohunt: off`. Here it is on only while a hunt runs (auto or trick, the hunt trick
  uses it to go on to the next mob) and off after every reset, a stop, a disconnect, an unload and
  the `maxsends` cap. An idle `is here!` line prints nothing.
- **Safety rules.** The disconnect reset, the stop on a typed command, a walk or a goto, and the
  `maxsends` cap are new. The original did nothing on a disconnect and had no limit.

Kept from the original, because they are how the plugin behaved:

- `auto` with no mob and no interrupted hunt sets the mob to nothing and prints
  `I don't have a mob to hunt!` when no hunt is under way.
- `trick` with a mob while a hunt is under way changes the mob and says nothing.
- Wrong ways are counted even while no hunt runs, and a new hunt may end on the first one.
- A reset keeps the last direction, the interrupted mob and whether a hunt line was seen.

## Events used

- `ev_libs.net.mud_gmcp_char.status`, `ev_libs.net.mud_gmcp_room.info` and
  `ev_libs.net.mud_gmcp_room.wrongdir`.
- `ev_libs.net.mud_muddisconnect`.
- `ev_to_mud_data_read`, for the lines a client typed.
- mapper: `walk_started` and `goto_started`.
- aliases: `aliases_loaded`, and the post startup event.

## APIs used

The mapper `room.list` (only to see that the mapper is loaded) and the mapper `find` command, run
with `command.run`. The commands `command.line.run`, which sends each hunt command as typed input. The aliases `alias.add`, `alias.get` and `alias.remove`, when that plugin exists.
GMCP `char.status.state` and `room.info.num`.

## MUD output

Made-up lines of the kind the plugin reads:

```text
You are confident that a goblin scout passed through here, heading north.
The trail of a goblin scout is confusing, but you're reasonably sure it headed east.
You are certain that a goblin scout is up from here.
You have no idea what you're doing, but maybe a goblin scout left west?
a goblin scout is here!
You couldn't find a path to goblin from here.
No one in this area by the name 'goblin'.
The oak door is closed.
You open the oak door.
```
