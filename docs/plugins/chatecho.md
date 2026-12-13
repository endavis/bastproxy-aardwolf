---
title: The chatecho Plugin
description: Hide chats from the main output while a capture plugin shows them, and mute players
audience:
  - users
  - contributors
tags:
  - aardwolf
  - plugin
  - chatecho
---

# The chatecho Plugin

The `chatecho` plugin decides whether the chats of Aardwolf show in the main output, and keeps a
mute list. It is a port of `aard_chat_echo.xml`, the echo plugin of the old Aardwolf client package
that the Communication Log relied on
([#404](https://github.com/endavis/bastproxy-aardwolf/issues/404)). The [chatwin](chatwin.md)
plugin depends on it, so loading chatwin loads chatecho.

## Loading

The plugin id is `plugins.aardwolf.chatecho`:

```text
#bp.core.pluginm.load plugins.aardwolf.chatecho
```

It depends on the events, triggers, commands and colors core plugins and imports no plugin. It is
not required. It asks the MUD for the GMCP `Comm 1` and `Char 1` modules.

## Behaviour

- **How chats are hidden.** When the character is active the plugin sends the GMCP message
  `gmcpchannels on` and `request char`; the MUD then stops sending chats as text and sends
  `comm.channel` GMCP instead. The plugin echoes each chat to the clients, with the same effect as
  the original's `Simulate`, so triggers see it. `gmcpchannels off` goes out when the plugin
  unloads while connected.
- **Hiding is off until a capture plugin asks.** With no plugin registered through `enable.hiding`
  (chatwin does when it loads), every chat is echoed, muted senders included, and `echo off` is
  refused with a message. Once one is registered, a channel is echoed when its echo is on and its
  sender is not muted. The registration goes when that plugin unloads.
- **Echo format.** The message is split into lines, and a blank line follows unless the GMCP
  `config.compact` is `YES`. The next line from the MUD is then dropped if it is blank (the
  original's `end_gag`). A `\a` in the message stays in the text.
- **Clan donations.** A message that starts `CLAN ANNOUNCEMENT: <Name> has donated`, the name
  letters only, is echoed only when nothing is hidden or the `clan_donations` echo is on.
- **Other chats.** Six triggers match `WARFARE:` or `GENOCIDE:`, `Remort Auction:`,
  `Global Quest:`, `INFO:`, `RAIDINFO:` and `CLANINFO:` lines. A trigger is on only while hiding
  is enabled and the echo of its chat is off; it omits the line, runs after chatwin's capture
  triggers (priority 101) and stops later triggers, as the original did.
- **Writing a note.** While the character is in state 5 (note writing), chats are held. On the next
  `char.status` outside that state they are shown after
  `Replaying all channel messages received while in note writing mode...`.
- **Mutes.** `mute` keeps the name in lower case until removed, or for a number of minutes. A
  timed mute that ran out is dropped when it is next looked at. A mute for `0` minutes ends at
  once. Muting a name again replaces the earlier mute. The list is sorted, names start with a
  capital, and a timed mute shows `about <time>` (`s`, `m`, `h`, `d` or `w`).
- **Ignore hint.** When you type `ig`, `ign`, `igno`, `ignor` or `ignore` (with a name), the line
  goes to the MUD as usual and the plugin watches the answer. If the MUD says
  `You are already ignoring 10 people.`, the plugin suggests muting that player instead. After an
  ignore list, it shows the mute list.
- **The Chat Echo window.** The plugin offers a view, `Chat Echo`, with the tabs Channels,
  Non-channels and Mutes. Each channel and each other chat is a line with its echo, `on` or `off`,
  as a link that turns it the other way: it runs `channels <key> on|off` or
  `nonchannels <key> on|off`, so the session's permissions apply. The Mutes tab lists each mute
  with its time left and an `unmute` link, and an `Add mute` link under the list (shown with or
  without mutes). The window menu has Echo All, Echo None, Add player to Mute List and Clear mute
  list. The menu item and the `Add mute` link ask for a Player and for Minutes (optional; blank
  means forever until removed), then run `mute` with the typed values; Cancel runs nothing. The view is sent again whenever an echo or a mute changes, and the window opens when it
  does. `edit` opens it on a tab. The Communication Log menu has one chatecho item, Chat Echo settings,
  which runs `edit` with no tab. The client follows the tab `edit` selects only
  when the selection changes, so a second `edit channels` after you opened another tab by hand
  does not switch back.
- **Saving.** The echo tables and the mutes are kept in `chatecho.txt` in the plugin's data
  directory. The mutes are saved only while some are left.

Every channel starts with its echo on: `answer`, `auction`, `barter`, `cant`, `chant`, `claninfo`, <!-- codespell:ignore cant -->
`clantalk`, `commune`, `curse`, `dtell`, `ftalk`, `gametalk`, `gclan`, `gossip`, `grapevine`,
`gratz`, `gtell`, `helper`, `immtalk`, `inform`, `lasertag`, `ltalk`, `mafiainfo`, `market`,
`mchat`, `mobsay`, `music`, `newbie`, `pchat`, `pokerinfo`, `ptell`, `question`, `racetalk`,
`rauction`, `restores`, `rp`, `say`, `snewbie`, `spouse`, `tech`, `telepathy`, `tell`, `tiertalk`,
`trivia`, `wangrp`, `wardrums` and `yell`. A channel the MUD sends that is not here is added with
its echo on.

## I want to ...

### ... mute a player

```text
#bp.aardwolf.chatecho.mute Alice
#bp.aardwolf.chatecho.mute Alice 30
#bp.aardwolf.chatecho.unmute Alice
#bp.aardwolf.chatecho.mute
#bp.aardwolf.chatecho.mute_clear
```

In the Chat Echo window, the menu item Add player to Mute List and the `Add mute` link in the
Mutes tab ask for the player and the minutes (blank mutes until removed) and run `mute` with
them.

A name is letters, digits and underscores. With no name `mute` and `unmute` list the mutes. A muted
player is only removed from your channel output, not ignored in the game. The Communication Log
drops the chats of a muted player too.

### ... hide the chats from the main output

```text
#bp.aardwolf.chatecho.echo off
#bp.aardwolf.chatecho.echo on
#bp.aardwolf.chatecho.echo
```

`echo off` works only while a capture plugin such as chatwin is loaded. The command with no
argument lists the echo of each channel. `echo on` and `echo off` do not touch the other chats.

### ... choose which chats show

Open the Chat Echo window and click the `on` or `off` of a chat. From the Communication Log
menu, use Chat Echo settings. The same from the input:

```text
#bp.aardwolf.chatecho.edit channels
#bp.aardwolf.chatecho.edit nonchannels
#bp.aardwolf.chatecho.edit mutes
#bp.aardwolf.chatecho.channels
#bp.aardwolf.chatecho.channels gossip off
#bp.aardwolf.chatecho.nonchannels
#bp.aardwolf.chatecho.nonchannels info off
```

The keys of `nonchannels` are `info`, `raidinfo`, `claninfo`, `clan_donations`, `global_quest`,
`warfare` and `remort_auction`.

## APIs

| API | Meaning |
| :--- | :--- |
| `plugins.aardwolf.chatecho:enable.hiding(enabled, enabler_id)` | Register or drop a plugin that shows the chats itself. |
| `plugins.aardwolf.chatecho:check.if.muted(player)` | `True` when the player is muted; an expired mute is dropped. |

## Events

The plugin raises no events. It listens to the GMCP `comm.channel` and `char.status` events, to the
lines the client sends to the MUD (for `ig`) and to the unload of a plugin.

## From the original

The original is `aard_chat_echo.xml`. What is different:

| In the original | Here |
| :--- | :--- |
| Aliases `chats mute`, `chats unmute`, `chats mute clear`, `chats echo ...` | Commands `mute`, `unmute`, `mute_clear`, `echo`, `channels` and `nonchannels` under `#bp.aardwolf.chatecho.`. A player named `clear` can be muted. |
| Dialogs for `channels` and `nonchannels` | Commands that list, or set one key on or off, and the Chat Echo window. |
| The Edit Channel Echoes, Edit Non-channel Echoes and Edit Mute List dialogs of the channels window | The Chat Echo window, with a link for each echo and each mute. The menu item Chat Echo settings opens it. |
| The Add player to Mute List menu item: an input box for the name, then one for the minutes; Cancel on either does nothing, and blank minutes mute until removed | The menu item Add player to Mute List in the Chat Echo window and the `Add mute` link in its Mutes tab: one prompt with Player and Minutes (optional), then `mute`. Cancel runs nothing. |
| `CallPlugin(..., "enable_hiding", ...)`, `checkIfMuted` | The APIs `enable.hiding` and `check.if.muted`. |
| Usage text with `chats echo custom` and `chats clear mute`, which matched nothing | Not carried over. |
| The refusal of `chats echo off` quotes a Lua call | The third line says a capture plugin such as chatwin must be loaded. |
| `ignoreLimit` trigger on from the start; it fails when its line comes before any `ig` | On only after an `ig`. |
| `aard_req_novisuals_mode` | Not built. |
| Beep sound for `\a` | The `\a` stays in the text; the client decides. |
| Legacy `echo_*` variables, unused | Not built. |
| Plugin state in the world's saved variables | `chatecho.txt` in the plugin's data directory. |
| `Simulate` and trigger groups | A record sent through the client data processing, and a trigger group. |
