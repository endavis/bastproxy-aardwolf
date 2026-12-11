---
title: The statwin Plugin
description: Show the Aardwolf character's stats, vitals, worth and current foe from GMCP in a web client window
audience:
  - users
  - contributors
tags:
  - aardwolf
  - plugin
  - statwin
---

# The statwin Plugin

The `statwin` plugin shows the character's stats, vitals, worth and current foe in a web client window,
Statmon. It is a port of the old `aard_statmon_gmcp` miniwindow of the Aardwolf client package. It is
not the tabbed stats window of the bastmush plugin; that one is a separate window, tracked in
[#376](https://github.com/endavis/bastproxy-aardwolf/issues/376).

## Loading

The plugin id is `plugins.aardwolf.statwin`:

```text
#bp.core.pluginm.load plugins.aardwolf.statwin
```

It loads with `aardwolf` too. It depends on the events, settings, commands, colors and web core
plugins and on the [connect](connect.md) plugin, which asks the MUD for the `char` data. It imports no
plugin: it reads the GMCP data the core protocol cache holds, through
`libs.net.protocols:gmcp.value.get` for `char.stats`, `char.maxstats`, `char.vitals`, `char.worth` and
`char.status`.

## Behaviour

- **Placeholder.** Until all five packages are in the cache the window shows two centred lines, `Stats
  will appear ` and `when play begins.`. The window menu is there too.
- **Flat layout (the default).** 23 lines: Str, Int, Wis, Dex, Con and Luk as `Str : [233/110]`, HR and
  DR, a blank line, Train, Prac, Gold, TP and QP, a blank line, Lvl, TNL and Align, a blank line, Hp, Mn
  and Mvs as `Hp  : [5280/5280]`, then the Foe line.
- **Stacked layout.** Set `stacked` to `True` (or use Flip Orientation): 12 lines with the stats on the
  left and Hp, Mn, Mvs, HR and DR on the right, then TNL with Lvl, QP with TP, Align with Gold, Train with
  Prac, and the Foe line.
- **Number widths.** The numbers are padded as the original padded them: `%3d` and `%-3d` for the stats
  and the flat vitals, `%6d` for the stacked vitals, `%5d` for most others and `%7d` for QP. The gold
  has no padding. A value that is a numeric string or a float is taken as Lua does: a string is
  parsed, a float is cut at the point.
- **Gold.** With `commas_in_gold` the gold gets a comma before each group of three digits, keeping the
  sign and the decimals, as the original `commas` did.
- **Foe line.** While fighting: `Foe : (12%) a mountain cyclops`, in red and white, and the colour
  codes of the enemy name are interpreted. Otherwise a dim `Foe :`.
- **Refresh.** The window is built again on a change of any of the five packages, of any setting and
  when the MUD link drops, and the web plugin is told only when the view differs from the last one.
- **Window.** The provider is a `view` titled Statmon. It does not open on its own: open it from the
  window list.

## Settings

Changed with `#bp.aardwolf.statwin.set <name> <value>`; `#bp.aardwolf.statwin.reset` restores them all.

| Setting | Default | Meaning |
| :--- | :--- | :--- |
| `stacked` | `False` | Show the two-column layout. |
| `commas_in_gold` | `False` | Show commas in the gold. |
| `<field>_label_colour` | `@w` | The colour of the label of a field, 19 settings. |
| `<field>_data_colour` | `@W`, gold `@Y` | The colour of the data of a field, 19 settings. |

The fields are `strength`, `intelligence`, `wisdom`, `dexterity`, `constitution`, `luck`, `health`, `mana`, `moves`, `hitroll`, `damroll`, `alignment`, `gold`, `questpoints`, `trivia`, `tnl`, `level`, `trains`, `pracs`. The brackets, the colon and the slash are always `@w`.

`#bp.aardwolf.statwin.colours <labels|data> <code>` sets the label or the data colour of all 19
fields at once, for example `#bp.aardwolf.statwin.colours labels @G`. A code that is not a colour code
changes nothing.

## Web data providers

| Topic | Page path | Kind |
| :--- | :--- | :--- |
| `aardwolf.statwin.stats` | `/data/aardwolf/statwin/stats` | view |

## Menu

- **Flip Orientation** switches `stacked`.
- **Commas in Gold** toggles `commas_in_gold`, shown as checked while it is on.
- **Reset Defaults** runs `#bp.aardwolf.statwin.reset`.

## Changes from the old plugin

The old plugin was the `aard_statmon_gmcp` MUSHclient miniwindow. These differences were approved on
[#387](https://github.com/endavis/bastproxy-aardwolf/issues/387). The tabbed stats window of the
bastmush plugin (Levels, Quests, CPs, GQs and Kills tabs) is a different window, tracked in
[#376](https://github.com/endavis/bastproxy-aardwolf/issues/376).

- **D1. No Change Font.** The web client owns fonts.
- **D2. No Bring To Front or Send To Back.** The web client's window manager does that.
- **D3. Colour menu.** A web menu is flat and has no colour picker, so the per-field colours are 38
  `color` settings (`#bp.aardwolf.statwin.set strength_label_colour @R`), and All Labels and All Data
  are `#bp.aardwolf.statwin.colours labels <code>` and `... data <code>`. The menu has three items,
  without separators or submenus.
- **D4. Aardwolf colour codes.** The RGB colours become `@` codes: labels `@w`, data `@W`, gold `@Y`,
  the dim Foe `@x238`, the brackets `@w`.
- **D5. No auto-resize or size limits.** The client owns the window size.
- **D6. No default position, dragging or lock-down.** The client owns the position.
- **D7. No `resetaard` alias.** `#bp.aardwolf.statwin.reset` resets the settings.
- **D8. Reset Defaults resets the settings only**, not the font or the size.
- **D9. No `TelnetOptionOff(TELOPT_STATMON)` on connect.** The [a102](a102.md) plugin owns the option 102
  toggles.
- **D10. No `request char` on load.** The cache and the connect plugin cover it.
- **D11. The window does not open on its own.** The old window was always shown once installed; open this
  one from the window list.
- **D12. Reload invalidation.** The old `reload` broadcast cleared the page. Here the window is built
  again when the MUD link drops, which gives the placeholder until the data arrives again.
- **D13. A malformed value is no script error.** A missing or non-number value, or an enemy without a
  percent, keeps the last good view and logs one warning (the old plugin raised a Lua error and did not
  redraw). With no good view yet the placeholder shows.
- **D14. Column alignment needs a monospace content font.** The window text is padded with spaces; it
  lines up only while the web client's content font is monospace.
- **D15. A title bar.** The window has the title Statmon; the old window had no title bar.
