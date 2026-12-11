"""Tests for the pure helpers of the events window plugin."""

import dataclasses
from typing import TYPE_CHECKING, Any

import pytest

from aardwolf.events.libs import (
    DEFAULT_AVAIL_BG_COLOUR,
    DEFAULT_AVAIL_COLOUR,
    HIGHLIGHT_TEXT_COLOUR,
    TAB_CP,
    TAB_GQ,
    TAB_QUEST,
    TAB_STATUS,
    badge_text,
    build_events_view,
    convert_time,
    cp_label,
    cp_status_line,
    gq_label,
    gq_status_line,
    quest_label,
    quest_status_line,
    select_tab,
    status_view,
    tab_body,
    update_order,
)

if TYPE_CHECKING:
    from bastproxy.libs.webview import ViewBuilder

AVAIL = f"{DEFAULT_AVAIL_COLOUR}{DEFAULT_AVAIL_BG_COLOUR}"
NOW = 1_000_000.0
BG = DEFAULT_AVAIL_BG_COLOUR


def to_spans(text: str) -> list[dict[str, Any]]:
    """Convert colour codes with the core colour plugin's own tokenizer."""
    from bastproxy.plugins.core.colors.libs._spans import line_spans
    from bastproxy.plugins.core.colors.libs._tokenizer import tokenize

    return [dataclasses.asdict(span) for span in line_spans(tokenize(text))]


def make_builder() -> "ViewBuilder":
    """A core ViewBuilder with the real colour conversion."""
    from bastproxy.libs.webview import ViewBuilder

    return ViewBuilder(to_spans)


def visible(spans: list[dict[str, Any]]) -> str:
    """The text of spans."""
    return "".join(span["text"] for span in spans)


def sub_view(builder: "ViewBuilder", text: str) -> dict[str, Any]:
    """A small plugin view: one text node."""
    return builder.view(builder.text(text))


def badge_spans(text: str | None) -> list[dict[str, Any]]:
    """The spans a badge text becomes in a view."""
    builder = make_builder()
    view = builder.view(builder.text("x"), badge=text)
    return list(view.get("badge", []))


@pytest.mark.parametrize(
    ("seconds", "text"),
    [(0, "0 s"), (1, "1 s"), (59.4, "59 s"), (30, "30 s")],
)
def test_convert_time_seconds(seconds: float, text: str) -> None:
    """Under 59.5 seconds the time is in seconds."""
    assert convert_time(seconds) == text


@pytest.mark.parametrize(
    ("seconds", "text"), [(59.5, "1 m"), (60, "1 m"), (150, "3 m"), (3569, "59 m")]
)
def test_convert_time_minutes(seconds: float, text: str) -> None:
    """From 59.5 seconds the time is in minutes, rounded half up."""
    assert convert_time(seconds) == text


@pytest.mark.parametrize(("seconds", "text"), [(3570, "1 h"), (7200, "2 h"), (84599, "23 h")])
def test_convert_time_hours(seconds: float, text: str) -> None:
    """From 59.5 minutes the time is in hours."""
    assert convert_time(seconds) == text


@pytest.mark.parametrize(("seconds", "text"), [(84600, "1 d"), (172800, "2 d"), (561599, "6 d")])
def test_convert_time_days(seconds: float, text: str) -> None:
    """From 23.5 hours the time is in days."""
    assert convert_time(seconds) == text


@pytest.mark.parametrize(("seconds", "text"), [(561600, "1 w"), (1209600, "2 w")])
def test_convert_time_weeks(seconds: float, text: str) -> None:
    """From 6.5 days the time is in weeks."""
    assert convert_time(seconds) == text


def test_convert_time_boundaries() -> None:
    """Each unit starts at its boundary: 59.5 seconds, 3570, 84600 and 561600."""
    assert convert_time(59.49).endswith(" s")
    assert convert_time(59.5).endswith(" m")
    assert convert_time(3569.9).endswith(" m")
    assert convert_time(3570).endswith(" h")
    assert convert_time(84599).endswith(" h")
    assert convert_time(84600).endswith(" d")
    assert convert_time(561599).endswith(" d")
    assert convert_time(561600).endswith(" w")


