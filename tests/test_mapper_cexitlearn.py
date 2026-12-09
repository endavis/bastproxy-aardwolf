"""Tests for learning custom exits from typed commands, with made-up rooms and commands."""

import json
from collections.abc import Iterable, Iterator, Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any

import pytest
from test_mapper_plugin import MAPPER, Env, make

from aardwolf.mapper.libs import (
    AARD_COMMANDS,
    CEXIT_LEARN_MAX_WINDOW,
    CEXIT_LEARN_MIN_WINDOW,
    CEXIT_LEARN_WINDOW,
    DIRECTIONS,
    EVENT_TO_MUD_READ,
    LEARN_KEEP,
    MAX_PENDING,
    SETTING_CEXIT_LEARN,
    SETTING_CEXIT_LEARN_IGNORE,
    SETTING_CEXIT_LEARN_KEEP,
    SETTING_CEXIT_LEARN_WINDOW,
    SIGHT_CONFIRMED,
    SIGHT_CONFLICT,
    SIGHT_KNOWN,
    SIGHT_MISMATCH,
    SIGHT_PENDING,
    SIGHT_UNRELIABLE,
    CexitLearner,
    Sighting,
    check_learned,
    first_word,
    is_learnable,
    normalize_command,
    pending_rows,
    record_sighting,
    remember_learned,
    resolve_command,
    unreliable_rows,
    word_list,
)

if TYPE_CHECKING:
    from aardwolf.mapper.plugin._mapper import MapperPlugin

EXIT_ADD = f"{MAPPER}:exit.add"
EXIT_REMOVE = f"{MAPPER}:exit.remove"
IGNORE = list(AARD_COMMANDS)
KEEP = list(LEARN_KEEP)
EXPLICITLY_IGNORED = [
    "recall",
    "home",
    "run",
    "runto",
    "maprun",
    "speedwalks",
    "translocate",
    "flee",
    "quit",
    "cast",
    "recite",
    "quaff",
    "zap",
    "use",
    "kill",
    "murder",
    "attack",
    "duel",
    "challenge",
    "lasertag",
    "startwar",
    "invade",
    "follow",
    "followme",
    "suicide",
    "delete",
    "open",
    "unlock",
]


# constants and pure rules


def test_command_constant_is_the_mud_list() -> None:
    """519 unique lowercase names, with the explicitly ignored ones and the directions in it."""
    assert len(AARD_COMMANDS) == 519
    assert len(set(AARD_COMMANDS)) == 519
    assert all(name == name.lower() and name == name.strip() for name in AARD_COMMANDS)
    assert set(EXPLICITLY_IGNORED) <= set(AARD_COMMANDS)
    assert {"north", "south", "east", "west", "up", "down"} <= set(AARD_COMMANDS)
    assert len(LEARN_KEEP) == 20
    assert set(LEARN_KEEP) <= set(AARD_COMMANDS)


@pytest.mark.parametrize(
    ("word", "name"),
    [
        ("s", "south"),
        ("ca", "cast"),
        ("ent", "enter"),
        ("ENTER", "enter"),
        ("n", "north"),
        ("ac", "account"),
        (" w ", "west"),
    ],
)
def test_resolve_command(word: str, name: str) -> None:
    """The first name in MUD order that starts with the word wins."""
    assert resolve_command(word) == name


@pytest.mark.parametrize("word", ["", "  ", "climb", "zzz", "pray"])
def test_resolve_command_unknown(word: str) -> None:
    """A word no command starts with resolves to nothing."""
    assert resolve_command(word) is None


def test_normalize_and_first_word() -> None:
    """The command key is stripped with spaces collapsed; the first word is lowercase."""
    assert normalize_command("  pull   the  Lever ") == "pull the Lever"
    assert first_word("  PULL the lever") == "pull"
    assert first_word("   ") == ""


@pytest.mark.parametrize("command", ["climb rope", "pull lever", "swim", "pray", "xyzzy north"])
def test_room_verbs_are_learnable(command: str) -> None:
    """A word that is no MUD command is learnable."""
    assert is_learnable(command, IGNORE, KEEP)


