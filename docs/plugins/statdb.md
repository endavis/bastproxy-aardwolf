---
title: The statdb Plugin
description: Record Aardwolf character stats, quests, campaigns, global quests, levels and mob kills in a database, and report on them
audience:
  - users
  - contributors
tags:
  - aardwolf
  - plugin
  - database
---

# The statdb Plugin

The `statdb` plugin keeps a SQLite database of what a character does: stats and milestones,
quests, campaigns, global quests, levels and power-ups, and mob kills. Commands report on it. It
is a port of the old proxy's `statdb` plugin and keeps its schema, so a database written by the
old plugin is used as it is.

The plugin never imports another plugin. It listens to events that the other Aardwolf plugins
raise (whois, level, mobk, cp, gq and quest), so until those are loaded its tables get no new
rows. It loads and runs with none of them present.

## Loading

The plugin id is `plugins.aardwolf.statdb`:

```text
#bp.core.pluginm.load plugins.aardwolf.statdb
```

If the database cannot be opened, for example because it is older than the oldest version that
can be upgraded, the plugin logs the error and loads without a database. Its commands then say
"The stats database is not available" and its event callbacks do nothing.

## Behaviour

- **Whois.** The plugin does not queue a whois. The [whois plugin](whois.md) queues one each time
  the character is first active. The whois event it raises with the result fills the `stats` table.
- **Stats.** The `stats` table has a `current` row, kept up to date by the events, and a milestone
  row for each milestone: `start` (added with the first whois), a row named for each total level
  reached, and one named like `t2r3l10` for each hero, superhero, tier or remort level.
- **Deaths.** The trigger `^You die\.$` adds one to `timeskilled`.
- **Backups.** The `backupstart` setting is the time of day for the first backup and
  `backupinterval` the time between backups from then on. The backup is a zip in the `archive`
  directory next to the database, named `stats_<weekday>-<month>-<day>-<year>-<hour>-<minute>.sqlite.zip`.
  The plugin adds one timer, `<plugin_id>_backup`, anchored at `backupstart` with `backupinterval`
  as its interval: it fires at `backupstart` and every interval after it until the next day's
  `backupstart`. An interval of 24 hours or more, or one of 0 or that is not a number of seconds,
  means one backup a day at `backupstart`. The timer asks the core for a catch-up, so a restart
  after a missed slot makes one backup when the plugin loads; the first load only records the
  time. A change to either setting adds the timer again, and the core replaces the old one. The
  time of day is **UTC**, because bastproxy's
  timers are; the old proxy used local time.

## Database

The database is `stats.sqlite` in the plugin's data directory,
`<BASTPROXY_HOME>/data/plugins/plugins.aardwolf.statdb/`. It is opened through bastproxy's
`plugins.core.sqldb:database.add` and its `user_version` is 18. The old plugin's final version was 17; version 18 adds the blessing tables.

A `BASTPROXY_HOME` holds one character. The `stats` rows carry the character's `name`, but the
other tables do not, so the plugin does not keep two characters apart. When a whois arrives for a
name other than the one in the `stats` row (compared without regard to case), the plugin logs a
warning and sends the same message to the client, then saves the whois as before. Use a separate
`BASTPROXY_HOME` for each character.

| Table | Holds | Filled by |
| :--- | :--- | :--- |
| `stats` | the current stats and one row per milestone | whois, and every event below |
| `quests` | one row per quest, completed or failed | quest events |
| `classes` | each class and the remort it was taken at, -1 when not taken | whois |
| `levels` | one row per level or power-up, with its gains; a row marks when the level or power-up was reached | level gain event |
| `campaigns`, `cpmobs` | one row per campaign and its mobs | cp events |
| `gquests`, `gqmobs` | one row per global quest and its mobs | gq events |
| `mobkills` | one row per mob kill | mob kill event |
| `blessings`, `blessingitems` | one row per daily blessing and its items | daily received event |

The CREATE statements of the old tables are the old version 17 text with the columns in the same
order, because the plugin inserts by position and a database from the old plugin must keep
working. A test compares them with a copy of the old text. The two blessing tables are new:

- `blessings`: `blessing_id`, `time` (epoch seconds of the receive line) and `level` (the total
  level from GMCP when it was saved).
- `blessingitems`: `item_id`, `blessing_id`, `kind`, `text`, `amount`, `seconds` and `onetime`. A
  timed blessing has `onetime` 0, its count in `amount` (None where it has none) and its time left
  in `seconds`. A one-time reward has `onetime` 1, its amount (gold, trains, lottery tickets,
  None where there is none) and `seconds` None. `text` is the row or reward text, or the skill
  for an `instinct` reward. A new kind of blessing needs no schema change.

**Versions.** A file at version 18 opens with no change. A file at version 17 gets the two blessing
tables, after a backup. A file at version 12 to 16 is rebuilt, one table at a time, into the final
layout, with its rows and ids kept, after a backup named `stats_<version>` in the `archive`
directory. The steps are ports of the old ones:

| Step | Table | Change |
| :--- | :--- | :--- |
| 13 | `mobkills` | adds `rarexp` |
| 14 | `mobkills` | adds `noexp` |
| 15 | `gquests` | adds `extended`, 1 for a completed global quest |
| 16 | `quests` | adds `tierqp` (from the old `tier`), `opk` and `hardcore` |
| 17 | `levels` | adds `battlelearntrains` |
| 18 | `blessings`, `blessingitems` | creates each table when it is missing (new in this plugin) |

A file older than version 12 is refused with an error naming its version: the old plugin could not
upgrade it either. A rebuild leaves a table that is already in its final layout alone, so the
steps can run again safely.

The `skills` and `recoveries` tables, which another old plugin wrote into the same file, are never
touched.

### Using a database from the old proxy

The core opens the old file as it is, so there is no converter. To use an old database:

1. Stop the proxy.
2. Copy the old plugin's `stats.sqlite` (with any `-wal` and `-shm` files beside it) into
   `<BASTPROXY_HOME>/data/plugins/plugins.aardwolf.statdb/`. To use one of the old backups,
   extract the `.sqlite` file from its `stats_*.sqlite.zip` and rename it `stats.sqlite`.
3. Start the proxy and load the plugin.

Keep the old file until the commands show the data you expect.

The plugin opens the database in WAL mode (`journal_mode="wal"` passed to `database.add`), as
the old plugin did. While it is open, SQLite keeps `stats.sqlite-wal` and `stats.sqlite-shm`
beside the file, so the web pages can read while the proxy writes.

## Commands

The commands are `#bp.aardwolf.statdb.<command>`.

