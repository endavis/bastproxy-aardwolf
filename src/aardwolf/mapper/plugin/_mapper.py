"""Aardwolf mapper plugin: feed the core mapper with rooms, areas, flags and walking rules."""

import asyncio
import logging
import re
import sqlite3
import time
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass, field
from functools import partial
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

from bastproxy.libs.api import AddAPI
from bastproxy.libs.logger import log_to
from bastproxy.libs.outputlink import OutputLink, link_line
from bastproxy.libs.persistentdict import PersistentDict
from bastproxy.libs.records import (
    NetworkData,
    NetworkDataLine,
    SendDataDirectlyToClient,
    SendDataDirectlyToMud,
)
from bastproxy.plugins._baseplugin import BasePlugin, RegisterPluginHook
from bastproxy.plugins.core.commands import AddArgument, AddCommand, AddParser, CommandResult
from bastproxy.plugins.core.events import RegisterToEvent

from aardwolf._libs.golinks import GoLinks, go_table
from aardwolf._libs.stateu import own_values, value_changes
from aardwolf._libs.validate import int_validator

from ..libs import (
    AARD_COMMANDS,
    ALL_LINES_ID,
    ANYWHERE,
    API_EQ,
    API_EQ_ITEM_GET,
    API_EQ_PORTAL_LIST_CARRIED,
    API_EQ_PORTAL_RESTORE,
    API_EQ_PORTAL_USE,
    API_SKILL_IS_AFFECTED,
    AREAS_COMMAND,
    AREAS_COMMAND_REGEX,
    AREAS_COOLDOWN,
    AREAS_MAX_LINES,
    AREAS_START_REGEX,
    AREAS_TIMEOUT,
    AREAS_TIMEOUT_EVENT,
    AREAS_TYPE,
    AYLOR_RECALL_UID,
    CEXIT_COLUMNS,
    CEXIT_LEARN_MAX_WINDOW,
    CEXIT_LEARN_MIN_WINDOW,
    CEXIT_LEARN_WINDOW,
    CEXIT_LEARNED_FILE,
    CEXIT_MAX_TIMEOUT,
    CEXIT_MIN_TIMEOUT,
    CEXIT_PENDING_FILE,
    CEXIT_PENDING_TEXT_COLUMNS,
    CEXIT_TEXT_COLUMNS,
    CEXIT_TIMEOUT,
    CEXIT_UNRELIABLE_FILE,
    CEXIT_UNRELIABLE_TEXT_COLUMNS,
    DOOR_CLOSED_REGEX,
    DOOR_LOCKED_KEY_REGEX,
    DOOR_LOCKED_OTHER_REGEX,
    DOOR_TEXT_COLUMNS,
    DOOR_WARDS_REGEX,
    EVENT_ARGS_MODIFY,
    EVENT_DISCONNECT,
    EVENT_EQ_PORTAL_USED,
    EVENT_EQ_PORTALS_CARRIED_CHANGED,
    EVENT_GMCP_AREA,
    EVENT_GMCP_ROOM,
    EVENT_GMCP_STATUS,
    EVENT_GMCP_WRONGDIR,
    EVENT_GOTO_FAILED,
    EVENT_GOTO_STARTED,
    EVENT_MAP_CHANGED,
    EVENT_MOVE_ROOM,
    EVENT_ROOM_CHANGED,
    EVENT_ROOM_MISMATCH,
    EVENT_TO_MUD_READ,
    EVENT_TRAVEL_STOPPED,
    EVENT_WALK_DONE,
    EVENT_WALK_FAILED,
    EVENT_WALK_STARTED,
    EVENT_WALK_STEP,
    EXIT_TEXT_COLUMNS,
    EXITS_REGEX,
    FLAG_NOPORTAL,
    FLAG_NORECALL,
    GMCP_LEVEL,
    GMCP_ROOM,
    GMCP_STATE,
    GMCP_TIER,
    GOTO_END_REGEX,
    GOTO_END_TRIGGER,
    GOTO_WAIT_REGEX,
    GOTO_WAIT_TIMEOUT,
    GOTO_WAIT_TRIGGER,
    GRID_CANCEL_COMMANDS,
    GRID_CANDIDATES,
    GRID_MAX_RESTARTS,
    GRID_MOVE_TIMEOUT,
    GRID_REFUSAL_REGEX,
    GRID_SLACK,
    GRID_WATCHED_COMMANDS,
    GROUP_DOORS,
    GROUP_GRID,
    GROUP_STOP,
    IMPORT_BATCH,
    IMPORT_SLICE,
    LEARN_KEEP,
    MAPPER,
    NOPORTAL_REGEX,
    NORECALL_REGEX,
    NOT_READY_BY_NAME,
    NOT_READY_LINES,
    PLACE_COLUMNS,
    PLACE_KINDS,
    PLACE_TEXT_COLUMNS,
    PORTAL_ARRIVAL_TIMEOUT,
    PORTAL_COLUMNS,
    PORTAL_FILE,
    PORTAL_MIGRATED,
    PORTAL_NAMES,
    PORTAL_TEXT_COLUMNS,
    REFUSAL_BLOCKED,
    REFUSAL_CLOSED,
    RESUME_CLAIM_TIMEOUT,
    SEARCHES,
    SETTING_AUTO_AREAS,
    SETTING_CEXIT_LEARN,
    SETTING_CEXIT_LEARN_IGNORE,
    SETTING_CEXIT_LEARN_KEEP,
    SETTING_CEXIT_LEARN_WINDOW,
    SETTING_CEXIT_TIMEOUT,
    SIGHT_CONFIRMED,
    SIGHT_KNOWN,
    SIGHT_MISMATCH,
    SIGHT_PENDING,
    SIGHT_UNRELIABLE,
    SKILL_PASS_DOOR,
    SPEEDWALK_RECALL_TIMEOUT,
    SPEEDWALK_TEXT_COLUMNS,
    SPEEDWALKS_COMMAND,
    SPEEDWALKS_COMMAND_REGEX,
    SPEEDWALKS_ENTRIES,
    SPEEDWALKS_FILE,
    SPEEDWALKS_MAX_LINES,
    SPEEDWALKS_START_REGEX,
    SPEEDWALKS_TIMEOUT,
    SPEEDWALKS_TIMEOUT_EVENT,
    SPEEDWALKS_TYPE,
    STATE_VALUE_REMOVE,
    STATE_VALUE_SET,
    STEP_DOOR,
    STEP_MOVE,
    STEP_OTHER,
    STOP_REPLY_REGEX,
    STOP_REPLY_TIMEOUT,
    STOP_REPLY_TRIGGER,
    TERRAIN_COLORS,
    WEB_ROUTE_ADD,
    WEB_ROUTE_REMOVE,
    WRONGDIR_LINE,
    AreasReader,
    Cell,
    CexitLearner,
    ContinentIndex,
    MushDbError,
    MushMap,
    NotReadyLine,
    PortalStep,
    Sighting,
    Speedwalk,
    SpeedwalksReader,
    Step,
    WebRequest,
    area_arg,
    area_from_gmcp,
    area_link,
    area_needs_name,
    assumed_exits,
    check_learned,
    closed_directions,
    command_chunks,
    continent_room,
    detail_matches,
    direction_letter,
    door_direction,
    door_flags,
    exit_directions,
    expand_route,
    filter_entries,
    goto_end_command,
    goto_wait_command,
    grid_cell,
    is_cexit,
    is_learnable,
    is_recall_command,
    is_running,
    keep_door_flags,
    keep_level_details,
    learned_key,
    lookup,
    manhattan,
    match_rows,
    merge_area_row,
    mismatch_lines,
    movement_plan,
    nearest_cells,
    next_grid_move,
    noportals_arg,
    normalize_command,
    not_ready_message,
    open_command,
    opposite_cell,
    parse_command,
    pending_rows,
    plain_exit_directions,
    portal_exit_changes,
    portal_marker,
    portal_requirement,
    portal_serial,
    portal_sort_key,
    read_mush_db,
    record_sighting,
    remember_learned,
    requirement_allowed,
    requirement_from_level,
    requirement_level,
    resolve_import_path,
    resolve_portal,
    room_from_gmcp,
    room_kind,
    room_link,
    room_markers,
    room_uid,
    room_unmappable,
    room_values,
    route_step,
    serial_arg,
    step_cell,
    step_has_wait,
    step_portal_serial,
    table_data,
    table_view,
    to_int,
    total_wait,
    unreliable_rows,
    with_door,
    word_list,
)


class _BatchRefusedError(Exception):
    """The core mapper refused a batch (None result), so nothing of it was written."""


def _chunks(items: list[Any], rows: Callable[[Any], int]) -> Iterator[list[Any]]:
    """Yield slices of items whose rows, counted as the core mapper does, fit IMPORT_BATCH."""
    chunk: list[Any] = []
    used = 0
    for item in items:
        cost = rows(item)
        if chunk and used + cost > IMPORT_BATCH:
            yield chunk
            chunk, used = [], 0
        chunk.append(item)
        used += cost
    if chunk:
        yield chunk


@dataclass
class _GridWalk:
    """A grid fallback leg: plain moves on the continent toward a stored connecting room.

    ``goals`` holds the connecting rooms still to try, the one being walked to first. The moves
    are sent, never stored as exits.
    """

    target: str
    area: str
    portals: bool
    cell: Cell
    goals: list[tuple[str, Cell]]
    refused: set[tuple[Cell, str]] = field(default_factory=set)
    restarts: int = 0
    moves: int = 0
    budget: int = 0
    sent: str | None = None


@dataclass
class _SpeedwalkRun:
    """A route being walked one command at a time from the Aylor recall room.

    ``state`` is ``stopping`` while a run under way is stopped first, ``recall`` while the
    character goes to the recall room, then ``walking``. With
    a ``handoff`` room, the walk ends on the first arrival in ``area`` and goes on to that room.
    ``portals`` and ``recalls`` are the options that room was asked for with.
    """

    name: str
    steps: list[Step]
    handoff: str | None = None
    area: str | None = None
    state: str = "recall"
    index: int = 0
    sent: Step | None = None
    origin: str | None = None
    learn: bool = True
    retried: bool = False
    portals: bool = True
    recalls: bool = True


@dataclass
class _StopFlight:
    """A ``stop`` sent to the MUD and not yet answered.

    ``resume`` is True when the reply should send ``action`` and run the core ``resume``.
    ``goto`` is the goto awaited when the ``stop`` was sent, the only one the reply ends.
    """

    token: int
    action: str | None
    resume: bool
    goto: int | None


@dataclass
class _Waiter:
    """A new run held until the ``stop`` for the old one is answered (#474).

    ``go`` starts it and ``drop`` abandons it.
    """

    kind: Literal["goto", "walk", "cexit", "speedwalk"]
    go: Callable[[], None]
    drop: Callable[[], None]


@dataclass
class _PortalWait:
    """The room an item portal just used should land in (#436).

    ``entry`` is the room the portal is used from while it has not arrived yet, None once
    any other new room means the portal failed. The record counts only while
    ``send_token`` is the current one.
    """

    touid: str
    entry: str | None
    send_token: int
    walking: bool


@dataclass
class _GotoWait:
    """The rest of a goto held until the marker before a wait comes back (#487).

    ``chunks`` starts with the chunk that waits. The record counts only while ``send_token``
    is the current one.
    """

    number: int
    chunks: Sequence[tuple[float, list[str]] | PortalStep]
    send_token: int


