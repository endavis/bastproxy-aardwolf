"""The database tabs of the statwin plugin: Levels, Quests, CPs, GQs and Kills. Pure helpers.

Each builder takes ``select``, a function that runs a select with bound parameters and gives the
rows as dicts, and returns a ``TabContent``, or None when the original would not have built the
tab: the database has no rows for it, or a value the original needed is missing. The plugin then
keeps the tab it has. The SQL of the original is copied; where it concatenated an id into the
text, the id is bound.
"""

from collections.abc import Callable, Sequence
from typing import Any

from ._statwin import (
    LIME,
    LSG,
    TEXT_COLOUR,
    WHITE,
    LinkLine,
    RowDetail,
    TabContent,
    convert_time,
    dash_line,
    escape,
    format_row,
    format_time,
    gq_last_n_line,
    header_line,
    key_lines,
    last_n_line,
    level_parts,
    lua_d,
    lua_int,
    lua_tostring,
    readable_number,
    seconds_to_dhms,
)

RED = "@R"

Select = Callable[[str, Sequence[Any]], list[dict[str, Any]]]
Strip = Callable[[str], str]
When = Callable[[float], str]

# the highest key of each table: the original's ``getlastrowid``
_LAST_ROW_SQL = {
    "stats": "SELECT MAX(stat_id) AS max FROM stats",
    "levels": "SELECT MAX(level_id) AS max FROM levels",
    "quests": "SELECT MAX(quest_id) AS max FROM quests",
    "campaigns": "SELECT MAX(cp_id) AS max FROM campaigns",
    "gquests": "SELECT MAX(gq_id) AS max FROM gquests",
    "mobkills": "SELECT MAX(mk_id) AS max FROM mobkills",
}
# the last rows of each table, newest first: the original's ``getlast``
_LAST_SQL = {
    "levels": "SELECT * FROM levels ORDER BY level_id DESC LIMIT ?",
    "quests": "SELECT * FROM quests ORDER BY quest_id DESC LIMIT ?",
    "campaigns": "SELECT * FROM campaigns ORDER BY cp_id DESC LIMIT ?",
    "mobkills": "SELECT * FROM mobkills ORDER BY mk_id DESC LIMIT ?",
    1: "SELECT * FROM gquests ORDER BY gq_id DESC LIMIT ?",
    2: "SELECT * FROM gquests WHERE won = 1 ORDER BY gq_id DESC LIMIT ?",
    3: "SELECT * FROM gquests WHERE won = 0 ORDER BY gq_id DESC LIMIT ?",
}

CURRENT_STATS_SQL = "SELECT {} FROM stats WHERE milestone = 'current'"

LEVELS_SQL = """SELECT AVG(trains) as avetrains,
                       AVG(bonustrains) as avebonustrains,
                       AVG(blessingtrains) as aveblessingtrains,
                       AVG(battlelearntrains) as avebattlelearntrains,
                       SUM(trains + bonustrains + blessingtrains + battlelearntrains)
                           as totaltrains,
                       SUM(pracs) as totalpracs,
                       COUNT(*) as indb
                FROM levels where type = 'level' and trains > 0"""
PUPS_SQL = """SELECT AVG(trains) as avetrains,
                     AVG(bonustrains) as avebonustrains,
                     AVG(blessingtrains) as aveblessingtrains,
                     AVG(battlelearntrains) as avebattlelearntrains,
                     SUM(trains + bonustrains + blessingtrains + battlelearntrains)
                         as totaltrains,
                     COUNT(*) as indb
              FROM levels where type = 'pup'"""
# the time of a level is the gap to the start of the next row; finishtime is never saved
LEVEL_TIME_SQL = """WITH timed AS (SELECT *, LEAD(starttime) OVER (ORDER BY level_id) AS nextstart
                                   FROM levels)
                    SELECT AVG(nextstart - starttime) as avetime FROM timed
                    where type = 'level' and trains > 0 and nextstart IS NOT NULL
                    and starttime > 0 and nextstart > 0"""
PUP_TIME_SQL = """WITH timed AS (SELECT *, LEAD(starttime) OVER (ORDER BY level_id) AS nextstart
                                 FROM levels)
                  SELECT AVG(nextstart - starttime) as avetime FROM timed
                  where type = 'pup' and nextstart IS NOT NULL
                  and starttime > 0 and nextstart > 0"""

