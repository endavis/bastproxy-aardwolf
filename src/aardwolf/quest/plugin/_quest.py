"""Aardwolf quest plugin: turn the GMCP quest messages into events."""

import copy
import logging
import time
from typing import Any

from bastproxy.libs.api import AddAPI
from bastproxy.libs.logger import log_to
from bastproxy.libs.persistentdict import PersistentDict
from bastproxy.libs.webview import ViewBuilder
from bastproxy.plugins._baseplugin import BasePlugin, RegisterPluginHook
from bastproxy.plugins.core.events import RegisterToEvent

from aardwolf._libs import aardu
from aardwolf._libs.eventu import own_event, own_events
from aardwolf._libs.stateu import own_values, value_changes

from ..libs import (
    ACTION_EVENTS,
    DEFAULT_AVAILABLE_COLOUR,
    EVENT_GMCP_QUEST,
    EVENT_ROOM_ARRIVED,
    EVENTS,
    MAPPER_APIS,
    MAPPER_AREA_GET,
    MAPPER_AREA_LIST,
    MAPPER_ROOM_CURRENT_GET,
    MAPPER_ROOM_GET,
    MAPPER_ROOM_LIST,
    STATE_NONE,
    STATE_VALUE_REMOVE,
    STATE_VALUE_SET,
    SUFFIX_VIEW_CHANGED,
    between_state,
    build_between_view,
    build_current_view,
    event_state,
    quest_between,
    quest_current,
    quest_state_name,
    quest_status,
    quest_target,
    quest_values,
    same_name,
    single_match,
    start_state,
    status_state,
    warning_state,
)


