"""Tests for the pure helpers of the chatecho plugin, one per branch of the original.

The original is ``aard_chat_echo.xml`` of the old plugin (``commas.lua`` for the durations). The
names and the chat text are made up.
"""

import json

import pytest

from aardwolf.chatecho.libs import (
    DONATION_RE,
    IG_RE,
    INIT_CHANNEL_KEYS,
    INIT_NONCHANNEL_KEYS,
    MUTE_FOOTER,
    NONCHANNEL_TRIGGERS,
    Mutes,
    apply_mute,
    apply_unmute,
    channels_from_store,
    check_muted,
    convert_time,
    echo_all,
    echo_status_lines,
    is_valid_name,
    lua_round,
    mute_list_lines,
    mutes_from_store,
    mutes_to_store,
    prune_mutes,
    rejection_lines,
    should_echo,
    skip_donation,
    sorted_mute_list,
    split_echo,
)

NOW = 1_000_000


def cmd(name: str) -> str:
    """A command builder that holds no real plugin id."""
    return f"#bp.test.{name}"


def test_b2_donation_filter_four_cases() -> None:
    donation = "CLAN ANNOUNCEMENT: Alice has donated 5 gold"
    assert skip_donation(False, False, donation) is True
    assert skip_donation(True, False, donation) is False  # never_hide
    assert skip_donation(False, True, donation) is False  # donations echoed
    assert skip_donation(False, False, "CLAN ANNOUNCEMENT: Alice has left") is False
    assert skip_donation(False, False, "Alice says hi") is False
    assert DONATION_RE.match("CLAN ANNOUNCEMENT: Al1ce has donated") is None


def test_b4_echo_rule() -> None:
    assert should_echo(True, False, True) is True  # never_hide wins, even muted
    assert should_echo(False, True, False) is True
    assert should_echo(False, True, True) is False
    assert should_echo(False, False, False) is False


def test_b7_split_echo_adds_a_blank_line_unless_compact() -> None:
    assert split_echo("Alice: hi", False) == ["Alice: hi", ""]
    assert split_echo("Alice: hi", True) == ["Alice: hi"]
    assert split_echo("a\r\nb\nc", True) == ["a", "b", "c"]
    assert split_echo("", False) == ["", ""]
    assert split_echo("beep\a", True) == ["beep\a"]


def test_b9_untagged_regexes() -> None:
    assert [name for name, _ in NONCHANNEL_TRIGGERS] == [
        "warfare",
        "remort_auction",
        "global_quest",
        "info",
        "raidinfo",
        "claninfo",
    ]
    assert dict(NONCHANNEL_TRIGGERS)["warfare"] == r"^(WARFARE|GENOCIDE):.+$"


def test_b11_check_muted_cases() -> None:
    mutes: Mutes = {"alice": True, "bob": NOW + 60, "carol": NOW - 1}
    assert check_muted(mutes, "ALICE", NOW) == (True, False)
    assert check_muted(mutes, "Bob", NOW) == (True, False)
    assert check_muted(mutes, "Dave", NOW) == (False, False)
    assert check_muted(mutes, "Carol", NOW) == (False, True)
    assert "carol" not in mutes
    # expiring exactly now is expired
    mutes["erin"] = NOW
    assert check_muted(mutes, "erin", NOW) == (False, True)


def test_b22_empty_player_is_not_muted() -> None:
    assert check_muted({"alice": True}, "", NOW) == (False, False)


def test_b12_mute_messages() -> None:
    mutes: Mutes = {}
    assert apply_mute(mutes, "Alice", None, NOW) == "Muting Alice until removed."
    assert mutes == {"alice": True}
    assert apply_mute(mutes, "Alice", 5, NOW) == "Muting Alice for 5 minutes."
    assert mutes == {"alice": NOW + 300}  # a remute overwrites
    assert apply_mute(mutes, "Bob", int("05"), NOW) == "Muting Bob for 5 minutes."
    assert apply_mute(mutes, "Bob", 0, NOW) == "Muting Bob for 0 minutes."
    assert mutes["bob"] == NOW
    assert check_muted(mutes, "Bob", NOW) == (False, True)  # 0 minutes expires at once


def test_b12_unmute_messages() -> None:
    mutes: Mutes = {"alice": True}
    assert apply_unmute(mutes, "Alice", NOW) == "Removing Alice from your muted list."
    assert mutes == {}
    assert apply_unmute(mutes, "Alice", NOW) == "Alice is not currently muted."
    mutes["bob"] = NOW - 5
    assert apply_unmute(mutes, "Bob", NOW) == "Bob is not currently muted."
    assert mutes == {}


def test_b12_name_must_be_word_characters() -> None:
    assert is_valid_name("Alice_2") is True
    assert is_valid_name("") is False
    assert is_valid_name("Al ice") is False
    assert is_valid_name("Al-ice") is False


