---
title: The noexp Plugin
description: Track the noexp state and optionally toggle it around levels and campaigns
audience:
  - users
  - contributors
tags:
  - aardwolf
  - plugin
  - noexp
---

# The noexp Plugin

Aardwolf allows one campaign per level. A level gained before a campaign is taken loses that
level's campaign. The `noexp` command holds the character at its level, but it is a toggle, so
typing it blind can turn experience off or on the wrong way.

The `noexp` plugin follows the state from the MUD's own lines, raises an event when it changes, and
exposes it through APIs. With its `auto` setting on it also sends `noexp` after a level and again
when a campaign is taken. It replaces the old MUSHclient `broadcast_noexp` plugin.

## Loading

The plugin id is `plugins.aardwolf.noexp`:

```text
#bp.core.pluginm.load plugins.aardwolf.noexp
```

It depends on the events, settings and triggers core plugins and imports no other plugin. It is not
required, so it does not load until asked.

## Behaviour

- Three triggers, always enabled, follow the state (see [MUD output](#mud-output)). The state is
  on, off or unknown. A line that repeats the state raises no event.
- The state is saved in `noexp.txt` in the plugin's data directory, with a flag saying whether this
  plugin turned noexp on (`byauto`). The state is kept across disconnects and proxy restarts. It is
  unknown only until the first saved state or noexp line, because no GMCP field carries it. A
  disconnect clears only the wait for a reply (see Level gain).
- **Known limit.** If noexp is changed from another client while the proxy is offline, the kept
  state stays wrong until the next noexp line arrives.
- **Level gain.** With `auto` on, a gain of type `level` (not a powerup) while the state is known
  off sends `noexp` once, sets `byauto`, and waits for the reply line before sending anything
  else, so two quick levels never toggle it back off.
- **Campaign start.** The plugin listens to `ev_plugins.aardwolf.cp_mobsorig`, which the cp plugin
  raises once per campaign. With `auto` on, a state known on and `byauto` set, it sends `noexp`
  once to turn experience back on. A noexp the player turned on is left alone. The event can also
  fire at login for a campaign taken elsewhere; the three conditions make that safe.
- `noexp` is never sent while the state is unknown or when `auto` is off. It is one command per
  level or campaign at most, sent straight to the mud.

## MUD output

The triggers match these lines (`TRIGGERS` in `src/aardwolf/noexp/libs/_noexp.py`):

```text
You will no longer receive experience. Happy questing!
You have set your character to receive no experience points!
You will now receive experience. Happy leveling!
```

The first two set the state on, the last sets it off and clears `byauto`.

## Settings, commands and events

| Setting | Default | Meaning |
| :--- | :--- | :--- |
| `auto` | `false` | Turn noexp on after a level and off when a campaign is taken. |

```text
#bp.aardwolf.noexp.set auto true
```

| Event | Raised when | Payload |
| :--- | :--- | :--- |
| `ev_plugins.aardwolf.noexp_changed` | the state changes | `noexp`: True, False or None |

The plugin also raises the core setting event `ev_plugins.aardwolf.noexp_var_auto_modified` when
`auto` changes.

| API | Returns |
| :--- | :--- |
| `plugins.aardwolf.noexp:state.get` | True when noexp is on, False when off, None when unknown |
| `plugins.aardwolf.noexp:auto.get` | True when the `auto` setting is on |

## Campaign window

The [cp](cp.md) campaign view reads both APIs, and the [events](events.md) window carries what it
shows: the `NOEXP` badge while noexp is on, and the menu with the `auto` setting, which switches it.

## Changes from the old plugins

1. The old plugins only displayed a `** NOEXP **` miniwindow. The new plugin can also send `noexp`,
   only when `auto` is on, and only when the state is known.
2. The window lines now live in the menu and badge of the events window, from the cp campaign view,
   instead of a separate miniwindow.
