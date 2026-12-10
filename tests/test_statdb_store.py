"""Tests for the statdb store, over a real database in a temporary directory."""

import copy
from collections.abc import Iterator
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest
from statdb_support import make_db

if TYPE_CHECKING:
    from bastproxy.plugins.core.sqldb.libs._sqlite import Sqldb

    from aardwolf.statdb.libs import StatStore


@pytest.fixture(autouse=True)
def home(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Importing bastproxy needs an existing BASTPROXY_HOME."""
    home_dir = tmp_path / "home"
    home_dir.mkdir()
    monkeypatch.setenv("BASTPROXY_HOME", str(home_dir))


@pytest.fixture
def db(tmp_path: Path) -> "Iterator[Sqldb]":
    """A fresh statdb database."""
    database = make_db(tmp_path / "db")
    yield database
    database.close()


@pytest.fixture
def store(db: "Sqldb") -> "StatStore":
    """A store over the fresh database."""
    from aardwolf.statdb.libs import StatStore

    return StatStore(db)


WHOIS: dict[str, Any] = {
    "name": "Tester",
    "level": 10,
    "totallevels": 10,
    "remorts": 2,
    "tiers": 0,
    "race": "elf",
    "sex": "female",
    "subclass": "none",
    "powerupsall": 2,
    "powerupsmort": 1,
    "classes": [{"remort": 1, "class": "mag"}, {"remort": 2, "class": "thief"}],
}


def _current(db: "Sqldb") -> dict[str, Any]:
    return db.select("SELECT * FROM stats WHERE milestone = 'current'")[0]


def test_stored_name(store: "StatStore") -> None:
    """The stored name is None without a row or a name, then the saved name."""
    assert store.stored_name() is None
    store.save_whois({**WHOIS, "name": "  "})
    assert store.stored_name() is None
    store.save_whois(WHOIS)
    assert store.stored_name() == "Tester"


def test_whois_first_inserts_current_and_start(store: "StatStore", db: "Sqldb") -> None:
    """The first whois inserts the current row and a start milestone."""
    store.save_whois(WHOIS)
    rows = db.select("SELECT milestone, name, totaltrivia, time FROM stats ORDER BY stat_id")
    assert [row["milestone"] for row in rows] == ["current", "start"]
    assert rows[0]["name"] == "Tester"
    assert rows[0]["totaltrivia"] == 0
    assert rows[1]["time"] > 0


def test_whois_stats_are_read_from_the_nested_stats_key(store: "StatStore", db: "Sqldb") -> None:
    """The stat lines of a whois arrive under ``stats`` and are saved as columns (#43)."""
    payload = {**WHOIS, "stats": {"monsterskilled": "456", "questscomplete": "12", "bogus": "1"}}
    store.save_whois(payload)
    row = _current(db)
    assert row["monsterskilled"] == 456
    assert row["questscomplete"] == 12
    assert row["name"] == "Tester"
    assert "stats" in payload
    store.save_whois({**payload, "stats": {"monsterskilled": "500"}})
    assert _current(db)["monsterskilled"] == 500


def test_whois_classes_from_abbreviations_and_full_names(store: "StatStore", db: "Sqldb") -> None:
    """Abbreviated and full class names both set the remort of the full-name row."""
    store.save_whois(WHOIS)
    assert store.get_classes() == ["mage", "thief"]
    whois = copy.deepcopy(WHOIS)
    whois["classes"] = [
        {"remort": 1, "class": "mage"},
        {"remort": 2, "class": "thi"},
        {"remort": 3, "class": "warrior"},
    ]
    store.save_whois(whois)
    assert store.get_classes() == ["mage", "thief", "warrior"]
    assert db.select("SELECT remort FROM classes WHERE class = 'warrior'") == [{"remort": 3}]


def test_whois_again_updates_current_and_keeps_trivia(store: "StatStore", db: "Sqldb") -> None:
    """A later whois updates the current row, keeps its trivia and adds no row."""
    store.save_whois(WHOIS)
    store.add_to_stat("totaltrivia", 7)
    store.save_whois({**WHOIS, "totallevels": 12, "level": 12, "bogus": "ignored"})
    current = _current(db)
    assert (current["totallevels"], current["totaltrivia"], current["time"]) == (12, 7, 0)
    assert len(db.select("SELECT * FROM stats")) == 2


def test_quest_complete_and_failed(store: "StatStore", db: "Sqldb") -> None:
    """A quest counts completed or failed, adds qp and trivia and saves the row."""
    store.save_whois(WHOIS)
    done = store.save_quest({"totqp": 25, "tp": 2, "qp": 20, "failed": 0, "mobname": "a rat"})
    failed = store.save_quest({"totqp": 99, "tp": 9, "failed": 1})
    assert (done, failed) == (1, 2)
    current = _current(db)
    assert (current["questscomplete"], current["questsfailed"]) == (1, 1)
    assert (current["qpearned"], current["totaltrivia"]) == (25, 2)
    assert db.select("SELECT mobname, failed FROM quests ORDER BY quest_id") == [
        {"mobname": "a rat", "failed": 0},
        {"mobname": "Unknown", "failed": 1},
    ]


def test_campaign_saves_mobs_with_its_id(store: "StatStore", db: "Sqldb") -> None:
    """A campaign adds to the counters and saves its mobs under its id."""
    store.save_whois(WHOIS)
    mobs = [{"name": "a goblin", "location": "Forest"}, {"name": "an orc", "location": "Hills"}]
    info = {"qp": 30, "tp": 1, "failed": 0, "mobs": mobs}
    before = copy.deepcopy(info)
    assert store.save_cp(info) == 1
    assert store.save_cp({"failed": 1, "mobs": []}) == 2
    assert info == before
    current = _current(db)
    assert (current["campaignsdone"], current["campaignsfld"], current["qpearned"]) == (1, 1, 30)
    assert [row["cp_id"] for row in db.select("SELECT cp_id FROM cpmobs")] == [1, 1]


def test_gquest_won_counts_only_when_won(store: "StatStore", db: "Sqldb") -> None:
    """A global quest adds its qp and mobs, and counts a win only when won."""
    store.save_whois(WHOIS)
    mobs = [{"num": 3, "name": "a troll", "location": "Cave"}]
    store.save_gq({"qp": 40, "qpmobs": 10, "tp": 2, "won": 1, "mobs": mobs})
    store.save_gq({"qp": 0, "qpmobs": 5, "tp": 0, "won": 0, "mobs": []})
    current = _current(db)
    assert (current["gquestswon"], current["qpearned"], current["totaltrivia"]) == (1, 55, 2)
    assert db.select("SELECT gq_id, num FROM gqmobs") == [{"gq_id": 1, "num": 3}]


def test_level_with_a_total_sets_the_stats(store: "StatStore", db: "Sqldb") -> None:
    """A level event with a total level sets totallevels and level, and adds its milestone."""
    store.save_whois(WHOIS)
    assert store.save_level({"type": "level", "totallevels": 11, "level": 11, "starttime": 50}) == 1
    current = _current(db)
    assert (current["totallevels"], current["level"]) == (11, 11)
    assert db.select("SELECT level, finishtime FROM levels") == [{"level": 11, "finishtime": -1}]
    assert store.get_milestone("11") is not None


def test_level_without_a_total_adds_one(store: "StatStore", db: "Sqldb") -> None:
    """Without a total level, the level adds one and takes the stored total."""
    store.save_whois(WHOIS)
    store.save_level({"type": "level", "starttime": 50})
    current = _current(db)
    assert (current["totallevels"], current["level"]) == (11, 11)
    assert db.select("SELECT level FROM levels") == [{"level": 11}]
    assert store.get_milestone("11") is not None


def test_pup_counts_and_saving_leaves_the_previous_row(store: "StatStore", db: "Sqldb") -> None:
    """A pup counts and adds no milestone; saving it never changes the previous row."""
    store.save_whois(WHOIS)
    store.save_level({"type": "level", "totallevels": 11, "starttime": 50})
    store.save_level({"type": "pup", "totallevels": 11, "starttime": 80})
    assert _current(db)["powerupsall"] == 3
    assert db.select("SELECT starttime, finishtime FROM levels ORDER BY level_id") == [
        {"starttime": 50, "finishtime": -1},
        {"starttime": 80, "finishtime": -1},
    ]
    assert [row["milestone"] for row in db.select("SELECT milestone FROM stats")].count("11") == 1


def test_mobkill(store: "StatStore", db: "Sqldb") -> None:
    """A mob kill adds a kill and its trivia."""
    store.save_whois(WHOIS)
    store.save_mobkill({"name": "a rat", "tp": 1, "xp": 5})
    store.save_mobkill({"name": "a bat", "tp": 0})
    current = _current(db)
    assert (current["monsterskilled"], current["totaltrivia"]) == (2, 1)
    assert db.select("SELECT name, xp FROM mobkills")[0] == {"name": "a rat", "xp": 5}


def test_recent_mobkills(store: "StatStore") -> None:
    """The recent kills come newest first and are limited by the count."""
    assert store.recent_mobkills(5) == []
    store.save_whois(WHOIS)
    for name in ("a rat", "a bat", "a cat"):
        store.save_mobkill({"name": name})
    assert [row["name"] for row in store.recent_mobkills(5)] == ["a cat", "a bat", "a rat"]
    assert [row["name"] for row in store.recent_mobkills(2)] == ["a cat", "a bat"]


def test_recent_mobkills_by_name(store: "StatStore") -> None:
    """A name matches as a literal part of the mob name, any ASCII case, newest first."""
    store.save_whois(WHOIS)
    for name in ("a Rat", "a bat", "100% rat_x", "a ratxx", "it's \\ rat", "a rat"):
        store.save_mobkill({"name": name})

    def names(text: str, count: int = 10) -> list[object]:
        return [row["name"] for row in store.recent_mobkills(count, text)]

    assert names("RAT") == ["a rat", "it's \\ rat", "a ratxx", "100% rat_x", "a Rat"]
    assert names("rat", 2) == ["a rat", "it's \\ rat"]
    assert names("% rat") == ["100% rat_x"]
    assert names("t_x") == ["100% rat_x"]
    assert names("%") == ["100% rat_x"]
    assert names("_") == ["100% rat_x"]
    assert names("'s \\ ") == ["it's \\ rat"]
    assert names("\\") == ["it's \\ rat"]
    assert names("x'; DROP TABLE mobkills; --") == []
    assert names("nothing") == []
    assert len(store.recent_mobkills(10)) == 6


def test_payload_is_not_changed(store: "StatStore") -> None:
    """No save method changes the dict it is given."""
    store.save_whois(WHOIS)
    payloads: list[dict[str, Any]] = [
        {"totqp": 1, "tp": 1, "failed": 0},
        {"qp": 1, "tp": 0, "mobs": [{"name": "a"}]},
        {"qp": 1, "qpmobs": 1, "won": 1, "mobs": [{"num": 1, "name": "a"}]},
        {"type": "level", "totallevels": 12, "starttime": 3},
        {"name": "a", "tp": 1},
    ]
    methods = [
        store.save_quest,
        store.save_cp,
        store.save_gq,
        store.save_level,
        store.save_mobkill,
    ]
    for method, payload in zip(methods, payloads, strict=True):
        before = copy.deepcopy(payload)
        method(payload)
        assert payload == before
    before_whois = copy.deepcopy(WHOIS)
    store.save_whois(WHOIS)
    assert before_whois == WHOIS


def test_unknown_stat_runs_no_sql(
    store: "StatStore", db: "Sqldb", monkeypatch: pytest.MonkeyPatch
) -> None:
    """set_stat and add_to_stat refuse an unknown column and an injection attempt."""
    store.save_whois(WHOIS)
    calls: list[str] = []
    original = db.modify

    def spy(sql: str, data: object = None) -> tuple[int | None, Any]:
        calls.append(sql)
        return original(sql, data)

    monkeypatch.setattr(db, "modify", spy)
    assert store.set_stat("nothing", 1) is False
    assert store.add_to_stat("nothing", 1) is False
    assert store.set_stat("level = 1; DROP TABLE stats; --", 1) is False
    assert calls == []
    assert len(db.select("SELECT * FROM stats")) == 2


def test_add_to_stat_ignores_zero_and_negative(store: "StatStore", db: "Sqldb") -> None:
    """Adding zero or less changes nothing and counts as done."""
    store.save_whois(WHOIS)
    assert store.add_to_stat("timeskilled", 0) is True
    assert store.add_to_stat("timeskilled", -3) is True
    assert store.add_to_stat("timeskilled", None) is True
    assert store.get_stat("timeskilled") == 0
    store.record_death()
    assert store.get_stat("timeskilled") == 1


def test_values_are_bound_not_pasted(store: "StatStore", db: "Sqldb") -> None:
    """Quotes in an event value are stored as text."""
    store.save_whois(WHOIS)
    store.save_mobkill({"name": "a\"b'; DROP TABLE stats; --", "tp": 0})
    assert db.select("SELECT name FROM mobkills")[0]["name"] == "a\"b'; DROP TABLE stats; --"
    assert len(db.select("SELECT * FROM stats")) == 2
    assert store.get_milestone("x' OR '1'='1") is None


def test_duplicate_and_empty_milestones_are_refused(store: "StatStore") -> None:
    """A milestone name that exists, an empty one, or one with no stats returns -1."""
    assert store.add_milestone("early") == -1
    store.save_whois(WHOIS)
    assert store.add_milestone("early") > 0
    assert store.add_milestone("early") == -1
    assert store.add_milestone("") == -1


def test_hero_milestone_names(store: "StatStore") -> None:
    """The milestone name is tier, remort and level, and shows redos at tier 9."""
    assert store.hero_milestone(1) == "t0r1l1"
    assert store.hero_milestone(1407 + 201 + 5) == "t1r2l5"
    assert store.hero_milestone(9 * 1407 + 3) == "t9+0r1l3"
    assert store.hero_milestone(10 * 1407 + 202) == "t9+1r2l1"


def test_apply_remort(store: "StatStore", db: "Sqldb") -> None:
    """A remort sets remorts, tiers and the total level, and puts the level back to 1."""
    store.save_whois(WHOIS)
    store.apply_remort("3", 1, 1700)
    current = _current(db)
    assert (current["remorts"], current["tiers"], current["totallevels"], current["level"]) == (
        3,
        1,
        1700,
        1,
    )


def test_classes_reset(store: "StatStore") -> None:
    """Resetting the classes takes every remort back to -1."""
    store.save_whois(WHOIS)
    store.reset_classes()
    assert store.get_classes() == []


def test_class_names_ignores_bad_items() -> None:
    """Whois classes that are not a list of class and remort mappings give nothing."""
    from aardwolf.statdb.libs import class_names

    assert class_names(None) == []
    assert class_names([1, {"class": "mag"}]) == []
    assert class_names([{"class": "MAG", "remort": 1}]) == [{"class": "mage", "remort": 1}]


def test_on_milestone_is_called_for_an_added_milestone(db: "Sqldb") -> None:
    """The hook gets the name after the insert, and not for a refused or powerup change."""
    from aardwolf.statdb.libs import StatStore

    added: list[str] = []
    store = StatStore(db, on_milestone=added.append)
    assert store.add_milestone("early") == -1
    store.save_whois(WHOIS)
    assert added == ["start"]
    assert store.add_milestone("early") > 0
    assert added == ["start", "early"]
    assert store.add_milestone("early") == -1
    assert store.add_milestone("") == -1
    store.save_level({"type": "pup", "level": 10, "totallevels": 10, "starttime": 5})
    assert added == ["start", "early"]


def test_recent_mobkills_exact(store: "StatStore") -> None:
    """Exact matches the whole mob name, ignoring ASCII case; wildcard characters are literal."""
    store.save_whois(WHOIS)
    for name in ("A Cat", "a cat lord", "the a cat", "a cat", "100% cat", "x_y", "xay"):
        store.save_mobkill({"name": name})

    def names(text: str, exact: bool = True) -> list[object]:
        return [row["name"] for row in store.recent_mobkills(10, text, exact)]

    assert names("a cat") == ["a cat", "A Cat"]
    assert names("A CAT") == ["a cat", "A Cat"]
    assert names("cat") == []
    assert names("a cat", exact=False) == ["a cat", "the a cat", "a cat lord", "A Cat"]
    assert names("%") == []
    assert names("100%") == []
    assert names("100% cat") == ["100% cat"]
    assert names("x_y") == ["x_y"]
    assert names("x%y") == []
    assert names("a cat' OR '1'='1") == []
    assert [row["name"] for row in store.recent_mobkills(1, "a cat", True)] == ["a cat"]
    assert len(store.recent_mobkills(10, "", True)) == 7


def _kill(store: "StatStore", name: str, room: object = None) -> None:
    """Save one kill of a made-up mob; a None room leaves the column at its default."""
    info: dict[str, Any] = {"name": name}
    if room is not None:
        info["room_id"] = room
    store.save_mobkill(info)


def test_mobkill_rooms_groups_counts_and_orders(store: "StatStore") -> None:
    """Rooms group by mob and room, most kills first, then name and room."""
    store.save_whois(WHOIS)
    for name, room in (
        ("a rat", 100),
        ("a rat", 200),
        ("a rat", 200),
        ("a bat", 300),
        ("a bat", 50),
        ("a rat", 100),
        ("a rat", 100),
    ):
        _kill(store, name, room)
    assert store.mobkill_rooms("a") == [
        {"name": "a rat", "room_id": 100, "kills": 3},
        {"name": "a rat", "room_id": 200, "kills": 2},
        {"name": "a bat", "room_id": 50, "kills": 1},
        {"name": "a bat", "room_id": 300, "kills": 1},
    ]
    rows = store.mobkill_rooms("rat")
    assert all(type(r["room_id"]) is int and type(r["kills"]) is int for r in rows)


def test_mobkill_rooms_substring_and_exact_ignore_case(store: "StatStore") -> None:
    """A substring matches part of a name, exact the whole name, both in any ASCII case."""
    store.save_whois(WHOIS)
    for name in ("A Rat", "a ratxx", "a bat"):
        _kill(store, name, 10)
    assert [r["name"] for r in store.mobkill_rooms("RAT")] == ["A Rat", "a ratxx"]
    assert [r["name"] for r in store.mobkill_rooms("a rat", exact=True)] == ["A Rat"]
    assert store.mobkill_rooms("rat", exact=True) == []


def test_mobkill_rooms_leaves_out_unknown_rooms(store: "StatStore") -> None:
    """Room ids 0, -1, -2 and the column default are not real rooms."""
    store.save_whois(WHOIS)
    for room in (0, -1, -2, None):
        _kill(store, "a rat", room)
    assert store.mobkill_rooms("rat") == []
    _kill(store, "a rat", 7)
    assert store.mobkill_rooms("rat") == [{"name": "a rat", "room_id": 7, "kills": 1}]


def test_mobkill_rooms_leaves_out_non_numeric_rooms(store: "StatStore", db: "Sqldb") -> None:
    """A text or NULL room id is dropped."""
    store.save_whois(WHOIS)
    _kill(store, "a rat", 5)
    db.modify("INSERT INTO mobkills (name, room_id) VALUES ('a rat', 'abc')")
    db.modify("INSERT INTO mobkills (name, room_id) VALUES ('a rat', NULL)")
    assert store.mobkill_rooms("rat") == [{"name": "a rat", "room_id": 5, "kills": 1}]


def test_mobkill_rooms_matches_text_literally(store: "StatStore", db: "Sqldb") -> None:
    """%, _ and a backslash match themselves, and an injection-like name matches nothing."""
    store.save_whois(WHOIS)
    for name in ("100% rat_x", "a ratxx", "it's \\ rat"):
        _kill(store, name, 9)

    def names(text: str) -> list[object]:
        return [row["name"] for row in store.mobkill_rooms(text)]

    assert names("%") == ["100% rat_x"]
    assert names("t_x") == ["100% rat_x"]
    assert names("\\") == ["it's \\ rat"]
    assert names("x'; DROP TABLE mobkills; --") == []
    assert len(db.select("SELECT * FROM mobkills")) == 3


@pytest.mark.parametrize("name", ["", " ", "\t "])
def test_mobkill_rooms_empty_name_gives_nothing(store: "StatStore", name: str) -> None:
    """An empty or blank name returns no rows, not every mob."""
    store.save_whois(WHOIS)
    _kill(store, "a rat", 9)
    assert store.mobkill_rooms(name) == []
    assert store.mobkill_rooms(name, exact=True) == []


def _summary_kill(store: "StatStore", name: str, **columns: int) -> None:
    """Save one kill of a made-up mob with the given columns."""
    store.save_mobkill({"name": name, **columns})


def test_mobkill_summary_exact_and_substring(store: "StatStore") -> None:
    """Exact matches the whole name and substring a part, both ignoring case."""
    store.save_whois(WHOIS)
    for name in ("A Rat", "a ratxx", "a bat"):
        _summary_kill(store, name, room_id=10)
    assert [s["name"] for s in store.mobkill_summary("RAT")] == ["A Rat", "a ratxx"]
    exact = store.mobkill_summary("a rat", exact=True)
    assert exact == [
        {
            "name": "A Rat",
            "kills": 1,
            "levels": [],
            "xp_kills": 0,
            "total_xp": 0,
            "rooms": [{"room_id": 10, "kills": 1}],
        }
    ]
    assert store.mobkill_summary("rat", exact=True) == []
    assert store.mobkill_summary("  ") == []


def test_mobkill_summary_kills_without_a_room_add_no_room(store: "StatStore") -> None:
    """Every kill counts, rooms list real rooms only, most kills first."""
    store.save_whois(WHOIS)
    for room in (-2, 0, -1, 9, 7, 7):
        _summary_kill(store, "a rat", room_id=room)
    _summary_kill(store, "a rat")
    [summary] = store.mobkill_summary("a rat", exact=True)
    assert summary["kills"] == 7
    assert summary["rooms"] == [{"room_id": 7, "kills": 2}, {"room_id": 9, "kills": 1}]


def test_mobkill_summary_levels_modulo_deduplicated_sorted(store: "StatStore") -> None:
    """Levels are level % 201, distinct, sorted, with -1 ignored."""
    store.save_whois(WHOIS)
    for level in (50, 201 + 5, 5, -1, 202, 50, 201):
        _summary_kill(store, "a rat", level=level)
    [summary] = store.mobkill_summary("a rat", exact=True)
    assert summary["levels"] == [0, 1, 5, 50]
    assert summary["kills"] == 7


def test_mobkill_summary_xp_counts_non_zero_xp_only(store: "StatStore") -> None:
    """xp_kills and total_xp cover only the kills whose xp is not 0."""
    store.save_whois(WHOIS)
    _summary_kill(store, "a rat", xp=5, totalxp=12)
    _summary_kill(store, "a rat", xp=3, totalxp=8)
    _summary_kill(store, "a rat", xp=0, totalxp=100)
    _summary_kill(store, "a rat")
    [summary] = store.mobkill_summary("a rat", exact=True)
    assert (summary["kills"], summary["xp_kills"], summary["total_xp"]) == (4, 2, 8)


def test_mobkill_summary_percent_and_underscore_are_wildcards(store: "StatStore") -> None:
    """In a substring match ``%`` and ``_`` act as wildcards, and a quote is only data."""
    store.save_whois(WHOIS)
    for name in ("a rat", "a bat", "a big cat", "the rat's"):
        _summary_kill(store, name)
    assert [s["name"] for s in store.mobkill_summary("a%at")] == ["a bat", "a big cat", "a rat"]
    assert [s["name"] for s in store.mobkill_summary("a _at")] == ["a bat", "a rat"]
    assert [s["name"] for s in store.mobkill_summary("rat's")] == ["the rat's"]
    assert store.mobkill_summary("a%at", exact=True) == []


BLESSING: dict[str, Any] = {
    "time": 1_796_000_000,
    "level": 120,
    "rows": [
        {"kind": "expkills", "text": "Next 65 mobs killed", "count": 65, "left": 64800},
        {"kind": "cptrivia", "text": "Next campaign", "count": None, "left": 64800},
        "not a row",
    ],
    "rewards": [
        {"kind": "gold", "text": "420,000 additional gold", "amount": 420000},
        {"kind": "other", "text": "a token", "amount": None},
        None,
    ],
}


def test_save_blessing_stores_the_blessing_and_its_items(store: "StatStore", db: "Sqldb") -> None:
    """A blessing is one row, with a timed item per row and a one-time item per reward."""
    assert store.save_blessing(BLESSING) == 1
    assert db.select("SELECT time, level FROM blessings") == [{"time": 1_796_000_000, "level": 120}]
    items = db.select(
        "SELECT blessing_id, kind, text, amount, seconds, onetime FROM blessingitems "
        "ORDER BY item_id"
    )
    assert items == [
        {"blessing_id": 1, "kind": "expkills", "text": "Next 65 mobs killed", "amount": 65,
         "seconds": 64800, "onetime": 0},
        {"blessing_id": 1, "kind": "cptrivia", "text": "Next campaign", "amount": None,
         "seconds": 64800, "onetime": 0},
        {"blessing_id": 1, "kind": "gold", "text": "420,000 additional gold", "amount": 420000,
         "seconds": None, "onetime": 1},
        {"blessing_id": 1, "kind": "other", "text": "a token", "amount": None,
         "seconds": None, "onetime": 1},
    ]  # fmt: skip
    assert store.save_blessing({"time": 5}) == 2
    assert len(db.select("SELECT * FROM blessingitems")) == 4


def test_save_blessing_with_nothing_given(store: "StatStore", db: "Sqldb") -> None:
    """An empty payload, or rows that are not lists, saves the blessing alone."""
    assert store.save_blessing({}) == 1
    assert store.save_blessing({"rows": "x", "rewards": 5}) == 2
    assert db.select("SELECT time, level FROM blessings ORDER BY blessing_id") == [
        {"time": 0, "level": -1},
        {"time": 0, "level": -1},
    ]
    assert db.select("SELECT * FROM blessingitems") == []