QUEST_SQL = """SELECT AVG(finishtime - starttime) as avetime,
                      SUM(qp) as qp,
                      AVG(qp) as qpquestave,
                      SUM(tierqp) as tierqp,
                      AVG(tierqp) as tierqpave,
                      SUM(mccp) as mccp,
                      AVG(mccp) as mccpave,
                      SUM(lucky) as lucky,
                      AVG(lucky) as luckyave,
                      SUM(hardcore) as hardcore,
                      AVG(hardcore) as hardcoreave,
                      SUM(opk) as opk,
                      AVG(opk) as opkave,
                      SUM(tp) as tp,
                      AVG(tp) as tpave,
                      SUM(trains) as trains,
                      AVG(trains) as trainsave,
                      SUM(pracs) as pracs,
                      AVG(pracs) as pracsave,
                      COUNT(*) as qindb,
                      SUM(totqp) as dboverall,
                      AVG(totqp) as dboverallave,
                      SUM(gold) as gold,
                      AVG(gold) as avegold FROM quests where failed = 0"""
QUEST_FAILED_SQL = "SELECT COUNT(*) AS count FROM quests where failed != 0"

CP_SQL = (
    "SELECT AVG(finishtime - starttime) AS avetime, SUM(qp) AS qp, AVG(qp) AS qpcpave, "
    "SUM(tp) AS tp, AVG(tp) AS tpave, SUM(trains) AS trains, AVG(trains) AS trainsave, "
    "SUM(pracs) AS pracs, AVG(pracs) AS pracsave, COUNT(*) AS cindb, SUM(gold) AS gold, "
    "AVG(gold) AS avegold FROM campaigns where failed = 0"
)
CP_FAILED_SQL = "SELECT COUNT(*) AS count FROM campaigns where failed != 0"
CP_MOBCOUNT_SQL = "SELECT cp_id, count(*) as mobcount from cpmobs group by cp_id"
CP_MOBS_SQL = "SELECT * from cpmobs where cp_id = ? ORDER BY cpmob_id"

GQ_WON_SQL = """SELECT AVG(finishtime - starttime) as avetime,
                       SUM(qp) as qp,
                       AVG(qp) as qpave,
                       SUM(qpmobs) as qpmobs,
                       AVG(qpmobs) as qpmobsave,
                       SUM(tp) as tp,
                       AVG(tp) as tpave,
                       SUM(trains) as trains,
                       AVG(trains) as trainsave,
                       SUM(pracs) as pracs,
                       AVG(pracs) as pracsave,
                       COUNT(*) as indb,
                       SUM(gold) as gold,
                       AVG(gold) as avegold FROM gquests where won = 1"""
GQ_LOST_SQL = (
    "SELECT AVG(finishtime - starttime) AS avetime, SUM(qpmobs) AS qpmobs, "
    "AVG(qpmobs) AS qpmobsave, COUNT(*) AS indb FROM gquests where won != 1"
)
GQ_OVERALL_SQL = (
    "SELECT SUM(qpmobs + qp) AS overallqp, AVG(qpmobs + qp) AS overallqpave FROM gquests"
)
GQ_MOBCOUNT_SQL = "SELECT gq_id, SUM(num) as mobcount from gqmobs group by gq_id"
GQ_MOBS_SQL = "SELECT * from gqmobs where gq_id = ? ORDER BY gqmob_id"

KILLS_SQL = """SELECT SUM(xp) AS xp,
                      SUM(rarexp) AS rarexp,
                      SUM(bonusxp) AS bonusxp,
                      SUM(blessingxp) AS blessingxp,
                      AVG(xp) AS avexp,
                      AVG(totalxp) AS avetotalxp,
                      SUM(tp) AS tp,
                      SUM(vorpal) AS vorpal,
                      SUM(assassinate) AS assassinate,
                      SUM(disintegrate) AS disintegrate,
                      SUM(banishment) AS banishment,
                      SUM(slit) AS slit,
                      SUM(deathblow) AS deathblow,
                      SUM(gold) AS gold,
                      AVG(gold) AS avegold,
                      COUNT(*) AS indb FROM mobkills"""
KILLS_RARE_SQL = "SELECT AVG(rarexp) AS average, COUNT(*) AS count FROM mobkills where rarexp > 0"
KILLS_BONUS_SQL = (
    "SELECT AVG(bonusxp) AS average, COUNT(*) AS count FROM mobkills where bonusxp > 0"
)
KILLS_BLESSING_SQL = (
    "SELECT AVG(blessingxp) AS average, COUNT(*) AS count FROM mobkills where blessingxp > 0"
)


# helpers


def last_row_id(select: Select, table: str) -> int:
    """Return the highest key of a table, or 0 when it is empty."""
    rows = select(_LAST_ROW_SQL[table], ())
    value = rows[0]["max"] if rows else None
    return 0 if value is None else int(value)


