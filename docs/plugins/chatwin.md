---
title: The chatwin Plugin
description: Keep the Aardwolf channels and other chats in the tabs of a web client window
audience:
  - users
  - contributors
tags:
  - aardwolf
  - plugin
  - chatwin
---

# The chatwin Plugin

The `chatwin` plugin keeps the chats of Aardwolf in a web client window, Communication Log, with
one or more tabs. A tab captures the channels and the other chat lines you choose, keeps the last
1000 lines, and counts what you have not read. It is a port of `aard_channels_fiendish.xml`, the
Communication Log miniwindow of the old Aardwolf client package, as it was in the owner-approved
parity list ([#384](https://github.com/endavis/bastproxy-aardwolf/issues/384)).

**Chats are hidden from the main output by `chatecho`.** chatwin depends on the
[chatecho](chatecho.md) plugin, which loads with it. While chatwin is loaded, `chatecho` can hide the
chats chatwin keeps from the main output, and chatwin drops the chats of muted players
([#404](https://github.com/endavis/bastproxy-aardwolf/issues/404)).

## Loading

The plugin id is `plugins.aardwolf.chatwin`:

```text
#bp.core.pluginm.load plugins.aardwolf.chatwin
```

It depends on the events, triggers, settings, commands, colors and web core plugins and on
`plugins.aardwolf.chatecho`, and imports no plugin. It tells chatecho through its API that it
captures chats, and asks it whether a sender is muted. It asks the MUD for the GMCP `Comm 1` module and is not required, so it does not load
until asked.

The commands have underscore names, such as `tab_add`, not the dotted `tab.add`: the core command
parser splits a command at the dot and reads only the third part as the name.

## Behaviour

- **Channels.** Each GMCP `comm.channel` message goes to every tab that captures its channel. A
  channel nobody has seen is added to every tab, captured. Each tab starts with the 51 channels of
  the original, all captured. A channel that no tab captures is still timestamped and written to the
  log file, but kept in no tab.
- **Other chats.** Six triggers catch the lines that start with `Remort Auction:`, `Global Quest:`,
  `INFO:`, `RAIDINFO:`, `CLANINFO:` and `WARFARE:` or `GENOCIDE:` (both are kept as `warfare`). A
  seventh catches remote socials, the lines that start with `*` and a non-space. A remote social is
  kept when the line is one style in normal white, or its first style is dark cyan or bright
  magenta, and it is not one of three known false matches (`*Crash*, the ... smashes open.`, the
  `*CRACK* of a whip.` line and the `*Purchase using 'buy ...'` line). Each trigger is on only while
  some tab captures its chat. Chatecho hides them from the main output when you turn their echo off.
- **Clan donations.** A channel message that starts `CLAN ANNOUNCEMENT: <Name> has donated`, where
  the name is letters only, is dropped unless some tab captures `clan_donations`.
- **Muted senders.** A chat from a player on the chatecho mute list is not stored, even when
  hiding is off.
- **Echo menu.** The window menu ends with one item, Chat Echo settings, which opens the
  chatecho Chat Echo window. Echo All and Echo None are in that window's own menu, and a player is
  muted with the Add player to Mute List item in that window's menu (or its Mutes tab `Add mute`
  link), or with `#bp.aardwolf.chatecho.mute`.
- **Tabs.** A tab has its own captures. Its id is `t1`, `t2` and so on, and never changes or
  repeats when you remove a tab. The label is the name, or the number, and `(N)` after it when
  there are N messages you have not marked read. One tab still has the tab bar. The commands that
  act on a tab take it as an argument, and the menu items ask for it in a dropdown that starts on the
  tab you have open. A tab is named by its id (`t1`) first, then by its name (any case), then by its
  number.
- **Tab menu.** Name This Tab, Remove This Tab and Clear Tab each ask for the tab in a dropdown of
  the tab names (the number for an unnamed tab). Name This Tab also asks for the name, which starts
  on the name of the tab picked in the dropdown (it changes when you pick another tab); leave it
  blank to clear the name. Remove This Tab is greyed out while there is one tab. Add new tab asks
  for an optional name, and the window then shows the new tab. The dropdowns are rebuilt from the
  tabs each time the window is built.
- **Tab Capture Settings.** A submenu with Edit Channel Captures and Edit Non-channel Captures.
  Each opens a dialog with a Tab dropdown, which starts on the tab you have open, and a list of
  tick boxes. The list shows only the keys the picked tab has, ticked as it captures them; both
  change when you pick another tab. OK sets that tab's captures at once with `tab_set_channels` or
  `tab_set_nonchannels`; Cancel runs nothing. The channels are sorted by key and the non-channel
  chats by their label (`INFO:`, `Clan Donations` and so on). A ticked key is on and an unticked key
  is off, so a tick never adds a key the tab lacks; OK on a dialog you did not change changes
  nothing. Other tabs are never touched. OK changes only the keys the dialog showed for that tab,
  which the command finds through the digest it carries (`--listed`): a channel learned while the
  dialog was open keeps its capture. The plugin remembers the last 16 dialogs of each kind; one
  older than that, or opened before a plugin reload, is applied against the whole list of keys
  instead. An unknown key refuses the whole change. The typed commands may name any key of the
  whole list, and then add it to the tab. Needs a web client with multi-select prompts
  (bastproxy-webclient#202) and per-tab lists (bastproxy-webclient#218); a client with only #202
  shows the whole list of keys for every tab, and one with neither skips the item.
- **Limits.** A tab name is at most 128 characters; `tab_name` and `tab_add` refuse a longer one.
  The core limits a dropdown to 64 choices, so only the first 64 tabs are offered by the menu; the
  commands still reach every tab by id, name or number. The capture dialogs list at most 256 keys
  (the core limit of a multi-select), and a dialog item is built only while it takes at most 85
  KiB of the view (a third of its limit); a larger one is replaced by two display-only lines,
  "Edit Channel Captures: too many tabs or channels" and "Type #bp.aardwolf.chatwin.tab_set_channels"
  (the same for the non-channel chats), so the scrollback keeps its room. A key with a line break
  or more than 128 characters is not listed in a dialog; the typed commands still reach it. 64 tabs with the 51 default channels take about
  65 KB (the Edit Channel Captures item, with each tab's own keys), so 64 tabs still fit; 64 tabs
  with 100 keys of 11 characters take about 187 KB and show the typed-command lines. A name shown in a prompt has its line breaks
  replaced and is cut to 128 characters, for a name stored before the limit.
- **Shown tab.** The view always sends `selected`, one tab id for every client, which a client
  applies when it changes. It starts on the first tab, is kept in `tabs.txt` and over a reload, and
  changes only when a tab is added (to the new tab; `tab_add` with the name of an existing tab adds
  none and changes nothing) or when a tab is removed (see below). Renaming, clearing, marking read,
  new messages and removing another tab never move it.
- **Removing the shown tab.** The web client shows the neighbour itself when a removal drops the
  tab a window shows ([webclient #192](https://github.com/endavis/bastproxy-webclient/issues/192)),
  so the plugin does not track which tab each client has open. It only keeps `selected` valid, as
  core refuses a `selected` that names no tab: when the removed tab is the one `selected` names, it
  moves to the tab that took its place (the new last tab when it was last); otherwise `selected` is
  left alone.
- **Timestamp.** The first line of a message gets the time in normal white, in one of seven formats.
  A message of several lines is kept one line each, and a colour that runs over a line break carries
  to the next line.
- **Scrollback.** 1000 lines for each tab, the oldest dropped first. The window is one snapshot that
  the web plugin limits to 256 KiB. When the tabs hold more than fits, with a 16 KiB margin, the oldest
  lines of the largest tab go, until it fits; those lines are gone for good. A tab with long
  lines holds fewer than 1000.
- **Follow the end.** A tab that is scrolled to its bottom stays at the bottom when a message
  arrives, a tab scrolled up keeps its position, and a tab opens at the bottom when it is selected.
  The client does this from the `follow_end` flag of the view; it needs a core with `follow_end`.
- **Log file.** With `log_to_file` on, each message is appended to `ChatLog.txt` in the plugin's
  data directory, before the timestamp is added. With `log_timestamps` on the line starts with the
  timestamp, in `@w`; that `@w` stays when the colour codes are stripped, as in the original. A file
  that reaches `log_file_size` MB is renamed `<epoch>-ChatLog.txt` and a new one starts. A write
  failure is logged as an error.
- **Saved scrollback.** The newest `saved_lines` lines and the unread count of each tab are kept in
  `scrollback.txt` in the plugin's data directory, apart from `tabs.txt`, and loaded when the
  plugin loads, so the chats survive a proxy restart. The file is written by the plugin's save,
  which core runs every 60 seconds, on a clean stop or restart and on a plugin unload or reload,
  and only when something changed. A crash, such as `kill -9`, loses up to about 60 seconds of
  chat; a clean stop loses none. `tab_clear` and `tab_remove` write the file at once. The saved
  lines are those the window shows: the lines the view had to drop to fit the web plugin's limit
  are not saved. Timestamps and colours are saved as stored; a later change of `date_format` does
  not restamp them. A file that cannot be read is renamed `scrollback.txt.corrupt-<time>` and the
  plugin starts with empty tabs; a file of another version is ignored. Lines saved for a tab that
  no longer exists are ignored and dropped at the next save.

## Settings

Changed with `#bp.aardwolf.chatwin.set <name> <value>`, or with the commands below:

| Setting | Default | Meaning |
| :--- | :--- | :--- |
| `date_format` | `[%d %b %H:%M:%S] ` | The timestamp, one of the seven formats; an empty one means none. |
| `log_to_file` | `False` | Write the chats to `ChatLog.txt`. |
| `log_colour_codes` | `True` | Keep the colour codes in the log file. |
| `log_timestamps` | `True` | Put the timestamp in the log file. |
| `log_file_size` | `0` | The size in MB at which the log file is renamed; `0` for never. |
| `saved_lines` | `1000` | The lines of each tab kept over a proxy restart, 0 to 1000; `0` keeps none. The live scrollback stays at 1000 lines. |

The tabs and their captures are kept in `tabs.txt` in the plugin's data directory. The scrollback
and the unread counts are kept in `scrollback.txt`, next to it (see Saved scrollback above), and the
scrollback also survives a reload of the plugin.

## I want to ...

### ... see the chats in a window

Open the `Communication Log` window of the web client. It opens by itself when a chat comes in.
The window menu has two submenus, Timestamp (the timestamp formats) and Logging to File (Enable or
Disable, Log with Color Codes, Log with Timestamps and the split size), then Name This Tab, Tab Capture Settings, Remove
This Tab and Clear Tab, and three actions: add a tab, mark all tabs read and show the settings.

### ... put the clan chats in their own tab

```text
#bp.aardwolf.chatwin.tab_add Clan
#bp.aardwolf.chatwin.tab_channels 1 clantalk off
#bp.aardwolf.chatwin.tab_channels 1 gclan off
#bp.aardwolf.chatwin.tab_channels Clan say off
```

`tab_add` with a name finds the tab of that name when it exists. The first command above makes
tab 2. Both tabs start with every channel on, so turn off in each what it should not keep, one
channel for each command.

### ... pick the channels of a tab from a window

In the window menu, open Tab Capture Settings, then Edit Channel Captures. Pick the tab, tick the
channels it should keep and press OK. For the chats that are not on a channel (INFO:, WARFARE:
and so on) use Edit Non-channel Captures. The same from a command, with the ticked keys after
the tab; a key that starts with `-` goes after a `--`:

```text
#bp.aardwolf.chatwin.tab_set_channels -- Clan clantalk gclan
```

Every channel not named is turned off in that tab, so this is easier from the dialog. When the
window shows "Edit Channel Captures: too many tabs or channels" instead of the dialog, this command
is the way to do it. To change
one channel by hand, use `tab_channels` (below).

### ... see what a tab captures

```text
#bp.aardwolf.chatwin.tab_channels 2
#bp.aardwolf.chatwin.tab_channels 2 clantalk
#bp.aardwolf.chatwin.tab_nonchannels Clan
```

With only a tab, the command lists what it captures; with a channel, it shows that one; with
`on` or `off` after it, it changes it.

### ... stop capturing INFO: lines in every tab

```text
#bp.aardwolf.chatwin.tab_nonchannels 1 info off
```

The keys are `info`, `raidinfo`, `claninfo`, `clan_donations`, `global_quest`, `warfare`,
`remort_auction` and `remote_socials`. When no tab captures one, its trigger goes off.

### ... name, clear or remove a tab

From the window menu, pick Name This Tab, Remove This Tab or Clear Tab and choose the tab. Or with
commands, naming the tab by id, name or number:

```text
#bp.aardwolf.chatwin.tab_name 2 Clan chats
#bp.aardwolf.chatwin.tab_name 2
#bp.aardwolf.chatwin.tab_clear Clan
#bp.aardwolf.chatwin.tab_remove t2
```

A name is trimmed, and an empty one clears it; it is at most 128 characters. The last tab cannot be removed. An unknown tab
answers `CommLog Error 404: Tab not found.`

### ... mark what I have read

```text
#bp.aardwolf.chatwin.tab_read 2
#bp.aardwolf.chatwin.tab_read
```

With no tab, every tab is marked read.

### ... choose the timestamp

```text
#bp.aardwolf.chatwin.timestamp
#bp.aardwolf.chatwin.timestamp 3
#bp.aardwolf.chatwin.timestamp 0
```

With no number the command lists the seven formats, the chosen one with a `*`. `0` is no timestamp.

### ... write the chats to a file

```text
#bp.aardwolf.chatwin.log on
#bp.aardwolf.chatwin.log_colours off
#bp.aardwolf.chatwin.log_timestamps on
#bp.aardwolf.chatwin.log_split 5
```

`log`, `log_colours` and `log_timestamps` flip the switch when you give no `on` or `off`.
`log_split` takes the size in MB, a number; `0` never splits.

### ... keep the chats over a restart

The newest 1000 lines of each tab are kept by default. Keep fewer, or none:

```text
#bp.aardwolf.chatwin.set saved_lines 200
#bp.aardwolf.chatwin.set saved_lines 0
```

The window of a tab keeps showing everything in memory; the setting only limits what is written to
`scrollback.txt`. A change applies at the next save. `tab_clear` removes a tab's saved lines at once.

### ... see the state

```text
#bp.aardwolf.chatwin.show
```

It lists the tabs with their id, name, line and unread counts, the settings, the log path, the saved lines per tab and the path of `scrollback.txt`.

### ... store a line of my own from another plugin

```python
self.api("plugins.aardwolf.chatwin:store")("@Ra note", "Clan")
```

The API is `store(text, tab=None, add_timestamp=True, omit_log=False)`. The text has `@` colour
codes. `tab` is a name, a number or a number as text, and `None` is tab 1. It returns `True` when the
tab exists. An unknown name returns `False` and logs nothing. A number past the last tab returns
`False` too, but the text is already logged, as in the original.

## Web data providers

| Topic | Page path | Kind |
| :--- | :--- | :--- |
| `aardwolf.chatwin.chat` | `/data/aardwolf/chatwin/chat` | view |

The view is a tabs node with the window menu. The provider registers the hints title
`Communication Log`, `open_on_change` true and the empty text `No chats yet`. The tabs node always
carries `selected` (see Shown tab). The tab prompts need a core with the prompt dropdowns
([#1069](https://github.com/endavis/bastproxy/issues/1069),
[#1073](https://github.com/endavis/bastproxy/issues/1073),
[#1077](https://github.com/endavis/bastproxy/issues/1077)) and the tab `selected` node.

## Events

The plugin raises no events. It listens to the GMCP `comm.channel` event and to the changes of its
settings.

## From the original

The original is `aard_channels_fiendish.xml`. What is different:

| In the original | Here |
| :--- | :--- |
| A tab bar with the tabs. | One tab still has the tab bar. |
| The current tab, picked by clicking. | The menu items pick the tab in a dropdown that starts on the tab the client has open (a client that has not clicked a tab is unknown, so it starts on the first). Commands take a `tab` argument (id, name or number); `tab_read` with none marks all read; `store` with none uses tab 1. |
| Menu items Name This Tab, Remove This Tab and Clear Tab act on the current tab, and Name This Tab asks for a name starting on the current name. | The same labels, each asking for the tab in a dropdown; the name field starts on the name of the picked tab. Remove This Tab is greyed out with one tab. A dropdown holds at most 64 tabs. |
| Channels are turned on or off in the original's channel dialogs: Tab Capture Settings, after Name This Tab, with Edit Channel Captures and Edit Non-channel Captures; each lists the current tab's own keys. | The same submenu, position and labels, each dialog with a Tab dropdown (starting on the tab the client shows, else tab 1) and tick boxes, set with one command; Cancel runs nothing. Platform gaps, accepted: a dialog lists at most 256 keys, and a key with a line break or over 128 characters is left out (core prompt limits; the typed `tab_set_channels` and `tab_set_nonchannels` reach them); the dropdown shows at most 64 tabs. A dialog that would take over 85 KiB of the view shows two display-only lines saying why and giving the typed command. The list shows only the picked tab's own keys (core `options`, bastproxy#1098; needs bastproxy-webclient#218, an older client shows every tab's keys), so a tick never adds a key. OK changes only the keys the dialog showed for that tab, and a channel learned meanwhile keeps its default (captured), so there is no refusal. Needs bastproxy-webclient#202 and #218. |
| Add new tab adds a tab and then shows it. | Add new tab asks for an optional name, adds the tab and the window shows it (`selected`). A name over 128 characters is refused. |
| Removing a tab shows the neighbour tab. | The web client shows the neighbour (the tab that took its place, else the new last tab) in a window that showed the removed tab. The plugin moves `selected` there only when it named the removed tab, so the view stays valid. |
| Dialogs, menus with sub menus | Commands under `#bp.aardwolf.chatwin.`: `tab_add`, `tab_remove`, `tab_name`, `tab_clear`, `tab_read`, `tab_channels`, `tab_nonchannels`, `tab_set_channels`, `tab_set_nonchannels`, `timestamp`, `log`, `log_colours`, `log_timestamps`, `log_split` and `show`. The menu has two submenus, Timestamp and Logging to File, then links to commands; toggles carry a check mark. The Enable or Disable item of Logging to File shows the state by its label, as in the original. |
| Dotted command names (`tab.add`, `log.on`) were approved. | Core cannot parse a dotted command name, so the names have an underscore. |
| Unseen tab marker, highlight modes (always, or only when the new message is not shown in the open tab) | A `(N)` count of messages not read, cleared by `tab_read`. The highlight mode setting is dropped with the highlight. |
| `channels_table`, a saved copy of the channels some tab captures | Worked out from the tabs each time, not saved. It behaves the same. |
| `remote_socials` trigger "enabled" in the XML | Gated like the other six: the original's code turns it on and off by the captures at load. |
| Scrollback of 1000 lines in a `TextRect` | 1000 lines, and fewer when the snapshot would pass the web plugin's limit (see Behaviour). |
| Scrollback kept only over a theme reload | Saved to `scrollback.txt` and kept over a proxy restart (owner request, #410), and over a plugin reload. |
| `<World>ChatLog.txt` next to the world file | `ChatLog.txt` in the plugin's data directory. |
| A split renames the log with `os.rename` to `<epoch>-<World>ChatLog.txt`, which fails or replaces an earlier file of the same second, depending on the platform | The split file is `<epoch>-ChatLog.txt`; when that exists the name is `<epoch>-1-ChatLog.txt`, then `-2` and so on. A split never replaces a file (a fix). |
| ColourNote messages for a log error | The same three notes, white on red, sent to the connected clients, and an error in the plugin's log. The command replies keep the original texts. |
| The timestamp note is shown when a format is picked in the menu | The note is the reply of `timestamp`; a change of the `date_format` setting prints none. |
| A window that is always shown | The window opens on the first change (`open_on_change`), as the other windows do. |
| The unseen marker is cleared when its tab is opened | The `(N)` count also counts messages for the tab that is open; the plugin does not know which tab a client has open, so it does not clear the count on it. Follow-up: [#405](https://github.com/endavis/bastproxy-aardwolf/issues/405), blocked by core [#1066](https://github.com/endavis/bastproxy/issues/1066). |
| `getNamedTab` only through the API | `tab_add <name>` with the name of an existing tab reports that tab and adds none. |
| Menu items Echo All, Echo None, Edit Channel Echoes, Edit Non-channel Echoes, Add player to Mute List and Edit Mute List | One item, Chat Echo settings, which opens the Chat Echo window of chatecho. Echo All and Echo None are in that window's menu. Add player to Mute List is in that window's menu too, and its Mutes tab has an Add mute link; both prompt for the player and the minutes. |
| Mute list and echo in the main window | The [chatecho](chatecho.md) plugin. The `#sub` filter is not built. |
| Font, size, window position, size, z-order, title bar, drag selection, URL menu, `chats scroll`, `resetaard` | Not built: the web client draws and owns the window. The window follows new messages (see Follow the end); the user scrolls to the end by hand. |
| `chats show` and `chats hide` | The web client shows and hides its windows. |
| A fixed set of channel keys and a stored `channels_table` per world | The 51 channels of the original, and any channel the MUD sends is added. |

## Known gaps

- There is no per-tab highlight, and the open tab does not clear its unread count, so a message in
  the tab you are reading still counts as unread until you mark it read
  ([#405](https://github.com/endavis/bastproxy-aardwolf/issues/405)).
