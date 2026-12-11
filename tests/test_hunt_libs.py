"""Tests for the pure state of the hunt plugin: every branch of the hunt, with made-up mobs."""

import pytest

from aardwolf.hunt.libs import (
    ALIAS_GROUP,
    EXIT_NAMES,
    GROUP_DOOR,
    GROUP_HUNT,
    MAXSENDS_DEFAULT,
    Effects,
    HuntState,
    clean_direction,
    find_arguments,
    name_matches,
    our_alias,
    strip_mobnum,
    to_num,
    unsafe_send,
    where_room,
)

CMD = "#bp.aardwolf.hunt"


def auto_state(mob: str = "goblin") -> HuntState:
    """A state with an auto hunt of a mob under way."""
    state = HuntState()
    state.auto(mob)
    return state


def trick_state(mob: str = "goblin") -> HuntState:
    """A state with a hunt trick of a mob under way."""
    state = HuntState()
    state.trick(mob)
    return state


# helpers


@pytest.mark.parametrize(
    ("mob", "expected"),
    [
        ("goblin", "goblin"),
        ("2.goblin", "goblin"),
        ("12.half-orc", "half-orc"),
        (".goblin", "goblin"),
        ("", ""),
        ("3.", ""),
    ],
)
def test_tmob_strip_pattern(mob: str, expected: str) -> None:
    """A leading count and dot are removed from the mob name."""
    assert strip_mobnum(mob) == expected


def test_name_matches_half_orc() -> None:
    """The match is a case insensitive plain substring: no Lua pattern characters."""
    assert name_matches("A Half-Orc scout", "half-orc")
    assert name_matches("a goblin scout", "")
    assert not name_matches("a goblin scout", "orc")
    assert not name_matches("a goblin scout", "(scout")


def test_where_room_column_and_trim() -> None:
    """The room name starts at column 30 of a where line and loses its padding."""
    line = "a goblin scout".ljust(29) + " The Quiet Glade  "
    assert where_room(line) == "The Quiet Glade"


def test_find_arguments_quotes_the_room() -> None:
    """The room name is one quoted word, then the bare area flag."""
    assert find_arguments("The Quiet Glade") == "--area= -- 'The Quiet Glade'"
    assert find_arguments("Glade") == "--area= -- Glade"


def test_find_arguments_dash_room_is_text_not_an_option() -> None:
    """A room name that starts with a dash follows ``--``, so it is read as text (owner D5)."""
    assert find_arguments("-Dark Cave-") == "--area= -- '-Dark Cave-'"
    assert find_arguments("-Cave") == "--area= -- -Cave"
    # the area flag with its empty value comes first: after ``--`` nothing is an option
    assert find_arguments("-Dark Cave-").index("--area=") < find_arguments("-Dark Cave-").index(
        " -- "
    )


@pytest.mark.parametrize(
    ("value", "expected"),
    [(8, 8), ("8", 8), (" 12 ", 12), ("x", None), (None, None), (True, None), (3.5, 3.5)],
)
def test_to_num(value: object, expected: float | None) -> None:
    """tonumber: numbers and numeric strings are numbers, the rest nil."""
    assert to_num(value) == expected


def test_our_alias_needs_group_and_tail() -> None:
    """Only an alias in the plugin's group that ends in its command is the plugin's."""
    ours = {"group": ALIAS_GROUP, "expansion": "#bp.aardwolf.hunt.trick"}
    assert our_alias("ht", ours)
    assert not our_alias("ha", ours)
    assert not our_alias("ht", {"group": "", "expansion": "#bp.aardwolf.hunt.trick"})
    assert not our_alias("ht", None)
    assert not our_alias("other", ours)


# the commands


def test_auto_start_groups_and_send() -> None:
    """auto turns on the hunt and door groups and sends hunt (C7)."""
    state = HuntState()
    fx = state.auto("goblin")
    assert fx.notes == ["Hunting goblin"]
    assert fx.groups == [(GROUP_HUNT, True), (GROUP_DOOR, True)]
    assert fx.sends == ["hunt goblin"]
    assert state.htype == "auto"


