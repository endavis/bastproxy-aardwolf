---
title: The setupchar Plugin
description: Track a skill with dtrack and create a private group when an Aardwolf character is first active
audience:
  - users
  - contributors
tags:
  - aardwolf
  - plugin
  - setupchar
---

# The setupchar Plugin

A new Aardwolf character needs the same few commands each login. The `setupchar` plugin sends them
for you when the character is first active: `dtrack skill <skill>` and `group create <Name>! private`.

## Loading

The plugin id is `plugins.aardwolf.setupchar`:

```text
#bp.core.pluginm.load plugins.aardwolf.setupchar
```

It loads with `aardwolf` too. It depends on the events and settings core plugins and on the
[connect plugin](connect.md).

## Behaviour

- **When it runs.** Once each time the character becomes active, not when the plugin loads.
- **dtrack.** It sends `dtrack skill <skill>` with the `skill` setting. An empty `skill` sends nothing.
- **group.** It sends `group create <Name>! private`, with the character name from GMCP
  `char.base.name`. A missing or empty name, or `group` off, sends nothing.
- **Order.** `dtrack` first, then `group`, each exactly once.

## Settings

`skill` is the skill to track, `backstab` by default:

```text
#bp.aardwolf.setupchar.set skill hide
```

Give `""` to track no skill. `group` is on by default; turn it off to create no group:

```text
#bp.aardwolf.setupchar.set group off
```

## Events

The plugin raises no events. It listens to `ev_libs.api_character_active`.
