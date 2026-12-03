"""Tests for the pure helpers of the minimap plugin."""

import re
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any

import pytest

from aardwolf.minimap.libs import (
    MAP_END_REGEX,
    MAP_HINTS,
    MAP_LINE_REGEX,
    MAP_START_REGEX,
    build_map_view,
    center_map,
    find_marker,
    line_text,
)

if TYPE_CHECKING:
    from bastproxy.libs.webview import ViewBuilder


def make_builder(seen: list[str] | None = None) -> "ViewBuilder":
    """A core ViewBuilder with a converter that gives one span per text."""
    from bastproxy.libs.webview import ViewBuilder

    def to_spans(text: str) -> list[dict[str, Any]]:
        if seen is not None:
            seen.append(text)
        return [{"text": text, "fg": None, "bg": None, "bold": False}]

    return ViewBuilder(to_spans)


def test_regexes_match_the_tags_and_lines() -> None:
    """The start and end match their tag; the line regex matches all but the tags."""
    assert re.search(MAP_START_REGEX, "<MAPSTART>")
    assert not re.search(MAP_START_REGEX, "<MAPSTART> x")
    assert re.search(MAP_END_REGEX, "<MAPEND>")
    assert not re.search(MAP_END_REGEX, "<MAPSTART>")
    assert re.search(MAP_LINE_REGEX, "  [#]  ")
    assert re.search(MAP_LINE_REGEX, "")
    assert not re.search(MAP_LINE_REGEX, "<MAPSTART>")
    assert not re.search(MAP_LINE_REGEX, "<MAPEND>")
    assert re.search(MAP_LINE_REGEX, "<MAPSTART> x")


def test_line_text_returns_the_colour_coded_text() -> None:
    """The text is returned as it is, spaces and doubled @ included."""
    line = SimpleNamespace(colorcoded="@g  #@@ @w ")
    assert line_text(line) == "@g  #@@ @w "


def test_line_text_skips_other_lines() -> None:
    """A line with no text, or none at all, gives None."""
    assert line_text(SimpleNamespace(colorcoded=b"x")) is None
    assert line_text(SimpleNamespace()) is None
    assert line_text(None) is None


def test_hints_pass_the_core_check_unchanged(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Core accepts the hints as they are."""
    # importing bastproxy raises unless BASTPROXY_HOME is an existing directory
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from bastproxy.plugins.core.web.libs._store import read_hints

    assert read_hints(MAP_HINTS) == MAP_HINTS


def test_view_has_one_line_for_each_map_line(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The view is valid and holds the lines in order, with their spaces."""
    monkeypatch.setenv("BASTPROXY_HOME", str(tmp_path))
    from bastproxy.libs.webview import validate_view

    seen: list[str] = []
    lines = ["  @g#@w  ", "", "x@@y"]
    view = build_map_view(make_builder(seen), lines)
    validate_view(view)
    assert seen == lines
    texts = [s["text"] for line in view["body"][0]["lines"] for s in line["spans"]]
    assert texts == lines
    assert len(view["body"][0]["lines"]) == 3


def test_map_view_asks_to_be_centred() -> None:
    """The built map view carries center true, so the window centres the map."""
    view = build_map_view(make_builder(), ["a", "b"])
    assert view["center"] is True


def strip(text: str) -> str:
    """A colour strip for the tests: drop ``@x`` codes and turn ``@@`` into ``@``."""
    return re.sub(r"@(@|.)", lambda m: "@" if m.group(1) == "@" else "", text)


@pytest.mark.parametrize(
    ("lines", "expected"),
    [
        (["abc", " <#> "], (1, 2)),
        (["[#]"], (0, 1)),
        (["[#>"], (0, 1)),
        ([" # ", "x#y"], (1, 1)),
        (["#ab", "ab#"], None),
        (["a # b"], None),
        ([], None),
    ],
)
def test_find_marker(lines: list[str], expected: tuple[int, int] | None) -> None:
    """The marker needs non-space neighbours on both sides."""
    assert find_marker(lines) == expected


def test_center_short_map_is_seven_lines_with_marker_in_the_middle() -> None:
    """A small map is padded to 7 lines and 3 columns around the marker."""
    result = center_map(["<#>", "abc"], strip)
    assert result == ["   ", "   ", "   ", "<#>", "abc", "   ", "   "]


def test_center_marker_on_the_edge_pads_the_other_side() -> None:
    """A marker at the left edge gets columns on its left."""
    result = center_map(["[#]  ", "abcde"], strip)
    assert len(result) == 7
    assert result[3] == "  [#]  "
    assert result[4] == "  abcde"
    assert {len(line) for line in result} == {7}


def test_center_large_map_keeps_all_content() -> None:
    """Content above the marker is kept; the bottom is padded to match."""
    lines = [f"r{i}" for i in range(10)] + ["<#>"]
    result = center_map(lines, strip)
    assert len(result) == 21
    assert result[10].strip() == "<#>"
    assert [line.strip() for line in result[:11]] == lines
    assert [line.strip() for line in result[11:]] == [""] * 10


def test_center_large_map_content_below_marker() -> None:
    """Lines above and below a marker in a tall map all survive."""
    lines = ["<#>"] + [f"row{i}" for i in range(5)]
    result = center_map(lines, strip)
    assert len(result) == 11
    assert [line.strip() for line in result[5:]] == lines
    assert [line.strip() for line in result[:5]] == [""] * 5


def test_center_colours_and_literal_at_do_not_count_as_columns() -> None:
    """Columns are measured on the stripped text; padding sits outside the codes."""
    result = center_map(["@g<#>@w", "@R@@@w"], strip)
    assert result[3] == "@g<#>@w"
    assert result[4] == "@R@@@w  "
    assert [len(strip(line)) for line in result] == [3] * 7


def test_center_unequal_widths_become_equal() -> None:
    """Short lines are padded on the right to the widest."""
    result = center_map(["<#>", "abcdefg"], strip)
    assert {len(strip(line)) for line in result} == {11}
    assert result[3].index("#") == 5


def test_center_without_marker_is_unchanged() -> None:
    """No marker means no padding."""
    lines = ["abc", "d"]
    assert center_map(lines, strip) == lines


def test_center_empty_input() -> None:
    """No lines gives no lines."""
    assert center_map([], strip) == []


def test_centred_map_makes_a_valid_view() -> None:
    """The padded lines go through build_map_view and validate."""
    from bastproxy.libs.webview import validate_view

    view = build_map_view(make_builder(), center_map(["<#>", "ab"], strip))
    validate_view(view)
