"""Tests for the pure helpers of the chatwin plugin, one per branch of the original.

The original is ``aard_channels_fiendish.xml`` of the old plugin. The data is made up.
"""

import dataclasses
import functools
from typing import TYPE_CHECKING, Any

import pytest

from aardwolf.chatwin.libs import (
    CAPTURE_ITEM_BUDGET,
    DATE_FORMATS,
    DEFAULT_DATE_FORMAT,
    INIT_CHANNEL_KEYS,
    INIT_NONCHANNEL_KEYS,
    MAX_CAPTURE_CHOICES,
    MAX_LINES,
    MAX_MENU_ITEMS,
    MAX_MENU_LABEL,
    MAX_PROMPT_CHOICES,
    MAX_PROMPT_TEXT,
    NONCHANNEL_LABELS,
    NOT_RSOCIALS,
    Tab,
    add_default_channels,
    add_lines,
    add_new_channel,
    build_capture_menu,
    build_echo_menu,
    build_menu,
    build_tab_menu,
    build_view,
    capture_choices,
    capture_digest,
    capture_tab_choices,
    capture_tab_options,
    captured_channels,
    choices_digest,
    echo_cmd,
    find_command_tab,
    find_tab,
    from_store,
    is_donation,
    is_remote_social,
    log_text,
    name_tab,
    neighbour_index,
    new_tab,
    next_tab_number,
    nonchannel_captured,
    pick_selected,
    prompt_text,
    remove_controls,
    scrollback_from_store,
    scrollback_to_store,
    should_split,
    split_message,
    split_name,
    stamp,
    tab_choices,
    tab_label,
    to_store,
    trim_to_fit,
    view_size,
)

if TYPE_CHECKING:
    from bastproxy.libs.webview import ViewBuilder


def to_spans(text: str) -> list[dict[str, Any]]:
    """Convert colour codes with the core colour plugin's own tokenizer."""
    from bastproxy.plugins.core.colors.libs._spans import line_spans
    from bastproxy.plugins.core.colors.libs._tokenizer import tokenize

    return [dataclasses.asdict(span) for span in line_spans(tokenize(text))]


def tokens(text: str) -> list[tuple[str, str]]:
    """The (raw, visible) pairs of a text, as the colors plugin gives them."""
    from bastproxy.plugins.core.colors.libs._tokenizer import tokenize

    return [(token.raw, token.visible) for token in tokenize(text)]


def strip(text: str) -> str:
    """Remove the colour codes with the core tokenizer."""
    from bastproxy.plugins.core.colors.libs._tokenizer import strip_colorcodes

    return strip_colorcodes(text)


@functools.cache
def builder() -> "ViewBuilder":
    """A core ViewBuilder with the real colour conversion, made on first use."""
    from bastproxy.libs.webview import ViewBuilder

    return ViewBuilder(to_spans)


def cmd(name: str) -> str:
    """The command of a plugin command name."""
    return f"#bp.aardwolf.chatwin.{name}"


def tabs_of(count: int) -> list[Tab]:
    """Tabs with the default captures."""
    tabs = [new_tab(number) for number in range(1, count + 1)]
    add_default_channels(tabs)
    return tabs


# the defaults and the captures


def test_defaults_51_channels_8_nonchannels_all_true() -> None:
    assert len(INIT_CHANNEL_KEYS) == 51
    assert len(INIT_NONCHANNEL_KEYS) == 8
    assert set(NONCHANNEL_LABELS) == set(INIT_NONCHANNEL_KEYS)
    tabs = tabs_of(2)
    for tab in tabs:
        assert tab.channels == dict.fromkeys(INIT_CHANNEL_KEYS, True)
        assert tab.nonchannels == dict.fromkeys(INIT_NONCHANNEL_KEYS, True)


def test_default_channels_keep_an_existing_off_flag() -> None:
    tabs = tabs_of(1)
    tabs[0].channels["say"] = False
    add_default_channels(tabs)
    assert tabs[0].channels["say"] is False


def test_add_new_channel_only_where_missing() -> None:
    tabs = tabs_of(2)
    tabs[0].channels["zork"] = False
    add_new_channel(tabs, "zork")
    assert tabs[0].channels["zork"] is False
    assert tabs[1].channels["zork"] is True


def test_captured_channels_is_what_some_tab_captures() -> None:
    tabs = tabs_of(2)
    for tab in tabs:
        tab.channels["say"] = False
    tabs[1].channels["tell"] = False
    captured = captured_channels(tabs)
    assert "say" not in captured
    assert "tell" in captured


