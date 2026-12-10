"""Tests for the pure helpers of the Aardwolf daily plugin."""

import re
import time
from typing import Any

import pytest

from aardwolf.daily.libs import (
    ACTIVE_STATE,
    BLESSING_WAIT,
    EVENTS,
    LEFT_REGEX,
    LEVEL_USED_REGEX,
    MAX_TABLE_LINES,
    READY_REGEX,
    SUFFIX_AVAILABLE,
    TABLE_REGEX,
    TIME_FORMAT,
    TOOK_REGEX,
    TRIGGERS,
    WAIT_REGEX,
    BlessingReader,
    BlessingReward,
    BlessingRow,
    active_lines,
    is_active_state,
    next_message,
    parse_left,
    parse_reward,
    parse_row,
    parse_wait,
    remaining_update,
    reward_text,
)


@pytest.mark.parametrize(
    ("text", "seconds"),
    [
        ("3 hours, 5 minutes and 7 seconds", 3 * 3600 + 5 * 60 + 7),
        ("1 hour, 1 minute and 1 second", 3661),
        ("5 minutes and 7 seconds", 307),
        ("45 seconds", 45),
        ("1 second", 1),
        ("2 hours and 10 seconds", 7210),
        ("2 hours", 7200),
        ("0 seconds", 0),
        ("0 hours, 0 minutes and 0 seconds", 0),
    ],
)
def test_parse_wait_shapes(text: str, seconds: int) -> None:
    """The old three shapes and the shapes with a unit missing are read."""
    assert parse_wait(text) == seconds


@pytest.mark.parametrize(
    "text",
    [
        "",
        "soon",
        "hours",
        " minutes",
        "5 hourss",
        "5 fortnights",
        "1 hour, 1 hour",
        "5",
        "-5 seconds",
        None,
        5,
        b"5 seconds",
        ["5 seconds"],
    ],
)
def test_parse_wait_rejects_bad_input(text: object) -> None:
    """Bad text, a repeated unit and a non-str give None."""
    assert parse_wait(text) is None


def test_wait_regex_reads_the_whole_line() -> None:
    """The wait regex captures the wait and needs the escaped final period."""
    line = "You can receive a new daily blessing in 2 hours, 3 minutes and 4 seconds."
    found = re.match(WAIT_REGEX, line)
    assert found is not None
    assert parse_wait(found["wait"]) == 2 * 3600 + 3 * 60 + 4
    assert re.match(WAIT_REGEX, line[:-1] + "X") is None
    assert re.match(WAIT_REGEX, "You can receive a new daily blessing in .") is None


def test_ready_and_took_regexes_escape_the_period() -> None:
    """The two fixed lines match and a period wildcard does not."""
    assert re.match(READY_REGEX, "You are ready to receive a new daily blessing.")
    assert not re.match(READY_REGEX, "You are ready to receive a new daily blessingX")
    assert re.match(TOOK_REGEX, "You bow your head to Ayla and receive your daily blessing.")
    assert not re.match(TOOK_REGEX, "You bow your head to Ayla and receive your daily blessingX")


def test_triggers_have_unique_names() -> None:
    """Six triggers with distinct names."""
    assert len({spec.name for spec in TRIGGERS}) == len(TRIGGERS) == 6


@pytest.mark.parametrize(
    ("state", "expected"),
    [(ACTIVE_STATE, True), (3.0, True), (True, False), (1, False), (None, False), ("3", False)],
)
def test_is_active_state(state: object, expected: bool) -> None:
    """Only the active state number counts, never a bool."""
    assert is_active_state(state) is expected


def test_next_message_branches() -> None:
    """Ready wins, then nothing known, then the time."""
    when = 1_700_000_000.0
    shown = time.strftime(TIME_FORMAT, time.localtime(when))
    assert next_message(when, False) == f"Your next daily is at: {shown}"
    assert next_message(None, False) == "Please type daily to update plugin"
    assert next_message(None, True) == "Your daily blessing is ready"
    assert next_message(when, True) == "Your daily blessing is ready"


def test_event_is_declared() -> None:
    """The available event has a description."""
    assert set(EVENTS) == {SUFFIX_AVAILABLE, "received"}
    assert SUFFIX_AVAILABLE == "available"
    assert EVENTS[SUFFIX_AVAILABLE]["description"]