def test_b13_list_rows_sorted_forever_and_about() -> None:
    mutes: Mutes = {"bob": True, "alice": NOW + 3 * 3600, "carol": NOW - 1}
    assert sorted_mute_list(mutes, NOW) == ["Alice", "Bob"]
    assert mute_list_lines(mutes, NOW) == [
        "You are muting:",
        "  1) - Alice (about 3 h)",
        "  2) - Bob (forever)",
        "",
        MUTE_FOOTER,
    ]


def test_b13_empty_list_and_footer() -> None:
    assert mute_list_lines({}, NOW) == ["You are not currently muting anyone.", MUTE_FOOTER]
    assert mute_list_lines({"carol": NOW - 1}, NOW)[0] == "You are not currently muting anyone."
    assert MUTE_FOOTER == (
        "(Muted players are not ignored in game, only removed from your channel output.)"
    )


def test_b13_prune_mutes() -> None:
    mutes: Mutes = {"alice": True, "bob": NOW - 1, "carol": NOW + 1}
    assert prune_mutes(mutes, NOW) is True
    assert mutes == {"alice": True, "carol": NOW + 1}
    assert prune_mutes(mutes, NOW) is False


@pytest.mark.parametrize(
    ("secs", "text"),
    [
        (0, "0 s"),
        (59, "59 s"),
        (59.4, "59 s"),
        (59.5, "1 m"),
        (3569, "59 m"),
        (59.5 * 60, "1 h"),
        (23.5 * 3600 - 1, "23 h"),
        (23.5 * 3600, "1 d"),
        (6.5 * 86400 - 1, "6 d"),
        (6.5 * 86400, "1 w"),
        (14 * 86400, "2 w"),
        (-90, "-2 m"),
        (-5, "-5 s"),
    ],
)
def test_b13b_convert_time(secs: float, text: str) -> None:
    assert convert_time(secs) == text


def test_b13b_round_halves_go_away_from_zero() -> None:
    assert [lua_round(x) for x in (1.5, 2.5, 0.49, -1.5, -2.5, -0.49)] == [2, 3, 0, -2, -3, 0]


def test_b14_cleared_list_has_no_rows() -> None:
    mutes: Mutes = {"alice": True}
    mutes.clear()
    assert mute_list_lines(mutes, NOW)[0] == "You are not currently muting anyone."


def test_b15_status_lines_sorted_with_colours() -> None:
    assert echo_status_lines({"say": False, "answer": True}) == [
        "@YCurrent channel echo status: @w",
        "@Yanswer @Gtrue@w",
        "@Ysay @Rfalse@w",
        "",
    ]


def test_b16_b17_echo_all_sets_every_entry() -> None:
    table = {"say": False, "tell": True}
    echo_all(table, True)
    assert table == {"say": True, "tell": True}
    echo_all(table, False)
    assert table == {"say": False, "tell": False}


def test_b17_rejection_message_has_no_lua_code() -> None:
    lines = rejection_lines(cmd)
    assert lines[0] == "" and lines[-1] == ""
    text = "\n".join(lines)
    assert "#bp.test.echo on" in text and "#bp.test.channels" in text
    assert "CallPlugin" not in text
    assert "such as chatwin" in lines[3]
    assert all(line.startswith("@Y") and line.endswith("@w") for line in lines[1:4])


def test_b19_ig_regex() -> None:
    for text in ("ig", "ign", "IGNO", "ignor", "ignore", "ig Alice", "ignore  Bob_1"):
        assert IG_RE.match(text), text
    for text in ("igx", "ignored Alice", "ig Alice Bob", "light"):
        assert IG_RE.match(text) is None, text
    found = IG_RE.match("ignore  Alice")
    assert found is not None and (found.group(2) or "").strip() == "Alice"


def test_b21_defaults() -> None:
    assert len(INIT_CHANNEL_KEYS) == 47
    assert len(set(INIT_CHANNEL_KEYS)) == 47
    assert INIT_CHANNEL_KEYS[0] == "answer" and INIT_CHANNEL_KEYS[-1] == "yell"
    assert INIT_NONCHANNEL_KEYS == (
        "info",
        "raidinfo",
        "claninfo",
        "clan_donations",
        "global_quest",
        "warfare",
        "remort_auction",
    )
    channels = channels_from_store(None, INIT_CHANNEL_KEYS)
    assert set(channels) == set(INIT_CHANNEL_KEYS)
    assert all(channels.values())
    nonchannels = channels_from_store(None, INIT_NONCHANNEL_KEYS)
    assert all(nonchannels.values()) and len(nonchannels) == 7


def test_d10_store_round_trip() -> None:
    mutes: Mutes = {"alice": True, "007": NOW + 60}
    saved = json.loads(json.dumps(mutes_to_store(mutes)))
    assert mutes_from_store(saved) == mutes
    assert mutes_from_store("junk") == {}
    assert mutes_from_store([["alice"], [1, True], ["bob", "x"], ["carol", False], 3]) == {}
    table = channels_from_store({"say": False, "newchan": True}, INIT_CHANNEL_KEYS)
    assert table["say"] is False and table["newchan"] is True and table["answer"] is True
    assert channels_from_store("junk", ("say",)) == {"say": True}
