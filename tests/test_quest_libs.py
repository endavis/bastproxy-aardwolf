"""Tests for the pure helpers of the quest plugin."""

import copy
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest

from aardwolf.quest.libs import (
    ACTION_EVENTS,
    CURRENT_HINTS,
    EVENTS,
    build_current_view,
    quest_current,
    start_state,
)

if TYPE_CHECKING:
    from bastproxy.libs.webview import ViewBuilder


def test_start_state_maps_the_message() -> None:
    """The message keys become the state keys."""
    data = {"action": "start", "targ": "a rat", "area": "Sewers", "room": "Dark Hall", "timer": 30}
    state = start_state(data, 12.5, 99)
    assert state == {
        "starttime": 12.5,
        "finishtime": -1,
        "killedtime": -1,
        "mobname": "a rat",
        "mobarea": "Sewers",
        "mobroom": "Dark Hall",
        "stimer": 30,
        "level": 99,
        "failed": 0,
    }


def test_start_state_defaults_and_does_not_mutate() -> None:
    """Missing keys get defaults and the input is unchanged."""
    data: dict[str, Any] = {"action": "start"}
    before = copy.deepcopy(data)
    state = start_state(data, 1.0, 0)
    assert state["mobname"] == state["mobarea"] == state["mobroom"] == ""
    assert state["stimer"] == -1
    assert data == before


def test_every_action_event_is_declared() -> None:
    """Each event an action raises has an entry."""
    assert set(ACTION_EVENTS.values()) == set(EVENTS)
    assert set(EVENTS) == {
        "ready",
        "start",
        "killed",
        "comp",
        "failed",
        "status",
        "reset",
        "warning",
    }
    assert ACTION_EVENTS["fail"] == ACTION_EVENTS["timeout"]


def test_descriptions_have_no_braces() -> None:
    """Descriptions go through str.format, so a brace would break them."""
    for info in EVENTS.values():
        assert info["description"]
        args = info["arg_descriptions"]
        texts = [*info["description"], *args, *args.values()]
        assert not any("{" in text or "}" in text for text in texts)


START_DATA = {
    "action": "start",
    "targ": "a rat",
    "area": "Sewers",
    "room": "Dark Hall",
    "timer": 30,
}


def test_quest_current_of_an_empty_state() -> None:
    """With no quest every value is None and every flag False."""
    assert quest_current({}, 1000.0) == {
        "active": False,
        "target": None,
        "area": None,
        "room": None,
        "starttime": None,
        "endtime": None,
        "timeleft": None,
        "killed": False,
        "complete": False,
        "failed": False,
    }


def test_quest_current_after_the_start() -> None:
    """A started quest is active, with its end from the timer and the time left."""
    state = start_state(START_DATA, 1000.0, 50)
    current = quest_current(state, 1060.0)
    assert current["active"] is True
    assert (current["target"], current["area"], current["room"]) == ("a rat", "Sewers", "Dark Hall")
    assert current["starttime"] == 1000.0
    assert current["endtime"] == 1000.0 + 30 * 60
    assert current["timeleft"] == 30 * 60 - 60
    assert (current["killed"], current["complete"], current["failed"]) == (False, False, False)


def test_quest_current_time_left_stops_at_zero() -> None:
    """Past the end the time left is 0."""
    state = start_state(START_DATA, 1000.0, 50)
    assert quest_current(state, 1000.0 + 31 * 60)["timeleft"] == 0


def test_quest_current_after_the_kill() -> None:
    """The kill sets killed, and the quest stays active until it is completed."""
    state = start_state(START_DATA, 1000.0, 50)
    state["killedtime"] = 1100.0
    current = quest_current(state, 1200.0)
    assert current["killed"] is True
    assert current["active"] is True
    assert current["complete"] is False


def test_quest_current_after_the_completion() -> None:
    """A completed quest is not active, has no time left, and is complete."""
    state = start_state(START_DATA, 1000.0, 50)
    state["killedtime"] = 1100.0
    state["finishtime"] = 1150.0
    current = quest_current(state, 1200.0)
    assert (current["active"], current["complete"], current["failed"]) == (False, True, False)
    assert current["timeleft"] is None
    assert current["target"] == "a rat"