class QuestPlugin(BasePlugin):
    """Keep the current quest and raise an event for each GMCP quest action."""

    @RegisterPluginHook("__init__")
    def _phook_init_plugin(self) -> None:
        """Load the saved quest state."""
        self.quest = PersistentDict(
            self.plugin_id, self.plugin_info.data_directory / "quest.txt", "c"
        )
        # the values last published, by full name, and the room uid of the quest target
        self._published: dict[str, Any] = {}
        self._target: str | None = None

    @RegisterPluginHook("after_load")
    def _phook_initialize(self) -> None:
        """Add the events."""
        add_event = self.api("plugins.core.events:event.add")
        for event_name, info in own_events(self.plugin_id, EVENTS).items():
            add_event(
                event_name,
                self.plugin_id,
                description=info["description"],
                arg_descriptions=info["arg_descriptions"],
            )
        self._update_values(resolve=True)

    @AddAPI(
        "view.get",
        description="return the quest view, or None when nothing is known about the quest",
    )
    def _api_view_get(
        self, available_colour: str = DEFAULT_AVAILABLE_COLOUR
    ) -> dict[str, Any] | None:
        """The quest view, the wait or available view between quests, else None.

        ``available_colour`` is the colour code of the "You can quest again!" line.
        """
        now = self._now()
        builder = ViewBuilder(self.api("plugins.core.colors:colorcode.to.spans"))
        current = quest_current(self.quest, now)
        if current["active"]:
            return build_current_view(builder, current)
        between = quest_between(self.quest, now)
        if between is not None:
            return build_between_view(builder, between, available_colour)
        return None

    @AddAPI(
        "status.get",
        description="return the quest status (none, available, waiting, active, killed) "
        "and nextquest",
    )
    def _api_status_get(self) -> dict[str, Any]:
        """Return ``status`` and ``nextquest`` (epoch seconds, or None)."""
        return quest_status(self.quest, self._now())

    def _view_changed(self) -> None:
        """Raise the event that tells a window the quest view changed."""
        self.api("plugins.core.events:event.raise")(own_event(self.plugin_id, SUFFIX_VIEW_CHANGED))

    @staticmethod
    def _now() -> float:
        """Return the current time."""
        return time.time()

    def _level(self) -> int:
        """Return the total level of the character."""
        return aardu.actual_level_from_gmcp(self.api("libs.net.protocols:gmcp.value.get"))

    @RegisterToEvent(event_name=EVENT_GMCP_QUEST)
    def _eventcb_quest(self) -> None:
        """Handle a GMCP quest message: update the state and raise the event."""
        record = self.api("plugins.core.events:event.current.record.get")()
        data = record["data"]
        log_to(self.plugin_id, logging.DEBUG, "quest: %s", data)
        if not isinstance(data, dict):
            return
        action = data.get("action")
        suffix = ACTION_EVENTS.get(action) if isinstance(action, str) else None
        if suffix is None:
            return
        payload: dict[str, Any]
        if action == "start":
            self.quest.clear()
            self.quest.update(start_state(data, self._now(), self._level()))
            payload = event_state(self.quest)
        elif action == "killed":
            self.quest["killedtime"] = self._now()
            payload = event_state(self.quest)
        elif action == "comp":
            self.quest["finishtime"] = self._now()
            self.quest.update(data)
            payload = event_state(self.quest)
        elif action in ("fail", "timeout"):
            self.quest["finishtime"] = self._now()
            self.quest["failed"] = 1
            payload = event_state(self.quest)
        elif action == "status":
            new = status_state(self.quest, data, self._now(), self._level())
            if new is not None:
                self.quest.clear()
                self.quest.update(new)
            payload = copy.deepcopy(data)
        elif action == "warning":
            new = warning_state(self.quest, data, self._now())
            if new is not None:
                self.quest.clear()
                self.quest.update(new)
            payload = copy.deepcopy(data)
        else:
            payload = {}
        between = between_state(self.quest, data, self._now())
        if between is not None:
            self.quest.clear()
            self.quest.update(between)
        self.api("plugins.core.events:event.raise")(
            own_event(self.plugin_id, suffix), event_args=payload
        )
        self.quest.sync()
        self._view_changed()
        self._update_values(resolve=True)

    @RegisterToEvent(event_name=EVENT_ROOM_ARRIVED)
    def _eventcb_room_arrived(self) -> None:
        """The character arrived in a room: look for the target while it is unresolved."""
        current = quest_current(self.quest, self._now())
        self._update_values(resolve=bool(current["active"]) and self._target is None)

    @AddAPI("target.get", description="return the quest target: state, mob, area, room, room_uid")
    def _api_target_get(self) -> dict[str, Any]:
        """Return the quest target, or an empty dict when there is no active or finished quest.

        ``room_uid`` is the uid of the target room, or None when it is not known.
        """
        current = quest_current(self.quest, self._now())
        return quest_target(current, self._target, self.api("plugins.core.colors:colorcode.strip"))

    def _mapper_ready(self) -> bool:
        """Whether every core mapper API the quest plugin reads exists."""
        exists = self.api("libs.api:api.exists")
        return all(exists(name) for name in MAPPER_APIS)

    def _resolve_target(self, current: dict[str, Any]) -> str | None:
        """Return the uid of the one room that matches the target's area and room name.

        None when there is no mapper, no target, or no room or several rooms match.
        """
        if quest_state_name(current) == STATE_NONE or not self._mapper_ready():
            return None
        strip = self.api("plugins.core.colors:colorcode.strip")
        area_name = strip(str(current.get("area") or ""))
        room_name = strip(str(current.get("room") or ""))
        if not area_name or not room_name:
            return None
        found: list[str] = []
        for area in self.api(MAPPER_AREA_LIST)():
            if not same_name(area.get("name"), area_name):
                continue
            for room in self.api(MAPPER_ROOM_LIST)(name=room_name, area=area.get("uid")):
                if same_name(room.get("name"), room_name):
                    found.append(str(room.get("uid")))
        match = single_match(found)
        return None if match is None else str(match)

    def _in_target_room(self, current: dict[str, Any]) -> bool:
        """Whether the character is in the room of the target; False when that is not known."""
        if quest_state_name(current) == STATE_NONE or not self._mapper_ready():
            return False
        uid = self.api(MAPPER_ROOM_CURRENT_GET)()
        if uid is None:
            return False
        if self._target is not None:
            return str(uid) == self._target
        room = self.api(MAPPER_ROOM_GET)(uid)
        if not room:
            return False
        strip = self.api("plugins.core.colors:colorcode.strip")
        area = self.api(MAPPER_AREA_GET)(room.get("area"))
        return same_name(room.get("name"), strip(str(current.get("room") or ""))) and same_name(
            (area or {}).get("name"), strip(str(current.get("area") or ""))
        )

    def _update_values(self, resolve: bool = False) -> None:
        """Publish the quest values that changed and remove the ones that dropped out.

        With ``resolve`` the target room is looked up again first.
        """
        current = quest_current(self.quest, self._now())
        if resolve:
            self._target = self._resolve_target(current)
        values = quest_values(current, self._target, self._in_target_room(current))
        self._publish(own_values(self.plugin_id, values))

    def _publish(self, wanted: dict[str, Any]) -> None:
        """Make the published values ``wanted``, calling ``set`` and ``remove`` only for changes.

        A value core refuses is not recorded, so the next call tries it again.
        """
        to_set, to_remove = value_changes(self._published, wanted)
        for name, value in to_set.items():
            if self.api(STATE_VALUE_SET)(name, value):
                self._published[name] = value
        for name in to_remove:
            self.api(STATE_VALUE_REMOVE)(name)
            self._published.pop(name, None)

    @RegisterPluginHook("save")
    def _phook_save(self) -> None:
        """Save the quest state."""
        self.quest.sync()