def test_convert_time_negative() -> None:
    """A negative time has a minus sign and the unit of its size."""
    assert convert_time(-30) == "-30 s"
    assert convert_time(-150) == "-3 m"
    assert convert_time(-7200) == "-2 h"


def test_quest_label_available_is_now_in_the_available_colours() -> None:
    """The label says Now, in the available colours; the word Quest has none."""
    spans = quest_label(make_builder(), "available", None, NOW, AVAIL)
    assert isinstance(spans, list)
    assert visible(spans) == "Quest Now "
    assert spans[0]["fg"] is None
    assert spans[-1]["text"] == " Now "
    assert (spans[-1]["fg"], spans[-1]["bg"]) == (0, 1)


def test_quest_label_killed_is_comp() -> None:
    """A killed target is ``Quest: Comp``."""
    assert quest_label(make_builder(), "killed", None, NOW, AVAIL) == "Quest: Comp"


def test_quest_label_waiting_shows_the_time() -> None:
    """While waiting the label has the time to the next quest."""
    builder = make_builder()
    assert quest_label(builder, "waiting", NOW + 600, NOW, AVAIL) == "Quest: 10 m"
    assert quest_label(builder, "waiting", NOW + 3, NOW, AVAIL) == "Quest: 3 s"
    assert quest_label(builder, "waiting", None, NOW, AVAIL) == "Quest"


def test_quest_label_is_plain_for_an_active_or_unknown_quest() -> None:
    """An active quest and no quest are just ``Quest``."""
    assert quest_label(make_builder(), "active", None, NOW, AVAIL) == "Quest"
    assert quest_label(make_builder(), "none", None, NOW, AVAIL) == "Quest"


def test_cp_label_counts_the_mobs() -> None:
    """The CP label has the number of mobs left, none shown when it is not known."""
    assert cp_label(5) == "CP: 5"
    assert cp_label(0) == "CP: 0"
    assert cp_label(None) == "CP"


def test_gq_label_sums_the_mobs() -> None:
    """The GQ label has the kills left, the sum of each mob's count."""
    assert gq_label([{"num": 2}, {"num": 3}]) == "GQ: 5"


def test_gq_label_without_mobs_is_plain() -> None:
    """With no mobs the label is just ``GQ``."""
    assert gq_label([]) == "GQ"


def test_badge_quest_available() -> None:
    """An available quest says ``Quest: Now`` in the available colours."""
    text = badge_text("available", None, NOW, False, AVAIL, BG)
    assert text == f"{AVAIL}Quest: Now"
    spans = badge_spans(text)
    assert visible(spans) == "Quest: Now"
    assert (spans[0]["fg"], spans[0]["bg"]) == (0, 1)


def test_badge_quest_available_during_a_gq_is_black() -> None:
    """With a global quest the available text is black on the highlight."""
    text = badge_text("available", None, NOW, True, AVAIL, BG)
    assert text == f"{HIGHLIGHT_TEXT_COLOUR}{BG}Quest: Now"
    spans = badge_spans(text)
    assert visible(spans) == "Quest: Now"
    assert (spans[0]["fg"], spans[0]["bg"]) == (0, 1)


def test_badge_quest_on() -> None:
    """An active quest says ``Quest: On``, with no highlight."""
    text = badge_text("active", None, NOW, False, AVAIL, BG)
    assert visible(badge_spans(text)) == "Quest: On"
    assert badge_spans(text)[0]["bg"] is None


def test_badge_quest_on_during_a_gq() -> None:
    """With a global quest ``Quest: On`` is highlighted."""
    spans = badge_spans(badge_text("active", None, NOW, True, AVAIL, BG))
    assert visible(spans) == "Quest: On"
    assert spans[0]["bg"] == 1


def test_badge_quest_killed() -> None:
    """A killed target says ``Q: C``."""
    spans = badge_spans(badge_text("killed", None, NOW, False, AVAIL, BG))
    assert visible(spans) == "Q: C"
    assert spans[0]["bg"] is None


def test_badge_quest_killed_during_a_gq() -> None:
    """With a global quest ``Q: C`` is highlighted."""
    spans = badge_spans(badge_text("killed", None, NOW, True, AVAIL, BG))
    assert visible(spans) == "Q: C"
    assert spans[0]["bg"] == 1