def test_trick_start_no_door_group_noecho() -> None:
    """trick turns on the hunt group only and sends hunt (C12)."""
    state = HuntState()
    state.mobnum = 4
    fx = state.trick("goblin")
    assert fx.notes == ["Using hunttrick to hunt goblin"]
    assert fx.groups == [(GROUP_HUNT, True)]
    assert fx.sends == ["hunt goblin"]
    assert state.htype == "trick"
    assert state.mobnum == 4


def test_auto_help_shows_trick_header() -> None:
    """auto help: the header says trick, then four lines (C1)."""
    fx = HuntState().auto("help")
    assert fx.notes[1] == "hunt trick"
    assert fx.notes[3:] == [
        f"Usage: {CMD}.auto <mobname>",
        "autohunt a mob",
        "(optional) argument 1 is the mob to hunt",
        "  if no mob is specified, the plugin will hunt the last mob that was tried",
    ]
    assert not fx.sends


@pytest.mark.parametrize("arg", [None, "help"])
def test_trick_help(arg: str | None) -> None:
    """trick with no mob, or help, shows the usage (C9, C10)."""
    state = HuntState()
    fx = state.trick(arg)
    assert fx.notes[3:] == [
        f"Usage: {CMD}.trick <mobname>",
        "use the hunt trick to find the room a mob is in",
        "(optional) argument 1 is the mob to find",
        "  if no mob is specified, the plugin will find the last mob that was tried",
    ]
    assert state.htype == ""
    assert not fx.sends


def test_auto_mobinterrupted_used_and_cleared() -> None:
    """auto with no mob takes the mob a fight paused, once (C3)."""
    state = HuntState()
    state.mobinterrupted = "goblin"
    fx = state.auto(None)
    assert fx.sends == ["hunt goblin"]
    assert state.mobinterrupted is None


def test_auto_mobinterrupted_empty_string_truthy() -> None:
    """A paused empty mob name still counts as a mob, as an empty string is a value in Lua."""
    state = HuntState()
    state.mobinterrupted = ""
    fx = state.auto(None)
    assert fx.sends == ["hunt "]
    assert fx.notes == ["Hunting "]


def test_auto_empty_quoted_arg_truthy() -> None:
    """An empty given mob is a mob (C4)."""
    fx = HuntState().auto("")
    assert fx.sends == ["hunt "]


def test_auto_no_arg_no_interrupted_message() -> None:
    """auto with nothing to hunt says so and sends nothing (C5)."""
    state = HuntState()
    fx = state.auto(None)
    assert fx.notes == ["I don't have a mob to hunt!"]
    assert not fx.sends
    assert state.htype == ""
    assert state.mob is False


def test_auto_false_paused_mob_is_no_mob() -> None:
    """A paused mob of false (Lua nil) is no mob."""
    state = HuntState()
    state.mobinterrupted = False
    assert state.auto(None).notes == ["I don't have a mob to hunt!"]


def test_auto_while_active_restarts_on_the_new_mob() -> None:
    """auto with a mob while a hunt runs resets and starts again, not a silent clobber (C6).

    An approved owner difference from the original, which only changed the mob.
    """
    state = auto_state("goblin")
    state.count = 1
    state.lastroom = 9
    state.sends = 5
    fx = state.auto("orc")
    assert fx.notes == ["Hunting orc"]
    assert fx.sends == ["hunt orc"]
    assert fx.groups == [
        (GROUP_HUNT, False),
        (GROUP_DOOR, False),
        (GROUP_HUNT, True),
        (GROUP_DOOR, True),
    ]
    assert state.mob == "orc"
    assert state.htype == "auto"
    assert state.count == 0
    assert state.lastroom == -1
    assert state.sends == 1


def test_auto_while_active_no_arg_restarts_on_the_current_mob() -> None:
    """A bare auto while a hunt runs restarts on the mob it hunts (C5, C6)."""
    state = auto_state("goblin")
    state.sends = 5
    fx = state.auto(None)
    assert fx.notes == ["Hunting goblin"]
    assert fx.sends == ["hunt goblin"]
    assert state.mob == "goblin"
    assert state.sends == 1


