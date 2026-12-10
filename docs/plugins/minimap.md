---
title: The minimap Plugin
description: Show the Aardwolf minimap in a web client window
audience:
  - users
  - contributors
tags:
  - aardwolf
  - plugin
  - minimap
---

# The minimap Plugin

The `minimap` plugin captures the map block Aardwolf sends between `<MAPSTART>` and `<MAPEND>` and offers
it to the web client as a window. It is ported from the `minimap` plugin of the old bastproxy.

## Loading

The plugin id is `plugins.aardwolf.minimap`:

```text
#bp.core.pluginm.load plugins.aardwolf.minimap
```

It loads with `aardwolf` too. It depends on the events, triggers, settings, colors and web core plugins and
on [a102](a102.md), which turns the MUD's map tags on.

## Behaviour

- **Map tags.** After load the plugin asks a102 for the `MAPTAGS` option (sent once the character is
  active), so Aardwolf wraps each map in `<MAPSTART>` and `<MAPEND>`. A real unload releases it, which
  turns it off, so a user who had it on before loses it; a reload leaves it on.
- **When a map comes.** Aardwolf sends the block only while automap is on, or after the `map` command.
  With no automap, the window keeps the last map.
- **Capture.** The triggers `minimap_start` and `minimap_end` match `<MAPSTART>` and `<MAPEND>` and turn
  a capturing flag on and off. Between them the plugin reads each line from core's built-in `all` trigger
  (`t_plugins.core.triggers_all`), which is raised for every line the MUD sends. It does not use a regex
  line trigger: the MUD sends a blank map row as a colour code plus spaces, core strips it to an empty
  line, and core raises only the `all` trigger for an empty line. Blank rows are therefore kept, as empty
  lines, and the centring pads them. Each line is kept as colour-coded text, spaces and all; the two tag
  lines are not kept. Outside a map the callback returns at once.
- **Guards.** A new `<MAPSTART>` starts the block again. A block over 60 lines is dropped with a warning,
  as the end tag was lost. A block with no lines keeps the old map. A disconnect drops a block in
  progress and keeps the last map.
- **Centring.** The view pads the map so the player's marker is always the middle line and the middle column, however the map's size or the marker's place
  changes from room to room. The marker is the first `#` drawn in bright magenta (`@M`), as a room's
  own `#` is not; with no magenta `#` it is the first `#` with a non-space neighbour on each side
  (`<#>`, `[#]` or `[#>`). Lines are padded to the widest line, then each side of the marker gets as
  many lines and columns as the larger side, and at least 3 lines, so the view has 7 lines or more. A
  larger map keeps all its content. Columns are measured on the text without colour codes and padding
  sits outside the codes. With no marker the map shows unpadded. Only the view is padded: the stored
  map and the gag are unchanged. The view also asks the window to centre the map (`center` on the
  view root), so the padded block sits in the middle of the window. The window needs a monospace
  font for the marker to line up in the middle.
- **Window.** Each finished map becomes the latest map and raises a provider change, so the window
  updates and opens.

## Settings

Changed with `#bp.aardwolf.minimap.set <name> <value>`:

| Setting | Default | Meaning |
| :--- | :--- | :--- |
| `gag` | `True` | Hide the `<MAPSTART>`, map (blank rows too) and `<MAPEND>` lines from the client. |

With `gag` on, a `map` you type shows the map only in the window, not in the terminal. Turn it off to see
the map in both. The setting takes effect at once.

## Web data providers

The plugin registers one data provider with the core web plugin (`plugins.core.web:web.provider.add`). The
web plugin removes it when this plugin unloads, and `#bp.core.web.status` lists it.

| Topic | Page path | Kind |
| :--- | :--- | :--- |
| `aardwolf.minimap.map` | `/data/aardwolf/minimap/map` | view |

`map` is a view with one text line for each map line, in the colours of the MUD. It is `null`, so a client
shows the empty text, until the first map is seen. The provider registers display hints for socket
clients: the title `Map`, `open_on_change` true and the empty text `No map yet`.

The room name sits in a header band above the map. The band is always two rows tall (`header_rows` 2), even
when the room has no name, so the map does not move when the name appears. A long name wraps within the two
rows, and the name never gives the map a scroll bar. The web client draws the band; its rendering comes from
the webclient.

## Events

The plugin raises no events. It listens to `ev_libs.net.mud_muddisconnect` and to the change of its
`gag` setting.

## Changes from the old plugin

- **Door opens.** The old plugin sent `map` again when a door opened. This one does not, as it would send
  a command on common lines. It could come later as a separate change.
- **Legend and coordinates.** The old plugin showed a legend and the coordinates under the map. This one
  shows the map only.
- **Window.** The map shows in a web client window instead of a miniwindow.
