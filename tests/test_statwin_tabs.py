"""Tests for the database tabs of the statwin plugin, one per branch of the original.

The original is ``miniwin_stats.xml`` of the old plugin. The expected lines are written by hand
from its ``string.format`` patterns, over the real statdb schema and made-up rows.
"""

import dataclasses
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest
from statdb_support import make_db

from aardwolf.statwin.libs import (
    LinkLine,
    TabContent,
    cp_mobs,
    cps_tab,
    format_when,
    get_last,
    gq_mobs,
    gqs_tab,
    has_rows,
    kills_tab,
    last_row_id,
    levels_tab,
    quests_tab,
)

if TYPE_CHECKING:
    from bastproxy.plugins.core.sqldb.libs._sqlite import Sqldb

SET_COMMAND = "#bp.aardwolf.statwin.set"
DASHES = "-" * 44
# 403 is the first level of the third remort: the old formula gave remort 2
LEVEL_403 = 403


def to_spans(text: str) -> list[dict[str, Any]]:
    """Convert colour codes with the core colour plugin's own tokenizer."""
    from bastproxy.plugins.core.colors.libs._spans import line_spans
    from bastproxy.plugins.core.colors.libs._tokenizer import tokenize

    return [dataclasses.asdict(span) for span in line_spans(tokenize(text))]


def vis(text: str) -> str:
    """The visible text of a line with colour codes."""
    return "".join(span["text"] for span in to_spans(text))


def strip(text: str) -> str:
    """The colour plugin's colorcode.strip."""
    from bastproxy.plugins.core.colors.libs._tokenizer import strip_colorcodes

    return strip_colorcodes(text)


def when(seconds: float) -> str:
    """The expected ``%c`` text of a time."""
    return time.strftime("%c", time.localtime(seconds))


def text(line: str | LinkLine) -> str:
    """The visible text of a line, a line of pieces included."""
    if isinstance(line, LinkLine):
        return "".join(vis(segment.text) for segment in line.segments)
    return vis(line)


def tips(line: str | LinkLine) -> list[tuple[str, str]]:
    """The pieces of a line that have a tooltip: their text without padding, their tooltip."""
    assert isinstance(line, LinkLine)
    return [
        (vis(segment.text).strip(), segment.tooltip)
        for segment in line.segments
        if segment.tooltip is not None
    ]


def shown(content: TabContent) -> list[str]:
    """The visible text of the lines of a tab."""
    return [text(line) for line in content.lines]


def row(name: str, data1: object, data2: object) -> str:
    """A summary row: ``%-14s :  %-12s%-12s``."""
    return f"{name:<14} :  {data1!s:<12}{data2!s:<12}"


def cells(*parts: str) -> str:
    """A last-N row made of the cells of the original."""
    return "".join(parts)