def test_next_message_time_format_parameter() -> None:
    """The time is shown in the format given, the module constant by default."""
    when = 86400.0
    assert next_message(when, False, "%Y") == "Your next daily is at: " + time.strftime(
        "%Y", time.localtime(when)
    )
    assert next_message(when, False) == next_message(when, False, TIME_FORMAT)


TABLE_HEADER = "You have the following daily blessings active:"
COLUMNS = "Blessing                                                       Time Left"
DASHES = "-------------------------------------------------------------- ----------------"


def test_blessing_wait_is_23_hours() -> None:
    """The wait is 23 hours, as the logged timing shows."""
    assert BLESSING_WAIT == 23 * 3600


@pytest.mark.parametrize(
    ("text", "seconds"),
    [("18:00:00", 64800), ("0:00:01", 1), ("100:01:01", 360061), (" 18:00:00 ", 64800)],
)
def test_parse_left(text: str, seconds: int) -> None:
    """A time left is read as seconds."""
    assert parse_left(text) == seconds


@pytest.mark.parametrize("text", ["", "18:00", "18:0:00", "soon", None, 5])
def test_parse_left_rejects_bad_input(text: object) -> None:
    """A bad time left gives None."""
    assert parse_left(text) is None


@pytest.mark.parametrize(
    ("text", "kind", "count"),
    [
        ("Next 73 mobs killed will reward double experience", "expkills", 73),
        ("Next mob killed will reward double experience", "expkills", 1),
        ("Next 2 quests completed will reward double quest points", "quests", 2),
        ("Next quest completed will reward double quest points", "quests", 1),
        ("Next 66 mobs killed will reward bonus gold", "goldkills", 66),
        ("Next 6 regular levels or powerups will add bonus trains", "leveltrains", 6),
        ("2 instant levels or powerups. Type 'level up' to use.", "instantlevel", 2),
        ("Instant level or powerup. Type 'level up' to use.", "instantlevel", 1),
        ("Next campaign requested will include a trivia point reward", "cptrivia", None),
        ("Something new and unheard of", "unknown", None),
    ],
)
def test_parse_row_kinds(text: str, kind: str, count: int | None) -> None:
    """Each row text gives its kind and count; an unknown text is kept whole."""
    row = parse_row(f"{text}              18:00:00      ")
    assert row == BlessingRow(kind, text, count, 64800)


@pytest.mark.parametrize(
    "text", ["", COLUMNS, DASHES, "You received your last daily blessing at 26 Nov 2026 16:33:38."]
)
def test_parse_row_rejects_other_lines(text: str) -> None:
    """A line without a time left at its end is no row."""
    assert parse_row(text) is None


@pytest.mark.parametrize(
    ("what", "kind", "text", "amount"),
    [
        ("420,000 additional gold.", "gold", "420,000 additional gold", 420000),
        ("1 bonus training session.", "trains", "1 bonus training session", 1),
        ("3 bonus training sessions.", "trains", "3 bonus training sessions", 3),
        ("a free point of instinct in scorpion strike.", "instinct", "scorpion strike", 1),
        ("a trivia point!", "trivia", "a trivia point", 1),
        ("8 free Aardwolf lottery tickets.", "lottery", "8 free Aardwolf lottery tickets", 8),
        ("a Daily Blessing Area Reset Token.", "other", "a Daily Blessing Area Reset Token", None),
    ],
)
def test_parse_reward(what: str, kind: str, text: str, amount: int | None) -> None:
    """Each reward line gives its kind, text and amount."""
    assert parse_reward(f"Ayla blesses you with {what}") == BlessingReward(kind, text, amount)


def test_parse_reward_ignores_other_lines() -> None:
    """A line that is not an Ayla reward gives None."""
    assert parse_reward("You get a trivia point") is None
    assert parse_reward("") is None