def test_badge_waiting() -> None:
    """Waiting says ``Q: `` and the time to the next quest."""
    spans = badge_spans(badge_text("waiting", NOW + 1500, NOW, False, AVAIL, BG))
    assert visible(spans) == "Q: 25 m"
    assert spans[0]["bg"] is None


def test_badge_waiting_during_a_gq() -> None:
    """With a global quest the waiting badge is highlighted."""
    spans = badge_spans(badge_text("waiting", NOW + 1500, NOW, True, AVAIL, BG))
    assert visible(spans) == "Q: 25 m"
    assert spans[0]["bg"] == 1


def test_badge_waiting_without_a_time_shows_a_dash() -> None:
    """An unknown next quest time is a dash."""
    assert badge_text("waiting", None, NOW, False, AVAIL, BG) == "@wQ: -"


def test_badge_highlight_while_gq_present_keeps_the_quest_text() -> None:
    """A global quest highlights the badge and the quest text stays."""
    plain = visible(badge_spans(badge_text("active", None, NOW, False, AVAIL, BG)))
    lit = visible(badge_spans(badge_text("active", None, NOW, True, AVAIL, BG)))
    assert plain == lit == "Quest: On"


def test_badge_highlight_without_quest_text_says_gq() -> None:
    """With no quest text a global quest still highlights, and the badge says ``GQ``."""
    spans = badge_spans(badge_text("none", None, NOW, True, AVAIL, BG))
    assert visible(spans) == "GQ"
    assert spans[0]["bg"] == 1


def test_no_badge_without_a_quest_text_or_a_gq() -> None:
    """No quest text and no global quest means no badge."""
    assert badge_text("none", None, NOW, False, AVAIL, BG) is None


def test_tab_body_puts_header_body_footer_in_order() -> None:
    """A tab is the header lines, the body nodes, then the footer lines."""
    builder = make_builder()
    view = builder.view(
        builder.text("body"), header=["@Ytop"], footer=["@wbottom one", "bottom two"]
    )
    nodes = tab_body(view)
    assert [node["type"] for node in nodes] == ["text", "text", "text"]
    assert len(nodes[0]["lines"]) == 1
    assert visible(nodes[0]["lines"][0]["spans"]) == "top"
    assert visible(nodes[1]["lines"][0]["spans"]) == "body"
    assert [visible(line["spans"]) for line in nodes[2]["lines"]] == ["bottom one", "bottom two"]


def test_tab_body_skips_an_empty_header_and_footer() -> None:
    """A view with no header or footer is just its body."""
    builder = make_builder()
    assert tab_body(sub_view(builder, "x")) == sub_view(builder, "x")["body"]


def test_one_tab_still_has_a_tabs_node() -> None:
    """With one tab there is still a tabs node, so the window's tab bar does not come and go."""
    builder = make_builder()
    tabs = [{"id": TAB_GQ, "label": "GQ", "view": sub_view(builder, "only")}]
    view = build_events_view(builder, tabs, TAB_GQ)
    assert view is not None
    from bastproxy.libs.webview import validate_view

    validate_view(view)
    assert [node["type"] for node in view["body"]] == ["tabs"]
    assert view["body"][0]["selected"] == TAB_GQ
    assert [tab["id"] for tab in view["body"][0]["tabs"]] == [TAB_GQ]


def test_two_tabs_have_a_tabs_node_with_selected() -> None:
    """Two tabs make a tabs node, in order, with the selected id."""
    builder = make_builder()
    tabs: list[dict[str, Any]] = [
        {"id": TAB_QUEST, "label": "Quest", "view": sub_view(builder, "q")},
        {
            "id": TAB_CP,
            "label": builder.spans("CP@x000 3"),
            "view": sub_view(builder, "c"),
        },
    ]
    view = build_events_view(builder, tabs, TAB_CP)
    assert view is not None
    from bastproxy.libs.webview import validate_view

    validate_view(view)
    node = view["body"][0]
    assert node["type"] == "tabs"
    assert node["selected"] == TAB_CP
    assert [tab["id"] for tab in node["tabs"]] == [TAB_QUEST, TAB_CP]
    assert node["tabs"][0]["label"] == "Quest"
    assert visible(node["tabs"][1]["label"]) == "CP 3"


