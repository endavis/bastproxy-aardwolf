"""Tests for the pure helpers of the cp plugin."""

import re

import pytest

from aardwolf.cp.libs import (
    CHECK_HIDE_START,
    CP_DURATION,
    EVENTS,
    INFO_HIDE_START,
    MOBS_LEFT_COLUMNS,
    NEVER_REGEX,
    SUFFIX_COMP,
    TRIGGERS,
    WATCH_CHECK_REGEX,
    WATCH_INFO_REGEX,
    bonus_qp,
    build_summary_view,
    cp_summary,
    info_mobs,
    info_starttime,
    is_count_line,
    is_tail_lead,
    level_allows_campaign,
    mobs_left_table_data,
    name_has_several_locations,
    new_campaign_regex,
    new_mob,
    new_state,
    parse_time_left,
    remove_mob,
    reward_key,
    tail_step,
)

SPECS = {spec.name: spec for spec in TRIGGERS}


def groups(name: str, line: str) -> dict[str, str]:
    """Return the groups a trigger extracts from a line."""
    match = re.match(SPECS[name].regex, line)
    assert match is not None, f"{name} did not match {line!r}"
    return match.groupdict()


def test_there_are_26_triggers_with_prefixed_names() -> None:
    """Every trigger name is unique and carries the cp_ prefix."""
    assert len(TRIGGERS) == 26
    assert len(SPECS) == 26
    assert all(name.startswith("cp_") for name in SPECS)


def test_only_cp_new_and_cp_mobdead_are_enabled_without_a_group() -> None:
    """The new campaign tell and the campaign mob kill are always on; the rest sit in groups."""
    assert [s.name for s in TRIGGERS if s.enabled] == ["cp_new", "cp_mobdead"]
    assert SPECS["cp_new"].group is None
    assert SPECS["cp_mobdead"].group is None
    assert all(s.group for s in TRIGGERS if s.name not in {"cp_new", "cp_mobdead"})


def test_check_triggers_are_omitted() -> None:
    """The triggers of the check output hide it from the client."""
    omitted = {s.name for s in TRIGGERS if s.omit and s.group == "cpcheck"}
    assert omitted == {"cp_none", "cp_time", "cp_mob", "cp_scramble"}


def test_info_triggers_are_in_the_info_group_and_omitted() -> None:
    """The campaign info output is hidden, except the may-take lines, which the client keeps."""
    info = {s.name for s in TRIGGERS if s.group == "cpinfo"}
    assert info == {name for name in SPECS if name.startswith("cp_info_")}
    assert {s.name for s in TRIGGERS if s.omit and s.group == "cpinfo"} == info - {
        "cp_info_cantake",
        "cp_info_needtolevel",
    }
    assert not any(SPECS[name].enabled for name in info)


def test_mob_line_with_and_without_dead() -> None:
    """The mob line gives the name, the location and the dead marker."""
    alive = groups("cp_mob", "You still have to kill * A rat (Sewers)")
    assert alive == {"mob": "A rat", "location": "Sewers", "dead": ""}
    dead = groups("cp_mob", "You still have to kill * A rat (Sewers - Dead)")
    assert dead == {"mob": "A rat", "location": "Sewers", "dead": " - Dead"}


def test_time_and_shnext_lines() -> None:
    """The time lines give the time left."""
    assert groups("cp_time", "You have 1h 2m to finish this campaign.")["time"] == "1h 2m"
    line = "You cannot take another campaign for 3m 4s."
    assert groups("cp_shnext", line)["time"] == "3m 4s"


def test_reward_line_amount_is_int() -> None:
    """The reward line gives the amount and the type; the argtype makes it an int."""
    found = groups("cp_reward", "  Reward of 120 quest points added.")
    assert found == {"amount": "120", "type": "quest"}
    assert SPECS["cp_reward"].argtypes == {"amount": int}


TELL = " tells you 'Type 'campaign info' to see what you must kill.'"


@pytest.mark.parametrize("speaker", ["Commander Barcett", "A QuestoR", "Questor"])
def test_new_matches_the_default_questmasters(speaker: str) -> None:
    """The new-campaign line matches the default questmasters."""
    groups("cp_new", f"{speaker}{TELL}")


def test_new_matches_questor_and_not_a_player() -> None:
    """Questor starts a campaign by default; a player's tell of the same text does not."""
    assert re.match(SPECS["cp_new"].regex, "Questor" + TELL)
    assert re.match(SPECS["cp_new"].regex, "Bob" + TELL) is None


