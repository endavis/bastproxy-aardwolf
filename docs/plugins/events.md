---
title: The events Plugin
description: Show the Aardwolf quest, campaign and global quest as the tabs of one web client window
audience:
  - users
  - contributors
tags:
  - aardwolf
  - plugin
  - events
---

# The events Plugin

The `events` plugin shows the quest, the campaign and the global quest as the tabs of one web client
window, Events. It replaces the tabbed `events` miniwindow of the old Aardwolf plugins, and takes over
the three windows the [quest](quest.md), [cp](cp.md) and [gq](gq.md) plugins used to offer on their own.

## Loading

The plugin id is `plugins.aardwolf.events`:

```text
#bp.core.pluginm.load plugins.aardwolf.events
```

It loads with `aardwolf` too. It depends on the events, settings, timers and web core plugins and on the
quest, cp and gq plugins. It never imports them: it reads their views through their APIs, by name, and
a plugin that is not loaded gives no tab and `not known` on its Status line. It reads the campaign
and global quest state through `plugins.aardwolf.cp:status.get` and `plugins.aardwolf.gq:status.get`.

## Behaviour

- **Tabs.** The first tab is always Status. The Quest, CP and GQ tabs are there only while that
  activity is on: Quest while the quest status (`plugins.aardwolf.quest:status.get`) is `active` or
  `killed`, CP while the character is on a campaign (`plugins.aardwolf.cp:status.get`, `oncp`) and GQ
  while a global quest is joined (`plugins.aardwolf.gq:status.get`, `joined` 0 or more). The tabs are in order:
  Status, then Quest, then CP and GQ in the order they appeared. The tabs node is always sent, even
  with the Status tab alone, so the window's tab bar does not come and go.
- **Status tab.** Three lines: `Quest:` (`available now`, `next in <time>`, `waiting, time not known`,
  `on a quest`, `target killed, hand it in` or `not known`), `Campaign:` (`on a campaign`, `you can take one
  at this level`, `you can take one in <shtime>`, `you may not take one yet` or `not known`) and
  `GQ:` (`joined GQuest <n>` and `, waiting for it to start`, `declared, can join: GQuest <n>,
  levels <a> to <b>; ...`, `none declared` or `not known`). A plugin that is not loaded gives `not known`.
