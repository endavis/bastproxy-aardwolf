"""Tests for the helpers that name and diff the values a plugin publishes."""

from aardwolf._libs.stateu import own_value, own_values, same_value, value_changes


def test_own_value_strips_the_plugins_prefix() -> None:
    assert own_value("plugins.aardwolf.quest", "state") == "aardwolf.quest.state"


def test_own_value_keeps_an_id_without_the_prefix() -> None:
    assert own_value("aardwolf.quest", "state") == "aardwolf.quest.state"


def test_own_values_rekeys_in_order() -> None:
    result = own_values("plugins.aardwolf.x", {"b": 1, "a": "two"})
    assert list(result) == ["aardwolf.x.b", "aardwolf.x.a"]
    assert result["aardwolf.x.a"] == "two"


def test_own_values_does_not_change_its_input() -> None:
    values = {"a": 1}
    own_values("plugins.aardwolf.x", values)
    assert values == {"a": 1}


def test_same_value_tells_true_from_one() -> None:
    assert not same_value(True, 1)
    assert same_value(True, True)
    assert same_value("a", "a")


def test_same_value_compares_lists_by_element() -> None:
    assert same_value([1, "a"], [1, "a"])
    assert not same_value([True], [1])
    assert not same_value([1], [1, 2])


def test_new_names_are_set() -> None:
    assert value_changes({}, {"a.b": 1}) == ({"a.b": 1}, [])


def test_equal_values_are_not_set_again() -> None:
    assert value_changes({"a.b": "x", "a.c": False}, {"a.b": "x", "a.c": False}) == ({}, [])


def test_a_changed_value_is_set() -> None:
    assert value_changes({"a.b": "x"}, {"a.b": "y"}) == ({"a.b": "y"}, [])


def test_true_and_one_differ() -> None:
    assert value_changes({"a.b": 1}, {"a.b": True}) == ({"a.b": True}, [])


def test_list_values_compare_by_element() -> None:
    assert value_changes({"a.b": [1, 2]}, {"a.b": [1, 2]}) == ({}, [])
    assert value_changes({"a.b": [1, 2]}, {"a.b": [1, 3]}) == ({"a.b": [1, 3]}, [])


def test_dropped_names_are_removed_sorted() -> None:
    assert value_changes({"a.z": 1, "a.b": 2, "a.k": 3}, {"a.k": 3}) == ({}, ["a.b", "a.z"])


def test_value_changes_does_not_change_its_input() -> None:
    published = {"a.b": 1}
    wanted = {"a.c": 2}
    value_changes(published, wanted)
    assert published == {"a.b": 1}
    assert wanted == {"a.c": 2}