@pytest.mark.parametrize(
    "line", ["Bob" + TELL, "Bob Commander Barcett" + TELL, "Commander Barcett" + TELL + " x"]
)
def test_new_does_not_match_players_or_emotes(line: str) -> None:
    """A player's tell, an emote or trailing text is not a campaign."""
    assert re.match(SPECS["cp_new"].regex, line) is None


def test_new_campaign_regex_escapes_and_anchors() -> None:
    """Names are escaped, alternated and anchored at both ends."""
    regex = new_campaign_regex(["A.B", "C+D"])
    assert regex.startswith(r"^(?:A\.B|C\+D) tells you")
    assert regex.endswith("$")
    assert re.match(regex, "A.B" + TELL)
    assert re.match(regex, "C+D" + TELL)
    assert re.match(regex, "AxB" + TELL) is None
    assert re.match(regex, "xA.B" + TELL) is None


def test_new_campaign_regex_without_questmasters_never_matches() -> None:
    """An empty list gives a regex that matches nothing."""
    assert new_campaign_regex([]) == NEVER_REGEX
    assert new_campaign_regex([""]) == NEVER_REGEX
    assert re.match(NEVER_REGEX, "Commander Barcett" + TELL) is None
    assert re.match(NEVER_REGEX, "") is None


def test_new_none_and_single_line_triggers() -> None:
    """The other triggers match their lines."""
    groups(
        "cp_new", "Commander Barcett tells you 'Type 'campaign info' to see what you must kill.'"
    )
    groups("cp_none", "You are not currently on a campaign.")
    groups("cp_needtolevel", "You will have to level before you can go on another campaign.")
    groups("cp_cantake", "You may take a campaign at this level.")
    groups("cp_mobdead", "Congratulations, that was one of your CAMPAIGN mobs!")
    groups("cp_complete", "CONGRATULATIONS! You have completed your campaign.")
    groups("cp_clear", "Campaign cleared.")
    groups(
        "cp_scramble",
        "Note: One or more target names in this campaign might be slightly scrambled.",
    )
    groups("cp_compdone", "-" * 62)


def test_new_state_has_every_key() -> None:
    """The state of a new campaign has all the documented keys."""
    state = new_state(5.0, 77)
    for info in EVENTS.values():
        if "oncp" in info["arg_descriptions"]:
            assert set(info["arg_descriptions"]) == set(state)
    assert state["oncp"] is True
    assert state["mobs"] == []
    assert state["mobsleft"] == []
    assert state["level"] == 77
    assert state["starttime"] == 5.0
    assert state["finishtime"] == 0


def test_new_mob() -> None:
    """A mob has its name, its plain name, its location and whether it is dead."""
    assert new_mob("A rat", "Sewers", " - Dead") == {
        "name": "A rat",
        "nocolorname": "A rat",
        "location": "Sewers",
        "mobdead": True,
    }
    assert new_mob("A rat", "Sewers", "")["mobdead"] is False


def mobs(*names: str) -> list[dict[str, object]]:
    """Return mobs with the names."""
    return [new_mob(name, "Sewers", "") for name in names]


def test_remove_mob_removes_the_first_entry() -> None:
    """The mob at index 0 is removed (the old plugin skipped it)."""
    left = mobs("a", "b", "c")
    assert remove_mob(left, "a") is True
    assert [m["name"] for m in left] == ["b", "c"]


def test_remove_mob_removes_a_middle_entry_once() -> None:
    """Only the first of two mobs with the same name goes."""
    left = mobs("a", "b", "b", "c")
    assert remove_mob(left, "b") is True
    assert [m["name"] for m in left] == ["a", "b", "c"]


def test_remove_mob_without_a_match() -> None:
    """An unknown name changes nothing and returns False."""
    left = mobs("a")
    assert remove_mob(left, "z") is False
    assert len(left) == 1
    assert remove_mob([], "z") is False


def test_name_has_several_locations() -> None:
    """The name is ambiguous only when its mobs are at more than one distinct location."""
    left = [
        new_mob("A rat", "Sewers", ""),
        new_mob("A bat", "Cave", ""),
        new_mob("A rat", "Kitchen", ""),
    ]
    assert name_has_several_locations(left, "A rat") is True
    assert name_has_several_locations(left, "A bat") is False
    assert name_has_several_locations(left, "A cat") is False
    assert name_has_several_locations([], "A rat") is False