def test_nonchannel_captured_missing_key_is_false() -> None:
    tabs = tabs_of(1)
    assert nonchannel_captured(tabs, "info") is True
    assert nonchannel_captured(tabs, "nothing") is False
    tabs[0].nonchannels["info"] = False
    assert nonchannel_captured(tabs, "info") is False


def test_is_donation_letters_only_and_anchored() -> None:
    assert is_donation("CLAN ANNOUNCEMENT: Zed has donated 5 gold")
    assert not is_donation("CLAN ANNOUNCEMENT: Zed2 has donated 5 gold")
    assert not is_donation("Note: CLAN ANNOUNCEMENT: Zed has donated 5 gold")


# remote socials


@pytest.mark.parametrize(
    "line",
    [
        "*Crash*, the old door smashes open.",
        "*CRACK* of a whip. Giant slabs of unidentified rocks are being hewn from the",
        "*Purchase using 'buy <keywords without spaces>'",
    ],
)
def test_not_rsocials_patterns_reject(line: str) -> None:
    assert any(pattern.match(line) for pattern in NOT_RSOCIALS)
    assert not is_remote_social(to_spans(line), line)


def test_is_remote_social_rejects_a_not_rsocial_even_in_the_right_colour() -> None:
    line = "@c*Crash*, the old door smashes open."
    assert not is_remote_social(to_spans(line), strip(line))


def test_is_remote_social_without_spans() -> None:
    assert not is_remote_social([], "")


# the text of a message


def test_remove_controls() -> None:
    assert remove_controls("a\x00b\x1fc\x7fd\te\r") == "abcde"
    assert remove_controls("café ☃") == "café ☃"


def test_stamp_first_line_only_in_white() -> None:
    assert stamp(["one", "two"], "[T] ") == ["@w[T] one", "two"]


def test_no_stamp_with_empty_format() -> None:
    assert stamp(["one"], "") == ["one"]


def test_split_message_carries_colour_to_next_line() -> None:
    assert split_message("@Rred\nstill@w\nplain", tokens) == ["@Rred", "@Rstill@w", "@wplain"]


def test_split_message_carries_background_and_xterm_codes() -> None:
    lines = split_message("@z100@x200a\nb\n@wc\nd", tokens)
    assert lines == ["@z100@x200a", "@z100@x200b", "@z100@x200@wc", "@wd"]


def test_split_message_single_line_unchanged() -> None:
    assert split_message("a @@ b", tokens) == ["a @@ b"]


def test_split_message_escaped_at_is_not_a_colour() -> None:
    assert split_message("@Ra@@\nb", tokens) == ["@Ra@@", "@Rb"]


def test_log_text_with_colours_and_timestamp() -> None:
    assert log_text(["@Ra", "b"], "[T] ", True, True, strip) == "@w[T] @Ra\nb"


def test_log_stripped_keeps_at_w_prefix() -> None:
    assert log_text(["@Ra", "b"], "[T] ", False, True, strip) == "@w[T] a\nb"


def test_log_without_timestamps() -> None:
    assert log_text(["@Ra"], "[T] ", True, False, strip) == "@Ra"


@pytest.mark.parametrize(
    ("size", "mb", "expected"),
    [(1048576, 1.0, True), (1048575, 1.0, False), (10**9, 0.0, False), (10**9, -1.0, False)],
)
def test_should_split(size: int, mb: float, expected: bool) -> None:
    assert should_split(size, mb) is expected


def test_split_name() -> None:
    assert split_name(1700000000) == "1700000000-ChatLog.txt"
    assert split_name(1700000000, 2) == "1700000000-2-ChatLog.txt"


# tabs


def test_date_formats_in_menu_order() -> None:
    assert [fmt.format for fmt in DATE_FORMATS] == [
        "",
        "[%Y-%m-%d %H:%M:%S] ",
        "[%Y-%m-%d %I:%M:%S %p] ",
        "[%d %b %H:%M:%S] ",
        "[%d %b %I:%M:%S %p] ",
        "[%H:%M:%S] ",
        "[%I:%M:%S %p] ",
    ]
    assert DEFAULT_DATE_FORMAT in {fmt.format for fmt in DATE_FORMATS}


def test_find_tab_prefers_name_case_insensitive_then_number() -> None:
    tabs = tabs_of(3)
    tabs[2].name = "Two"
    assert find_tab(tabs, "two") == 2
    assert find_tab(tabs, "TWO") == 2
    # the name "Two" wins over nothing here; the number 2 is the second tab
    assert find_tab(tabs, "2") == 1
    tabs[0].name = "2"
    assert find_tab(tabs, "2") == 0
    assert find_tab(tabs, 3) == 2