def test_auto_while_active_restart_resets_the_cap() -> None:
    """The restart counts its sends from zero, so a hunt near the cap goes on."""
    state = auto_state("goblin")
    state.maxsends = 10
    state.sends = 10
    fx = state.auto("orc")
    assert fx.sends == ["hunt orc"]
    assert not fx.errors


def test_trick_while_active_clobbers_mob() -> None:
    """trick with a mob while a hunt runs changes the mob and starts nothing (C11)."""
    state = auto_state("goblin")
    fx = state.trick("orc")
    assert not fx.notes
    assert not fx.sends
    assert state.mob == "orc"
    assert state.htype == "auto"


def test_stop_auto_off() -> None:
    """stop ends an auto hunt: off and reset (C13, D4)."""
    state = auto_state()
    fx = state.stop()
    assert fx.notes == ["Autohunt: off"]
    assert fx.groups == [(GROUP_HUNT, False), (GROUP_DOOR, False)]
    assert state.htype == ""
    assert state.mob == ""


def test_stop_trick_could_not_find() -> None:
    """stop during a trick says the mob was not found (D2)."""
    state = trick_state("goblin")
    fx = state.stop()
    assert fx.notes == ["Could not find goblin", "Autohunt: off"]
    assert state.htype == ""


def test_stop_idle_off() -> None:
    """stop with no hunt still prints off and resets (C14)."""
    fx = HuntState().stop()
    assert fx.notes == ["Autohunt: off"]
    assert fx.groups == [(GROUP_HUNT, False), (GROUP_DOOR, False)]


def test_huntreset_keeps_the_rest_of_the_state() -> None:
    """huntreset leaves hmob, lastdir, opening, seenhunt and the paused mob alone (PF 242-250)."""
    state = auto_state()
    state.hmob = "x"
    state.lastdir = "north"
    state.opening = True
    state.seenhunt = True
    state.mobinterrupted = "orc"
    state.huntreset()
    assert (state.hmob, state.lastdir, state.opening) == ("x", "north", True)
    assert state.seenhunt is True
    assert state.mobinterrupted == "orc"
    assert (state.htype, state.count, state.lastroom, state.mob, state.mobnum) == ("", 0, -1, "", 1)


# huntdone


def test_cpmob_trick_found_where() -> None:
    """The trick finds the mob: note, where N.mob, off (D1)."""
    state = trick_state("goblin")
    state.mobnum = 3
    fx = state.huntdone("cpmob")
    assert fx.notes == ["Found at 3.goblin", "Autohunt: off"]
    assert fx.sends == ["where 3.goblin"]
    assert fx.where is None


def test_cpmob_trick_automapper_enables_where() -> None:
    """With the mapper and automapper, the where reply is awaited for the mob (D1)."""
    state = trick_state("goblin")
    state.mapper_installed = True
    state.automapper = True
    fx = state.huntdone("cpmob")
    assert fx.where is True
    assert state.where_on is True
    assert state.hmob == "goblin"
    state.mapper_installed = False
    state2 = trick_state()
    state2.automapper = True
    assert state2.huntdone("cpmob").where is None


def test_cpmob_auto_off() -> None:
    """cpmob during an auto hunt just ends it (D4)."""
    fx = auto_state().huntdone("cpmob")
    assert fx.notes == ["Autohunt: off"]
    assert not fx.sends


def test_notinarea_trick_could_not_find() -> None:
    """The mob is not in the area: the trick gives up (D2)."""
    fx = trick_state("goblin").huntdone("notinarea")
    assert fx.notes == ["Could not find goblin", "Autohunt: off"]


def test_notinarea_auto_off() -> None:
    """notinarea ends an auto hunt with no not-found message (D4, D5)."""
    assert auto_state().huntdone("notinarea").notes == ["Autohunt: off"]


def test_nopath_trick_next_mob() -> None:
    """nopath moves the trick to the next mob of that name (D3)."""
    state = trick_state("goblin")
    fx = state.huntdone("nopath")
    assert fx.sends == ["hunt 2.goblin"]
    assert not fx.notes
    assert not fx.groups
    assert state.mobnum == 2
    assert state.htype == "trick"


