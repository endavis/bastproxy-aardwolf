"""Tests for the pure helpers of the iceage plugin."""

import re

import pytest

from aardwolf.iceage.libs import (
    EVENTS,
    ICEAGE_REGEX,
    PASSED_REGEX,
    REBOOT_REGEX,
    SUFFIX_ICEAGE,
    SUFFIX_PASSED,
    SUFFIX_REBOOT,
    TRIGGERS,
    minutes,
)

ICEAGE = "INFO: An Ice Age Approaches - 5 minutes - See 'help iceage'."
ICEAGE_ONE = "INFO: An Ice Age Approaches - 1 minute - See 'help iceage'."
COUNTDOWN = "    << WARNING: An Ice Age Approaches - 5 minutes. See 'Help Ice Age' >>"
COUNTDOWN_ONE = "    << WARNING: An Ice Age Approaches - 1 minute. See 'Help Ice Age' >>"
PASSED = "        << As the ice age passes, life starts to return to normal. >>"
REBOOT = "INFO: Aardwolf will Reboot in 3 minutes."
REBOOT_REASON = "INFO: Aardwolf will reboot for a code update in 10 minutes."


def found(regex: str, line: str) -> dict[str, str]:
    """Return the groups a regex extracts from a line."""
    match = re.match(regex, line)
    assert match is not None, line
    return match.groupdict()


def test_iceage_regex_matches_plural_and_singular() -> None:
    """The Ice Age line gives the minutes as a named group."""
    assert found(ICEAGE_REGEX, ICEAGE) == {"minutes": "5"}
    assert found(ICEAGE_REGEX, ICEAGE_ONE) == {"minutes": "1"}


def test_iceage_regex_matches_current_wording() -> None:
    """The current countdown wording still gives the minutes."""
    assert found(ICEAGE_REGEX, COUNTDOWN) == {"minutes": "5"}
    assert found(ICEAGE_REGEX, COUNTDOWN_ONE) == {"minutes": "1"}


def test_passed_regex_matches_the_real_line() -> None:
    """The line that ends an Ice Age matches, with leading and trailing spaces, no groups."""
    assert found(PASSED_REGEX, PASSED) == {}
    assert found(PASSED_REGEX, PASSED + "  ") == {}


@pytest.mark.parametrize(
    "line",
    [
        "**      As the ice age passes, life starts to return to normal.      **",
        "Bast chats, '" + PASSED.strip() + "'",
        "[Chat] Bast: " + PASSED.strip(),
        PASSED.strip() + " and more",
        "        << As the ice age passes, life starts to return to normal >>",
        "        << As the ice age passes, life starts to return to normal. >",
        "        << As the ice age passes, life starts to return to normal.",
        "        << As the ice age passes, life starts to return to normalX >>",
        "You kill a rat.",
    ],
)
def test_passed_regex_non_matches(line: str) -> None:
    """The original wording, a quote on a channel and a truncated line do not match."""
    assert re.match(PASSED_REGEX, line) is None


def test_reboot_regex_gives_minutes_not_the_reason() -> None:
    """The old regex's first group was the reason; the named group is the number."""
    assert found(REBOOT_REGEX, REBOOT) == {"minutes": "3"}
    assert found(REBOOT_REGEX, REBOOT_REASON) == {"minutes": "10"}


@pytest.mark.parametrize(
    ("regex", "line"),
    [
        (ICEAGE_REGEX, "An Ice Age Approaches - 5 minutes"),
        (ICEAGE_REGEX, "INFO: An Ice Age Approaches -  minutes - See 'help iceage'."),
        (REBOOT_REGEX, "Aardwolf will reboot in 3 minutes"),
        (REBOOT_REGEX, "INFO: Aardwolf will Reboot in  minutes."),
        (ICEAGE_REGEX, "You kill a rat."),
        (REBOOT_REGEX, "You kill a rat."),
    ],
)
def test_non_matches(regex: str, line: str) -> None:
    """No prefix, an empty number and unrelated lines do not match."""
    assert re.match(regex, line) is None


@pytest.mark.parametrize(("value", "expected"), [(0, 0), (5, 5)])
def test_minutes_accepts_ints(value: int, expected: int) -> None:
    """A non-negative int is returned."""
    assert minutes(value) == expected


@pytest.mark.parametrize("value", [True, False, -1, "5", None, 1.5])
def test_minutes_rejects_others(value: object) -> None:
    """Bools, negatives, strings, None and floats give None."""
    assert minutes(value) is None


def test_events_cover_triggers_and_describe_minutes() -> None:
    """Every trigger event is declared and describes exactly the minutes key."""
    assert {spec.event for spec in TRIGGERS} == {SUFFIX_ICEAGE, SUFFIX_REBOOT, SUFFIX_PASSED}
    assert set(EVENTS) == {SUFFIX_ICEAGE, SUFFIX_REBOOT, SUFFIX_PASSED}
    for suffix, info in EVENTS.items():
        expected = set() if suffix == SUFFIX_PASSED else {"minutes"}
        assert set(info["arg_descriptions"]) == expected
        assert info["description"]
    assert {spec.event for spec in TRIGGERS if not spec.has_minutes} == {SUFFIX_PASSED}


def test_event_names() -> None:
    """The event suffixes are the documented literals."""
    assert SUFFIX_ICEAGE == "iceage"
    assert SUFFIX_REBOOT == "reboot"
    assert SUFFIX_PASSED == "passed"