def has_rows(select: Select, table: str) -> bool:
    """Return True when the stats table and the table have rows: the guard of the original."""
    return last_row_id(select, "stats") > 0 and last_row_id(select, table) > 0


def get_last(select: Select, which: str | int, count: int) -> list[dict[str, Any]]:
    """Return the last ``count`` rows of a table, newest first.

    ``which`` is the table, or for the global quests the filter, 1 all, 2 won, 3 lost.
    """
    return select(_LAST_SQL[which], (count,))


def _current(select: Select, columns: str) -> dict[str, Any] | None:
    """Return the columns of the ``current`` row of the stats table, None when it is not there."""
    rows = select(CURRENT_STATS_SQL.format(columns), ())
    return rows[-1] if rows else None


def _first(select: Select, sql: str, params: Sequence[Any] = ()) -> dict[str, Any]:
    """Return the one row of an aggregate select."""
    return select(sql, params)[0]


def _number(value: object) -> float:
    """Return a database number as a float."""
    return float(value)  # type: ignore[arg-type]


def avg3(value: object) -> str:
    """Return ``%.3f`` of a number, a missing one counting as 0."""
    return f"{0.0 if value is None else _number(value):.3f}"


def per(value: object, unit: str) -> str:
    """Return ``%.3f`` of an average with ``/unit`` after it."""
    return f"{avg3(value)}/{unit}"


def per_whole(value: object, unit: str) -> str:
    """Return ``%d`` of an average with ``/unit`` after it."""
    return f"{lua_d(value)}/{unit}"


def three_places(value: object) -> float:
    """Return ``tonumber(string.format("%.3f", x or 0))``, which Lua shows as ``%.14g``."""
    return float(avg3(value))


def _dhms(seconds: object) -> tuple[int, int, int, int]:
    """Return days, hours, minutes and seconds of a length of time, as whole numbers."""
    _, days, hours, mins, secs = seconds_to_dhms(seconds)
    return days, hours, mins, lua_int(secs)


def _level_string(total: object) -> str:
    """Return ``T# R# L#`` of a total level."""
    parts = level_parts(total)
    return f"T{parts['tier']} R{parts['remort']} L{parts['level']}"


def _name(strip: Strip, text: object) -> str:
    """Return a name without its colour codes."""
    return strip(str(text))


def _row(*cells: str) -> str:
    """Return a row of cells in white."""
    return WHITE + "".join(cells)


def _started(when: When, start: object) -> str:
    return f"Started: {when(_number(start))}"


def _finished(when: When, finish: object) -> str:
    return f"Finished: {when(_number(finish))}"


def _rows_lines(
    title: str, first: str, second: str, rows: Sequence[tuple[str, object, object]]
) -> list[str]:
    """Return a block of rows: its header, a lime divider and each row."""
    lines = [format_row(title, first, second, LIME, LIME), dash_line(LIME)]
    lines.extend(format_row(name, data1, data2) for name, data1, data2 in rows)
    return lines


# the Levels tab


