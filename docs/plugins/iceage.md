---
title: The iceage Plugin
description: Raise events when an Aardwolf Ice Age approaches or passes or the MUD is about to reboot
audience:
  - users
  - contributors
tags:
  - aardwolf
  - plugin
  - iceage
---

# The iceage Plugin

Aardwolf announces an Ice Age and a reboot with countdown lines, and ends an Ice Age with a line of
its own. The `iceage` plugin raises an event for each of those lines; the countdown events carry the
minutes left. It is ported from the `iceage` plugin of the old bastproxy.

## Loading

The plugin id is `plugins.aardwolf.iceage`:

```text
#bp.core.pluginm.load plugins.aardwolf.iceage
```

It loads with `aardwolf` too. It depends on the events and triggers core plugins only. It has no
settings.

## Behaviour

Three triggers are always on:

- `iceage` matches `    << WARNING: An Ice Age Approaches - 5 minutes. See 'Help Ice Age' >>` (also
  `1 minute`).
- `reboot` matches `INFO: Aardwolf will Reboot in 3 minutes.` and the form with a reason, such as
  `INFO: Aardwolf will reboot for a code update in 10 minutes.` The reason is not captured.
- `passed` matches `        << As the ice age passes, life starts to return to normal. >>`. The
  regex is anchored at both ends, so a player quoting the line on a channel does not match.

Each countdown line raises one event with the minutes as an int, and logs a debug line such as
`Ice Age imminent: 5 minutes`. A match without a valid minutes value raises nothing. The passed line
raises one event with no arguments and logs `Ice Age passed`.

## Events

- `ev_plugins.aardwolf.iceage_iceage`: an Ice Age countdown line. Argument `minutes`.
- `ev_plugins.aardwolf.iceage_reboot`: a reboot countdown line. Argument `minutes`.
- `ev_plugins.aardwolf.iceage_passed`: the line that ends an Ice Age. No arguments.

### Example: react when an Ice Age passes

```python
from bastproxy.libs.logger import get_logger
from bastproxy.plugins._baseplugin import BasePlugin
from bastproxy.plugins.core.events import RegisterToEvent


class MyPlugin(BasePlugin):
    """Do something when an Ice Age ends."""

    @RegisterToEvent(event_name="ev_plugins.aardwolf.iceage_passed")
    def _eventcb_iceage_passed(self) -> None:
        """The Ice Age is over."""
        get_logger(self.plugin_id).info("the ice age is over")
```

## Commands

The plugin has no commands.

## Changes from the old plugin

1. **Event names.** `aard_iceage` and `aard_reboot` are now `ev_plugins.aardwolf.iceage_iceage` and
   `ev_plugins.aardwolf.iceage_reboot`. Nothing in this repository listened to the old names.
2. **Minutes in the events.** Both events were raised with `{}` and dropped the captured minutes.
   They now carry `minutes` (int).
3. **Reboot regex group.** The minutes were group 2 because `(.* )?` was group 1, so code reading the
   first group got the reason text or None. The port uses a named group `(?P<minutes>\d+)`.
4. **Empty number.** `\d*` matched an empty number, which is a `ValueError` with an int argtype in
   the core. The port uses `\d+`.
5. **Declared events.** The events were undeclared. They are now added with descriptions.
6. **Echoes.** The `send.msg` echoes are debug log lines that include the minutes.
7. **Docstring.** The class docstring said "quest events"; it no longer does.
8. **Loading.** `AUTOLOAD = False` is now `PLUGIN_REQUIRED = False`.
9. **New event.** `ev_plugins.aardwolf.iceage_passed` is raised when an Ice Age ends. The old
   `broadcast_state` trigger was written for `**      As the ice age passes, life starts to return to
   normal.      **`; Aardwolf no longer sends that line, so the port matches the current wording
   only.
10. **Countdown wording.** The countdown regex is unchanged and still fits the current lines.

## Parity with `Bast/broadcast_state.xml`

| Original behaviour | Port | Class |
| :--- | :--- | :--- |
| Trigger `iceage`: broadcast 2, `iceage` | `iceage` raises `ev_plugins.aardwolf.iceage_passed`; current wording | mechanism swap, wording approved |
| `char.status` with state 3, not yet active: broadcast 1, `firstactive`, after 1 second | `connect`, see below | ported earlier, differs |
| Trigger `reconnect`: already active, no `firstactive` | first active fires again | behaviour choice, approved |
| `OnPluginDisconnect`: `firstactive = false` | `connect` resets on a MUD disconnect | same |
| Command prefix `bstate`, helper commands | core's plugin commands | mechanism swap |

`connect` was ported before, from the old bastproxy, and differs from `broadcast_state` in more than the
reconnect: it also waits for the character, room and quest data, sends `look` and `map`, and sets the
character-active flag without the 1 second delay. This is unchanged here.

The reconnect difference is recorded in [connect](connect.md#from-the-old-plugin). The `moons`
plugin will use the passed event ([issue 450](https://github.com/endavis/bastproxy-aardwolf/issues/450)).

## Known gaps

- The countdown lines are matched on any channel prefix, so a player can spoof one by typing it on a
  channel. The passed line is anchored and does not have this gap.
- The ice age wording (countdown and passed lines) was checked against a live log on 2026-12-30. The
  reboot wording was not.