@pytest.mark.parametrize("name", EXPLICITLY_IGNORED)
def test_listed_commands_are_ignored(name: str) -> None:
    """The commands the issue names are never learned, typed in full or abbreviated."""
    assert not is_learnable(name, IGNORE, KEEP)
    assert not is_learnable(f"{name} something", IGNORE, KEEP)


@pytest.mark.parametrize("word", sorted(DIRECTIONS))
def test_directions_are_never_learnable(word: str) -> None:
    """A direction is never learnable, even with an empty ignore list or a keep list naming it."""
    assert not is_learnable(word, [], [])
    assert not is_learnable(word, [], [word])


@pytest.mark.parametrize("word", ["nor", "sou", "wes", "dow"])
def test_abbreviated_directions_are_never_learnable(word: str) -> None:
    """An abbreviation that resolves to a direction is a direction."""
    assert not is_learnable(word, [], [])


@pytest.mark.parametrize("name", LEARN_KEEP)
def test_keep_list_wins_over_ignore(name: str) -> None:
    """A kept command is learnable although the ignore list has it."""
    assert name in IGNORE
    assert is_learnable(name, IGNORE, KEEP)


def test_keep_matches_by_abbreviation() -> None:
    """An abbreviation resolves to the kept name."""
    assert is_learnable("ent", IGNORE, KEEP)
    assert is_learnable("ent", IGNORE, ["enter"])
    assert not is_learnable("ent", IGNORE, [])


def test_settings_adjust_the_rules() -> None:
    """A word added to the ignore list is ignored; one removed from it is learnable."""
    assert not is_learnable("climb rope", [*IGNORE, "climb"], KEEP)
    assert is_learnable("cast", [name for name in IGNORE if name != "cast"], KEEP)
    assert not is_learnable("", IGNORE, KEEP)


def test_word_list() -> None:
    """A string or list becomes lowercase words without repeats; other values are refused."""
    assert word_list("Climb, push  PULL;climb") == ["climb", "push", "pull"]
    assert word_list(["Enter", " enter ", "", "Sit"]) == ["enter", "sit"]
    assert word_list("") == []
    assert word_list(("a",)) == ["a"]
    with pytest.raises(ValueError, match="list of words"):
        word_list(5)
    with pytest.raises(ValueError, match="expected a word"):
        word_list(["ok", 3])


# the learner


def test_learner_arrival_in_window() -> None:
    """A room change inside the window is a sighting."""
    learner = CexitLearner()
    learner.sent("climb  rope", "10", 100.0)
    assert learner.watching
    assert learner.arrived("11", 101.5, 2) == Sighting("10", "climb rope", "11")
    assert not learner.watching


def test_learner_arrival_after_window() -> None:
    """A room change after the window is nothing, and uses the watch up."""
    learner = CexitLearner()
    learner.sent("climb rope", "10", 100.0)
    assert learner.arrived("11", 102.5, 2) is None
    assert learner.arrived("11", 102.6, 2) is None


def test_learner_later_send_replaces_and_clear_drops() -> None:
    """The latest command is the one watched; clear and an unusable send drop the watch."""
    learner = CexitLearner()
    learner.sent("climb rope", "10", 100.0)
    learner.sent("pull lever", "10", 100.5)
    assert learner.arrived("11", 101.0, 2) == Sighting("10", "pull lever", "11")
    learner.sent("pull lever", "10", 100.0)
    learner.clear()
    assert learner.arrived("11", 100.5, 2) is None
    learner.sent("pull lever", None, 100.0)
    assert not learner.watching
    learner.sent("   ", "10", 100.0)
    assert not learner.watching


def test_learner_same_room_and_no_watch() -> None:
    """The same room does nothing and keeps the watch; with no watch there is nothing."""
    learner = CexitLearner()
    assert learner.arrived("11", 1.0, 2) is None
    learner.sent("climb rope", "10", 100.0)
    assert learner.arrived("10", 100.5, 2) is None
    assert learner.watching


def test_learner_sighting_is_taken_once() -> None:
    """A second room change after one sighting is nothing."""
    learner = CexitLearner()
    learner.sent("climb rope", "10", 100.0)
    assert learner.arrived("11", 100.5, 2) is not None
    assert learner.arrived("12", 100.6, 2) is None


# recording sightings