def test_ishere_trick_next_mob() -> None:
    """ishere moves the trick to the next mob of that name (D3)."""
    fx = trick_state("goblin").huntdone("ishere")
    assert fx.sends == ["hunt 2.goblin"]


def test_nopath_auto_off() -> None:
    """nopath ends an auto hunt (D4)."""
    assert auto_state().huntdone("nopath").notes == ["Autohunt: off"]


def test_ishere_auto_off() -> None:
    """ishere ends an auto hunt (D4)."""
    assert auto_state().huntdone("ishere").notes == ["Autohunt: off"]


def test_ishere_idle_prints_off() -> None:
    """ishere with no hunt prints off and resets (T9)."""
    fx = HuntState().huntdone("ishere")
    assert fx.notes == ["Autohunt: off"]
    assert fx.groups == [(GROUP_HUNT, False), (GROUP_DOOR, False)]


# huntnext


def test_huntnext_auto_sends_direction() -> None:
    """An auto hunt line naming the mob sends the direction (N2)."""
    state = auto_state("goblin")
    fx = state.huntnext("a goblin scout", "north")
    assert fx.sends == ["north"]
    assert state.lastdir == "north"
    assert state.seenhunt is True


def test_huntnext_auto_strips_the_count() -> None:
    """The count in front of the mob is not part of the name (N1)."""
    fx = auto_state("2.goblin").huntnext("A Goblin Scout", "east")
    assert fx.sends == ["east"]


def test_huntnext_auto_name_mismatch_no_send_sets_seenhunt() -> None:
    """A hunt line for another mob sends nothing but is seen (N3)."""
    state = auto_state("goblin")
    fx = state.huntnext("a dragon", "north")
    assert not fx.sends
    assert state.seenhunt is True


def test_huntnext_trick_increments() -> None:
    """The trick asks for the next mob of that name (N4)."""
    state = trick_state("goblin")
    fx = state.huntnext("a goblin scout", "north")
    assert fx.sends == ["hunt 2.goblin"]
    assert state.mobnum == 2
    fx = state.huntnext("someone else", "south")
    assert fx.sends == ["hunt 3.goblin"]


def test_huntnext_idle_nothing() -> None:
    """With no hunt, a hunt line does nothing but be seen (N5)."""
    state = HuntState()
    fx = state.huntnext("a goblin scout", "north")
    assert not fx.sends
    assert state.seenhunt is True


def test_mob_false_huntnext_aborts_before_seenhunt() -> None:
    """With no mob (false) the original errors before it marks the hunt seen (L1)."""
    state = auto_state("goblin")
    state.mob = False
    fx = state.huntnext("a goblin scout", "north")
    assert not fx.sends
    assert state.seenhunt is False
    assert len(fx.errors) == 1


# doors


def test_opendoor_nopass_sends_open() -> None:
    """A warded door: open the way last tried (O3)."""
    state = auto_state()
    state.lastdir = "north"
    fx = state.opendoor("nopass")
    assert fx.sends == ["open north"]
    assert state.opening is True


def test_opendoor_doorclose_sends_open_empty_lastdir() -> None:
    """A closed door with no direction yet still sends open with an empty direction (O3)."""
    fx = auto_state().opendoor("doorclose")
    assert fx.sends == ["open "]


def test_opendoor_dooropen_sends_lastdir_keeps_opening() -> None:
    """The door opened: go on in the way last tried; opening stays set (O4)."""
    state = auto_state()
    state.lastdir = "north"
    state.opendoor("doorclose")
    fx = state.opendoor("dooropen")
    assert fx.sends == ["north"]
    assert state.opening is True


def test_opendoor_nokey_opening_stops() -> None:
    """A locked door after an open try ends the hunt (O1)."""
    state = auto_state()
    state.lastdir = "north"
    state.opendoor("doorclose")
    fx = state.opendoor("nokey")
    assert fx.notes == ["Could not open door", "Autohunt: off"]
    assert state.opening is False
    assert state.htype == ""


