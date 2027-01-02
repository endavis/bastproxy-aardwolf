---
title: The mapper Plugin
description: Feed the core client mapper with the rooms, areas, room flags and walking rules of Aardwolf
audience:
  - users
  - contributors
tags:
  - aardwolf
  - plugin
  - mapper
---

# The mapper Plugin

The `mapper` plugin is the Aardwolf adapter of the core client mapper. The core mapper owns the map
database, the pathfinding and the walking; this plugin only tells it what Aardwolf sends. It talks to
the mapper through its API and events, never through its modules.

See the core documentation:
[the mapper](https://github.com/endavis/bastproxy/blob/main/docs/client/mapper.md),
[the mapper system](https://github.com/endavis/bastproxy/blob/main/docs/claude/mapper_system.md) and
[ADR-0021](https://github.com/endavis/bastproxy/blob/main/docs/decisions/0021-the-mapper-owns-the-map-and-walking-and-game-plugins-adapt-it-through-callbacks.md).

## Loading

The plugin id is `plugins.aardwolf.mapper`:

```text
#bp.core.pluginm.load plugins.aardwolf.mapper
```

It depends on the events, triggers, colors, utils, commands and web core plugins, on the [move plugin](move.md) and on the
core `plugins.client.mapper`, so loading it loads them too.

## Behaviour

- **Capture.** On `ev_plugins.aardwolf.move_room` the room in `to` is added with `room.add` and made
  the current room with `room.current.set`. The room dict maps `num` to `uid`, `zone` to `area`,
  `coord.x` and `coord.y` to `x` and `y` only when the coord's `cont` is 1 (a continent, real
  coordinates; `z` is 0). Other rooms leave `x` and `y` unset (None) because their coordinates are
  shared by the whole area. It keeps `details`, the coord id and `cont` in `details`. The name has its colour codes stripped. The exits go inside the `room.add`
  payload, as `{direction: uid}`; an exit to an unknown room is `-1`. The core stores each exit and
  compares them with the stored ones.
- **First room.** The first room after a load or a reconnect raises no `move_room`, so the plugin
  takes it from the GMCP cache at load, or from the first `room.info` while it has no current room.
- **Nomap rooms.** A room whose `num` is missing is ignored. A room whose `num` is 0 or -1 is
  not stored, and while the character is in it no room is the current one: the plugin and the core
  mapper forget the current and previous room (`room.current.clear`), the published values are
  removed, and the custom exit learning and the last exits line are forgotten. Nothing is sent to
  the MUD or the client. A walk, a goto, a custom exit being recorded and a held walk go on. A
  goto held behind an item portal still waits only until the portal's 5 second timeout. A
  refused portal or recall there flags no room. The way back to the same numbered room is a normal
  arrival.
- **Area.** When the area of a room is unknown to the mapper, the plugin sends `request area` once
  per area and connection. The `room.area` reply is stored with `area.add`; its `flags` become the
  flag list and the other keys go to `details`.
- **Room flags.** `Magic walls bounce you back.` marks the current room `noportal`, and
  `You cannot recall from this room.` or `You cannot return home from this room.` marks it
  `norecall`; text after the period does not matter. The stored flags are kept when the room is added again. The client gets a line.
  While a walk is walking, the `noportal` line also tells the walk its step is blocked, so the walk
  goes around; what that line means is not yet confirmed on the MUD.
- **Refused portal.** On `Magic walls bounce you back.` a portal item the mapper put on is taken
  off and put away at once, and the gear it displaced is worn again. The commands held behind the
  portal are dropped, because they were planned for the portal's room. A `goto` ends there with
  `Mapper: the portal was refused; the goto stops`; a walk goes around. A portal you wore or
  entered yourself is left alone.
- **Portal that fails without that line.** After `enter` the mapper waits for the portal's room.
  - *Wrong room.* A `goto` stops: `Mapper: room 2 is not the portal's room 3; the goto stops`.
    Rooms on the way to the place the portal is used from do not count. A walk gets a new path
    from the room you are in.
  - *No new room.* After 5 seconds a `goto` stops with
    `Mapper: no new room after the portal; the goto stops`. A walk says
    `Mapper: no new room after the portal; the walk goes around it` and treats the step as
    blocked. The time counts from `enter`, and starts again at each room on the way.
  - *After a stop.* The gear is worn again and nothing more of the path is sent. `resume`
    searches from the room you are in.
  - *Speedwalk.* If the portal on the way to the Aylor recall room fails, the speedwalk ends with
    one line, `Mapper: the speedwalk of <name> stopped: <reason>`.
  - A portal whose room is not known is not checked.
- **Doors.** While a walk is walking, these lines are read (their triggers are on only then):
  `The <door> is closed.` and `Magical wards around the <door> bounce you back.` ask the core walk
  to open the door and send the step again (`walk.refusal.set` with `closed` and `open <dir>`);
  `The <door> is locked and you do not have a key.` and `The <door> is locked from the other side.`
  report the step `blocked`, and the walk goes around. The plugin only ever sends `open <dir>`, for
  a plain direction from a real room; a closed line on a custom exit or a portal step is `blocked`.
  It never sends unlock, pick or key commands. When the exits tag line
  `{exits}[ Exits: (east) west ]` is on, an exit in parentheses is closed, and a step through it is
  preceded by `open <dir>` (the pre-step callback), unless the character is under `pass door`
  (asked from the skills plugin by name; without it the character counts as not affected). The
  exits line counts only until the next step is sent, so a late line never causes a wrong `open`.
  The plugin turns on no MUD option: with the tag off, the refusal lines alone handle the doors.
  The pre-step runs for each step of a `goto` too, which raises no `walk_step`: the `open` is
  sent only for a step that starts in the room the character is in, so `w, w` from a room showing
  `(west)` sends `open w` once. The closed exits stay while a walk ends and are forgotten on a
  disconnect, or on a room change that no exits line came before.
  *Door memory.* The map remembers which exits are doors, in the exit's requirement:
  `{"door": true}`, or `{"door": true, "warded": true}` for a door pass door cannot get through.
  The keys sit beside `level`, `tier` and `serial`; the path search ignores them. A flag is never
  removed by the plugin, only a flag the map already has an exit for is written, and it is written
  only when new. The plugin learns a door from: an exits line that shows the direction closed, read
  when the room arrives and at a step's pre-step, and only when the line's full set of plain
  directions equals the room's stored plain exits (see Limitations); the closed line on a walk step; the wards line,
  which also marks it warded. The pre-step then returns `open <dir>` for every step whose exit is a
  known door, so a `goto` opens each door on its path, once per step. Under `pass door` nothing is
  opened, except a warded door. *Doors a goto meets.* While a `goto` is running, the closed and wards
  lines are read only to learn: the plugin remembers the steps the goto asked about and teaches the
  step leaving the room the run stopped in, sending no `open` and no retry. This is how a warded door
  is learned under pass door. The route ends when the character arrives at a room it does not leave,
  or at its end, or when a core walk starts or the link drops. Resuming the goto then opens the door
  from the stored flag, with no exits line needed.
  *Direction words.* A step named `north`, `south`, `east`, `west`, `up` or `down` (any case) counts
  as its plain direction for doors: the refusal asks for `open d` for a step named `down`, the door
  is learned on every exit of the room that is that direction (`d` and `down` both), and the
  pre-step reads the door flags of those twin exits too.
- **Custom exits first on a tie.** The plugin registers an exit preference with the core mapper:
  when a plain exit and a custom exit (`cexit`) reach a room at the same cost, the path uses the
  custom exit, whichever was stored first. A cheaper plain exit still wins. Portals and recalls
  are not custom exits.
- **Requirement.** An exit requirement is `{"level": n, "tier": t}`, each key optional. The exit is
  allowed when the character tier, from GMCP `char.base.tier`, is at least `tier` and the level, from
  `char.status.level`, is at least `level`. For an exit from `*` or `**` (a portal or an
  anywhere command), the level counts as `level + 10 * tier`, so a plain exit and a portal with the
  same level are judged separately. An unknown level counts as 201 and an
  unknown tier as 0. A requirement that is not a dict of ints blocks the exit. Other keys, such as
  `serial`, `door` and `warded`, are ignored by this check.
- **Movement.** Plain directions (`n s e w u d`) are joined into `run` speedwalks, as in `run 3n2e`.
  A run of one step is sent as the bare direction. Any other step, such as `enter aylor` or a custom
  exit, is split on `;` and each part is sent as a command. A `wait(N)` part (N seconds, up to 40,
  fractions allowed) ends the commands sent now: the ones after it are sent N seconds later, with
  the client told `Mapper: waiting N seconds`. A walk and a `cexit` recording count the seconds
  from when they send the commands before the wait. A `goto` counts them from when the game has
  carried those commands out (see **A wait in a goto**). A new movement, a walk that is stopped, cleared or
  fails (`ev_plugins.client.mapper_walk_failed`), a stop (see **Stop** below), a run that stops the
  old one (see **A new run stops the old one**), a disconnect and an
  unload drop the commands still waiting. A `stop` during a `cexit` also ends its recording.
  In a `goto`, the whole rest of the path waits: an `open` for a later door is not sent at once
  but just before its own step.
- **Custom exits.** An exit whose command is not a plain direction and does not leave from `*` or
  `**`. `cexit` stores one. A wait is part of the command, as in MUSHclient:
  `open north;wait(2);north`. The commands of an imported MUSHclient custom exit already have this
  form.
- **Exit locks.** `lockexit` sets the level an exit needs, on any exit, plain or custom. A lock is
  the same `{"level": n}` requirement the import writes, so the path search honours it. It keeps the
  `door` and `warded` flags of the exit. The map window sets the same lock through the room action
  `lockexit` ("Change exit level lock"), which the plugin registers on initialize
  (`room.action.register`) and takes back on uninitialize (`room.action.unregister`); level 0
  removes the lock.
- **Portals and recall.** `portal` stores the portal under `*`, and recall under `**`. The commands
  `recall`, `home` and `hom` are stored as recalls without a flag. The path search uses a portal
  from the first room that is not `noportal`, and a recall from the first that is not `norecall`.
- **Portal items.** The mapper learns where each portal item leads, by the item's name, and keeps
  an exit for every carried portal of a known name. It reaches the eq plugin only through its APIs
  and events (`portal.list.carried`, `portal.use`, `portal.restore`, `item.get`,
  `eq_portals_carried_changed`, `eq_portal_used`; see [eq Portals](eq.md#portals)). eq is a soft
  dependency: text portals work without it, and with no eq APIs the item exits stay as they are.
  - *Learning.* On `eq_portal_used` the mapper records `item name -> room`, whichever way the
    portal was used: eq's `portal` command (the usual way), a mapper walk or goto through a portal
    exit. One line tells the client, `Mapper: portal <name> -> <room>`. A later use that lands
    somewhere else corrects the record; a use that stayed in its room teaches nothing. The records
    are in `portals.txt` in the plugin data directory, so they survive a restart. A level set with
    `portallevel` is kept in the record.
  - *Exits.* After each change of the carried portals, and once at load, each carried portal whose
    name has a record gets an exit from `*` to its room, and the exits of portals no longer carried
    are removed. A portal bought again has a new serial: it gets its exit at once, from the record
    of its name. The exit has the direction `eqportal:<serial>` and the requirement
    `{"serial": S, "level": L}` (`level` is the record's, else the item's, left out when 0). The
    serial is in the requirement because the core mapper asks the requirement callback only for an
    exit that has one. `lockexit` can change it, but the next sync sets it from the record again.
  - *Level.* A carried portal's level is checked as a walk would (tier adjusted, from GMCP).
  - *Walking.* A walk through the exit takes the item, holds it and sends `enter` at that step,
    through eq's `portal.use`, then puts it back and wears the previous item when the portal's
    room arrives, when the portal fails (see above), or when the walk fails or stops. If eq no
    longer knows the item the walk reports it and sends nothing. The whole rest of a goto stays
    held until the portal's room arrives, doors included: an `open` the path needs after the
    portal is sent in order before its step, not at once. An `open` kept back earlier in the path,
    by a wait or a portal, stays in its place. A new goto, a cancel or a failed walk drops what is
    held.
  - *Path search.* The requirement callback allows an item exit only while eq lists the item as
    carried. The vault and the keyring do not count, and with no eq the exit is blocked, besides
    the level and tier check.
  - *Existing exits.* The first time eq reports a carried portal, the item exits stored by serial by
    older versions are moved to names: an exit whose item eq knows by name becomes a record (the
    level is kept when it differs from the item's), the others are dropped. The client is told the
    counts. Until then an empty list changes nothing, so exits are not lost before eq has read.
  - *Display.* `portals` shows `<name> (<serial>)`, or `item <serial> (not carried)`. A bare serial
    names the portal in the other portal commands; `portalrecall` refuses an item portal.
  - *Commands.* `portal` takes no serial any more; it refuses one and points to
    `#bp.aardwolf.eq.portal`. `portallevel` sets the record's level, `portaldel` forgets the
    name, `portalchange` to a text command forgets it, and `portalpurge -c` clears the records.
- **Bounce.** From a `noportal` room the cheapest recall is chained into a portal, and from a
  `norecall` room the cheapest portal into a recall, with no setting. A room that is both walks out
  first.
- **Mismatch.** On `ev_plugins.client.mapper_room_mismatch` the client gets each difference
  (name, terrain, coordinates, details, area, exits). The core mapper holds a different area and
  changed exit targets until `#bp.client.mapper.accept <uid>`. A replaced area can still be dropped
  with `#bp.client.mapper.purge -a <old>`, and a room whose exits vary can be set with
  `#bp.client.mapper.ignoreexits <uid>`. A room whose GMCP `details` contain `maze` is stored with the
  `ignoreexits` flag at once, so a maze room's changing exits are neither held nor reported.
- **Map markers and colours.** On initialize the plugin registers a room marker callback
  (`room.marker.register`), a room kind callback (`room.kind.register`) and the terrain colours (`terrain.color.register`) with the core mapper,
  and takes them back on uninitialize. The core area map draws the markers inside the room box and
  fills it with the terrain colour; see the two tables under [Map markers and terrain
  colours](#map-markers-and-terrain-colours). It also registers the `lockexit` room action the same
  way (see Exit locks).
- **Runs typed in the game.** On every `char.status` message the plugin passes on whether the GMCP
  state is 12 (running), through `character.running.set` of the core mapper, so a web client is told
  when a typed `run` starts. The plugin keeps no state and passes on what it sees; a missing or
  non-numeric state reports nothing. The core mapper keeps the running state and ignores repeats.
  It absorbs the first running report after a goto or walk, while the mapper is still moving the
  character, so that is not a second run. See
  [#469](https://github.com/endavis/bastproxy-aardwolf/issues/469) and core
  [#1224](https://github.com/endavis/bastproxy/issues/1224).
- **One run for each goto.** A goto can stop at a door, a portal or a wait, so the game reports
  several stretches of running. As the original does, the plugin marks the end of the goto with a
  hidden echo, and every stretch before the echo comes back is part of that goto
  ([#470](https://github.com/endavis/bastproxy-aardwolf/issues/470), core
  [#1226](https://github.com/endavis/bastproxy/issues/1226)).
    - **The echo.** Once no command of the goto still waits in the proxy, the plugin sends
      `echo {bastproxy goto <load> <walk>}`, or `echo self` with the same marker from level 202.
      `<load>` is new each time the plugin loads and `<walk>` is the number of the goto, so an old
      echo ends nothing. A walk needs no echo, and none is sent when the goto sent nothing.
    - **Hiding.** The marker line, plain or as `Name echo> ...` (with or without `*[AFK]*`), is
      omitted: no client sees it and no later trigger runs on it. The trigger is always on.
    - **Cancelled queue.** While a goto is awaited, `-- Input Cancelled --` and `There are no
      commands in your queue to cancel.` end it, also when you typed `stop` to the game yourself. A
      reply to a
      `stop` the mapper sent ends only the goto it was sent for, before any resume. With no reply,
      the goto ends when the wait for it ends.
    - **No level.** When the GMCP level is missing or not a number, no echo is sent, since the
      wrong form could show the marker to others. The goto is reported as ended at once.
- **A wait in a goto.** As in the original, the seconds of a `wait(N)` start after the game has
  carried out the commands before it
  ([#487](https://github.com/endavis/bastproxy-aardwolf/issues/487)). This is not tried in the
  real game.
    - **The echo.** The plugin holds the rest of the path and sends
      `echo {bastproxy wait <load> <number>}`, or `echo self` from level 202, behind the commands
      before the wait. The seconds, and `Mapper: waiting N seconds`, start when it comes back. The
      line is hidden as the end marker is. Each wait has its own number, so an old echo starts
      nothing.
    - **At once.** The seconds start at once in a walk, in a `cexit` recording, with no known
      level and for `wait(0)`.
    - **Dropped.** What drops waiting commands, such as `stop`, a new run, a disconnect or an
      unload, drops a held wait too.
    - **Cancelled queue.** While a wait is held, `-- Input Cancelled --` with no `stop` of the
      mapper unanswered means the echo was cancelled too: the goto ends, the rest is dropped and
      the client is told `Mapper: the game cancelled its queue; the goto stops`. A late reply to
      an old `stop` looks the same. `There are no commands in your queue to cancel.` changes
      nothing here. Once the seconds run, either line ends the goto but the rest is still sent,
      and a later wait starts at once.
    - **No answer.** After 30 seconds with no echo and no new room, the goto ends, the rest is
      dropped and the client is told `Mapper: the game did not answer before a wait; the goto
      stops`. Each new room with a number starts the 30 seconds again. The next run sends `stop`
      first, unless a new room came since. On the
      way to the Aylor recall room for a speedwalk, that way's own limit of 20 seconds ends the
      speedwalk first.
- **Disconnect.** Clears the current room and the pending area requests.

### Map markers and terrain colours

A room gets one marker per matching item in its comma separated details (case and spaces ignored),
once each, in the order of this table. Flags are drawn by the core mapper and get no marker here.

| Detail | Marker |
| :--- | :--- |
| `shop` | `$` |
| `bank` | `B` |
| `healer` | `H` |
| `trainer` | `T` |
| `questor` | `Q` |
| `pk` | `P` |
| `graffiti` | `G` |

**Room kinds.** The room kind callback gives the core mapper one word for what a room is. A room sends the first
item of this list that its details hold, so `safe, bank, shop` is a `shop`; a room with none has no
kind. `pk` is not a kind: it stays a marker. Unloading the plugin takes the callback back.

| Order | Kind |
| :--- | :--- |
| 1 | `shop` |
| 2 | `healer` |
| 3 | `guild` |
| 4 | `trainer` |
| 5 | `questor` |
| 6 | `bank` |
| 7 | `safe` |

The terrain colours are chosen to be close to the MUSHclient mapper's where known and are otherwise
reasonable picks; they are not sourced from a reference. A terrain not in the table gets the core
mapper's stable fallback colour.

| Terrain | Colour | Terrain | Colour |
| :--- | :--- | :--- | :--- |
| `air` | `#87ceeb` | `mountain` | `#8b7d7b` |
| `cave` | `#6b5b4b` | `road` | `#d2b48c` |
| `city` | `#a9a9a9` | `sand` | `#f0e68c` |
| `desert` | `#e6c875` | `shore` | `#e0d0a0` |
| `dungeon` | `#4b4b5a` | `swamp` | `#556b2f` |
| `field` | `#9acd32` | `underwater` | `#1e5aa0` |
| `forest` | `#228b22` | `water` | `#4169e1` |
| `hills` | `#8f9f5f` | `lava` | `#ff4500` |
| `inside` | `#c8b89a` | `jungle` | `#006400` |

### Assumed continent exits

The plugin registers an assumed-exit factory with the core mapper (`exit.extra.register`) on
load and removes it on unload. On each search the core calls it, so `path.get`, `goto`, `walkto`,
`next` and a reroute can cross continent cells the character never visited. Nothing is stored:
the assumed exits exist only inside the search, and the steps they give carry `assumed`.

- **Formula uids.** A continent area numbers its cells `base + y * width + x`. The plugin derives
  `base` and `width` from the stored continent rooms of the area (no table): the room with the
  lowest uid is the reference, the first room on another row gives the width, and every stored
  room of the area must fit. The stored columns must also be narrower than the width.
- **Skipped areas.** An area is skipped (no assumed exits, the fallback below still applies) when
  its rooms are all on one row, a room is off the formula, the width is not a positive whole
  number, or its uid span overlaps that of another accepted area (both are skipped).
- **Bounds.** The cells are the bounding box of the stored continent rooms of the area, so no uid
  outside the known grid is invented. A route that needs a cell outside the box is not found.
- **Stored rooms.** From a stored room an assumed exit is offered only in a direction whose stored
  exit leads to `-1` (unexplored), so a stored exit is never duplicated. From a cell that is not
  stored, `n`, `s`, `e` and `w` are offered to the neighbouring formula uids.
- **Impassable cells.** A heuristic: an unstored cell in the box next to a stored continent room
  that has at least one plain `n`, `s`, `e` or `w` exit but none toward that cell is never
  offered, since Aardwolf lists every exit of a room.
- **Refusal.** A refusal line (`Alas, you cannot go that way.`) while the current step is an
  assumed one is reported to the core as `blocked`, so the walk goes around. An assumed step with
  no arrival within 5 seconds is reported blocked as well. An arrival on another room is blocked
  and rerouted by the core. The refusal trigger is added on the first step of a walk.
- **Index.** The continent rooms and their exits are read once, on the first search, and kept in
  memory. `ev_plugins.client.mapper_room_changed` updates one room, and
  `ev_plugins.client.mapper_map_changed` (a batch import) drops the index so the next search reads
  the map again. Removing a room or an area, and adding or removing an exit, raise no event, so
  the index can be stale until a reload; the core still reads the live map for stored rooms.

### A walk that cannot move

While a walk walks, or a goto route is read, nine MUD lines say the character cannot move: `The
door is locked.`, regaining balance, `You fumble about drunkenly.`, `You must be standing first.`,
the boat, fly or swim line, `You can't ... while sitting.`, `You dream about ...`, `There is no
exit in that direction.` and `Alas, you cannot go that way.` The walk stops (the core keeps its
target), one `stop` is sent to the MUD, and the client is told why. The group of these triggers is
on only during a walk, and the triggers are added on the first step. The two replies to `stop`
named below are also read while a goto is awaited (see **One run for each goto**).

- **Wake, stand, resume.** For the sleeping, standing and sitting lines, the proxy waits for the
  MUD's `-- Input Cancelled --` or `There are no commands in your queue to cancel.` reply, sends
  `wake` or `stand`, and runs `#bp.client.mapper.resume`. This happens once per run: a second stop
  in the run only reports, and `#bp.client.mapper.resume` continues it. A new walk or goto, from
  any source, and any stop end a resume that is still waiting. A resume that starts no walk
  (already there, or no path) ends its claim after 60 seconds, so the next walk is not counted as
  the resumed one. Without a reply within 5 seconds the wait ends and nothing resumes. The other
  lines stop only.
- **Stop.** `#bp.client.mapper.stop`, the web client's **Stop** and Ctrl+click, and another
  plugin's `walk.clear` all reach the plugin through `ev_plugins.client.mapper_travel_stopped`.
  Like the original's `mapper stop`, the plugin then sends one `stop` to the MUD when commands may
  still be queued there: a goto or walk has sent commands, a speedwalk is walking or a grid leg is
  running, a `cexit` is being recorded, the end of a goto is still awaited, a walk step has
  had no new room, or GMCP says the character is running. Commands of a goto, walk, `cexit`, speedwalk or grid leg still
  waiting in the proxy are dropped, a portal item is put back
  and nothing resumes.
    - **A waiting resume.** While the proxy waits for the reply before it wakes or stands,
      `stop` answers `waiting resume stopped`: nothing is sent, and no `wake`, `stand` or
      resume follows. After the reply, `stop` stops the resumed walk as any walk.
    - **Not sent.** Nothing is sent when there is nothing to stop, when only a path search is
      running and none of the above holds, or on a disconnect.
    - **The plugin's own movements.** `stop` ends a speedwalk and a grid leg too, and answers
      `speedwalk of <name> stopped` or `grid walk to <target> stopped` (`travel.set` of the core
      mapper). Another plugin's `walk.clear` leaves them running.
    - **A `cexit`.** `stop` ends the recording too, and answers
      `custom exit (<command>) stopped`, with a long command cut short. Nothing is stored, also
      when the new room arrives after it. Another plugin's `walk.clear` leaves the recording.
    - **A second stop.** While an earlier `stop` is unanswered, another one is sent only when
      something was sent after it.
    - **After a stop.** `resume` continues a stopped goto or walk; for a goto the reply of `stop`
      reads `goto to <uid> stopped`, and for a goto that still waits for a `stop` it reads
      `goto search stopped`. After a speedwalk started for a room, `resume` goes for that room
      (see **After a speedwalk fallback**).
    - **A run typed to the game.** While GMCP says the character is running, `stop` also ends a
      run you typed to the game yourself: one `stop` is sent, and it answers `run stopped` when
      there is nothing else to report. A second `stop` before the reply sends nothing. One just
      after the reply, while the game still reports the run, is sent too.
- **A new run stops the old one.** As in the original, a new goto, walk, `cexit` or speedwalk does
  not send its commands behind an older run. This holds for the typed commands, `next`, `resume`,
  the web client, and `goto.start`, `walk.start`, `walk.restart` and `speedwalk.run` of other
  plugins. It uses `travel.hold.register` of the core mapper, which asks the plugin before a path
  is searched.
    - **Under way.** A run is under way while the end of a goto is awaited, a walk step has had no
      new room, a grid or speedwalk move is unanswered, a `cexit` is being recorded, a `stop` is
      unanswered, or GMCP says the character is running and no `stop` reply, timeout or echo has
      answered that yet. With nothing under way, no `stop` is sent and nothing waits.
    - **The wait.** The plugin drops what still waits in the proxy, puts a portal item back and
      sends one `stop`. The new run starts on the MUD's reply, or after 5 seconds without one. Its
      path starts from the room the character is in then.
    - **Newest wins.** Only one run waits; a newer one replaces it, with no second `stop` unless
      something was sent after the first. `stop`, a disconnect and an unload drop the waiting run.
    - **Walks.** A goto, `cexit` or speedwalk also ends an active walk, so that it sends no step
      into the new run. The steps, reroutes and detours of a walk never stop it. `resume` can
      continue a walk that a `cexit` ended.
    - **The plugin's own movements.** A speedwalk or grid leg under way is cancelled. When a
      speedwalk starts while a run is under way, it waits for the `stop` and then goes on,
      to the recall room first when needed. The hand-over from a speedwalk or grid leg to its
      room waits the same way when the game still reports a run.
- **`room.wrongdir`.** Like the original's GMCP `room.wrongdir` handler, the message stops a
  running walk or goto, sends `stop` and reports. It does not resume.
- **Assumed continent steps.** `There is no exit in that direction.` and `Alas, you cannot go that
  way.` on an assumed step are left to the refusal handling above, which reroutes.

### Walking across unvisited continent cells

The assumed exits above let the core search find most of these routes. The grid fallback stays
for the rest: skipped areas and routes that need cells outside the box. When a `walkto` or
`next`, typed or from the web client, reports `no path` and the character stands on a continent
cell, the plugin tries it. A continent room has map coordinates, and a path the character has
never walked has no stored exits, so the plugin sends plain `n`, `s`, `e` and `w` moves toward a
stored room that does lead on, then hands over to the core walk.

- The target is the stored room with a cell that is nearest by grid distance, among at most 5
  candidates, that has a stored path to the target (`path.get`, from that room). A target that is
  itself a room of the same continent is the only candidate and needs no search.
- Each move goes toward the goal cell, x before y. A refused move (the line `Alas, you cannot go
  that way.`, or no new room within 5 seconds) is remembered for that cell, so the other axis is
  tried, then the next candidate, then the leg stops and says why.
- An arrival off the expected cell restarts toward the same goal from there, up to 5 times. Each
  goal has a move budget of twice its distance plus 10. A room that is not a cell of this
  continent hands the walk over from there. At the goal cell the plugin calls `walk.start`, with
  portals and recalls off when you typed `-n`. The core mapper does not show the plugin a web
  request's `portals: false`, so such a walk is handed over with portals; the web client does not
  send that option.
- The moves are sent and never stored as exits. A `walkto`, `next`, `goto` or `resume`, from any
  source, cancels the leg: at once when typed with an argument, otherwise when its path is found
  or it is reported to have failed. A `stop`, a disconnect, an unload and a speedwalk cancel it
  too.
- A `goto` with no path starts no grid leg. Whatever asked for it (a typed `goto`, a click in the
  web client, `goto.start` of another plugin or `resume`), the core mapper says `no path to
  <uid>`. From a continent cell, when no speedwalk starts for it (see **Fallback** below), the
  plugin then adds a line telling you to use `walkto`. A `goto -n` gets no line when there is a
  path with portals and recalls. A `goto` that waits for a `stop` is judged from the room after
  it.
- Only `walkto` and `next` start the fallback, not another caller of `walk.start`, `resume` or
  the hand-over itself. The plugin reads the typed arguments through `commands_args_modify`
  without changing them, and learns of the rest through `walk_started`, `goto_started`,
  `goto_failed` and `walk_failed`.

### The area list

`readareas` sends `areas keywords` and stores every area it lists, so the mapper knows the full
name and level range of areas you have never entered. Features that match a full area name to an
area (for example scanh) then also recognise those areas.

- **What is read.** The MUD indents the `[ Listing all areas in range ... ]` line and ends every
  line with a carriage return; every line pattern allows leading and trailing whitespace. After
  the start line comes a header
  `From To   Lock  <fourth column>   Area Name`; the fourth column must be `keyword` (any case), or
  the read fails. Each row is `from to [lock] keyword  name`; the lock column may be missing, and
  then the lock is 0. A row counts only between the header and the dashed line of 63 `-`. The read
  ends at the `'Lock' means you cannot enter until you are that level or higher.` line, or at a
  prompt that follows the dashed line. A prompt before that, no rows, more than 600 lines (lines
  before the listing included) or a missing header fail the read.
- **Merge rule.** Each area is written with `map.batch.add`, replacing the stored row, built from
  the stored one so nothing is lost: a stored non-empty name is kept (otherwise the listed name is
  used), the stored flags are kept, and the stored details are kept with `from`, `to` and `lock`
  added or updated.
- **GMCP carry-over.** A later GMCP `room.area` message replaces the area row, so the plugin copies
  the stored `from`, `to` and `lock` into the new details when the message does not have them.
- **Fix-up table.** The MUD cuts some long names; these are put back:

    | Listed | Stored |
    | :--- | :--- |
    | `The Abyssal Caverns of Sahuagi` | `The Abyssal Caverns of Sahuagin` |
    | `The Darkside of the Fractured` | `The Darkside of the Fractured Lands` |

- **Gagging.** The plugin queues the command through the `mudcmds` plugin, which hides the reply
  from the clients (a hide window that starts at the `[ Listing all areas ...` line and holds at
  most 602 lines). Side effects: the blank line before the listing is still shown, and the prompt
  after the reply is hidden. An `areas keywords` you type yourself is never hidden and never read.
- **Timeout.** `mudcmds` frees its queue after 20 seconds without the end of the reply and raises
  `cmd_mapperareas_timeout`; the plugin then drops the read and tells the client. A disconnect
  also drops a read.
- **Client messages.** `Mapper areas: N areas read`, with
  ` (automatic: area <zone> was unknown)` added for an automatic read, or
  `Mapper areas: the area list could not be read (<reason>)`.

#### Automatic read

When the character enters a room whose area the mapper has no name for, the plugin reads the area
list itself, once. It also checks the cached room when the `character_active` hook runs. The
guards, checked cheapest first, are all needed to send it:

1. the `autoareas` setting is on (the default);
2. no read is queued or running;
3. the zone is a non-empty string that no automatic read was started for this session;
4. the mapper has no stored area for the zone, or the stored area has an empty name;
5. the character is active;
6. at least 600 seconds have passed since a read last started.

There is no retry: a failed read is not repeated for the same zone; only a new unknown zone, after
the cooldown, starts another. The guards exist because repeated automatic commands can look like
botting to the MUD. The zones read and the time of the last read survive a reload and a
disconnect; a manual `readareas` is not held back by the cooldown but still starts the cooldown.

### Speedwalks from Aylor recall

Aardwolf's `speedwalks` command lists the route from the Aylor recall room to every area. Some
routes end in a step that is not a direction (`sleep`, `dance`, `enter hole`), and the map has no
exit for it, so a `goto` into such an area finds no path. The plugin stores the routes, walks one
when asked, and learns the missing step as a custom exit.

- **Capture.** The reply is read whether you type `speedwalks`, `speedwalks -r` sends it or the
  plugin asks for it itself (see *Automatic read*). The start is the line `Directions from Aylor recall`, then the column header
  and the dashed line. Each row is the area name in 30 characters, two spaces, then the route. The
  read ends at a blank line or a prompt, and a reply with no rows, a missing header or more than
  600 lines fails and keeps what is stored. The routes are kept in `speedwalks.txt` in the plugin
  data directory, and a new read replaces them all.
- **Automatic read.** When the character becomes active and no speedwalks are stored, the plugin
  queues `speedwalks` once (the `character_active` plugin hook, after the area read, so the names
  match). The mudcmds queue sends it and hides the reply, as it does for the area read; a
  `speedwalks` you type, and its reply, are shown. It sends at most once per connection: a failed
  read does not loop, and a disconnect clears the flag so the next connection tries once more.
  `speedwalks -r` always sends. Nothing is sent while the store holds speedwalks.
- **Read on demand.** When `speedwalk.run`, `speedwalk.goto` or the no-path fallback needs a route
  and none are stored, the plugin queues the same read and tells the client `no speedwalks stored
  yet, reading them now; try again after`. It does not continue the request: `speedwalk.run` and
  `speedwalk.goto` return False and the caller retries once the read ends. If the one automatic
  read was already spent the client is told to use `speedwalks -r`.
- **Area names.** A name is matched to an area keyword through the stored areas (read them with
  `readareas`), after the same fix-up table. A name that one row and one area have is stored under
  the keyword. A name that is listed twice (`The School of Horror`), shared by areas or unknown is
  stored under the name, with `#1`, `#2` after a repeated one, and no keyword.
- **Routes and notes.** The text is split on `;` and each command is stripped, so `; ` works. It is
  a route when one command is a `run`; anything else (`See 'help duel'.`, `Hidden!`,
  `Unreachable!`, the Vidblain coordinates, an empty text) is stored as a note with no route.
- **Walking a route.** The route is walked one command at a time, never sent whole. `run 2s8e` is
  expanded to ten moves, a bare direction is a move, `open n` and `op n` are door steps that go out
  in front of the next move, and any other command is an other step. The next step goes out when a
  new room arrives. A step waits `cexittimeout` seconds for it: a move that times out, a refused
  move (`Alas, you cannot go that way.`) or a warded or locked door stops the walk and says why;
  a closed door is remembered as a door, opened and the move sent again once.
- **Learning.** The room an other step was sent in and the new room it led to get a custom exit
  with that command, as `cexit` records one, so a path search reaches the area afterwards. An other
  step that times out learns nothing, and the rest of that walk learns nothing, so a late arrival
  is never credited to a later command.
- **Fallback.** When a `walkto` or `next`, typed or from the web client, reports `no path`, or a
  `goto` from any source does (a typed `goto`, a web click, `goto.start` or `resume`), the plugin
  looks for a route of the target room's area before the continent grid fallback or hint. A
  `goto -n` gets it only when there is no path with portals and recalls either. It applies only
  when the room is stored and is not a continent room, the area has a route and the character is
  not in that area. The character goes to the Aylor recall room (`32418`, the value on the owner's
  map; the mapper has no other source for it) with a whole-path `goto`, unless it is there. The
  speedwalk ends at once when that `goto` fails, and after 20 seconds without reaching the room.
  It walks the route, and on the first arrival in the room's area drops the rest and calls
  `goto.start` for the room. The plugin's own two `goto`s start no fallback and no hint when they
  fail; your own `goto` to the same room replaces them and is handled as yours. A new `walkto`,
  `next`, `goto` or `resume` cancels it as it cancels a grid leg (see above), except the `goto` of
  its own recall leg. A `stop`, a disconnect and an unload cancel it too. A run under way is stopped before the route
  starts (see **A new run stops the old one**).
- **After a speedwalk fallback.** The plugin names the room you asked for to the core mapper
  (`travel.destination.set`). After a stopped or failed speedwalk, `resume` goes for that room,
  with the same portal and recall choice: it finds a path, or starts the speedwalk again.
  `where` with no room names it.
    - **While it is under way.** A typed `resume` stops the speedwalk and starts again for the
      room. When something was sent to the game, one `stop` goes first. The client is told what
      was stopped.
    - **The automatic resume.** After the plugin wakes or stands you on the way to the recall
      room, it does the same, with no second `stop`. It still resumes only once per run.
    - **Forgotten.** The room is forgotten when you reach it, when a newer goto or walk starts,
      and on a disconnect. If it is no longer in the map, `resume` says `no path to <uid>`.
    - **By name.** `speedwalk.run` is for no room, so it changes none of this.
- **APIs.** `speedwalk.get(area)` returns the stored `key`, `name`, `keyword`, `route` and `note`,
  or None. `speedwalk.run(area)` goes to the Aylor recall room, walks the route and learns its
  steps, cancelling a grid leg, and returns False when the area has no route that can be read, no speedwalks are stored (it starts
  the read) or a speedwalk is running.
  `speedwalk.goto(uid)` is the fallback for one room, and counts as asking for that room for
  `resume`; `speedwalk.run` does not. Apart from the read above, nothing is sent
  unless a caller asks.
- **Limits.** A row with no `run` command is a note, even when it is a route. The Aylor recall uid is a
  constant. The plugin cannot tell a late arrival of a step that timed out from the next one, so
  after such a timeout later arrivals are only matched to moves, never learned. A web `walkto`
  sent without portals is resumed with them after a speedwalk, because the plugin is not told
  that option; the grid fallback has the same limit.

### Learning custom exits from your commands

The mapper learns a custom exit from a command you type, without relying on prompts, so it works
with `noprompt` on or off.

- **Candidate.** A command you sent that is not a direction and is followed by a room change. It
  counts only when the room change is the next thing: no other line went to the MUD in between
  (`climb tree;n` teaches neither), and the room changes within `cexitlearnwindow` seconds.
  A command that does not move you simply times out.
- **Confirm twice.** The first sighting (from room, command, to room) is kept as pending. The same
  result a second time adds the exit; a second sighting in a different room discards the
  candidate. An exit with that command in the room already, such as one you added by hand, is
  never changed by a sighting that agrees with it. `cexitpending` lists the pending candidates and
  `cexitpending -c` clears them.
- **Unlearning.** The mapper records each exit it learned (`cexitlearned.txt`). When you type that
  command and land in a different room than the learned exit leads to, the mapper removes the exit
  and never learns that command from that room again (`cexitunreliable.txt`). Only an exit it
  learned itself is ever removed: one you added or replaced by hand, or learned before this
  record existed, stays. `cexitdel`, `cexit -t` and `cexitpurge` also drop the record. A portal
  use reported right after the landing restores the removed exit. `cexitpending -u` lists the
  commands given up on and `cexitpending -u -c` lets them be learned again.
- **What is learnable.** Aardwolf's own commands are ignored (the `cexitlearnignore` setting holds
  the list) except the `cexitlearnkeep` words, which default to `enter sleep wake rest sit stand
  say give buy put drop drink pour fill read listen ring pick fly land`. A word that is not an
  Aardwolf command (`climb`, `pull`, `swim`, `jump`) is learnable. A typed abbreviation resolves to
  the first command in the MUD's own order that starts with it (`ca` is `cast`, `ent` is `enter`).
  Directions are never learned.
- **Not learned.** The mapper's own walking and speedwalks, lines other plugins send, and `enter`
  when the eq plugin reports a portal use for that move.

### Limitations

- The end of a goto is read from the echo, which has these limits. If your prompt does not end in
  a new line, the marker can arrive on the same line as the prompt and is then neither hidden nor
  read; the `promptfix` plugin prevents that. An echo still in the game when this plugin is
  unloaded for good is shown, since no trigger is left. An echo that never comes back is not timed
  out: runs you type are not reported until the next goto or walk with steps,
  `#bp.client.mapper.stop`, a new run (which sends `stop`), a cancelled-queue line or a disconnect.
  It is not known whether the
  live game answers `echo` while you are asleep, fighting, writing a note or in an editor; where it
  takes input as text, the marker lands in that text, as the commands of the goto do.
- The echo before a wait in a goto has the same limits. When it is not read, the goto ends after
  30 seconds with no new room.
- A walk step the MUD refused, with no new room since, still counts as under way: the next goto,
  walk, `cexit` or speedwalk sends one `stop` that has nothing to cancel and waits for its reply.
- The nine not-ready lines are taken from the original plugin, and their wording on the live MUD is
  not verified. Only the bare `The door is locked.` line is matched by them; the door lines that say
  `is locked and you do not have a key.` or `is locked from the other side.` keep their door handling.
- Custom exit learning uses a timer only. The core flags a MUD line as a prompt (`is_prompt`)
  when an IAC GA or IAC EOR follows it, but with `noprompt` on Aardwolf's replies reach plugins
  with no line flagged (measured in #328), so there is no end-of-output marker to use. Any send in the window
  cancels learning. A MUD-side alias is learned under the alias name, an abbreviation is stored as
  typed, and lines from client aliases, `loop` and `actions` count as your input.
- The assumed exits depend on the width derived from the stored rooms, so an area with rooms on
  one row only gets none. The impassable-cell rule is a heuristic, and the water and no-boat
  refusal lines are unknown (they end as a timeout).
- The grid fallback is unverified against the live MUD: the refusal line is the one text it
  reads, the water and no-boat refusals are unknown (they end as a timeout), and the y direction
  (south as `y + 1`) is assumed from the core map convention. Arriving on the cell opposite the
  expected one stops the leg with `grid direction mismatch`.

- Portal items: the wear slots (`portal` and `hold`), that `enter` alone takes the worn portal, and the lines
  Aardwolf prints when it refuses a portal are still to be confirmed against the live MUD. Only the
  `noportal` line is a trigger. The put-back sends its commands on the room change, so a portal
  that eq has not yet seen moved is not moved back. A portal to the room it starts from is never
  learned, since there is no room change. A portal refused with another line ends in the 5 second
  timeout; how long a portal really takes is not yet measured on the live MUD. A portal refused
  with a line other than the `noportal` one can teach the wrong room when the player walks within
  5 seconds (see the eq plugin's known limit); the next use corrects it.
- The import is batched: it writes through the core mapper's `map.batch.add` in batches of at most
  1000 rows, each one transaction, so a large map takes seconds. The proxy stays responsive: the
  file is read in a thread and the loop runs between batches.
- No search covers all areas; `here` or one area id only.
- `|` is the proxy command separator and cannot be part of a custom exit or portal command; use
  `;`. Quote words with an apostrophe.
- `goto` and the `walk_step` event report only the commands before the first wait of a step.
- Doors: a locked door the pre-step had already tried to open costs one retry before the walk
  goes around. The exits tag has to be on in the MUD (option or tag) for the early `open`; the
  plugin does not turn it on. The door lines are unverified against the live MUD.
- The early `open` assumes the exits line arrives before the room's GMCP move; this is not
  verified on the live MUD. If it came after, the first step would get no `open` and the closed
  line would handle the door.
- The order of the exits line and the room's GMCP move is not verified on the live MUD, so door
  memory never trusts it: a door is learned from an exits line only when the line's full set of
  plain directions, open and closed, equals the plain exits stored for the room it would be
  attributed to, and not also those of the other candidate room (the previous room on arrival;
  the current and previous rooms at the pre-step). A wrong order, an exit the map has not stored
  yet or two rooms with the same plain exits means the door is not learned (a debug line says
  why), never learned on the wrong room. The early `open` is unaffected. No command clears a door or warded flag; a flag the plugin learned wrongly stays.
- Direction words are matched whole: `north` and `down` count as directions for doors, an
  abbreviation such as `dow` does not, and Aardwolf has no diagonals.
- A blind character may see the noportal and norecall lines differently; the old MUSHclient plugin
  checked for blindness first, this one does not.
- If the core mapper is reloaded without this plugin, the callbacks are lost until the plugin is
  reloaded. The commands under `#bp.client.mapper` come back by themselves when the core mapper
  reloads.

## Commands

The commands are `#bp.client.mapper.<command>`, listed in an `aardwolf.mapper` section, with "Added
by aardwolf.mapper" in their help. The old `#bp.aardwolf.mapper.<command>` names still work but are
deprecated.

| Command | Output |
| :--- | :--- |
| `importmush <path>` | Copy a MUSHclient `Aardwolf.db` into the map, with progress lines and a summary. |
| `readareas` | Send `areas keywords` and store each area's name and level range (see [The area list](#the-area-list)). Fails while a read is running or the character is not active. |
| `speedwalks [filter] [-r]` | List the stored routes and notes from Aylor recall, or with `-r` send `speedwalks` and store the reply (see [Speedwalks from Aylor recall](#speedwalks-from-aylor-recall)). `-r` fails while a read is running or the character is not active. |
| `shops [here\|<area>]` | The rooms of an area with a `shop` or `bank` detail. |
| `train [here\|<area>]` | The rooms of an area with a `trainer` detail. |
| `quest [here\|<area>]` | The rooms of an area with a `questor` detail. |
| `notes [here\|<area>]` | The rooms of an area that have a note, with the note text. |
| `cexit <command> [-l LEVEL] [-T SECONDS] [-t TOUID] [-f FROMUID]` | Record a custom exit, or add it with `-t`. |
| `cexits [here\|thisroom\|<area>]` | The custom exits of the current area, the current room or an area. |
| `cexitdel [command]` | Delete a custom exit of the current room, or all of them. |
| `cexitpending [-c] [-u]` | List the custom exits seen once and waiting for a second sighting; `-c` clears them; `-u` lists the learned exits removed for landing elsewhere, `-u -c` clears that list (see [Learning custom exits from your commands](#learning-custom-exits-from-your-commands)). |
| `cexitpurge [here\|all\|<area>] [-d] [-c]` | Count, or with `-c` delete, the custom exits of an area or of every area; `-d` takes only those named after a direction (listed without `-c`). |
| `lockexit [exit] [-r ROOM] [-l LEVEL]` | List the exits of a room, show the lock of one, or set it. |
| `doors [-r ROOM]` | List the exits of a room remembered as doors, and which are warded. |
| `portal <command> [-l LEVEL] [-t TOUID] [-r]` | Add a portal that leads to a room. A portal item is learned when used through eq's `portal`; a serial is refused. |
| `portals [filter]` | The numbered portals and recalls, sorted by area. |
| `portalchange <#N\|command> <new command>` | Change the command of a portal. |
| `portallevel <#N\|command> <level>` | Set the level a portal needs; 0 for none. |
| `portalrecall <#N\|command>` | Switch a portal between portal and recall. |
| `portaldel <#N\|command>` | Delete a portal. |
| `portalpurge [-c]` | Count, or with `-c` delete, every portal and recall, and forget the portal items learned. |

A search defaults to `here`, the area of the current room, and fails with "the current room is not
known" when there is none. An area id is lowercased and matched exactly. The core `table.format` prints
the table, like the core `find` command, in room uid order. Its title is, for example, `Mapper shops in
aylor: 2 rooms`, and its columns are uid, name, area and found (the details that matched).

**Go column.** When the core `plugins.client.mapper` plugin is loaded, `shops`, `train`, `quest`,
`notes`, `cexits` and `portals` add a trailing **Go** column. A row with a real room shows `(w) (g)`;
in the web client `(w)` runs `client.mapper.walkto <room>` and `(g)` runs `client.mapper.goto <room>`,
and a telnet client sees the same aligned text. A row without a real room (empty, 0 or -1) has no
links. The room is the one found for a search, the source room of a custom exit (where you use the
exit, and where `cexitdel` works from), and the destination of a portal (`walkto` starts with portals
enabled, so it reaches the destination through one). The code is shared with the statdb `mobkills`
Go column in `src/aardwolf/_libs/golinks.py`. `lockexit` and `doors` have no Go column.

The detail searches match the comma separated details of a room, whether it was captured from GMCP or
imported. An area with no stored rooms reports "area <x> has no mapped rooms"; an area with no match
reports "No shops found in aylor".

### Custom exits, locks and portals

- **Recording.** `cexit open north;wait(2);north -l 50` needs a known current room. Every
  `wait(N)` must be over 0 and at most 40, and a bad command is refused before anything is sent. The command is sent the way a walk sends it. The next room that differs from the
  one it left stores the exit, at cost 1, with the requirement of `-l`, and the client gets
  `Mapper: custom exit <from> (<command>) -> <to>`. With no new room after the timeout
  (`-T`, 2 to 40 seconds, default the `cexittimeout` setting, which is 5, plus the waits) the client is told and nothing is stored. An
  exit that leads back to the same room therefore times out.
- **A run under way.** `cexit` first stops it (see **A new run stops the old one**). It answers
  `Mapper: waiting for the run to stop before recording custom exit (<command>)`, reads the current
  room after the wait and records from there; with no known room it says so and sends nothing.
  `#bp.client.mapper.stop` drops a waiting `cexit` (`waiting custom exit stopped`).
- **Stopping.** `#bp.client.mapper.stop` while the exit is recorded ends the recording: one `stop`
  is sent to the MUD, the commands behind a `wait(N)` are not sent and nothing is stored (see
  **Stop** above). The original still sends the commands behind the wait, and can store a
  move that lands after the `stop`.
- **A new run while recording.** A new goto, walk, `resume`, speedwalk or second `cexit` drops the
  recording, as it drops a waiting `cexit`, and says
  `Mapper: custom exit (<command>) is not recorded, a new run began`. Nothing of the dropped one is stored, also when its new room arrives late. A second
  `cexit` with a refused argument leaves the recording as it is.
- **After it ends a walk.** A `cexit` typed during a walk ends that walk. Once the character has
  moved on, `#bp.client.mapper.resume` finds a new path from there to the same room.
- **Direct.** With `-t` the exit is stored from `-f` (default the current room) to that room and
  nothing is sent. Both rooms must be known and differ.
- **Directions are not custom exits.** `cexit` refuses a bare direction letter or word (`down`,
  `N`, `east`), recording or with `-t`: the same move is already the plain exit, so the exit would
  only repeat it. `cexit n` therefore no longer overwrites a plain exit's target. Custom exits
  stored this way earlier still show in `cexits`.
- **`cexitpurge`.** Without `-c` it only counts. With `-c` the removal runs in short slices, so
  `all` does not stall the proxy. With `-d` only the custom exits named after a direction are
  taken: without `-c` they are listed, with a count line, and nothing changes; with `-c` they are
  deleted and the plain exits and the other custom exits stay. The door flags on the plain twin
  stay. Nothing runs on its own; the command only acts when you give it.
- **`lockexit`.** With no exit it lists the room's exits and their levels. With an exit and no `-l` it
  shows the level. `-l N` keeps the target and cost and sets the level; `-l 0` removes the lock.
  The door and warded flags stay either way.
- **`doors`.** Lists the exits of the current room (or `-r ROOM`) remembered as doors, sorted by
  direction, with the room each leads to and whether it is warded. A room with none says so. The
  core `showroom` also shows the keys under `requires`.
- **`portal`.** The target defaults to the current room. `--recall` stores the portal as a recall.
  Adding a command under the other kind removes the old one. `portals` numbers the full list, and a
  filter (part of an area id) keeps those numbers. `#N` or the exact command, in quotes when it has
  spaces, names a portal in the other portal commands. `portalpurge` and `cexitpurge` need `-c`.
- **Bounce.** There are no bounce portal or bounce recall commands: the core path search already
  picks the cheapest portal or recall to leave a `noportal` or `norecall` room.

### Importing a MUSHclient map

- **Path.** One argument, an absolute path or one starting with `~` (the home directory of the user
  running the proxy). Quote a path with spaces. A relative path is refused, because the proxy's
  working directory means nothing to a client.
- **Read-only and checked first.** The file is opened read-only and validated before anything is
  written: a file that is not SQLite, or lacks the `rooms`, `exits` or `areas` tables and their
  columns, is refused and nothing is written. Older databases without `noportal`, `norecall`,
  `ignore_exits_mismatch`, `exits.level` or `bookmarks` import too.
- **Captured data wins.** The import only fills gaps, so importing again is safe and writes nothing.
  An area is added only when unknown. A room is added only when unknown; a stored room only gains the
  `norecall`, `noportal` and `ignoreexits` flags it lacks. A stored exit keeps its target (unless unexplored), its
  requirement (unless it has none) and its cost. A note is set only when the room has none.
- **Progress.** The client gets `Mapper import: <phase> <done>/<total>` at the start of the areas,
  rooms and exits phases and after every batch, then a summary. Only one import runs at a time.

| MUSH | Mapper |
| :--- | :--- |
| `rooms` name, area, terrain, x, y, z | the same room fields |
| `rooms.info` | `details["details"]`, the shape of a captured room |
| `rooms.noportal`, `rooms.norecall` | the `noportal` and `norecall` flags |
| `rooms.ignore_exits_mismatch` | the `ignoreexits` flag |
| `exits` dir, fromuid, touid | an exit; `*` and `**` portals and recall carry over |
| `exits.level` above 0 | the requirement `{"level": n}` |
| `bookmarks.notes`, else `rooms.notes` | the room note |
| `areas` name, flags, texture, color | the area name, flags and details |

A room whose uid is not a positive integer (such as `nomap_...`), and its exits and notes, is skipped
and counted, as are exits to or from a room that is not imported. A custom exit named after a
direction (`down`, `East`) in a room is skipped and counted too, as the plain exit already covers it.

**Not imported:** `storage` (the bounce portal and bounce recall, which are serialised Lua; the core
path search chains recall and portals itself, so no setting is needed), `environments` and `rooms.building`.

## Web pages

With the core web server enabled (see the
[web server](https://github.com/endavis/bastproxy/blob/main/docs/web-server.md) and the
[web system](https://github.com/endavis/bastproxy/blob/main/docs/claude/web_system.md)), the plugin
serves three tables on the core web server. A browser needs the session login of the web server, and
the pages are read only (GET). Each table sorts, filters and pages through the core table controls,
and its rows are the rows of the matching text command, built by the same code.

| Path | Same rows as | Query keys |
| :--- | :--- | :--- |
| `/aardwolf/mapper/portals` | `portals` | none |
| `/aardwolf/mapper/cexits` | `cexits` | `area`, `show` |
| `/aardwolf/mapper/places` | `shops`, `train`, `quest`, `notes` | `area`, `kind` |

- **Column names.** The `#` column of `portals` is the portal number, `To` is the destination room
  and `Level` is the required level (on `portals` and `cexits`). The core web plugin shows these full
  names in the header, with the label in brackets after them. The other labels are whole words.
- **`area`** is an area id, in any case; it defaults to the area of the current room. An area with no
  mapped rooms, or an unknown current room, is a 404. An id over 100 characters is a 400.
- **`show`** on `cexits` is `cexits` (the default) or `locks`. `locks` lists every exit of the area
  with a requirement level above 0, plain exits included, in the same columns.
- **`kind`** on `places` is `shops` (the default), `train`, `quest` or `notes`; any other value is a
  400.
- **Links.** The area and name cells link to the room and area pages of the core client mapper
  (`/client/mapper/room?uid=` and `/client/mapper/area?uid=`). A link cell sorts and filters by its
  text.
- **Routes.** The plugin adds the routes when it loads, only if the web plugin is loaded, and removes
  them when it unloads.

## Settings

| Setting | Default | Meaning |
| :--- | :--- | :--- |
| `cexittimeout` | `5` | Seconds `cexit` waits for the new room when `-T` is not given. It must be 2 to 40, the range `-T` accepts; any other value is refused and the old one kept. |
| `autoareas` | on | Read the area list automatically when an area without a name is entered (see [Automatic read](#automatic-read)). |
| `cexitlearn` | on | Learn custom exits from the commands you type. |
| `cexitlearnwindow` | `2` | Seconds a room change may follow the command, 1 to 10. |
| `cexitlearnignore` | the Aardwolf command list | Words never learned. |
| `cexitlearnkeep` | 20 words | Aardwolf commands that are learnable anyway. |

The setting `cexittimeout` is read each time `cexit` runs, and `autoareas` each time a room is
entered, so a change needs no reload.

## Events used

| Event | Use |
| :--- | :--- |
| `ev_plugins.aardwolf.move_room` | store the room entered and make it current |
| `ev_libs.net.mud_gmcp_room.info` | take the first room when there is no current room |
| `ev_libs.net.mud_gmcp_room.area` | store the area the MUD sent |
| `ev_libs.net.mud_gmcp_char.status` | tell the core mapper whether the state is running (12) |
| `ev_plugins.client.mapper_room_mismatch` | tell the client about a contradicting room |
| `ev_libs.net.mud_muddisconnect` | forget the room, the pending areas and waiting commands |
| `ev_plugins.client.mapper_goto_started` | send the echo that marks the end of the goto; cancel a speedwalk or grid leg |
| `ev_plugins.client.mapper_goto_failed` | for a `goto` that is not the plugin's own, cancel a speedwalk or grid leg, and after a `no path` start the speedwalk fallback or give the `walkto` hint; end a speedwalk whose `goto` to the recall room failed |
| `ev_plugins.client.mapper_walk_started` | cancel a speedwalk or grid leg |
| `ev_plugins.client.mapper_walk_failed` | drop the commands still waiting after a wait; stop reading door lines; for a walk you asked for, cancel a speedwalk or grid leg; start the fallbacks after a `no path` of `walkto` or `next` |
| `ev_plugins.client.mapper_travel_stopped` | send `stop` to the MUD, cancel the plugin's own movements and forget a run that waits for a `stop` |
| `ev_plugins.client.mapper_walk_step` | start reading door lines; age the exits line; time out an assumed step |
| `ev_plugins.client.mapper_walk_done` | stop reading door lines |
| `ev_plugins.client.mapper_room_changed` | update the assumed continent exit index |
| `ev_plugins.client.mapper_map_changed` | drop the assumed continent exit index |
| `ev_to_mud_data_read` | watch the commands you send for custom exit learning |
| `ev_plugins.aardwolf.eq_portal_used` | skip or undo a learned exit that was a portal use |
| `cmd_mapperareas_timeout` | drop an area list read that got no end |
| `cmd_mapperspeedwalks_timeout` | drop a speedwalks read that got no end |
| `ev_plugins.core.commands_args_modify` | read, never changed: see which walk command was typed with arguments, and whether `-n` was given; cancel a speedwalk or grid leg at once |

## Published values

The plugin publishes named values about the current room that an action condition reads with a
`state:` prefix (see the core documentation of conditions). They come from the room as it was sent
to the core mapper, so a flag the plugin added is included. Each value is set only when it changes.
A disconnect removes all of them, and so does a room without a number (a nomap room); the next room
publishes them again. Unloading the plugin removes them too.

| Name | Value |
| :--- | :--- |
| `aardwolf.mapper.room.uid` | The uid of the current room, as text |
| `aardwolf.mapper.room.is_shop` | `true` when the room details list `shop` |
| `aardwolf.mapper.room.is_bank` | `true` for `bank` |
| `aardwolf.mapper.room.is_healer` | `true` for `healer` |
| `aardwolf.mapper.room.is_trainer` | `true` for `trainer` |
| `aardwolf.mapper.room.is_questor` | `true` for `questor` |
| `aardwolf.mapper.room.is_pk` | `true` for `pk` |
| `aardwolf.mapper.room.is_graffiti` | `true` for `graffiti` |
| `aardwolf.mapper.room.is_maze` | `true` for `maze` |
| `aardwolf.mapper.room.is_noportal` | `true` when the room has the `noportal` flag |
| `aardwolf.mapper.room.is_norecall` | `true` when the room has the `norecall` flag |

The flags `noportal` and `norecall` are set when the MUD refuses a portal or a recall in the room,
so they turn `true` at that moment. `is_questor` marks a room with a questor, not the room of the
quest target; the [quest plugin](quest.md#published-values) publishes that one.

For example, to quest when you reach the questor:

```
#bp.client.actions.add atquestor --when "state:aardwolf.mapper.room.is_questor=true" -s mud "quest request"
```

## Parity with the original mapper

The original is the MUSHclient GMCP mapper: `aard_GMCP_mapper.xml` (**X** below), `aardmapper.lua`
(**M**) and `mapper_continents.lua` (**C**), compared at the package's version of 2026-11-21
([#424](https://github.com/endavis/bastproxy-aardwolf/issues/424)). Every difference has an owner
decision of 2026-12-31, unless another issue is named. The last column is one of:

- **same**: it does the same, from the same place.
- **swap**: the same action through a different mechanism, approved.
- **approved**: it differs, and stays so.
- an issue: a gap that will be closed there.

A core command is `#bp.client.mapper.<name>`. The commands of this plugin have the same form.

### Commands of the original

| Original `mapper ...` | Lines | Here | Decision |
| :--- | :--- | :--- | :--- |
| `find <text>`, `"<text>"` for the exact name | X 2721 | `find`, `find -e`; `%` and `_` are plain characters | swap |
| `find` with over 50 matches lists nothing | X 2277 | lists the first `find_limit` rooms | approved |
| `area <text>` | X 2679 | `find <text> -a` | swap |
| `list <text>` | X 1399 | `find`, which lists rooms with no path too | swap |
| `quicklist on/off`: sort by distance when off | X 5566 | `find` lists by uid | [core #1206](https://github.com/endavis/bastproxy/issues/1206) |
| `shops`, `train`, `quest`, `notes`: all areas with no argument, `here`, or part of an area name | X 2739, 2944 | the current area, or one exact area id | [#457](https://github.com/endavis/bastproxy-aardwolf/issues/457) |
| `heal` | X 2809 | none | [#457](https://github.com/endavis/bastproxy-aardwolf/issues/457) |
| `bookmarks` (same as `notes`), `notes thisroom` | X 346, 2951 | `notes`; none for the current room | [#457](https://github.com/endavis/bastproxy-aardwolf/issues/457) |
| `next [index]` after `find`, `area`, `shops`, `train`, `quest`, `heal`, `notes` | X 2224 | after `find` only | [core #1206](https://github.com/endavis/bastproxy/issues/1206), [#457](https://github.com/endavis/bastproxy-aardwolf/issues/457) |
| `areas [name]` | X 1360 | the web page `/client/mapper` | [core #1205](https://github.com/endavis/bastproxy/issues/1205) |
| `unmapped [here/area]` | X 1696 | `find -u`, only for exits to `-1` | [core #1205](https://github.com/endavis/bastproxy/issues/1205) |
| `thisroom` | X 1659 | `showroom` | swap |
| `showroom <id>` draws the map around that room | X 5250 | `showroom <uid>` prints it as text | [webclient #260](https://github.com/endavis/bastproxy-webclient/issues/260) |
| `where [id]`, the last destination with no id | X 2900 | `where <uid>` | [core #1209](https://github.com/endavis/bastproxy/issues/1209) |
| `findpath <from> <to>` | X 2847 | `speedwalk <start> <target>` | swap |
| `goto <id>` | X 2814 | `goto <uid>` | same |
| `walkto <id>`: the whole path at once, no portals or recalls | X 2839 | `walkto` goes step by step and uses portals unless `-n` | approved; `goto -n` in [core #1209](https://github.com/endavis/bastproxy/issues/1209) |
| `resume` | X 2924 | `resume`; it continues a stopped goto | same |
| `resume` after a stopped speedwalk fallback | none | it goes for the room asked for | approved in [#482](https://github.com/endavis/bastproxy-aardwolf/issues/482) |
| `stop`: sends `stop` to clear the MUD's queue | X 2387 | `stop` | same |
| `stop` also ends a run typed to the game | X 2451 | the same | same |
| A second `stop` just after the reply, while the game still reports running | X 2451 | it is sent to the game | approved in [#480](https://github.com/endavis/bastproxy-aardwolf/issues/480) |
| A `goto` with no path | X 2814 | `no path to <uid>` instead of the original's result list with the room's name and area | approved in [#480](https://github.com/endavis/bastproxy-aardwolf/issues/480) |
| `stop` sends nothing once the commands were carried out | X 2451 | a goto blocked on the way may still get one `stop` | approved in [#472](https://github.com/endavis/bastproxy-aardwolf/issues/472) |
| `stop` during a `cexit` | X 2507 | sends `stop` and ends the recording at once; the original still sends the commands behind a `wait(N)`, checks the room when its delay ends and can store the exit; here nothing more is sent or stored | differs as asked in [#475](https://github.com/endavis/bastproxy-aardwolf/issues/475) |
| A new run or `cexit` stops the one under way first | X 2507, 2545 | the same; after 5 seconds without a reply it goes on | approved in [#474](https://github.com/endavis/bastproxy-aardwolf/issues/474) |
| A new run while a `cexit` is recorded | X 2545 | the recording is dropped and the client is told | approved in [#474](https://github.com/endavis/bastproxy-aardwolf/issues/474) |
| A goto to the current room during a run | X 2814 | a goto or `walkto`, typed or clicked, stops the run | approved in [#474](https://github.com/endavis/bastproxy-aardwolf/issues/474) |
| A refused step of the old run (wrong direction, locked door) while a run waits | X 387-852, 5523 | the original drops the waiting run too; here it still starts | approved in [#474](https://github.com/endavis/bastproxy-aardwolf/issues/474) |
| A `cexit` that led to no new room, before a new run | X 761 | it counts as under way until its timeout, so one `stop` may have nothing to cancel; the original's end echo tells it earlier | approved in [#474](https://github.com/endavis/bastproxy-aardwolf/issues/474) |
| `find` with `quicklist off` stops the run | X 2287 | `find` stops nothing | approved in [#474](https://github.com/endavis/bastproxy-aardwolf/issues/474) |
| `addnote [text]`, `delete note` | X 3890, 3839 | `note <text>`, `note -d` | swap; the room of a note in [core #1210](https://github.com/endavis/bastproxy/issues/1210) |
| `shownotes on/off` | X 5579 | the `shownotes` setting | swap |
| `cexit <command>` | X 2522 | `cexit`; a plain direction is refused | approved |
| `cexit_wait <seconds>`, 2 by default | X 2042 | `cexit -T`, and the `cexittimeout` setting, 5 by default | approved |
| `fullcexit {cmd} <from> <to> <level>` | X 2583 | `cexit <cmd> -f -t -l` | swap |
| `cexits [here/thisroom/area]`, all areas with no argument | X 1596 | the current area with no argument, or one exact area id | [#457](https://github.com/endavis/bastproxy-aardwolf/issues/457) |
| `delete cexits` | X 1477 | `cexitdel` | swap |
| `purge cexits [area]`, then `confirm` | X 1556 | `cexitpurge [all] -c` | swap |
| `delete exits to/from <room>` | X 1502, 1526 | none | [core #1207](https://github.com/endavis/bastproxy/issues/1207) |
| `lockexit`, with a dialog | X 4087 | `lockexit <exit> -l` | swap; in the map menu, see below |
| `portal <command>`, asks for the level | X 1876 | `portal <command> -l` | swap |
| `fullportal {cmd} {room} <level>` | X 1876 | `portal <command> -t -l` | swap |
| `portals [here/area]` | X 1982 | `portals [area]`; no `here` | [#457](https://github.com/endavis/bastproxy-aardwolf/issues/457) |
| `portals` links only the portals your level allows | X 2027 | every row has the Go links | [#457](https://github.com/endavis/bastproxy-aardwolf/issues/457) |
| `portalrecall`, `portallevel`, `change portal`, `delete portal` | X 1825, 1939, 1754 | `portalrecall`, `portallevel`, `portalchange`, `portaldel` | same |
| `purge portals`, then `confirm` | X 1799 | `portalpurge -c` | swap |
| `bounceportal`, `bouncerecall` | X 1273, 1316 | none; the path search picks the cheapest | approved, and in [#120](https://github.com/endavis/bastproxy-aardwolf/issues/120) |
| `noportal` / `norecall <id> true/false` | X 5117, 5132 | none | [core #1207](https://github.com/endavis/bastproxy/issues/1207) |
| `recon` | X 61, 1081 | none | [#458](https://github.com/endavis/bastproxy-aardwolf/issues/458) |
| `ignore mismatch [id] true/false` | X 5151 | `ignoreexits [uid] [-c]` | swap |
| `mismatch warnings on/off` | X 5592 | no warning | [core #1211](https://github.com/endavis/bastproxy/issues/1211) |
| `purgeroom`, `purgezone <area>` | X 3339, 3318 | `purge -r <uid>`, `purge -a <area>`, with a backup first | swap |
| `backup` | X 4303 | `backup` | same |
| `backups on/off/quiet/compressed` and the status | X 113 | the `daily_backup` and `backups_kept` settings; always a zip file | approved |
| `database`, `set database <name>` | X 4685 | none | [core #1212](https://github.com/endavis/bastproxy/issues/1212) |
| `zoom in`, `zoom out` | M 2647 | none | [webclient #257](https://github.com/endavis/bastproxy-webclient/issues/257) |
| `updown` | X 5243 | marks for up and down exits, no rooms | [webclient #259](https://github.com/endavis/bastproxy-webclient/issues/259) |
| `hide`, `show`, `resetaard` | X 391, 401, 1100 | the web client's **Windows** menu | swap |
| `help` | X 5685 | the help of the proxy's commands | swap |
| `compact`, `underlines`, `timing`, `clearcache` | X 5601, 709, 4698, 3381 | none; nothing here needs them | approved |

### Actions in the map window

Here the map is the web client's **Local Map** window.

| Original | Lines | Here | Decision |
| :--- | :--- | :--- | :--- |
| Click a room to go there, Ctrl+click to stop | X 2393 | the same, and **Stop** in the room menu ([webclient #157](https://github.com/endavis/bastproxy-webclient/issues/157)) | done |
| Click a room the map has no path to, as `mapper goto` | X 2393 | the same as a typed `goto`: the speedwalk fallback or the `walkto` hint | [#480](https://github.com/endavis/bastproxy-aardwolf/issues/480) |
| Room menu: the level lock of an exit | X 4143 | the room action `lockexit`, "Change exit level lock" (core [#1208](https://github.com/endavis/bastproxy/issues/1208), shown by [webclient #157](https://github.com/endavis/bastproxy-webclient/issues/157)) | done |
| Room menu: edit note; change an exit's destination or custom command; ignore exit mismatches; delete an exit or the room | X 4143 | none | [core #1208](https://github.com/endavis/bastproxy/issues/1208), [webclient #157](https://github.com/endavis/bastproxy-webclient/issues/157) |
| Wheel zoom, drag to pan, **Center Map** | M 2990, 2790, 2545 | none | [webclient #257](https://github.com/endavis/bastproxy-webclient/issues/257) |
| Gliding back when a run starts | M 1568, 2860; X 5540 | the plugin and the core mapper report the run ([#469](https://github.com/endavis/bastproxy-aardwolf/issues/469), core [#1224](https://github.com/endavis/bastproxy/issues/1224)), one run per goto (core [#1226](https://github.com/endavis/bastproxy/issues/1226), [#470](https://github.com/endavis/bastproxy-aardwolf/issues/470)); the web client glides ([webclient #257](https://github.com/endavis/bastproxy-webclient/issues/257)) | done |
| **Bring To Front**, **Send To Back**, move, resize | M 2546, 3001 | the web client's windows | swap |
| The `*` button: the settings panel | M 573 | none | [webclient #259](https://github.com/endavis/bastproxy-webclient/issues/259) |
| The `?` button: help | M 1649 | none; the usage page of the web client | swap |
| Hover text: exits, area, terrain, details, note, flags | X 3764 | number and name | [webclient #258](https://github.com/endavis/bastproxy-webclient/issues/258) |
| Room name, area name and room number on the window | M 1649 | the name under each room | [webclient #258](https://github.com/endavis/bastproxy-webclient/issues/258) |
| PK borders, note outlines, fill colours for shop, healer, guild, trainer, questor, bank and safe rooms | X 3783, M 1064 | marker letters, none for guild and safe | [core #1213](https://github.com/endavis/bastproxy/issues/1213), [webclient #258](https://github.com/endavis/bastproxy-webclient/issues/258) |
| Locked, one-way and recently walked exits; a stub where the layout does not fit; the end of the area | M 871 | all exits alike; a clashing room moves to a free spot; areas run into each other | [core #1213](https://github.com/endavis/bastproxy/issues/1213), [webclient #258](https://github.com/endavis/bastproxy-webclient/issues/258) |
| PK stripes and the blinking name | M 823, 1601 | none | [webclient #259](https://github.com/endavis/bastproxy-webclient/issues/259) |
| Continent and Vidblain world maps, entrances to click, the view distance ring | C, X 2393, M 1491 | ordinary boxes | later, [webclient #256](https://github.com/endavis/bastproxy-webclient/issues/256) |

### Rooms, routes and messages from the MUD

| Original | Lines | Here | Decision |
| :--- | :--- | :--- | :--- |
| Changed exits and a changed area are written at once | X 5340 | held until `accept`, and reported | approved |
| Virtual areas are removed when you enter another area | X 5286 | kept | [#460](https://github.com/endavis/bastproxy-aardwolf/issues/460) |
| Unmappable rooms are stored by name and area | X 5296 | not stored; no room is the current one there ([#459](https://github.com/endavis/bastproxy-aardwolf/issues/459)) | approved |
| An exit to an unknown room is corrected after you walk through it | X 3262 | stays unknown | [#461](https://github.com/endavis/bastproxy-aardwolf/issues/461) |
| A refused portal or recall sets the flag, after a check for blindness | X 5170 | sets the flag without the check | [#458](https://github.com/endavis/bastproxy-aardwolf/issues/458) |
| Notes: `\n` starts a new line, and `look` shows the note again | X 5321 | one line, on entering only | [core #1211](https://github.com/endavis/bastproxy/issues/1211), [#461](https://github.com/endavis/bastproxy-aardwolf/issues/461) |
| Terrain colours from GMCP `room.sectors` | X 5466 | a fixed table | [#462](https://github.com/endavis/bastproxy-aardwolf/issues/462) |
| `stand` before a run when sleeping or resting | X 2365 | after the MUD refuses the move | [#461](https://github.com/endavis/bastproxy-aardwolf/issues/461) |
| The lines that say you cannot move, and GMCP `room.wrongdir`, stop the run | X 792, 5523 | the same, only during a run, and some resume it | approved in [#361](https://github.com/endavis/bastproxy-aardwolf/issues/361) |
| The route with the fewest rooms | X 3001 | the cheapest route; each exit costs 1 unless set | approved in [core #754](https://github.com/endavis/bastproxy/issues/754) |
| `wait(N)` in a custom exit | X 2471 | in a `goto` the seconds start when the game has carried out the commands before the wait, as in the original; a `cexit` recording counts from when it sends them, and a `goto` with no echo and no new room for 30 seconds ends, where the original waits on | approved in [#487](https://github.com/endavis/bastproxy-aardwolf/issues/487) |
| `stop` while a goto is behind a `wait(N)` | X 2451, 2471 | the commands behind the wait are not sent; a `stop` typed to the game drops them while the echo is awaited, and not once the seconds run | approved in [#437](https://github.com/endavis/bastproxy-aardwolf/issues/437) |
| A run goes on whatever room a portal lands in | none | a `goto` stops in a room that is not the portal's, and can be resumed | approved in [#436](https://github.com/endavis/bastproxy-aardwolf/issues/436) |
| No time limit for a portal | none | 5 seconds without a new room ends it | approved in [#436](https://github.com/endavis/bastproxy-aardwolf/issues/436) |
| Portals and exits need your level; portals count 10 levels per tier | X 3075 | the same | same |
| A daily backup, put off during a fight, with four older ones kept | X 4225, 4293 | a daily backup at 09:00 UTC, the last 7 kept, not put off | approved |

## Changes from the old plugin

- **Not-ready lines.** The original stops the run on these lines silently and never resumes. This
  plugin also tells the client the reason, and for the sleeping, standing and sitting lines it
  wakes or stands up and resumes once per run (owner-approved difference, #361).
- **Area list.** The old plugin used the MUSHclient `areaDB` plugin's `areas keywords` read with
  omit-from-output triggers. This one queues the command through `mudcmds` and reads the reply with
  a reader that stops at the end line, at a prompt or after 600 lines; it keeps stored names and
  flags, and adds the `autoareas` setting and the `readareas` command.
- **No room request after an area.** The old plugin sent `request room` after each `room.area`.
  This one does not. An area is requested only after its room is stored and current, and the reply
  for the same room would be ignored, so the request would have no effect. After a connect, the
  connect plugin already requests the room.
- **Mismatch hints.** The old `purge -r` hint, which deletes the room with its note, custom exits
  and every exit into it, is replaced by `#bp.client.mapper.accept <uid>` for the changes the core
  mapper holds.
