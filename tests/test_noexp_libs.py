"""Tests for the pure helpers of the noexp plugin."""

import itertools
import re

import pytest

from aardwolf.noexp.libs import (
    EVENTS,
    TRIGGERS,
    should_send_on_campaign,
    should_send_on_level,
)

SPECS = {spec.name: spec for spec in TRIGGERS}
ON_MSG = "You will no longer receive experience. Happy questing!"
ON_SET = "You have set your character to receive no experience points!"
OFF_MSG = "You will now receive experience. Happy leveling!"


def matching(line: str) -> set[str]:
    """Return the names of the triggers that match a line."""
    return {spec.name for spec in TRIGGERS if re.match(spec.regex, line)}


@pytest.mark.parametrize(
    ("line", "name", "state"),
    [(ON_MSG, "noexp_on_msg", True), (ON_SET, "noexp_on_set", True), (OFF_MSG, "noexp_off", False)],
)
def test_each_line_matches_only_its_trigger(line: str, name: str, state: bool) -> None:
    """Each MUD line matches one trigger, which sets the state it names."""
    assert matching(line) == {name}
    assert SPECS[name].noexp is state


@pytest.mark.parametrize(
    "line",
    [
        "",
        "You will no longer receive experience.",
        ON_MSG + " ",
        ON_MSG.replace(" ", "  ", 1),
        "A mob says '" + ON_MSG + "'",
        OFF_MSG.replace("now", "not"),
        ON_SET[:-1],
        ON_MSG.replace("questing!", "questingX"),
    ],
)
def test_near_misses_match_nothing(line: str) -> None:
    """A line that differs, even slightly, matches no trigger."""
    assert matching(line) == set()


def test_there_are_three_triggers() -> None:
    """Two lines turn noexp on, one turns it off."""
    assert [spec.noexp for spec in TRIGGERS] == [True, True, False]


@pytest.mark.parametrize(
    ("auto", "kind", "noexp", "pending"),
    list(
        itertools.product([True, False], ["level", "pup", None], [True, False, None], [True, False])
    ),
)
def test_should_send_on_level(auto: bool, kind: object, noexp: bool | None, pending: bool) -> None:
    """Only auto on, a level, noexp known off and nothing pending sends."""
    expected = auto and kind == "level" and noexp is False and not pending
    assert should_send_on_level(auto, kind, noexp, pending) is expected


@pytest.mark.parametrize(
    ("auto", "noexp", "byauto", "pending"),
    list(itertools.product([True, False], [True, False, None], [True, False], [True, False])),
)
def test_should_send_on_campaign(
    auto: bool, noexp: bool | None, byauto: bool, pending: bool
) -> None:
    """Only auto on, noexp known on, set by auto and nothing pending sends."""
    expected = auto and noexp is True and byauto and not pending
    assert should_send_on_campaign(auto, noexp, byauto, pending) is expected


def test_the_two_helpers_send_in_exactly_one_case_each() -> None:
    """Spot check the single sending case of each helper."""
    assert should_send_on_level(True, "level", False, False) is True
    assert should_send_on_campaign(True, True, True, False) is True


def test_event_descriptions() -> None:
    """The one event describes its payload."""
    assert set(EVENTS) == {"changed"}
    assert set(EVENTS["changed"]["arg_descriptions"]) == {"noexp"}