def test_opendoor_nokey_not_opening_ignored() -> None:
    """A locked door when no open was tried does nothing (O2)."""
    fx = auto_state().opendoor("nokey")
    assert fx == type(fx)()


# where


def test_where_match_runs_mapper_find() -> None:
    """The where line with the mob turns the catch-all off and names the room (W1)."""
    state = trick_state("goblin")
    state.mapper_installed = True
    state.automapper = True
    state.huntdone("cpmob")
    line = "a goblin scout".ljust(29) + " The Quiet Glade"
    fx = state.where(line)
    assert fx.find_room == "The Quiet Glade"
    assert fx.where is False
    assert state.where_on is False


def test_where_empty_or_other_line_stays_on() -> None:
    """An empty line or one without the mob changes nothing (W2)."""
    state = trick_state("goblin")
    state.mapper_installed = True
    state.automapper = True
    state.huntdone("cpmob")
    for line in ("", "a dragon".ljust(29) + " The Lair"):
        fx = state.where(line)
        assert fx.where is None
        assert fx.find_room is None
    assert state.where_on is True


def test_where_not_reset_by_huntreset() -> None:
    """The reset at the end of a hunt does not turn the where catch-all off (W2)."""
    state = trick_state("goblin")
    state.mapper_installed = True
    state.automapper = True
    state.huntdone("cpmob")
    fx = state.huntreset()
    assert fx.where is None
    assert state.where_on is True
    assert state.hmob == "goblin"


# GMCP


def test_char_status_fighting_interrupts() -> None:
    """A fight pauses the hunt and keeps the mob for a restart (G1)."""
    state = auto_state("goblin")
    fx = state.char_status(8)
    assert fx.notes == [f"Autohunt: paused (Fighting), type {CMD}.auto to restart"]
    assert state.mobinterrupted == "goblin"
    assert state.htype == ""
    assert fx.groups == [(GROUP_HUNT, False), (GROUP_DOOR, False)]


def test_char_status_idle_ignored() -> None:
    """Fighting with no hunt, or another state, does nothing."""
    assert HuntState().char_status(8) == HuntState().char_status(3)
    state = auto_state()
    assert not state.char_status(3).notes
    assert state.htype == "auto"


def test_char_status_string_state() -> None:
    """The state may arrive as a string."""
    state = trick_state()
    assert state.char_status("8").notes == [
        f"Autohunt: paused (Fighting), type {CMD}.trick to restart"
    ]


def test_missing_char_status_state_logs_an_error() -> None:
    """A char.status with no state is the original's Lua error: nothing changes, an error logs."""
    state = auto_state()
    fx = state.char_status(None)
    assert len(fx.errors) == 1
    assert not fx.notes
    assert not fx.groups
    assert state.htype == "auto"


def test_room_info_without_a_number_is_nil() -> None:
    """A room with no number is nil, which differs from the last room: hunt again (owner D2)."""
    state = auto_state("goblin")
    state.huntnext("a goblin scout", "north")
    state.count = 1
    fx = state.room_info(None)
    assert fx.sends == ["hunt goblin"]
    assert state.seenhunt is False
    assert state.count == 0
    assert state.lastroom is None


def test_room_info_without_a_number_and_no_hunt_line_only_forgets_the_room() -> None:
    """With no hunt line seen the nil room sends nothing and leaves the count alone."""
    state = auto_state("goblin")
    state.count = 1
    fx = state.room_info(None)
    assert not fx.sends
    assert state.count == 1
    assert state.lastroom is None
    assert state.htype == "auto"


def test_room_info_nil_twice_is_the_same_room() -> None:
    """nil ~= nil is false, so a second room without a number sends nothing."""
    state = auto_state("goblin")
    state.room_info(None)
    state.huntnext("a goblin scout", "north")
    assert not state.room_info(None).sends


def test_room_info_auto_seenhunt_resends() -> None:
    """A new room after a hunt line hunts again (G2)."""
    state = auto_state("goblin")
    state.huntnext("a goblin scout", "north")
    fx = state.room_info(4001)
    assert fx.sends == ["hunt goblin"]
    assert state.seenhunt is False
    assert state.lastroom == 4001
    assert state.count == 0