def test_quest_current_after_a_failure() -> None:
    """A failed quest is not active and not complete."""
    state = start_state(START_DATA, 1000.0, 50)
    state["finishtime"] = 1150.0
    state["failed"] = 1
    current = quest_current(state, 1200.0)
    assert (current["active"], current["complete"], current["failed"]) == (False, False, True)
    assert current["timeleft"] is None


def test_quest_current_without_a_timer() -> None:
    """A timer of -1 gives no end time and no time left."""
    state = start_state({**START_DATA, "timer": -1}, 1000.0, 50)
    current = quest_current(state, 1200.0)
    assert current["active"] is True
    assert current["endtime"] is None
    assert current["timeleft"] is None


def test_current_hints_pass_the_core_check_unchanged(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Core accepts the hints as they are."""
    # importing bastproxy raises unless BASTPROXY_HOME is an existing directory
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from bastproxy.plugins.core.web.libs._store import read_hints

    assert read_hints(CURRENT_HINTS) == CURRENT_HINTS


def test_current_hints_name_keys_of_an_active_quest() -> None:
    """The hints keep only the window options, and the end is epoch seconds."""
    data = {"action": "start", "targ": "a rat", "area": "Sewers", "room": "Dark Hall", "timer": 30}
    current = quest_current(start_state(data, 5000.0, 10), 5100.0)
    assert current["active"] is True
    assert set(CURRENT_HINTS) == {"title", "open_on_change", "empty"}
    assert current["endtime"] == 5000.0 + 30 * 60


def make_builder(seen: list[str] | None = None) -> "ViewBuilder":
    """A core ViewBuilder with a converter that gives one span per text."""
    from bastproxy.libs.webview import ViewBuilder

    def to_spans(text: str) -> list[dict[str, Any]]:
        if seen is not None:
            seen.append(text)
        return [{"text": text, "fg": None, "bg": None, "bold": False}]

    return ViewBuilder(to_spans)


def view_texts(view: dict[str, Any]) -> list[str]:
    """The text of every span of the view."""
    return [s["text"] for line in view["body"][0]["lines"] for s in line["spans"]]


def active(**changes: object) -> dict[str, Any]:
    """An active quest of made-up data."""
    data = {"action": "start", "targ": "a rat", "area": "Sewers", "room": "Dark Hall", "timer": 30}
    current = quest_current(start_state(data, 5000.0, 10), 5100.0)
    current.update(changes)
    return current


def test_view_shows_the_quest_with_a_countdown(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The view is valid, shows the fields and counts down to the end time."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from bastproxy.libs.webview import validate_view

    view = build_current_view(make_builder(), active())
    validate_view(view)
    joined = " ".join(view_texts(view))
    assert "a rat" in joined
    assert "Sewers" in joined
    assert "Dark Hall" in joined
    ends = [
        s["countdown"]
        for line in view["body"][0]["lines"]
        for s in line["spans"]
        if "countdown" in s
    ]
    assert ends == [5000.0 + 30 * 60]


def test_view_without_an_end_time_has_no_countdown(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """With no timer the time left is a dash."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from bastproxy.libs.webview import validate_view

    view = build_current_view(make_builder(), active(endtime=None, timeleft=None))
    validate_view(view)
    assert not any("countdown" in s for line in view["body"][0]["lines"] for s in line["spans"])
    assert "@w-" in view_texts(view)


def test_view_shows_a_killed_target(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """A killed target adds a note."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    killed = " ".join(view_texts(build_current_view(make_builder(), active(killed=True))))
    assert "Target killed" in killed
    assert "Target killed" not in " ".join(view_texts(build_current_view(make_builder(), active())))


def test_view_escapes_the_mud_text(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """An @ in the target, area or room is doubled so it adds no colour."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    seen: list[str] = []
    build_current_view(make_builder(seen), active(target="@Rbad", area="@gA", room="x@y"))
    assert "@YTarget: @w@@Rbad" in seen
    assert "@YArea: @w@@gA" in seen
    assert "@YRoom: @wx@@y" in seen


def _saved(**changes: object) -> dict[str, Any]:
    """A saved active quest started at 1000 with 30 minutes, for the status tests."""
    state: dict[str, Any] = {
        "starttime": 1000.0,
        "finishtime": -1,
        "killedtime": -1,
        "mobname": "a rat",
        "mobarea": "Sewers",
        "mobroom": "Dark Hall",
        "stimer": 30,
        "level": 77,
        "failed": 0,
    }
    state.update(changes)
    return state


def test_status_state_same_target_moves_the_end() -> None:
    """The same target keeps the start and level, and the end is now plus the minutes."""
    from aardwolf.quest.libs import status_state

    data = {"action": "status", "status": "active", "targ": "a rat", "timer": 20}
    new = status_state(_saved(), data, 1600.0, 5)
    assert new is not None
    assert new["starttime"] == 1000.0
    assert new["level"] == 77
    assert new["mobarea"] == "Sewers"
    assert new["starttime"] + new["stimer"] * 60 == 1600.0 + 20 * 60


def test_status_state_different_target_starts_a_quest() -> None:
    """A different target replaces the quest, starting now at the given level."""
    from aardwolf.quest.libs import status_state

    data = {"targ": "a bat", "area": "Caves", "room": "Wet Cave", "timer": 12}
    new = status_state(_saved(), data, 1600.0, 5)
    assert new is not None
    assert (new["mobname"], new["mobarea"], new["mobroom"]) == ("a bat", "Caves", "Wet Cave")
    assert (new["starttime"], new["stimer"], new["level"]) == (1600.0, 12, 5)
    assert new["killedtime"] == -1


def test_status_state_no_saved_quest_starts_one() -> None:
    """With no saved quest, a message with a target and timer starts one."""
    from aardwolf.quest.libs import status_state

    new = status_state({}, {"targ": "a bat", "timer": 9}, 50.0, 3)
    assert new is not None
    assert (new["mobname"], new["starttime"], new["stimer"], new["failed"]) == ("a bat", 50.0, 9, 0)


@pytest.mark.parametrize("change", [{"finishtime": 1500.0}, {"failed": 1}])
def test_status_state_after_a_finished_quest_starts_a_new_one(change: dict[str, Any]) -> None:
    """A completed or failed saved quest is not active, so the target starts a new quest."""
    from aardwolf.quest.libs import status_state

    new = status_state(_saved(**change), {"targ": "a rat", "timer": 10}, 2000.0, 8)
    assert new is not None
    assert (new["starttime"], new["finishtime"], new["failed"], new["level"]) == (
        2000.0,
        -1,
        0,
        8,
    )


def test_status_state_missing_target_keeps_the_saved_one() -> None:
    """A missing target, or none, with minutes left keeps the saved quest."""
    from aardwolf.quest.libs import status_state

    for data in ({"targ": "missing", "timer": 10}, {"timer": 10}):
        new = status_state(_saved(), data, 1060.0, 5)
        assert new is not None
        assert new["mobname"] == "a rat"
        assert new["starttime"] + new["stimer"] * 60 == 1060.0 + 600


def test_status_state_missing_target_without_a_quest_is_none() -> None:
    """A missing target and no active quest changes nothing."""
    from aardwolf.quest.libs import status_state

    assert status_state({}, {"targ": "missing", "timer": 10}, 1.0, 5) is None


def test_status_state_killed_sets_killedtime_once() -> None:
    """A killed message uses time for the minutes and sets killedtime only the first time."""
    from aardwolf.quest.libs import status_state

    data = {"target": "killed", "time": 15, "targ": "a rat"}
    first = status_state(_saved(), data, 1300.0, 5)
    assert first is not None
    assert first["killedtime"] == 1300.0
    assert first["starttime"] + first["stimer"] * 60 == 1300.0 + 900
    second = status_state(first, data, 1400.0, 5)
    assert second is not None
    assert second["killedtime"] == 1300.0


def test_status_state_killed_new_quest_sets_killedtime() -> None:
    """A killed message for a quest not saved starts it with killedtime set."""
    from aardwolf.quest.libs import status_state

    new = status_state({}, {"target": "killed", "targ": "a bat", "time": 4}, 70.0, 5)
    assert new is not None
    assert (new["killedtime"], new["stimer"]) == (70.0, 4)


@pytest.mark.parametrize("data", [{"status": "ready"}, {"wait": 5}])
def test_status_state_ended_marks_outcome_unknown(data: dict[str, Any]) -> None:
    """A message with no quest keys ends the active quest without a failure."""
    from aardwolf.quest.libs import status_state

    new = status_state(_saved(), data, 1700.0, 5)
    assert new is not None
    assert (new["finishtime"], new["outcome_unknown"], new["failed"]) == (1700.0, 1, 0)
    current = quest_current(new, 1700.0)
    assert (current["active"], current["complete"], current["failed"]) == (False, False, False)


def test_status_state_ended_without_a_quest_is_none() -> None:
    """The ready status with no active quest changes nothing."""
    from aardwolf.quest.libs import status_state

    assert status_state({}, {"status": "ready"}, 1.0, 5) is None
    assert status_state(_saved(finishtime=5), {"status": "ready"}, 9.0, 5) is None


def test_status_state_target_without_minutes_is_none() -> None:
    """A target with no timer changes nothing."""
    from aardwolf.quest.libs import status_state

    assert status_state(_saved(), {"targ": "a bat"}, 1.0, 5) is None
    assert status_state({}, {"targ": "a bat"}, 1.0, 5) is None


def test_status_state_does_not_change_its_arguments() -> None:
    """The saved state and the message are left as they were."""
    from aardwolf.quest.libs import status_state

    state = _saved()
    data = {"targ": "a bat", "timer": 3, "target": "killed"}
    state_before, data_before = copy.deepcopy(state), copy.deepcopy(data)
    status_state(state, data, 9.0, 5)
    status_state(state, {"status": "ready"}, 9.0, 5)
    assert (state, data) == (state_before, data_before)


def test_warning_state_moves_the_end() -> None:
    """A warning with minutes left makes the end now plus the minutes."""
    from aardwolf.quest.libs import warning_state

    new = warning_state(_saved(), {"action": "warning", "time": 5}, 1600.0)
    assert new is not None
    assert new["starttime"] == 1000.0
    assert new["starttime"] + new["stimer"] * 60 == 1600.0 + 5 * 60
    assert {k: v for k, v in new.items() if k != "stimer"} == {
        k: v for k, v in _saved().items() if k != "stimer"
    }


def test_warning_state_killed_quest_moves_the_end() -> None:
    """A quest whose target is killed is still active and gets the new end."""
    from aardwolf.quest.libs import warning_state

    new = warning_state(_saved(killedtime=1100.0), {"action": "warning", "time": 2}, 1300.0)
    assert new is not None
    assert new["killedtime"] == 1100.0
    assert new["starttime"] + new["stimer"] * 60 == 1300.0 + 2 * 60


def test_warning_state_without_a_quest_is_none() -> None:
    """No saved quest, or a finished one, changes nothing."""
    from aardwolf.quest.libs import warning_state

    data = {"action": "warning", "time": 5}
    assert warning_state({}, data, 1600.0) is None
    assert warning_state(_saved(finishtime=1500.0), data, 1600.0) is None
    assert warning_state(_saved(failed=1), data, 1600.0) is None


@pytest.mark.parametrize(
    "data", [{"action": "warning"}, {"time": "5"}, {"time": True}, {"time": None}]
)
def test_warning_state_without_numeric_time_is_none(data: dict[str, Any]) -> None:
    """A missing, text or bool time changes nothing."""
    from aardwolf.quest.libs import warning_state

    assert warning_state(_saved(), data, 1600.0) is None


def test_warning_state_does_not_change_its_arguments() -> None:
    """The saved state and the message are left as they were."""
    from aardwolf.quest.libs import warning_state

    state, data = _saved(), {"action": "warning", "time": 5}
    state_before, data_before = copy.deepcopy(state), copy.deepcopy(data)
    warning_state(state, data, 1600.0)
    assert (state, data) == (state_before, data_before)


def test_warning_event_is_declared() -> None:
    """The warning action has an event that describes action and time."""
    assert ACTION_EVENTS["warning"] == "warning"
    assert set(EVENTS["warning"]["arg_descriptions"]) == {"action", "time"}
