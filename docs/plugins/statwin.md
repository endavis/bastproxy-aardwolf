---
title: The statwin Plugin
description: Show the Aardwolf character's stats and its recent levels, quests, campaigns, global quests and kills in a Stats web client window
audience:
  - users
  - contributors
tags:
  - aardwolf
  - plugin
  - statwin
---

# The statwin Plugin

The `statwin` plugin shows the character's stats in one web client window, Stats, with six tabs:
Stats, Levels, Quests, CPs, GQs and Kills. The Stats tab comes from GMCP. The other five show the
totals and the last few rows of what the [statdb plugin](statdb.md) saved. It is a port of the
Stats miniwindow of the old `miniwin_stats` plugin (version 6.1) of the bastmush package, which
replaces the closed Statmon window request
([#387](https://github.com/endavis/bastproxy-aardwolf/issues/387)) as the only stats window.

## Loading

The plugin id is `plugins.aardwolf.statwin`:

```text
#bp.core.pluginm.load plugins.aardwolf.statwin
```

It depends on the events, settings, commands, colors and web core plugins and on the
[connect](connect.md) plugin, which asks the MUD for the `char` data. It does not depend on statdb,
as the old plugin ran without StatDB too: with no statdb the window shows the Stats tab alone. It
imports no plugin. It reads the GMCP data the core protocol cache holds, through
`libs.net.protocols:gmcp.value.get` for `char.vitals`, `char.stats`, `char.maxstats`, `char.worth`,
`char.status` and `char.base`, and the database through the statdb API
`plugins.aardwolf.statdb:stats.select`, after it checks with `libs.api:api.exists` that the API is
there. It is not required, so it does not load until asked.

## The tabs

The text is padded with spaces to the fixed widths of the original, 44 characters wide, so it lines
up only while the web client's content font is monospace. The tabs are always in this order, and a
tab that has nothing to show is left out.

- **Stats.** Twelve lines, from GMCP. Strength, Intelligence, Wisdom, Dexterity, Constitution and
  Luck as `current/max`, three wide; on the right HP, Mana and Moves as `current/max` as wide as the
  maximum, then Saves, HR and DR as wide as the value. The Total line adds the six stats and their
  maximums (four wide) with the alignment on the right: red when the alignment is -875 or lower,
  yellow when it is 875 or higher. Then Trains with Pracs, XP to Level with Level, QP with TP, Gold
  and Bank.
- **Levels.** Shown when more than one level, or a powerup, was saved. A table of Levels and Pups:
  the totals, the average trains (trains, bonus trains, blessing trains and all of them), the
  practices and the average time. Then the last N levels and powerups, newest first, with the
  level, trains, bonus and blessing trains, practices, hit points, mana, moves and the six stat
  bonuses.
- **Quests.** Shown when a quest was completed. The quests done and failed, the quest points in
  total and per quest by kind (quest, MCCP, lucky, tier, PK, HC), the gold, the average time and the
  bonus rewards. Then the last N quests, with the quest points by kind, `D` for a double and `E` for
  a blessing, the total, trivia points, trains, practices, gold, level and the time.
- **CPs.** Shown when a campaign was completed. The campaigns done and failed, the quest points,
  gold and time, and the bonus rewards. Then the last N campaigns with the level, quest points,
  trivia points, trains, practices, gold, the number of mobs and the time.
- **GQs.** Shown when a global quest was saved. The global quests won and lost, the quest points
  overall, and what the won and the lost ones gave. Then the last N global quests with the level,
  quest points for winning and from mobs, trivia points, trains, practices, gold, the number of
  mobs and the time. The `A`, `W` and `L` of the title are links that show all, only the won, or
  only the lost global quests; the chosen one is marked lime, but the web client draws links in its link colour, so the chosen letter shows bold.
- **Kills.** Shown when a mob kill was saved. The number of kills, the mobs with rare, bonus and
  blessing experience, the experience, gold, trivia points and insta-kills in total and per kill.
  Then the last N kills with the level, the mob name (the first 18 characters), the experience (red
  when the kill gave none), `D` and `E` for the other experience, trivia points, the insta-kill
  letter (`V` vorpal, `B` banishment, `A` assassinate, `S` slit, `D` deathblow, `I` disintegrate) and
  the gold.

### Hints, rows and the mob lists

The hints of the old plugin are hover tooltips. Each column header, and each cell of a last-N row
that had a hint in the original, shows it when the pointer rests on it, in the words of the original.
This needs bastproxy core `60024b2e` or later and a web client with
[#162](https://github.com/endavis/bastproxy-webclient/issues/162). A client that does not know
tooltips shows the same lines without them.

A last-N row is a plain line. Only the rows of the CPs and GQs tabs expand: the line is the row, and
the list of the mobs (name and where) is under it, in place of the old popup window.

| Tab | Tooltip on a cell of a row |
| :--- | :--- |
| Levels | BT: the bonus, blessing and battle-learn trains; Time: when the level started |
| Quests | The mob, room and area on the cells that had it; DBL: double or blessing; TL: how the total adds up; Time: started and finished |
| CPs | Time: started and finished |
| GQs | Time: started and finished; the `A`, `W` and `L` of the title: what each shows |
| Kills | Level, the full mob name, how the experience adds up, the other experience, trivia mob, the insta-kill and gold |

## What rebuilds the window

- **The Stats tab** is built again on a change of any of the six GMCP `char` packages. Until all six
  are in the cache the window shows two centred lines, `Stats will appear ` and `when play begins.`.
  When the MUD link drops, the Stats tab shows those lines again and the other tabs stay. The web
  plugin is told only when the view differs from the last one.
- **The database tabs** are built again when statdb saves their event, in this table, and on each
  GMCP `char` event, on load and whenever the view is asked for, for a tab that is not built yet. So
  loading the plugin mid-session, with the GMCP data already cached, shows every tab at once, and so
  does statdb loading after this plugin (its `ev_plugins.aardwolf.statdb_loaded` event). A tab is
  built only when the database has the rows it needs; otherwise the tab it has stays.

| Tab | Events |
| :--- | :--- |
| Levels | `level_gain` |
| Quests | `quest_comp`, `quest_failed` |
| CPs | `cp_comp`, `cp_failed` |
| GQs | `gq_won`, `gq_completed`, `gq_done` |
| Kills | `mobk_kill` |

The events are `ev_plugins.aardwolf.<name>`. The plugin listens at priority 90, after the statdb
callbacks that save the same event (priority 50), so the rows are in the database when the tab is
built. The old plugin waited 0.2 seconds for the same reason.

A malformed GMCP value (a missing or non-numeric number) keeps the last good Stats tab and logs one
warning until good data comes again. A database error keeps the tab it has and logs one warning until
a tab is built again.

## Settings

Changed with `#bp.aardwolf.statwin.set <name> <value>`; `#bp.aardwolf.statwin.reset` restores them
all. The plugin has no other commands.

| Setting | Default | Meaning |
| :--- | :--- | :--- |
| `maxitems` | `5` | The number of last items to show for each tab, 1 to 50. Every tab that is built is built again. |
| `showwhichgqs` | `1` | Which global quests the GQs tab lists: 1 all, 2 won, 3 lost. The `A`, `W` and `L` links set it. |

## Web data providers

| Topic | Page path | Kind |
| :--- | :--- | :--- |
| `aardwolf.statwin.stats` | `/data/aardwolf/statwin/stats` | view |

The provider is a `view` titled Stats. It does not open on its own: open it from the window list.

## Changes from the old plugin

The old plugin was the `miniwin_stats` MUSHclient miniwindow. These differences were approved on
[#376](https://github.com/endavis/bastproxy-aardwolf/issues/376). The Foe line of the Statmon
window of the Aardwolf package ([#387](https://github.com/endavis/bastproxy-aardwolf/issues/387)) is
not added.

- **D1. Hints are tooltips.** MUSHclient showed a hint when the pointer rested on a cell; the web
  view shows a tooltip on the same cells, in the words of the original. A time shows the started
  and finished times on two lines. The `A`, `W` and `L` of the GQs title are links with their hint
  as a tooltip.
- **D2. The mob popups are expandable rows.** The popup the old plugin showed on mouse-over of the
  Mobs or MB cell is the body of the CP or GQ row, opened by a click, so those two headers say
  "Expand the row to see the mobs" instead of "Mouseover this column for a popup with the mobs". The
  Info popup window, its click-to-keep behaviour and the cache of the mobs are gone; the mobs are
  read when the tab is built.
- **D3. Colours are `@` codes.** lightseagreen is `@x037`, lime `@G`, white `@W`, red `@R`, yellow
  `@Y`, the Level value `@G`, gold `@x220` and the default text `@x253`.
- **D4. A campaign with no mob rows shows 0 mobs.** The old plugin raised a script error and did not
  build the tab.
- **D5. The time of a level is the gap to the next row.** Statdb writes `finishtime` -1, so the old
  Ave Time would have been NULL and `convert_time(nil)` an error. The time of a level or powerup, in
  the table and in the Time column, is from its start to the start of the next row saved, as the
  statdb `levels` report does. The newest row has none. The hint of the column has only `Started`.
- **D6. The battle-learn trains count.** Total Trains and Ave Overall of the Levels tab include
  `battlelearntrains`, and the BT hint lists them. The BT number is still the bonus and blessing
  trains.
- **D7. The level conversion is correct.** The old `convertlevel` used 202 where a remort has 201
  levels, so 45 levels of the first 4220 gave the wrong remort (level 403 gave remort 2, not 3). The
  plugin uses the corrected formula of the shared `aardu` helper, for the Lvl of the Levels, Quests
  and Kills rows and the `T R L` of CPs and GQs.
- **D8. No window chrome.** The miniwindow settings (tab count, lines, padding, header height, width)
  and the Info window position are the web client's.
- **D9. No `mstat` command and no miniwin commands.** The plugin has the core `set`, `reset` and
  help. The font, shade, snapshot, info, show, hide, front and back commands, the `plugin_colour`,
  `cmd` and `time` settings and the colour, font and geometry settings of the miniwin library are
  not there.
- **D10. `maxitems` is 1 to 50.** The old setting had no limits: a negative number showed every row
  and 0 showed none.
- **D11. A placeholder before play.** The old window did not exist until the first GMCP data had
  all six packages. This window is there, with two centred lines and no tabs, and shows them in the
  Stats tab again after a disconnect (the old plugin did nothing on a disconnect). It does not open
  on its own.
- **D12. 0 levels is 0.000/level.** The Overall QP average of the Quests tab divided by the total
  levels with no check; with 0 total levels it now shows `0.000/level`.
- **Moves and Saves have the right width.** The old Moves was as wide as a field GMCP does not send
  (`stats.max_moves`) and so always 3 wide, and Saves as wide as the hitroll. Moves is as wide as
  `maxmoves` and Saves as wide as the value.
- **The Kills S and Gold headers line up with their columns.** The old headers were one column to the
  left of the data.
- **The BT hint has single spaces.** The old hint had a space at the start and two around the plus
  (` 3 Bonus +  2 Blessing`); it is `3 Bonus + 2 Blessing`.
- **A bad GMCP value is no script error each time.** A missing or non-numeric value keeps the last
  good Stats tab and logs one warning. With no good tab the placeholder shows.
- **The tabs are one window with the tabs of the web client.** The old tabs were inserted by
  position only when enough tabs existed, else added at the end; the tabs are always in the order
  Stats, Levels, Quests, CPs, GQs, Kills and a tab with nothing to show is left out.
- **A missing current row skips the tab.** With no `current` row in the stats table the old Quests,
  CPs and GQs tabs raised a script error; the plugin keeps the tab it has. The old Levels tab showed
  `nil` for the total of levels in that case, and still does. The Kills tab counts 0 kills overall.
- **Times are zero-padded.** The old Levels time used `%02s`, whose zero padding depends on the C
  library; the plugin always pads with zeros.

The "Last N" title keeps the old rounding of the dashes: Lua's `string.rep` cuts a fractional count,
so for 10 items the title and its dashes are 43 wide, not 44.

Unchanged from the old plugin: the SQL of each tab, the widths and padding of every column, the
colour of the alignment and of a kill that gave no experience, the guards (Levels needs more than
one level or a powerup; every tab needs a row in the stats table and in its own table) and the
newest-first order.

## Known gaps

- The window has not been compared with the old miniwindow on a live character.
- Each tab needs statdb. Without it only the Stats tab shows.
