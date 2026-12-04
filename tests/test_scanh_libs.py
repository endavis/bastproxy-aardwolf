"""Tests for the pure helpers of the scan highlight plugin."""

import pytest

from aardwolf.scanh.libs import (
    SETTINGS,
    SOURCES,
    area_name_set,
    highlight,
    matching_sources,
    mob_names,
    mob_targets,
    name_ends_line,
    normalise,
    room_area_uids,
    targets_in_area,
)


@pytest.mark.parametrize(
    ("line", "name"),
    [
        ("     - a big rat", "a big rat"),
        ("a big rat", "a big rat"),
        ("     - A Big Rat   ", "a big rat"),
        ("   (Hostile) a big rat", "a big rat"),
        ("    rat", "rat"),
    ],
)
def test_name_ends_line_matches(line: str, name: str) -> None:
    """The line ends with the name, which follows the start or a non-letter."""
    assert name_ends_line(line, name)


@pytest.mark.parametrize(
    ("line", "name"),
    [
        ("   - pirat", "rat"),
        ("   - a big rat is here", "a big rat"),
        ("   - a big rat", ""),
        ("   - a big rat", "  "),
        ("   - a big cat", "rat"),
    ],
)
def test_name_ends_line_no_match(line: str, name: str) -> None:
    """A name inside a word, in the middle or empty never matches (bug 1)."""
    assert not name_ends_line(line, name)


@pytest.mark.parametrize(
    ("line", "name"),
    [
        ("(Invis) (Hostile) a big rat", "a big rat"),
        ("     - [Sanc] a big rat", "a big rat"),
        ("  - (Invis) [Sanc] a big rat  ", "A Big Rat"),
    ],
)
def test_name_ends_line_matches_flag_groups(line: str, name: str) -> None:
    """Dashes and flag groups before the name do not stop a match."""
    assert name_ends_line(line, name)


@pytest.mark.parametrize(
    ("line", "name"),
    [
        ("- baby paul bunyan", "paul bunyan"),
        ("     - Baby Paul Bunyan", "Paul Bunyan"),
        ("(Hostile) baby a big rat", "a big rat"),
        ("[Sanc] the big rat", "big rat"),
    ],
)
def test_name_ends_line_no_match_longer_name(line: str, name: str) -> None:
    """A longer name that ends with the target is not the target (#283)."""
    assert not name_ends_line(line, name)


def test_matching_sources_in_fixed_order() -> None:
    """Every matching source is returned in CP, GQ, Quest order (bug 2)."""
    targets = {"quest": ["a rat"], "gq": ["a rat"], "cp": ["a rat"]}
    assert [s.key for s in matching_sources("  - a rat", targets)] == ["cp", "gq", "quest"]
    two = {"quest": ["a rat"], "cp": ["a rat"]}
    assert [s.key for s in matching_sources("  - a rat", two)] == ["cp", "quest"]


def test_matching_sources_none() -> None:
    """No targets, or no match, returns nothing."""
    assert matching_sources("  - a rat", {}) == []
    assert matching_sources("  - a rat", {"cp": ["a cat"]}) == []


def test_mob_names() -> None:
    """Names come from nocolorname, then name, lower-cased; junk is skipped."""
    mobs = [
        {"nocolorname": "A Big Rat", "name": "@Ra Big Rat"},
        {"name": "  A Cat "},
        {"name": ""},
        {"nocolorname": "", "name": ""},
        "not a dict",
        None,
    ]
    assert mob_names(mobs) == ["a big rat", "a cat"]
    assert mob_names(None) == []
    assert mob_names("a rat") == []


def test_highlight_one_source() -> None:
    """One source gives its tag."""
    assert highlight(" - a rat", SOURCES[:1], "@x0", "@z14") == "@x0@z14 - a rat - (CP)@x"


def test_highlight_two_sources() -> None:
    """Two sources give both tags with the colours passed in."""
    sources = [SOURCES[0], SOURCES[2]]
    assert highlight(" - a rat", sources, "@x0", "@z14") == "@x0@z14 - a rat - (CP) (Quest)@x"


def test_settings() -> None:
    """The six colour settings keep their names and defaults, and text help says text (bug 5)."""
    defaults = {name: default for name, default, _ in SETTINGS}
    assert defaults == {
        "cpbackcolor": "@z14",
        "gqbackcolor": "@z9",
        "questbackcolor": "@z13",
        "cptextcolor": "@x0",
        "gqtextcolor": "@x0",
        "questtextcolor": "@x0",
    }
    for name, _, help_text in SETTINGS:
        word = "text" if name.endswith("textcolor") else "background"
        assert f"the {word} color for" in help_text


def test_normalise() -> None:
    """Text is stripped and case-folded; None is empty."""
    assert normalise("  Rat WARREN ") == "rat warren"
    assert normalise(None) == ""
    assert normalise(12) == "12"


def test_mob_targets() -> None:
    """Names and normalised locations; junk and empty names are skipped."""
    mobs = [
        {"name": "@RA Bat", "nocolorname": "A Bat", "location": " Bat Cave "},
        {"name": "a rat"},
        {"name": "", "location": "x"},
        "junk",
    ]
    assert mob_targets(mobs) == [("a bat", "bat cave"), ("a rat", "")]
    assert mob_targets("junk") == []
    assert mob_targets(None) == []
    assert mob_targets([{"name": "a bat", "mobarea": "Bat Cave"}], "mobarea") == [
        ("a bat", "bat cave")
    ]


def test_area_name_set() -> None:
    """Area names are normalised; empty names and junk are skipped."""
    areas = [{"uid": "a", "name": "Bat Cave"}, {"uid": "b", "name": ""}, 3, {"uid": "c"}]
    assert area_name_set(areas) == {"bat cave"}
    assert area_name_set(None) == set()
    assert area_name_set("junk") == set()


def test_room_area_uids() -> None:
    """Only rooms named exactly like the location count; the substring noise is dropped."""
    rooms = [
        {"name": "Dark Corner", "area": "batcave"},
        {"name": "Dark Corner Hall", "area": "ratwarren"},
        {"name": " dark corner ", "area": "batcave"},
        "junk",
    ]
    assert room_area_uids(rooms, "Dark Corner") == {"batcave"}
    rooms.append({"name": "Dark Corner", "area": "ratwarren"})
    assert room_area_uids(rooms, "dark corner") == {"batcave", "ratwarren"}
    assert room_area_uids(rooms, "nowhere") == set()
    assert room_area_uids(rooms, "") == set()
    assert room_area_uids(None, "dark corner") == set()


def test_targets_in_area() -> None:
    """Unknown or unresolved keeps the name, a match keeps, another area drops."""
    areas = {"bat cave": "bat cave", "rat warren": "rat warren"}

    def resolve(source: str, location: str) -> str | None:
        return areas.get(location)

    targets = {
        "cp": [("a bat", "bat cave"), ("a rat", "rat warren"), ("a cat", "nowhere"), ("a owl", "")],
        "gq": [("a bat", "rat warren"), ("a bat", "bat cave")],
    }
    assert targets_in_area(targets, None, resolve) == {
        "cp": ["a bat", "a rat", "a cat", "a owl"],
        "gq": ["a bat"],
    }
    assert targets_in_area(targets, "bat cave", resolve) == {
        "cp": ["a bat", "a cat", "a owl"],
        "gq": ["a bat"],
    }
    assert targets_in_area(targets, "elsewhere", resolve) == {
        "cp": ["a cat", "a owl"],
        "gq": [],
    }