def test_record_sighting_pending_then_confirmed() -> None:
    """The first sighting is kept; the second with the same result confirms and removes it."""
    pending: dict[str, Any] = {}
    sight = Sighting("10", "climb rope", "11")
    assert record_sighting(pending, sight, False) == SIGHT_PENDING
    assert pending_rows(pending) == [("10", "climb rope", "11")]
    assert record_sighting(pending, sight, False) == SIGHT_CONFIRMED
    assert pending == {}


def test_record_sighting_conflict_discards() -> None:
    """A second sighting with another result discards the candidate."""
    pending: dict[str, Any] = {}
    assert record_sighting(pending, Sighting("10", "pull lever", "11"), False) == SIGHT_PENDING
    assert record_sighting(pending, Sighting("10", "pull lever", "12"), False) == SIGHT_CONFLICT
    assert pending == {}


def test_record_sighting_known_exit_is_never_touched() -> None:
    """A room that has the exit keeps it, and a candidate for it is dropped."""
    pending: dict[str, Any] = {}
    sight = Sighting("10", "climb rope", "11")
    record_sighting(pending, sight, False)
    assert record_sighting(pending, sight, True) == SIGHT_KNOWN
    assert pending == {}


def test_record_sighting_trims_to_the_most() -> None:
    """The oldest candidates go first once there are more than the most."""
    pending: dict[str, Any] = {}
    for number in range(MAX_PENDING + 5):
        record_sighting(pending, Sighting(str(number), "pull lever", "999"), False)
    assert len(pending) == MAX_PENDING
    rows = pending_rows(pending)
    assert rows[0][0] == "5"
    assert rows[-1][0] == str(MAX_PENDING + 4)
    assert pending_rows({"x": "not a dict"}) == []


# the plugin