def test_name_has_several_locations_ignores_same_location_duplicates() -> None:
    """Two mobs with the name at the same location are not ambiguous."""
    assert name_has_several_locations(mobs("A rat", "A rat"), "A rat") is False


def test_remove_mob_removes_the_first_of_several_locations() -> None:
    """The first match goes, even when the same name is at another location."""
    left = [
        new_mob("A rat", "Sewers", ""),
        new_mob("A bat", "Cave", ""),
        new_mob("A rat", "Kitchen", ""),
    ]
    assert remove_mob(left, "A rat") is True
    assert [(m["name"], m["location"]) for m in left] == [("A bat", "Cave"), ("A rat", "Kitchen")]


@pytest.mark.parametrize(
    ("rtype", "key"),
    [
        ("quest", "qp"),
        ("training", "trains"),
        ("gold", "gold"),
        ("trivia", "tp"),
        ("practice", "pracs"),
    ],
)
def test_reward_key(rtype: str, key: str) -> None:
    """The reward types map to the state keys."""
    assert reward_key(rtype) == key


def test_reward_key_unknown() -> None:
    """An unknown type has no key."""
    assert reward_key("bogus") is None


def test_bonus_qp() -> None:
    """The bonus line gives the quest points; other lines give None."""
    line = "You receive 15 quest points bonus for your first campaign completed today."
    assert bonus_qp(line) == 15
    assert bonus_qp("You have completed 2 campaigns today.") is None
    assert bonus_qp("You receive 15 quest points.") is None


def test_is_count_line() -> None:
    """The count line is recognised."""
    assert is_count_line("You have completed 3 campaigns today.") is True
    assert is_count_line("You have completed 1 campaign today.") is True
    assert is_count_line("You have completed 0 campaigns today.") is True
    assert is_count_line("You have completed campaigns today.") is False
    assert is_count_line("You receive 15 quest points bonus") is False


def test_is_tail_lead() -> None:
    """The count line and the time-left line lead the last line of a check or info reply."""
    assert is_tail_lead("You have completed 1 campaign today.") is True
    assert is_tail_lead("You have 6 days and 3 hours left to finish this campaign.") is True
    assert is_tail_lead("You are not currently on a campaign.") is False
    assert is_tail_lead("") is False


def test_tail_step() -> None:
    """A prompt ends a reply; so does the first text line after the lead line."""
    assert tail_step(False, "some text", False) == (False, False)
    assert tail_step(False, "You have completed 0 campaigns today.", False) == (True, False)
    assert tail_step(True, "", False) == (True, False)
    assert tail_step(True, "   ", False) == (True, False)
    assert tail_step(True, "You may take a campaign.", False) == (True, True)
    assert tail_step(False, "", True) == (False, True)
    assert tail_step(True, "", True) == (True, True)


def test_event_descriptions_format() -> None:
    """The descriptions go through str.format, so they hold no raw braces."""
    assert len(EVENTS) == 5
    for info in EVENTS.values():
        for text in info["description"]:
            text.format()


INFO_HEADER = "-" * 26 + "[ YOUR CURRENT CAMPAIGN ]" + "-" * 22


def test_info_header_and_value_lines() -> None:
    """The header and the value lines of campaign info give their values."""
    groups("cp_info_header", INFO_HEADER)
    found = groups("cp_info_completeby", "Complete By........: [ 12:34PM on 30 Nov 2026 ]")
    assert found == {"completeby": "12:34PM on 30 Nov 2026"}
    found = groups("cp_info_timeleft", "Time Left  ........: [ 6 days, 23 hours and 56 minutes ]")
    assert found == {"timeleft": "6 days, 23 hours and 56 minutes"}
    assert groups("cp_info_level", "Level Taken........: [     2 ]") == {"level": "2"}
    assert SPECS["cp_info_level"].argtypes == {"level": int}
    groups("cp_info_rewards", "Quest Points.......: [    27 ]")
    groups("cp_info_rewards", "Gold Coins.........: [  6613 ]")


def test_info_structure_lines() -> None:
    """The victims, targets, dashes and end lines match."""
    groups("cp_info_victims", "-" * 28 + "[ Campaign Victims ]" + "-" * 26)
    groups("cp_info_targets", "The targets for this campaign are:")
    groups("cp_info_dashes", "-" * 74)
    groups("cp_info_end", "Use 'cp check' to see only targets that you still need to kill.")
    assert re.match(SPECS["cp_info_dashes"].regex, "-" * 62) is None


