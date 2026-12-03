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
