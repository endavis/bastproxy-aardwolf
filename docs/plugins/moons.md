---
title: The moons Plugin
description: Track the three moons of Aardwolf and show their timers in a web client window
audience:
  - users
  - contributors
tags:
  - aardwolf
  - plugin
  - moons
---

# The moons Plugin

The `moons` plugin follows the black, grey and white moons of Aardwolf, works out when all three are up
together (a union), and shows the three moons and the next union in a web client window. It is ported from
`miniwin_moons.xml` of the old Aardwolf plugins (`miniwin_moonbot`).

## Loading

The plugin id is `plugins.aardwolf.moons`:

```text
#bp.core.pluginm.load plugins.aardwolf.moons
```

It loads with `aardwolf` too. It depends on the events, triggers, settings, commands, colors and web core
plugins and on [connect](connect.md) and [iceage](iceage.md), which raises the event the moons listen to for an ice age. It has no API.

## Behaviour

- **The model.** The black moon has a 48 tick cycle and is up for 13 ticks, grey 28 and 8, white 60 and 16. These are the values measured on the current Aardwolf, not the original's (50/13, 30/8, 65/17); the owner approved the change ([#380 comment](https://github.com/endavis/bastproxy-aardwolf/issues/380#issuecomment-7788774049)).
  A moon is up while its position is below its ticks up. A position is nothing until the plugin has seen the
  moon rise or fall; `0` is a known position.