@pytest.fixture(autouse=True)
def home(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Importing bastproxy needs an existing BASTPROXY_HOME."""
    home_dir = tmp_path / "home"
    home_dir.mkdir()
    monkeypatch.setenv("BASTPROXY_HOME", str(home_dir))


@pytest.fixture
def db(tmp_path: Path) -> "Iterator[Sqldb]":
    """A new, empty statdb database."""
    database = make_db(tmp_path / "db")
    yield database
    database.close()


def add(db: "Sqldb", table: str, **values: object) -> None:
    """Insert a row."""
    names = ", ".join(values)
    marks = ", ".join("?" for _ in values)
    db.modify(f"INSERT INTO {table} ({names}) VALUES ({marks})", tuple(values.values()))


def add_stats(db: "Sqldb", **values: object) -> None:
    """Insert the current row of the stats table."""
    add(db, "stats", name="Tester", milestone="current", **values)


# the guards


def test_last_row_id_is_zero_for_an_empty_table_and_the_key_otherwise(db: "Sqldb") -> None:
    """getlastrowid: the highest key, 0 when there is no row."""
    assert last_row_id(db.select, "stats") == 0
    add_stats(db)
    add(db, "levels", level=5)
    add(db, "levels", level=6)
    assert last_row_id(db.select, "stats") == 1
    assert last_row_id(db.select, "levels") == 2
    assert has_rows(db.select, "levels")
    assert not has_rows(db.select, "quests")


def test_get_last_gives_the_newest_rows_first(db: "Sqldb") -> None:
    """getlast: ORDER BY key DESC LIMIT n."""
    for level in (1, 2, 3):
        add(db, "levels", level=level)
    assert [item["level"] for item in get_last(db.select, "levels", 2)] == [3, 2]


TABS: dict[str, Callable[["Sqldb"], TabContent | None]] = {
    "levels": lambda db: levels_tab(db.select, 5, when),
    "quests": lambda db: quests_tab(db.select, 5, strip, when),
    "cps": lambda db: cps_tab(db.select, 5, strip, when),
    "gqs": lambda db: gqs_tab(db.select, 5, 1, strip, when, SET_COMMAND),
    "kills": lambda db: kills_tab(db.select, 5, strip),
}
TABLES = {
    "levels": "levels",
    "quests": "quests",
    "cps": "campaigns",
    "gqs": "gquests",
    "kills": "mobkills",
}


@pytest.mark.parametrize("name", list(TABS))
def test_no_tab_when_the_stats_table_is_empty(db: "Sqldb", name: str) -> None:
    """The guard getlastrowid('stats') <= 0 skips the tab."""
    add(db, TABLES[name], level=1)
    assert TABS[name](db) is None


@pytest.mark.parametrize("name", list(TABS))
def test_no_tab_when_its_own_table_is_empty(db: "Sqldb", name: str) -> None:
    """The guard getlastrowid(table) <= 0 skips the tab."""
    add_stats(db)
    assert TABS[name](db) is None


# the Levels tab


def seed_levels(db: "Sqldb") -> None:
    """Two levels with a power-up between them."""
    add_stats(db, totallevels=12, powerupsall=7)
    add(
        db, "levels", type="level", level=10, trains=5, bonustrains=2, blessingtrains=1,
        battlelearntrains=1, pracs=4, hp=20, mp=15, mv=12, str=1, int=0, wis=2, con=0, dex=1,
        luc=0, starttime=1000, finishtime=-1,
    )  # fmt: skip
    add(
        db, "levels", type="pup", level=11, trains=3, bonustrains=1, blessingtrains=0,
        battlelearntrains=0, pracs=0, hp=5, mp=5, mv=5, str=0, int=0, wis=0, con=0, dex=0, luc=0,
        starttime=4000, finishtime=-1,
    )  # fmt: skip
    add(
        db, "levels", type="level", level=11, trains=4, bonustrains=0, blessingtrains=0,
        battlelearntrains=0, pracs=6, hp=30, mp=20, mv=10, str=0, int=1, wis=0, con=0, dex=0,
        luc=2, starttime=10000, finishtime=-1,
    )  # fmt: skip


def test_levels_tab_summary_rows(db: "Sqldb") -> None:
    """Every row of the Levels summary, with the battlelearn trains counted and the gap times."""
    seed_levels(db)
    content = levels_tab(db.select, 5, when)
    assert content is not None
    assert shown(content)[:12] == [
        row("Type", "Levels", "Pups"),
        DASHES,
        row("Total Overall", 12, 7),
        row("Total in DB", 2, 1),
        row("Total Trains", 13, 4),
        row("Ave Trains", "4.5", "3"),
        row("Ave Bon Trains", "1", "1"),
        row("Ave Bls Trains", "0.5", "0"),
        row("Ave Overall", "6.5", "4"),
        row("Total Pracs", 10, ""),
        row("Ave Time", "50 m", "2 h"),
        "",
    ]


def test_levels_summary_colours(db: "Sqldb") -> None:
    """The header rows and their divider are lime, the others lightseagreen and white (D3)."""
    seed_levels(db)
    content = levels_tab(db.select, 5, when)
    assert content is not None
    assert content.lines[0].startswith("@G")  # type: ignore[union-attr]
    assert content.lines[0].count("@G") == 2  # type: ignore[union-attr]
    assert content.lines[1] == f"@G{DASHES}"
    assert content.lines[2].startswith("@x037Total Overall")  # type: ignore[union-attr]
    assert "@W12" in content.lines[2]  # type: ignore[operator]


def test_levels_last_n_title_and_headers(db: "Sqldb") -> None:
    """The Last N title, the column headers and the divider in the default text colour."""
    seed_levels(db)
    content = levels_tab(db.select, 5, when)
    assert content is not None
    assert shown(content)[12:] == [
        "-" * 17 + "  Last 5  " + "-" * 17,
        "Lvl TR BT PR HP MN MV S I W C D L    Time ",
        DASHES,
    ]
    assert content.lines[-1] == f"@x253{DASHES}"
    assert isinstance(content.lines[-2], LinkLine)
    assert content.lines[-2].segments[0].text == "@x037Lvl "


def test_levels_header_tooltips(db: "Sqldb") -> None:
    """Each column header carries the hint of the original as its tooltip (D1)."""
    seed_levels(db)
    content = levels_tab(db.select, 5, when)
    assert content is not None
    assert tips(content.lines[-2]) == [
        ("Lvl", "Level or Pup"),
        ("TR", "Trains"),
        ("BT", "Bonus + Blessing Trains"),
        ("PR", "Practices"),
        ("HP", "Hit Points"),
        ("MN", "Mana"),
        ("MV", "Moves"),
        ("S", "Str bonus"),
        ("I", "Int bonus"),
        ("W", "Wis bonus"),
        ("C", "Con bonus"),
        ("D", "Dex bonus"),
        ("L", "Luck bonus"),
        ("Time", "Time in the format days:hours:minutes"),
    ]


def test_levels_rows_newest_first_with_gap_times_and_hints(db: "Sqldb") -> None:
    """Rows: Lvl TR BT PR HP MN MV S I W C D L, the time from the gap to the next row (D5)."""
    seed_levels(db)
    content = levels_tab(db.select, 5, when)
    assert content is not None
    newest, pup, oldest = content.rows
    assert text(newest.summary) == cells(
        " 11 ", " 4 ", " 0 ", " 6 ", "30 ", "20 ", "10 ", "0 ", "1 ", "0 ", "0 ", "0 ", "2 "
    )
    assert newest.body == []
    assert tips(newest.summary) == []
    assert text(pup.summary) == cells(
        "Pup ", " 3 ", " 1 ", " 0 ", "5  ", " 5 ", " 5 ", "0 ", "0 ", "0 ", "0 ", "0 ", "0 ",
        "  0:01:40",
    )  # fmt: skip
    assert pup.body == []
    assert tips(pup.summary) == [("1", "1 Bonus"), ("0:01:40", f"Started: {when(4000)}")]
    assert text(oldest.summary) == cells(
        " 10 ", " 5 ", " 3 ", " 4 ", "20 ", "15 ", "12 ", "1 ", "0 ", "2 ", "0 ", "1 ", "0 ",
        "  0:00:50",
    )  # fmt: skip
    assert oldest.body == []
    assert tips(oldest.summary) == [
        ("3", "2 Bonus + 1 Blessing + 1 Battlelearn"),
        ("0:00:50", f"Started: {when(1000)}"),
    ]
    assert all(segment.text.startswith("@W") for segment in newest.summary.segments)  # type: ignore[union-attr]


@pytest.mark.parametrize(
    ("bonus", "blessing", "battle", "hint"),
    [
        (2, 0, 0, "2 Bonus"),
        (0, 3, 0, "3 Blessing"),
        (2, 3, 0, "2 Bonus + 3 Blessing"),
        (0, 0, 4, "4 Battlelearn"),
        (0, 0, 0, None),
    ],
)
def test_levels_bt_hint_has_single_spaces(
    db: "Sqldb", bonus: int, blessing: int, battle: int, hint: str | None
) -> None:
    """The BT hint lists each part once, joined by a single ' + ' (the double space is fixed)."""
    add_stats(db)
    add(db, "levels", type="pup", level=1, trains=1)
    add(
        db, "levels", type="level", level=2, trains=1, bonustrains=bonus,
        blessingtrains=blessing, battlelearntrains=battle,
    )  # fmt: skip
    content = levels_tab(db.select, 1, when)
    assert content is not None
    assert content.rows[0].body == []
    assert tips(content.rows[0].summary) == ([(str(bonus + blessing), hint)] if hint else [])
    assert f" {bonus + blessing} " in text(content.rows[0].summary)[:12]


def test_levels_tab_needs_two_levels_or_a_pup(db: "Sqldb") -> None:
    """Shown when levels indb > 1 or pups indb > 0 (Q4)."""
    add_stats(db)
    add(db, "levels", type="level", level=5, trains=2)
    assert levels_tab(db.select, 5, when) is None
    add(db, "levels", type="pup", level=5, trains=0)
    assert levels_tab(db.select, 5, when) is not None


def test_levels_tab_two_levels_without_a_pup(db: "Sqldb") -> None:
    """Two levels show the tab; the pups column counts zero rows."""
    add_stats(db)
    add(db, "levels", type="level", level=5, trains=2, starttime=100)
    add(db, "levels", type="level", level=6, trains=2, starttime=160)
    content = levels_tab(db.select, 5, when)
    assert content is not None
    assert shown(content)[3] == row("Total in DB", 2, 0)
    assert shown(content)[10] == row("Ave Time", "1 m", "0 s")


def test_levels_without_a_current_row_show_nil(db: "Sqldb") -> None:
    """With no current stats row the original showed nil for the total of levels."""
    add(db, "stats", name="Tester", milestone="old", totallevels=3, powerupsall=0)
    add(db, "levels", type="pup", level=5, trains=2)
    content = levels_tab(db.select, 5, when)
    assert content is not None
    assert shown(content)[2] == row("Total Overall", "nil", 0)


def test_levels_pup_row_uses_the_pup_label_not_a_level(db: "Sqldb") -> None:
    """A pup row shows Pup in the level column, a level row its level of the remort."""
    add_stats(db)
    add(db, "levels", type="pup", level=LEVEL_403, trains=1)
    add(db, "levels", type="level", level=LEVEL_403, trains=1)
    content = levels_tab(db.select, 5, when)
    assert content is not None
    level, pup = content.rows
    assert text(level.summary).startswith("  1 ")
    assert text(pup.summary).startswith("Pup ")


# the Quests tab


def seed_quests(db: "Sqldb") -> None:
    """Two completed quests and a failed one."""
    add_stats(db, qpearned=1000, questscomplete=3, questsfailed=1, totallevels=10)
    add(
        db, "quests", starttime=1000, finishtime=1605, mobname="@Ra bad@w mob",
        mobroom="Dark Room", mobarea="Haunted Hills", qp=20, double=0, daily=0, totqp=20,
        gold=300, tierqp=0, mccp=0, lucky=0, opk=0, hardcore=0, tp=1, trains=0, pracs=0,
        level=LEVEL_403, failed=0,
    )  # fmt: skip
    add(
        db, "quests", starttime=2000, finishtime=5725, mobname="a rat", mobroom="Room",
        mobarea="Area", qp=30, double=1, daily=1, totqp=45, gold=1700, tierqp=2, mccp=3,
        lucky=1, opk=5, hardcore=4, tp=2, trains=1, pracs=2, level=LEVEL_403, failed=0,
    )  # fmt: skip
    add(
        db, "quests", starttime=6000, finishtime=6100, mobname="a bat", mobroom="Cave",
        mobarea="Hills", qp=0, double=0, daily=0, totqp=0, gold=0, tierqp=0, mccp=0, lucky=0,
        opk=0, hardcore=0, tp=0, trains=0, pracs=0, level=LEVEL_403, failed=1,
    )  # fmt: skip


def test_quests_summary_rows(db: "Sqldb") -> None:
    """Every row of the three Quests summary blocks."""
    seed_quests(db)
    content = quests_tab(db.select, 5, strip, when)
    assert content is not None
    assert shown(content)[:27] == [
        row("DB Stats", "Total", "In DB"),
        DASHES,
        row("Quests", 4, 3),
        row("Quests Comp", 3, 2),
        row("Quests Failed", 1, 1),
        "",
        row("QP Stats", "Total", "Average"),
        DASHES,
        row("Overall QP", 1000, "100.000/level"),
        row("Quest QP", 50, "25.000/quest"),
        row("MCCP", 3, "1.500/quest"),
        row("Lucky", 1, "0.500/quest"),
        row("Tier", 2, "1.000/quest"),
        row("PK", 5, "2.500/quest"),
        row("HC", 4, "2.000/quest"),
        row("QP Per Quest", "", "32.500/quest"),
        row("Gold", "2.00 K", "1000/quest"),
        row("Time", "", "36m:05s"),
        "",
        row("Bonus Rewards", "Total", "Average"),
        DASHES,
        row("TP", 3, "1.500/quest"),
        row("Trains", 1, "0.500/quest"),
        row("Pracs", 2, "1.000/quest"),
        "",
        "-" * 17 + "  Last 5  " + "-" * 17,
        "QP MC TR LK DBL TL TP TN PR Gold Lvl  Time",
    ]


def test_quests_header_and_dividers_colours(db: "Sqldb") -> None:
    """The summary headers and dividers are lime, the column headers lightseagreen."""
    seed_quests(db)
    content = quests_tab(db.select, 5, strip, when)
    assert content is not None
    assert content.lines[1] == f"@G{DASHES}"
    assert isinstance(content.lines[-2], LinkLine)
    assert content.lines[-2].segments[0].text == "@x037QP "
    assert content.lines[-1] == f"@x253{DASHES}"
    assert shown(content)[-1] == DASHES


def test_quests_rows(db: "Sqldb") -> None:
    """Rows newest first: QP MC TR LK DBL TL TP TN PR Gold Lvl Time, Failed for a failed one."""
    seed_quests(db)
    content = quests_tab(db.select, 5, strip, when)
    assert content is not None
    failed, double, plain = content.rows
    assert text(failed.summary) == cells(
        " 0 ", " 0 ", " 0 ", " 0 ", "    ", " 0 ", " 0 ", " 0 ", " 0 ", "   0 ", "  1 ", "Failed"
    )
    assert text(double.summary) == cells(
        "30 ", " 3 ", " 2 ", " 1 ", " DE ", "45 ", " 2 ", " 1 ", " 2 ", "1700 ", "  1 ", " 2m:05s"
    )
    assert text(plain.summary) == cells(
        "20 ", " 0 ", " 0 ", " 0 ", "    ", "20 ", " 1 ", " 0 ", " 0 ", " 300 ", "  1 ", "10m:05s"
    )
    assert all(
        segment.text.startswith("@W")
        for item in content.rows
        for segment in item.summary.segments  # type: ignore[union-attr]
    )
    assert all(item.body == [] for item in content.rows)


def test_quests_header_tooltips(db: "Sqldb") -> None:
    """The headers carry the original hints, the QP one unchanged; Gold and Lvl have none."""
    seed_quests(db)
    content = quests_tab(db.select, 5, strip, when)
    assert content is not None
    assert tips(content.lines[-2]) == [
        ("QP", "Mouseover this column to see mob, room, area"),
        ("MC", "MCCP QP"),
        ("TR", "Tier QP"),
        ("LK", "Lucky QP"),
        ("DBL", "Was this during double? D for Double QP, E for Blessing"),
        ("TL", "Total QP"),
        ("TP", "Trivia Points"),
        ("TN", "Trains"),
        ("PR", "Practices"),
        ("Time", "Time in the format minutes:seconds"),
    ]


def test_quests_row_tooltips(db: "Sqldb") -> None:
    """The mob hint on its cells, the DBL and TL hints, and the started and finished times."""
    seed_quests(db)
    content = quests_tab(db.select, 5, strip, when)
    assert content is not None
    failed, double, plain = content.rows
    mob = "a bad mob - Dark Room - Haunted Hills"
    assert tips(plain.summary) == [
        *[(cell, mob) for cell in ("20", "0", "0", "0")],
        ("20", "20"),
        *[(cell, mob) for cell in ("1", "0", "0", "300", "1")],
        ("10m:05s", f"Started: {when(1000)}\nFinished: {when(1605)}"),
    ]
    rat = "a rat - Room - Area"
    assert tips(double.summary) == [
        ("30", rat),
        ("3", rat),
        ("2", rat),
        ("1", rat),
        ("DE", "Double Blessing"),
        ("45", "30+3(mccp)+2(tier)+1(lucky)+4(hardcore)+5(opk)+Double+Daily"),
        ("2", rat),
        ("1", rat),
        ("2", rat),
        ("1700", rat),
        ("1", rat),
        ("2m:05s", f"Started: {when(2000)}\nFinished: {when(5725)}"),
    ]
    assert ("0", "0") in tips(failed.summary)
    assert tips(failed.summary)[-1] == ("Failed", f"Started: {when(6000)}\nFinished: {when(6100)}")


@pytest.mark.parametrize(
    ("double", "daily", "letters", "hint"),
    [
        (1, 0, "D", "Double"),
        (0, 1, "E", "Blessing"),
        (1, 1, "DE", "Double Blessing"),
    ],
)
def test_quests_dbl_column(db: "Sqldb", double: int, daily: int, letters: str, hint: str) -> None:
    """DBL shows D for double and E for blessing, with its tooltip."""
    add_stats(db, qpearned=1, questscomplete=1, totallevels=1)
    add(db, "quests", mobname="m", double=double, daily=daily, qp=1, totqp=1)
    content = quests_tab(db.select, 5, strip, when)
    assert content is not None
    assert text(content.rows[0].summary)[12:16] == f"{letters:>3} "
    assert (letters, hint) in tips(content.rows[0].summary)


def test_quests_with_only_failed_quests_show_no_tab(db: "Sqldb") -> None:
    """qindb > 0 is needed: failed quests alone keep the old tab."""
    add_stats(db, questsfailed=1, totallevels=1)
    add(db, "quests", failed=1, mobname="m")
    assert quests_tab(db.select, 5, strip, when) is None


def test_quests_long_mob_hint_is_cut_to_the_tooltip_limit(db: "Sqldb") -> None:
    """A name that would pass the 1024 characters of a tooltip is cut."""
    add_stats(db, qpearned=1, questscomplete=1, totallevels=1)
    add(db, "quests", mobname="x" * 2000, mobroom="r", mobarea="a", qp=1, totqp=1)
    content = quests_tab(db.select, 5, strip, when)
    assert content is not None
    assert len(tips(content.rows[0].summary)[0][1]) == 1024


def test_quests_without_a_current_row_show_no_tab(db: "Sqldb") -> None:
    """The original raised a script error with no current row; the old tab stays (Q8)."""
    add(db, "stats", name="Tester", milestone="old")
    add(db, "quests", failed=0, mobname="m", qp=1, totqp=1)
    assert quests_tab(db.select, 5, strip, when) is None


def test_quests_overall_average_is_zero_without_levels(db: "Sqldb") -> None:
    """0 total levels shows 0.000/level, not a division error (D12)."""
    add_stats(db, qpearned=100, questscomplete=1, totallevels=0)
    add(db, "quests", mobname="m", qp=1, totqp=1)
    content = quests_tab(db.select, 5, strip, when)
    assert content is not None
    assert shown(content)[8] == row("Overall QP", 100, "0.000/level")


def test_quests_mob_name_escapes_at_signs(db: "Sqldb") -> None:
    """A mob name with an @ stays literal in the tooltip."""
    add_stats(db, qpearned=1, questscomplete=1, totallevels=1)
    add(db, "quests", mobname="a @@ b", mobroom="r@m", mobarea="area", qp=1, totqp=1)
    content = quests_tab(db.select, 5, strip, when)
    assert content is not None
    assert tips(content.rows[0].summary)[0] == ("1", "a @ b - r@m - area")


# the CPs tab


def seed_cps(db: "Sqldb") -> None:
    """Two completed campaigns and a failed one; the first has two mobs."""
    add_stats(db, campaignsdone=2, campaignsfld=1, totallevels=10)
    add(
        db, "campaigns", starttime=1000, finishtime=4725, qp=100, tp=2, trains=1, pracs=3,
        gold=5000, level=LEVEL_403, failed=0,
    )  # fmt: skip
    add(
        db, "campaigns", starttime=2000, finishtime=92061, qp=50, tp=0, trains=0, pracs=0,
        gold=1000, level=5, failed=0,
    )  # fmt: skip
    add(
        db, "campaigns", starttime=9000, finishtime=9100, qp=0, tp=0, trains=0, pracs=0,
        gold=0, level=5, failed=1,
    )  # fmt: skip
    add(db, "cpmobs", cp_id=1, name="@Ga goblin@w", location="Room One")
    add(db, "cpmobs", cp_id=1, name="a troll", location="Room Two")


def test_cps_summary_rows(db: "Sqldb") -> None:
    """Every row of the three CPs summary blocks."""
    seed_cps(db)
    content = cps_tab(db.select, 5, strip, when)
    assert content is not None
    assert shown(content)[:19] == [
        row("DB Stats", "Total", "In DB"),
        DASHES,
        row("CPs", 3, 3),
        row("CPs Comp", 2, 2),
        row("CPs Failed", 1, 1),
        "",
        row("CP Stats", "Total", "Average"),
        DASHES,
        row("CP QP", 150, "75.000/CP"),
        row("Gold", "6.00 K", "3000/CP"),
        row("Time", "", "13h:01m:33s"),
        "",
        row("Bonus Rewards", "Total", "Average"),
        DASHES,
        row("TP", 2, "1.000/CP"),
        row("Trains", 1, "0.500/CP"),
        row("Pracs", 3, "1.500/CP"),
        "",
        "-" * 17 + "  Last 5  " + "-" * 17,
    ]
    assert shown(content)[19:] == ["Lvl          QP TP TN PR   Gold Mobs   Time", DASHES]


def test_cps_rows(db: "Sqldb") -> None:
    """Rows: Lvl, QP TP TN PR, Gold, Mobs, Time with the days dropped, Failed."""
    seed_cps(db)
    content = cps_tab(db.select, 5, strip, when)
    assert content is not None
    failed, second, first = content.rows
    assert text(failed.summary) == cells(
        "T0 R1 L5     ", " 0 ", " 0 ", " 0 ", " 0 ", "     0 ", "  0 ", "Failed"
    )
    assert text(second.summary) == cells(
        "T0 R1 L5     ", "50 ", " 0 ", " 0 ", " 0 ", "  1000 ", "  0 ", " 1:01:01"
    )
    assert text(first.summary) == cells(
        "T0 R3 L1     ", "100 ", " 2 ", " 1 ", " 3 ", "  5000 ", "  2 ", " 1:02:05"
    )


def test_cps_row_without_a_start_time_shows_minus_one_parts(db: "Sqldb") -> None:
    """A campaign with a NULL starttime has every time part -1, as in the original."""
    seed_cps(db)
    add(db, "campaigns", starttime=None, finishtime=50, level=5, failed=0)
    content = cps_tab(db.select, 5, strip, when)
    assert content is not None
    newest = content.rows[0]
    assert text(newest.summary).endswith("-1:-1:-1")
    assert tips(newest.summary)[-1][1].startswith("Started: Unknown\nFinished: ")


def test_cps_level_uses_the_correct_remort(db: "Sqldb") -> None:
    """Level 403 is T0 R3 L1; the original's divisor of 202 gave R2 (D7)."""
    seed_cps(db)
    content = cps_tab(db.select, 5, strip, when)
    assert content is not None
    assert text(content.rows[2].summary).startswith("T0 R3 L1     ")


def test_cps_mob_count_is_zero_without_cpmobs(db: "Sqldb") -> None:
    """A campaign with no mobs rows shows 0 mobs; the original raised a script error (D4)."""
    seed_cps(db)
    content = cps_tab(db.select, 5, strip, when)
    assert content is not None
    assert text(content.rows[1].summary)[32:36] == "  0 "


def test_cps_header_tooltips(db: "Sqldb") -> None:
    """The headers with a hint in the original; Mobs says to expand the row (no hover popup)."""
    seed_cps(db)
    content = cps_tab(db.select, 5, strip, when)
    assert content is not None
    assert tips(content.lines[-2]) == [
        ("TP", "TP"),
        ("TN", "Trains"),
        ("PR", "Practices"),
        ("Mobs", "Expand the row to see the mobs"),
        ("Time", "Time in the format hours:minutes:seconds"),
    ]


def test_cps_row_has_the_times_as_a_tooltip_and_the_mob_popup_as_its_body(db: "Sqldb") -> None:
    """The time cell has started and finished; the body is the mobs popup in cpmob_id order."""
    seed_cps(db)
    content = cps_tab(db.select, 5, strip, when)
    assert content is not None
    first = content.rows[2]
    assert tips(first.summary) == [
        ("1:02:05", f"Started: {when(1000)}\nFinished: {when(4725)}"),
    ]
    assert [vis(line) for line in first.body] == [
        "Mob" + " " * 28 + "Location ",
        DASHES,
        "a goblin" + " " * 22 + " Room One ",
        "a troll" + " " * 23 + " Room Two ",
    ]
    assert first.body[0].startswith("@x037")
    assert first.body[1] == f"@x253{DASHES}"
    assert tips(content.rows[0].summary)[0][0] == "Failed"


def test_cp_mobs_orders_by_cpmob_id_and_escapes(db: "Sqldb") -> None:
    """The popup lists the mobs of one campaign only, with an @ kept literal."""
    add(db, "cpmobs", cp_id=2, name="b @@ mob", location="Somewhere @ here")
    add(db, "cpmobs", cp_id=2, name="a", location="Z")
    add(db, "cpmobs", cp_id=3, name="other", location="Y")
    lines = [vis(line) for line in cp_mobs(db.select, 2, strip)]
    assert lines[2:] == ["b @ mob" + " " * 23 + " Somewhere @ here ", "a" + " " * 29 + " Z "]


def test_cps_with_only_failed_campaigns_show_no_tab(db: "Sqldb") -> None:
    """cindb > 0 is needed."""
    add_stats(db, campaignsfld=1)
    add(db, "campaigns", failed=1)
    assert cps_tab(db.select, 5, strip, when) is None


# the GQs tab


def seed_gqs(db: "Sqldb") -> None:
    """Two won global quests and a lost one."""
    add_stats(db, gquestswon=2)
    add(
        db, "gquests", starttime=1000, finishtime=1650, qp=20, qpmobs=5, tp=1, trains=0,
        pracs=1, gold=700, level=LEVEL_403, won=1,
    )  # fmt: skip
    add(
        db, "gquests", starttime=3000, finishtime=3300, qp=0, qpmobs=3, tp=0, trains=0,
        pracs=0, gold=0, level=LEVEL_403, won=0,
    )  # fmt: skip
    add(
        db, "gquests", starttime=5000, finishtime=8725, qp=30, qpmobs=7, tp=2, trains=1,
        pracs=2, gold=300, level=5, won=1,
    )  # fmt: skip
    add(db, "gqmobs", gq_id=1, num=2, name="@Ra kobold@w", location="Mine")
    add(db, "gqmobs", gq_id=1, num=3, name="a gnome", location="Cave")
    add(db, "gqmobs", gq_id=3, num=4, name="an imp", location="Pit")


def test_gqs_summary_rows(db: "Sqldb") -> None:
    """Every row of the four GQs summary blocks."""
    seed_gqs(db)
    content = gqs_tab(db.select, 5, 1, strip, when, SET_COMMAND)
    assert content is not None
    assert shown(content)[:21] == [
        row("GQ Stats", "Total", "In DB"),
        DASHES,
        row("GQs Won", 2, 2),
        row("GQs Lost", "", 1),
        row("Overall", 3, 3),
        row("QP", 65, "21.667/GQ"),
        "",
        row("GQ Won Stats", "Total", "Average"),
        DASHES,
        row("GQ QP", 50, "25.000/GQ"),
        row("GQ Mobs QP", 12, "6.000/GQ"),
        row("Time", "", "36m:27s"),
        row("Gold", "1.00 K", "500/GQ"),
        row("TP", 3, "1.500/GQ"),
        row("Trains", 1, "0.500/GQ"),
        row("Pracs", 3, "1.500/GQ"),
        "",
        row("GQ Lost Stats", "Total", "Average"),
        DASHES,
        row("GQ Mobs QP", 3, "3.000/GQ"),
        "",
    ]


def test_gqs_title_line_has_the_filter_links(db: "Sqldb") -> None:
    """The Last N title, A/W/L as links, the chosen letter lime."""
    seed_gqs(db)
    content = gqs_tab(db.select, 5, 2, strip, when, SET_COMMAND)
    assert content is not None
    title = content.lines[21]
    assert isinstance(title, LinkLine)
    assert "".join(vis(segment.text) for segment in title.segments) == (
        "-" * 13 + "  Last 5 (A/W/L)  " + "-" * 13
    )
    links = [segment for segment in title.segments if segment.link]
    assert [(segment.text, segment.link) for segment in links] == [
        ("@x253A", (SET_COMMAND, ["showwhichgqs", "1"])),
        ("@GW", (SET_COMMAND, ["showwhichgqs", "2"])),
        ("@x253L", (SET_COMMAND, ["showwhichgqs", "3"])),
    ]
    assert [segment.tooltip for segment in links] == [
        "Show All GQs",
        "Show only GQs that were won",
        "Show only GQs that were lost",
    ]
    assert shown(content)[22:] == [
        "Lvl        QP QM TP TN PR   Gold  MB   Time",
        DASHES,
    ]


def test_gqs_header_tooltips(db: "Sqldb") -> None:
    """The headers with a hint in the original; MB says to expand the row (a popup needs hover)."""
    seed_gqs(db)
    content = gqs_tab(db.select, 5, 1, strip, when, SET_COMMAND)
    assert content is not None
    assert tips(content.lines[-2]) == [
        ("QP", "QP for Winning"),
        ("QM", "QP from Mobs"),
        ("TP", "Trivia Points"),
        ("TN", "Trains"),
        ("PR", "Practices"),
        ("MB", "Expand the row to see the mobs"),
        ("Time", "Time in the format minutes:seconds"),
    ]


def test_gqs_rows_all(db: "Sqldb") -> None:
    """Rows: Lvl, QP QM TP TN PR, Gold, MB (-1 with no mobs rows), Time as minutes and seconds."""
    seed_gqs(db)
    content = gqs_tab(db.select, 5, 1, strip, when, SET_COMMAND)
    assert content is not None
    third, lost, first = content.rows
    assert text(third.summary) == cells(
        "T0 R1 L5   ", "30 ", " 7 ", " 2 ", " 1 ", " 2 ", "   300 ", "  4 ", " 02:05"
    )
    assert text(lost.summary) == cells(
        "T0 R3 L1   ", " 0 ", " 3 ", " 0 ", " 0 ", " 0 ", "     0 ", " -1 ", " 05:00"
    )
    assert text(first.summary) == cells(
        "T0 R3 L1   ", "20 ", " 5 ", " 1 ", " 0 ", " 1 ", "   700 ", "  5 ", " 10:50"
    )
    assert all(
        segment.text.startswith("@W")
        for item in content.rows
        for segment in item.summary.segments  # type: ignore[union-attr]
    )


def test_gqs_row_has_the_times_as_a_tooltip_and_the_mob_popup_as_its_body(db: "Sqldb") -> None:
    """The time cell has started and finished; the body is the popup with the mobs' numbers."""
    seed_gqs(db)
    content = gqs_tab(db.select, 5, 1, strip, when, SET_COMMAND)
    assert content is not None
    first = content.rows[2]
    assert tips(first.summary) == [("10:50", f"Started: {when(1000)}\nFinished: {when(1650)}")]
    assert [vis(line) for line in first.body] == [
        "# * " + "Mob" + " " * 28 + "Location ".rstrip() + " ",
        DASHES,
        "2 * a kobold" + " " * 22 + " Mine ",
        "3 * a gnome" + " " * 23 + " Cave ",
    ]


def test_gq_mobs_without_rows_is_only_the_header(db: "Sqldb") -> None:
    """A global quest with no mobs rows has the header and the divider."""
    assert len(gq_mobs(db.select, 9, strip)) == 2


@pytest.mark.parametrize(
    ("which", "started"),
    [(1, [5000, 3000, 1000]), (2, [5000, 1000]), (3, [3000])],
)
def test_gqs_filter_picks_the_rows(db: "Sqldb", which: int, started: list[int]) -> None:
    """1 shows all rows, 2 only the won ones, 3 only the lost ones, newest first."""
    seed_gqs(db)
    content = gqs_tab(db.select, 5, which, strip, when, SET_COMMAND)
    assert content is not None
    assert [tips(item.summary)[0][1].split("\n")[0] for item in content.rows] == [
        f"Started: {when(t)}" for t in started
    ]


def test_gqs_won_only_and_lost_only(db: "Sqldb") -> None:
    """The tab shows with won rows only, or lost rows only; the other block counts zero."""
    add_stats(db, gquestswon=1)
    add(db, "gquests", won=1, qp=1, qpmobs=1, starttime=1, finishtime=2)
    won_only = gqs_tab(db.select, 5, 1, strip, when, SET_COMMAND)
    assert won_only is not None
    assert shown(won_only)[3] == row("GQs Lost", "", 0)
    assert shown(won_only)[19] == row("GQ Mobs QP", 0, "0.000/GQ")


def test_gqs_lost_only(tmp_path: Path) -> None:
    """With only lost rows the won block shows zeros and the time 00s."""
    db = make_db(tmp_path / "lost")
    try:
        add_stats(db, gquestswon=0)
        add(db, "gquests", won=0, qp=0, qpmobs=4, starttime=1, finishtime=2)
        content = gqs_tab(db.select, 5, 1, strip, when, SET_COMMAND)
    finally:
        db.close()
    assert content is not None
    assert shown(content)[2] == row("GQs Won", 0, 0)
    assert shown(content)[9:16] == [
        row("GQ QP", 0, "0.000/GQ"),
        row("GQ Mobs QP", 0, "0.000/GQ"),
        row("Time", "", "00s"),
        row("Gold", 0, "0/GQ"),
        row("TP", 0, "0.000/GQ"),
        row("Trains", 0, "0.000/GQ"),
        row("Pracs", 0, "0.000/GQ"),
    ]
    assert shown(content)[19] == row("GQ Mobs QP", 4, "4.000/GQ")


def test_gqs_without_a_current_row_show_no_tab(db: "Sqldb") -> None:
    """The original raised a script error with no current row; the old tab stays."""
    add(db, "stats", name="Tester", milestone="old")
    add(db, "gquests", won=1)
    assert gqs_tab(db.select, 5, 1, strip, when, SET_COMMAND) is None


# the Kills tab


def seed_kills(db: "Sqldb") -> None:
    """Two kills: a plain one and a long-named vorpal one with no experience."""
    add_stats(db, monsterskilled=100)
    add(
        db, "mobkills", name="a rat", xp=10, rarexp=0, bonusxp=0, blessingxp=0, totalxp=10,
        noexp=0, gold=5, tp=0, level=LEVEL_403,
    )  # fmt: skip
    add(
        db, "mobkills", name="@Ra very long mob name indeed@w", xp=20, rarexp=5, bonusxp=3,
        blessingxp=2, totalxp=30, noexp=1, gold=12, tp=1, vorpal=1, wielded_weapon="sword",
        second_weapon="dagger", level=7,
    )  # fmt: skip


def test_kills_summary_rows(db: "Sqldb") -> None:
    """Every row of the two Kills summary blocks."""
    seed_kills(db)
    content = kills_tab(db.select, 5, strip)
    assert content is not None
    assert shown(content)[:23] == [
        row("DB Stats", "Total", "In DB"),
        DASHES,
        row("Total Overall", 100, 2),
        row("Mobs w/ Rare", "", 1),
        row("Mobs w/ Bonus", "", 1),
        row("Mobs w/ Bless", "", 1),
        "",
        row("Stats", "Total", "Average"),
        DASHES,
        row("XP", 30, "15.000/Kill"),
        row("Rare XP", 5, "5.000/Kill"),
        row("Double XP", 3, "3.000/Kill"),
        row("Blessing XP", 2, "2.000/Kill"),
        row("All XP", 35, "20.000/Kill"),
        row("Gold", 17, "8.500/Kill"),
        row("TP", 1, "0.500/Kill"),
        row("Vorpal", 1, "0.500/Kill"),
        row("Assassinate", 0, "0.000/Kill"),
        row("Slit", 0, "0.000/Kill"),
        row("Banishment", 0, "0.000/Kill"),
        row("Deathblow", 0, "0.000/Kill"),
        row("Disintegrate", 0, "0.000/Kill"),
        "",
    ]


def test_kills_headers_are_aligned_with_their_columns(db: "Sqldb") -> None:
    """The S and Gold headers sit over the S and Gold data (the misalignment is fixed)."""
    seed_kills(db)
    content = kills_tab(db.select, 5, strip)
    assert content is not None
    header = shown(content)[-2]
    assert header == cells("Lvl ", "Mob" + " " * 15 + " ", " XP ", "OXP ", "TP ", " S ", "Gold ")
    row_text = text(content.rows[0].summary)
    assert row_text.index("V") == header.index("S")
    assert row_text.index("12") == header.index("Gold")
    assert shown(content)[-3] == "-" * 17 + "  Last 5  " + "-" * 17


def test_kills_rows(db: "Sqldb") -> None:
    """Rows: Lvl, Mob cut at 18, XP, OXP, TP, S, Gold; red XP and OXP when noexp."""
    seed_kills(db)
    content = kills_tab(db.select, 5, strip)
    assert content is not None
    vorpal, rat = content.rows
    assert text(vorpal.summary) == cells(
        "  7 ", "a very long mob na ", " 30 ", " DE ", " 1 ", " V ", "12"
    )
    assert text(rat.summary) == cells(
        "  1 ", "a rat" + " " * 13 + " ", " 10 ", "    ", " 0 ", "   ", "5"
    )


def test_kills_noexp_colours_xp_and_oxp_red(db: "Sqldb") -> None:
    """A kill with noexp=1 shows XP and OXP in red, one with noexp=0 in white."""
    seed_kills(db)
    content = kills_tab(db.select, 5, strip)
    assert content is not None
    vorpal, rat = content.rows
    assert [segment.text for segment in vorpal.summary.segments] == [  # type: ignore[union-attr]
        "@W  7 ",
        "@Wa very long mob na ",
        "@R 30 ",
        "@R DE ",
        "@W 1 ",
        "@W V ",
        "@W12",
    ]
    assert [segment.text for segment in rat.summary.segments][2:4] == [  # type: ignore[union-attr]
        "@W 10 ",
        "@W    ",
    ]


def test_kills_header_tooltips(db: "Sqldb") -> None:
    """Every header has the hint of the original."""
    seed_kills(db)
    content = kills_tab(db.select, 5, strip)
    assert content is not None
    assert tips(content.lines[-2]) == [
        ("Lvl", "Level"),
        ("Mob", "Mob name"),
        ("XP", "XP"),
        ("OXP", "Other XP (D for Double, E for Blessing)"),
        ("TP", "Trivia Mob"),
        ("S", "Killed by an insta-kill spell/skill"),
        ("Gold", "Gold"),
    ]


def test_kills_row_tooltips(db: "Sqldb") -> None:
    """The full name, the XP parts, the OXP hint and the insta-kill hint on their cells."""
    seed_kills(db)
    content = kills_tab(db.select, 5, strip)
    assert content is not None
    vorpal, rat = content.rows
    assert vorpal.body == [] and rat.body == []
    assert tips(vorpal.summary) == [
        ("7", "Level"),
        ("a very long mob na", "a very long mob name indeed"),
        ("30", "20(XP) + 5(Rare) + 3(Dbl) + 2(Blessing)"),
        ("DE", "Dbl Blessing"),
        ("1", "Trivia Mob"),
        ("V", "Vorpal - W: sword S: dagger"),
        ("12", "Gold"),
    ]
    assert tips(rat.summary) == [
        ("1", "Level"),
        ("a rat", "a rat"),
        ("10", "10(XP)"),
        ("0", "Trivia Mob"),
        ("5", "Gold"),
    ]


@pytest.mark.parametrize(
    ("column", "letter", "hint"),
    [
        ("vorpal", "V", "Vorpal - W: sword S: dagger"),
        ("banishment", "B", "Banishment"),
        ("assassinate", "A", "Assassinate"),
        ("slit", "S", "Slit"),
        ("deathblow", "D", "Deathblow"),
        ("disintegrate", "I", "Disintegrate"),
    ],
)
def test_kills_s_column_per_flag(db: "Sqldb", column: str, letter: str, hint: str) -> None:
    """Each insta-kill flag has its letter and hint."""
    add_stats(db)
    add(
        db, "mobkills", name="m", wielded_weapon="sword", second_weapon="dagger", level=1,
        **{column: 1},
    )  # fmt: skip
    content = kills_tab(db.select, 5, strip)
    assert content is not None
    assert text(content.rows[0].summary).endswith(f" {letter} 0")
    assert (letter, hint) in tips(content.rows[0].summary)


def test_kills_s_column_blank_without_a_flag(db: "Sqldb") -> None:
    """With no flag the S column is blank and has no hint."""
    add_stats(db)
    add(db, "mobkills", name="m", level=1)
    content = kills_tab(db.select, 5, strip)
    assert content is not None
    # the blank S cell and the blank OXP cell have no tooltip
    assert [cell for cell, _ in tips(content.rows[0].summary)] == ["1", "m", "0", "0", "0"]
    assert text(content.rows[0].summary).endswith(" 0    0")


def test_kills_xp_hint_parts_only_when_not_zero(db: "Sqldb") -> None:
    """Each XP part shows only when it is not 0, and the OXP letters follow them."""
    add_stats(db)
    add(db, "mobkills", name="m", xp=4, rarexp=2, bonusxp=0, blessingxp=0, level=1)
    add(db, "mobkills", name="m", xp=4, rarexp=0, bonusxp=3, blessingxp=0, level=1)
    add(db, "mobkills", name="m", xp=4, rarexp=0, bonusxp=0, blessingxp=1, level=1)
    content = kills_tab(db.select, 5, strip)
    assert content is not None
    blessing, double, rare = content.rows
    assert tips(rare.summary)[2] == ("0", "4(XP) + 2(Rare)")
    assert tips(double.summary)[2:4] == [("0", "4(XP) + 3(Dbl)"), ("D", "Dbl")]
    assert tips(blessing.summary)[2:4] == [("0", "4(XP) + 1(Blessing)"), ("E", "Blessing")]
    assert text(double.summary)[27:31] == "  D "
    assert text(blessing.summary)[27:31] == "  E "
    assert text(rare.summary)[27:31] == "    "


def test_kills_tp_zero_shows_as_zero(db: "Sqldb") -> None:
    """tp 0 shows as 0: the original tostring(v.tp or "") keeps a zero."""
    add_stats(db)
    add(db, "mobkills", name="m", tp=0, level=1)
    content = kills_tab(db.select, 5, strip)
    assert content is not None
    assert " 0 " in text(content.rows[0].summary)


def test_kills_without_a_current_row_still_shows(db: "Sqldb") -> None:
    """With no current row the overall count is 0, as in the original."""
    add(db, "stats", name="Tester", milestone="old")
    add(db, "mobkills", name="m", level=1)
    content = kills_tab(db.select, 5, strip)
    assert content is not None
    assert shown(content)[2] == row("Total Overall", 0, 1)


def test_kills_mob_name_escapes_at_signs(db: "Sqldb") -> None:
    """An @ in a name stays literal in the row and its tooltip."""
    add_stats(db)
    add(db, "mobkills", name="a @@ b", level=1)
    content = kills_tab(db.select, 5, strip)
    assert content is not None
    assert text(content.rows[0].summary).startswith("  1 a @ b")
    assert tips(content.rows[0].summary)[1][1] == "a @ b"


# every tab


def test_maxitems_limits_the_rows_and_names_the_count(db: "Sqldb") -> None:
    """maxitems 2 shows the 2 newest rows and says Last 2."""
    add_stats(db)
    for index in range(1, 5):
        add(db, "mobkills", name=f"mob {index}", level=1)
    content = kills_tab(db.select, 2, strip)
    assert content is not None
    assert [tips(item.summary)[1][1] for item in content.rows] == ["mob 4", "mob 3"]
    assert shown(content)[-3] == "-" * 17 + "  Last 2  " + "-" * 17


def test_last_n_title_truncates_the_dash_count_like_lua(db: "Sqldb") -> None:
    """maxitems 10 gives a 11 character title and 16 dashes each side, 43 wide in all."""
    add_stats(db)
    add(db, "mobkills", name="m", level=1)
    content = kills_tab(db.select, 10, strip)
    assert content is not None
    assert shown(content)[-3] == "-" * 16 + "  Last 10  " + "-" * 16


def test_format_when_is_the_percent_c_of_the_local_time() -> None:
    """The times are os.date("%c", t)."""
    assert format_when(1000) == time.strftime("%c", time.localtime(1000))


@pytest.mark.parametrize("name", list(TABS))
def test_no_tab_has_a_column_key_and_only_cp_and_gq_rows_expand(db: "Sqldb", name: str) -> None:
    """The hints are tooltips: no tab has a key, and only the rows with a mob list have a body."""
    seed_levels(db)
    seed_quests(db)
    seed_cps(db)
    seed_gqs(db)
    seed_kills(db)
    content = TABS[name](db)
    assert content is not None
    assert not hasattr(content, "key")
    assert not any("Column key" in text(line) for line in content.lines)
    for item in content.rows:
        assert bool(item.body) == (name in ("cps", "gqs"))


def test_every_tooltip_is_valid_for_a_view(db: "Sqldb") -> None:
    """Each tooltip is 1 to 1024 characters with no control character but newline."""
    seed_levels(db)
    seed_quests(db)
    seed_cps(db)
    seed_gqs(db)
    seed_kills(db)
    found = 0
    for name in TABS:
        content = TABS[name](db)
        assert content is not None
        for line in [*content.lines, *(item.summary for item in content.rows)]:
            if not isinstance(line, LinkLine):
                continue
            for segment in line.segments:
                if segment.tooltip is not None:
                    found += 1
                    assert 1 <= len(segment.tooltip) <= 1024
                    assert all(char == "\n" or char >= " " for char in segment.tooltip)
    assert found > 50