- **Tab body.** The body of a tab is what the plugin's own view shows: the header lines, the nodes, then the
  footer lines (see the View API of [quest](quest.md#view-api), [cp](cp.md#view-api) and
  [gq](gq.md#view-api)).
- **Tab labels.** Quest: `Quest`, with the time to the next quest while waiting (`Quest: 25 m`),
  `Quest: Comp` once the target is killed, and `Quest Now ` with `Now` in the available colours when a
  quest can be taken. CP: `CP: <mobs left>`. GQ: `GQ: <kills left>`, the sum of the kills left of each mob,
  or `GQ` when the mobs are not known. Times are written as the old plugin did: `<n> w|d|h|m|s`, weeks
  from 6.5 days, days from 23.5 hours, hours from 59.5 minutes, minutes from 59.5 seconds, rounded half
  away from zero, with a `-` for a negative time.
- **Title badge.** The status text the old plugin put in the tab bar is the badge of the window title:
  `Quest: Now`, `Quest: On`, `Event Q:C` (the target is killed) and `Events Q:<time>` while waiting for
  the next quest (`Events Q:-` when the time is not known). While a global quest is declared or joined
  the badge is highlighted, black on the `quest_avail_bg_colour` background, and says `Events` when there is no quest text. When the
  [noexp](noexp.md) plugin is loaded the badge of the campaign view, `NOEXP`, follows it, and the
  campaign view's noexp menu (`Auto noexp` and the noexp state) is the window menu.
- **Selection.** The plugin sends the tab a client should show, and a client applies it only when it
  changes. A tab that was not in the previous build selects itself: a quest taken (or first seen as
  killed), a campaign taken, a global quest joined. With two new at once the first of Quest, CP, GQ
  wins. Nothing counts as new on the plugin's first build, so it selects Status. When the selected
  tab goes away the first open activity tab is selected, else Status. Otherwise the value does not
  change, so a tab the player picked stands, and a quest going from active to killed does not move
  the focus. Known limitation: the plugin cannot see clicks, so when the player picked a tab other than the
  plugin's selected one and that tab goes away, the plugin's value is unchanged and the window falls back to
  the first tab, Status.
- **Refresh.** The plugin builds the view again on `quest_view_changed`, `cp_view_changed` and
  `gq_view_changed`, on a change of its settings, and every 30 seconds (the timer `events_refresh`),
  as the time in the label and badge changes by the minute. It asks the web plugin to push the window
  only when the view differs from the last one it pushed.
- **Window.** The provider is a `view` titled Events that opens on its own when it changes.

## Settings

Changed with `#bp.aardwolf.events.set <name> <value>`:

| Setting | Default | Meaning |
| :--- | :--- | :--- |
| `quest_avail_colour` | `@x000` | Colour code of the foreground of the quest available text. |
| `quest_avail_bg_colour` | `@z001` | Colour code of the background of the quest available text. |
| `cp_mobdead_colour` | `@R` | Colour code of a dead campaign mob. |
| `cp_notlevel_colour` | `@C` | Colour code of a campaign level that is not the current level. |
| `numbermobs` | `False` | Number the mobs of the campaign and the global quest. |

## Web data providers

| Topic | Page path | Kind |
| :--- | :--- | :--- |
| `aardwolf.events.events` | `/data/aardwolf/events/events` | view |

## Changes from the old plugin

The old plugin was the bastmush `events` miniwindow, which drew the tabs of the quest, the campaign and
the global quest. These differences were approved on [#353](https://github.com/endavis/bastproxy-aardwolf/issues/353):

- **Title badge.** The highlight and status text of the miniwindow's tab bar are the badge of the
  window title, like the NOEXP chip of the campaign window, with the same text.
- **No `mev` command.**
- **Campaign tab on taking a campaign.** The old plugin showed the campaign window once, on the
  Questor's "campaign info" tell. The CP tab now appears and is selected when a campaign is taken.
- **Status tab and open-while-active tabs** ([#355](https://github.com/endavis/bastproxy-aardwolf/issues/355)).
  The window has a first tab, Status, and the Quest, CP and GQ tabs exist only while that activity is
  on (see [Tabs](#behaviour)). The tabs node is always sent. The old miniwindow had no Status tab.
- **No `maxtabs` setting**, as there are at most three tabs, and **no `time_colour` setting**, as the
  web palette handles the colour of times.
- **A1, tab text.** The bodies keep the wording and layout of the quest, cp and gq views: the quest
  has Target, Area, Room and a time-left countdown, the campaign a Mob and Location table and a
  countdown, and the global quest its own joined and available lines, instead of the old
  `name (location)` lines and "Time to go" text.
- **A2, killed quest.** A killed quest shows the one line `Quest Complete - Hand it in`, as the old plugin did,
  instead of the target lines and `Target killed`.
- **A3, active quest label.** The label of an active quest is plain `Quest`; the old plugin left the
  stale ` Now ` or the frozen time.
- **A4, selection.** A tab is selected only when the `selected` value of the view changes, which is how
  a client applies it. The old plugin selected the global quest tab on every update and the Quest tab
  every 30 seconds, whatever tab the player had picked.
- **A5, reopening.** The window opens on its own when it changes. While waiting for the next quest the
  label and the badge change by the minute, so a closed window opens again.
- **A6, campaign line.** Off a campaign there is no CP tab; the Status tab's Campaign line says whether
  a campaign can be taken.
- **A7, derived state.** The highlight is on while a global quest is declared or joined, so it is
  cleared when the global quest view goes, even when a quest can be taken, and it stays on for a gquest
  that is declared but not joined, which has no GQ tab. The GQ tab goes as soon as the global
  quest is reset, and a campaign seen in `campaign info` that the plugin was not tracking also
  gets the CP tab, selected. A level gain on a campaign refreshes the CP tab. An unknown time to the next quest shows
  the label `Quest` and the badge `Events Q:-`. The dead mob colour default is `@R`, as in the old
  plugin, where the campaign view used a dim `@D`.
- **A8 to A10, internal.** quest, cp and gq no longer register web providers; they raise
  `quest_view_changed`, `cp_view_changed` and `gq_view_changed` and offer `view.get`. They keep
  `plugins.core.web` in their dependencies.
- **Nothing to request.** The old plugin asked the other plugins for their state when it was enabled;
  the new plugin reads it through their APIs. Quest message 5 of the old broadcast was never sent, so
  there is nothing to port for it.