def test_find_tab_unknown_none() -> None:
    tabs = tabs_of(2)
    assert find_tab(tabs, "nope") is None
    assert find_tab(tabs, 3) is None
    assert find_tab(tabs, 0) is None


def test_name_tab_trims_and_empty_clears() -> None:
    tab = new_tab(1)
    name_tab(tab, "  Chats  ")
    assert tab.name == "Chats"
    name_tab(tab, "   ")
    assert tab.name is None


def test_unread_count_in_label() -> None:
    tab = new_tab(1)
    assert tab_label(tab, 1) == "1"
    tab.unread = 3
    assert tab_label(tab, 1) == "1 (3)"
    tab.name = "Clan"
    assert tab_label(tab, 2) == "Clan (3)"


def test_tab_ids_stable_after_removal() -> None:
    tabs = [new_tab(1), new_tab(2), new_tab(3)]
    del tabs[0]
    assert next_tab_number(tabs, 4) == 4
    # a stored counter that is behind the ids in use is moved past them
    assert next_tab_number(tabs, 1) == 4
    assert [tab.id for tab in tabs] == ["t2", "t3"]
    assert next_tab_number([], "bad") == 1


def test_store_round_trip_keeps_captures_not_scrollback() -> None:
    tabs = tabs_of(2)
    tabs[1].name = "Clan"
    tabs[1].channels["say"] = False
    add_lines(tabs[0], ["hello"])
    restored = from_store(to_store(tabs))
    assert [tab.id for tab in restored] == ["t1", "t2"]
    assert restored[1].name == "Clan"
    assert restored[1].channels["say"] is False
    assert restored[0].lines == []
    assert restored[0].unread == 0


def test_from_store_skips_bad_entries() -> None:
    assert from_store("nonsense") == []
    data = [
        "x",
        {"id": 5},
        {"id": "Bad Id"},
        {"id": "t1", "name": 7, "channels": "no", "nonchannels": {"info": 1}},
        {"id": "t1"},
    ]
    tabs = from_store(data)
    assert len(tabs) == 1
    assert tabs[0].name is None
    assert tabs[0].channels == {}
    assert tabs[0].nonchannels == {"info": True}


# the scrollback and the view


def test_add_lines_caps_at_1000_dropping_oldest() -> None:
    tab = new_tab(1)
    for number in range(MAX_LINES + 5):
        add_lines(tab, [f"line {number}"])
    assert len(tab.lines) == MAX_LINES
    assert tab.lines[0] == "line 5"
    assert tab.lines[-1] == f"line {MAX_LINES + 4}"
    assert tab.unread == MAX_LINES + 5


def test_unread_counts_messages_not_lines() -> None:
    tab = new_tab(1)
    add_lines(tab, ["a", "b", "c"])
    assert tab.unread == 1


def test_single_tab_still_has_tabs_node() -> None:
    tabs = [new_tab(1)]
    add_lines(tabs[0], ["@Rhello"])
    view = build_view(builder(), tabs, [])
    node = view["body"][0]
    assert node["type"] == "tabs"
    assert [tab["id"] for tab in node["tabs"]] == ["t1"]
    assert node["tabs"][0]["label"] == "1 (1)"
    assert node["tabs"][0]["body"][0]["lines"][0]["spans"][0]["text"] == "hello"
    assert "selected" not in node


def test_view_asks_client_to_follow_end() -> None:
    tabs = [new_tab(1), new_tab(2)]
    add_lines(tabs[0], ["@Rhello"])
    view = build_view(builder(), tabs, [])
    assert view["follow_end"] is True


def test_follow_end_view_validates_under_core_limits() -> None:
    from bastproxy.libs.webview import validate_view

    tab = new_tab(1)
    add_lines(tab, ["@Rhello"])
    view = build_view(builder(), [tab], [])
    validate_view(view)
    assert view["follow_end"] is True


def test_empty_tab_builds() -> None:
    view = build_view(builder(), [new_tab(1)], [])
    assert view["body"][0]["tabs"][0]["body"][0]["lines"] == []


def test_trim_to_fit_drops_oldest_of_largest_tab() -> None:
    tabs = [new_tab(1), new_tab(2)]
    tabs[0].lines = [f"a{number}" for number in range(10)]
    tabs[1].lines = [f"b{number}" for number in range(100)]

    def build() -> dict[str, Any]:
        if sum(len(tab.lines) for tab in tabs) > 60:
            raise ValueError("too big")
        return {}

    trim_to_fit(tabs, build)
    assert len(tabs[0].lines) == 10
    assert len(tabs[1].lines) <= 50
    assert tabs[1].lines[-1] == "b99"
    assert tabs[1].lines[0] != "b0"