def test_room_info_trick_only_resets_count() -> None:
    """During a trick a new room resets the count and sends nothing (G2)."""
    state = trick_state("goblin")
    state.seenhunt = True
    state.count = 1
    fx = state.room_info(4001)
    assert not fx.sends
    assert state.count == 0
    assert state.seenhunt is True


def test_room_info_same_room_nothing() -> None:
    """The same room again does nothing (G2)."""
    state = auto_state("goblin")
    state.room_info(4001)
    state.huntnext("a goblin scout", "north")
    state.count = 1
    fx = state.room_info(4001)
    assert not fx.sends
    assert state.count == 1


def test_room_info_non_number_is_nil() -> None:
    """A room number that is not a number is stored as nil, and differs from every room."""
    state = auto_state("goblin")
    state.room_info("abc")
    assert state.lastroom is None
    state.huntnext("a goblin scout", "north")
    assert state.room_info(7).sends == ["hunt goblin"]


def test_room_info_seenhunt_survives_reset() -> None:
    """A reset keeps seenhunt, so a later hunt acts on the first room it sees (G2, PF 242-250)."""
    state = auto_state("goblin")
    state.huntnext("a goblin scout", "north")
    state.stop()
    state.auto("orc")
    assert state.seenhunt is True
    assert state.room_info(5).sends == ["hunt orc"]


def test_mob_false_room_info_aborts_before_count() -> None:
    """With no mob (false) the original errors before the count and last room change (L1)."""
    state = auto_state("goblin")
    state.seenhunt = True
    state.count = 1
    state.lastroom = 9
    state.mob = False
    fx = state.room_info(10)
    assert not fx.sends
    assert len(fx.errors) == 1
    assert state.count == 1
    assert state.lastroom == 9
    assert state.seenhunt is True


def test_wrongdir_two_finishes_auto() -> None:
    """Two wrong ways in a row end an auto hunt (G3)."""
    state = auto_state()
    assert not state.wrongdir().notes
    fx = state.wrongdir()
    assert fx.notes == ["Autohunt: haven't moved in 2 hunts, so finishing", "Autohunt: off"]
    assert state.htype == ""


def test_wrongdir_counts_while_idle_carry_over() -> None:
    """The count runs with no hunt too, and a hunt that starts soon ends on the next one (G3)."""
    state = HuntState()
    state.wrongdir()
    state.auto("goblin")
    fx = state.wrongdir()
    assert "Autohunt: off" in fx.notes
    assert state.htype == ""


def test_wrongdir_trick_does_not_finish() -> None:
    """Wrong ways do not end a trick."""
    state = trick_state()
    state.wrongdir()
    assert not state.wrongdir().notes
    assert state.htype == "trick"


# the rules that keep the hunt from running away


def test_disconnect_resets() -> None:
    """A disconnect forgets the hunt and the where reply, with no message."""
    state = trick_state("goblin")
    state.where_on = True
    fx = state.disconnect()
    assert not fx.notes
    assert not fx.sends
    assert fx.where is False
    assert state.htype == ""
    assert state.where_on is False
    assert auto_state().disconnect().groups == [(GROUP_HUNT, False), (GROUP_DOOR, False)]


def test_user_typed_line_stops_auto() -> None:
    """A command the user types stops an auto hunt."""
    state = auto_state()
    fx = state.user_command()
    assert fx.notes == ["Autohunt: stopped, you typed a command", "Autohunt: off"]
    assert state.htype == ""


def test_typed_line_does_not_stop_trick() -> None:
    """A typed command leaves the trick alone, and so does an idle state."""
    state = trick_state()
    fx = state.user_command()
    assert not fx.notes
    assert state.htype == "trick"
    assert not HuntState().user_command().notes


def test_walk_started_stops_auto() -> None:
    """A walk or goto start stops an auto hunt, not a trick."""
    state = auto_state()
    fx = state.walk_started()
    assert fx.notes == ["Autohunt: stopped, a walk started", "Autohunt: off"]
    assert state.htype == ""
    trick = trick_state()
    assert not trick.walk_started().notes
    assert trick.htype == "trick"