def levels_tab(select: Select, maxitems: int, when: When) -> TabContent | None:
    """Return the Levels tab, None when there are not enough levels or no stats to show."""
    if not has_rows(select, "levels"):
        return None
    current = _current(select, "totallevels, qpearned")
    overall = None if current is None else current["totallevels"] or 0
    pups_overall = _first(select, "SELECT MAX(powerupsall) AS max FROM stats")["max"] or 0
    levels = _first(select, LEVELS_SQL)
    pups = _first(select, PUPS_SQL)
    level_time = _first(select, LEVEL_TIME_SQL)["avetime"] or 0
    pup_time = _first(select, PUP_TIME_SQL)["avetime"] or 0
    level_in_db = levels["indb"] or 0
    pup_in_db = pups["indb"] or 0
    if not (level_in_db > 1 or pup_in_db > 0):
        return None

    def ave(stats: dict[str, Any], name: str) -> float:
        return three_places(stats[name])

    def ave_total(stats: dict[str, Any]) -> float:
        return three_places(
            sum(
                float(stats[name] or 0)
                for name in (
                    "avetrains",
                    "avebonustrains",
                    "aveblessingtrains",
                    "avebattlelearntrains",
                )
            )
        )

    lines: list[str | LinkLine] = [
        format_row("Type", "Levels", "Pups", LIME, LIME),
        dash_line(LIME),
        format_row("Total Overall", overall, pups_overall),
        format_row("Total in DB", level_in_db, pup_in_db),
        format_row("Total Trains", levels["totaltrains"] or 0, pups["totaltrains"] or 0),
        format_row("Ave Trains", ave(levels, "avetrains"), ave(pups, "avetrains")),
        format_row("Ave Bon Trains", ave(levels, "avebonustrains"), ave(pups, "avebonustrains")),
        format_row(
            "Ave Bls Trains", ave(levels, "aveblessingtrains"), ave(pups, "aveblessingtrains")
        ),
        format_row("Ave Overall", ave_total(levels), ave_total(pups)),
        format_row("Total Pracs", levels["totalpracs"] or 0, ""),
        format_row("Ave Time", convert_time(level_time), convert_time(pup_time)),
        "",
        last_n_line(maxitems),
        header_line(
            f"{'Lvl':>3} ",
            f"{'TR':>2} ",
            f"{'BT':>2} ",
            f"{'PR':>2} ",
            f"{'HP':<2} ",
            f"{'MN':>2} ",
            f"{'MV':>2} ",
            *(f"{letter:>1} " for letter in "SIWCDL"),
            f"{'  Time':>7} ",
        ),
        dash_line(TEXT_COLOUR),
    ]
    items = get_last(select, "levels", maxitems)
    rows = [
        _level_row(item, items[index - 1] if index else None, when)
        for index, item in enumerate(items)
    ]
    key = key_lines(
        [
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
    )
    return TabContent(lines, rows, key)


def _level_row(item: dict[str, Any], newer: dict[str, Any] | None, when: When) -> RowDetail:
    """Return a level or pup row; ``newer`` is the row saved after it, None for the newest."""
    level = lua_tostring(level_parts(item["level"])["level"]) if item["type"] == "level" else "Pup"
    bonus = item["bonustrains"] or 0
    blessing = item["blessingtrains"] or 0
    battle = item["battlelearntrains"] or 0
    summary = _row(
        f"{level:>3} ",
        f"{lua_tostring(item['trains']):>2} ",
        f"{lua_tostring(bonus + blessing):>2} ",
        f"{lua_tostring(item['pracs']):>2} ",
        f"{lua_tostring(item['hp']):<2} ",
        f"{lua_tostring(item['mp']):>2} ",
        f"{lua_tostring(item['mv']):>2} ",
        *(f"{lua_tostring(item[key]):>1} " for key in ("str", "int", "wis", "con", "dex", "luc")),
    )
    body: list[str] = []
    parts = [
        f"{amount} {name}"
        for amount, name in ((bonus, "Bonus"), (blessing, "Blessing"), (battle, "Battlelearn"))
        if amount > 0
    ]
    if parts:
        body.append(f"BT: {' + '.join(parts)}")
    start = item["starttime"]
    if (
        newer is not None
        and isinstance(start, (int, float))
        and isinstance(newer["starttime"], (int, float))
        and start > 0
        and newer["starttime"] > 0
    ):
        days, hours, mins, _ = _dhms(newer["starttime"] - start)
        summary += f"{days:>3}:{hours:0>2}:{mins:0>2}"
        body.append(_started(when, start))
    return RowDetail(summary, [escape(line) for line in body])


# the Quests tab


def quests_tab(select: Select, maxitems: int, strip: Strip, when: When) -> TabContent | None:
    """Return the Quests tab, None when no quest was completed or the stats are missing."""
    if not has_rows(select, "quests"):
        return None
    current = _current(select, "qpearned, questscomplete, questsfailed, totallevels")
    quest = _first(select, QUEST_SQL)
    if current is None or not (quest["qindb"] or 0) > 0:
        return None
    qindb = quest["qindb"]
    failedindb = _first(select, QUEST_FAILED_SQL)["count"]
    questcomp = current["questscomplete"] or 0
    questfailed = current["questsfailed"] or 0
    qpearned = current["qpearned"] or 0
    totallevels = current["totallevels"]
    qplevelave = qpearned / totallevels if totallevels else 0
    lines: list[str | LinkLine] = [
        *_rows_lines(
            "DB Stats",
            "Total",
            "In DB",
            [
                ("Quests", questcomp + questfailed, failedindb + qindb),
                ("Quests Comp", questcomp, qindb),
                ("Quests Failed", questfailed, failedindb),
            ],
        ),
        "",
        *_rows_lines(
            "QP Stats",
            "Total",
            "Average",
            [
                ("Overall QP", qpearned, per(qplevelave, "level")),
                ("Quest QP", quest["qp"], per(quest["qpquestave"], "quest")),
                ("MCCP", quest["mccp"], per(quest["mccpave"], "quest")),
                ("Lucky", quest["lucky"], per(quest["luckyave"], "quest")),
                ("Tier", quest["tierqp"], per(quest["tierqpave"], "quest")),
                ("PK", quest["opk"], per(quest["opkave"], "quest")),
                ("HC", quest["hardcore"], per(quest["hardcoreave"], "quest")),
                ("QP Per Quest", "", per(quest["dboverallave"], "quest")),
                (
                    "Gold",
                    readable_number(quest["gold"], 2),
                    per_whole(quest["avegold"], "quest"),
                ),
                ("Time", "", format_time(quest["avetime"] or 0)),
            ],
        ),
        "",
        *_rows_lines(
            "Bonus Rewards",
            "Total",
            "Average",
            [
                ("TP", quest["tp"], per(quest["tpave"], "quest")),
                ("Trains", quest["trains"], per(quest["trainsave"], "quest")),
                ("Pracs", quest["pracs"], per(quest["pracsave"], "quest")),
            ],
        ),
        "",
        last_n_line(maxitems),
        header_line(
            f"{'QP':>2} ",
            f"{'MC':>2} ",
            f"{'TR':>2} ",
            f"{'LK':>2} ",
            f"{'DBL':<3} ",
            f"{'TL':>2} ",
            f"{'TP':>2} ",
            f"{'TN':>2} ",
            f"{'PR':>2} ",
            f"{'Gold':>4} ",
            f"{'Lvl':>3} ",
            f"{' Time':>4}",
        ),
        dash_line(TEXT_COLOUR),
    ]
    rows = [_quest_row(item, strip, when) for item in get_last(select, "quests", maxitems)]
    key = key_lines(
        [
            ("QP", "Expand a row to see mob, room, area"),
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
    )
    return TabContent(lines, rows, key)


def _quest_row(item: dict[str, Any], strip: Strip, when: When) -> RowDetail:
    """Return a quest row."""
    where = f"{_name(strip, item['mobname'])} - {item['mobroom']} - {item['mobarea']}"
    level = level_parts(item["level"])["level"]
    _, _, mins, secs = _dhms(item["finishtime"] - item["starttime"])
    double = item["double"] == 1
    daily = item["daily"] == 1
    letters = ("D" if double else "") + ("E" if daily else "")
    dbl_hint = ("Double " if double else "") + ("Blessing" if daily else "")
    total_hint = str(item["qp"])
    for amount, name in (
        (item["mccp"], "+{}(mccp)"),
        (item["tierqp"], "+{}(tier)"),
        (item["lucky"], "+{}(lucky)"),
        (item["hardcore"], "+{}(hardcore)"),
        (item["opk"], "+{}(opk)"),
    ):
        if amount > 0:
            total_hint += name.format(amount)
    if double:
        total_hint += "+Double"
    if daily:
        total_hint += "+Daily"
    spent = "Failed" if item["failed"] == 1 else f"{mins:>2d}m:{secs:02d}s"
    summary = _row(
        f"{lua_d(item['qp']):>2d} ",
        f"{lua_d(item['mccp']):>2d} ",
        f"{lua_d(item['tierqp']):>2d} ",
        f"{lua_d(item['lucky']):>2d} ",
        f"{letters:>3} ",
        f"{lua_d(item['totqp']):>2d} ",
        f"{lua_d(item['tp']):>2d} ",
        f"{lua_d(item['trains']):>2d} ",
        f"{lua_d(item['pracs']):>2d} ",
        f"{lua_d(item['gold']):>4d} ",
        f"{level:>3d} ",
        spent,
    )
    body = [where]
    if dbl_hint:
        body.append(f"DBL: {dbl_hint.strip()}")
    body.extend(
        [
            f"TL: {total_hint}",
            _started(when, item["starttime"]),
            _finished(when, item["finishtime"]),
        ]
    )
    return RowDetail(summary, [escape(line) for line in body])


# the CPs tab


def cp_mobs(select: Select, cp_id: object, strip: Strip) -> list[str]:
    """Return the popup of a campaign: its mobs with their locations, in the order they came."""
    header = f"{LSG}{'Mob':<30} {'Location'} "
    lines = [header, dash_line(TEXT_COLOUR)]
    for mob in select(CP_MOBS_SQL, (cp_id,)):
        name = escape(f"{_name(strip, mob['name']):<30}")
        lines.append(f"{TEXT_COLOUR}{name} {escape(str(mob['location']))} ")
    return lines


def cps_tab(select: Select, maxitems: int, strip: Strip, when: When) -> TabContent | None:
    """Return the CPs tab, None when no campaign was completed or the stats are missing."""
    if not has_rows(select, "campaigns"):
        return None
    current = _current(select, "campaignsdone, campaignsfld, totallevels")
    cp = _first(select, CP_SQL)
    if current is None or not (cp["cindb"] or 0) > 0:
        return None
    cindb = cp["cindb"]
    failedindb = _first(select, CP_FAILED_SQL)["count"]
    done = current["campaignsdone"] or 0
    failed = current["campaignsfld"] or 0
    lines: list[str | LinkLine] = [
        *_rows_lines(
            "DB Stats",
            "Total",
            "In DB",
            [
                ("CPs", done + failed, failedindb + cindb),
                ("CPs Comp", done, cindb),
                ("CPs Failed", failed, failedindb),
            ],
        ),
        "",
        *_rows_lines(
            "CP Stats",
            "Total",
            "Average",
            [
                ("CP QP", cp["qp"], per(cp["qpcpave"], "CP")),
                ("Gold", readable_number(cp["gold"], 2), per_whole(cp["avegold"], "CP")),
                ("Time", "", format_time(cp["avetime"] or 0)),
            ],
        ),
        "",
        *_rows_lines(
            "Bonus Rewards",
            "Total",
            "Average",
            [
                ("TP", cp["tp"], per(cp["tpave"], "CP")),
                ("Trains", cp["trains"], per(cp["trainsave"], "CP")),
                ("Pracs", cp["pracs"], per(cp["pracsave"], "CP")),
            ],
        ),
        "",
        last_n_line(maxitems),
        header_line(
            f"{'Lvl':<12} ",
            f"{'QP':>2} ",
            f"{'TP':>2} ",
            f"{'TN':>2} ",
            f"{'PR':>2} ",
            f"{'Gold':>6} ",
            f"{'Mobs':>3} ",
            f"{' Time':>6}",
        ),
        dash_line(TEXT_COLOUR),
    ]
    counts = {row["cp_id"]: row["mobcount"] for row in select(CP_MOBCOUNT_SQL, ())}
    rows = [
        _cp_row(item, counts.get(item["cp_id"], 0), select, strip, when)
        for item in get_last(select, "campaigns", maxitems)
    ]
    key = key_lines(
        [
            ("TP", "TP"),
            ("TN", "Trains"),
            ("PR", "Practices"),
            ("Mobs", "Expand a row for the mobs"),
            ("Time", "Time in the format hours:minutes:seconds"),
        ]
    )
    return TabContent(lines, rows, key)


def _cp_row(item: dict[str, Any], mobs: int, select: Select, strip: Strip, when: When) -> RowDetail:
    """Return a campaign row, with its mobs and times as the lines under it."""
    # a campaign with no start time shows -1 for every part, as the original does
    unknown = item["starttime"] is None
    _, hours, mins, secs = (
        (-1, -1, -1, -1) if unknown else _dhms(item["finishtime"] - item["starttime"])
    )
    # the days are dropped, as in the original
    hours_text = f"{hours:>2d}:{mins:02d}:{secs:02d}"
    spent = "Failed" if item["failed"] == 1 else hours_text
    summary = _row(
        f"{_level_string(item['level']):<12} ",
        f"{lua_d(item['qp']):>2d} ",
        f"{lua_d(item['tp']):>2d} ",
        f"{lua_d(item['trains']):>2d} ",
        f"{lua_d(item['pracs']):>2d} ",
        f"{lua_d(item['gold']):>6d} ",
        f"{lua_d(mobs):>3d} ",
        spent,
    )
    body = [
        "Started: Unknown" if unknown else escape(_started(when, item["starttime"])),
        escape(_finished(when, item["finishtime"])),
        *cp_mobs(select, item["cp_id"], strip),
    ]
    return RowDetail(summary, body)


# the GQs tab


def gq_mobs(select: Select, gq_id: object, strip: Strip) -> list[str]:
    """Return the popup of a global quest: its mobs, how many of each and where."""
    lines = [f"{LSG}{'# *':<1} {'Mob':<30} Location ", dash_line(TEXT_COLOUR)]
    for mob in select(GQ_MOBS_SQL, (gq_id,)):
        name = escape(f"{_name(strip, mob['name']):<30}")
        lines.append(
            f"{TEXT_COLOUR}{lua_d(mob['num']):<1d} * {name} {escape(str(mob['location']))} "
        )
    return lines


def gqs_tab(
    select: Select, maxitems: int, which: int, strip: Strip, when: When, set_command: str
) -> TabContent | None:
    """Return the GQs tab, None when there is no global quest or the stats are missing.

    ``which`` picks the rows: 1 all, 2 won, 3 lost; ``set_command`` is the command the letters of
    the title run, with ``showwhichgqs`` and the number.
    """
    if not has_rows(select, "gquests"):
        return None
    current = _current(select, "gquestswon")
    won = _first(select, GQ_WON_SQL)
    lost = _first(select, GQ_LOST_SQL)
    overall = _first(select, GQ_OVERALL_SQL)
    won_in_db = won["indb"] or 0
    lost_in_db = lost["indb"] or 0
    if current is None or not (won_in_db > 0 or lost_in_db > 0):
        return None
    gquestswon = current["gquestswon"] or 0
    lines: list[str | LinkLine] = [
        *_rows_lines(
            "GQ Stats",
            "Total",
            "In DB",
            [
                ("GQs Won", gquestswon, won_in_db),
                ("GQs Lost", "", lost_in_db),
                ("Overall", gquestswon + lost_in_db, won_in_db + lost_in_db),
                ("QP", overall["overallqp"], per(overall["overallqpave"], "GQ")),
            ],
        ),
        "",
        *_rows_lines(
            "GQ Won Stats",
            "Total",
            "Average",
            [
                ("GQ QP", won["qp"] or 0, per(won["qpave"], "GQ")),
                ("GQ Mobs QP", won["qpmobs"] or 0, per(won["qpmobsave"], "GQ")),
                ("Time", "", format_time(won["avetime"] or 0)),
                ("Gold", readable_number(won["gold"], 2), per_whole(won["avegold"], "GQ")),
                ("TP", won["tp"] or 0, per(won["tpave"], "GQ")),
                ("Trains", won["trains"] or 0, per(won["trainsave"], "GQ")),
                ("Pracs", won["pracs"] or 0, per(won["pracsave"], "GQ")),
            ],
        ),
        "",
        *_rows_lines(
            "GQ Lost Stats",
            "Total",
            "Average",
            [("GQ Mobs QP", lost["qpmobs"] or 0, per(lost["qpmobsave"], "GQ"))],
        ),
        "",
        gq_last_n_line(maxitems, which, set_command),
        header_line(
            f"{'Lvl':<10} ",
            f"{'QP':>2} ",
            f"{'QM':>2} ",
            f"{'TP':>2} ",
            f"{'TN':>2} ",
            f"{'PR':>2} ",
            f"{'Gold':>6} ",
            f"{'MB':>3} ",
            f"{' Time':>6}",
        ),
        dash_line(TEXT_COLOUR),
    ]
    counts = {row["gq_id"]: row["mobcount"] for row in select(GQ_MOBCOUNT_SQL, ())}
    rows = [
        _gq_row(item, counts.get(item["gq_id"]), select, strip, when)
        for item in get_last(select, which, maxitems)
    ]
    key = key_lines(
        [
            ("A", "Show All GQs"),
            ("W", "Show only GQs that were won"),
            ("L", "Show only GQs that were lost"),
            ("QP", "QP for Winning"),
            ("QM", "QP from Mobs"),
            ("TP", "Trivia Points"),
            ("TN", "Trains"),
            ("PR", "Practices"),
            ("MB", "Expand a row for the mobs"),
            ("Time", "Time in the format minutes:seconds"),
        ]
    )
    return TabContent(lines, rows, key)


def _gq_row(
    item: dict[str, Any], mobs: object, select: Select, strip: Strip, when: When
) -> RowDetail:
    """Return a global quest row, with its mobs and times as the lines under it."""
    _, _, mins, secs = _dhms(item["finishtime"] - item["starttime"])
    summary = _row(
        f"{_level_string(item['level']):<10} ",
        f"{lua_d(item['qp']):>2d} ",
        f"{lua_d(item['qpmobs']):>2d} ",
        f"{lua_d(item['tp']):>2d} ",
        f"{lua_d(item['trains']):>2d} ",
        f"{lua_d(item['pracs']):>2d} ",
        f"{lua_d(item['gold']):>6d} ",
        f"{(-1 if mobs is None else lua_d(mobs)):>3d} ",
        f" {mins:02d}:{secs:02d}",
    )
    body = [
        escape(_started(when, item["starttime"])),
        escape(_finished(when, item["finishtime"])),
        *gq_mobs(select, item["gq_id"], strip),
    ]
    return RowDetail(summary, body)


# the Kills tab


def _insta_kill(item: dict[str, Any]) -> tuple[str, str]:
    """Return the letter and the lines of the way a mob was killed by an insta-kill, or blanks."""
    if item["vorpal"] == 1:
        weapons = f"W: {item['wielded_weapon']} S: {item['second_weapon']}"
        return "V", f"Vorpal - {weapons}"
    for column, letter, text in (
        ("banishment", "B", "Banishment"),
        ("assassinate", "A", "Assassinate"),
        ("slit", "S", "Slit"),
        ("deathblow", "D", "Deathblow"),
        ("disintegrate", "I", "Disintegrate"),
    ):
        if item[column] == 1:
            return letter, text
    return "", ""


def _kill_row(item: dict[str, Any], strip: Strip) -> RowDetail:
    """Return a mob kill row."""
    name = _name(strip, item["name"])
    colour = RED if item["noexp"] == 1 else WHITE
    rarexp, bonusxp, blessingxp = (item[key] or 0 for key in ("rarexp", "bonusxp", "blessingxp"))
    xp_hint = f"{lua_tostring(item['xp'])}(XP)"
    for amount, text in ((rarexp, "Rare"), (bonusxp, "Dbl"), (blessingxp, "Blessing")):
        if amount != 0:
            xp_hint += f" + {lua_tostring(amount)}({text})"
    other = ("D" if bonusxp != 0 else "") + ("E" if blessingxp != 0 else "")
    other_hint = ("Dbl " if bonusxp != 0 else "") + ("Blessing " if blessingxp != 0 else "")
    letter, insta_hint = _insta_kill(item)
    level = level_parts(item["level"])["level"]
    tp = "" if item["tp"] is None else lua_tostring(item["tp"])
    summary = (
        f"{WHITE}{level:>3d} {escape(f'{name[:18]:<18}')} "
        f"{colour}{lua_d(item['totalxp']):>3d} {other:>3} "
        f"{WHITE}{tp:>2} {letter:>2} {lua_d(item['gold'])}"
    )
    body = [name, xp_hint]
    if other_hint:
        body.append(f"OXP: {other_hint.strip()}")
    if insta_hint:
        body.append(f"S: {insta_hint}")
    return RowDetail(summary, [escape(line) for line in body])


def kills_tab(select: Select, maxitems: int, strip: Strip) -> TabContent | None:
    """Return the Kills tab, None when no kill was saved."""
    if not has_rows(select, "mobkills"):
        return None
    current = _current(select, "monsterskilled")
    overall = (current["monsterskilled"] or 0) if current else 0
    kills = _first(select, KILLS_SQL)
    indb = kills["indb"] or 0
    if not indb > 0:
        return None
    rare = _first(select, KILLS_RARE_SQL)
    bonus = _first(select, KILLS_BONUS_SQL)
    blessing = _first(select, KILLS_BLESSING_SQL)

    def total(name: str) -> float:
        return float(kills[name] or 0)

    def share(name: str) -> str:
        return per(total(name) / indb, "Kill")

    xp, bonusxp, blessingxp = total("xp"), total("bonusxp"), total("blessingxp")
    lines: list[str | LinkLine] = [
        *_rows_lines(
            "DB Stats",
            "Total",
            "In DB",
            [
                ("Total Overall", overall, indb),
                ("Mobs w/ Rare", "", rare["count"] or 0),
                ("Mobs w/ Bonus", "", bonus["count"] or 0),
                ("Mobs w/ Bless", "", blessing["count"] or 0),
            ],
        ),
        "",
        *_rows_lines(
            "Stats",
            "Total",
            "Average",
            [
                ("XP", xp, per(kills["avexp"], "Kill")),
                ("Rare XP", total("rarexp"), per(rare["average"], "Kill")),
                ("Double XP", bonusxp, per(bonus["average"], "Kill")),
                ("Blessing XP", blessingxp, per(blessing["average"], "Kill")),
                ("All XP", xp + bonusxp + blessingxp, per(kills["avetotalxp"], "Kill")),
                ("Gold", total("gold"), per(kills["avegold"], "Kill")),
                ("TP", total("tp"), share("tp")),
                ("Vorpal", total("vorpal"), share("vorpal")),
                ("Assassinate", total("assassinate"), share("assassinate")),
                ("Slit", total("slit"), share("slit")),
                ("Banishment", total("banishment"), share("banishment")),
                ("Deathblow", total("deathblow"), share("deathblow")),
                ("Disintegrate", total("disintegrate"), share("disintegrate")),
            ],
        ),
        "",
        last_n_line(maxitems),
        header_line(
            f"{'Lvl':>3} ",
            f"{'Mob':<18} ",
            f"{'XP':>3} ",
            f"{'OXP':>3} ",
            f"{'TP':>2} ",
            f"{'S':>2} ",
            "Gold ",
        ),
        dash_line(TEXT_COLOUR),
    ]
    rows = [_kill_row(item, strip) for item in get_last(select, "mobkills", maxitems)]
    key = key_lines(
        [
            ("Lvl", "Level"),
            ("Mob", "Mob name"),
            ("XP", "XP"),
            ("OXP", "Other XP (D for Double, E for Blessing)"),
            ("TP", "Trivia Mob"),
            ("S", "Killed by an insta-kill spell/skill"),
            ("Gold", "Gold"),
        ]
    )
    return TabContent(lines, rows, key)
