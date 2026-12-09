"""Tests for the setupchar plugin helpers."""

import pytest

from aardwolf.setupchar.libs import (
    DEFAULT_SKILL,
    SETTING_GROUP,
    SETTING_SKILL,
    dtrack_command,
    group_command,
)


def test_constants() -> None:
    """The setting names and the default skill."""
    assert SETTING_SKILL == "skill"
    assert SETTING_GROUP == "group"
    assert DEFAULT_SKILL == "backstab"


def test_dtrack_command() -> None:
    """The skill is stripped and put in the command."""
    assert dtrack_command("backstab") == "dtrack skill backstab"
    assert dtrack_command("  hide ") == "dtrack skill hide"


@pytest.mark.parametrize("skill", ["", "   ", None, 5])
def test_dtrack_command_without_a_skill(skill: object) -> None:
    """An empty or non-str skill gives no command."""
    assert dtrack_command(skill) is None


def test_group_command() -> None:
    """The name is stripped and put in the command."""
    assert group_command("Testchar") == "group create Testchar! private"
    assert group_command("  Testchar\n") == "group create Testchar! private"


@pytest.mark.parametrize("name", ["", "  ", None, 5, ["Testchar"]])
def test_group_command_without_a_name(name: object) -> None:
    """An empty or non-str name gives no command."""
    assert group_command(name) is None