def test_info_mob_line() -> None:
    """The target line gives the count, the name and the location."""
    found = groups("cp_info_mob", "Find and kill 1 * some wicked ale (Gallows Hill)")
    assert found == {"count": "1", "mob": "some wicked ale", "location": "Gallows Hill"}
    found = groups("cp_info_mob", "Find and kill 2 * a black cat (Gallows Hill)")
    assert found["count"] == "2"
    assert SPECS["cp_info_mob"].argtypes == {"count": int}


def test_info_mob_line_with_parentheses_in_the_name() -> None:
    """The location is the last group in parentheses."""
    found = groups("cp_info_mob", "Find and kill 1 * a rat (big) (Sewers)")
    assert found == {"count": "1", "mob": "a rat (big)", "location": "Sewers"}


def test_info_none_and_limit_lines() -> None:
    """The not-on-a-campaign reply and its limit lines match in the info group."""
    groups("cp_info_none", "You are not currently on a campaign.")
    groups("cp_info_cantake", "You may take a campaign at this level.")
    groups("cp_info_needtolevel", "You will have to level before you can go on another campaign.")


@pytest.mark.parametrize(
    ("text", "seconds"),
    [
        ("6 days, 23 hours and 59 minutes", 604740),
        ("1 day, 1 hour and 1 minute", 86400 + 3600 + 60),
        ("59 minutes", 3540),
        ("garbage", None),
        ("", None),
    ],
)
def test_parse_time_left(text: str, seconds: int | None) -> None:
    """The time left is summed in seconds, or None when it has no unit."""
    assert parse_time_left(text) == seconds


def test_info_starttime() -> None:
    """The start is the 7 days of a campaign less its time left before now."""
    assert info_starttime(10000.0, 604740) == 10000.0 - 60
    assert info_starttime(10000.0, CP_DURATION) == 10000.0
    assert info_starttime(10000.0, None) == 10000.0


def test_info_mobs_repeats_a_target_by_its_count() -> None:
    """A target with a count of n is n mobs, none of them dead; a count under 1 is one."""
    found = info_mobs(2, "a cat", "Hill")
    assert found == [new_mob("a cat", "Hill", "")] * 2
    assert not any(mob["mobdead"] for mob in found)
    assert len(info_mobs(0, "a cat", "Hill")) == 1


def test_new_state_has_completeby() -> None:
    """The state starts without a Complete By time, and the key is described."""
    assert new_state(5.0, 1)["completeby"] == ""
    assert "completeby" in EVENTS[SUFFIX_COMP]["arg_descriptions"]


CHECK_OPENERS = (
    "You are not currently on a campaign.",
    "You have 30 minutes to finish this campaign.",
    "You still have to kill * A rat (Sewers)",
    "You still have to kill * A bat (Cave - Dead)",
    "Note: One or more target names in this campaign might be slightly scrambled.",
)
INFO_OPENERS = (
    "-" * 26 + "[ YOUR CURRENT CAMPAIGN ]" + "-" * 22,
    "Complete By........: [ 12:34PM on 30 Nov 2026 ]",
    "Time Left  ........: [ 6 days, 23 hours and 56 minutes ]",
    "Level Taken........: [    50 ]",
    "Quest Points.......: [    27 ]",
    "Gold Coins.........: [  6613 ]",
    "-" * 28 + "[ Campaign Victims ]" + "-" * 26,
    "The targets for this campaign are:",
    "Find and kill 1 * A rat (Sewers)",
    "-" * 74,
    "Use 'cp check' to see only targets that you still need to kill.",
    "You are not currently on a campaign.",
)
NOT_OPENERS = (
    "Commander Barcett tells you 'Type 'campaign info' to see what you must kill.'",
    "You may take a campaign at this level.",
    "You will have to level before you can go on another campaign.",
    "[198/201hp 168/176mn 630/630mv 10qt 773tnl] >",
    "",
)


def test_the_check_hide_start_matches_the_omitted_check_lines() -> None:
    """A queued check opens its window on the lines its omit triggers hide, and no other."""
    start = re.compile(CHECK_HIDE_START)
    assert all(start.search(line) for line in CHECK_OPENERS)
    assert not any(start.search(line) for line in NOT_OPENERS[:1] + NOT_OPENERS[3:])
    assert not start.search(INFO_OPENERS[1])