# the cap


def test_maxsends_default() -> None:
    """The cap starts at 200."""
    assert HuntState().maxsends == MAXSENDS_DEFAULT == 200


def test_maxsends_cap_stops_auto() -> None:
    """The hunt sends maxsends commands and no more, then says so and resets."""
    state = HuntState()
    state.maxsends = 3
    state.auto("goblin")
    assert state.huntnext("a goblin", "north").sends == ["north"]
    assert state.huntnext("a goblin", "north").sends == ["north"]
    fx = state.huntnext("a goblin", "north")
    assert not fx.sends
    assert fx.notes == ["Autohunt: stopped after 3 commands (maxsends)", "Autohunt: off"]
    assert fx.groups == [(GROUP_HUNT, False), (GROUP_DOOR, False)]
    assert state.htype == ""
    assert state.sends == 0


def test_maxsends_cap_stops_trick() -> None:
    """The trick stops at the cap without a not-found message."""
    state = HuntState()
    state.maxsends = 2
    state.trick("goblin")
    assert state.huntnext("a goblin", "north").sends == ["hunt 2.goblin"]
    fx = state.huntnext("a goblin", "north")
    assert not fx.sends
    assert fx.notes == ["Autohunt: stopped after 2 commands (maxsends)", "Autohunt: off"]
    assert state.htype == ""


def test_maxsends_counts_open_where_and_hunt() -> None:
    """Directions, open, hunt and where all count; a new hunt starts the count again."""
    state = HuntState()
    state.maxsends = 3
    state.auto("goblin")
    state.opendoor("doorclose")
    state.opendoor("dooropen")
    assert state.sends == 3
    assert state.opendoor("dooropen").notes[0].startswith("Autohunt: stopped after 3")
    assert state.auto("goblin").sends == ["hunt goblin"]
    trick = HuntState()
    trick.maxsends = 1
    trick.trick("goblin")
    fx = trick.huntdone("cpmob")
    assert fx.notes == [
        "Found at 1.goblin",
        "Autohunt: stopped after 1 commands (maxsends)",
        "Autohunt: off",
    ]
    assert not fx.sends


def test_maxsends_resets_with_huntreset() -> None:
    """A stop zeroes the count."""
    state = auto_state()
    assert state.sends == 1
    state.stop()
    assert state.sends == 0


# values the MUD or a command could carry that must never be sent


def guarded_state(mob: str = "goblin") -> HuntState:
    """An auto hunt of a mob, with the prefix and separator the plugin would give."""
    state = HuntState()
    state.prefix = "~~"
    state.separator = "^"
    state.auto(mob)
    return state


@pytest.mark.parametrize("name", sorted(EXIT_NAMES))
def test_clean_direction_accepts_exit_names(name: str) -> None:
    """Every exit name and abbreviation is a direction, in any case, trimmed."""
    assert clean_direction(f" {name.upper()}\t") == name.upper()
    assert clean_direction(name) == name


@pytest.mark.parametrize(
    "text", ["", "ne", "northeast", "sideways", "north;quit", "#bp.x", "n\no", "n o", None, 3]
)
def test_clean_direction_rejects_everything_else(text: object) -> None:
    """Anything that is not an exit name is not a direction."""
    assert clean_direction(text) is None


def test_exit_names_are_the_six_exits_and_their_letters() -> None:
    """The set is the mapper's six exit names and their first letters, nothing more."""
    assert {"north", "south", "east", "west", "up", "down"} <= EXIT_NAMES
    assert len(EXIT_NAMES) == 12


@pytest.mark.parametrize(
    ("command", "unsafe"),
    [
        ("hunt goblin", False),
        ("open north", False),
        ("hunt a^b", True),
        ("~~x", True),
        ("  ~~x", True),
        ("hunt a\nb", True),
        ("hunt a\rb", True),
        ("hunt a\x00b", True),
    ],
)
def test_unsafe_send_reads_the_given_prefix_and_separator(command: str, unsafe: bool) -> None:
    """The check uses the prefix and separator it is given, not fixed ones."""
    assert unsafe_send(command, "~~", "^") is unsafe