def test_reward_text() -> None:
    """The words for a reward follow its kind."""
    assert reward_text("gold", "420,000 additional gold", 420000) == "420,000 gold"
    assert reward_text("trains", "x", 1) == "1 bonus training session"
    assert reward_text("trains", "x", 2) == "2 bonus training sessions"
    assert (
        reward_text("instinct", "scorpion strike", 1)
        == "a free point of instinct in scorpion strike"
    )
    assert reward_text("lottery", "x", 8) == "8 free lottery tickets"
    assert reward_text("other", "a token", None) == "a token"


def _read(*lines: str, received: bool = True) -> tuple[BlessingReader, list[bool]]:
    """Feed lines to a reader and return it with what each feed returned."""
    reader = BlessingReader()
    reader.start(received)
    return reader, [reader.feed(line) for line in lines]


def test_reader_2026_11_26_table() -> None:
    """The four rows, one of them uncounted, end with the blank line."""
    reader, ended = _read(
        TABLE_HEADER,
        COLUMNS,
        DASHES,
        "Next 83 mobs killed will reward double experience              18:00:00",
        "Next 2 quests completed will reward double quest points        18:00:00  ",
        "Next 66 mobs killed will reward bonus gold                     18:00:00",
        "Instant level or powerup. Type 'level up' to use.              18:00:00",
        "",
    )
    assert ended == [False] * 7 + [True]
    assert [(r.kind, r.number) for r in reader.rows] == [
        ("expkills", 83),
        ("quests", 2),
        ("goldkills", 66),
        ("instantlevel", 1),
    ]
    assert reader.rewards == []
    assert reader.received is True


def test_reader_2026_11_30_table_with_tags_and_item() -> None:
    """Tag lines are skipped and the item reward is kept as other."""
    reader, ended = _read(
        TABLE_HEADER,
        COLUMNS,
        DASHES,
        "Next campaign requested will include a trivia point reward     18:00:00",
        "2 instant levels or powerups. Type 'level up' to use.          18:00:00",
        "Ayla blesses you with 10 free Aardwolf lottery tickets.",
        "{invitem}3992272104,NK,Daily Blessing Area Reset Token,1,6,1,-1,-1",
        "{invmon}4,3992272104,-1,-1",
        "Ayla blesses you with a Daily Blessing Area Reset Token.",
        "",
    )
    assert ended[-1] is True
    assert not any(ended[:-1])
    assert [r.kind for r in reader.rows] == ["cptrivia", "instantlevel"]
    assert [(r.kind, r.amount) for r in reader.rewards] == [("lottery", 10), ("other", None)]


def test_reader_ends_at_blank_then_prompt() -> None:
    """The blank line ends the read, so the prompt after it is never part of it."""
    reader, ended = _read(
        TABLE_HEADER,
        DASHES,
        "Next 65 mobs killed will reward double experience              18:00:00",
        "Ayla blesses you with 420,000 additional gold.",
        "Ayla blesses you with a free point of instinct in scorpion strike.",
        "",
        "<prompt>",
    )
    assert ended == [False] * 5 + [True, False]
    assert len(reader.rewards) == 2


def test_reader_prompt_ends_the_read() -> None:
    """A prompt ends the read, with or without a table."""
    reader = BlessingReader()
    reader.start()
    assert reader.feed(TABLE_HEADER) is False
    assert reader.feed("<prompt>", True) is True
    assert reader.active is False


def test_reader_daily_reply_ends_at_the_status_line() -> None:
    """The ``daily`` reply ends at the line after the table, which is never parsed."""
    reader, ended = _read(
        TABLE_HEADER,
        COLUMNS,
        DASHES,
        "Next quest completed will reward double quest points           17:12:00",
        "You received your last daily blessing at 26 Nov 2026 16:33:38.",
    )
    assert ended == [False] * 4 + [True]
    assert [(r.kind, r.number) for r in reader.rows] == [("quests", 1)]


def test_reader_blank_before_the_table_is_not_an_end() -> None:
    """A blank line right after the header does not end the read."""
    reader, ended = _read(
        TABLE_HEADER,
        "",
        COLUMNS,
        DASHES,
        "Next 5 mobs killed will reward double experience               01:00:00",
        "",
    )
    assert ended == [False] * 5 + [True]
    assert len(reader.rows) == 1