def test_the_info_hide_start_matches_the_omitted_info_lines() -> None:
    """A queued info opens its window on its omitted lines, not on the may-take lines."""
    start = re.compile(INFO_HIDE_START)
    assert all(start.search(line) for line in INFO_OPENERS)
    assert not any(start.search(line) for line in NOT_OPENERS)


@pytest.mark.parametrize("group", ["cpcheck", "cpinfo"])
def test_a_hide_start_has_one_alternative_per_omitted_trigger(group: str) -> None:
    """Every omitted trigger of the group is in the opener, and no other one."""
    start = CHECK_HIDE_START if group == "cpcheck" else INFO_HIDE_START
    omitted = [s for s in TRIGGERS if s.group == group and s.omit]
    assert start.startswith("(?:") and start.endswith(")")
    assert start.count("|") >= len(omitted) - 1
    assert "(?P<" not in start


def test_mobs_left_columns() -> None:
    """The columns are the mob name and the area/room."""
    assert [(c["name"], c["key"]) for c in MOBS_LEFT_COLUMNS] == [
        ("Mob Name", "name"),
        ("Area/Room", "location"),
    ]
    assert all(set(c) == {"name", "key"} for c in MOBS_LEFT_COLUMNS)


def test_mobs_left_table_data() -> None:
    """A live mob is white, a dead one red on both cells; a missing field is empty."""
    mobs = [new_mob("A rat", "Sewers", False), new_mob("A bat", "Cave", True), {"mobdead": True}]
    assert mobs_left_table_data(mobs) == [
        {"name": "@wA rat", "location": "@wSewers"},
        {"name": "@RA bat", "location": "@RCave"},
        {"name": "@R", "location": "@R"},
    ]
    assert mobs_left_table_data([{}]) == [{"name": "@w", "location": "@w"}]
    assert mobs_left_table_data([]) == []


def test_cp_summary_off_a_campaign() -> None:
    """Off a campaign the summary says so, with no times and no mobs."""
    assert cp_summary({}, 1000.0) == {
        "oncp": False,
        "level": None,
        "completeby": None,
        "starttime": None,
        "endtime": None,
        "timeleft": None,
        "mobsleft": 0,
    }


def test_cp_summary_on_a_campaign() -> None:
    """The end is the start plus the duration, and the time left counts down to it."""
    state = new_state(1000.0, 50)
    state["starttime"] = 1000.0
    state["completeby"] = "12:34PM on 30 Nov 2026"
    state["mobsleft"] = [new_mob("A rat", "Sewers", ""), new_mob("A bat", "Cave", "")]
    summary = cp_summary(state, 1060.0)
    assert summary["oncp"] is True
    assert summary["level"] == 50
    assert summary["completeby"] == "12:34PM on 30 Nov 2026"
    assert summary["starttime"] == 1000.0
    assert summary["endtime"] == 1000.0 + CP_DURATION
    assert summary["timeleft"] == CP_DURATION - 60
    assert summary["mobsleft"] == 2


def test_cp_summary_clamps_the_time_left_at_zero() -> None:
    """Past the end the time left is 0, not negative."""
    state = new_state(1000.0, 50)
    state["starttime"] = 1000.0
    assert cp_summary(state, 1000.0 + CP_DURATION + 500)["timeleft"] == 0


_FIRST_WORDS = ["cp", "camp", "campa", "campai", "campaig", "campaign", "CP", "Campaign"]


@pytest.mark.parametrize("first", _FIRST_WORDS)
@pytest.mark.parametrize(
    "second",
    ["c", "ch", "che", "chec", "check", "CHECK"],  # codespell:ignore chec
)
def test_watch_check_regex_accepts_the_abbreviations(first: str, second: str) -> None:
    """Every accepted form of a typed campaign check matches, with whitespace around it."""
    assert re.match(WATCH_CHECK_REGEX, f"{first} {second}")
    assert re.match(WATCH_CHECK_REGEX, f"  {first}  {second}  ")
    assert not re.match(WATCH_INFO_REGEX, f"{first} {second}")


@pytest.mark.parametrize("first", _FIRST_WORDS)
@pytest.mark.parametrize("second", ["i", "in", "inf", "info", "INFO"])
def test_watch_info_regex_accepts_the_abbreviations(first: str, second: str) -> None:
    """Every accepted form of a typed campaign info matches."""
    assert re.match(WATCH_INFO_REGEX, f"{first} {second}")
    assert not re.match(WATCH_CHECK_REGEX, f"{first} {second}")