| Command | Description |
| :--- | :--- |
| `list` | List the milestones: the range of level milestones, then a table of the named ones, three to a row. |
| `comp [milestone1] [milestone2]` | Compare two milestones. With one name it compares that milestone to `current`; with none, `start` to `current`. |
| `quests [count] [-n number]` | Quest totals and averages, the last `count` quests, or the quest with the id `number`. |
| `levels [count] [-n number]` | Level and power-up totals, averages and times, the last `count` rows, or the row with the id `number`. "Time" is each row's gap to the next row's `starttime` in `level_id` order, rows of either type; the last row has none. |
| `cps [count] [-n number]` | Campaign totals and averages, the last `count` campaigns, or one campaign with its mobs. |
| `gqs [count] [-n number]` | Global quest totals and averages, the last `count`, or one global quest with its mobs. |
| `mobs [count]` | Mob kill totals and averages, and the last `count` kills. |
| `mobkills [name] [-e] [-d] [-c count]` | List the last `count` kills (default the `mobkillcount` setting, 10), newest first, with name, level and room. With `-d` (`--details`) the table also has time (UTC), total XP, gold and special-kill flags (B, V, A, S, D, I); `-d` combines with a name, `-e` and `-c` (for example `mobkills -d`, `mobkills cat -e -d -c 5`). With a `name`, only the kills whose mob name contains it are listed: the match ignores ASCII case, `%`, `_` and `\` match themselves, and the table title names the search. With `-e` (`--exact`) the whole mob name must equal `name`, still ignoring ASCII case (`a cat` finds "A Cat" but not "a cat lord"), and the title reads `Recent mob kills named "<name>"`; `-e` without a name is ignored. When the core mapper plugin (`plugins.client.mapper`) is loaded, a trailing `Go` column (last in both layouts) shows `(w) (g)` after each kill with a real room (not empty, 0 or -1): in a web client `(w)` runs the mapper's `walkto` and `(g)` its `goto` for that room; a Telnet client sees the same text, aligned, with no links, and without the mapper the table has no `Go` column. An empty table says "No kills recorded"; a name that matches nothing says "No kills of <name>", or "No kills named <name>" with `-e`. |

The row lists of `list`, `comp`, `quests`, `levels`, `cps`, `gqs`, `mobs` and `mobkills` print through the core
`plugins.core.utils:table.format`: cells are left-aligned and the table takes the proxy's line length.

The `-n` option shows one row; a number that is not in the table reports "No such ..." instead of
failing. The `db*` commands that bastproxy's sqldb plugin adds work on this database too.

## Web pages

The plugin serves the same data as pages of the core web plugin (`plugins.core.web`, a dependency
of this plugin). A browser needs a login session first: run the web plugin's login command in the
client and open the link it prints. The web plugin enforces this and allows GET only, so the pages
change nothing. The routes are removed when this plugin unloads.

The pages are under `/aardwolf/statdb/`, and `/aardwolf/statdb/` itself lists them as text. `comp` is the one page the core `/` index leaves out,
because it needs a query; `/aardwolf/statdb/` still lists it.

| Route | Mirrors | Columns |
| :--- | :--- | :--- |
| `milestones` | `list` | milestone, date (UTC, `Now` for the current row), then each compared stat |
| `quests` | `quests` | id, qp, mc, tr, lk, pk, hc, dbl, tl, tp, tn, pr, gold, lvl, mins, result, mob, room, area |
| `levels` | `levels` | id, lvl, type (L or P), tr, bt, pr, hp, mn, mv, s, i, w, c, d, l, mins |
| `cps` | `cps` | id, lvl (`T R L`), qp, bn, tp, tn, pr, gold, mobs, mins, result |
| `cpmobs` | `cps -n` | cp_id, name, location |
| `gqs` | `gqs` | id, lvl (`T R L`), qp, qm, tp, tn, pr, gold, mobs, mins, won |
| `gqmobs` | `gqs -n` | gq_id, num, name, location |
| `blessings` | | id, date (UTC), lvl, xk, qq, gk, lt, il, gold, tn, lot, other |
| `blessingitems` | | blessing_id, kind, text, amount, seconds, onetime |
| `mobs` | `mobs` | time (UTC), lvl, mob, txp, xp, rxp, oxp, tp, flags (B V A S D I), gold, room |
| `comp?first=&second=` | `comp` | the comparison text; both names are required (400), an unknown one is 404 |
| `chart/qp-per-day` | | quest points per day, the newest `chartdays` days (30) |
| `chart/gold-per-day` | | gold per day, the newest `chartdays` days (30) |
| `chart/level-time` | | minutes per level, the last `chartlevels` timed levels (50) |
| `chart/area-kills` | | kills per area, the top `chartareas` areas (20) |

**Column names.** A column whose label is short also carries its full name (the core web plugin
shows the full name in the header, with the label in brackets after it). Every column not listed
here has a label that is a whole word already.

| Page | Label: full name |
| :--- | :--- |
| `milestones` | totallevels: Total levels; qpearned: Quest points earned; questscomplete: Quests completed; questsfailed: Quests failed; campaignsdone: Campaigns completed; campaignsfld: Campaigns failed; gquestswon: Global quests won; duelswon: Duels won; duelslost: Duels lost; timeskilled: Times killed; monsterskilled: Monsters killed; combatmazewins: Combat maze wins; combatmazedeaths: Combat maze deaths; powerupsall: Powerups of all kinds; totaltrivia: Total trivia |
| `quests` | ID: Quest number; QP: Base quest points; MC: MCCP quest points; TR: Tier quest points; LK: Lucky quest points; PK: Open PK quest points; HC: Hardcore quest points; DBL: Double (D) and daily (E); TL: Total quest points; TP: Trivia points; TN: Trains; PR: Practices; Lvl: Level; Mins: Minutes taken |
| `levels` | ID: Level or powerup number; Lvl: Level; T: Type (L level, P powerup); TR: Trains; BT: Bonus trains (bonus plus blessing); PR: Practices; HP: Hit points; MN: Mana; MV: Moves; S, I, W, C, D, L: Bonus strength, intelligence, wisdom, constitution, dexterity, luck; Mins: Minutes to the next level or powerup |
| `cps` | ID: Campaign number; Lvl: Tier, remort and level; QP: Quest points; BN: Bonus quest points; TP: Trivia points; TN: Trains; PR: Practices; Mins: Minutes taken |
| `cpmobs` | CP: Campaign number |
| `gqs` | ID: Global quest number; Lvl: Tier, remort and level; QP: Quest points; QM: Mob quest points; TP: Trivia points; TN: Trains; PR: Practices; Mins: Minutes taken |
| `gqmobs` | GQ: Global quest number; Num: Mob count |
| `blessings` | ID: Daily blessing number; Lvl: Level; XK: Double experience kills; QQ: Double quest point quests; GK: Bonus gold kills; LT: Bonus train levels or powerups; IL: Instant levels or powerups; TN: Bonus training sessions; LOT: Lottery tickets; Other: Other blessings and rewards |
| `blessingitems` | Text: Description of the blessing or reward; Amount: Count or amount; Left: Seconds of time left; One: One-time reward (1) or timed blessing (0); Blessing: Daily blessing number |
| `mobs` | Lvl: Level; TXP: Total experience; XP: Experience; RXP: Rare kill bonus experience; OXP: Bonus experience (D double, E daily blessing); TP: Trivia point mob |

The text reports spell the same names out: the summaries use full words (`Database Stats`,
`Quests Completed`, `Open PK`, `Powerups`, `/campaign`, `/global quest`), `levels -n` has spelled-out
headers, and `comp` names each row by the full name of its stat. The column headers of the text
tables stay short (`QP`, `TN` and the like); the names above give their meanings.

**Tables.** `quests`, `levels`, `cps`, `gqs` and `mobs` show the summary of their text command above
the table. Without a sort a table lists the newest row first, so page 1 with `count=N` is the rows
of `<command> N` (the `mobs` page lists the newest kills first, as the `mobkills` command does). The table parameters are the web plugin's: `sort`, `dir`, `page`, `count` and one
`f_<column>` filter per column. An unknown column, a bad `dir`, `page` or `count`, an unparsable
number or a text filter over 200 characters is answered with 400 before this plugin runs. A text
filter is a case-insensitive part of the value (`%` and `_` match themselves); a number filter is
exact.

**Durations and dates.** "Mins" is a float number of minutes (empty when a time is unknown), where
the text commands show a formatted length. Dates are UTC. `result` is `Done` or `Failed`; the
`levels` gap is the same one the `levels` command shows.

**Links and detail views.** Some cells are links, each a path on this site:

- `quests` and `levels` `id` link to `?f_id=<id>` on the same page.
- `cps` `id` links to `cpmobs?f_cp_id=<id>`, `gqs` `id` to `gqmobs?f_gq_id=<id>` and `blessings`
  `id` to `blessingitems?f_blessing_id=<id>`. The `blessings` page sums the timed counts (xk to
  il) and the one-time gold, trains and lottery tickets of each blessing, and `other` lists the
  text of the kinds it has no column for (`unknown`, `other`, `instinct`, `trivia`, `cptrivia`).
- `mobs` `room` links to the core mapper's `/client/mapper/room?uid=<room>`. The cell is plain
  and empty when no room is set (room 0 or -1).

A link cell keeps its column's name and type, so sorting, filtering and paging work as before. A
page the web plugin refused to add has no link to it, and the cell stays a plain value. The `-n`
detail views are filters: `quests?f_id=3`, `levels?f_id=3`, `cpmobs?f_cp_id=3` and
`gqmobs?f_gq_id=3`. The per-level kill summary of `levels -n` has no web page.

**The comparison.** `comp` needs `first` and `second`. A missing or empty name is answered with 400.
A name that does not exist is answered with 404 and the text "milestone X does not exist", the same
text as the command. Two names that exist give the comparison.

**Charts.** Each chart is an SVG bar chart with every label escaped; it holds no script and no
link. Each bar shows its value: inside the bar near the top in white (vertically when the number
is too wide for the bar), or just above the bar in dark text when the bar is too short. With no rows it says "No data". `chart/area-kills` has to map each room to an area: it asks
the core mapper (`plugins.client.mapper:room.get` and `area.get`) on the event loop, a room the
mapper does not know counts under "Unknown", and with no mapper loaded every kill does.

**Queries.** Every page reads in a worker thread on its own read-only connection, so it never blocks
the proxy and cannot write. The SQL is a fixed fragment per column; a request value is only ever
a bound parameter. A page says "The stats database is not available" when the database did not
open, and "The stats database could not be read" when a read fails (the error is logged).

## Web data provider

Beside the unchanged `milestones` page, the plugin offers the milestones through bastproxy's web
plugin (ADR-0025):

| | |
| :--- | :--- |
| Provider | `milestones` (a table) |
| Topic | `aardwolf.statdb.milestones` |
| Page | `/data/aardwolf/statdb/milestones` |

The columns are those of the `milestones` page by name: `milestone`, `date` (UTC text), then one
integer column for each compared stat. The rows are the 200 newest milestones, oldest first, and
leave out the `current` row, which changes on every write. A read runs in a worker thread on a
read-only connection. When the database is not open the provider returns no rows and logs a
warning; a read error returns no rows and is logged.

Every milestone added (start, level, hero, superhero, tier and remort milestones, and any added by
`add_milestone`) raises `web.provider.changed.raise`, so a page updates without polling. A
milestone that already exists adds nothing and raises nothing. When the web plugin refuses the
provider, nothing is raised. The provider is added in a separate `after_load` hook (priority 60)
and runs beside the page; the page is unchanged.

## Settings

| Setting | Default | Description |
| :--- | :--- | :--- |
| `backupstart` | `0000` | The time of day (HHMM, UTC) of the first backup each day. |
| `backupinterval` | `4h` | The time between backups after the first. 24 hours or more, or 0, means one backup a day at `backupstart`. |
| `mobkillcount` | `10` | The number of kills `mobkills` lists when `-c` is not given (1 to 1000). |
| `chartdays` | `30` | The number of days the two day charts show (1 to 3650). |
| `chartlevels` | `50` | The number of levels the level chart shows (1 to 1000). |
| `chartareas` | `20` | The number of areas the area chart shows (1 to 500). |
| `timeformat` | `%a, %d %b %Y %H:%M:%S` | The `strftime` pattern of the start and finish times the `levels` report shows, in the proxy's local time. It may use only the directives `%a %A %b %B %c %d %H %I %j %m %M %p %S %U %w %W %x %X %y %Y %z %Z` and `%%`, with at least one directive, and no flags such as `%-d`. |

The chart titles show the number in use. All of these are read when used, so a change needs no reload; a value that is not valid is refused and the old one kept. The report used to end its times with a fixed `+0000` although they are local time; the default format has no zone.

## Events consumed

The plugin listens to these events. Each event name starts with `ev_plugins.aardwolf.`, and the
payload keys are those the old plugins put in their `aard_*` events. If a source plugin's port
names an event or a key differently, statdb is changed to match. The store never changes the
payload it is given, and a column that is not in the payload takes its SQL default.

| Event | Payload keys | Store method |
| :--- | :--- | :--- |
| `whois_received` | `name`, `level`, `totallevels`, `tiers`, `redos`, `remorts`, `race`, `sex`, `subclass`, `powerupsall`, `classes` (a list of `class` and `remort`), and `stats`, a dict of the stat lines, each key a `stats` column | `save_whois` |
| `quest_comp`, `quest_failed` | `starttime`, `finishtime`, `mobname`, `mobarea`, `mobroom`, `qp`, `double`, `daily`, `totqp`, `gold`, `tierqp`, `mccp`, `lucky`, `opk`, `hardcore`, `tp`, `trains`, `pracs`, `level`, `failed` | `save_quest` |
| `cp_comp`, `cp_failed` | `starttime`, `finishtime`, `qp`, `bonusqp`, `gold`, `tp`, `trains`, `pracs`, `level`, `failed`, `mobs` (a list of `name` and `location`) | `save_cp` |
| `gq_done`, `gq_completed`, `gq_won` | `starttime`, `finishtime`, `qp`, `qpmobs`, `gold`, `tp`, `trains`, `pracs`, `level`, `extended`, `won`, `completed`, `mobs` (a list of `num`, `name` and `location`) | `save_gq` |
| `level_gain` | `type` (`level` or `pup`), `level`, `totallevels`, `starttime`, `str`, `int`, `wis`, `dex`, `con`, `luc`, `hp`, `mp`, `mv`, `pracs`, `trains`, `bonustrains`, `blessingtrains`, `battlelearntrains` | `save_level` |
| `level_hero`, `level_superhero`, `level_tier` | none; the total level comes from GMCP | `hero_milestone` and `add_milestone` |
| `level_remort` | none; `char.base.remorts`, `char.base.tier` and the total level come from GMCP | `apply_remort`, then a milestone |
| `daily_received` | `time`, `level` (added from GMCP), `rows` (a list of `kind`, `text`, `count`, `left`) and `rewards` (a list of `kind`, `text`, `amount`) | `save_blessing` |
| `mobk_kill` | `name`, `xp`, `rarexp`, `bonusxp`, `blessingxp`, `totalxp`, `noexp`, `gold`, `tp`, `time`, `vorpal`, `banishment`, `assassinate`, `slit`, `disintegrate`, `deathblow`, `wielded_weapon`, `second_weapon`, `room_id`, `level` | `save_mobkill` |

A global quest event counts a win in `gquestswon` only when `won` is 1. A level event with
`totallevels` above zero sets `totallevels` and `level` in the stats, and adds one to each
otherwise; a `pup` adds one to `powerupsall`; a `level` also adds a milestone named for the total
level. `save_level` writes `finishtime` -1 and never changes an earlier row; the column stays for old databases.

It also listens to the two setting events
`ev_plugins.aardwolf.statdb_var_backupstart_modified` and
`ev_plugins.aardwolf.statdb_var_backupinterval_modified`.

## APIs

The plugin adds `mobkills.rooms.get` and `mobkills.summary.get`, and `database.add` registers the others under the plugin:

| API | Description |
| :--- | :--- |
| `plugins.aardwolf.statdb:stats.select(sql, params)` | Run a select against the database. |
| `plugins.aardwolf.statdb:stats.modify(sql, data)` | Run one modifying statement. |
| `plugins.aardwolf.statdb:stats.modify.many(sql, data)` | Run a modifying statement for each item of `data`. |
| `plugins.aardwolf.statdb:stats.row.get(row_id, table)` | Get one row of a table by its key. |
| `plugins.aardwolf.statdb:mobkills.rooms.get(name, exact=False)` | The rooms a mob was killed in. |
| `plugins.aardwolf.statdb:mobkills.summary.get(name, exact=False)` | A summary of the kills of each matching mob. |

The [statwin plugin](statwin.md) reads the rows of its tabs through `stats.select`.

`mobkills.rooms.get` returns a list of `{"name", "room_id", "kills"}` rows, one for each mob name
and room, with the most kills first, then by name and room. `name` is a literal part of the mob name,
ignoring case; with `exact=True` it is the whole name. `%`, `_` and `\` match themselves. An empty
or blank name returns `[]`. A kill counts only when its room id is above 0: a kill saved with no
room (0, -1 or -2), no room id, or one that is not a number is left out, so every `room_id` is a
real room number. The database stores no room or area name, so look the id up with the mapper.
The API returns `[]` when the database is not available, and logs an error and returns `[]` when it
cannot be read. The rows are new each call, so changing them changes nothing.

`mobkills.summary.get` returns one entry for each mob name that matches, ordered by name, each
`{"name", "kills", "levels", "xp_kills", "total_xp", "rooms"}`:

- `name` is the name as stored.
- `kills` counts every kill, including those with no room (room id 0, -1 or -2).
- `levels` is the sorted list of the distinct `level % 201` values, ignoring level -1.
- `xp_kills` and `total_xp` are the number of kills with a non-zero `xp` and the sum of their
  `xp`, so `total_xp / xp_kills` is the average XP.
- `rooms` is a list of `{"room_id", "kills"}`, real rooms only (room id above 0), most kills
  first, then by room.

`name` matches part of the mob name, ignoring ASCII case, and `%` and `_` are wildcards as in an
SQL `LIKE`; with `exact=True` it is the whole name. A blank name returns `[]`, as does a database
that is not available or cannot be read (the latter is logged as an error). The entries are new
each call.

Known gap: the `dbremove` command removes one row and does not remove the `cpmobs` or `gqmobs` rows
of a removed campaign or global quest. The old plugin did. The schema has no cascade and the
plugin adds no SQL triggers, because the file must stay as the old plugin wrote it.

## From the old plugin

| Old | New |
| :--- | :--- |
| `sqldb.baseclass` and the `Statdb` subclass | `plugins.core.sqldb:database.add` with plain table and migration data |
| `stats.select`, `stats.modify`, `stats.modifymany`, `stats.getrow` | `plugins.aardwolf.statdb:stats.select`, `.modify`, `.modify.many`, `.row.get` |
| events `aard_quest_comp`, `aard_quest_failed`, `aard_cp_comp`, `aard_cp_failed`, `aard_whois`, `aard_level_*`, `aard_mobkill`, `aard_gq_*` | the events in the table above, with the `ev_plugins.aardwolf.` prefix |
| event `GMCP:char.status`, unregistered after the first active state | the whois plugin queues the whois on `ev_libs.api_character_active`; statdb does not |
| `send.execute('whois')` | the [whois plugin](whois.md) queues it with `plugins.core.mudcmds:command.queue`; statdb does not |
| event `trigger_dead` | a trigger on `^You die\.$` |
| timer `stats_backup` at local time | UTC, an anchored timer with catch-up |
| plugin version 2, which moved the files from the old `data/db` layout | dropped; copy the file as above |
| `send.msg` logging of every save | dropped |
| `PRAGMA journal_mode=WAL` | `journal_mode="wal"` passed to `database.add` |

Bugs fixed in the port:

- **Whois classes never matched.** The old table held full class names and whois sent
  abbreviations, so no row was updated. The table keeps full names and abbreviations are converted,
  so both forms work.
- **Remort wrote a column that does not exist.** The old handler set `tier`; the column is `tiers`.
- **Dead stat names.** The old code added to `questpoints` and `triviapoints`, which are not
  columns, and did nothing. Those calls are dropped; nothing changes.
- **Time checks never fired.** The old code compared a finish time to the text `'-1'`, so the check
  was always true. It compares to the number -1.
- **Crashes on missing rows.** `-n` with an unknown number, a campaign or global quest with no
  mobs, and a table with only failed rows no longer fail.
- **A level event without a total level** named its milestone `None`; it is named for the total
  level now.
- **Changed: a milestone that exists is skipped quietly.** The old plugin sent
  `Milestone <name> already exists` to the client. Only the plugin adds milestones (start, levels,
  hero, superhero and tier), so `add_milestone` now returns -1 without a message.
- **SQL injection.** The old code pasted values into its SQL. Every value is a bound parameter,
  and a stat name is checked against the `stats` columns first.
- **NOEXP kills counted as experience.** Kills with `noexp = 1` store the experience they would
  have given. They are left out of the level report's xp/mob and mob count, the `mobs` XP totals
  and averages, and the Bonus and Blessing Mobs counts. They show no D/E in the `mobs` list or on
  the `mobs` web page. Rare Mobs and the Overall count still include them.