def test_no_tabs_is_no_view() -> None:
    """With no tab there is no view."""
    assert build_events_view(make_builder(), [], None) is None


def test_the_menu_and_both_badges_are_carried() -> None:
    """The menu is kept and the extra badge spans follow the status badge."""
    builder = make_builder()
    menu = [builder.menu_item("Auto noexp", "#bp.aardwolf.noexp.set", ["auto", "true"])]
    extra = builder.view(builder.text("x"), badge="@RNOEXP")["badge"]
    tabs = [{"id": TAB_QUEST, "label": "Quest", "view": sub_view(builder, "q")}]
    view = build_events_view(
        builder, tabs, TAB_QUEST, menu=menu, badge="@wQuest: On", extra_badge=extra
    )
    assert view is not None
    from bastproxy.libs.webview import validate_view

    validate_view(view)
    assert view["menu"] == menu
    assert visible(view["badge"]) == "Quest: On NOEXP"


def test_the_extra_badge_alone_is_the_badge() -> None:
    """With no status badge the extra spans are the whole badge."""
    builder = make_builder()
    extra = builder.view(builder.text("x"), badge="@RNOEXP")["badge"]
    tabs = [{"id": TAB_QUEST, "label": "Quest", "view": sub_view(builder, "q")}]
    view = build_events_view(builder, tabs, TAB_QUEST, extra_badge=extra)
    assert view is not None
    assert visible(view["badge"]) == "NOEXP"


def test_tab_order_quest_first_then_arrival() -> None:
    """Quest is first; the others keep the order they arrived in."""
    assert update_order([], [TAB_CP, TAB_GQ]) == [TAB_CP, TAB_GQ]
    assert update_order([TAB_CP, TAB_GQ], [TAB_QUEST, TAB_CP, TAB_GQ]) == [
        TAB_QUEST,
        TAB_CP,
        TAB_GQ,
    ]
    assert update_order([TAB_GQ, TAB_CP], [TAB_CP, TAB_GQ]) == [TAB_GQ, TAB_CP]
    assert update_order([TAB_QUEST, TAB_GQ], [TAB_QUEST, TAB_CP, TAB_GQ]) == [
        TAB_QUEST,
        TAB_GQ,
        TAB_CP,
    ]


def test_tab_order_drops_a_tab_that_is_gone() -> None:
    """A tab that is gone leaves the order."""
    assert update_order([TAB_QUEST, TAB_CP], [TAB_QUEST]) == [TAB_QUEST]


def test_select_tab_first_build_counts_nothing_as_new() -> None:
    """On the first build (before is None) the selected tab stays, when it can."""
    assert select_tab(TAB_STATUS, None, [TAB_QUEST, TAB_CP]) == TAB_STATUS
    assert select_tab(TAB_CP, None, [TAB_QUEST, TAB_CP]) == TAB_CP


def test_select_tab_a_new_tab_selects_itself() -> None:
    """A tab not in the previous build is selected; with two new, the first of the order."""
    assert select_tab(TAB_STATUS, [], [TAB_QUEST]) == TAB_QUEST
    assert select_tab(TAB_CP, [TAB_CP], [TAB_QUEST, TAB_CP]) == TAB_QUEST
    assert select_tab(TAB_STATUS, [TAB_GQ], [TAB_QUEST, TAB_CP, TAB_GQ]) == TAB_QUEST


def test_select_tab_unchanged_without_a_change() -> None:
    """With no new tab the selected tab stays, Status included."""
    assert select_tab(TAB_STATUS, [TAB_CP], [TAB_CP]) == TAB_STATUS
    assert select_tab(TAB_CP, [TAB_QUEST, TAB_CP], [TAB_QUEST, TAB_CP]) == TAB_CP


def test_select_tab_when_the_selected_tab_is_gone() -> None:
    """A selected tab that went gives the first open activity tab, else Status."""
    assert select_tab(TAB_CP, [TAB_QUEST, TAB_CP], [TAB_QUEST]) == TAB_QUEST
    assert select_tab(TAB_CP, [TAB_CP], []) == TAB_STATUS


AVAILABLE_NOW = f"{AVAIL}available now@w"