def test_trim_to_fit_gives_up_when_nothing_is_left() -> None:
    tabs = [new_tab(1)]
    tabs[0].lines = ["a", "b"]

    def build() -> dict[str, Any]:
        raise ValueError("always")

    with pytest.raises(ValueError, match="always"):
        trim_to_fit(tabs, build)
    assert tabs[0].lines == []


def test_trim_to_fit_keeps_a_margin_below_the_byte_limit() -> None:
    tabs = [new_tab(1)]
    tabs[0].lines = ["x" * 1000 for _ in range(MAX_LINES)]
    view = trim_to_fit(tabs, lambda: build_view(builder(), tabs, []))
    from aardwolf.chatwin.libs import MAX_VIEW_BYTES, VIEW_MARGIN, view_size

    assert view_size(view) <= MAX_VIEW_BYTES - VIEW_MARGIN
    assert 0 < len(tabs[0].lines) < MAX_LINES


def test_full_view_validates_under_core_limits() -> None:
    tabs = tabs_of(4)
    for tab in tabs:
        for number in range(MAX_LINES):
            add_lines(tab, [f"@R[{number}]@w " + "word " * 40])
    menu = build_menu(builder(), cmd, DEFAULT_DATE_FORMAT, True, True, True, 2.5)
    view = trim_to_fit(tabs, lambda: build_view(builder(), tabs, menu))
    assert len(view["body"][0]["tabs"]) == 4
    assert all(0 < len(tab.lines) < MAX_LINES for tab in tabs)