def test_unsafe_send_with_no_prefix_or_separator() -> None:
    """An empty prefix or separator refuses nothing by itself."""
    assert not unsafe_send("hunt a^b", "", "")


@pytest.mark.parametrize("direction", ["north;quit", "#bp.x.y", "sideways", "north\x07", "ne"])
def test_huntnext_refuses_a_bad_direction_and_changes_nothing(direction: str) -> None:
    """A bad direction: nothing sent, lastdir, seenhunt and the count stay, one short note."""
    state = guarded_state()
    state.lastdir = "south"
    state.seenhunt = False
    fx = state.huntnext("a goblin scout", direction)
    assert not fx.sends
    assert fx.notes == ["Autohunt: ignored an unknown direction"]
    assert len(fx.warnings) == 1
    assert fx.warnings == ["huntnext: ignored a direction that is not an exit name"]
    assert (state.lastdir, state.seenhunt, state.sends) == ("south", False, 1)


def test_huntnext_bad_direction_of_another_mob_is_not_looked_at() -> None:
    """A line about another mob is not for this hunt, so it is neither sent nor noted."""
    state = guarded_state()
    fx = state.huntnext("a rat", "sideways")
    assert not fx.sends
    assert not fx.notes
    assert state.seenhunt is True


def test_huntnext_trick_does_not_use_the_direction() -> None:
    """The trick asks for the next mob and never sends the direction."""
    state = HuntState()
    state.trick("goblin")
    fx = state.huntnext("a goblin scout", "sideways")
    assert fx.sends == ["hunt 2.goblin"]


def test_refused_send_does_not_count_and_sends_nothing() -> None:
    """A command with the separator is refused before the cap counts it."""
    state = guarded_state()
    state.sends = 4
    fx = Effects()
    state._send(fx, "hunt a^b")
    state._send(fx, "~~hunt")
    assert not fx.sends
    assert state.sends == 4
    assert len(fx.warnings) == 2


def test_auto_refuses_a_mob_with_the_separator() -> None:
    """A mob name that would split into two commands starts no hunt."""
    state = HuntState()
    state.separator = "^"
    fx = state.auto("gob^quit")
    assert not fx.sends
    assert not fx.groups
    assert state.htype == ""
    assert state.mob == ""


def test_trick_refuses_a_mob_with_a_control_character() -> None:
    """A trick mob with a control character starts no hunt."""
    state = HuntState()
    fx = state.trick("gob\x07")
    assert not fx.sends
    assert state.htype == ""


def test_opendoor_lastdir_not_an_exit_is_not_sent() -> None:
    """A last direction that is not an exit name sends neither open nor a move."""
    state = guarded_state()
    state.lastdir = "north;quit"
    for name in ("nopass", "doorclose", "dooropen"):
        fx = state.opendoor(name)
        assert not fx.sends
        assert fx.warnings
    assert state.opening is False
    assert state.sends == 1


def test_bare_auto_during_a_trick_changes_nothing() -> None:
    """A bare auto during a hunt trick is not a restart as an auto hunt (B)."""
    state = trick_state("goblin")
    state.mobinterrupted = "orc"
    before = state.sends
    fx = state.auto(None)
    assert fx == Effects()
    assert (state.htype, state.mob, state.mobinterrupted, state.sends) == (
        "trick",
        "goblin",
        "orc",
        before,
    )


def test_auto_mob_during_a_trick_changes_only_the_mob() -> None:
    """auto <mob> during a hunt trick keeps the original's mob change: still a trick (B)."""
    state = trick_state("goblin")
    fx = state.auto("orc")
    assert fx == Effects()
    assert (state.htype, state.mob) == ("trick", "orc")


def test_where_room_with_a_control_character_is_not_found() -> None:
    """A where line with a control character in the room name asks for no mapper find."""
    state = trick_state("goblin")
    state.hmob = "goblin"
    fx = state.where("a goblin scout".ljust(29) + " The Quiet\x07Glade")
    assert fx.find_room is None
    assert fx.warnings
