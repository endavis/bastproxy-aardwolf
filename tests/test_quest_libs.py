"""Tests for the pure helpers of the quest plugin."""

import copy
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest

from aardwolf.quest.libs import (
    ACTION_EVENTS,
    BETWEEN_KEYS,
    DEFAULT_AVAILABLE_COLOUR,
    EVENTS,
    between_state,
    build_between_view,
    build_current_view,
    event_state,
    quest_between,
    quest_current,
    quest_status,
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
    assert set(ACTION_EVENTS.values()) == set(EVENTS) - {"view_changed"}
    assert set(EVENTS) == {
        "view_changed",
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
    """A killed quest shows only that it is complete and can be handed in."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    killed = view_texts(build_current_view(make_builder(), active(killed=True)))
    assert killed == ["@GQuest Complete - Hand it in"]
    assert "Quest Complete" not in " ".join(
        view_texts(build_current_view(make_builder(), active()))
    )


def test_between_view_available_uses_the_given_colour(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The available line has the default colours, or the ones given."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    between = {"between": "available", "endtime": None}
    assert DEFAULT_AVAILABLE_COLOUR == "@x000@z001"
    default = view_texts(build_between_view(make_builder(), between))
    assert default == ["@x000@z001You can quest again!"]
    given = view_texts(build_between_view(make_builder(), between, "@G"))
    assert given == ["@GYou can quest again!"]


def test_view_changed_event_is_described() -> None:
    """The view-changed event has a description and no arguments."""
    assert EVENTS["view_changed"]["description"]
    assert EVENTS["view_changed"]["arg_descriptions"] == {}
    assert "view_changed" not in ACTION_EVENTS.values()


def test_quest_status_none_without_a_quest() -> None:
    """With nothing known the status is none."""
    assert quest_status({}, 1000.0) == {"status": "none", "nextquest": None}


def test_quest_status_active_and_killed() -> None:
    """A running quest is active, and killed once the target is dead."""
    state = start_state(START_DATA, 1000.0, 50)
    assert quest_status(state, 1100.0) == {"status": "active", "nextquest": None}
    state["killedtime"] = 1200.0
    assert quest_status(state, 1300.0) == {"status": "killed", "nextquest": None}


def test_quest_status_available() -> None:
    """A quest that can be taken is available."""
    assert quest_status({"between": "available"}, 1000.0) == {
        "status": "available",
        "nextquest": None,
    }


def test_quest_status_waiting_with_and_without_the_time() -> None:
    """Waiting carries the epoch second of the next quest, or None when it is not known."""
    assert quest_status({"between": "waiting", "nextquest": 4000.0}, 1000.0) == {
        "status": "waiting",
        "nextquest": 4000.0,
    }
    assert quest_status({"between": "waiting", "nextquest": -1}, 1000.0) == {
        "status": "waiting",
        "nextquest": None,
    }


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


ENDED = {"mobname": "a rat", "starttime": 1000.0, "stimer": 30, "finishtime": 1500.0, "failed": 0}
RUNNING = {**ENDED, "finishtime": -1}


@pytest.mark.parametrize("action", ["comp", "fail", "timeout"])
def test_between_state_waits_after_a_quest_end(action: str) -> None:
    """A comp, fail or timeout with a wait saves now plus the wait."""
    new = between_state(ENDED, {"action": action, "wait": 30}, 2000.0)
    assert new is not None
    assert new["between"] == "waiting"
    assert new["nextquest"] == 2000.0 + 30 * 60
    assert new["mobname"] == "a rat"


@pytest.mark.parametrize("wait", [None, "soon", True, [5]])
def test_between_state_without_a_numeric_wait_is_unknown(wait: object) -> None:
    """A missing or invalid wait gives waiting with nextquest -1."""
    data: dict[str, Any] = {"action": "comp"}
    if wait is not None:
        data["wait"] = wait
    new = between_state(ENDED, data, 2000.0)
    assert new is not None
    assert (new["between"], new["nextquest"]) == ("waiting", -1)


def test_between_state_ready_is_available() -> None:
    """Ready drops the wait and makes the next quest available."""
    saved = {**ENDED, "between": "waiting", "nextquest": 3000.0}
    new = between_state(saved, {"action": "ready"}, 2000.0)
    assert new is not None
    assert new["between"] == "available"
    assert "nextquest" not in new


def test_between_state_ready_ends_a_stale_active_quest() -> None:
    """Ready while a quest is saved as active ends it with an unknown outcome."""
    new = between_state(RUNNING, {"action": "ready"}, 2000.0)
    assert new is not None
    assert new["finishtime"] == 2000.0
    assert new["outcome_unknown"] == 1
    assert new["failed"] == 0
    assert new["between"] == "available"


def test_between_state_status_wait_and_ready() -> None:
    """A status reply gives waiting with a wait and available when ready."""
    waiting = between_state({}, {"action": "status", "wait": 4}, 100.0)
    assert waiting == {"between": "waiting", "nextquest": 340.0}
    ready = between_state({}, {"action": "status", "status": "ready"}, 100.0)
    assert ready == {"between": "available"}


@pytest.mark.parametrize(
    "data",
    [
        {"action": "status", "targ": "a rat", "timer": 5},
        {"action": "status", "status": "active"},
        {"action": "start", "targ": "a rat"},
        {"action": "killed"},
        {"action": "warning", "time": 3},
        {"action": "reset"},
        {},
    ],
)
def test_between_state_ignores_other_messages(data: dict[str, Any]) -> None:
    """Other messages do not change the time between quests."""
    assert between_state(ENDED, data, 2000.0) is None


def test_between_state_does_not_change_its_arguments() -> None:
    """The state and the message are unchanged."""
    state = copy.deepcopy(RUNNING)
    data = {"action": "ready"}
    between_state(state, data, 2000.0)
    assert state == RUNNING
    assert data == {"action": "ready"}


def test_quest_between_without_a_state_is_none() -> None:
    """An empty state, an old state and an unknown value give None."""
    assert quest_between({}, 100.0) is None
    assert quest_between(ENDED, 100.0) is None
    assert quest_between({**ENDED, "between": "bogus"}, 100.0) is None


def test_quest_between_is_none_while_a_quest_is_active() -> None:
    """An active quest wins even when the between keys are set."""
    assert quest_between({**RUNNING, "between": "waiting", "nextquest": 5000.0}, 1100.0) is None


def test_quest_between_results() -> None:
    """Waiting gives the end, an unknown end gives None, available gives no end."""
    waiting = {**ENDED, "between": "waiting", "nextquest": 5000.0}
    assert quest_between(waiting, 100.0) == {"between": "waiting", "endtime": 5000.0}
    unknown = {**ENDED, "between": "waiting", "nextquest": -1}
    assert quest_between(unknown, 100.0) == {"between": "waiting", "endtime": None}
    assert quest_between({**ENDED, "between": "available"}, 100.0) == {
        "between": "available",
        "endtime": None,
    }


def test_event_state_drops_only_the_between_keys() -> None:
    """The payload copy has every key but the between keys and shares nothing."""
    state = {**ENDED, "between": "waiting", "nextquest": 5.0, "nested": [1]}
    payload = event_state(state)
    assert set(BETWEEN_KEYS) == {"between", "nextquest"}
    assert payload == {**ENDED, "nested": [1]}
    payload["nested"].append(2)
    assert state["nested"] == [1]


def test_between_view_waiting_has_a_countdown(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The waiting view is valid and counts down to the next quest with a fallback text."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from bastproxy.libs.webview import validate_view

    view = build_between_view(make_builder(), {"between": "waiting", "endtime": 5000.0})
    validate_view(view)
    spans = [s for line in view["body"][0]["lines"] for s in line["spans"]]
    assert [s["countdown"] for s in spans if "countdown" in s] == [5000.0]
    assert "@YNext quest: @w" in view_texts(view)
    assert "@Gany moment" in str(view)


def test_between_view_waiting_without_an_end_shows_a_dash(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """With an unknown end the wait is a dash and there is no countdown."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from bastproxy.libs.webview import validate_view

    view = build_between_view(make_builder(), {"between": "waiting", "endtime": None})
    validate_view(view)
    assert not any("countdown" in s for line in view["body"][0]["lines"] for s in line["spans"])
    assert "@w-" in view_texts(view)


def test_between_view_available_is_black_on_red(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The available view is valid and the real converter gives black on red."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from bastproxy.libs.webview import ViewBuilder, validate_view
    from bastproxy.plugins.core.colors.libs._spans import line_spans
    from bastproxy.plugins.core.colors.libs._tokenizer import tokenize

    def to_spans(text: str) -> list[dict[str, Any]]:
        return [span.as_dict() for span in line_spans(tokenize(text))]

    view = build_between_view(ViewBuilder(to_spans), {"between": "available", "endtime": None})
    validate_view(view)
    spans = [s for line in view["body"][0]["lines"] for s in line["spans"]]
    assert [(s["text"], s["fg"], s["bg"]) for s in spans] == [("You can quest again!", 0, 1)]


def test_quest_state_name() -> None:
    """Active, killed, completed and every other outcome map to the published names."""
    from aardwolf.quest.libs import quest_state_name

    start = {"mobname": "a rat", "finishtime": -1, "killedtime": -1, "failed": 0}
    assert quest_state_name(quest_current({}, 10.0)) == "none"
    assert quest_state_name(quest_current(start, 10.0)) == "active"
    assert quest_state_name(quest_current({**start, "killedtime": 4.0}, 10.0)) == "killed"
    assert quest_state_name(quest_current({**start, "finishtime": 5.0}, 10.0)) == "completed"
    failed = {**start, "finishtime": 5.0, "failed": 1}
    assert quest_state_name(quest_current(failed, 10.0)) == "none"
    killed_failed = {**failed, "killedtime": 4.0}
    assert quest_state_name(quest_current(killed_failed, 10.0)) == "none"
    killed_done = {**start, "killedtime": 4.0, "finishtime": 5.0}
    assert quest_state_name(quest_current(killed_done, 10.0)) == "completed"
    unknown = {**start, "finishtime": 5.0, "outcome_unknown": 1}
    assert quest_state_name(quest_current(unknown, 10.0)) == "none"


def test_same_name_ignores_case_and_outer_spaces() -> None:
    """Names are the same text without case or edge spaces; empty and non-text never match."""
    from aardwolf.quest.libs import same_name

    assert same_name(" Dark Hall", "dark hall ")
    assert not same_name("Dark Hall", "Dark Halls")
    assert not same_name("", "")
    assert not same_name(None, None)
    assert not same_name(3, 3)


def test_single_match() -> None:
    """Only a list of exactly one item gives a match."""
    from aardwolf.quest.libs import single_match

    assert single_match(["10"]) == "10"
    assert single_match([]) is None
    assert single_match(["10", "11"]) is None


def test_quest_values() -> None:
    """The values keep the target and the room flag for an active or completed quest only."""
    from aardwolf.quest.libs import quest_values

    start = {"mobname": "a rat", "finishtime": -1, "killedtime": -1, "failed": 0}
    active = quest_current(start, 10.0)
    assert quest_values(active, "10", True) == {
        "state": "active",
        "in_target_room": True,
        "target_room": "10",
    }
    assert quest_values(active, None, False) == {"state": "active", "in_target_room": False}
    done = quest_current({**start, "finishtime": 5.0}, 10.0)
    assert quest_values(done, "10", True)["state"] == "completed"
    assert quest_values(done, "10", True)["in_target_room"] is True
    none = quest_current({}, 10.0)
    assert quest_values(none, "10", True) == {"state": "none", "in_target_room": False}


def _strip_codes(text: str) -> str:
    """A stand-in for colorcode.strip that drops ``@x`` colour codes."""
    import re

    return re.sub(r"@[a-zA-Z]", "", text)


def test_quest_target_is_empty_without_an_active_or_finished_quest() -> None:
    """No quest, a failed quest and a timed out quest give an empty dict."""
    from aardwolf.quest.libs import quest_target

    start = {"mobname": "a rat", "mobarea": "Sewers", "mobroom": "Hall", "killedtime": -1}
    assert quest_target(quest_current({}, 10.0), "10", _strip_codes) == {}
    failed = {**start, "finishtime": 5.0, "failed": 1}
    assert quest_target(quest_current(failed, 10.0), "10", _strip_codes) == {}
    timed_out = {**start, "finishtime": -1, "failed": 1, "starttime": 1.0, "stimer": 1}
    assert quest_target(quest_current(timed_out, 500.0), "10", _strip_codes) == {}


def test_quest_target_for_active_killed_and_completed() -> None:
    """An active, killed or completed quest gives the full dict with the state."""
    from aardwolf.quest.libs import quest_target

    start = {
        "mobname": "a rat",
        "mobarea": "Sewers",
        "mobroom": "Dark Hall",
        "finishtime": -1,
        "killedtime": -1,
        "failed": 0,
    }
    expected = {"mob": "a rat", "area": "Sewers", "room": "Dark Hall", "room_uid": "10"}
    active = quest_target(quest_current(start, 10.0), "10", _strip_codes)
    assert active == {"state": "active", **expected}
    killed = quest_target(quest_current({**start, "killedtime": 4.0}, 10.0), "10", _strip_codes)
    assert killed == {"state": "killed", **expected}
    done = quest_target(quest_current({**start, "finishtime": 5.0}, 10.0), "10", _strip_codes)
    assert done == {"state": "completed", **expected}


def test_quest_target_strips_colours_and_uses_none_for_missing_values() -> None:
    """Colour codes come off the names; a missing area, room or uid is None."""
    from aardwolf.quest.libs import quest_target

    start = {
        "mobname": "@Ra rat@w",
        "mobarea": "@GSewers",
        "mobroom": "",
        "finishtime": -1,
        "killedtime": -1,
        "failed": 0,
    }
    current = quest_current(start, 10.0)
    before = copy.deepcopy(current)
    assert quest_target(current, None, _strip_codes) == {
        "state": "active",
        "mob": "a rat",
        "area": "Sewers",
        "room": None,
        "room_uid": None,
    }
    assert current == before
    bare = quest_target(quest_current({"mobname": "a rat", "failed": 0}, 10.0), None, _strip_codes)
    assert (bare["area"], bare["room"], bare["room_uid"]) == (None, None, None)