def flat(menu: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return every menu entry, the submenu entries and their nested items alike."""
    out: list[dict[str, Any]] = []
    for item in menu:
        out.append(item)
        out.extend(item.get("items", []))
    return out


def test_menu_items_checked_states_and_limits() -> None:
    menu = build_menu(builder(), cmd, "[%H:%M:%S] ", True, False, True, 0.0)
    assert len(flat(menu)) <= MAX_MENU_ITEMS
    assert all(len(item["label"]) <= MAX_MENU_LABEL for item in flat(menu))
    stamps = menu[0]["items"]
    assert len(stamps) == 7
    assert [item["checked"] for item in stamps] == [False] * 5 + [True, False]
    assert stamps[5]["command"] == cmd("timestamp")
    assert stamps[5]["args"] == "5"
    log, colours, timestamps, size = menu[1]["items"]
    assert "checked" not in log
    assert (colours["checked"], timestamps["checked"]) == (False, True)
    assert (log["command"], log["args"]) == (cmd("log"), "off")
    assert (colours["command"], colours["args"]) == (cmd("log_colours"), "on")
    assert timestamps["command"] == cmd("log_timestamps")
    assert size == {"label": "Log split size: None"}
    assert [item["command"] for item in menu[2:]] == [
        cmd("tab_add"),
        cmd("tab_read"),
        cmd("show"),
    ]


def test_menu_has_two_submenus_then_three_actions() -> None:
    menu = build_menu(builder(), cmd, DEFAULT_DATE_FORMAT, True, True, True, 2.5)
    assert [item["label"] for item in menu] == [
        "Timestamp",
        "Logging to File",
        "Add new tab",
        "Mark all tabs read",
        "Show settings",
    ]
    assert all(set(item) == {"label", "items"} for item in menu[:2])
    assert [item["label"] for item in menu[1]["items"]] == [
        "Disable",
        "Log with Color Codes",
        "Log with Timestamps",
        "Log split size: 2.5 MB",
    ]


def test_menu_enable_disable_flips_with_the_log_state() -> None:
    off = build_menu(builder(), cmd, "", False, False, False, 0.0)[1]["items"][0]
    on = build_menu(builder(), cmd, "", True, False, False, 0.0)[1]["items"][0]
    assert off == {"label": "Enable", "command": cmd("log"), "args": "on"}
    assert on == {"label": "Disable", "command": cmd("log"), "args": "off"}


def test_menu_shows_the_split_size() -> None:
    menu = build_menu(builder(), cmd, "", False, False, False, 2.5)
    assert menu[1]["items"][3]["label"] == "Log split size: 2.5 MB"
    assert menu[0]["items"][0]["checked"] is True
    assert menu[1]["items"][1]["args"] == "on"


def test_menu_validates_in_a_real_view() -> None:
    menu = build_menu(builder(), cmd, DEFAULT_DATE_FORMAT, False, True, True, 0.0)
    view = build_view(builder(), [new_tab(1)], menu)
    assert len(view["menu"]) == len(menu)
    assert view["menu"][0]["items"] == menu[0]["items"]
    assert view["menu"][1]["items"] == menu[1]["items"]


def test_b13_echo_menu_items_are_commands_of_the_chatecho_plugin() -> None:
    """D13: the echo links come after the pinned menu, and each runs a chatecho command."""
    items = build_echo_menu(builder(), echo_cmd)
    assert [item["label"] for item in items] == ["Chat Echo settings"]
    assert [(item["command"], item.get("args")) for item in items] == [
        ("#bp.aardwolf.chatecho.edit", None),
    ]


def test_b13_both_menus_together_stay_within_the_core_limits() -> None:
    menu = build_menu(builder(), cmd, DEFAULT_DATE_FORMAT, True, True, True, 2.5)
    menu += build_echo_menu(builder(), echo_cmd)
    assert len(flat(menu)) <= MAX_MENU_ITEMS
    assert all(len(item["label"]) <= MAX_MENU_LABEL for item in flat(menu))
    view = build_view(builder(), [new_tab(1)], menu)
    assert [item["label"] for item in view["menu"]][-1] == "Chat Echo settings"


# the tab items of the menu (#412)


def test_prompt_text_flattens_line_breaks_and_cuts() -> None:
    assert prompt_text("a\nb\r\nc") == "a b  c"
    assert prompt_text("x" * 300) == "x" * MAX_PROMPT_TEXT


def test_tab_choices_name_or_number_with_fill() -> None:
    tabs = tabs_of(2)
    name_tab(tabs[1], "Clan\nchat")
    assert tab_choices(tabs) == [("t1", "1"), ("t2", "Clan chat")]
    assert tab_choices(tabs, fill=True) == [("t1", "1", "1"), ("t2", "Clan chat", "Clan chat")]


def test_tab_choices_cut_long_old_names_and_limit_to_64() -> None:
    tabs = tabs_of(70)
    tabs[0].name = "n" * 300
    choices = tab_choices(tabs)
    assert len(choices) == MAX_PROMPT_CHOICES
    assert choices[0][1] == "n" * MAX_PROMPT_TEXT


def test_find_command_tab_id_first_then_name_then_number() -> None:
    tabs = tabs_of(3)
    name_tab(tabs[0], "t3")
    name_tab(tabs[1], "Clan")
    assert find_command_tab(tabs, "t3") == 2  # the id wins over a name equal to another id
    assert find_command_tab(tabs, "clan") == 1
    assert find_command_tab(tabs, "1") == 0
    assert find_command_tab(tabs, "t9") is None


@pytest.mark.parametrize("value", ["t9", None, 3, ["t2"]])
def test_pick_selected_invalid_gives_first(value: object) -> None:
    assert pick_selected(tabs_of(2), value) == "t1"


def test_pick_selected_keeps_a_valid_id() -> None:
    assert pick_selected(tabs_of(2), "t2") == "t2"


@pytest.mark.parametrize(("length", "index", "expected"), [(3, 0, 0), (3, 1, 1), (2, 2, 1)])
def test_neighbour_index(length: int, index: int, expected: int) -> None:
    assert neighbour_index(length, index) == expected


def test_build_tab_menu_prompts() -> None:
    tabs = tabs_of(2)
    name_tab(tabs[0], "Main")
    name_item, remove_item, clear_item = build_tab_menu(builder(), cmd, tabs)
    assert [item["label"] for item in (name_item, remove_item, clear_item)] == [
        "Name This Tab",
        "Remove This Tab",
        "Clear Tab",
    ]
    assert (name_item["command"], name_item["args"]) == (cmd("tab_name"), [])
    pick, name = name_item["prompt"]
    assert pick["choices"] == [
        {"value": "t1", "label": "Main", "fill": "Main"},
        {"value": "t2", "label": "2", "fill": "2"},
    ]
    assert pick["default_selected_tab"] is True
    assert name["default_from"] == "tab"
    assert name["required"] is False
    assert (remove_item["command"], clear_item["command"]) == (cmd("tab_remove"), cmd("tab_clear"))
    for item in (remove_item, clear_item):
        (field,) = item["prompt"]
        assert field["default_selected_tab"] is True
        assert field["choices"] == [{"value": "t1", "label": "Main"}, {"value": "t2", "label": "2"}]


def test_build_tab_menu_remove_is_display_only_with_one_tab() -> None:
    _, remove_item, clear_item = build_tab_menu(builder(), cmd, tabs_of(1))
    assert remove_item == {"label": "Remove This Tab"}
    assert clear_item["command"] == cmd("tab_clear")


def test_menu_with_tab_items_order_and_limits() -> None:
    items = build_tab_menu(builder(), cmd, tabs_of(2))
    menu = build_menu(builder(), cmd, DEFAULT_DATE_FORMAT, True, True, True, 2.5, tab_items=items)
    menu += build_echo_menu(builder(), echo_cmd)
    assert [item["label"] for item in menu] == [
        "Timestamp",
        "Logging to File",
        "Name This Tab",
        "Remove This Tab",
        "Clear Tab",
        "Add new tab",
        "Mark all tabs read",
        "Show settings",
        "Chat Echo settings",
    ]
    assert len(flat(menu)) == 20
    assert len(flat(menu)) <= MAX_MENU_ITEMS
    assert all(len(item["label"]) <= MAX_MENU_LABEL for item in flat(menu))
    add = menu[5]
    assert (add["command"], add["args"]) == (cmd("tab_add"), [])
    assert [(f["name"], f["required"]) for f in add["prompt"]] == [("name", False)]


@pytest.mark.parametrize("count", [1, 3])
def test_full_view_with_tab_items_validates(count: int) -> None:
    tabs = tabs_of(count)
    tabs[0].name = "n" * 300
    items = build_tab_menu(builder(), cmd, tabs)
    menu = build_menu(builder(), cmd, DEFAULT_DATE_FORMAT, True, True, True, 0.0, tab_items=items)
    view = build_view(builder(), tabs, menu, selected=tabs[-1].id)
    assert view["body"][0]["selected"] == tabs[-1].id


def test_full_view_with_64_tabs_validates() -> None:
    tabs = tabs_of(64)
    items = build_tab_menu(builder(), cmd, tabs)
    menu = build_menu(builder(), cmd, DEFAULT_DATE_FORMAT, True, True, True, 0.0, tab_items=items)
    assert build_view(builder(), tabs, menu)["body"][0]["tabs"]


def test_build_view_without_selected_sends_none() -> None:
    assert "selected" not in build_view(builder(), tabs_of(1), [])["body"][0]


# the tab capture dialogs


def capture_items(tabs: list[Tab]) -> list[dict[str, Any]]:
    """The two items of the Tab Capture Settings submenu."""
    (submenu,) = build_capture_menu(builder(), cmd, tabs)
    assert submenu["label"] == "Tab Capture Settings"
    return list(submenu["items"])


def test_capture_choices_channels_sorted_by_key_union_of_tabs() -> None:
    tabs = tabs_of(2)
    tabs[1].channels["zork"] = False
    choices = capture_choices(tabs, False)
    assert [value for value, _ in choices] == sorted([*INIT_CHANNEL_KEYS, "zork"])
    assert all(value == label for value, label in choices)


def test_capture_choices_nonchannels_sorted_by_label_any_case() -> None:
    choices = capture_choices(tabs_of(1), True)
    assert {value for value, _ in choices} == set(INIT_NONCHANNEL_KEYS)
    labels = [label for _, label in choices]
    assert labels == sorted(labels, key=str.casefold)
    assert ("warfare", "WARFARE:") in choices
    assert ("clan_donations", "Clan Donations") in choices


def test_capture_choices_skip_keys_a_prompt_cannot_carry_and_cap() -> None:
    tab = new_tab(1)
    tab.channels.update({"": True, "a\nb": True, "x" * 129: True, "ok": True})
    assert capture_choices([tab], False) == [("ok", "ok")]
    tab.channels = {f"c{number:04d}": True for number in range(MAX_CAPTURE_CHOICES + 40)}
    choices = capture_choices([tab], False)
    assert len(choices) == MAX_CAPTURE_CHOICES
    assert choices[0] == ("c0000", "c0000")


def test_choices_digest_is_12_hex_and_tracks_the_list() -> None:
    digest = choices_digest(["a", "b"])
    assert len(digest) == 12
    assert int(digest, 16) >= 0
    assert digest == choices_digest(["a", "b"])
    assert digest != choices_digest(["a", "b", "c"])
    assert digest != choices_digest(["b", "a"])
    assert choices_digest(["ab"]) != choices_digest(["a", "b"])


def test_capture_tab_choices_fill_is_what_the_tab_captures() -> None:
    tabs = tabs_of(2)
    tabs[0].name = "Main"
    tabs[0].channels["say"] = False
    tabs[1].channels["tell"] = False
    values = [value for value, _ in capture_choices(tabs, False)]
    first, second = capture_tab_choices(tabs, values, False)
    assert first[:2] == ("t1", "Main")
    assert second[:2] == ("t2", "2")
    assert "say" not in first[2]
    assert "say" in second[2]
    assert "tell" in first[2]
    assert "tell" not in second[2]
    assert list(first[2]) == [value for value in values if value != "say"]
    assert list(first[3]) == values


def test_capture_tab_options_are_the_keys_the_tab_has() -> None:
    tabs = tabs_of(2)
    del tabs[1].channels["say"]
    values = [value for value, _ in capture_choices(tabs, False)]
    options = capture_tab_options(tabs, values, False)
    assert set(options) == {"t1", "t2"}
    assert "say" in options["t1"]
    assert "say" not in options["t2"]
    assert options["t1"] == values


def test_capture_digest_tracks_the_list_and_each_tab_keys() -> None:
    tabs = tabs_of(2)
    values = [value for value, _ in capture_choices(tabs, False)]
    base = capture_digest(values, capture_tab_options(tabs, values, False))
    assert len(base) == 12
    del tabs[1].channels["say"]
    assert capture_digest(values, capture_tab_options(tabs, values, False)) != base


def test_capture_menu_shape() -> None:
    tabs = tabs_of(2)
    channels, nonchannels = capture_items(tabs)
    assert channels["label"] == "Edit Channel Captures"
    assert nonchannels["label"] == "Edit Non-channel Captures"
    assert channels["command"] == cmd("tab_set_channels")
    assert nonchannels["command"] == cmd("tab_set_nonchannels")
    for item, nonchannel in ((channels, False), (nonchannels, True)):
        values = [value for value, _ in capture_choices(tabs, nonchannel)]
        options = capture_tab_options(tabs, values, nonchannel)
        assert item["args"] == ["--listed", capture_digest(values, options), "--"]
        tab_field, keys_field = item["prompt"]
        assert tab_field["name"] == "tab"
        assert tab_field["default_selected_tab"] is True
        assert [c["value"] for c in tab_field["choices"]] == ["t1", "t2"]
        assert all(isinstance(c["fill"], list) for c in tab_field["choices"])
        assert keys_field["name"] == "keys"
        assert keys_field["multiple"] is True
        assert keys_field["required"] is False
        assert keys_field["default_from"] == "tab"
        assert [c["value"] for c in keys_field["choices"]] == values
    labels = {c["value"]: c["label"] for c in nonchannels["prompt"][1]["choices"]}
    assert labels["warfare"] == "WARFARE:"


def test_menu_with_capture_items_is_23_items() -> None:
    tabs = tabs_of(2)
    items = [*build_tab_menu(builder(), cmd, tabs), *build_capture_menu(builder(), cmd, tabs)]
    menu = build_menu(builder(), cmd, DEFAULT_DATE_FORMAT, True, True, True, 2.5, tab_items=items)
    menu += build_echo_menu(builder(), echo_cmd)
    assert len(flat(menu)) == 23
    assert len(flat(menu)) <= MAX_MENU_ITEMS
    assert all(len(item["label"]) <= MAX_MENU_LABEL for item in flat(menu))
    assert [item["label"] for item in menu][5] == "Tab Capture Settings"


@pytest.mark.parametrize("count", [1, 3, 64])
def test_full_view_with_capture_items_validates(count: int) -> None:
    tabs = tabs_of(count)
    tabs[0].name = "n" * 300
    tabs[0].channels["-odd"] = True
    items = [*build_tab_menu(builder(), cmd, tabs), *build_capture_menu(builder(), cmd, tabs)]
    menu = build_menu(builder(), cmd, DEFAULT_DATE_FORMAT, True, True, True, 0.0, tab_items=items)
    view = build_view(builder(), tabs, menu, selected=tabs[-1].id)
    assert view_size(view) < CAPTURE_ITEM_BUDGET * 4
    submenu = next(item for item in view["menu"] if item["label"] == "Tab Capture Settings")
    assert all("command" in item for item in submenu["items"])


def test_capture_item_with_nothing_to_list_is_display_only() -> None:
    tab = new_tab(1)
    channels, nonchannels = capture_items([tab])
    assert channels == {"label": "Edit Channel Captures"}
    assert nonchannels == {"label": "Edit Non-channel Captures"}


def test_capture_item_over_the_budget_is_display_only() -> None:
    tabs = tabs_of(64)
    for tab in tabs:
        tab.channels = {f"{'k' * 11}{number:03d}": True for number in range(MAX_CAPTURE_CHOICES)}
    channels, why, nonchannels = capture_items(tabs)
    assert channels == {"label": "Edit Channel Captures: too many tabs or channels"}
    assert why == {"label": f"Type {cmd('tab_set_channels')}"}
    assert nonchannels["command"] == cmd("tab_set_nonchannels")
    assert all(len(item["label"]) <= MAX_MENU_LABEL for item in (channels, why))
    # the whole view still builds and validates with the item left out
    items = [*build_tab_menu(builder(), cmd, tabs), *build_capture_menu(builder(), cmd, tabs)]
    menu = build_menu(builder(), cmd, DEFAULT_DATE_FORMAT, True, True, True, 0.0, tab_items=items)
    assert build_view(builder(), tabs, menu)["body"][0]["tabs"]


def test_capture_item_at_the_probe_size_is_kept_within_budget() -> None:
    tabs = tabs_of(64)
    channels, _ = capture_items(tabs)
    assert channels["command"] == cmd("tab_set_channels")
    assert view_size(channels) <= CAPTURE_ITEM_BUDGET


# the saved scrollback (#410)


def test_scrollback_to_store_keeps_ids_unread_and_the_newest_lines() -> None:
    tabs = tabs_of(2)
    tabs[0].lines = [f"line {n}" for n in range(5)]
    tabs[0].unread = 4
    tabs[1].lines = ["only"]
    assert scrollback_to_store(tabs, 3) == [
        {"id": "t1", "unread": 4, "lines": ["line 2", "line 3", "line 4"]},
        {"id": "t2", "unread": 0, "lines": ["only"]},
    ]


def test_scrollback_to_store_keep_zero_saves_tabs_with_no_lines() -> None:
    tabs = tabs_of(1)
    tabs[0].lines = ["a", "b"]
    tabs[0].unread = 2
    assert scrollback_to_store(tabs, 0) == [{"id": "t1", "unread": 2, "lines": []}]


def test_scrollback_round_trip_keeps_stamped_coloured_lines_byte_for_byte() -> None:
    lines = ["@w[S] @Rhello", "@x015@z001café ☕", "@Rcarried line of a long message"]
    tabs = tabs_of(1)
    tabs[0].lines = list(lines)
    tabs[0].unread = 7
    fresh = tabs_of(1)
    scrollback_from_store(fresh, scrollback_to_store(tabs, 1000))
    assert fresh[0].lines == lines
    assert fresh[0].unread == 7


@pytest.mark.parametrize("data", [None, "x", 3, {"id": "t1", "lines": ["a"]}])
def test_scrollback_from_store_ignores_data_that_is_not_a_list(data: object) -> None:
    tabs = tabs_of(1)
    scrollback_from_store(tabs, data)
    assert tabs[0].lines == []


def test_scrollback_from_store_ignores_bad_entries() -> None:
    tabs = tabs_of(2)
    scrollback_from_store(
        tabs,
        [
            "not a mapping",
            {"lines": ["no id"]},
            {"id": 1, "lines": ["int id"]},
            {"id": "t9", "lines": ["unknown id"]},
            {"id": "t1", "lines": "not a list"},
            {"id": "t2", "lines": ["first", 5, None, "second"]},
            {"id": "t2", "lines": ["repeated id"]},
        ],
    )
    assert tabs[0].lines == []
    assert tabs[1].lines == ["first", "second"]


def test_scrollback_from_store_strips_controls_and_cuts_to_max_lines() -> None:
    tabs = tabs_of(1)
    many = [f"l{n}" for n in range(MAX_LINES + 5)]
    scrollback_from_store(tabs, [{"id": "t1", "lines": ["a\x00b\x1f", *many]}])
    assert len(tabs[0].lines) == MAX_LINES
    assert tabs[0].lines[-1] == f"l{MAX_LINES + 4}"
    scrollback_from_store(tabs, [{"id": "t1", "lines": ["a\x00b\x1f"]}])
    assert tabs[0].lines == ["ab"]


@pytest.mark.parametrize("unread", [True, -1, "3", None, 2.5])
def test_scrollback_from_store_bad_unread_becomes_zero(unread: object) -> None:
    tabs = tabs_of(1)
    tabs[0].unread = 9
    scrollback_from_store(tabs, [{"id": "t1", "unread": unread, "lines": ["a"]}])
    assert tabs[0].unread == 0


def test_scrollback_from_store_missing_unread_is_zero_and_valid_is_kept() -> None:
    tabs = tabs_of(2)
    scrollback_from_store(
        tabs, [{"id": "t1", "lines": ["a"]}, {"id": "t2", "unread": 7, "lines": ["b"]}]
    )
    assert [tab.unread for tab in tabs] == [0, 7]