@pytest.mark.parametrize(
    "text",
    ["cp", "cp history", "cpx c", "campaign checkx", "campaign infox", "cam c", "cp c x", "gq c"],
)
def test_watch_regexes_reject_other_commands(text: str) -> None:
    """Other commands, other words and trailing text do not match."""
    assert not re.match(WATCH_CHECK_REGEX, text)
    assert not re.match(WATCH_INFO_REGEX, text)


def _to_spans(text: str) -> list[dict[str, object]]:
    """A converter that gives one default span for the text."""
    return [{"text": text, "fg": None, "bg": None, "bold": False}]


def _summary(
    state: dict[str, object],
    level: int | None = 50,
    noexp: bool | None = None,
    auto_noexp: bool | None = None,
    numbermobs: bool = False,
    dead_colour: str = "@D",
    notlevel_colour: str = "@C",
) -> dict[str, object] | None:
    """Build the summary view of a state with a core ViewBuilder."""
    from bastproxy.libs.webview import ViewBuilder, validate_view

    view = build_summary_view(
        ViewBuilder(_to_spans),
        state,
        1000.0,
        level,
        noexp=noexp,
        auto_noexp=auto_noexp,
        numbermobs=numbermobs,
        dead_colour=dead_colour,
        notlevel_colour=notlevel_colour,
    )
    if view is not None:
        validate_view(view)
    return view


def _on_cp(**changes: object) -> dict[str, object]:
    """Return a state on a campaign with a live and a dead mob."""
    state = new_state(500.0, 50)
    state["mobsleft"] = [new_mob("A rat", "Sewers", False), new_mob("A bat", "Cave", True)]
    state.update(changes)
    return state


def _texts(spans: list[dict[str, object]]) -> list[str]:
    return [str(span["text"]) for span in spans]


def test_view_changed_event_is_described() -> None:
    """The view-changed event has a description and no arguments."""
    assert EVENTS["view_changed"]["description"]
    assert EVENTS["view_changed"]["arg_descriptions"] == {}


def test_summary_on_a_campaign() -> None:
    """The header counts the mobs, dead ones are dimmed and the countdown ends the campaign."""
    view = _summary(_on_cp())
    assert view is not None
    assert _texts(view["header"][0]["spans"]) == ["@YCampaign mobs left: @w2"]  # type: ignore[index]
    rows = view["body"][0]["rows"]  # type: ignore[index]
    assert [[_texts(cell)[0] for cell in row["cells"]] for row in rows] == [
        ["@wA rat", "@wSewers"],
        ["@DA bat", "@DCave"],
    ]
    spans = view["footer"][0]["spans"]  # type: ignore[index]
    countdown = next(span for span in spans if "countdown" in span)
    assert countdown["countdown"] == 500.0 + CP_DURATION
    assert countdown["format"] == "auto"


def test_summary_without_numbers_is_unchanged() -> None:
    """By default the table has the mob and location columns only."""
    view = _summary(_on_cp())
    assert view is not None
    assert [column["id"] for column in view["body"][0]["columns"]] == ["mob", "location"]  # type: ignore[index]


def test_summary_numbers_the_mobs() -> None:
    """With numbermobs the table has a leading # column with 1), 2), ..."""
    view = _summary(_on_cp(), numbermobs=True)
    assert view is not None
    table = view["body"][0]  # type: ignore[index]
    assert [column["id"] for column in table["columns"]] == ["number", "mob", "location"]
    assert [[_texts(cell)[0] for cell in row["cells"]] for row in table["rows"]] == [
        ["@w1)", "@wA rat", "@wSewers"],
        ["@D2)", "@DA bat", "@DCave"],
    ]


def test_summary_dead_colour_is_the_given_one() -> None:
    """A dead mob uses the dead colour; a live one stays white."""
    view = _summary(_on_cp(), dead_colour="@R")
    assert view is not None
    rows = view["body"][0]["rows"]  # type: ignore[index]
    assert [[_texts(cell)[0] for cell in row["cells"]] for row in rows] == [
        ["@wA rat", "@wSewers"],
        ["@RA bat", "@RCave"],
    ]


