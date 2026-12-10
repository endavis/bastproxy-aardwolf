---
title: The daily Plugin
description: Raise events when the Aardwolf daily blessing is available and received, and track what it gave
audience:
  - users
  - contributors
tags:
  - aardwolf
  - plugin
  - daily
---

# The daily Plugin

The `daily` plugin follows the Aardwolf daily blessing. It raises an event when the blessing can be
received and shows when the next one is. It also reads what each blessing gives (the timed
blessings, the one-time rewards and the counts that remain), raises an event when one is received
and shows what is active with `blessings`. The timing part is ported from the `daily` plugin of the
old bastproxy.

## Loading

The plugin id is `plugins.aardwolf.daily`:

```text
#bp.core.pluginm.load plugins.aardwolf.daily
```

It depends on the events, triggers, timers and commands core plugins and on `plugins.aardwolf.connect`
(for the character-active event), and imports no other plugin. It is not required, so it does not
load until asked.

## Behaviour

- A "You can receive a new daily blessing in ..." line sets the next daily time and arms a
  one-time timer. When the timer fires the available event is raised.
- "You are ready to receive a new daily blessing." raises the available event at once.
- "You bow your head to Ayla and receive your daily blessing." arms the timer for 23 hours. The
  wait is verified against the mud: a blessing taken at 2026-11-23 13:06:26 UTC was followed on
  2026-11-24 at 11:09:39 by "You can receive a new daily blessing in 56 minutes and 47 seconds",
  which puts the next one at 12:06:26, 23 hours later.
- "You have the following daily blessings active:" starts a read of the table that follows. It
  comes after the receive line and in the reply to `daily`. Each row is a blessing with a time
  left; the `Ayla blesses you with ...` lines after the rows are one-time rewards. Anything else
  ends the read: a blank line after the rows, a prompt, any other line (the "You received your
  last daily blessing at ..." line of the `daily` reply is never parsed, so the MUD's UTC-5 clock
  does not matter), or 50 lines. A read that starts within 5 seconds of the receive line is a
  receive, and raises the received event once. Any other read (the reply to `daily` at login)
  refreshes the active blessings and raises nothing. A table with no rows clears them.
- The "remaining" lines update the counts the plugin keeps (see the table below). A count of 0
  removes the row. A "Daily bonus exp not used" line (a NOEXP kill) reports the count the MUD
  keeps, which does not drop.
- "You have used your daily blessing free level." lowers the instant level count by one.
- Lines about other players' blessings, the double experience a player's blessing gives for a
  few minutes, the superhero lines and the `INFO:` bonus experience lines match none of these
  triggers.
- A wait of 0 seconds raises the available event at once, because the timers core refuses a
  timer under 1 second.
- When the character is first active (or already active when the plugin loads), GMCP
  `char.status.state` is 3, nothing is known and the daily is not available, the plugin sends
  `daily`. That send is not hidden: its reply may carry the blessing line other plugins match.

## MUD output

The triggers match these lines (`src/aardwolf/daily/libs/_daily.py`). The wait is any list of hours,
minutes and seconds, each optional:

```text
You can receive a new daily blessing in 1 hour, 2 minutes and 3 seconds.
You can receive a new daily blessing in 5 minutes and 7 seconds.
You can receive a new daily blessing in 45 seconds.
You are ready to receive a new daily blessing.
You bow your head to Ayla and receive your daily blessing.
```

On a live character that had taken a blessing the day before, `daily` answered:

```text
You received your last daily blessing at 23 Nov 2026 08:06:26.
You can receive a new daily blessing in 56 minutes and 47 seconds.
```

The wait line matched and `next` showed the time it gives. The first line is not read. The ready and
took lines have not been seen live yet; they come from the old plugin.