class Learn:
    """The plugin under test, a clock and helpers to type commands and move."""

    def __init__(self, env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
        self.env = env
        self.now = 1000.0
        monkeypatch.setattr(env.plugin, "_now", lambda: self.now)
        for uid in ("1", "2", "3", "4", "5"):
            env.fake.exits[uid] = []
        env.move(room(1))

    @property
    def plugin(self) -> "MapperPlugin":
        """The plugin under test."""
        return self.env.plugin

    def send(
        self,
        text: str,
        *,
        client: bool = True,
        is_io: bool = True,
        mask_log: bool = False,
    ) -> None:
        """A line goes to the MUD."""
        line = SimpleNamespace(line=text, fromclient=client, is_io=is_io, mask_log=mask_log)
        self.env.fake.record = {"line": line}
        self.plugin._eventcb_mud_sent()

    def move(self, num: int, after: float = 0.5) -> None:
        """The character moves to a room some seconds later."""
        self.now += after
        self.env.move(room(num))

    def pending(self) -> list[tuple[str, str, str]]:
        """The candidates seen once."""
        return pending_rows(self.plugin.cexit_pending)

    def added(self) -> list[tuple[Any, ...]]:
        """The exits the plugin added."""
        return self.env.fake.called(EXIT_ADD)

    def use_portal(self, fromuid: str, touid: str) -> None:
        """Eq reports a used portal."""
        self.env.fake.record = {"serial": 7, "name": "a portal", "fromuid": fromuid, "touid": touid}
        self.plugin._eventcb_portal_used()


def room(num: int) -> dict[str, Any]:
    """Return a room.info message for a made-up room."""
    return {
        "num": num,
        "name": "Room",
        "zone": "made",
        "terrain": "city",
        "exits": {},
        "coord": {"id": 0, "x": 0, "y": 0, "cont": 0},
    }


@pytest.fixture
def learn(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Learn]:
    """A loaded plugin standing in room 1, with a clock the test moves."""
    made = Learn(make(monkeypatch, tmp_path, {}), monkeypatch)
    yield made
    for task in made.env.fake.tasks:
        task.close()


def test_settings_defaults_and_validator(learn: Learn) -> None:
    """The four settings start with their defaults and the window is range checked."""
    settings = learn.env.fake.settings
    assert settings[SETTING_CEXIT_LEARN] is True
    assert settings[SETTING_CEXIT_LEARN_WINDOW] == CEXIT_LEARN_WINDOW
    assert settings[SETTING_CEXIT_LEARN_IGNORE] == list(AARD_COMMANDS)
    assert settings[SETTING_CEXIT_LEARN_KEEP] == list(LEARN_KEEP)
    check = learn.env.fake.validators[SETTING_CEXIT_LEARN_WINDOW]
    assert check(CEXIT_LEARN_MIN_WINDOW) is None
    assert check(CEXIT_LEARN_MAX_WINDOW) is None
    assert check(CEXIT_LEARN_MIN_WINDOW - 1)
    assert check(CEXIT_LEARN_MAX_WINDOW + 1)
    assert EVENT_TO_MUD_READ == "ev_to_mud_data_read"


def test_one_sighting_is_pending(learn: Learn) -> None:
    """One typed command and room change make a candidate, not an exit."""
    learn.send("climb  rope")
    learn.move(2)
    assert learn.pending() == [("1", "climb rope", "2")]
    assert not learn.added()


def test_two_sightings_add_the_exit(learn: Learn) -> None:
    """The same command from the same room to the same room twice adds the exit."""
    learn.send("climb rope")
    learn.move(2)
    learn.move(1)
    learn.send("climb rope")
    learn.move(2)
    assert learn.added() == [("1", "climb rope", "2", 1, None)]
    assert learn.pending() == []
    assert any(
        "learned custom exit 1 (climb rope) -> 2" in line
        for lines in learn.env.sent
        for line in lines
    )
    assert learn.env.fake.exits["1"][0]["dir"] == "climb rope"


def test_a_different_result_discards_the_candidate(learn: Learn) -> None:
    """A second sighting that ends in another room drops the candidate and adds nothing."""
    learn.send("pull lever")
    learn.move(2)
    learn.move(1)
    learn.send("pull lever")
    learn.move(3)
    assert learn.pending() == []
    assert not learn.added()


def test_internal_line_between_gives_nothing(learn: Learn) -> None:
    """A line the proxy sent between the command and the room change clears the watch."""
    learn.send("climb rope")
    learn.send("look", client=False)
    learn.move(2)
    assert learn.pending() == []


def test_another_client_line_replaces_the_watch(learn: Learn) -> None:
    """A direction typed after the command clears it; a later command replaces it."""
    learn.send("climb rope")
    learn.send("north")
    learn.move(2)
    assert learn.pending() == []
    learn.move(1)
    learn.send("climb rope")
    learn.send("pull lever")
    learn.move(2)
    assert learn.pending() == [("1", "pull lever", "2")]


def test_direction_and_ignored_commands_are_not_learned(learn: Learn) -> None:
    """Directions and MUD commands never start a watch."""
    for text in ("north", "n", "recall", "kill orc", "ca fireball", "cast"):
        learn.send(text)
        learn.move(2)
        learn.move(1)
    assert learn.pending() == []


def test_kept_command_is_learned(learn: Learn) -> None:
    """A MUD command in the keep list is learned."""
    learn.send("enter hole")
    learn.move(2)
    assert learn.pending() == [("1", "enter hole", "2")]


def test_timeout_between_gives_nothing(learn: Learn) -> None:
    """A room change after the window is no sighting."""
    learn.send("climb rope")
    learn.move(2, after=2.5)
    assert learn.pending() == []


def test_window_follows_the_setting(learn: Learn) -> None:
    """A longer window counts a later room change."""
    learn.env.fake.settings[SETTING_CEXIT_LEARN_WINDOW] = 5
    learn.send("climb rope")
    learn.move(2, after=4.0)
    assert learn.pending() == [("1", "climb rope", "2")]


def test_a_non_moving_command_gives_nothing(learn: Learn) -> None:
    """The same room does nothing, and the next room change after the window is no sighting."""
    learn.send("pray")
    learn.env.room_info(room(1))
    learn.move(2, after=5.0)
    assert learn.pending() == []


def test_off_setting_learns_nothing(learn: Learn) -> None:
    """With cexitlearn off a command starts no watch."""
    learn.env.fake.settings[SETTING_CEXIT_LEARN] = False
    learn.send("climb rope")
    learn.move(2)
    assert learn.pending() == []


@pytest.mark.parametrize("what", ["walking", "speedwalk", "grid", "pending", "held"])
def test_no_learning_while_walking(learn: Learn, what: str) -> None:
    """A walk, speedwalk, grid walk, recorded cexit or held walk keeps the plugin from learning."""
    if what == "walking":
        learn.env.fake.walk_state = {"state": "walking", "steps": [], "index": 0}
    elif what == "speedwalk":
        learn.plugin._speedwalk = object()  # type: ignore[assignment]
    elif what == "grid":
        learn.plugin._grid = object()  # type: ignore[assignment]
    elif what == "pending":
        learn.plugin._pending_cexit = ("1", "x", None, 1)
    else:
        learn.plugin._held_walk = ([], 1)
    learn.send("climb rope")
    assert not learn.plugin._learner.watching
    learn.plugin._learn_arrived("2")
    assert learn.pending() == []


def test_walk_starting_after_the_command_drops_it(learn: Learn) -> None:
    """A walk that begins between the command and the room change gives no sighting."""
    learn.send("climb rope")
    learn.env.fake.walk_state = {"state": "walking", "steps": [], "index": 0}
    learn.move(2)
    assert learn.pending() == []


def test_masked_and_telnet_lines(learn: Learn) -> None:
    """A masked line clears the watch; a telnet line leaves it alone."""
    learn.send("climb rope")
    learn.send("secret", mask_log=True)
    learn.move(2)
    assert learn.pending() == []
    learn.move(1)
    learn.send("climb rope")
    learn.send("\xff\xfb\x01", is_io=False)
    learn.move(2)
    assert learn.pending() == [("1", "climb rope", "2")]


def test_a_command_with_no_known_room_starts_nothing(learn: Learn) -> None:
    """With no current room there is nothing to learn from."""
    learn.plugin._current = None
    learn.send("climb rope")
    assert not learn.plugin._learner.watching


def test_a_hand_added_exit_is_never_changed(learn: Learn) -> None:
    """A room that has an exit with that name keeps it; nothing is recorded or added."""
    learn.env.fake.exits["1"] = [
        {"fromuid": "1", "dir": "climb rope", "touid": "4", "cost": 1, "requirement": None}
    ]
    for _ in range(2):
        learn.send("climb rope")
        learn.move(2)
        learn.move(1)
    assert learn.pending() == []
    assert not learn.added()
    assert learn.env.fake.exits["1"][0]["touid"] == "4"


def test_portal_use_before_the_room_change_is_skipped(learn: Learn) -> None:
    """A portal use reported first makes the next matching room change no sighting."""
    learn.send("enter portal")
    learn.use_portal("1", "2")
    learn.move(2)
    assert learn.pending() == []
    learn.move(1)
    learn.send("enter portal")
    learn.move(2)
    assert learn.pending() == [("1", "enter portal", "2")]


def test_portal_use_after_a_pending_sighting_drops_it(learn: Learn) -> None:
    """A portal use reported after the room change drops the candidate it made."""
    learn.send("enter portal")
    learn.move(2)
    assert learn.pending()
    learn.use_portal("1", "2")
    assert learn.pending() == []


def test_portal_use_after_the_confirming_sighting(learn: Learn) -> None:
    """The exit added by the confirming sighting is removed by a portal use right after."""
    learn.send("enter portal")
    learn.move(2)
    learn.move(1)
    learn.send("enter portal")
    learn.move(2)
    assert len(learn.added()) == 1
    learn.use_portal("1", "2")
    assert learn.env.fake.called(EXIT_REMOVE) == [("1", "enter portal")]
    assert learn.env.fake.exits["1"] == []


def test_unrelated_portal_use_leaves_a_sighting_alone(learn: Learn) -> None:
    """A portal use between other rooms does not undo the last sighting."""
    learn.send("climb rope")
    learn.move(2)
    learn.use_portal("3", "4")
    assert learn.pending() == [("1", "climb rope", "2")]


def test_stale_portal_skip_expires(learn: Learn) -> None:
    """A skip older than the window does not hide a later room change."""
    learn.use_portal("1", "2")
    learn.now += 30
    learn.send("climb rope")
    learn.move(2)
    assert learn.pending() == [("1", "climb rope", "2")]


def test_bad_portal_record_is_ignored(learn: Learn) -> None:
    """A portal use with no rooms changes nothing."""
    learn.env.fake.record = {"name": "a portal"}
    learn.plugin._eventcb_portal_used()
    assert learn.plugin._portal_skip is None


def test_disconnect_clears_the_watch(learn: Learn) -> None:
    """A disconnect forgets the watch, the skip and the last sighting."""
    learn.send("climb rope")
    learn.use_portal("1", "2")
    before = learn.plugin._portal_skip
    assert before is not None
    learn.plugin._eventcb_disconnect()
    assert not learn.plugin._learner.watching
    assert learn.plugin._portal_skip is None
    assert learn.plugin._last_sighting is None


def test_cancel_walk_clears_the_watch(learn: Learn) -> None:
    """Cancelling a walk drops the watch."""
    learn.send("climb rope")
    learn.plugin._cancel_walk()
    assert not learn.plugin._learner.watching


def test_pending_candidates_are_persisted(
    learn: Learn, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A candidate is on disk right away and a new plugin loads it."""
    learn.send("climb rope")
    learn.move(2)
    stored = json.loads((tmp_path / "cexitpending.txt").read_text())
    assert list(stored.values()) == [{"fromuid": "1", "command": "climb rope", "touid": "2"}]
    again = Learn(make(monkeypatch, tmp_path, {}), monkeypatch)
    assert again.pending() == [("1", "climb rope", "2")]
    again.send("climb rope")
    again.move(3)
    assert again.pending() == []


def test_cexitpending_lists_and_clears(learn: Learn, monkeypatch: pytest.MonkeyPatch) -> None:
    """The command lists the candidates, says when there are none and clears with -c."""
    tables: list[tuple[str, list[Sequence[str]]]] = []

    def table(
        title: str, columns: object, rows: Iterable[Sequence[str]], room_column: int | None = None
    ) -> list[str]:
        tables.append((title, list(rows)))
        return [title]

    monkeypatch.setattr(learn.plugin, "_text_table", table)
    learn.env.fake.args = {"clear": False}
    assert learn.plugin._command_cexitpending().message == ["No pending custom exits"]
    learn.send("climb rope")
    learn.move(2)
    result = learn.plugin._command_cexitpending()
    assert result.success
    assert tables == [("Mapper pending custom exits: 1", [("1", "climb rope", "2")])]
    learn.env.fake.args = {"clear": True}
    assert learn.plugin._command_cexitpending().message == [
        "Mapper: cleared 1 pending custom exits"
    ]
    assert learn.pending() == []


# unlearning a learned exit that lands somewhere else


def test_check_learned_rules() -> None:
    """Only an exit with a matching record can mismatch; a stale record is dropped."""
    learned: dict[str, Any] = {}
    sight = Sighting("10", "pull lever", "12")
    assert check_learned(learned, sight, "11") == SIGHT_KNOWN
    remember_learned(learned, Sighting("10", "pull lever", "11"))
    assert check_learned(learned, Sighting("10", "pull lever", "11"), "11") == SIGHT_KNOWN
    assert check_learned(learned, sight, "11") == SIGHT_MISMATCH
    assert learned
    assert check_learned(learned, sight, "13") == SIGHT_KNOWN
    assert learned == {}


def test_record_sighting_unreliable_is_never_learned() -> None:
    """A key in the unreliable container drops its candidate and returns unreliable."""
    pending: dict[str, Any] = {}
    sight = Sighting("10", "pull lever", "11")
    unreliable: dict[str, Any] = {
        sight.key: {"fromuid": "10", "command": "pull lever", "touid": "11", "landed": "12"}
    }
    record_sighting(pending, sight, False)
    assert pending
    assert record_sighting(pending, sight, False, unreliable) == SIGHT_UNRELIABLE
    assert pending == {}
    assert record_sighting(pending, sight, True, unreliable) == SIGHT_KNOWN
    assert unreliable_rows(unreliable) == [("10", "pull lever", "11", "12")]


def learned_exit(learn: Learn) -> None:
    """Learn `pull lever` from room 1 to room 2 by two sightings."""
    for _ in range(2):
        learn.send("pull lever")
        learn.move(2)
        learn.move(1)


def test_learned_exit_that_lands_elsewhere_is_removed(learn: Learn) -> None:
    """A learned exit followed by a landing in another room is removed and never relearned."""
    learned_exit(learn)
    assert [e["touid"] for e in learn.env.fake.exits["1"]] == ["2"]
    learn.send("pull lever")
    learn.move(3)
    assert learn.env.fake.exits["1"] == []
    assert learn.env.fake.called(EXIT_REMOVE) == [("1", "pull lever")]
    assert learn.plugin.cexit_learned == {}
    assert learn.plugin.cexit_unreliable["1|pull lever"] == {
        "fromuid": "1",
        "command": "pull lever",
        "touid": "2",
        "landed": "3",
    }
    assert any("removed learned custom exit" in x for lines in learn.env.sent for x in lines)
    learn.move(1)
    for target in (2, 2, 3):
        learn.send("pull lever")
        learn.move(target)
        learn.move(1)
    assert len(learn.added()) == 1
    assert learn.pending() == []


def test_learned_exit_with_the_same_landing_is_kept(learn: Learn) -> None:
    """The same landing leaves the exit and its record alone."""
    learned_exit(learn)
    learn.send("pull lever")
    learn.move(2)
    assert [e["touid"] for e in learn.env.fake.exits["1"]] == ["2"]
    assert not learn.env.fake.called(EXIT_REMOVE)
    assert "1|pull lever" in learn.plugin.cexit_learned
    assert learn.plugin.cexit_unreliable == {}


def test_hand_added_exit_is_not_removed_on_another_landing(learn: Learn) -> None:
    """An exit with no learned record stays, whatever the landing."""
    learn.env.fake.exits["1"] = [
        {"fromuid": "1", "dir": "pull lever", "touid": "4", "cost": 1, "requirement": None}
    ]
    learn.send("pull lever")
    learn.move(3)
    assert [e["touid"] for e in learn.env.fake.exits["1"]] == ["4"]
    assert not learn.env.fake.called(EXIT_REMOVE)
    assert learn.plugin.cexit_unreliable == {}


def test_hand_replaced_exit_is_not_removed(learn: Learn) -> None:
    """An exit replaced by hand (another touid than the record) is left; the record is dropped."""
    learned_exit(learn)
    learn.env.fake.exits["1"] = [
        {"fromuid": "1", "dir": "pull lever", "touid": "4", "cost": 1, "requirement": None}
    ]
    learn.send("pull lever")
    learn.move(3)
    assert [e["touid"] for e in learn.env.fake.exits["1"]] == ["4"]
    assert learn.plugin.cexit_learned == {}
    assert learn.plugin.cexit_unreliable == {}


def test_cexitdel_and_hand_add_drop_the_learned_record(learn: Learn) -> None:
    """Deleting or re-adding the exit by hand makes it no learned exit any more."""
    learned_exit(learn)
    for uid in ("1", "3"):
        learn.env.fake.rooms[uid] = {"uid": uid, "name": "Room", "area": "made"}
    learn.env.fake.current = "1"
    learn.env.fake.args = {"command": ["pull", "lever"]}
    assert learn.plugin._command_cexitdel().success
    assert learn.plugin.cexit_learned == {}
    learned_exit(learn)
    assert learn.plugin.cexit_learned
    learn.env.fake.args = {"command": ["pull", "lever"], "touid": "3", "fromuid": "1"}
    assert learn.plugin._command_cexit().success
    assert learn.plugin.cexit_learned == {}


def test_portal_use_after_a_mismatch_restores_the_exit(learn: Learn) -> None:
    """A portal use that explains the landing puts the removed exit back as it was."""
    learned_exit(learn)
    before = dict(learn.env.fake.exits["1"][0])
    learn.send("pull lever")
    learn.move(3)
    assert learn.env.fake.exits["1"] == []
    learn.use_portal("1", "3")
    assert learn.env.fake.exits["1"] == [before]
    assert "1|pull lever" in learn.plugin.cexit_learned
    assert learn.plugin.cexit_unreliable == {}


def test_portal_use_before_the_landing_never_mismatches(learn: Learn) -> None:
    """A portal use reported first makes the room change no sighting at all."""
    learned_exit(learn)
    learn.send("pull lever")
    learn.use_portal("1", "3")
    learn.move(3)
    assert [e["touid"] for e in learn.env.fake.exits["1"]] == ["2"]
    assert learn.plugin.cexit_unreliable == {}


@pytest.mark.parametrize("what", ["walking", "speedwalk", "grid", "pending", "held"])
def test_moves_that_are_not_typed_commands_never_mismatch(learn: Learn, what: str) -> None:
    """A walk, speedwalk, grid walk, recorded cexit or held walk never unlearns an exit."""
    learned_exit(learn)
    if what == "walking":
        learn.env.fake.walk_state = {"state": "walking", "steps": [], "index": 0}
    elif what == "speedwalk":
        learn.plugin._speedwalk = object()  # type: ignore[assignment]
    elif what == "grid":
        learn.plugin._grid = object()  # type: ignore[assignment]
    elif what == "pending":
        learn.plugin._pending_cexit = ("1", "x", None, 1)
    else:
        learn.plugin._held_walk = ([], 1)
    learn.send("pull lever")
    learn.plugin._learn_arrived("3")
    kept = [e["touid"] for e in learn.env.fake.exits["1"] if e["dir"] == "pull lever"]
    assert kept == ["2"]
    assert not learn.env.fake.called(EXIT_REMOVE)
    assert learn.plugin.cexit_unreliable == {}


def test_other_lines_and_a_late_landing_never_mismatch(learn: Learn) -> None:
    """A proxy line, a masked line, or a landing after the window leaves the exit alone."""
    learned_exit(learn)
    learn.send("pull lever")
    learn.send("look", client=False)
    learn.move(3)
    learn.move(1)
    learn.send("pull lever")
    learn.send("secret", mask_log=True)
    learn.move(3)
    learn.move(1)
    learn.send("pull lever")
    learn.move(3, after=30)
    assert [e["touid"] for e in learn.env.fake.exits["1"]] == ["2"]
    assert learn.plugin.cexit_unreliable == {}


def test_learned_and_unreliable_are_persisted(
    learn: Learn, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Both records are on disk and a new plugin loads them."""
    learned_exit(learn)
    stored = json.loads((tmp_path / "cexitlearned.txt").read_text())
    assert list(stored.values()) == [{"fromuid": "1", "command": "pull lever", "touid": "2"}]
    learn.send("pull lever")
    learn.move(3)
    stored = json.loads((tmp_path / "cexitunreliable.txt").read_text())
    assert next(iter(stored.values()))["landed"] == "3"
    assert json.loads((tmp_path / "cexitlearned.txt").read_text()) == {}
    again = Learn(make(monkeypatch, tmp_path, {}), monkeypatch)
    assert "1|pull lever" in again.plugin.cexit_unreliable


def test_disconnect_clears_the_last_removed(learn: Learn) -> None:
    """A disconnect forgets the exit the last mismatch removed."""
    learned_exit(learn)
    learn.send("pull lever")
    learn.move(3)
    assert learn.plugin._last_removed is not None
    learn.plugin._eventcb_disconnect()
    assert learn.plugin._last_removed is None


def test_cexitpending_unreliable_lists_and_clears(
    learn: Learn, monkeypatch: pytest.MonkeyPatch
) -> None:
    """-u lists the commands given up on, says when none, and -u -c clears them."""
    tables: list[tuple[str, list[Sequence[str]]]] = []

    def table(
        title: str, columns: object, rows: Iterable[Sequence[str]], room_column: int | None = None
    ) -> list[str]:
        tables.append((title, list(rows)))
        return [title]

    monkeypatch.setattr(learn.plugin, "_text_table", table)
    learn.env.fake.args = {"unreliable": True, "clear": False}
    assert learn.plugin._command_cexitpending().message == ["No unreliable custom exits"]
    learned_exit(learn)
    learn.send("pull lever")
    learn.move(3)
    assert learn.plugin._command_cexitpending().success
    assert tables == [("Mapper unreliable custom exits: 1", [("1", "pull lever", "2", "3")])]
    learn.env.fake.args = {"unreliable": True, "clear": True}
    assert learn.plugin._command_cexitpending().message == [
        "Mapper: cleared 1 unreliable custom exits"
    ]
    assert learn.plugin.cexit_unreliable == {}