def test_summary_notlevel_colour_is_the_given_one() -> None:
    """A level that is not the current one uses the not-level colour."""
    view = _summary(_on_cp(), level=60, notlevel_colour="@M")
    assert view is not None
    assert _texts(view["footer"][0]["spans"])[-1] == "@Y - Level: @M50"  # type: ignore[index]


def test_summary_level_colours() -> None:
    """The level is white when it is the character's, cyan when not, a dash when unknown."""
    same = _summary(_on_cp(), level=50)
    other = _summary(_on_cp(), level=60)
    unknown = _summary(_on_cp(level=None), level=60)
    assert same is not None
    assert other is not None
    assert unknown is not None
    assert _texts(same["footer"][0]["spans"])[-1] == "@Y - Level: @w50"  # type: ignore[index]
    assert _texts(other["footer"][0]["spans"])[-1] == "@Y - Level: @C50"  # type: ignore[index]
    assert _texts(unknown["footer"][0]["spans"])[-1] == "@Y - Level: @w-"  # type: ignore[index]


def test_summary_escapes_mud_text() -> None:
    """An @ in a name or a location is doubled."""
    state = _on_cp()
    state["mobsleft"] = [new_mob("@RBad", "@Gwhere", False)]
    view = _summary(state)
    assert view is not None
    cells = view["body"][0]["rows"][0]["cells"]  # type: ignore[index]
    assert [_texts(cell)[0] for cell in cells] == ["@w@@RBad", "@w@@Gwhere"]


def test_summary_with_no_mobs_left() -> None:
    """A campaign with no mobs left still builds a valid view."""
    view = _summary(_on_cp(mobsleft=[]))
    assert view is not None
    assert view["body"][0]["rows"] == []  # type: ignore[index]
    assert _texts(view["header"][0]["spans"]) == ["@YCampaign mobs left: @w0"]  # type: ignore[index]


def test_summary_without_a_start_time_shows_a_dash() -> None:
    """With no start time there is no countdown."""
    view = _summary(_on_cp(starttime=0))
    assert view is not None
    spans = view["footer"][0]["spans"]  # type: ignore[index]
    assert not any("countdown" in span for span in spans)
    assert "@w-" in _texts(spans)


def _line(view: dict[str, object] | None) -> str:
    assert view is not None
    return _texts(view["body"][0]["lines"][0]["spans"])[0]  # type: ignore[index]


def test_summary_off_a_campaign() -> None:
    """Off a campaign one line says whether a campaign can be taken; cantake comes first."""
    off: dict[str, object] = {"oncp": False, "cantake": False, "shtime": None}
    assert _line(_summary(off)) == "@wYou may not take a campaign yet"
    assert _line(_summary({**off, "shtime": "1 hour"})) == "@wYou can take a campaign in: 1 hour"
    assert (
        _line(_summary({**off, "cantake": True, "shtime": "1 hour"}))
        == "@wYou can take a campaign at this level"
    )
    assert _line(_summary({**off, "shtime": "@Rsoon"})) == ("@wYou can take a campaign in: @@Rsoon")


def test_summary_is_none_when_nothing_is_known() -> None:
    """A state that has never been on or off a campaign gives no view."""
    assert _summary({}) is None


def test_new_state_cantake_starts_unknown() -> None:
    """A new campaign does not know yet whether another can be taken."""
    assert new_state(1.0, 5)["cantake"] is None


def _footer_texts(view: dict[str, object] | None) -> list[list[str]]:
    assert view is not None
    return [_texts(line["spans"]) for line in view["footer"]]  # type: ignore[attr-defined]


def test_summary_footer_cantake_true_line() -> None:
    """On a campaign with cantake True the footer ends with the may-take line."""
    footer = _footer_texts(_summary(_on_cp(cantake=True)))
    assert len(footer) == 2
    assert footer[-1] == ["@wYou may take a campaign at this level."]


def test_summary_footer_cantake_false_line() -> None:
    """On a campaign with cantake False the footer ends with the must-level line."""
    footer = _footer_texts(_summary(_on_cp(cantake=False)))
    assert len(footer) == 2
    assert footer[-1] == ["@wYou will have to level before you can go on another campaign."]


def test_summary_footer_cantake_unknown_has_no_extra_line() -> None:
    """With cantake None or absent the footer is the single time and level line."""
    assert len(_footer_texts(_summary(_on_cp(cantake=None)))) == 1
    state = _on_cp()
    state.pop("cantake", None)
    assert len(_footer_texts(_summary(state))) == 1