- **Two lines teach the position.** `You see the <moon> moon rise in the <east|west>.` puts the moon at 0;
  `You notice the <moon> moon starting to fall to the <east|west>.` puts it at its last tick up. When a moon is known
  and the line says it is elsewhere, the plugin tells the clients `moonbot: lost the <moon> moon, had to
  reset` and takes the position of the line. Aardwolf's current wording differs from the original's (`rising in the`, `falling to the`, and the
  original's unescaped final `.`), so both regexes match the current lines only, with the final `.` escaped
  (owner-approved, [#380 comment](https://github.com/endavis/bastproxy-aardwolf/issues/380#issuecomment-7788164834)). The original's wording no longer matches.
- **Ticks.** The plugin asks for the GMCP `Comm` module (`Comm 1`) and listens to the `comm.tick` event
  (`ev_libs.net.mud_gmcp_comm.tick`). Each tick moves the known moons one position on, then steps the
  countdown to the next union. A rise or fall line that moves a moon clears the countdown, so the next tick
  recomputes it ([#380 comment](https://github.com/endavis/bastproxy-aardwolf/issues/380#issuecomment-7788822923)). While the moons are up, each tick tells the clients `Three moons are up for N
  ticks!` (N is the ticks left) and redraws the window.
- **The window.** Three rows, Black, Grey and White, with no label (each has a tooltip naming the moon):
  `[`, `plotlength + 1` cells and `]`. A cell is an `O` in the colour of the moon where it is up, a `.`
  where it is down. Where all three are up the `O` has the three-moons colour, and the background colour when
  set, in all three rows. Under them one line:
  `3 moons are up for D ticks (T)!!` when the union is now, otherwise
  `Next Union in O ticks (T) for D ticks (T).`. A tick is 30 seconds; T is `y d h m s` joined with `:`,
  the seconds left out when zero. The window title bar shows a badge, `Moons: D` while the union is up
  (in the union colours) or `Moons: O-D`. Until all three moons are known the window shows
  `The cycle of one or more moons is unknown.`. The window opens the first time it has data (the
  `open_on_first_view` hint); after that the user's shown or hidden state stands.
- **State.** The positions and the countdown are kept over a plugin reload. A proxy restart or a new
  connection to the MUD forgets them, as the original did.
- **Ice age.** An ice age puts the three moons back at the start of their cycles. When the iceage plugin
  raises `ev_plugins.aardwolf.iceage_passed`, the plugin puts every moon at 0, also one whose position was
  unknown, clears the countdown (the next tick moves the moons to 1 and computes it again), redraws the window
  and tells the clients `moonbot: the ice age reset the moons`, once. The proxy keeps its MUD connection
  through an ice age, so the reset on a new connection does not run; the positions are not forgotten but set
  to 0 ([#450](https://github.com/endavis/bastproxy-aardwolf/issues/450)).
- **Reset.** `mreset`, and a new connection to the MUD, forget the positions and the countdown, empty the
  window and tell the clients `Moonbot reset`. The window is not hidden.

## Commands

Run as `#bp.aardwolf.moons.<name>`; the original's prefix was `mb`.

| Command | Meaning |
| :--- | :--- |
| `plot` | One line per moon, `[O..] name`, or the unknown text. |
| `union` | The offset and the duration of the next union, separated by a tab, or `nil` and `nil`. |
| `print` | The position of each moon: `Black=<n\|nil> Grey=.. White=..`. |
| `report [channel]` | Send the union line to a channel of the MUD; the `reportchan` setting without an argument. Nothing is sent while a moon is unknown, and nothing is printed after a send, as in the original. |
| `mreset` | Forget the moons and empty the window. |
| `defaults` | Put the colours, `plotlength` and `reportchan` back to their defaults (the window menu's Reset). |
| `show`, `hide`, `toggle` | Show, hide or toggle the Moons window in every connected web client. |
| `shade [on\|off]` | Shade the window, unshade it, or toggle it. |
| `position <anchor>` | Move the window to `top_left`, `top`, `top_right`, `left`, `center`, `right`, `bottom_left`, `bottom` or `bottom_right`. |
| `maxlines <n>` | Set the number of lines the window keeps, 0 to 1000. |

The window commands go through the web plugin's `web.window.action.send`, so they act on every connected
client and a view-only session cannot run them. A bad anchor or number is refused with a message and nothing
is sent.

Every plugin also has `set`, `help` and the other base commands.

## Settings

Changed with `#bp.aardwolf.moons.set <name> <value>`. A change redraws the window.

| Setting | Default | Meaning |
| :--- | :--- | :--- |
| `plotlength` | `66` | Cells of the plot are `plotlength + 1`; 0 to 80. |
| `reportchan` | `gt` | The channel `report` uses with no argument. |
| `black_colour` | `@x017` | The colour of the black moon. |
| `grey_colour` | `@x242` | The colour of the grey moon. |
| `white_colour` | `@W` | The colour of the white moon. |
| `three_colour` | `@G` | The colour of the union cells, the union line and the badge. |
| `three_bg_colour` | empty | A background code, `@z000` to `@z255`, for the union cells; empty for none. |

A colour is one foreground code: `@` and one of `krgybmcwDRGYBMCW`, or `@x000` to `@x255`.

## The window menu

The menu has 25 entries, counting the submenu heads (core allows 32):

- **Colours.** Black, Grey, White and Three moons each open a colour picker prefilled with the current code
  and run `set`. Three moons background asks for a background code (`@z000` to `@z255`); the Reset item, or `defaults`, clears it.
- **Commands.** `plot`, `union`, `print`, `report`, report to channel (asks for the channel) and `mreset`.
- **Toggle.** Title bar, Tab line, Resize hotspots, Lock, Shade and Shade with header. These act on the window
  in the client and send nothing to the proxy.
- **Other.** Position... (a dropdown of the nine anchors) and Max lines... (a text field, 0 to 1000; core has no number field, and the plugin cannot read the client's current value, so there is no default). These run
  `position` and `maxlines`.
- **Reset** runs `defaults`, and **Help** runs the plugin's `help`.

The client adds its own Font, Layer (front and back), Appearance and Copy text items to every window.

## Web data providers

| Topic | Page path | Kind |
| :--- | :--- | :--- |
| `aardwolf.moons.window` | `/data/aardwolf/moons/window` | view |

The hints are the title `Moons` and `open_on_first_view` true.

## Events

The plugin raises no events. It listens to the GMCP `comm.tick` event, to `ev_libs.net.mud_mudconnect`, to
`ev_plugins.aardwolf.iceage_passed` (an ice age ended: the moons go to 0) and to
the change of `plotlength` and of the colour settings.

## From the original

The original is `Bast/miniwin_moons.xml`, with `lua/miniwin.lua`, `lua/pluginhelper.lua` and
`lua/phelpobject.lua`. Classes: **same** is the same behaviour, **swap** the same action from another place,
**choice** a behaviour the owner chose, **gap** something the platform cannot do, and **drop** something
not built, approved by the owner. A row marked "owner-approved" was approved on issue #380 on
2026-12-16.

| # | In the original | Here | Class |
| :-- | :-- | :-- | :-- |
| 1 | Moons black 50/13, grey 30/8, white 65/17; up when `(now+i) % cycle < up` | black 48/13, grey 28/8, white 60/16, measured on the current Aardwolf (owner-approved, [#380 comment](https://github.com/endavis/bastproxy-aardwolf/issues/380#issuecomment-7788774049)); same up test | swap |
| 2 | Trigger `moonsetting`: unknown moon set to `up-1`, redraw; regex `^You notice the (black\|grey\|white) moon falling to the (ea\|we)st.$` | `_trigger_set`; regex `^You notice the (black\|grey\|white) moon starting to fall to the (ea\|we)st\.$` (Aardwolf's current wording, owner-approved, [#380 comment](https://github.com/endavis/bastproxy-aardwolf/issues/380#issuecomment-7788164834)) | swap |
| 3 | `moonsetting` when already `up-1`: no change, no redraw | same | same |
| 4 | `moonsetting` mismatch: `up-1`, print `moonbot: lost the <moon> moon, had to reset`, redraw | same; the text is a note to the clients | swap |
| 5 | Trigger `moonrising`: unknown moon set to 0, redraw; regex `^You see the (black\|grey\|white) moon rising in the (ea\|we)st.$` | `_trigger_rise`; regex `^You see the (black\|grey\|white) moon rise in the (ea\|we)st\.$` (Aardwolf's current wording, owner-approved, [#380 comment](https://github.com/endavis/bastproxy-aardwolf/issues/380#issuecomment-7788164834)) | swap |
| 6 | `moonrising` with the moon at 0: no change | same | same |
| 7 | `moonrising` mismatch: 0, the lost message, redraw | same; a note | swap |
| 8 | The triggers never touch the countdown (stale until the run ends) | a trigger that moves a moon (a first-time set and a lost-moon reset included) clears the countdown; the next tick recomputes it, so the note agrees with the window (owner-approved, replaces Q9, [#380 comment](https://github.com/endavis/bastproxy-aardwolf/issues/380#issuecomment-7788822923)). A trigger that changes nothing leaves it | choice |
| 9 | `OnPluginBroadcast` of the GMCP handler with `comm.tick` | event `ev_libs.net.mud_gmcp_comm.tick`, `Comm 1` asked for | swap |
| 10 | `ontick`: each known moon `(now+1) % cycle`, before the countdown | `advance` | same |
| 11 | countdown nil: `nextunion()`, note when `countdown == 0 and dur > 0`; nil while a moon is unknown | `step_countdown` | same |
| 12 | countdown 0: `dur-1`, else `countdown-1` | same | same |
| 13 | after that: note `Three moons are up for N ticks!` while `countdown == 0 and dur > 0` | same | same |
| 14 | `dur == 0`: recompute `nextunion()` | same | same |
| 15 | The note: lime on black, `DoAfterSpecial(.1, ...)` | a client note, `@G`, sent at once | swap |
| 16 | Redraw on every tick | a provider change on every tick and trigger change | same |
| 17 | `nextunion`: nil, nil with a moon unknown; the first tick all three are up; the run length | `next_union` | same |
| 18 | Nothing drawn (the old window stays) until all three moons are known | the window shows the empty-state line (owner-approved) | choice |
| 19 | Plot: `plotlength+1` columns, `[`, cells, `]` | `build_plot_lines` | same |
| 20 | Row order is Lua `pairs()` order (the window and the `plot` command) | Black, Grey, White; in the window with no label and a tooltip naming the moon (owner-approved) | choice |
| 21 | Cell `O` in `<moon>_colour`; `.` in the window text colour (gold) | `O` in the setting's `@` code; `.` in `@x220` | swap |
| 22 | The union column: `three_colour` text and `three_bg_colour` background on all three rows | same; an empty background code is no background | same |
| 23 | Last line, union now: `3 moons are up for D ticks (T)!!` in `three_colour` | `union_line` | same |
| 24 | Last line otherwise: `Next Union in O ticks (T) for D ticks (T).` | same | same |
| 25 | `convert_ticks`: 30 seconds a tick, `y d h m s` joined with `:`, no zero seconds, 0 ticks is empty | `convert_ticks` in the libs | same |
| 26 | Tab bar text `Moons: D` or `Moons: O-D`, with colours | the title-bar badge, same text and colours | swap |
| 27 | The first `addtab` shows the window once | the `open_on_first_view` hint | swap |
| 28 | Reset hides the window | the window is emptied, not hidden (owner-approved) | choice |
| 29 | `mb plot` | `plot` | swap |
| 30 | `mb union` | `union` | swap |
| 31 | `mb print` | `print` | swap |
| 32 | `mb report [chan]`, `SendNoEcho` | `report [channel]`, sent straight to the MUD | swap |
| 33 | `mb mreset`: all nil, countdown nil, window hidden, `Moonbot reset` in orange | `mreset`: window emptied, not hidden | swap |
| 34 | `OnPluginConnect` runs the reset; no disconnect handler | `ev_libs.net.mud_mudconnect` runs it; no disconnect handler | same |
| 35 | A plugin reload loses the state | the state is kept over a reload (owner-approved) | choice |
| 36 | Setting `plotlength` 0..80, default 66 | same | same |
| 37 | Setting `reportchan`, default `gt` | same | same |
| 38 | Colour settings `midnightblue`, `white`, `dimgray`, `lime`, background = window background | `@x017`, `@W`, `@x242`, `@G`, empty; changed with `set` or the Colours menu | swap |
| 39 | A dialog picks a colour | a prompt field of the `colour` kind, prefilled with the current code; the background setting stays a text field | swap |
| 40 | Window menu Font: set font, bigger, smaller, default; the `fonts` command | the web client's own per-window Font menu; no command | swap |
| 41 | Window menu Toggle and Other submenus | Toggle: six window-action items. Other: Position... and Max lines... as commands that send the window action | swap |
| 41a | Other: Bring to Front, Send to Back; the `front` and `back` commands | not built; the client's Layer menu covers them (owner-approved) | drop |
| 41b | Other: Max tabs | not built; the Moons window has one tab (owner-approved) | drop |
| 42 | Reset All, Reset Size, Reset Position | one Reset item (colours, `plotlength`, `reportchan`); size and position stay with the client (owner-approved) | choice |
| 44 | Copy Text to Clipboard | the client's own Copy text item | swap |
| 45 | The window colour settings (background, text, borders, gradients, tabs, buttons, header, footer) | the client's Appearance dialog | swap |
| 46 | Title-bar buttons, drag, resize hotspots, scroll bar, one tab `default` | the client owns the window | swap |
| 47 | Commands `show`, `hide`, `toggle`, `shade` | the same commands, through the window action API | swap |
| 47a | Commands `snapshot` and `info` | not built, with no replacement: the client owns window state and has no image export (owner-approved) | drop |
| 48 | Help in the window and plugin menus | the Help item runs the plugin's `help` | swap |
| 49 | Plugin menu Commands: plot, union, print, report, mreset | the Commands submenu, same names | swap |
| 50 | Plugin menu `report` with no channel | an item that runs `report`, and a second that asks for the channel (owner-approved) | choice |
| 51 | Plugin menu Commands: debug, save, showvars, showevents, objects, windows | the core plugin commands only, no menu items (owner-approved) | drop |
| 52 | Plugin Colour, Ignore Broadcast Settings, Show events, Plugin Command; Restore Plugin Defaults | not built; Restore Plugin Defaults is the Reset item (owner-approved) | drop |
| 53 | Command prefix `mb` | `#bp.aardwolf.moons.` | swap |
| 54 | none | commands `position` and `maxlines`, for the Other submenu (owner-approved) | swap |
| 55 | the original's window defaults: `windowpos` 4, `header_height` 0 | the client owns the position and the header (rows 42 and 46) | swap |
| 56 | the lost-moon text `moonbot: lost the`, moon, `moon, had to reset` joined by Lua `print` with tabs | the same words joined with spaces | swap |
| 57 | Nothing on an ice age; the moons keep counting from the old positions | the `ev_plugins.aardwolf.iceage_passed` event puts the moons at 0, clears the countdown, redraws and notes `moonbot: the ice age reset the moons` (owner-approved on 2026-12-30, [#450](https://github.com/endavis/bastproxy-aardwolf/issues/450)) | choice |

Aardwolf sends `comm.tick` about every 30 seconds after `Comm 1`, checked against a live log on 2026-12-30.
