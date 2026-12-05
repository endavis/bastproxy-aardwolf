"""Tests for the shared Go column: made-up rooms only."""

import subprocess
import sys
from pathlib import Path

import pytest
from golinks_support import GoTable, linked, real_links, visible

from aardwolf._libs.golinks import (
    GO_COLUMN,
    GO_TEXT,
    GoLinks,
    go_cell,
    go_table,
    link_go_lines,
    real_room,
)

COLUMNS = [{"name": "uid", "key": "uid"}, {"name": "name", "key": "name"}]


def _rows(*uids: str) -> list[dict[str, str]]:
    return [{"uid": uid, "name": f"Room {uid}"} for uid in uids]


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (5, 5),
        ("42", 42),
        (" 7 ", 7),
        (0, 0),
        ("0", 0),
        (-1, 0),
        ("-1", 0),
        ("", 0),
        (None, 0),
        ("nomap", 0),
    ],
)
def test_real_room(value: object, expected: int) -> None:
    assert real_room(value) == expected
    assert go_cell(value) == (GO_TEXT if expected else "")


def test_go_table_without_links_is_unchanged() -> None:
    lines = go_table(GoTable(), "T", _rows("5", "0"), COLUMNS, ["5", "0"], None)
    assert lines == GoTable()("T", _rows("5", "0"), COLUMNS)
    assert all("Go" not in line and "(w)" not in line for line in lines)


def test_go_table_links_only_real_rooms_and_stays_aligned() -> None:
    rooms = ["5", "0", "-1", "nomap", "42"]
    lines = go_table(GoTable(), "T", _rows(*rooms), COLUMNS, rooms, real_links())
    assert linked(lines) == [
        ("(w)", "client.mapper.walkto", ["5"]),
        ("(g)", "client.mapper.goto", ["5"]),
        ("(w)", "client.mapper.walkto", ["42"]),
        ("(g)", "client.mapper.goto", ["42"]),
    ]
    assert "Go" in lines[1]
    assert [GO_TEXT in visible(line) for line in lines[2:]] == [True, False, False, False, True]
    assert len({len(visible(line)) for line in lines[1:]}) == 1
    plain = GoTable()(
        "T",
        [{**r, "go": go_cell(u)} for r, u in zip(_rows(*rooms), rooms, strict=True)],
        [*COLUMNS, GO_COLUMN],
    )
    assert [visible(line) for line in lines] == [visible(line) for line in plain]


def test_go_table_links_a_wrapped_cell() -> None:
    lines = go_table(GoTable(4), "T", _rows("5", "9"), COLUMNS, ["5", "9"], real_links())
    assert linked(lines) == [
        ("(w)", "client.mapper.walkto", ["5"]),
        ("(g)", "client.mapper.goto", ["5"]),
        ("(w)", "client.mapper.walkto", ["9"]),
        ("(g)", "client.mapper.goto", ["9"]),
    ]


def test_go_table_length_mismatch_raises() -> None:
    with pytest.raises(ValueError, match="1 rooms for 2 rows"):
        go_table(GoTable(), "T", _rows("1", "2"), COLUMNS, ["1"], real_links())


def test_link_go_lines_without_links_or_with_a_mismatch_returns_the_lines() -> None:
    lines = ["@G|@w a | (w) (g) @G|@w"]
    assert link_go_lines(lines, [5], None) is lines
    assert link_go_lines(lines, [5, 6], real_links()) is lines
    assert link_go_lines(lines, [], real_links()) == lines


def test_importing_golinks_loads_no_bastproxy() -> None:
    code = (
        "import sys, aardwolf._libs.golinks;"
        "bad = [m for m in sys.modules if m == 'bastproxy' or m.startswith('bastproxy.')];"
        "sys.exit(1 if bad else 0)"
    )
    src = Path(__file__).resolve().parent.parent / "src"
    done = subprocess.run(
        [sys.executable, "-c", code],
        env={"PYTHONPATH": str(src)},
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stderr


def test_golinks_dataclass_holds_the_helpers() -> None:
    links = real_links()
    assert isinstance(links, GoLinks)