@pytest.mark.parametrize(
    ("status", "nextquest", "text"),
    [
        ("available", None, f"Quest: {AVAILABLE_NOW}"),
        ("waiting", NOW + 300, "Quest: next in 5 m"),
        ("waiting", None, "Quest: waiting, time not known"),
        ("active", None, "Quest: on a quest"),
        ("killed", None, "Quest: target killed, hand it in"),
        ("none", None, "Quest: not known"),
    ],
)
def test_quest_status_line(status: str, nextquest: float | None, text: str) -> None:
    """Each quest status has its line."""
    assert quest_status_line(status, nextquest, NOW, AVAIL) == text


@pytest.mark.parametrize(
    ("status", "text"),
    [
        (None, "Campaign: not known"),
        ({"oncp": None, "cantake": None, "shtime": None}, "Campaign: not known"),
        ({"oncp": True, "cantake": False, "shtime": None}, "Campaign: on a campaign"),
        (
            {"oncp": True, "cantake": True, "shtime": None},
            "Campaign: on a campaign, you can take another",
        ),
        (
            {"oncp": False, "cantake": True, "shtime": "3m"},
            "Campaign: you can take one at this level",
        ),
        (
            {"oncp": False, "cantake": False, "shtime": "3m 4s"},
            "Campaign: you can take one in 3m 4s",
        ),
        (
            {"oncp": False, "cantake": None, "shtime": "@Rx"},
            "Campaign: you can take one in @@Rx",
        ),
        (
            {"oncp": False, "cantake": False, "shtime": None},
            "Campaign: you may not take one yet",
        ),
    ],
)
def test_cp_status_line(status: dict[str, Any] | None, text: str) -> None:
    """Each campaign state has its line; MUD text is escaped."""
    assert cp_status_line(status) == text


@pytest.mark.parametrize(
    ("status", "text"),
    [
        (None, "GQ: not known"),
        ({"joined": -1, "started": False, "declared": []}, "GQ: none declared"),
        (
            {"joined": 12, "started": False, "declared": []},
            "GQ: joined GQuest 12, waiting for it to start",
        ),
        ({"joined": 12, "started": True, "declared": []}, "GQ: joined GQuest 12"),
        (
            {
                "joined": -1,
                "started": False,
                "declared": [
                    {"gqnum": 3, "lowlev": "10", "highlev": "60"},
                    {"gqnum": 4, "lowlev": None, "highlev": None},
                ],
            },
            "GQ: declared, can join: GQuest 3, levels 10 to 60; GQuest 4",
        ),
    ],
)
def test_gq_status_line(status: dict[str, Any] | None, text: str) -> None:
    """Each global quest state has its line."""
    assert gq_status_line(status) == text


def test_status_view_separates_the_three_lines() -> None:
    """The Status tab is one text node: quest, cp, gq with one blank line between; it validates."""
    builder = make_builder()
    view = status_view(builder, "Quest: a", "Campaign: b", "GQ: c")
    assert [visible(line["spans"]) for line in view["body"][0]["lines"]] == [
        "Quest: a",
        "",
        "Campaign: b",
        "",
        "GQ: c",
    ]
    tabs = [{"id": TAB_STATUS, "label": "Status", "view": view}]
    from bastproxy.libs.webview import validate_view

    built = build_events_view(builder, tabs, TAB_STATUS)
    assert built is not None
    validate_view(built)


def test_badge_highlight_follows_the_background_given() -> None:
    """The highlight is black on the background it is given, not a fixed colour."""
    assert badge_text("active", None, NOW, True, AVAIL, "@z004") == "@x000@z004Quest: On"
    spans = badge_spans(badge_text("none", None, NOW, True, AVAIL, "@z004"))
    assert (spans[0]["fg"], spans[0]["bg"]) == (0, 4)


@pytest.mark.parametrize("gq_present", [False, True])
@pytest.mark.parametrize("status", ["available", "active", "killed", "waiting", "none"])
def test_badge_never_says_event(status: str, gq_present: bool) -> None:
    """No badge state contains ``Event`` or ``Events``."""
    text = badge_text(status, NOW + 1500, NOW, gq_present, AVAIL, BG)
    if text is not None:
        assert "Event" not in visible(badge_spans(text))
    assert "Event" not in (badge_text(status, None, NOW, gq_present, AVAIL, BG) or "")
