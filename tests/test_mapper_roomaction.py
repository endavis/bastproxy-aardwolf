"""The lockexit room action the map window shows."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from mapper_support import Env, build_env, room


@pytest.fixture
def mapped(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Env]:
    """Rooms 1 to 3 in area a, standing in room 1."""
    env = build_env(monkeypatch, tmp_path)
    for uid in ("1", "2", "3"):
        env.fake.rooms[uid] = room(uid, "a", f"Room {uid}")
    env.fake.exit_add("1", "n", "2", 4)
    env.fake.exit_add("1", "open door;wait(2);e", "3", 1, {"level": 50})
    env.fake.current = "1"
    yield env


def test_set_level_keeps_cost_and_destination(mapped: Env) -> None:
    """The lock is set through exit.add and cost and target stay."""
    result = mapped.plugin._action_lockexit("1", {"exit": "n", "level": 30})
    assert result == (True, "exit n of 1 needs level 30")
    assert mapped.fake.exits[("1", "n")] == {
        "fromuid": "1",
        "dir": "n",
        "touid": "2",
        "cost": 4,
        "requirement": {"level": 30},
    }
    assert mapped.fake.count("exit.add") >= 1


def test_set_level_keeps_door_marks(mapped: Env) -> None:
    """Door and warded marks stay when a level is set."""
    mapped.fake.exit_add("1", "s", "2", 1, {"door": True, "warded": True})
    assert mapped.plugin._action_lockexit("1", {"exit": "s", "level": 40})[0]
    assert mapped.fake.exits[("1", "s")]["requirement"] == {
        "level": 40,
        "door": True,
        "warded": True,
    }


def test_level_zero_removes_the_lock_keeping_marks(mapped: Env) -> None:
    """Level 0 removes the lock but not the door and warded marks."""
    mapped.fake.exit_add("1", "s", "2", 1, {"level": 40, "door": True, "warded": True})
    result = mapped.plugin._action_lockexit("1", {"exit": "s", "level": 0})
    assert result == (True, "exit s of 1 needs level 0")
    assert mapped.fake.exits[("1", "s")]["requirement"] == {"door": True, "warded": True}
    assert mapped.plugin._action_lockexit("1", {"exit": "n", "level": 0})[0]
    assert mapped.fake.exits[("1", "n")]["requirement"] is None


def test_item_portal_keeps_its_serial(mapped: Env) -> None:
    """An item portal exit of the virtual room keeps its serial."""
    mapped.fake.rooms["*"] = room("*", "a")
    mapped.fake.exit_add("*", "eqportal:7", "2", 1, {"serial": 7, "level": 30})
    result = mapped.plugin._action_lockexit("*", {"exit": "eqportal:7", "level": 60})
    assert result[0]
    assert mapped.fake.exits[("*", "eqportal:7")]["requirement"] == {"serial": 7, "level": 60}


def test_unknown_room_is_refused(mapped: Env) -> None:
    """A room that is not stored is refused without a write."""
    before = mapped.fake.count("exit.add")
    assert mapped.plugin._action_lockexit("77", {"exit": "n", "level": 5}) == (
        False,
        "room 77 is not known",
    )
    assert mapped.fake.count("exit.add") == before


def test_exit_gone_is_refused(mapped: Env) -> None:
    """An exit removed after the listing is refused without a write."""
    mapped.fake.exit_remove("1", "n")
    before = mapped.fake.count("exit.add")
    assert mapped.plugin._action_lockexit("1", {"exit": "n", "level": 5}) == (
        False,
        "room 1 has no exit n",
    )
    assert mapped.fake.count("exit.add") == before


def test_current_lists_each_exit_level(mapped: Env) -> None:
    """The current levels are the lock only, whatever door marks an exit has."""
    mapped.fake.exit_add("1", "s", "2", 1, {"door": True})
    assert mapped.plugin._action_lockexit_current({"uid": "1"}) == {
        "n": {"level": 0},
        "open door;wait(2);e": {"level": 50},
        "s": {"level": 0},
    }


def test_current_of_an_unknown_room_is_empty(mapped: Env) -> None:
    """A blank or unknown uid has no levels."""
    assert mapped.plugin._action_lockexit_current({"uid": ""}) == {}
    assert mapped.plugin._action_lockexit_current({}) == {}
    assert mapped.plugin._action_lockexit_current({"uid": "77"}) == {}


def test_command_output_is_unchanged(mapped: Env) -> None:
    """The lockexit command still prints its own message and sets the lock."""
    result = mapped.run("lockexit", exit=["n"], room=None, level=20)
    assert result.success
    assert result.message == ["Mapper: exit n of 1 needs level 20"]
    assert mapped.fake.exits[("1", "n")]["requirement"] == {"level": 20}