class MapperPlugin(BasePlugin):
    """Give the core mapper the rooms, areas and walking rules of Aardwolf."""

    @RegisterPluginHook("__init__")
    def _phook_init_plugin(self) -> None:
        """Start with no known room."""
        self._current: str | None = None
        # the room before the current one, the other candidate an exits line may belong to
        self._previous: str | None = None
        self._requested_areas: set[str] = set()
        self._importing = False
        self._unload_token = 0
        self._pending_cexit: tuple[str, str, dict[str, Any] | None, int] | None = None
        self._send_token = 0
        self._cexit_token = 0
        # the portal destinations learned by item name, kept in the plugin data directory
        self.portals = PersistentDict(
            self.plugin_id, self.plugin_info.data_directory / PORTAL_FILE, "c"
        )
        self._taken: dict[str, Any] | None = None
        # the portal room still awaited, and the token of its timer
        self._portal_wait: _PortalWait | None = None
        self._portal_token = 0
        self._held_walk: tuple[Sequence[tuple[float, list[str]] | PortalStep], int] | None = None
        # the walk_id of the held walk and of the last movement call (#347)
        self._held_id: int | None = None
        self._movement_id: int | None = None
        # the goto whose end is awaited (#470), whether its echo was sent, the goto that sent
        # nothing, the token of the commands a task still has to send, and this load's marker
        self._goto_run: int | None = None
        self._goto_echoed = False
        self._goto_unsent: int | None = None
        self._rest_token: int | None = None
        self._goto_load = uuid4().hex[:8]
        # the rest held before a wait, the token of its timer and the number of its marker
        self._goto_wait: _GotoWait | None = None
        self._goto_wait_token = 0
        self._goto_wait_number = 0
        # (walk_id, opens kept back) from the first item portal or wait(N) of a goto's path
        self._after_portal: tuple[int, dict[tuple[str, str], list[str]]] | None = None
        self._closed: frozenset[str] = frozenset()
        self._closed_at = 0
        self._exit_set: frozenset[str] = frozenset()
        self._steps_sent = 0
        self._exits_seen = False
        # the steps a goto speedwalk asked about, to learn a door the run stopped at
        self._route: list[dict[str, Any]] = []
        # the not-ready stop in flight, the once-per-run resume claim (see _resume_spent)
        self._stop_flight: _StopFlight | None = None
        self._stop_token = 0
        self._stop_trigger = False
        # stops sent before the one in flight and not yet answered, oldest first
        self._stop_older: list[_StopFlight] = []
        # the new run that waits for the reply to a stop (#474)
        self._waiter: _Waiter | None = None
        # the target of a goto the plugin started itself, until it sends or fails (#480), and
        # True while goto.start runs for it
        self._own_goto: str | None = None
        self._own_starting = False
        # True once the game's running state was answered by a stop reply, the timeout or
        # our echo, until the state leaves running
        self._run_answered = False
        # True while our own walk.clear runs: the stop it needs is sent by its caller
        self._halting = False
        # a move may still be queued: a walk step with no new room since, or a goto whose end
        # was reported without an echo
        self._step_open = False
        self._notready_triggers = False
        self._walk_seen: int | None = None
        self._resumed_id: int | None = None
        self._resume_claim = False
        self._resume_running = False
        self._claim_token = 0
        self._grid: _GridWalk | None = None
        self._grid_token = 0
        self._grid_trigger = False
        # the target of the grid search or leg under way
        self._grid_target: str | None = None
        # True while the core mapper holds a movement label of ours
        self._travel_recorded = False
        self._pending_walk: tuple[str, bool] | None = None
        self._continent = ContinentIndex()
        self._continent_loaded = False
        self._refusal_trigger = False
        self._assumed_token = 0
        self._areas_reader = AreasReader()
        # True from the queueing of areas keywords until the read ends, times out or the link drops
        self._areas_reading = False
        self._areas_listening = False
        self._areas_auto_zone: str | None = None
        # the zones an automatic read was started for, and when a read last started; both
        # survive a reload, so a reload is no new session
        self._areas_covered: set[str] = set()
        self._areas_last_run: float | None = None
        # the room values last published, by full name
        self._published: dict[str, Any] = {}
        # the routes the speedwalks reply listed, kept in the plugin data directory
        self.speedwalks = PersistentDict(
            self.plugin_id, self.plugin_info.data_directory / SPEEDWALKS_FILE, "c"
        )
        self._sw_reader = SpeedwalksReader()
        # True from the first line of a speedwalks reply until it ends, times out or the link drops
        self._sw_reading = False
        # the speedwalks command is queued, and then the queue is sending it
        self._sw_asked = False
        self._sw_queued = False
        # True once the plugin sent speedwalks by itself on this connection; a disconnect clears it
        self._sw_auto_sent = False
        self._speedwalk: _SpeedwalkRun | None = None
        self._sw_token = 0
        # the commands a client typed that moved it once, kept in the plugin data directory
        self.cexit_pending = PersistentDict(
            self.plugin_id, self.plugin_info.data_directory / CEXIT_PENDING_FILE, "c"
        )
        # the exits the learner added ("from|command" -> record), to tell them from hand-made ones
        self.cexit_learned = PersistentDict(
            self.plugin_id, self.plugin_info.data_directory / CEXIT_LEARNED_FILE, "c"
        )
        # the commands that landed somewhere else than the learned exit; never learned again
        self.cexit_unreliable = PersistentDict(
            self.plugin_id, self.plugin_info.data_directory / CEXIT_UNRELIABLE_FILE, "c"
        )
        # the learned exit the last mismatch removed, to restore when a portal use explains it
        self._last_removed: dict[str, Any] | None = None
        self._learner = CexitLearner()
        # the last sighting, its result and when it was seen, for a portal use that follows it
        self._last_sighting: tuple[Sighting, str, float] | None = None
        # a portal use seen before its room change: (from room, to room, when)
        self._portal_skip: tuple[str, str, float] | None = None
        self.attributes_to_save_on_reload = ["_areas_covered", "_areas_last_run"]

    @RegisterPluginHook("after_load")
    def _phook_initialize(self) -> None:
        """Add the setting and triggers, register the callbacks and seed the room.

        Last, it adds the mapper commands under the core mapper (#189).
        """
        self.api("plugins.core.settings:setting.add")(
            self.plugin_id,
            SETTING_CEXIT_TIMEOUT,
            CEXIT_TIMEOUT,
            int,
            "seconds a cexit waits for the new room when no timeout is given",
            validator=int_validator(CEXIT_MIN_TIMEOUT, CEXIT_MAX_TIMEOUT),
        )
        self.api("plugins.core.settings:setting.add")(
            self.plugin_id,
            SETTING_AUTO_AREAS,
            True,
            bool,
            "read the area list once when an area without a name is entered",
        )
        self.api("plugins.core.settings:setting.add")(
            self.plugin_id,
            SETTING_CEXIT_LEARN,
            True,
            bool,
            "learn custom exits from the commands you type, after two matching moves",
        )
        self.api("plugins.core.settings:setting.add")(
            self.plugin_id,
            SETTING_CEXIT_LEARN_WINDOW,
            CEXIT_LEARN_WINDOW,
            int,
            "seconds a room change may follow a typed command and count as its result",
            validator=int_validator(CEXIT_LEARN_MIN_WINDOW, CEXIT_LEARN_MAX_WINDOW),
        )
        self.api("plugins.core.settings:setting.add")(
            self.plugin_id,
            SETTING_CEXIT_LEARN_IGNORE,
            list(AARD_COMMANDS),
            word_list,
            "commands that are never learned as custom exits; the first word is matched",
        )
        self.api("plugins.core.settings:setting.add")(
            self.plugin_id,
            SETTING_CEXIT_LEARN_KEEP,
            list(LEARN_KEEP),
            word_list,
            "commands learned even when the ignore list has them",
        )
        self.api("plugins.core.mudcmds:type.add")(
            AREAS_TYPE,
            AREAS_COMMAND,
            AREAS_COMMAND_REGEX,
            # beforef runs only for a queued command, so a typed areas keywords is shown, not read
            beforef=self._areas_started,
            timeout=AREAS_TIMEOUT,
            hide_output=True,
            hide_start=AREAS_START_REGEX,
            hide_max=AREAS_MAX_LINES + 2,
            hide_close_on_text=True,
        )
        self.api("plugins.core.events:event.register")(
            AREAS_TIMEOUT_EVENT, self._eventcb_areas_timeout
        )
        self.api("plugins.core.mudcmds:type.add")(
            SPEEDWALKS_TYPE,
            SPEEDWALKS_COMMAND,
            SPEEDWALKS_COMMAND_REGEX,
            beforef=self._speedwalks_started,
            timeout=SPEEDWALKS_TIMEOUT,
            hide_output=True,
            hide_start=SPEEDWALKS_START_REGEX,
            hide_max=SPEEDWALKS_MAX_LINES + 2,
            hide_close_on_text=True,
        )
        self.api("plugins.core.events:event.register")(
            SPEEDWALKS_TIMEOUT_EVENT, self._eventcb_speedwalks_timeout
        )
        self.api("plugins.core.triggers:trigger.register")(ALL_LINES_ID, self._areas_line)
        self._add_trigger("noportal", NOPORTAL_REGEX, self._trigger_noportal)
        self._add_trigger("norecall", NORECALL_REGEX, self._trigger_norecall)
        self._add_door_triggers()
        self._mapper_api("walk.step.register")(self.plugin_id, self._pre_step)
        self._doors(self._walking())
        self._mapper_api("requirement.register")(self.plugin_id, self._requirement)
        self._mapper_api("movement.register")(self.plugin_id, self._movement)
        self._mapper_api("room.marker.register")(self.plugin_id, self._room_markers)
        self._mapper_api("room.kind.register")(self.plugin_id, self._room_kind)
        self._mapper_api("exit.preference.register")(self.plugin_id, self._exit_preferred)
        self._mapper_api("terrain.color.register")(self.plugin_id, dict(TERRAIN_COLORS))
        self._mapper_api("exit.extra.register")(self.plugin_id, self._continent_factory)
        self._mapper_api("room.action.register")(
            self.plugin_id,
            "lockexit",
            "Change exit level lock",
            self._action_lockexit,
            [
                {"name": "exit", "type": "exit", "label": "Exit"},
                {"name": "level", "type": "int", "label": "Level", "min": 0},
            ],
            self._action_lockexit_current,
        )
        info = self._gmcp(GMCP_ROOM)
        if room_uid(info) is not None:
            self._process_room(info)
        self._add_routes()
        self._sync_portals()
        self._add_client_commands()

    @RegisterPluginHook("after_load")
    def _phook_goto_end(self) -> None:
        """Tell the core mapper that the end of each goto is reported, and hide the markers.

        The triggers are always on, so a late echo is hidden as well. Also register the callback
        that holds a new goto or walk until the run under way has stopped.
        """
        self._mapper_api("goto.end.register")(self.plugin_id)
        self._mapper_api("travel.hold.register")(self.plugin_id, self._run_hold)
        self._add_trigger(
            GOTO_END_TRIGGER,
            GOTO_END_REGEX,
            self._trigger_goto_end,
            omit=True,
            priority=1,
            stopevaluating=True,
        )
        self._add_trigger(
            GOTO_WAIT_TRIGGER,
            GOTO_WAIT_REGEX,
            self._trigger_goto_wait,
            omit=True,
            priority=1,
            stopevaluating=True,
        )

    def _add_client_commands(self) -> None:
        """Add each command of this plugin under the core mapper as well.

        They keep their own names too. The core logs a refusal to this plugin's log.
        """
        add = self.api("plugins.core.commands:command.add.for.plugin")
        for name in sorted(vars(MapperPlugin)):
            if name.startswith("_command_"):
                add(MAPPER, getattr(self, name))

    def _setting(self, name: str) -> object:
        """Return the value of a setting of this plugin."""
        return self.api("plugins.core.settings:setting.get")(self.plugin_id, name)

    @RegisterPluginHook("uninitialize")
    def _phook_uninitialize(self) -> None:
        """Take the callbacks back from the mapper and stop a running import."""
        self._unload_token += 1
        self._cancel_walk()
        self._mapper_api("goto.end.unregister")(self.plugin_id)
        self._mapper_api("travel.hold.unregister")(self.plugin_id)
        self._doors(False)
        self._mapper_api("walk.step.unregister")(self.plugin_id)
        self._mapper_api("requirement.unregister")(self.plugin_id)
        self._mapper_api("movement.unregister")(self.plugin_id)
        self._mapper_api("room.marker.unregister")(self.plugin_id)
        self._mapper_api("room.kind.unregister")(self.plugin_id)
        self._mapper_api("exit.preference.unregister")(self.plugin_id)
        self._mapper_api("terrain.color.unregister")(self.plugin_id)
        self._mapper_api("exit.extra.unregister")(self.plugin_id)
        self._mapper_api("room.action.unregister")(self.plugin_id)
        self._continent_reset()
        if self.api("libs.api:api.exists")(WEB_ROUTE_REMOVE):
            self.api(WEB_ROUTE_REMOVE)(self.plugin_id)

    # helpers

    def _mapper_api(self, name: str) -> Callable[..., Any]:
        """Return an API of the core mapper."""
        result: Callable[..., Any] = self.api(f"{MAPPER}:{name}")
        return result

    def _gmcp(self, path: str) -> object:
        """Return a GMCP value."""
        return self.api("libs.net.protocols:gmcp.value.get")(path)

    def _record(self) -> dict[str, Any]:
        """Return the record of the current event."""
        return dict(self.api("plugins.core.events:event.current.record.get")() or {})

    def _client(self, lines: list[str]) -> None:
        """Send lines to the clients."""
        data = NetworkData(
            [NetworkDataLine(line, preamble=False) for line in lines],
            owner_id=f"{self.plugin_id}:notice",
        )
        SendDataDirectlyToClient(data)()

    def _debug(self, message: str, *args: object) -> None:
        """Write a debug line to the plugin log."""
        log_to(self.plugin_id, logging.DEBUG, message, *args)

    def _add_trigger(
        self,
        name: str,
        regex: str,
        func: Callable[[], None],
        group: str | None = None,
        **options: object,
    ) -> None:
        """Add a trigger and register its callback; a trigger in a group is added off."""
        if group is None:
            result = self.api("plugins.core.triggers:trigger.add")(name, regex, **options)
        else:
            result = self.api("plugins.core.triggers:trigger.add")(
                name, regex, enabled=False, group=f"{self.plugin_id}.{group}", **options
            )
        if not result.success:
            log_to(self.plugin_id, logging.ERROR, "could not add the %s trigger", name)
            return
        self.api("plugins.core.triggers:trigger.register")(result.trigger.trigger_id, func)

    # rooms and areas

    def _process_room(self, info: object) -> None:
        """Store a room, make it the current one and ask for its area; each room once."""
        uid = room_uid(info)
        if uid is None and self._current is not None and room_unmappable(info):
            self._forget_current_room()
            return
        if uid is None or not isinstance(info, dict) or uid == self._current:
            return
        room = self._store_room(uid, info)
        self._step_open = False
        if self._wait_held():
            self._goto_wait_listen()  # the character is still on the way
        self._finish_cexit(uid)
        self._learn_arrived(uid)
        self._portal_arrived(uid)
        if self._exits_seen and self._closed and self._line_belongs(uid, self._current):
            self._learn_doors(uid, self._closed)
        if not self._exits_seen:
            self._forget_closed()
        self._exits_seen = False
        self._route_arrived(uid)
        self._previous = self._current
        self._current = uid
        self._mapper_api("room.current.set")(uid)
        self._publish(room)
        self._check_area(info.get("zone"))
        self._auto_read_areas(info.get("zone"))
        self._grid_arrived(uid, info)
        self._speedwalk_arrived(uid, info)

    def _forget_current_room(self) -> None:
        """The character is in a room the MUD does not number: no room is the current one.

        Nothing is stored, sent or told. A walk, a goto, a recorded custom exit and a held walk
        are left as they are; the walk ends or goes on by its own events.
        """
        self._current = None
        self._previous = None
        self._mapper_api("room.current.clear")()
        self._publish(None)
        self._learner.clear()
        self._forget_closed()
        self._exits_seen = False

    def _store_room(self, uid: str, info: dict[str, Any]) -> dict[str, Any]:
        """Add the room to the mapper, keeping the flags it already has; return what was added."""
        stored = self._mapper_api("room.get")(uid)
        flags = list(stored.get("flags") or []) if stored else []
        name = self.api("plugins.core.colors:colorcode.strip")(str(info.get("name", "")))
        room = room_from_gmcp(info, name, flags)
        self._mapper_api("room.add")(room)
        return room

    def _publish(self, room: object) -> None:
        """Publish the values of the current room that changed, and remove the ones that dropped.

        A value core refuses is not recorded, so the next call tries it again.
        """
        wanted = own_values(self.plugin_id, room_values(room))
        to_set, to_remove = value_changes(self._published, wanted)
        for name, value in to_set.items():
            if self.api(STATE_VALUE_SET)(name, value):
                self._published[name] = value
        for name in to_remove:
            self.api(STATE_VALUE_REMOVE)(name)
            self._published.pop(name, None)

    def _check_area(self, zone: object) -> None:
        """Ask the MUD for an area the mapper does not know, once per connection."""
        if not isinstance(zone, str) or not zone or zone in self._requested_areas:
            return
        if self._mapper_api("area.get")(zone) is not None:
            return
        self._requested_areas.add(zone)
        self.api("libs.net.protocols:gmcp.send")("request area")

    @RegisterToEvent(event_name=EVENT_MOVE_ROOM)
    def _eventcb_move_room(self) -> None:
        """The character moved: store the new room and make it the current one."""
        self._process_room(self._record().get("to"))

    @RegisterToEvent(event_name=EVENT_GMCP_ROOM)
    def _eventcb_room_info(self) -> None:
        """Take the first room after a load or a reconnect; move_room handles the rest."""
        if self._current is None:
            self._process_room(self._record().get("data"))

    @RegisterToEvent(event_name=EVENT_GMCP_AREA)
    def _eventcb_room_area(self) -> None:
        """Store the area the MUD sent.

        No ``request room`` follows, unlike the old plugin: ``_check_area`` asks for an area
        only from ``_process_room``, after the room is stored and current, and a reply for
        the same room would be ignored (same number in ``move_payload``, ``_current`` set in
        ``_eventcb_room_info``, early return in ``_process_room``).
        """
        kwargs = area_from_gmcp(self._record().get("data"))
        if kwargs is None:
            return
        kwargs["details"] = keep_level_details(
            kwargs["details"], self._mapper_api("area.get")(kwargs["uid"])
        )
        self._mapper_api("area.add")(**kwargs)
        self._requested_areas.discard(kwargs["uid"])

    @RegisterToEvent(event_name=EVENT_GMCP_STATUS)
    def _eventcb_char_status(self) -> None:
        """Tell the core mapper whether the game says the character is running.

        The adapter keeps no state: core finds the start of a run, ignores repeats and
        absorbs the report that follows a mapper goto or walk. A missing or non-numeric
        state reports nothing.
        """
        running = is_running(self._gmcp(GMCP_STATE))
        if running is None:
            return
        if not running:
            self._run_answered = False
        self._mapper_api("character.running.set")(self.plugin_id, running)

    @RegisterToEvent(event_name=EVENT_DISCONNECT)
    def _eventcb_disconnect(self) -> None:
        """Forget the room and the pending areas when the mud disconnects."""
        self._current = None
        self._previous = None
        self._publish(None)
        self._requested_areas.clear()
        self._abort_areas()
        self._sw_reading = self._sw_asked = self._sw_queued = self._sw_auto_sent = False
        self._sw_reader.start()
        self._cancel_walk()
        self._learn_reset()
        self._forget_closed()
        self._exits_seen = False
        self._route = []

    # the area list

    def _auto_read_areas(self, zone: object) -> None:
        """Read the area list when the zone has no name stored, within the guards.

        The guards keep this from sending ``areas keywords`` over and over, which can look like
        botting to the MUD: the setting, no read in progress, a zone not tried this session, a
        missing name, an active character and a cooldown since the last read.
        """
        if not self._setting(SETTING_AUTO_AREAS):
            return
        if self._areas_reading:
            return
        if not isinstance(zone, str) or not zone or zone in self._areas_covered:
            return
        if not area_needs_name(self._mapper_api("area.get")(zone)):
            return
        if not self.api("libs.api:character.is.active")():
            return
        last = self._areas_last_run
        if last is not None and self._now() - last < AREAS_COOLDOWN:
            return
        self._areas_covered.add(zone)
        self._areas_auto_zone = zone
        self._queue_areas()

    @staticmethod
    def _now() -> float:
        """Return the time in seconds, on a clock that never goes back."""
        return time.monotonic()

    def _queue_areas(self) -> None:
        """Queue areas keywords; the read begins when the queue sends it."""
        self._areas_reading = True
        self._areas_last_run = self._now()
        self.api("plugins.core.mudcmds:command.queue")(AREAS_TYPE)

    @RegisterPluginHook("character_active")
    def _phook_character_active(self) -> None:
        """The character is active: read the areas when the room it is in has no name."""
        info = self._gmcp(GMCP_ROOM)
        if isinstance(info, dict):
            self._auto_read_areas(info.get("zone"))

    @RegisterPluginHook("character_active", priority=60)
    def _phook_character_active_speedwalks(self) -> None:
        """The character is active: read the speedwalks when none are stored.

        It runs after the areas hook, so the areas are queued first and the names match.
        """
        self._auto_read_speedwalks()

    def _areas_started(self) -> None:
        """The queue is sending areas keywords: start its timing and look at every line."""
        self._areas_reader.start()
        self._areas_reading = True
        self._areas_listen(True)
        self.api("plugins.core.mudcmds:command.start")(AREAS_TYPE)

    def _areas_listen(self, flag: bool) -> None:
        """Start or stop feeding lines to the reader.

        The listener is registered once at load; registering it while a trigger event runs makes
        the event log a call out of order, so only this flag changes.
        """
        self._areas_listening = flag

    def _areas_line(self) -> None:
        """Feed a line to the readers; the end of a reply ends its read.

        The area list is read only when it was asked for; the speedwalks reply is also read when
        the user typed it. A running speedwalk reads the refusals it waits for.
        """
        record = self.api("plugins.core.events:event.current.record.get")() or {}
        line = record.get("line")
        text = str(getattr(line, "noansi", line)) if line is not None else ""
        is_prompt = bool(getattr(line, "is_prompt", False))
        if self._areas_listening and self._areas_reader.feed(text, is_prompt):
            self._areas_end()
        self._speedwalks_line(text, is_prompt)
        self._speedwalk_line(text)

    def _areas_end(self) -> None:
        """The reply is complete: write the areas, say how it went and finish the command."""
        self._areas_listen(False)
        self._areas_reading = False
        reader = self._areas_reader
        auto = self._areas_auto_zone
        self._areas_auto_zone = None
        if reader.ok:
            count = self._write_areas(reader)
            if count is not None:
                note = f" (automatic: area {auto} was unknown)" if auto else ""
                self._client([f"Mapper areas: {count} areas read{note}"])
        else:
            self._client([f"Mapper areas: the area list could not be read ({reader.reason})"])
        self.api("plugins.core.mudcmds:command.finish")(AREAS_TYPE)

    def _write_areas(self, reader: AreasReader) -> int | None:
        """Merge the rows into the stored areas; return how many were written, None on failure."""
        areas = [
            merge_area_row(row, self._mapper_api("area.get")(row.keyword)) for row in reader.rows
        ]
        written = 0
        try:
            for chunk in _chunks(areas, lambda _: 1):
                result = self._mapper_api("map.batch.add")(areas=chunk)
                if result is None:
                    raise _BatchRefusedError
                written += int(result["areas"])
        except (sqlite3.Error, _BatchRefusedError) as exc:
            log_to(self.plugin_id, logging.ERROR, "writing the areas failed", exc_info=True)
            reason = (
                "the mapper refused a batch" if isinstance(exc, _BatchRefusedError) else str(exc)
            )
            self._client([f"Mapper areas: the area list could not be read ({reason})"])
            return None
        self._areas_covered.update(row.keyword for row in reader.rows)
        return written

    def _abort_areas(self) -> None:
        """Drop a read that did not finish; what was stored stays."""
        self._areas_listen(False)
        self._areas_reading = False
        self._areas_auto_zone = None
        self._areas_reader.start()

    def _eventcb_areas_timeout(self) -> None:
        """No end to the reply: the queue is freed by the timeout, so stop reading."""
        if not self._areas_reading:
            return
        self._abort_areas()
        self._client(["Mapper areas: the area list could not be read (timed out)"])

    @AddCommand()
    @AddParser(description="read the area list from the MUD and store each area's name")
    def _command_readareas(self) -> CommandResult:
        """Send areas keywords and store the names and level ranges it lists."""
        if self._areas_reading:
            return CommandResult(False, ["Mapper areas: the area list is already being read"])
        if not self.api("libs.api:character.is.active")():
            return CommandResult(False, ["Mapper areas: the character is not active"])
        self._queue_areas()
        return CommandResult(True, ["Mapper areas: reading the area list"])

    # assumed continent exits

    def _continent_reset(self) -> None:
        """Drop the continent index; the next search reads the map again."""
        self._continent = ContinentIndex()
        self._continent_loaded = False

    def _continent_load(self) -> None:
        """Read the stored continent rooms and their exits into the index, once."""
        self._continent = ContinentIndex()
        for room in self._mapper_api("room.list")() or []:
            found = continent_room(room)
            if found is not None:
                exits = self._mapper_api("exit.list")(str(found.uid)) or []
                self._continent.set_room(found, self._exit_map(exits))
        self._continent_loaded = True

    @staticmethod
    def _exit_map(exits: object) -> dict[str, str]:
        """Return a list of exit dicts as direction to touid."""
        if not isinstance(exits, list):
            return {}
        return {
            str(e["dir"]): str(e.get("touid", "-1"))
            for e in exits
            if isinstance(e, dict) and "dir" in e
        }

    def _continent_factory(self, request: dict[str, Any]) -> Callable[[str], Any] | None:
        """Give the path search a provider of assumed exits, from a snapshot taken here."""
        if not self._continent_loaded:
            self._continent_load()
        snapshot = self._continent.snapshot()
        if not snapshot.grids:
            return None
        return lambda uid: assumed_exits(snapshot, uid)

    @RegisterToEvent(event_name=EVENT_ROOM_CHANGED)
    def _eventcb_room_changed(self) -> None:
        """A room was stored or updated: keep the index in step, once it is loaded."""
        uid = self._record().get("uid")
        if not self._continent_loaded or not isinstance(uid, str):
            return
        room = self._mapper_api("room.get")(uid)
        found = continent_room(room)
        if found is None:
            self._continent.discard(uid)
            return
        self._continent.set_room(found, self._exit_map((room or {}).get("exits")))

    @RegisterToEvent(event_name=EVENT_MAP_CHANGED)
    def _eventcb_map_changed(self) -> None:
        """A batch changed the map: read it again on the next search."""
        self._continent_reset()

    def _trigger_walk_refused(self) -> None:
        """The MUD refused a move: an assumed step is blocked, any other step is left alone."""
        step = self._current_step()
        if step is not None and step.get("assumed"):
            self._mapper_api("walk.refusal.set")(REFUSAL_BLOCKED)

    async def _assumed_timeout(self, token: int) -> None:
        """Report an assumed step the MUD did not answer in time as blocked."""
        await asyncio.sleep(GRID_MOVE_TIMEOUT)
        if token != self._assumed_token:
            return
        step = self._current_step()
        if step is not None and step.get("assumed"):
            self._mapper_api("walk.refusal.set")(REFUSAL_BLOCKED)

    @RegisterToEvent(event_name=EVENT_WALK_FAILED)
    def _eventcb_walk_failed(self) -> None:
        """The walk stopped or failed: drop the commands still waiting, put the portal back."""
        self._send_token += 1
        self._held_walk = None
        self._clear_walk_ids()
        self._resume_claim = False
        self._assumed_token += 1
        self._restore_portal()
        self._goto_sent()
        self._doors(False)
        record = self._record()
        pending, self._pending_walk = self._pending_walk, None
        # the client was told: the walk came from a command or a web request
        reported = record.get("reported") is True
        if reported:
            self._cancel_own_movements()
        target = record.get("target")
        if record.get("reason") != "no path" or not target:
            return
        # a failed resume leaves the walk stopped and gets no fallback
        if pending is None and not (reported and self._walk_state().get("state") != "stopped"):
            return
        use_exits = pending is None or not pending[1]
        if self._speedwalk_fallback(str(target), use_exits, use_exits):
            return
        self._grid_begin(str(target), use_exits)

    @RegisterToEvent(event_name=EVENT_WALK_STARTED)
    def _eventcb_walk_started(self) -> None:
        """A walk found its path: it replaces a movement of the plugin's own."""
        self._cancel_own_movements()

    @RegisterToEvent(event_name=EVENT_WALK_DONE)
    def _eventcb_walk_done(self) -> None:
        """The walk is over: the door lines are no longer read."""
        self._assumed_token += 1
        self._pending_walk = None
        self._doors(False)

    @RegisterToEvent(event_name=EVENT_WALK_STEP)
    def _eventcb_walk_step(self) -> None:
        """A step was sent (or sent again): read the door lines, and age the exits line."""
        self._steps_sent += 1
        self._step_open = True
        self._route = []
        self._pending_walk = None
        self._assumed_token += 1
        step = self._record().get("step")
        if isinstance(step, dict) and step.get("assumed"):
            self.api("libs.asynch:task.add")(
                self._assumed_timeout(self._assumed_token), f"{self.plugin_id}:assumed"
            )
        self._doors(True)

    @RegisterToEvent(event_name=EVENT_ROOM_MISMATCH)
    def _eventcb_room_mismatch(self) -> None:
        """Tell the client that a room contradicts the map."""
        record = self._record()
        differences = record.get("differences")
        if isinstance(differences, dict):
            self._client(mismatch_lines(str(record.get("uid")), differences, self._escape))

    # room flags

    def _trigger_noportal(self) -> None:
        """The room does not allow portals.

        A portal the mapper put on is taken off again. A walk that is walking cannot use this
        step either, so it is told the step is blocked.
        """
        self._set_flag(FLAG_NOPORTAL)
        self._portal_refused()
        if self._walking():
            self._mapper_api("walk.refusal.set")(REFUSAL_BLOCKED)

    def _portal_refused(self) -> None:
        """The portal did not work: drop what waits behind it and put the gear back.

        The held commands were planned for the portal's room, so they are never sent. A goto
        ends here and the client is told; a walk goes on by its own refusal handling.
        """
        wait = self._portal_wait
        waiting = wait is not None and wait.send_token == self._send_token
        if self._taken is None and self._held_walk is None and not waiting:
            return
        if not self._walking():
            self._portal_stop("the portal was refused")
            return
        self._send_token += 1
        self._held_walk = None
        self._clear_walk_ids()
        self._restore_portal()
        self._goto_sent()

    def _portal_arrived(self, uid: str) -> None:
        """Judge a new room against the portal room awaited.

        The portal's room, or any room when none is awaited, puts the gear back and sends
        what is held. Rooms up to the one the portal is used from keep the wait. Any other
        room means the portal failed, and nothing held is sent.
        """
        wait = self._portal_wait
        if wait is None or wait.send_token != self._send_token or uid == wait.touid:
            self._restore_portal()
            self._release_walk()
        elif wait.entry is not None:
            if uid == wait.entry:
                wait.entry = None
            self._portal_listen()
        elif wait.walking:
            # the core mapper finds the walk a new path from this room
            self._held_walk = None
            self._clear_walk_ids()
            self._restore_portal()
        else:
            self._portal_stop(f"room {uid} is not the portal's room {wait.touid}")

    def _portal_listen(self) -> None:
        """Start the time the portal has to bring a new room, dropping an older timer."""
        self._portal_token += 1
        self.api("libs.asynch:task.add")(
            self._portal_timeout(self._portal_token), f"{self.plugin_id}:portal"
        )

    async def _portal_timeout(self, token: int) -> None:
        """Give up on a portal that brought no new room."""
        await asyncio.sleep(PORTAL_ARRIVAL_TIMEOUT)
        wait = self._portal_wait
        if token != self._portal_token or wait is None:
            return
        if wait.send_token != self._send_token:
            # what waited behind the portal was dropped already
            self._restore_portal()
        elif wait.walking:
            self._held_walk = None
            self._clear_walk_ids()
            self._restore_portal()
            self._client(["Mapper: no new room after the portal; the walk goes around it"])
            if self._walking():
                self._mapper_api("walk.refusal.set")(REFUSAL_BLOCKED)
        else:
            self._portal_stop("no new room after the portal")

    def _portal_stop(self, reason: str) -> None:
        """End a goto whose portal failed: drop what is held, say why, put the gear back.

        On the leg to the Aylor recall room the speedwalk ends with it.
        """
        self._halt_run("portal failed")
        run = self._speedwalk
        if run is not None and run.state == "recall":
            self._speedwalk_stop(reason)
        else:
            self._client([f"Mapper: {reason}; the goto stops"])
        self._restore_portal()
        self._goto_sent()

    def _trigger_norecall(self) -> None:
        """The room does not allow recall."""
        self._set_flag(FLAG_NORECALL)

    def _set_flag(self, flag: str) -> None:
        """Add a flag to the current room, without touching its exits."""
        uid = self._current
        if uid is None:
            return
        room = self._mapper_api("room.get")(uid)
        if not room:
            return
        flags = list(room.get("flags") or [])
        if flag in flags:
            return
        changed = {
            "uid": uid,
            "name": room.get("name"),
            "area": room.get("area"),
            "terrain": room.get("terrain"),
            "x": room.get("x"),
            "y": room.get("y"),
            "z": room.get("z"),
            "details": room.get("details"),
            "flags": [*flags, flag],
        }
        self._mapper_api("room.add")(changed)
        self._publish(changed)
        self._client([f"Mapper: room {uid} marked {flag}"])

    # doors

    def _add_door_triggers(self) -> None:
        """Add the door triggers, off in their group, and the exits trigger, always on."""
        for name, regex, func in (
            ("door_closed", DOOR_CLOSED_REGEX, self._trigger_door_closed),
            ("door_wards", DOOR_WARDS_REGEX, self._trigger_door_wards),
            ("door_locked_key", DOOR_LOCKED_KEY_REGEX, self._trigger_door_blocked),
            ("door_locked_other", DOOR_LOCKED_OTHER_REGEX, self._trigger_door_blocked),
        ):
            self._add_trigger(name, regex, func, group=GROUP_DOORS)
        self._add_trigger("exits_tag", EXITS_REGEX, self._trigger_exits)

    def _doors(self, flag: bool) -> None:
        """Turn the door triggers on or off; the refusal trigger is added on first use."""
        if flag and not self._refusal_trigger:
            self._add_trigger(
                "walk_refused", GRID_REFUSAL_REGEX, self._trigger_walk_refused, GROUP_DOORS
            )
            self._refusal_trigger = True
        if flag and not self._notready_triggers:
            for line in NOT_READY_LINES:
                self._add_trigger(line.name, line.regex, self._trigger_not_ready, GROUP_DOORS)
            self._notready_triggers = True
        self.api("plugins.core.triggers:group.toggle.enable")(
            f"{self.plugin_id}.{GROUP_DOORS}", flag
        )

    def _resume_spent(self) -> bool:
        """Return True when this run already auto-resumed once (or is about to)."""
        if self._resume_claim:
            return True
        return self._walk_seen is not None and self._walk_seen == self._resumed_id

    def _trigger_not_ready(self) -> None:
        """The MUD says the character cannot move: stop the run, report, maybe wake or stand."""
        entry: NotReadyLine | None = NOT_READY_BY_NAME.get(str(self._record().get("trigger_name")))
        walking = self._walking()
        if entry is None or not (walking or self._route) or self._stop_flight is not None:
            return
        if entry.no_exit and walking:
            step = self._current_step()
            if step is not None and step.get("assumed"):
                return
        spent = self._resume_spent()
        self._halt_run(f"not ready: {entry.reason}")
        self._stop_begin(entry.action, resume=entry.action is not None and not spent)
        self._client([not_ready_message(entry.reason, entry.action, spent)])

    def _halt_run(self, reason: str) -> None:
        """Stop our side of the run: clear the core walk, or drop the goto's queued commands."""
        if self._walking():
            self._halting = True
            try:
                self._mapper_api("walk.clear")(reason)
            finally:
                self._halting = False
            return
        self._drop_waiting()
        self._doors(self._walking())

    def _drop_waiting(self) -> None:
        """Drop the commands still waiting in the proxy, and the route of a goto."""
        self._send_token += 1
        self._held_walk = None
        self._clear_walk_ids()
        self._route = []

    # a new run while one is under way (#474)

    def _under_way(self) -> bool:
        """Return True when commands of a run may still be queued in the game."""
        grid, run = self._grid, self._speedwalk
        return (
            self._goto_run is not None
            or self._step_open
            or (grid is not None and grid.sent is not None)
            or (run is not None and run.sent is not None)
            or self._pending_cexit is not None
            or (is_running(self._gmcp(GMCP_STATE)) is True and not self._run_answered)
        )

    def _sent_after_stop(self, flight: _StopFlight) -> bool:
        """Return True when something was sent after a stop, so it does not cancel it."""
        return self._step_open or (self._goto_run is not None and self._goto_run != flight.goto)

    def _answer_run(self) -> None:
        """The run the game reports is answered: it needs no stop while the state stays."""
        self._run_answered = is_running(self._gmcp(GMCP_STATE)) is True

    def _stop_before(
        self,
        kind: Literal["goto", "walk", "cexit", "speedwalk"],
        go: Callable[[], None],
        drop: Callable[[], None],
    ) -> bool:
        """Stop the run under way before a new one; True when the new one has to wait.

        With True, ``go`` is called once the stop is answered or times out, unless a newer
        run, ``stop`` or a disconnect drops the waiting one first. Only the newest waits.
        """
        flight = self._stop_flight
        if flight is None and not self._under_way():
            return False
        old, self._waiter = self._waiter, _Waiter(kind, go, drop)
        if old is not None:
            old.drop()
        if flight is not None:
            flight.resume = False
        if self._grid is not None or self._grid_target is not None:
            self._grid_cancel()
        if self._speedwalk is not None:
            self._speedwalk_cancel()
        self._drop_waiting()
        self._assumed_token += 1
        self._doors(False)
        pending, self._pending_cexit = self._pending_cexit, None
        if pending is not None:
            self._cexit_token += 1
            self._client([f"Mapper: custom exit ({pending[1]}) is not recorded, a new run began"])
        if flight is None or self._sent_after_stop(flight):
            if flight is not None:
                self._stop_older.append(flight)
            self._stop_begin(None, resume=False)
        else:
            self._travel_update()
        self._restore_portal()
        return True

    def _release_waiter(self) -> None:
        """Start the waiting run once no stop is unanswered."""
        if self._stop_flight is not None or self._waiter is None:
            return
        waiter, self._waiter = self._waiter, None
        self._travel_update()
        waiter.go()

    def _run_hold(self, request: dict[str, Any]) -> bool:
        """Hold a new goto or walk of the core mapper until the run under way has stopped.

        A goto also ends an active walk, which would send its next step into the goto. A
        walk leaves it: the core mapper replaces it.
        """
        hold_id = int(request["hold_id"])
        kind: Literal["goto", "walk"] = "walk" if request["kind"] == "walk" else "goto"
        if kind == "goto" and not self._own_starting:
            # someone else's goto replaces the plugin's own, also one to the same room
            self._own_goto = None
        held = self._stop_before(
            kind,
            partial(self._hold_finish, hold_id, True),
            partial(self._hold_finish, hold_id, False),
        )
        if kind == "goto":
            self._end_walk()
        return held

    def _hold_finish(self, hold_id: int, go: bool) -> None:
        """Release or drop a held goto or walk; the core mapper ignores an old id."""
        if self.api("libs.api:api.exists")(f"{MAPPER}:travel.hold.finish"):
            self._mapper_api("travel.hold.finish")(self.plugin_id, hold_id, go)

    def _end_walk(self) -> None:
        """Clear an active walk that a new goto, cexit or speedwalk replaces."""
        if self._walk_state().get("state") not in ("walking", "searching"):
            return
        self._halting = True
        try:
            self._mapper_api("walk.clear")("replaced")
        finally:
            self._halting = False

    @RegisterToEvent(event_name=EVENT_GMCP_WRONGDIR)
    def _eventcb_wrongdir(self) -> None:
        """The MUD says the last move went the wrong way: stop the run as the original does."""
        if self._stop_flight is not None or not (self._walking() or self._route):
            return
        self._halt_run(f"not ready: {WRONGDIR_LINE.reason}")
        self._stop_begin(None, resume=False)
        self._client([not_ready_message(WRONGDIR_LINE.reason, None, False)])

    @RegisterToEvent(event_name=EVENT_TRAVEL_STOPPED)
    def _eventcb_travel_stopped(self) -> None:
        """Something was stopped: send ``stop`` for what the game may still have queued.

        Raised for a typed ``stop``, a web ``stop``, another plugin's ``walk.clear`` and a
        ``resume`` for a named room that stops a movement first.
        """
        if self._halting:
            return
        record = self._record()
        # read before anything below is cleared
        own_moves = self._grid is not None or (
            self._speedwalk is not None and self._speedwalk.state == "walking"
        )
        queued = (
            bool(record.get("goto") or record.get("walk"))
            or own_moves
            or self._goto_run is not None
            or self._step_open
            or is_running(self._gmcp(GMCP_STATE)) is True
        )
        plugins = record.get("plugins") or {}
        recording = self.plugin_id in plugins and self._pending_cexit is not None
        if recording:
            # nothing is learned from a room that arrives later; _halt_run drops what waits
            self._pending_cexit = None
            self._cexit_token += 1
            queued = True
        flight = self._stop_flight
        # sent after the stop in flight, so that stop does not cancel it
        newer = own_moves or (flight is not None and self._sent_after_stop(flight))
        # raised by our own resume after a wake or stand: the stop before it was just
        # answered, and this resume stays the one the run gets
        if self._resume_running:
            queued = own_moves
        else:
            self._resume_claim = False
            self._resumed_id = None
        self._pending_walk = None
        if flight is not None:
            flight.resume = False
            self._travel_update()
        self._drop_stopped_waiter(record, self.plugin_id in plugins)
        if self.plugin_id in plugins or record.get("goto_search"):
            self._cancel_own_movements()
        self._halt_run("stopped")
        if queued and (flight is None or newer):
            if flight is not None:
                self._stop_older.append(flight)
            self._stop_begin(None, resume=False)
        self._restore_portal()

    def _drop_stopped_waiter(self, record: dict[str, Any], ours: bool) -> None:
        """Forget the waiting run that was just stopped; nothing of it was sent.

        The core mapper drops a goto or walk it holds itself. ``ours`` is True when our own
        movement label was among the stopped ones.
        """
        waiter = self._waiter
        if waiter is None:
            return
        stopped = {
            "goto": bool(record.get("goto_search")),
            "walk": bool(record.get("walk_search")),
            "cexit": ours,
            "speedwalk": ours,
        }
        if stopped[waiter.kind]:
            self._waiter = None
            self._travel_update()

    def _cancel_own_movements(self) -> None:
        """Cancel a grid leg and a speedwalk; nothing resumes behind the user's new run."""
        if self._stop_flight is not None:
            self._stop_flight.resume = False
        self._grid_cancel()
        self._speedwalk_cancel()

    def _stop_begin(self, action: str | None, *, resume: bool) -> None:
        """Send one ``stop`` and wait for the MUD's answer before anything else is sent."""
        self._stop_token += 1
        self._stop_flight = _StopFlight(self._stop_token, action, resume, self._goto_run)
        self._stop_listen()
        self._step_open = False
        self._travel_update()
        self._mud(["stop"])
        self.api("libs.asynch:task.add")(
            self._stop_timeout(self._stop_token), f"{self.plugin_id}:stop"
        )

    def _stop_end(self) -> _StopFlight | None:
        """End the oldest stop not yet answered and return it."""
        if self._stop_older:
            return self._stop_older.pop(0)
        flight, self._stop_flight = self._stop_flight, None
        self._stop_token += 1
        if flight is not None:
            self._stop_listen()
            self._travel_update()
        return flight

    def _stop_listen(self) -> None:
        """Read the cancelled-queue lines while a stop is in flight or a goto is awaited.

        The trigger is added on first use.
        """
        if not self._stop_trigger:
            self._add_trigger(
                STOP_REPLY_TRIGGER, STOP_REPLY_REGEX, self._trigger_stop_reply, GROUP_STOP
            )
            self._stop_trigger = True
        self.api("plugins.core.triggers:group.toggle.enable")(
            f"{self.plugin_id}.{GROUP_STOP}",
            self._stop_flight is not None or self._goto_run is not None,
        )

    def _end_stopped_goto(self, flight: _StopFlight | None) -> None:
        """End the goto whose commands a ``stop`` cancelled.

        With no ``stop`` of our own in flight it was typed to the MUD and cancels the goto
        awaited now. A reply to our own ends only the goto it was sent for.
        """
        walk_id = self._goto_run
        if walk_id is not None and (flight is None or flight.goto == walk_id):
            self._goto_end(walk_id)

    def _trigger_stop_reply(self) -> None:
        """The MUD cancelled its queue: end the goto, then wake or stand and resume if asked."""
        flight = self._stop_end()
        if flight is None and self._wait_held():
            self._goto_wait_cancelled()
            return
        self._answer_run()
        self._end_stopped_goto(flight)
        self._release_waiter()
        if flight is None or not flight.resume or flight.action is None:
            return
        self._mud([flight.action])
        self._resume_claim = True
        self._resume_running = True
        try:
            success, lines = self.api("plugins.core.commands:command.run")(MAPPER, "resume")
        finally:
            self._resume_running = False
        if success is not True:
            self._resume_claim = False
        elif self._resume_claim:
            self._claim_token += 1
            self.api("libs.asynch:task.add")(
                self._claim_timeout(self._claim_token), f"{self.plugin_id}:claim"
            )
        if lines:
            self._client(list(lines))

    async def _claim_timeout(self, token: int) -> None:
        """End an auto-resume claim whose resume started no walk (already there, or no path)."""
        await asyncio.sleep(RESUME_CLAIM_TIMEOUT)
        if token == self._claim_token:
            self._resume_claim = False

    async def _stop_timeout(self, token: int) -> None:
        """End a stop the MUD never answered, without resuming; older ones go with it."""
        await asyncio.sleep(STOP_REPLY_TIMEOUT)
        if self._stop_flight is not None and self._stop_flight.token == token:
            self._stop_older.clear()
            flight = self._stop_end()
            self._answer_run()
            self._end_stopped_goto(flight)
            self._release_waiter()

    # the end of a goto

    @RegisterToEvent(event_name=EVENT_GOTO_STARTED)
    def _eventcb_goto_started(self) -> None:
        """A goto sent its path: echo the marker once the plugin has nothing left to send.

        It replaces a movement of the plugin's own, unless it is a speedwalk's recall leg.
        """
        record = self._record()
        self._own_goto = None
        run = self._speedwalk
        recalling = run is not None and run.state == "recall"
        if not (recalling and record.get("target") == AYLOR_RECALL_UID):
            self._cancel_own_movements()
        walk_id = self._walk_of(record)
        if walk_id is None:
            return
        self._goto_run = walk_id
        self._goto_echoed = False
        self._stop_listen()
        if self._goto_unsent == walk_id:
            self._goto_end(walk_id)
        else:
            self._goto_sent()

    def _goto_sent(self) -> None:
        """Echo the marker of the awaited goto, once, when no command of it waits here.

        Without a level the right form of echo is not known, so the end is reported at once.
        """
        walk_id = self._goto_run
        if walk_id is None or self._goto_echoed or self._rest_waiting():
            return
        if self._stop_flight is not None and self._stop_flight.goto == walk_id:
            return  # the echo would follow the stop; the reply ends this goto
        command = goto_end_command(self._gmcp(GMCP_LEVEL), self._goto_load, walk_id)
        if command is None:
            self._step_open = True
            self._goto_end(walk_id)
            return
        self._goto_echoed = True
        self._mud([command])

    def _rest_waiting(self) -> bool:
        """Return True when commands are held, or a task has yet to send them."""
        held = self._held_walk
        return (
            (held is not None and held[1] == self._send_token)
            or self._rest_token == self._send_token
            or self._wait_held()
        )

    # a wait in a goto (#487)

    def _wait_held(self) -> bool:
        """Return True when the rest of the current goto is held before a wait."""
        held = self._goto_wait
        return held is not None and held.send_token == self._send_token

    def _hold_wait(
        self, chunks: Sequence[tuple[float, list[str]] | PortalStep], token: int
    ) -> bool:
        """Hold the rest of an awaited goto and echo a marker behind what was sent.

        False when no marker can be used, so the seconds start at once: no goto is awaited,
        its end marker is out, or the level is not known.
        """
        if self._goto_run is None or self._goto_echoed:
            return False
        number = self._goto_wait_number + 1
        command = goto_wait_command(self._gmcp(GMCP_LEVEL), self._goto_load, number)
        if command is None:
            return False
        self._goto_wait_number = number
        self._goto_wait = _GotoWait(number, chunks, token)
        self._mud([command])
        self._goto_wait_listen()
        return True

    def _goto_wait_listen(self) -> None:
        """Start the time the marker has to come back, dropping an older timer."""
        self._goto_wait_token += 1
        self.api("libs.asynch:task.add")(
            self._goto_wait_timeout(self._goto_wait_token), f"{self.plugin_id}:gotowait"
        )

    def _trigger_goto_wait(self) -> None:
        """The marker before a wait came back (the line is hidden): start the seconds."""
        matches = self._record().get("matches", {})
        held = self._goto_wait
        if held is None or not self._wait_held():
            return
        if matches.get("load") != self._goto_load or int(matches["number"]) != held.number:
            return
        self._goto_wait_token += 1  # the wait may be longer than the timer
        self._goto_wait = None
        self._send_rest(held.chunks, held.send_token, counted=True)

    async def _goto_wait_timeout(self, token: int) -> None:
        """Give up on a marker that did not come back and brought no new room."""
        await asyncio.sleep(GOTO_WAIT_TIMEOUT)
        if token != self._goto_wait_token or not self._wait_held():
            return
        walk_id = self._goto_run
        self._goto_wait = None
        self._halt_run("no answer before a wait")
        self._client(["Mapper: the game did not answer before a wait; the goto stops"])
        self._restore_portal()
        # commands may still be queued, so the next run stops them first
        self._step_open = True
        if walk_id is not None:
            self._goto_end(walk_id)

    def _goto_wait_cancelled(self) -> None:
        """A cancelled-queue line with no ``stop`` of ours, while a goto is held before a wait.

        A cancelled queue took the marker with it, so the goto ends. With nothing to cancel,
        the goto stays held.
        """
        line = self._record().get("line")
        if str(getattr(line, "noansi", line)) != "-- Input Cancelled --":
            return
        walk_id = self._goto_run
        self._goto_wait = None
        self._halt_run("stopped")
        self._answer_run()
        self._restore_portal()
        self._client(["Mapper: the game cancelled its queue; the goto stops"])
        if walk_id is not None:
            self._goto_end(walk_id)

    def _trigger_goto_end(self) -> None:
        """The marker came back (the line is hidden): end its goto if this load sent it."""
        matches = self._record().get("matches", {})
        if matches.get("load") == self._goto_load:
            self._answer_run()
            self._goto_end(int(matches["walk"]))

    def _goto_end(self, walk_id: int) -> None:
        """Tell the core mapper the commands of a goto were carried out."""
        if walk_id == self._goto_run:
            self._goto_forget()
        self._mapper_api("goto.end.set")(self.plugin_id, walk_id)

    def _goto_forget(self) -> None:
        """Stop awaiting a goto, without a word to the core mapper."""
        if self._goto_run is None:
            return
        self._goto_run = None
        self._stop_listen()

    def _walk_state(self) -> dict[str, Any]:
        """Return the state of the core walk."""
        state: dict[str, Any] = self._mapper_api("walk.get")() or {}
        return state

    def _walking(self) -> bool:
        """Return True when the core mapper is walking."""
        return self._walk_state().get("state") == "walking"

    def _current_step(self) -> dict[str, Any] | None:
        """Return the step the walk is waiting on, or None when it is not walking."""
        state = self._walk_state()
        steps = state.get("steps")
        index = state.get("index")
        if state.get("state") != "walking" or not isinstance(steps, list):
            return None
        if not isinstance(index, int) or not 0 <= index < len(steps):
            return None
        step: dict[str, Any] = steps[index]
        return step

    def _forget_closed(self) -> None:
        """Forget the closed exits of the last exits line."""
        self._closed = frozenset()
        self._exit_set = frozenset()

    def _plain_exits(self, uid: str) -> frozenset[str]:
        """Return the plain directions of the stored exits of a room."""
        return plain_exit_directions(self._mapper_api("exit.list")(uid) or [])

    def _line_belongs(self, uid: str, other: str | None) -> bool:
        """Return True when the last exits line can only be the exits line of room uid.

        The line lists every plain direction, open and closed; it counts for uid only when they
        equal the plain exits stored for uid, and not also those of the other candidate room.
        Otherwise nothing is learned from it, and a debug line says why.
        """
        listed = self._exit_set
        if listed != self._plain_exits(uid):
            if other is not None and listed == self._plain_exits(other):
                self._debug("exits line is not room %s: it belongs to room %s", uid, other)
            else:
                self._debug("exits line matches neither room %s nor room %s", uid, other)
            return False
        if other is not None and other != uid and listed == self._plain_exits(other):
            self._debug("exits line is ambiguous between room %s and room %s", uid, other)
            return False
        return True

    def _trigger_exits(self) -> None:
        """Keep the closed exits of an exits line, and the count of steps sent when it came."""
        text = self._record().get("matches", {}).get("exits")
        self._closed = closed_directions(text)
        self._exit_set = exit_directions(text)
        self._closed_at = self._steps_sent
        self._exits_seen = True

    def _trigger_door_closed(self) -> None:
        """A closed door stopped the step: remember it, and have it opened if it can be."""
        self._door_refused(warded=False)

    def _trigger_door_wards(self) -> None:
        """A warded door stopped the step: remember it as warded, and retry if it can be."""
        self._door_refused(warded=True)

    def _door_refused(self, *, warded: bool) -> None:
        """A door stopped the step.

        While walking, the step's exit is remembered as a door and the step is sent again after
        an open, if it can be. During a goto the line only teaches the route's step the run was
        taking: no retry, no open. Anything else is blocked.
        """
        step = self._current_step()
        if step is not None:
            direction = door_direction(step)
            if direction is None:
                self._mapper_api("walk.refusal.set")(REFUSAL_BLOCKED)
                return
            self._learn_doors(str(step["fromuid"]), [direction], warded=warded)
            self._mapper_api("walk.refusal.set")(REFUSAL_CLOSED, open_command(direction))
            return
        run = route_step(self._route, self._current)
        if run is not None:
            self._learn_doors(str(run["fromuid"]), [str(door_direction(run))], warded=warded)
            return
        self._mapper_api("walk.refusal.set")(REFUSAL_BLOCKED)

    def _learn_doors(self, uid: str, directions: Iterable[str], *, warded: bool = False) -> None:
        """Remember the exits of a stored room in these directions as doors.

        Only an exit the mapper already lists is flagged, and only when the flag is new.
        """
        wanted = set(directions)
        letters = {letter for d in wanted if (letter := direction_letter(d)) is not None}
        stored = sorted(self._mapper_api("exit.list")(uid), key=lambda e: str(e["dir"]))
        for found in stored:
            direction = str(found["dir"])
            if direction not in wanted and direction_letter(direction) not in letters:
                continue
            requirement = with_door(found.get("requirement"), warded=warded)
            if requirement is None:
                continue
            self._mapper_api("exit.add")(uid, direction, found["touid"], found["cost"], requirement)
            self._debug(
                "room %s exit %s is a door%s", uid, direction, " (warded)" if warded else ""
            )

    def _route_arrived(self, uid: str) -> None:
        """End the goto route when the character is in a room off it or at its end."""
        if not self._route:
            return
        rooms = {step.get("fromuid") for step in self._route}
        if uid not in rooms or uid == self._route[-1].get("touid"):
            self._route = []
            self._doors(self._walking())

    def _trigger_door_blocked(self) -> None:
        """A locked door stopped the step: it will not open, so the walk goes around."""
        self._mapper_api("walk.refusal.set")(REFUSAL_BLOCKED)

    def _pass_door(self) -> bool:
        """Return True when the character walks through doors; False when skills is absent."""
        if not self.api("libs.api:api.exists")(API_SKILL_IS_AFFECTED):
            return False
        return bool(self.api(API_SKILL_IS_AFFECTED)(SKILL_PASS_DOOR))

    def _record_route(self, step: dict[str, Any]) -> None:
        """Remember the steps of a goto as it asks about them, and read the door lines for it."""
        if any(known.get("fromuid") == step.get("fromuid") for known in self._route):
            self._route = []
        self._route.append(dict(step))
        self._doors(True)

    def _pre_step(self, step: dict[str, Any]) -> list[str]:
        """Return the open to send before a step's move: the exit is a known door or shows closed.

        A door seen closed on a fresh exits line is remembered. Under pass door only a warded
        door is opened. From the first item portal or wait(N) of a goto on, the opens of later
        steps are kept back for `_movement`, and nothing is returned.
        """
        walk_id = self._walk_of(step)
        if walk_id is not None and walk_id != self._walk_seen:
            self._walk_seen = walk_id
            if self._resume_claim:
                self._resumed_id = walk_id
                self._resume_claim = False
                self._claim_token += 1
        if not self._walking():
            self._record_route(step)
        commands = self._door_commands(step)
        if self._walking() or walk_id is None:
            return commands
        if self._after_portal is not None and self._after_portal[0] != walk_id:
            self._after_portal = None
        if self._after_portal is None:
            if step_portal_serial(step) is not None or step_has_wait(step):
                self._after_portal = (walk_id, {})
            return commands
        # the rest of the goto waits, so the open waits for its step; and the core mapper
        # then gets no reason to split the path, which would cancel what waits (#437)
        if commands:
            key = (str(step.get("fromuid")), str(step.get("dir")))
            self._after_portal[1][key] = commands
        return []

    @staticmethod
    def _walk_of(step: dict[str, Any]) -> int | None:
        """Return the walk_id of a walk step, or None when it has none."""
        walk_id = step.get("walk_id")
        if isinstance(walk_id, int) and not isinstance(walk_id, bool):
            return walk_id
        return None

    def _clear_walk_ids(self) -> None:
        """Forget which goto the held walk and the kept-back opens belong to."""
        self._held_id = None
        self._after_portal = None
        self._movement_id = None

    def _door_commands(self, step: dict[str, Any]) -> list[str]:
        """Return the open for a step's exit when it is a known door or shows closed."""
        direction = door_direction(step)
        if direction is None:
            return []
        door, warded = door_flags(step.get("requirement"))
        if str(step.get("dir")) != direction:
            # a direction word shares its doors with the plain exit and the other words
            for twin in self._mapper_api("exit.list")(str(step["fromuid"])):
                if direction_letter(twin["dir"]) == direction:
                    twin_door, twin_warded = door_flags(twin.get("requirement"))
                    door, warded = door or twin_door, warded or twin_warded
        fresh = (
            self._closed_at == self._steps_sent
            and step.get("fromuid") == self._current
            and direction in self._closed
        )
        if fresh and self._line_belongs(str(step["fromuid"]), self._previous):
            self._learn_doors(str(step["fromuid"]), [direction])
        if not (door or fresh) or (self._pass_door() and not warded):
            return []
        return [open_command(direction)]

    # walking

    def _requirement(self, requirement: object, exit_dict: dict[str, Any]) -> bool:
        """Say whether the character may use an exit, from its level and tier."""
        level = self._gmcp(GMCP_LEVEL)
        tier = self._gmcp(GMCP_TIER)
        serial = (
            portal_serial(exit_dict.get("dir")) if exit_dict.get("fromuid") in ANYWHERE else None
        )
        if serial is not None and serial not in self._carried_serials():
            self._debug("exit %s blocked: item %s is not carried", exit_dict, serial)
            return False
        allowed = requirement_allowed(
            requirement,
            exit_dict,
            to_int(level) if level is not None else None,
            to_int(tier) if tier is not None else None,
        )
        if not allowed:
            self._debug("exit %s blocked by %s", exit_dict, requirement)
        return allowed

    def _room_markers(self, room: dict[str, Any]) -> list[str]:
        """Return the markers the core mapper draws in a room's box."""
        return room_markers(room)

    def _room_kind(self, room: dict[str, Any]) -> str | None:
        """Return the kind of a room, the first of its kind details, for the core mapper."""
        return room_kind(room)

    def _exit_preferred(self, exit_dict: dict[str, Any]) -> bool:
        """Say whether an exit wins a tie of equal cost: a custom exit does."""
        return is_cexit(exit_dict)

    def _movement(self, steps: list[dict[str, Any]]) -> list[str]:
        """Turn walk steps into commands; the commands after a wait are sent later."""
        walk_id = self._walk_of(steps[0]) if steps else None
        before = None
        if walk_id is not None and self._after_portal and self._after_portal[0] == walk_id:
            before = self._after_portal[1] or None
        plan = movement_plan(steps, before)
        held = self._held_walk
        if walk_id is not None and walk_id == self._held_id and held is not None:
            # the rest of the goto that is held behind a portal: it follows the held chunks
            self._held_walk = ([*held[0], *plan], held[1])
            return []
        if walk_id != self._goto_run:
            self._goto_forget()  # the core mapper replaces its wait with this goto or walk
        self._send_token += 1
        self._held_walk = None
        self._held_id = None
        self._movement_id = walk_id
        while plan:
            head = plan[0]
            if not isinstance(head, PortalStep):
                break
            plan.pop(0)
            if not self._walk_portal(head):
                self._goto_unsent = walk_id
                return []
            self._hold_walk(plan, self._send_token)
            return []
        if not plan:
            return []
        first = plan[0]
        self._send_rest(plan[1:], self._send_token)
        return first[1] if isinstance(first, tuple) else []

    def _walk_portal(self, step: PortalStep) -> bool:
        """Use a portal item of a walk; report and return False when it cannot be used."""
        failure = self._use_portal(step.serial)
        if failure is not None:
            self._client([f"Mapper: {failure}; the walk stops"])
            return False
        if step.touid is not None:
            entry = None if step.entry == self._current else step.entry
            self._portal_wait = _PortalWait(step.touid, entry, self._send_token, self._walking())
            self._portal_listen()
        return True

    def _hold_walk(
        self, chunks: Sequence[tuple[float, list[str]] | PortalStep], token: int
    ) -> None:
        """Keep the rest of a walk until the portal's room arrives and the gear is back."""
        self._held_walk = (chunks, token) if chunks else None
        self._held_id = self._movement_id if chunks else None

    def _release_walk(self) -> None:
        """Send the held rest of the walk, unless a newer walk or a cancel came first."""
        held, self._held_walk = self._held_walk, None
        self._clear_walk_ids()
        if held is not None and held[1] == self._send_token:
            self._send_rest(held[0], held[1])

    def _cancel_walk(self) -> None:
        """Drop the commands waiting to be sent, and any custom exit being recorded."""
        self._send_token += 1
        self._held_walk = None
        self._clear_walk_ids()
        self._cexit_token += 1
        self._pending_cexit = None
        self._taken = None
        self._portal_wait = None
        self._portal_token += 1
        self._resume_claim = False
        self._resumed_id = None
        self._goto_forget()
        self._waiter = None
        self._own_goto = None
        self._run_answered = False
        self._stop_older.clear()
        self._stop_end()
        self._pending_walk = None
        self._assumed_token += 1
        self._grid_cancel()
        self._speedwalk_cancel()
        # after the cancels, which set it for a move they leave unanswered
        self._step_open = False
        self._learner.clear()
        self._travel_update()

    def _mud(self, commands: list[str]) -> None:
        """Send commands to the MUD."""
        SendDataDirectlyToMud(NetworkData(commands, owner_id=f"{self.plugin_id}:walk"))()

    def _send_rest(
        self,
        chunks: Sequence[tuple[float, list[str]] | PortalStep],
        token: int,
        *,
        counted: bool = False,
    ) -> None:
        """Queue the chunks that follow a wait."""
        if chunks:
            self._rest_token = token
            self.api("libs.asynch:task.add")(
                self._send_later(chunks, token, counted=counted), f"{self.plugin_id}:walk"
            )

    async def _send_later(
        self,
        chunks: Sequence[tuple[float, list[str]] | PortalStep],
        token: int,
        *,
        counted: bool = False,
    ) -> None:
        """Send each chunk after its delay, unless a newer walk or a cancel came first.

        In a goto, a chunk with a delay is held until the game has carried out what came
        before it. ``counted`` is True when that was done for the first chunk.
        """
        for index, chunk in enumerate(chunks):
            if token != self._send_token:
                return
            if isinstance(chunk, PortalStep):
                self._rest_token = None
                if self._walk_portal(chunk):
                    self._hold_walk(chunks[index + 1 :], token)
                self._goto_sent()
                return
            delay, commands = chunk
            if delay and not (counted and index == 0) and self._hold_wait(chunks[index:], token):
                self._rest_token = None
                return
            if delay:
                self._client([f"Mapper: waiting {delay:g} seconds"])
                await asyncio.sleep(delay)
                if token != self._send_token:
                    return
            if commands:
                self._mud(commands)
        self._rest_token = None
        self._goto_sent()

    # continent grid

    @RegisterToEvent(event_name=EVENT_ARGS_MODIFY)
    def _eventcb_args_modify(self) -> None:
        """Watch the walk commands of the core mapper; the event is read, never changed.

        The core raises it only for a command with arguments; the walk events cover the rest.
        A walk command cancels a grid leg and a speedwalk at once. ``walkto`` and ``next``
        are remembered, with whether ``-n`` was given, so a ``no path`` from them starts the
        grid fallback without the portals. A goto with no path is handled from its event.
        """
        record = self._record()
        command = record.get("command")
        if record.get("plugin_id") != MAPPER:
            return
        if command not in GRID_CANCEL_COMMANDS:
            return
        args = str(record.get("args") or "")
        self._pending_walk = None
        if not self._resume_running:
            self._resume_claim = False
            self._resumed_id = None
            if self._stop_flight is not None:
                # a typed command is the user's decision: no stand or resume behind it
                self._stop_flight.resume = False
        self._grid_cancel()
        self._speedwalk_cancel()
        if command in GRID_WATCHED_COMMANDS:
            self._pending_walk = (str(command), noportals_arg(args))

    def _current_cell(self) -> tuple[Cell, str] | None:
        """Return the cell and area of the current room when it is a continent cell."""
        room = self._known_room(self._current)
        cell = grid_cell(room)
        if room is None or cell is None or not isinstance(room.get("area"), str):
            return None
        return cell, str(room["area"])

    def _goto_own(self, target: str) -> bool:
        """Start a goto of the plugin's own, whose failure starts no fallback (#480)."""
        self._own_goto, self._own_starting = target, True
        try:
            started = bool(self._mapper_api("goto.start")(target))
        finally:
            self._own_starting = False
        if not started:
            self._own_goto = None
        return started

    @RegisterToEvent(event_name=EVENT_GOTO_FAILED)
    def _eventcb_goto_failed(self) -> None:
        """A goto sent nothing: with no path, walk the area's speedwalk or hint at walkto.

        The plugin's own goto gets neither; a failed leg to the recall room ends its speedwalk.
        """
        record = self._record()
        target, reason = str(record.get("target")), str(record.get("reason"))
        own, self._own_goto = self._own_goto == target, None
        if own:
            run = self._speedwalk
            if run is not None and run.state == "recall":
                self._speedwalk_stop(f"the goto to the Aylor recall room failed: {reason}")
            return
        self._cancel_own_movements()
        if reason != "no path":
            return
        portals, recalls = bool(record.get("portals", True)), bool(record.get("recalls", True))
        # goto -n found no path without the portals or recalls, which the fallback may use
        if not (portals and recalls) and (
            self._mapper_api("path.get")(str(record.get("start")), target) is not None
        ):
            return
        if self._speedwalk_fallback(target, portals, recalls):
            return
        if self._current_cell() is not None:
            self._client(
                [f"Mapper: no stored path to {target}; walkto {target} tries grid moves from here"]
            )

    def _grid_begin(self, target: str, portals: bool) -> None:
        """Start the grid fallback for a walk that found no path, from a continent cell."""
        here = self._current_cell()
        if here is None or target == self._current:
            return
        self._grid_cancel()
        self._grid_target = target
        self._travel_update()
        self.api("libs.asynch:task.add")(
            self._grid_search(target, portals, self._current, self._grid_token),
            f"{self.plugin_id}:grid",
        )

    async def _grid_search(self, target: str, portals: bool, start: str | None, token: int) -> None:
        """Search for a grid leg; forget the movement when this search started none."""
        try:
            await self._grid_pick(target, portals, start, token)
        finally:
            if token == self._grid_token and self._grid is None:
                self._grid_target = None
                self._travel_update()

    async def _grid_pick(self, target: str, portals: bool, start: str | None, token: int) -> None:
        """Pick the connecting rooms to walk toward, then start the first leg."""
        here = self._current_cell()
        if here is None or start is None:
            return
        cell, area = here
        goals: list[tuple[str, Cell]] = []
        target_room = self._known_room(target)
        target_cell = grid_cell(target_room)
        if target_room is not None and target_cell is not None and target_room.get("area") == area:
            goals.append((target, target_cell))
        else:
            rooms: list[dict[str, Any]] = self._mapper_api("room.list")(area=area) or []
            cells = {str(room.get("uid")): grid_cell(room) for room in rooms}
            for uid in nearest_cells(rooms, cell, GRID_CANDIDATES):
                await asyncio.sleep(0)
                if token != self._grid_token or self._current != start:
                    return
                path = self._mapper_api("path.get")(uid, target, portals=portals, recalls=portals)
                found = cells.get(uid)
                if path is not None and found is not None:
                    goals.append((uid, found))
        if token != self._grid_token or self._current != start:
            return
        if not goals:
            self._client([f"Mapper: no path to {target}, and no stored room near here leads to it"])
            return
        self._grid = _GridWalk(target, area, portals, cell, goals)
        self._grid_trigger_set(True)
        self._client([f"Mapper: no stored path to {target}; trying grid moves from here"])
        self._grid_aim()
        self._grid_next()

    def _grid_trigger_set(self, flag: bool) -> None:
        """Turn the refusal trigger on for a leg and off after it; it is added on first use."""
        if not self._grid_trigger:
            if not flag:
                return
            self._add_trigger("grid_refused", GRID_REFUSAL_REGEX, self._trigger_grid, GROUP_GRID)
            self._grid_trigger = True
        self.api("plugins.core.triggers:group.toggle.enable")(
            f"{self.plugin_id}.{GROUP_GRID}", flag
        )

    def _grid_aim(self) -> None:
        """Set the move budget for the goal being walked to."""
        grid = self._grid
        if grid is None:
            return
        grid.moves = 0
        grid.budget = 2 * manhattan(grid.cell, grid.goals[0][1]) + GRID_SLACK

    def _grid_next(self) -> None:
        """Send the next move toward the goal, or move on to the next goal, or stop."""
        grid = self._grid
        while grid is not None:
            goal = grid.goals[0][1]
            if grid.cell == goal:
                self._grid_handoff()
                return
            if grid.moves >= grid.budget:
                self._grid_stop("the move budget ran out")
                return
            direction = next_grid_move(grid.cell, goal, grid.refused)
            if direction is not None:
                self._grid_send(grid, direction)
                return
            grid.goals.pop(0)
            if not grid.goals:
                self._grid_stop("every move toward the connecting rooms was refused")
                return
            self._grid_aim()

    def _grid_send(self, grid: _GridWalk, direction: str) -> None:
        """Send one grid move and start its timeout."""
        grid.sent = direction
        grid.moves += 1
        self._grid_token += 1
        self._mud([direction])
        self.api("libs.asynch:task.add")(
            self._grid_timeout(self._grid_token), f"{self.plugin_id}:grid"
        )

    async def _grid_timeout(self, token: int) -> None:
        """Count a move the MUD did not answer in time as refused."""
        await asyncio.sleep(GRID_MOVE_TIMEOUT)
        grid = self._grid
        if token != self._grid_token or grid is None or grid.sent is None:
            return
        self._grid_refused()

    def _trigger_grid(self) -> None:
        """The MUD refused the grid move that was just sent."""
        grid = self._grid
        if grid is not None and grid.sent is not None:
            self._grid_refused()

    def _grid_refused(self) -> None:
        """Remember the refused move and try another."""
        grid = self._grid
        if grid is None or grid.sent is None:
            return
        grid.refused.add((grid.cell, grid.sent))
        grid.sent = None
        self._grid_token += 1
        self._grid_next()

    def _grid_arrived(self, uid: str, info: dict[str, Any]) -> None:
        """Read the room a grid move led to: go on, restart, hand over or stop."""
        grid = self._grid
        if grid is None or grid.sent is None:
            return
        direction, grid.sent = grid.sent, None
        self._grid_token += 1
        stored = room_from_gmcp(info, "", [])
        cell = grid_cell(stored)
        if cell is None or stored.get("area") != grid.area:
            self._grid_handoff()
            return
        if cell == opposite_cell(grid.cell, direction):
            self._grid_stop("grid direction mismatch")
            return
        expected = step_cell(grid.cell, direction)
        grid.cell = cell
        if uid == grid.goals[0][0] or cell == grid.goals[0][1]:
            self._grid_handoff()
            return
        if cell != expected:
            grid.restarts += 1
            if grid.restarts > GRID_MAX_RESTARTS:
                self._grid_stop("too many unexpected arrivals")
                return
            self._grid_aim()
        self._grid_next()

    def _grid_end(self) -> _GridWalk | None:
        """Drop the grid leg and stop reading its refusals; return what was running."""
        grid, self._grid = self._grid, None
        self._grid_token += 1
        self._grid_target = None
        if grid is not None:
            self._grid_trigger_set(False)
            if grid.sent is not None:
                self._step_open = True
        self._travel_update()
        return grid

    def _grid_cancel(self) -> None:
        """Cancel a grid leg or a search for one, without a word."""
        self._grid_end()

    def _grid_stop(self, reason: str) -> None:
        """Stop the grid leg and tell the client why."""
        grid = self._grid_end()
        if grid is not None:
            self._client([f"Mapper: the grid walk to {grid.target} stopped: {reason}"])

    def _grid_handoff(self) -> None:
        """Hand the walk over to the core mapper from where the character stands."""
        grid = self._grid_end()
        if grid is None:
            return
        started = self._mapper_api("walk.start")(
            grid.target, portals=grid.portals, recalls=grid.portals
        )
        if started:
            self._client([f"Mapper: the grid moves are done; walking to {grid.target}"])
        else:
            self._client([f"Mapper: could not start the walk to {grid.target}"])

    def _travel_update(self) -> None:
        """Tell the core mapper what of the plugin's own ``stop`` would end.

        A movement of the plugin, else a resume that waits for the reply to a ``stop``: without
        a record the core mapper answers that there is nothing to stop. Nothing is called when
        there is nothing to set or clear, or the core mapper is not there.
        """
        label: str | None = None
        if self._speedwalk is not None:
            label = f"speedwalk of {self._speedwalk.name}"
        elif self._grid_target is not None:
            label = f"grid walk to {self._grid_target}"
        elif self._pending_cexit is not None:
            # cut the command, not the label, so the closing bracket stays within 200
            command = "".join(char for char in self._pending_cexit[1] if char.isprintable())
            label = f"custom exit ({command[:186]})"
        elif self._waiter is not None and self._waiter.kind == "cexit":
            label = "waiting custom exit"
        elif self._stop_flight is not None and self._stop_flight.resume:
            label = "waiting resume"
        if label is None and not self._travel_recorded:
            return
        api = "travel.clear" if label is None else "travel.set"
        self._travel_recorded = False
        if not self.api("libs.api:api.exists")(f"{MAPPER}:{api}"):
            return
        if label is None:
            self._mapper_api(api)(self.plugin_id)
            return
        label = "".join(char for char in label if char.isprintable())[:200]
        self._mapper_api(api)(self.plugin_id, label)
        self._travel_recorded = True

    # speedwalks

    def _speedwalks_started(self) -> None:
        """The queue is sending speedwalks: start its timing and read the reply."""
        self._sw_reader.start()
        self._sw_reading = True
        self._sw_asked = False
        self._sw_queued = True
        self.api("plugins.core.mudcmds:command.start")(SPEEDWALKS_TYPE)

    def _queue_speedwalks(self) -> bool:
        """Queue speedwalks; return False while a read runs or the character is not active.

        The queue hides the reply from the client, which a typed speedwalks does not get.
        """
        if self._sw_reading or self._sw_asked or not self.api("libs.api:character.is.active")():
            return False
        self._sw_asked = True
        self.api("plugins.core.mudcmds:command.queue")(SPEEDWALKS_TYPE)
        return True

    def _auto_read_speedwalks(self) -> bool:
        """Send speedwalks by itself when none are stored; at most once per connection.

        Return True when it was queued. A failed read is not tried again by itself, so it cannot
        loop; ``speedwalks -r`` always sends.
        """
        if self._sw_auto_sent or self._speedwalk_entries():
            return False
        if not self._queue_speedwalks():
            return False
        self._sw_auto_sent = True
        return True

    def _speedwalks_missing(self, target: str) -> bool:
        """Return True when none are stored and the room is one a route could take the walk to."""
        return not self._speedwalk_entries() and self._speedwalk_area(target) is not None

    def _speedwalks_wanted(self) -> None:
        """A route is needed and none are stored: read them and tell the client to retry."""
        if self._auto_read_speedwalks():
            self._client(["Mapper: no speedwalks stored yet, reading them now; try again after"])
        elif self._sw_reading or self._sw_asked:
            self._client(["Mapper: no speedwalks stored yet, they are being read; try again after"])
        else:
            self._client(["Mapper: no speedwalks stored; read them with speedwalks -r"])

    def _speedwalks_line(self, text: str, is_prompt: bool) -> None:
        """Feed a line to the speedwalks reader; the first line of a typed reply starts a read."""
        if not self._sw_reading:
            if is_prompt or not re.match(SPEEDWALKS_START_REGEX, text):
                return
            self._sw_reader.start()
            self._sw_reading = True
        if self._sw_reader.feed(text, is_prompt):
            self._speedwalks_end()

    def _speedwalks_end(self) -> None:
        """The reply is complete: store the routes, say how it went and finish a queued command."""
        self._sw_reading = False
        queued, self._sw_queued = self._sw_queued, False
        reader = self._sw_reader
        if reader.ok:
            areas = {
                str(area["uid"]): str(area.get("name") or "")
                for area in self._mapper_api("area.list")() or []
            }
            entries = match_rows(reader.rows, areas)
            self.speedwalks[SPEEDWALKS_ENTRIES] = {e.key: e.to_dict() for e in entries}
            self.speedwalks.sync()
            routes = sum(1 for entry in entries if entry.route is not None)
            self._client([f"Mapper speedwalks: {len(entries)} areas read, {routes} with a route"])
        else:
            self._client([f"Mapper speedwalks: the list could not be read ({reader.reason})"])
        if queued:
            self.api("plugins.core.mudcmds:command.finish")(SPEEDWALKS_TYPE)

    def _eventcb_speedwalks_timeout(self) -> None:
        """No end to the reply: the queue is freed by the timeout, so stop reading."""
        if not self._sw_queued:
            return
        self._sw_reading = False
        self._sw_queued = False
        self._sw_reader.start()
        self._client(["Mapper speedwalks: the list could not be read (timed out)"])

    def _speedwalk_entries(self) -> dict[str, Speedwalk]:
        """Return the stored entries by key.

        The store turns a key made of digits into an int, so keys are made text again.
        """
        stored = self.speedwalks.get(SPEEDWALKS_ENTRIES)
        if not isinstance(stored, dict):
            return {}
        return {
            str(key): Speedwalk.from_dict(str(key), value)
            for key, value in stored.items()
            if isinstance(value, dict)
        }

    def _speedwalk_area(self, target: str) -> str | None:
        """Return the area of a stored room a speedwalk could reach, or None.

        The room must not be a continent room, and its area must differ from the current one.
        """
        room = self._known_room(target)
        if room is None or continent_room(room) is not None or not room.get("area"):
            return None
        here = self._known_room(self._current)
        if here is not None and here.get("area") == room.get("area"):
            return None
        return str(room["area"])

    def _speedwalk_entry(self, target: str) -> Speedwalk | None:
        """Return the entry for the area of a stored room the speedwalk can reach.

        The area must have a route.
        """
        area = self._speedwalk_area(target)
        if area is None:
            return None
        entry = lookup(self._speedwalk_entries(), area)
        return entry if entry is not None and entry.route else None

    def _speedwalk_fallback(self, target: str, portals: bool = True, recalls: bool = True) -> bool:
        """Walk the stored route of the area of a room the map has no path to.

        Return True when the walk started. The character goes to the Aylor recall room, walks
        the route and, on the first arrival in the area, goes on to the room with a goto.
        """
        if self._speedwalks_missing(target):
            self._speedwalks_wanted()
            return False
        entry = self._speedwalk_entry(target)
        room = self._known_room(target)
        if entry is None or room is None or self._speedwalk is not None:
            return False
        self._client([f"Mapper: no stored path to {target}; trying the speedwalk of {entry.name}"])
        steps = expand_route(entry.route) if entry.route else None
        if steps is None:
            return False
        run = _SpeedwalkRun(
            entry.name, steps, target, str(room["area"]), portals=portals, recalls=recalls
        )
        return self._speedwalk_start(run)

    def _speedwalk_aim(self, run: _SpeedwalkRun) -> None:
        """Name the room a speedwalk is for, so that ``resume`` and ``where`` use it (#482).

        A speedwalk started by name is for no room.
        """
        if run.handoff:
            self._mapper_api("travel.destination.set")(run.handoff, run.portals, run.recalls)

    def _speedwalk_start(self, run: _SpeedwalkRun) -> bool:
        """Start a route: go to the Aylor recall room if not there, then walk it. False if not.

        A run under way is stopped first; the route then starts on the reply or the timeout.
        """
        if self._speedwalk is not None:
            return False
        # stop the run under way before anything of the speedwalk is sent, the goto to the
        # recall room too: its arrival must not start the walk while a stop is unanswered
        waiting = self._stop_before(
            "speedwalk",
            partial(self._speedwalk_resume_start, run),
            partial(self._speedwalk_drop, run),
        )
        self._end_walk()
        if waiting:
            run.state = "stopping"
            self._speedwalk = run
            self._speedwalk_aim(run)
            self._travel_update()
            self._client([f"Mapper: stopping the run under way for the speedwalk of {run.name}"])
            return True
        there = self._current == AYLOR_RECALL_UID
        if not there and not self._goto_own(AYLOR_RECALL_UID):
            self._client([f"Mapper: no path to the Aylor recall room, {run.name} not walked"])
            return False
        self._grid_cancel()
        self._speedwalk = run
        # after the goto to the recall room, which forgets the room named
        self._speedwalk_aim(run)
        # a run that waited for a stop still says so
        run.state = "walking" if there else "recall"
        self._travel_update()
        if there:
            self._client([f"Mapper: walking the speedwalk of {run.name}"])
            self._speedwalk_next()
            return True
        self._sw_token += 1
        self.api("libs.asynch:task.add")(
            self._speedwalk_recall_timeout(self._sw_token), f"{self.plugin_id}:speedwalk"
        )
        self._client([f"Mapper: going to the Aylor recall room for the speedwalk of {run.name}"])
        return True

    def _speedwalk_resume_start(self, run: _SpeedwalkRun) -> None:
        """Start a speedwalk that waited for a stop, checking the room again."""
        if self._speedwalk is not run:
            return
        self._speedwalk = None
        self._speedwalk_start(run)
        self._travel_update()

    def _speedwalk_drop(self, run: _SpeedwalkRun) -> None:
        """Drop a speedwalk that waited for a stop and was replaced."""
        if self._speedwalk is run:
            self._speedwalk_cancel()

    async def _speedwalk_recall_timeout(self, token: int) -> None:
        """Stop a speedwalk whose leg to the Aylor recall room stalled."""
        await asyncio.sleep(SPEEDWALK_RECALL_TIMEOUT)
        run = self._speedwalk
        if token == self._sw_token and run is not None and run.state == "recall":
            self._speedwalk_stop("the Aylor recall room was not reached in time")

    def _speedwalk_timeout_seconds(self) -> float:
        """Return the seconds a step waits for its new room."""
        return float(str(self._setting(SETTING_CEXIT_TIMEOUT)))

    def _speedwalk_next(self) -> None:
        """Send the next step, with the door commands before it, or finish the route."""
        run = self._speedwalk
        if run is None or run.state != "walking":
            return
        commands: list[str] = []
        while run.index < len(run.steps) and run.steps[run.index].kind == STEP_DOOR:
            commands.append(run.steps[run.index].command)
            run.index += 1
        if run.index >= len(run.steps):
            if commands:
                self._mud(commands)
            self._speedwalk_end(f"Mapper: the speedwalk of {run.name} is done")
            return
        step = run.steps[run.index]
        run.index += 1
        run.sent, run.origin, run.retried = step, self._current, False
        commands.append(step.command)
        self._speedwalk_send(commands)

    def _speedwalk_send(self, commands: list[str]) -> None:
        """Send commands for the step in flight and start its timeout."""
        self._sw_token += 1
        self._mud(commands)
        self.api("libs.asynch:task.add")(
            self._speedwalk_timeout(self._sw_token), f"{self.plugin_id}:speedwalk"
        )

    async def _speedwalk_timeout(self, token: int) -> None:
        """Handle a step the MUD did not answer in time.

        A move stops the walk. Any other step learns nothing, and no later arrival is credited to
        a command, so the walk goes on with learning off.
        """
        await asyncio.sleep(self._speedwalk_timeout_seconds())
        run = self._speedwalk
        if token != self._sw_token or run is None or run.sent is None:
            return
        step, run.sent = run.sent, None
        if step.kind == STEP_MOVE:
            self._speedwalk_stop(f"no new room after {step.command}")
            return
        run.learn = False
        self._client([f"Mapper: no new room after {step.command}; it is not stored as an exit"])
        self._speedwalk_next()

    def _speedwalk_line(self, text: str) -> None:
        """Read the lines that refuse the move being waited for."""
        run = self._speedwalk
        if run is None or run.sent is None or run.sent.kind != STEP_MOVE:
            return
        if re.match(GRID_REFUSAL_REGEX, text):
            self._speedwalk_stop(f"the MUD refused {run.sent.command}")
        elif re.match(DOOR_CLOSED_REGEX, text):
            self._speedwalk_closed(run, run.sent)
        elif any(
            re.match(regex, text)
            for regex in (DOOR_WARDS_REGEX, DOOR_LOCKED_KEY_REGEX, DOOR_LOCKED_OTHER_REGEX)
        ):
            self._speedwalk_stop(f"the door of {run.sent.command} will not open")

    def _speedwalk_closed(self, run: _SpeedwalkRun, step: Step) -> None:
        """A door is closed on a move: remember it, open it and send the move again, once."""
        if run.retried or run.origin is None:
            self._speedwalk_stop(f"the door of {step.command} stayed closed")
            return
        run.retried = True
        self._learn_doors(run.origin, [step.command])
        self._speedwalk_send([open_command(step.command), step.command])

    def _speedwalk_arrived(self, uid: str, info: dict[str, Any]) -> None:
        """Read a new room: reach the recall room, learn a step, hand over or send the next."""
        run = self._speedwalk
        if run is None:
            return
        if run.state == "recall":
            if uid == AYLOR_RECALL_UID:
                run.state = "walking"
                self._sw_token += 1
                self._client([f"Mapper: walking the speedwalk of {run.name}"])
                self._speedwalk_next()
            return
        step, origin, run.sent = run.sent, run.origin, None
        if step is None:
            return
        self._sw_token += 1
        if step.kind == STEP_OTHER and run.learn and origin is not None:
            self._speedwalk_learn(origin, step.command, uid)
        if run.handoff is not None and info.get("zone") == run.area:
            self._speedwalk_handoff(run)
            return
        self._speedwalk_next()

    def _speedwalk_learn(self, origin: str, command: str, uid: str) -> None:
        """Store a command that led from one room to another as a custom exit."""
        known = self._mapper_api("exit.list")(origin) or []
        if any(e.get("dir") == command and str(e.get("touid")) == uid for e in known):
            return
        self._mapper_api("exit.add")(origin, command, uid, 1, None)
        self._client([f"Mapper: custom exit {origin} ({command}) -> {uid}"])

    def _speedwalk_handoff(self, run: _SpeedwalkRun) -> None:
        """The area is reached: drop the rest of the route and go to the room."""
        target = str(run.handoff)
        self._speedwalk_end("")
        if self._current == target:
            return
        if self._goto_own(target):
            # the goto forgot the options the room was asked for with
            self._speedwalk_aim(run)
            self._client([f"Mapper: in the area of {run.name}; going to {target}"])
        else:
            self._client([f"Mapper: in the area of {run.name}; no path to {target}"])

    def _speedwalk_end(self, message: str) -> None:
        """Drop the speedwalk and say why, unless there is nothing to say."""
        self._speedwalk = None
        self._sw_token += 1
        self._travel_update()
        if message:
            self._client([message])

    def _speedwalk_stop(self, reason: str) -> None:
        """Stop the speedwalk and tell the client why."""
        run = self._speedwalk
        name = run.name if run is not None else "the route"
        self._speedwalk_end(f"Mapper: the speedwalk of {name} stopped: {reason}")

    def _speedwalk_cancel(self) -> None:
        """Drop a speedwalk without a word."""
        if self._speedwalk is not None and self._speedwalk.sent is not None:
            self._step_open = True
        self._speedwalk = None
        self._sw_token += 1
        self._travel_update()

    @AddAPI("speedwalk.get", description="get the stored route or note of an area, or None")
    def _api_speedwalk_get(self, area: str) -> dict[str, Any] | None:
        """Return the speedwalk of an area as a dict with key, name, keyword, route and note.

        @Yarea@w = the area keyword, or its name
        """
        entry = lookup(self._speedwalk_entries(), str(area))
        return {"key": entry.key, **entry.to_dict()} if entry is not None else None

    @AddAPI("speedwalk.run", description="go to the Aylor recall room and walk an area's route")
    def _api_speedwalk_run(self, area: str) -> bool:
        """Walk the stored route of an area from the Aylor recall room, learning its steps.

        The character first goes to the Aylor recall room unless it is there. Nothing is sent
        unless this is called.

        @Yarea@w = the area keyword, or its name

        This function returns True when the walk started, and False when the area has no route
        that can be walked or a speedwalk is already running.
        """
        if not self._speedwalk_entries():
            self._speedwalks_wanted()
            return False
        entry = lookup(self._speedwalk_entries(), str(area))
        if entry is None or not entry.route:
            return False
        steps = expand_route(entry.route)
        return steps is not None and self._speedwalk_start(_SpeedwalkRun(entry.name, steps))

    @AddAPI("speedwalk.goto", description="walk the area route to a room the map has no path to")
    def _api_speedwalk_goto(self, uid: str) -> bool:
        """Walk the route of a room's area, then go to the room.

        @Yuid@w = a stored room that is not on a continent

        This function returns True when the walk started.
        """
        return self._speedwalk_fallback(str(uid))

    @AddCommand()
    @AddParser(description="list the area routes from Aylor recall, or read them again")
    @AddArgument("filter", help="part of an area id or name", nargs="?", default="")
    @AddArgument("-r", "--refresh", help="send speedwalks and store the reply", action="store_true")
    def _command_speedwalks(self) -> CommandResult:
        """List the stored routes of the areas; with -r read them from the MUD first."""
        args = self._args()
        if args.get("refresh"):
            if self._sw_reading or self._sw_asked:
                return CommandResult(False, ["Mapper speedwalks: the list is already being read"])
            if not self._queue_speedwalks():
                return CommandResult(False, ["Mapper speedwalks: the character is not active"])
            return CommandResult(True, ["Mapper speedwalks: reading the list"])
        found = filter_entries(self._speedwalk_entries(), str(args.get("filter") or ""))
        if not found:
            return CommandResult(True, ["No speedwalks found"])
        rows = [(e.key, self._escape(e.name), self._escape(e.text())) for e in found]
        title = f"Mapper speedwalks: {len(rows)}"
        return CommandResult(True, self._text_table(title, SPEEDWALK_TEXT_COLUMNS, rows))

    # portal items

    def _eq_ready(self) -> bool:
        """Return True when every eq API a portal item needs exists."""
        exists = self.api("libs.api:api.exists")
        return all(bool(exists(name)) for name in API_EQ)

    def _eq_item(self, serial: int) -> dict[str, Any] | None:
        """Return the eq item with this serial, or None when eq or the item is missing."""
        if not self._eq_ready():
            return None
        item: dict[str, Any] | None = self.api(API_EQ_ITEM_GET)(serial)
        return item

    def _item_name(self, serial: int) -> str:
        """Return the escaped name of a portal item, or its serial when eq does not know it."""
        item = self._eq_item(serial)
        name = str(item.get("name") or "") if item else ""
        return self._escape(name) if name else str(serial)

    def _carried_serials(self) -> set[int]:
        """Return the serials eq reports as carried; none when eq is not there.

        The vault and the keyring do not count.
        """
        return {to_int(item.get("serial")) for item in self._carried()}

    def _carried(self) -> list[dict[str, Any]]:
        """Return eq's carried portals, or an empty list when eq cannot say."""
        if not self._eq_ready():
            return []
        carried = self.api(API_EQ_PORTAL_LIST_CARRIED)()
        return (
            [dict(i) for i in carried if isinstance(i, dict)] if isinstance(carried, list) else []
        )

    def _portal_names(self) -> dict[str, dict[str, Any]]:
        """Return a copy of the learned destinations by item name.

        The store turns a key made of digits into an int, so keys are made text again.
        """
        stored = self.portals.get(PORTAL_NAMES)
        if not isinstance(stored, dict):
            return {}
        return {str(k): dict(v) for k, v in stored.items() if isinstance(v, dict)}

    def _save_portal_names(self, names: dict[str, dict[str, Any]]) -> None:
        """Store the learned destinations."""
        self.portals[PORTAL_NAMES] = names
        self.portals.sync()

    def _portal_name_of(self, direction: str) -> str | None:
        """Return the name eq has for the item of an item portal exit, or None."""
        serial = portal_serial(direction)
        item = self._eq_item(serial) if serial is not None else None
        name = str(item.get("name") or "") if item else ""
        return name or None

    def _forget_portal(self, direction: str) -> None:
        """Forget the destination learned for the item an exit stands for, then sync."""
        name = self._portal_name_of(direction)
        names = self._portal_names()
        if name is not None and name in names:
            del names[name]
            self._save_portal_names(names)
            self._sync_portals()

    def _set_portal_level(self, direction: str, level: int) -> None:
        """Keep a level set by hand with the destination learned for the item, then sync."""
        name = self._portal_name_of(direction)
        names = self._portal_names()
        if name is not None and name in names:
            names[name]["level"] = max(level, 0)
            self._save_portal_names(names)
            self._sync_portals()

    def _item_exits(self) -> list[dict[str, Any]]:
        """Return the exits from the portal and recall rooms that stand for an item."""
        return [
            *self._mapper_api("exit.list")(ANYWHERE[0]),
            *self._mapper_api("exit.list")(ANYWHERE[1]),
        ]

    def _sync_portals(self, carried: object = None) -> None:
        """Make the item portal exits those of the carried portals with a learned destination.

        ``carried`` is the list eq reported; without it eq is asked, and with no eq nothing
        changes. The first non-empty list also moves the exits of the older serial scheme to
        item names; until then an empty list changes nothing.
        """
        if carried is None:
            if not self._eq_ready():
                return
            carried = self._carried()
        if not isinstance(carried, list):
            return
        items = [dict(i) for i in carried if isinstance(i, dict)]
        if items:
            self._migrate_portals()
        elif not self.portals.get(PORTAL_MIGRATED):
            # eq may not have read its items yet; the old exits wait for the first real list
            return
        add, remove = portal_exit_changes(self._portal_names(), items, self._item_exits())
        for fromuid, direction in remove:
            self._mapper_api("exit.remove")(fromuid, direction)
        for exit_dict in add:
            self._mapper_api("exit.add")(
                exit_dict["fromuid"],
                exit_dict["dir"],
                exit_dict["touid"],
                exit_dict["cost"],
                exit_dict["requirement"],
            )

    def _migrate_portals(self) -> None:
        """Once, turn the item exits stored by serial into destinations by item name.

        An exit whose item eq knows by name becomes a record, unless the name has one; the
        others are dropped by the sync that follows. Only the counts are reported.
        """
        if self.portals.get(PORTAL_MIGRATED) or not self._eq_ready():
            return
        names = self._portal_names()
        kept = dropped = 0
        for exit_dict in self._item_exits():
            direction = str(exit_dict.get("dir"))
            serial = portal_serial(direction)
            if serial is None:
                continue
            item = self._eq_item(serial)
            name = str(item.get("name") or "") if item else ""
            touid = str(exit_dict.get("touid") or "")
            if item is None or not name or touid in ("", "-1"):
                dropped += 1
                continue
            kept += 1
            if name in names:
                continue
            record: dict[str, Any] = {"touid": touid}
            level = requirement_level(exit_dict.get("requirement"))
            if level != to_int(item.get("level")):
                record["level"] = level
            names[name] = record
        self._save_portal_names(names)
        self.portals[PORTAL_MIGRATED] = True
        self.portals.sync()
        if kept or dropped:
            self._client(
                [f"Mapper: portal items are now kept by name: {kept} kept, {dropped} dropped"]
            )

    @RegisterToEvent(event_name=EVENT_EQ_PORTALS_CARRIED_CHANGED)
    def _eventcb_portals_carried_changed(self) -> None:
        """The carried portals changed: keep the item portal exits in step with them."""
        portals = self._record().get("portals")
        self._sync_portals(portals if isinstance(portals, list) else None)

    @RegisterToEvent(event_name=EVENT_EQ_PORTAL_USED)
    def _eventcb_portal_used(self) -> None:
        """A portal item was used: learn the room it leads to by the item's name.

        A later use that lands somewhere else corrects the record; a level set by hand stays.
        """
        record = self._record()
        self._learn_portal_used(record)
        name = record.get("name")
        touid = record.get("touid")
        if not isinstance(name, str) or not name or not isinstance(touid, str | int):
            return
        touid = str(touid)
        if not touid or touid == str(record.get("fromuid")):
            return
        names = self._portal_names()
        old = names.get(name)
        new: dict[str, Any] = {"touid": touid}
        if old is not None and "level" in old:
            new["level"] = old["level"]
        if old == new:
            return
        names[name] = new
        self._save_portal_names(names)
        self._client([f"Mapper: portal {self._escape(name)} -> {touid}"])
        self._sync_portals()

    def _use_portal(self, serial: int) -> str | None:
        """Take a portal item, wear it and send enter; return why it cannot, else None.

        Eq's ``portal.use`` does the wearing; the mapper keeps the handle it returns, for
        `_restore_portal` to put the portal back and wear back what it displaced.
        """
        self._restore_portal()
        if not self._eq_ready():
            return "the eq plugin is not loaded"
        item = self._eq_item(serial)
        if item is None:
            return f"eq does not know item {serial}"
        result: dict[str, Any] = self.api(API_EQ_PORTAL_USE)(serial, self._mud)
        if result.get("error"):
            return str(result["error"])
        self._taken = result.get("taken")
        return None

    def _restore_portal(self) -> None:
        """Put the taken portal back where it came from and wear what it displaced.

        The portal's room is no longer awaited.
        """
        self._portal_wait = None
        self._portal_token += 1
        taken = self._taken
        if taken is None:
            return
        self._taken = None
        if not self._eq_ready():
            return
        if not self.api(API_EQ_PORTAL_RESTORE)(taken):
            log_to(
                self.plugin_id,
                logging.WARNING,
                "portal %s was restored before eq saw its slot; held, second and shield re-worn",
                taken.get("serial"),
            )

    def _requirement_for(self, direction: str, level: object) -> dict[str, Any] | None:
        """Return the requirement of an exit with this direction and level; an item portal
        keeps its serial in it."""
        serial = portal_serial(direction)
        if serial is None:
            return requirement_from_level(level)
        return portal_requirement(serial, to_int(level))

    # commands

    def _args(self) -> dict[str, Any]:
        """Return the arguments of the running command."""
        args = self.api("plugins.core.commands:command.current.args.get")()
        return dict(args) if args else {}

    def _escape(self, text: str) -> str:
        """Escape colour codes so a name or note shows as it is."""
        result: str = self.api("plugins.core.colors:colorcode.escape")(text)
        return result

    # importing a MUSHclient map

    @AddCommand()
    @AddParser(description="import a MUSHclient Aardwolf.db into the map")
    @AddArgument("path", help="the Aardwolf.db file; quote it when it has spaces")
    def _command_importmush(self) -> CommandResult:
        """Import the rooms, exits, areas and notes of a MUSHclient map database."""
        if self._importing:
            return CommandResult(False, ["Mapper import: an import is already running"])
        try:
            path = resolve_import_path(str(self._args().get("path", "")))
        except MushDbError as exc:
            return CommandResult(False, [f"Mapper import: {exc}"])
        self._importing = True
        try:
            self.api("libs.asynch:task.add")(
                self._import(path, self._unload_token), f"{self.plugin_id}:import"
            )
        except Exception:
            self._importing = False
            raise
        return CommandResult(True, [f"Mapper import: reading {path}"])

    async def _import(self, path: Path, token: int) -> None:
        """Read the database in a thread, then write it to the mapper on the loop."""
        try:
            try:
                data = await asyncio.to_thread(read_mush_db, path)
            except MushDbError as exc:
                self._client([f"Mapper import: {exc}"])
                return
            except Exception:
                log_to(self.plugin_id, logging.ERROR, "reading %s failed", path, exc_info=True)
                self._client(["Mapper import: reading the file failed, see the plugin log"])
                return
            if token != self._unload_token:
                return
            await self._write_import(data, token)
        finally:
            self._importing = False

    async def _write_import(self, data: MushMap, token: int) -> None:
        """Write the read map through map.batch.add in chunks; captured data wins."""
        phase = "areas"
        done = 0
        total = len(data.areas)
        counts = {"areas": 0, "rooms": 0, "flagged": 0, "notes": 0, "exits": 0, "updated": 0}
        first = True

        async def write(batch: dict[str, Any], size: int) -> bool:
            """Write one chunk, report progress, yield between calls; False to stop."""
            nonlocal first, done
            if not first:
                await asyncio.sleep(0)
            first = False
            if token != self._unload_token:
                return False
            result = self._mapper_api("map.batch.add")(overwrite=False, **batch)
            if result is None:
                raise _BatchRefusedError
            counts["areas"] += result["areas"]
            counts["rooms"] += result["new_rooms"]
            counts["flagged"] += result["rooms"] - result["new_rooms"]
            counts["exits"] += result["new_exits"]
            counts["updated"] += result["exits"] - result["new_exits"]
            counts["notes"] += result["notes"]
            done += size
            self._client([f"Mapper import: {phase} {done}/{total}"])
            return token == self._unload_token

        try:
            self._client([f"Mapper import: {phase} 0/{total}"])
            for chunk in _chunks(data.areas, lambda _: 1):
                if not await write({"areas": chunk}, len(chunk)):
                    return
            phase, done, total = "rooms", 0, len(data.rooms)
            self._client([f"Mapper import: {phase} 0/{total}"])
            for chunk in _chunks(data.rooms, lambda r: 2 if data.notes.get(r["uid"]) else 1):
                notes = {r["uid"]: data.notes[r["uid"]] for r in chunk if data.notes.get(r["uid"])}
                if not await write({"rooms": chunk, "notes": notes}, len(chunk)):
                    return
            phase, done = "exits", 0
            exits = [
                {"fromuid": f, "dir": d, "touid": touid, "cost": 1, "requirement": req}
                for f, items in data.exits.items()
                for d, touid, req in items
            ]
            total = len(exits)
            self._client([f"Mapper import: {phase} 0/{total}"])
            for chunk in _chunks(exits, lambda _: 1):
                if not await write({"exits": chunk}, len(chunk)):
                    return
        except (sqlite3.Error, _BatchRefusedError) as exc:
            log_to(self.plugin_id, logging.ERROR, "import failed in %s", phase, exc_info=True)
            reason = (
                "the mapper refused a batch" if isinstance(exc, _BatchRefusedError) else str(exc)
            )
            self._client([f"Mapper import stopped in {phase} at {done}/{total}: {reason}"])
            return
        self._client(
            [
                f"Mapper import done: {counts['areas']} areas, {counts['rooms']} rooms "
                f"(flags added to {counts['flagged']} stored), {counts['exits']} exits "
                f"({counts['updated']} updated), {counts['notes']} notes; "
                f"skipped {data.skipped_rooms} rooms and {data.skipped_exits} exits"
            ]
        )

    # searches

    def _search_area(self, where: str) -> tuple[str, str | None]:
        """Return the area id a search names (`here` is the current room's area) and, when it
        cannot be told, a failure line."""
        if where != "here":
            return where, None
        current = self._mapper_api("room.current.get")()
        room = self._mapper_api("room.get")(current) if current else None
        area = room.get("area") if room else None
        if not area:
            return where, "Mapper: the current room is not known"
        return str(area), None

    def _search_rows(self, kind: str, where: str) -> list[tuple[str, str, str, str]] | None:
        """Return the (uid, name, area, found) rows of a search in an area id, in room uid
        order; None when the area has no mapped rooms."""
        rooms = sorted(
            self._mapper_api("room.list")(area=where),
            key=lambda r: (to_int(r["uid"]), str(r["uid"])),
        )
        if not rooms:
            return None
        rows: list[tuple[str, str, str, str]] = []
        for found in rooms:
            if kind == "notes":
                text = self._mapper_api("room.note.get")(found["uid"])
                match = self._escape(str(text)) if text else ""
            else:
                match = ", ".join(detail_matches(found.get("details"), SEARCHES[kind]))
            if match:
                rows.append(
                    (str(found["uid"]), self._escape(str(found["name"])), str(found["area"]), match)
                )
        return rows

    def _go_links(self) -> GoLinks | None:
        """Return the link helpers of the Go column, or None when the core mapper is not loaded."""
        if not self.api("libs.plugins.loader:plugin.is.loaded")(MAPPER):
            return None
        return GoLinks(OutputLink, link_line)

    def _text_table(
        self,
        title: str,
        columns: list[dict[str, str]],
        rows: Iterable[Sequence[str]],
        room_column: int | None = None,
    ) -> list[str]:
        """Return a table of text lines formatted by the core ``table.format``.

        With ``room_column``, the index of the cell holding a room number, and the core mapper
        loaded, the table gets a trailing Go column with walk and goto links to that room.
        """
        row_list = list(rows)
        data = table_data(columns, row_list)

        def table(name: str, items: list[dict[str, str]], cols: list[dict[str, str]]) -> list[str]:
            return list(self.api("plugins.core.utils:table.format")(name, items, cols))

        if room_column is None:
            return table(title, data, columns)
        rooms = [row[room_column] for row in row_list]
        return go_table(table, title, data, columns, rooms, self._go_links())

    def _search(self, kind: str) -> CommandResult:
        """List the rooms of an area that match a search, in room uid order."""
        where, failure = self._search_area(str(self._args().get("area") or "here").strip().lower())
        if failure:
            return CommandResult(False, [failure])
        rows = self._search_rows(kind, where)
        if rows is None:
            return CommandResult(False, [f"Mapper: area {where} has no mapped rooms"])
        if not rows:
            return CommandResult(True, [f"No {kind} found in {where}"])
        title = f"Mapper {kind} in {where}: {len(rows)} rooms"
        return CommandResult(True, self._text_table(title, PLACE_TEXT_COLUMNS, rows, 0))

    @AddCommand()
    @AddParser(description="list the shops and banks of an area")
    @AddArgument("area", help="here or an area id", nargs="?", default="here")
    def _command_shops(self) -> CommandResult:
        """List the shops and banks of the current area or a named one."""
        return self._search("shops")

    @AddCommand()
    @AddParser(description="list the trainers of an area")
    @AddArgument("area", help="here or an area id", nargs="?", default="here")
    def _command_train(self) -> CommandResult:
        """List the trainers of the current area or a named one."""
        return self._search("train")

    @AddCommand()
    @AddParser(description="list the questors of an area")
    @AddArgument("area", help="here or an area id", nargs="?", default="here")
    def _command_quest(self) -> CommandResult:
        """List the questors of the current area or a named one."""
        return self._search("quest")

    @AddCommand()
    @AddParser(description="list the rooms with a note in an area")
    @AddArgument("area", help="here or an area id", nargs="?", default="here")
    def _command_notes(self) -> CommandResult:
        """List the rooms with a note in the current area or a named one."""
        return self._search("notes")

    # custom exits

    def _known_room(self, uid: str | None) -> dict[str, Any] | None:
        """Return the stored room, or None for no uid or an unknown room."""
        if not uid:
            return None
        room: dict[str, Any] | None = self._mapper_api("room.get")(uid)
        return room

    def _cexits_of(self, uid: str) -> list[dict[str, Any]]:
        """Return the custom exits of a room."""
        return [e for e in self._mapper_api("exit.list")(uid) if is_cexit(e)]

    def _direction_cexits_of(self, uid: str) -> list[dict[str, Any]]:
        """Return the custom exits of a room that are named after a direction."""
        return [e for e in self._cexits_of(uid) if direction_letter(e["dir"]) is not None]

    def _finish_cexit(self, uid: str) -> None:
        """Store the custom exit being recorded when the new room arrives."""
        pending = self._pending_cexit
        if pending is None or uid == pending[0]:
            return
        fromuid, command, requirement, _ = pending
        self._pending_cexit = None
        self._cexit_token += 1
        self._travel_update()
        self._mapper_api("exit.add")(fromuid, command, uid, 1, requirement)
        self._forget_learned(fromuid, command)
        self._client([f"Mapper: custom exit {fromuid} ({command}) -> {uid}"])

    def _forget_learned(self, fromuid: str, command: str) -> None:
        """Drop the record that the learner added this exit: it is now made or removed by hand."""
        if self.cexit_learned.pop(learned_key(str(fromuid), command), None) is not None:
            self.cexit_learned.sync()

    # learning custom exits from typed commands

    def _learning(self) -> bool:
        """Return True when a typed command may be watched: on, and nothing else is moving."""
        return (
            bool(self._setting(SETTING_CEXIT_LEARN))
            and not self._walking()
            and self._speedwalk is None
            and self._grid is None
            and self._pending_cexit is None
            and self._held_walk is None
        )

    def _learn_window(self) -> float:
        """Return the seconds a room change may follow a typed command."""
        return float(int(str(self._setting(SETTING_CEXIT_LEARN_WINDOW))))

    def _learn_reset(self) -> None:
        """Forget the watch and what the last sighting was."""
        self._learner.clear()
        self._last_sighting = None
        self._portal_skip = None
        self._last_removed = None

    @RegisterToEvent(event_name=EVENT_TO_MUD_READ)
    def _eventcb_mud_sent(self) -> None:
        """A line goes to the MUD: watch a learnable client command, clear on any other line."""
        line = self._record().get("line")
        if line is None or not getattr(line, "is_io", False):
            return
        text = line.line
        if not isinstance(text, str):
            return
        if not getattr(line, "fromclient", False) or getattr(line, "mask_log", False):
            self._learner.clear()
            return
        command = normalize_command(text)
        if (
            not self._learning()
            or self._current is None
            or not is_learnable(
                command,
                self._word_setting(SETTING_CEXIT_LEARN_IGNORE),
                self._word_setting(SETTING_CEXIT_LEARN_KEEP),
            )
        ):
            self._learner.clear()
            return
        self._learner.sent(command, self._current, self._now())

    def _word_setting(self, name: str) -> list[str]:
        """Return a word list setting, empty when the stored value is not one."""
        try:
            return word_list(self._setting(name))
        except ValueError:
            return []

    def _learn_arrived(self, uid: str) -> None:
        """A new room is current: pair it with the command being watched."""
        now = self._now()
        skip, self._portal_skip = self._portal_skip, None
        if skip is not None and skip[1] == uid and now - skip[2] <= self._learn_window():
            self._learner.clear()
            return
        if not self._learning():
            self._learner.clear()
            return
        sighting = self._learner.arrived(uid, now, self._learn_window())
        if sighting is None:
            return
        found = next(
            (
                e
                for e in self._mapper_api("exit.list")(sighting.fromuid)
                if e["dir"] == sighting.command
            ),
            None,
        )
        self._last_removed = None
        result = SIGHT_KNOWN
        if found is not None:
            result = check_learned(self.cexit_learned, sighting, str(found["touid"]))
            self.cexit_learned.sync()
        else:
            self._forget_learned(sighting.fromuid, sighting.command)
        if result == SIGHT_MISMATCH and found is not None:
            self._unlearn(sighting, found)
        else:
            result = record_sighting(
                self.cexit_pending, sighting, found is not None, self.cexit_unreliable
            )
        self.cexit_pending.sync()
        self._last_sighting = (sighting, result, now)
        log_to(
            self.plugin_id,
            logging.DEBUG,
            "learn %s (%s) %s -> %s",
            sighting.fromuid,
            sighting.command,
            result,
            sighting.touid,
        )
        if result == SIGHT_CONFIRMED:
            self._mapper_api("exit.add")(
                sighting.fromuid, sighting.command, sighting.touid, 1, None
            )
            remember_learned(self.cexit_learned, sighting)
            self.cexit_learned.sync()
            self._client(
                [
                    f"Mapper: learned custom exit {sighting.fromuid} "
                    f"({self._escape(sighting.command)}) -> {sighting.touid}"
                ]
            )

    def _unlearn(self, sighting: Sighting, found: dict[str, Any]) -> None:
        """Remove a learned exit that a typed command left by landing somewhere else."""
        self._last_removed = dict(found)
        self._mapper_api("exit.remove")(sighting.fromuid, sighting.command)
        self.cexit_learned.pop(sighting.key, None)
        self.cexit_learned.sync()
        self.cexit_pending.pop(sighting.key, None)
        self.cexit_unreliable[sighting.key] = {
            "fromuid": sighting.fromuid,
            "command": sighting.command,
            "touid": str(found["touid"]),
            "landed": sighting.touid,
        }
        self.cexit_unreliable.sync()
        self._client(
            [
                f"Mapper: removed learned custom exit {sighting.fromuid} "
                f"({self._escape(sighting.command)}) -> {found['touid']}: it landed in "
                f"{sighting.touid} and will not be learned again"
            ]
        )

    def _learn_portal_used(self, record: dict[str, Any]) -> None:
        """A portal item was used: its room change is no custom exit.

        When the room change came first, undo what it made; when it comes later, skip it.
        """
        fromuid, touid = record.get("fromuid"), record.get("touid")
        if not isinstance(fromuid, str | int) or not isinstance(touid, str | int):
            return
        fromuid, touid = str(fromuid), str(touid)
        now = self._now()
        last, self._last_sighting = self._last_sighting, None
        if last is not None and now - last[2] <= self._learn_window():
            sighting, result, _ = last
            if sighting.fromuid == fromuid and sighting.touid == touid:
                self._learn_undo(sighting, result)
                return
        self._learner.clear()
        self._portal_skip = (fromuid, touid, now)

    def _learn_undo(self, sighting: Sighting, result: str) -> None:
        """Take back a sighting that a portal use made."""
        if result == SIGHT_PENDING:
            self.cexit_pending.pop(sighting.key, None)
            self.cexit_pending.sync()
        elif result == SIGHT_CONFIRMED:
            self._mapper_api("exit.remove")(sighting.fromuid, sighting.command)
            self._forget_learned(sighting.fromuid, sighting.command)
        elif result == SIGHT_MISMATCH:
            removed, self._last_removed = self._last_removed, None
            if removed is None:
                return
            restored = str(removed["touid"])
            self._mapper_api("exit.add")(
                sighting.fromuid,
                sighting.command,
                restored,
                removed.get("cost", 1),
                removed.get("requirement"),
            )
            remember_learned(
                self.cexit_learned, Sighting(sighting.fromuid, sighting.command, restored)
            )
            self.cexit_learned.sync()
            self.cexit_unreliable.pop(sighting.key, None)
            self.cexit_unreliable.sync()
        elif result in (SIGHT_KNOWN, SIGHT_UNRELIABLE):
            return
        log_to(
            self.plugin_id,
            logging.DEBUG,
            "learn undo %s (%s) -> %s: a portal was used",
            sighting.fromuid,
            sighting.command,
            sighting.touid,
        )

    @AddCommand()
    @AddParser(description="list the typed commands that moved the character once, or clear them")
    @AddArgument("-c", "--clear", help="forget them all", action="store_true")
    @AddArgument(
        "-u",
        "--unreliable",
        help="the learned exits removed for landing elsewhere; with -c let them be learned again",
        action="store_true",
    )
    def _command_cexitpending(self) -> CommandResult:
        """List the commands seen once as custom exit candidates; with -c forget them."""
        if self._args().get("unreliable"):
            return self._cexit_unreliable_result(bool(self._args().get("clear")))
        if self._args().get("clear"):
            count = len(self.cexit_pending)
            self.cexit_pending.clear()
            self.cexit_pending.sync()
            return CommandResult(True, [f"Mapper: cleared {count} pending custom exits"])
        rows = [
            (uid, self._escape(command), to)
            for uid, command, to in pending_rows(self.cexit_pending)
        ]
        if not rows:
            return CommandResult(True, ["No pending custom exits"])
        title = f"Mapper pending custom exits: {len(rows)}"
        return CommandResult(True, self._text_table(title, CEXIT_PENDING_TEXT_COLUMNS, rows, 0))

    def _cexit_unreliable_result(self, clear: bool) -> CommandResult:
        """List the commands given up on, or with ``clear`` let them be learned again."""
        if clear:
            count = len(self.cexit_unreliable)
            self.cexit_unreliable.clear()
            self.cexit_unreliable.sync()
            return CommandResult(True, [f"Mapper: cleared {count} unreliable custom exits"])
        rows = [
            (uid, self._escape(command), to, landed)
            for uid, command, to, landed in unreliable_rows(self.cexit_unreliable)
        ]
        if not rows:
            return CommandResult(True, ["No unreliable custom exits"])
        title = f"Mapper unreliable custom exits: {len(rows)}"
        return CommandResult(True, self._text_table(title, CEXIT_UNRELIABLE_TEXT_COLUMNS, rows, 0))

    async def _cexit_timeout(self, token: int, seconds: float) -> None:
        """Stop recording a custom exit when no new room arrives in time."""
        await asyncio.sleep(seconds)
        pending = self._pending_cexit
        if token != self._cexit_token or pending is None:
            return
        self._pending_cexit = None
        self._travel_update()
        self._client([f"Mapper: no new room after {pending[1]}; the custom exit was not stored"])

    @AddCommand()
    @AddParser(description="record or add a custom exit from the current room")
    @AddArgument("command", help="the command; use ; and wait(N) between parts", nargs="+")
    @AddArgument("-l", "--level", help="the level needed", type=int, default=0)
    @AddArgument(
        "-T",
        "--timeout",
        help="seconds to wait for the new room, default the cexittimeout setting",
        type=int,
        default=0,
    )
    @AddArgument("-t", "--touid", help="add the exit to this room without walking", default=None)
    @AddArgument("-f", "--fromuid", help="the room the exit leaves from", default=None)
    def _command_cexit(self) -> CommandResult:
        """Walk a custom exit and store it when a new room arrives, or add it with -t."""
        args = self._args()
        text = " ".join(str(word) for word in args.get("command") or []).strip()
        parts = parse_command(text)
        if parts is None:
            return CommandResult(
                False, ["Mapper: the command is empty or a wait(N) is not 0 < N <= 40"]
            )
        if direction_letter(text) is not None:
            return CommandResult(
                False,
                [
                    f"Mapper: {text} is a direction; the map already has the plain exit, "
                    "so a custom exit named after it is not stored"
                ],
            )
        requirement = requirement_from_level(args.get("level"))
        touid = args.get("touid")
        if touid:
            fromuid = str(args.get("fromuid") or self._mapper_api("room.current.get")() or "")
            if self._known_room(fromuid) is None or self._known_room(str(touid)) is None:
                return CommandResult(False, ["Mapper: both rooms must be known"])
            if fromuid == str(touid):
                return CommandResult(False, ["Mapper: the exit must lead to another room"])
            self._mapper_api("exit.add")(fromuid, text, str(touid), 1, requirement)
            self._forget_learned(fromuid, text)
            return CommandResult(True, [f"Mapper: custom exit {fromuid} ({text}) -> {touid}"])
        current = self._mapper_api("room.current.get")()
        if self._known_room(current) is None:
            return CommandResult(False, ["Mapper: the current room is not known"])
        timeout = to_int(args.get("timeout")) or int(str(self._setting(SETTING_CEXIT_TIMEOUT)))
        if not CEXIT_MIN_TIMEOUT <= timeout <= CEXIT_MAX_TIMEOUT:
            return CommandResult(
                False,
                [f"Mapper: the timeout must be {CEXIT_MIN_TIMEOUT} to {CEXIT_MAX_TIMEOUT} seconds"],
            )
        wait = timeout + total_wait(parts)
        begin = partial(self._cexit_begin, text, requirement, command_chunks(parts), wait)

        def go() -> None:
            self._client(list(begin().message))

        dropped = partial(
            self._client, [f"Mapper: custom exit ({text}) is not recorded, a new run began"]
        )
        waiting = self._stop_before("cexit", go, dropped)
        self._end_walk()
        if waiting:
            self._travel_update()
            return CommandResult(
                True,
                [f"Mapper: waiting for the run to stop before recording custom exit ({text})"],
            )
        return begin()

    def _cexit_begin(
        self,
        text: str,
        requirement: dict[str, Any] | None,
        chunks: list[tuple[float, list[str]]],
        wait: float,
    ) -> CommandResult:
        """Send a custom exit from the current room and wait for the new one."""
        current = self._mapper_api("room.current.get")()
        if self._known_room(current) is None:
            return CommandResult(False, ["Mapper: the current room is not known"])
        self._cexit_token += 1
        self._send_token += 1
        self._goto_sent()  # the bump dropped what still waited of a goto
        self._pending_cexit = (str(current), text, requirement, self._cexit_token)
        self._travel_update()
        if chunks[0][1]:
            self._mud(chunks[0][1])
        self._send_rest(chunks[1:], self._send_token)
        self.api("libs.asynch:task.add")(
            self._cexit_timeout(self._cexit_token, wait),
            f"{self.plugin_id}:cexit",
        )
        return CommandResult(True, [f"Mapper: recording custom exit ({text}) from {current}"])

    def _exit_rows(
        self, rooms: list[dict[str, Any]], exits_of: Callable[[str], list[dict[str, Any]]]
    ) -> list[tuple[str, ...]]:
        """Return the (uid, name, area, command, to, level) rows of the exits that `exits_of`
        picks in each room, rooms in numeric uid order."""
        rows: list[tuple[str, ...]] = []
        for found in sorted(rooms, key=lambda r: (to_int(r["uid"]), str(r["uid"]))):
            for item in exits_of(found["uid"]):
                rows.append(
                    (
                        str(found["uid"]),
                        self._escape(str(found["name"])),
                        str(found["area"]),
                        self._escape(str(item["dir"])),
                        str(item["touid"]),
                        str(requirement_level(item["requirement"])),
                    )
                )
        return rows

    def _cexit_rows(self, rooms: list[dict[str, Any]]) -> list[tuple[str, ...]]:
        """Return the custom exit rows of rooms."""
        return self._exit_rows(rooms, self._cexits_of)

    def _lock_rows(self, rooms: list[dict[str, Any]]) -> list[tuple[str, ...]]:
        """Return the rows of the exits of rooms that need a level above 0."""

        def locked(uid: str) -> list[dict[str, Any]]:
            return [
                e
                for e in self._mapper_api("exit.list")(uid)
                if requirement_level(e["requirement"]) > 0
            ]

        return self._exit_rows(rooms, locked)

    @AddCommand()
    @AddParser(description="list the custom exits of an area or the current room")
    @AddArgument("where", help="here, thisroom or an area id", nargs="?", default="here")
    def _command_cexits(self) -> CommandResult:
        """List the custom exits of the current area, the current room or a named area."""
        where = str(self._args().get("where") or "here").strip().lower()
        current = self._mapper_api("room.current.get")()
        room = self._known_room(current)
        if where in ("here", "thisroom"):
            if room is None:
                return CommandResult(False, ["Mapper: the current room is not known"])
            rooms = (
                [room]
                if where == "thisroom"
                else self._mapper_api("room.list")(area=room.get("area"))
            )
        else:
            rooms = self._mapper_api("room.list")(area=where)
        rows = self._cexit_rows(rooms)
        if not rows:
            return CommandResult(True, [f"No custom exits found in {where}"])
        title = f"Mapper custom exits in {where}: {len(rows)}"
        return CommandResult(True, self._text_table(title, CEXIT_TEXT_COLUMNS, rows, 0))

    @AddCommand()
    @AddParser(description="delete a custom exit, or all of them, of the current room")
    @AddArgument("command", help="the exit to delete; none deletes every custom exit", nargs="*")
    def _command_cexitdel(self) -> CommandResult:
        """Delete one custom exit of the current room, or all of them."""
        current = self._mapper_api("room.current.get")()
        if self._known_room(current) is None:
            return CommandResult(False, ["Mapper: the current room is not known"])
        text = " ".join(str(word) for word in self._args().get("command") or []).strip()
        found = self._cexits_of(str(current))
        if text:
            found = [e for e in found if e["dir"] == text]
        if not found:
            return CommandResult(False, ["Mapper: no matching custom exit in this room"])
        for item in found:
            self._mapper_api("exit.remove")(str(current), item["dir"])
            self._forget_learned(str(current), item["dir"])
        return CommandResult(True, [f"Mapper: deleted {len(found)} custom exits from {current}"])

    @AddCommand()
    @AddParser(description="delete the custom exits of an area, or of all areas")
    @AddArgument("where", help="here, an area id or all", nargs="?", default="here")
    @AddArgument("-c", "--confirm", help="delete them; without it only count", action="store_true")
    @AddArgument(
        "-d",
        "--directions",
        help="only the custom exits named after a direction, such as down; without -c list them",
        action="store_true",
    )
    def _command_cexitpurge(self) -> CommandResult:
        """Count, or with --confirm delete, the custom exits of an area or of every area."""
        args = self._args()
        where = str(args.get("where") or "here").strip().lower()
        if where == "here":
            room = self._known_room(self._mapper_api("room.current.get")())
            if room is None or not room.get("area"):
                return CommandResult(False, ["Mapper: the current room is not known"])
            where = str(room["area"])
        rooms = (
            self._mapper_api("room.list")()
            if where == "all"
            else self._mapper_api("room.list")(area=where)
        )
        only_directions = bool(args.get("directions"))
        of = self._direction_cexits_of if only_directions else self._cexits_of
        targets = [(r["uid"], e["dir"]) for r in rooms for e in of(r["uid"])]
        if not targets:
            return CommandResult(True, [f"No custom exits found in {where}"])
        if only_directions and not args.get("confirm"):
            rows = self._exit_rows(rooms, self._direction_cexits_of)
            title = f"Mapper direction custom exits in {where}: {len(rows)}"
            lines = self._text_table(title, CEXIT_TEXT_COLUMNS, rows, 0)
            lines.append(
                f"Mapper: {len(targets)} direction custom exits in {where}; add -c to delete"
            )
            return CommandResult(True, lines)
        if not args.get("confirm"):
            return CommandResult(
                True, [f"Mapper: {len(targets)} custom exits in {where}; add --confirm to delete"]
            )
        self.api("libs.asynch:task.add")(
            self._purge_exits(targets, where, self._unload_token), f"{self.plugin_id}:purge"
        )
        return CommandResult(True, [f"Mapper: deleting {len(targets)} custom exits in {where}"])

    async def _purge_exits(self, targets: list[tuple[str, str]], where: str, token: int) -> None:
        """Remove exits in time slices so a large map does not stall the loop."""
        started = time.monotonic()
        for fromuid, direction in targets:
            self._mapper_api("exit.remove")(fromuid, direction)
            self._forget_learned(fromuid, direction)
            if time.monotonic() - started >= IMPORT_SLICE:
                await asyncio.sleep(0)
                started = time.monotonic()
            if token != self._unload_token:
                return
        self._client([f"Mapper: deleted {len(targets)} custom exits in {where}"])

    # exit locks

    @AddCommand()
    @AddParser(description="show or set the level needed to use an exit")
    @AddArgument("exit", help="the exit; none lists the room's exits", nargs="*")
    @AddArgument("-r", "--room", help="the room; the current room by default", default=None)
    @AddArgument("-l", "--level", help="the level to lock it at; 0 unlocks", type=int, default=None)
    def _command_lockexit(self) -> CommandResult:
        """List the exits of a room, or show or set the lock of one."""
        args = self._args()
        uid = str(args.get("room") or self._mapper_api("room.current.get")() or "")
        if self._known_room(uid) is None:
            return CommandResult(False, ["Mapper: the room is not known"])
        exits = self._mapper_api("exit.list")(uid)
        text = " ".join(str(word) for word in args.get("exit") or []).strip()
        if not text:
            rows = [
                (
                    self._escape(str(e["dir"])),
                    str(e["touid"]),
                    str(requirement_level(e["requirement"])),
                )
                for e in exits
            ]
            return CommandResult(
                True, self._text_table(f"Mapper exits of {uid}", EXIT_TEXT_COLUMNS, rows)
            )
        found = next((e for e in exits if e["dir"] == text), None)
        if found is None:
            return CommandResult(False, [f"Mapper: room {uid} has no exit {text}"])
        level = args.get("level")
        if level is None:
            shown = requirement_level(found["requirement"])
            return CommandResult(True, [f"Mapper: exit {text} of {uid} needs level {shown}"])
        self._set_exit_level(uid, found, level)
        return CommandResult(True, [f"Mapper: exit {text} of {uid} needs level {max(level, 0)}"])

    def _set_exit_level(self, uid: str, found: dict[str, Any], level: int) -> None:
        """Store an exit with its level lock set, keeping its cost, target and door marks."""
        direction = str(found["dir"])
        self._mapper_api("exit.add")(
            uid,
            direction,
            found["touid"],
            found["cost"],
            keep_door_flags(self._requirement_for(direction, level), found["requirement"]),
        )

    def _action_lockexit(self, uid: str, args: dict[str, Any]) -> tuple[bool, str]:
        """Set the level lock of an exit for the map window's room action."""
        if self._known_room(uid) is None:
            return False, f"room {uid} is not known"
        direction = str(args["exit"])
        found = next((e for e in self._mapper_api("exit.list")(uid) if e["dir"] == direction), None)
        if found is None:
            return False, f"room {uid} has no exit {direction}"
        level = int(args["level"])
        self._set_exit_level(uid, found, level)
        return True, f"exit {direction} of {uid} needs level {max(level, 0)}"

    def _action_lockexit_current(self, room: dict[str, Any]) -> dict[str, dict[str, int]]:
        """Return the level lock of each exit of a room."""
        uid = str(room.get("uid") or "")
        if not uid:
            return {}
        return {
            str(e["dir"]): {"level": requirement_level(e["requirement"])}
            for e in self._mapper_api("exit.list")(uid)
        }

    @AddCommand()
    @AddParser(description="list the doors known in a room")
    @AddArgument("-r", "--room", help="the room; the current room by default", default=None)
    def _command_doors(self) -> CommandResult:
        """List the exits of a room remembered as doors, and which of them are warded."""
        uid = str(self._args().get("room") or self._mapper_api("room.current.get")() or "")
        if self._known_room(uid) is None:
            return CommandResult(False, ["Mapper: the room is not known"])
        rows = []
        for found in sorted(self._mapper_api("exit.list")(uid), key=lambda e: str(e["dir"])):
            door, warded = door_flags(found["requirement"])
            if door:
                rows.append(
                    (
                        self._escape(str(found["dir"])),
                        str(found["touid"]),
                        "yes" if warded else "no",
                    )
                )
        if not rows:
            return CommandResult(True, [f"Mapper: No doors known in room {uid}"])
        return CommandResult(
            True, self._text_table(f"Mapper doors of {uid}", DOOR_TEXT_COLUMNS, rows)
        )

    # portals

    def _portals(self) -> list[dict[str, Any]]:
        """Return the portal and recall exits sorted by area, room number and command."""
        found = [
            *self._mapper_api("exit.list")(ANYWHERE[0]),
            *self._mapper_api("exit.list")(ANYWHERE[1]),
        ]
        rooms = {e["touid"]: self._known_room(e["touid"]) for e in found}
        return sorted(found, key=lambda e: portal_sort_key(e, rooms[e["touid"]]))

    def _portal_arg(self, ref: object) -> tuple[dict[str, Any] | None, CommandResult | None]:
        """Return the portal a reference names, or a failure result."""
        text = str(ref).strip()
        serial = serial_arg(text)
        portal = resolve_portal(self._portals(), portal_marker(serial) if serial else text)
        if portal is None:
            return None, CommandResult(False, [f"Mapper: no portal {ref}"])
        return dict(portal), None

    def _put_portal(self, kind: str, portal: dict[str, Any], **changes: object) -> None:
        """Store a portal under a kind with some fields changed, removing the old exit."""
        new = {**portal, **changes}
        self._mapper_api("exit.remove")(portal["fromuid"], portal["dir"])
        for other in ANYWHERE:
            if other != kind:
                self._mapper_api("exit.remove")(other, new["dir"])
        self._mapper_api("exit.add")(
            kind, new["dir"], new["touid"], new["cost"], new["requirement"]
        )

    @AddCommand()
    @AddParser(description="add a portal, or a recall, that leads to a room")
    @AddArgument(
        "command",
        help="the command that takes the portal; use eq's portal command for a portal item",
        nargs="+",
    )
    @AddArgument(
        "-l",
        "--level",
        help="the level needed",
        type=int,
        default=None,
    )
    @AddArgument("-t", "--touid", help="the room it leads to; the current room", default=None)
    @AddArgument("-r", "--recall", help="store it as a recall", action="store_true")
    def _command_portal(self) -> CommandResult:
        """Add a portal; recall, home and hom are stored as recalls. A serial is refused."""
        args = self._args()
        text = " ".join(str(word) for word in args.get("command") or []).strip()
        if serial_arg(text) is not None:
            return CommandResult(
                False,
                [
                    "Mapper: a portal item is learned when it is used; "
                    "use #bp.aardwolf.eq.portal <serial>"
                ],
            )
        if parse_command(text) is None:
            return CommandResult(
                False, ["Mapper: the command is empty or a wait(N) is not 0 < N <= 40"]
            )
        touid = str(args.get("touid") or self._mapper_api("room.current.get")() or "")
        if self._known_room(touid) is None:
            return CommandResult(False, ["Mapper: the room is not known"])
        kind = ANYWHERE[1] if args.get("recall") or is_recall_command(text) else ANYWHERE[0]
        self._put_portal(
            kind,
            {"fromuid": kind, "dir": text, "touid": touid, "cost": 1, "requirement": None},
            requirement=requirement_from_level(args.get("level")),
        )
        return CommandResult(True, [f"Mapper: {self._kind_name(kind)} {text} -> {touid}"])

    @staticmethod
    def _kind_name(kind: str) -> str:
        """Return the name of a portal kind."""
        return "recall" if kind == ANYWHERE[1] else "portal"

    @AddCommand()
    @AddParser(description="list the portals and recalls")
    @AddArgument("filter", help="part of an area id", nargs="?", default="")
    def _command_portals(self) -> CommandResult:
        """List the portals and recalls, numbered, in area order."""
        rows = self._portal_rows(str(self._args().get("filter") or ""))
        if not rows:
            return CommandResult(True, ["No portals found"])
        title = f"Mapper portals: {len(rows)}"
        return CommandResult(True, self._text_table(title, PORTAL_TEXT_COLUMNS, rows, 4))

    def _portal_rows(self, wanted: str) -> list[tuple[str, ...]]:
        """Return the (#, kind, area, name, to, command, level) rows of the portals whose room
        area contains `wanted`; the numbers count all portals."""
        wanted = wanted.strip().lower()
        rows: list[tuple[str, ...]] = []
        for number, portal in enumerate(self._portals(), start=1):
            room = self._known_room(portal["touid"])
            area = str(room.get("area") or "") if room else ""
            if wanted and wanted not in area.lower():
                continue
            rows.append(
                (
                    f"#{number}",
                    self._kind_name(portal["fromuid"]),
                    area,
                    self._escape(str(room.get("name") or "")) if room else "",
                    str(portal["touid"]),
                    self._portal_label(str(portal["dir"])),
                    str(requirement_level(portal["requirement"])),
                )
            )
        return rows

    def _portal_label(self, direction: str) -> str:
        """Return what the command column shows: the command, or the name of a portal item."""
        serial = portal_serial(direction)
        if serial is None:
            return self._escape(direction)
        item = self._eq_item(serial)
        if item is None:
            return f"item {serial} (not carried)"
        return f"{self._item_name(serial)} ({serial})"

    @AddCommand()
    @AddParser(description="change the command of a portal")
    @AddArgument("ref", help="the portal number as #N, or its command in quotes")
    @AddArgument("command", help="the new command", nargs="+")
    def _command_portalchange(self) -> CommandResult:
        """Give a portal a new command, keeping its room, level and kind."""
        args = self._args()
        portal, failure = self._portal_arg(args.get("ref"))
        if portal is None:
            return failure or CommandResult(False, ["Mapper: no such portal"])
        text = " ".join(str(word) for word in args.get("command") or []).strip()
        serial = serial_arg(text)
        if serial is None and parse_command(text) is None:
            return CommandResult(
                False, ["Mapper: the command is empty or a wait(N) is not 0 < N <= 40"]
            )
        new = portal_marker(serial) if serial is not None else text
        level = requirement_level(portal["requirement"])
        if serial is None:
            self._forget_portal(str(portal["dir"]))
        self._put_portal(
            portal["fromuid"], portal, dir=new, requirement=self._requirement_for(new, level)
        )
        return CommandResult(True, [f"Mapper: portal {portal['dir']} is now {new}"])

    @AddCommand()
    @AddParser(description="set the level needed for a portal")
    @AddArgument("ref", help="the portal number as #N, or its command in quotes")
    @AddArgument("level", help="the level; 0 for none", type=int)
    def _command_portallevel(self) -> CommandResult:
        """Set the level of a portal."""
        args = self._args()
        portal, failure = self._portal_arg(args.get("ref"))
        if portal is None:
            return failure or CommandResult(False, ["Mapper: no such portal"])
        level = to_int(args.get("level"))
        self._put_portal(
            portal["fromuid"],
            portal,
            requirement=self._requirement_for(str(portal["dir"]), level),
        )
        self._set_portal_level(str(portal["dir"]), level)
        return CommandResult(True, [f"Mapper: portal {portal['dir']} needs level {max(level, 0)}"])

    @AddCommand()
    @AddParser(description="switch a portal between a portal and a recall")
    @AddArgument("ref", help="the portal number as #N, or its command in quotes")
    def _command_portalrecall(self) -> CommandResult:
        """Make a portal a recall, or a recall a portal."""
        portal, failure = self._portal_arg(self._args().get("ref"))
        if portal is None:
            return failure or CommandResult(False, ["Mapper: no such portal"])
        if portal_serial(portal["dir"]) is not None:
            return CommandResult(False, ["Mapper: a portal item cannot be a recall"])
        kind = ANYWHERE[0] if portal["fromuid"] == ANYWHERE[1] else ANYWHERE[1]
        self._put_portal(kind, portal, fromuid=kind)
        return CommandResult(True, [f"Mapper: {portal['dir']} is now a {self._kind_name(kind)}"])

    @AddCommand()
    @AddParser(description="delete a portal")
    @AddArgument("ref", help="the portal number as #N, or its command in quotes")
    def _command_portaldel(self) -> CommandResult:
        """Delete a portal or a recall."""
        portal, failure = self._portal_arg(self._args().get("ref"))
        if portal is None:
            return failure or CommandResult(False, ["Mapper: no such portal"])
        self._mapper_api("exit.remove")(portal["fromuid"], portal["dir"])
        self._forget_portal(str(portal["dir"]))
        return CommandResult(True, [f"Mapper: deleted portal {portal['dir']}"])

    @AddCommand()
    @AddParser(description="delete every portal and recall")
    @AddArgument("-c", "--confirm", help="delete them; without it only count", action="store_true")
    def _command_portalpurge(self) -> CommandResult:
        """Delete every portal and recall, and the item destinations learned; room exits stay."""
        portals = self._portals()
        confirmed = bool(self._args().get("confirm"))
        if not portals and not (confirmed and self._portal_names()):
            return CommandResult(True, ["No portals found"])
        if not confirmed:
            return CommandResult(
                True, [f"Mapper: {len(portals)} portals; add --confirm to delete them"]
            )
        for portal in portals:
            self._mapper_api("exit.remove")(portal["fromuid"], portal["dir"])
        self._save_portal_names({})
        return CommandResult(True, [f"Mapper: deleted {len(portals)} portals"])

    # web pages

    def _add_routes(self) -> None:
        """Add the three table pages to the web server; nothing when the web plugin is absent."""
        if not self.api("libs.api:api.exists")(WEB_ROUTE_ADD):
            return
        routes: tuple[
            tuple[str, Callable[[WebRequest], dict[str, Any]], str, list[dict[str, str]]], ...
        ] = (
            ("portals", self._web_portals, "Mapper portals", PORTAL_COLUMNS),
            ("cexits", self._web_cexits, "Mapper custom exits", CEXIT_COLUMNS),
            (
                "places",
                self._web_places,
                "Mapper shops, trainers, questors and notes",
                PLACE_COLUMNS,
            ),
        )
        for subpath, handler, title, columns in routes:
            path = self.api(WEB_ROUTE_ADD)(self.plugin_id, subpath, handler, title, columns)
            if path is None:
                log_to(
                    self.plugin_id, logging.WARNING, "the web server refused the %s page", subpath
                )

    @staticmethod
    def _error(status: int, message: str) -> dict[str, Any]:
        """Return the error response of a page."""
        return {"kind": "error", "status": status, "message": message}

    def _table(
        self,
        request: WebRequest,
        title: str,
        rows: list[list[Any]],
        columns: list[dict[str, str]],
    ) -> dict[str, Any]:
        """Return the table response: the page of rows the request asks for."""
        query = request.table
        if query is None:
            return self._error(400, "this page needs a table request")
        page, total = table_view(
            rows,
            columns,
            sort=query.sort,
            descending=query.descending,
            filters=query.filters,
            offset=query.offset,
            count=query.count,
        )
        return {"kind": "table", "title": title, "rows": page, "total": total}

    def _area_cell(self, area: str) -> str | dict[str, str]:
        """Return the cell of an area id: a link to its page, or empty text."""
        return area_link(area, self._escape(area)) if area else ""

    def _web_portals(self, request: WebRequest) -> dict[str, Any]:
        """Serve the portals and recalls, the rows of the portals command."""
        rows: list[list[Any]] = []
        for number, kind, area, name, touid, command, level in self._portal_rows(""):
            rows.append(
                [
                    to_int(number.removeprefix("#")),
                    kind,
                    self._area_cell(area),
                    room_link(touid, name) if area else name,
                    touid,
                    command,
                    to_int(level),
                ]
            )
        return self._table(request, "Mapper portals", rows, PORTAL_COLUMNS)

    def _area_rooms(
        self, request: WebRequest
    ) -> tuple[str, list[dict[str, Any]], dict[str, Any] | None]:
        """Return the area the `area` query names with its rooms, or an error response."""
        area = area_arg(request.query.get("area", ""))
        if area is None:
            return "", [], self._error(400, "the area is too long")
        where, failure = self._search_area(area)
        if failure:
            return where, [], self._error(404, failure)
        rooms: list[dict[str, Any]] = self._mapper_api("room.list")(area=where)
        if not rooms:
            return where, [], self._error(404, f"area {where} has no mapped rooms")
        return where, rooms, None

    def _web_cexits(self, request: WebRequest) -> dict[str, Any]:
        """Serve the custom exits of one area, or its locked exits with `show=locks`."""
        show = request.query.get("show", "").strip().lower()
        if show not in ("", "cexits", "locks"):
            return self._error(400, "show is cexits or locks")
        where, rooms, failure = self._area_rooms(request)
        if failure:
            return failure
        found = self._lock_rows(rooms) if show == "locks" else self._cexit_rows(rooms)
        rows: list[list[Any]] = [
            [
                uid,
                room_link(uid, name),
                self._area_cell(area),
                command,
                touid,
                to_int(level),
            ]
            for uid, name, area, command, touid, level in found
        ]
        label = "Locked exits" if show == "locks" else "Custom exits"
        return self._table(request, f"{label} in {where}", rows, CEXIT_COLUMNS)

    def _web_places(self, request: WebRequest) -> dict[str, Any]:
        """Serve the shops, trainers, questors or noted rooms of one area."""
        kind = request.query.get("kind", "").strip().lower() or PLACE_KINDS[0]
        if kind not in PLACE_KINDS:
            return self._error(400, f"kind is one of {', '.join(PLACE_KINDS)}")
        where, _, failure = self._area_rooms(request)
        if failure:
            return failure
        found = self._search_rows(kind, where) or []
        rows: list[list[Any]] = [
            [uid, room_link(uid, name), self._area_cell(area), match]
            for uid, name, area, match in found
        ]
        return self._table(request, f"Mapper {kind} in {where}", rows, PLACE_COLUMNS)