def test_reader_gives_up_after_the_line_cap() -> None:
    """A read that never ends stops at the cap."""
    reader = BlessingReader()
    reader.start()
    results = [reader.feed("{tag}") for _ in range(MAX_TABLE_LINES + 1)]
    assert results[:-1] == [False] * MAX_TABLE_LINES
    assert results[-1] is True


def test_reader_ignores_lines_when_not_started_or_done() -> None:
    """A reader that was not started, or has ended, takes nothing."""
    reader = BlessingReader()
    assert reader.feed("anything") is False
    reader.start()
    assert reader.feed("anything else") is True
    assert reader.feed("Next 5 mobs killed will reward double experience   01:00:00") is False
    assert reader.rows == []


def test_reader_start_forgets_the_last_read() -> None:
    """Starting again clears the rows and rewards."""
    reader, _ = _read(DASHES, "Next 5 mobs killed will reward double experience   01:00:00")
    reader.start()
    assert reader.rows == []
    assert reader.received is False


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("You have 72 daily blessing bonus experience kills remaining.", ("expkills", 72)),
        (
            "Daily bonus exp not used. You have 80 bonus experience kills remaining.",
            ("expkills", 80),
        ),
        ("You have 1 daily blessing bonus experience kill remaining.", ("expkills", 1)),
        ("You have 40 daily blessing bonus gold kills remaining.", ("goldkills", 40)),
        ("You have 2 daily blessing bonus quests remaining.", ("quests", 2)),
        ("You have 1 daily blessing bonus quest remaining.", ("quests", 1)),
        ("You have no daily blessing bonus quests remaining.", ("quests", 0)),
    ],
)
def test_remaining_update(line: str, expected: tuple[str, int]) -> None:
    """Each remaining line gives its kind and count; the NOEXP form gives the count it reports."""
    assert remaining_update(line) == expected


NOT_DAILY = [
    "Double experience for 10 minutes courtesy of Someone's daily blessing.",
    "For the next 15 minutes experience is doubled in honor of the new superhero.",
    "You don't receive 40 bonus experience points in honor of Someone reaching superhero.",
    "INFO: 5 minutes of bonus experience remaining.",
    "INFO: 1 minute of bonus experience remaining.",
    "INFO: Bonus experience has now expired.",
    "Someone bows his head towards Ayla and receives his daily blessing.",
    "Someone bows her head towards Ayla and receives her daily blessing.",
    "Someone bows his head towards Bob and receives his daily blessing.",
    "You receive 40 bonus experience points from your daily blessing.",
    "You don't receive 40 bonus experience points from your daily blessing.",
    "Your daily blessing added 100 gold to the corpse.",
    "You receive 5 bonus quest points from your daily blessing.",
]


@pytest.mark.parametrize("line", NOT_DAILY)
def test_other_lines_match_no_blessing_regex(line: str) -> None:
    """Other players' blessings and similar lines match none of the daily regexes."""
    for regex in (TOOK_REGEX, TABLE_REGEX, LEFT_REGEX, LEVEL_USED_REGEX):
        assert not re.match(regex, line)
    assert remaining_update(line) is None


def test_table_and_level_used_regexes() -> None:
    """The table header and the free level line match."""
    assert re.match(TABLE_REGEX, TABLE_HEADER)
    assert re.match(LEVEL_USED_REGEX, "You have used your daily blessing free level.")


def test_active_lines() -> None:
    """The command lines show each row with its count and time left, and the rewards."""
    now = 1000.0
    active: list[dict[str, Any]] = [
        {"kind": "expkills", "text": "t", "count": 70, "expires": now + 3661},
        {"kind": "cptrivia", "text": "t", "count": None, "expires": now + 10},
        {"kind": "unknown", "text": "A strange boon", "count": None, "expires": now - 5},
    ]
    rewards: list[dict[str, Any]] = [
        {"kind": "gold", "text": "420,000 additional gold", "amount": 420000}
    ]
    assert active_lines(active, rewards, now) == [
        "Active daily blessings:",
        "  Double experience kills: 70 (1:01:01 left)",
        "  Campaign trivia point (0:00:10 left)",
        "  A strange boon (0:00:00 left)",
        "The last blessing also gave:",
        "  420,000 gold",
    ]
    assert active_lines([], [], now) == ["No daily blessing is active"]