def test_summary_off_campaign_ignores_footer_cantake_line() -> None:
    """Off a campaign the view is still the single line and has no footer."""
    view = _summary({"oncp": False, "cantake": True, "shtime": None})
    assert view is not None
    assert not view.get("footer")


@pytest.mark.parametrize(
    ("campaign_level", "current_level", "expected"),
    [
        (50, 51, True),
        (50, 50, False),
        (50, 3, False),
        (None, 51, False),
        (50, None, False),
        ("50", 51, False),
    ],
)
def test_level_allows_campaign(
    campaign_level: object, current_level: object, expected: bool
) -> None:
    """Only a level above the campaign's own level allows another campaign."""
    assert level_allows_campaign(campaign_level, current_level) is expected


def _menu(view: dict[str, object] | None) -> list[dict[str, object]]:
    """Return the menu items of a view, empty when it has none."""
    assert view is not None
    return view.get("menu", [])  # type: ignore[return-value]


def test_summary_without_the_auto_argument_is_unchanged() -> None:
    """With auto_noexp None the view has no noexp menu or badge, whatever noexp is."""
    plain = _summary(_on_cp())
    assert _summary(_on_cp(), noexp=True) == plain
    assert len(_footer_texts(plain)) == 1
    assert "menu" not in plain  # type: ignore[operator]
    assert "badge" not in plain  # type: ignore[operator]
    off: dict[str, object] = {"oncp": False, "cantake": True}
    assert _summary(off, noexp=True) == _summary(off)


def test_summary_footer_has_no_noexp_lines() -> None:
    """The noexp state is in the menu and badge, never in the footer."""
    for noexp in (True, False, None):
        footer = _footer_texts(_summary(_on_cp(cantake=True), noexp=noexp, auto_noexp=True))
        assert len(footer) == 2
        assert footer[1] == ["@wYou may take a campaign at this level."]
        assert not any("oexp" in text or "NOEXP" in text for line in footer for text in line)


def test_summary_badge_only_while_noexp_is_on() -> None:
    """The title bar badge is NOEXP when noexp is on, absent when it is off or unknown."""
    on = _summary(_on_cp(), noexp=True, auto_noexp=False)
    assert on is not None
    assert [span["text"] for span in on["badge"]] == ["@RNOEXP"]  # type: ignore[attr-defined]
    for value in (False, None):
        view = _summary(_on_cp(), noexp=value, auto_noexp=False)
        assert view is not None
        assert "badge" not in view


def test_summary_auto_menu_item_toggles_the_setting() -> None:
    """ "Auto noexp" is a checked item that runs the set command to switch the setting."""
    off = _menu(_summary(_on_cp(), auto_noexp=False))[0]
    assert off == {
        "label": "Auto noexp",
        "command": "#bp.aardwolf.noexp.set",
        "args": ["auto", "true"],
        "checked": False,
    }
    on = _menu(_summary(_on_cp(), auto_noexp=True))[0]
    assert on == {
        "label": "Auto noexp",
        "command": "#bp.aardwolf.noexp.set",
        "args": ["auto", "false"],
        "checked": True,
    }


def test_summary_state_menu_item_is_display_only() -> None:
    """The noexp state item has a checkmark while noexp is on and no command."""
    on = _menu(_summary(_on_cp(), noexp=True, auto_noexp=False))
    assert on[1] == {"label": "Noexp is on", "checked": True}
    assert "command" not in on[1]
    for value in (False, None):
        item = _menu(_summary(_on_cp(), noexp=value, auto_noexp=False))[1]
        assert item == {"label": "Noexp is off", "checked": False}
        assert "command" not in item


def test_summary_off_a_campaign_has_the_noexp_menu_and_badge() -> None:
    """Off a campaign the one line has no footer; the menu and badge carry noexp."""
    view = _summary({"oncp": False, "cantake": True}, noexp=True, auto_noexp=False)
    assert view is not None
    assert _line(view) == "@wYou can take a campaign at this level"
    assert "footer" not in view
    assert [item["label"] for item in _menu(view)] == ["Auto noexp", "Noexp is on"]
    assert [span["text"] for span in view["badge"]] == ["@RNOEXP"]  # type: ignore[attr-defined]
    quiet = _summary({"oncp": False, "cantake": True}, noexp=False, auto_noexp=True)
    assert quiet is not None
    assert "footer" not in quiet
    assert "badge" not in quiet