The receive line is followed by the blessing table and the one-time rewards (from the test
character's logs, colour stripped):

```text
You bow your head to Ayla and receive your daily blessing.
You have the following daily blessings active:
Blessing                                                       Time Left
-------------------------------------------------------------- ----------------
Next 65 mobs killed will reward double experience              18:00:00
Next 3 quests completed will reward double quest points        18:00:00
Ayla blesses you with 420,000 additional gold.
Ayla blesses you with 1 bonus training session.
Ayla blesses you with a free point of instinct in scorpion strike.
```

The counts vary from one blessing to the next. A count of one is singular (`Next quest completed
...`). These row texts are known; any other row that ends in a time left is kept whole as kind
`unknown`:

| Kind | Row text |
| :--- | :--- |
| `expkills` | `Next N mobs killed will reward double experience` |
| `quests` | `Next N quests completed will reward double quest points` |
| `goldkills` | `Next N mobs killed will reward bonus gold` |
| `leveltrains` | `Next N regular levels or powerups will add bonus trains` |
| `instantlevel` | `N instant levels or powerups. Type 'level up' to use.` (`Instant level or powerup. ...` counts as 1) |
| `cptrivia` | `Next campaign requested will include a trivia point reward` (no count) |

The one-time rewards are kept as `gold` (`420,000 additional gold` is 420000), `trains` (`N bonus
training session(s)`), `instinct` (`a free point of instinct in <skill>`, text is the skill),
`trivia` (`a trivia point`), `lottery` (`N free Aardwolf lottery tickets`) and `other` (anything
else, such as an item, kept as text). The singular trains and lottery forms are inferred from the
plural, not seen in a log. The lines the plugin keeps the counts from:

| Line | Counts |
| :--- | :--- |
| `You have N daily blessing bonus experience kills remaining.`, `Daily bonus exp not used. You have N bonus experience kills remaining.` | `expkills` |
| `You have N daily blessing bonus gold kills remaining.` | `goldkills` |
| `You have N daily blessing bonus quests remaining.`, `... bonus quest remaining.`, `You have no daily blessing bonus quests remaining.` | `quests` |
| `You have used your daily blessing free level.` | `instantlevel`, lowered by one |

## Settings, commands and events

The plugin has one setting, two commands and two events.

| Setting | Default | Meaning |
| :--- | :--- | :--- |
| `timeformat` | `%a, %d %b %Y %H:%M:%S` | The `strftime` pattern of the time `next` shows. It may use only the directives `%a %A %b %B %c %d %H %I %j %m %M %p %S %U %w %W %x %X %y %Y %z %Z` and `%%`, with at least one directive, and no flags such as `%-d`; it is read each time, so a change needs no reload. |

| Command | Does |
| :--- | :--- |
| `next` | shows when the next daily is, that it is ready, or asks you to type `daily` |
| `blessings` | shows the active blessings with the count and time left of each, and the one-time rewards of the last blessing received |

`blessings` prints `No daily blessing is active` when the table has no rows. For example:

```text
Active daily blessings:
  Double experience kills: 65 (17:59:41 left)
  Double quest point quests: 3 (17:59:41 left)
The last blessing also gave:
  420,000 gold
  a free point of instinct in scorpion strike
```

| Event | Raised |
| :--- | :--- |
| `ev_plugins.aardwolf.daily_available` | each time the daily can be received; no arguments |
| `ev_plugins.aardwolf.daily_received` | once when a blessing is received, with `time`, `rows` and `rewards` |

The received event's arguments:

- `time`: the time the blessing was received, as epoch seconds.
- `rows`: a list of the timed blessings, each a dict of `kind`, `text` (the row text), `count` (an
  int, or None where the row has none) and `left` (the seconds of time left).
- `rewards`: a list of the one-time rewards, each a dict of `kind`, `text` and `amount` (an int, or
  None where there is none).

The statdb plugin listens for it by name and saves each blessing (see [statdb](statdb.md)).

## Old to new

| Old | New |
| :--- | :--- |
| the old `daily` plugin module | `src/aardwolf/daily/` |
| `AUTOLOAD = False` | `PLUGIN_REQUIRED = False` |
| triggers `daily1`, `daily2`, `daily3` | one trigger `dailywait` and a parser |
| triggers `dailynow`, `tookdaily` | triggers `dailynow`, `tookdaily` |
| event `aard_daily_available` | event `ev_plugins.aardwolf.daily_available`, declared |
| `GMCP.getv('char.status.state')` | `libs.net.protocols:gmcp.value.get` |

## Changes from the old plugin

1. The module docstring was copied from the iceage plugin, the class said "quest events" and a
   docstring had the typo "nex".
2. The final `.` before `$` was unescaped in all five regexes.
3. `[\d]*` matched an empty string, so `int('')` raised, and `[s]*` accepted "hourss".
4. The wait regexes were locked to three shapes, so any other shape left a stale timer. One
   trigger and `parse_wait` now read any mix of hours, minutes and seconds.
5. The next time was never cleared once the daily was available, so `next` showed a past time and
   the check never sent `daily` again.
6. `next` had no output for a ready daily.
7. A 0-second wait reached `timers.add` with 0, which core rejects, so the event never fired.
8. `timers.remove` was called without checking that the timer exists, which logs an error.
9. The check at load did not look at whether the character is active.
10. The event `aard_daily_available` was not declared.
11. The `send.msg` echo is now a debug log line.
12. `AUTOLOAD = False` is now `PLUGIN_REQUIRED = False`.

## Known gaps

- The next time is kept in memory, so it is lost when the proxy restarts. The plugin sends
  `daily` again when the character is next active.
- The `daily` reply is shown, not hidden. A follow-up can hide it after a live check of the reply.
- The MUD's clock in the `daily` reply is UTC-5 (08:06:26 on 23 Nov is 13:06:26 UTC), which is why
  the plugin takes the time from the wait line and the receive line, never from the "last daily
  blessing at" line.
- The count of `leveltrains` is not lowered when the bonus trains are used: the level plugin owns
  that line. The `cptrivia` row is not used up either. Both stay until the table is read again.
- The active blessings and the last rewards are kept in memory, so they are lost when the proxy
  restarts or the link drops. The `daily` the plugin sends at login reads them again.
