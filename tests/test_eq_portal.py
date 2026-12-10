"""Tests for the pure portal helpers of the eq plugin."""

import copy
from typing import Any

from aardwolf.eq.libs import (
    ALIAS_GROUP,
    PORTAL_ITYPE,
    PortalSwap,
    TakenPortal,
    carried_portals,
    choice_lines,
    find_portals,
    is_carried,
    is_our_alias,
    name_words,
)


class Gear:
    """Items and worn slots for a PortalSwap, recording the put and equip calls."""

    def __init__(self) -> None:
        self.items: dict[int, dict[str, Any]] = {}
        self.worn: dict[str, int] = {}
        self.calls: list[tuple[Any, ...]] = []
        self.sent: list[list[str]] = []
        # the slot a plain wear lands in; None means eq has not seen the item move
        self.lands: str | None = None
        self.clears: list[str] = []

    def add(self, serial: int, container: str | None = "Inventory", **fields: object) -> None:
        """Add an item."""
        self.items[serial] = {
            "serial": serial,
            "name": "a portal",
            "itype": PORTAL_ITYPE,
            "level": 10,
            "container": container,
            **fields,
        }

    def item_get(self, serial: int) -> dict[str, Any] | None:
        """Return a copy of an item."""
        return copy.deepcopy(self.items.get(serial))

    def worn_get(self, location: str) -> dict[str, Any] | None:
        """Return the item worn at a location."""
        serial = self.worn.get(location)
        return copy.deepcopy(self.items[serial]) if serial is not None else None

    def put(self, serial: int, container: str) -> None:
        """Record a put."""
        self.calls.append(("put", serial, container))

    def equip(self, *args: int | str) -> None:
        """Record a wear, and move the item when a plain wear lands."""
        self.calls.append(("equip", *args))
        serial = args[0]
        if len(args) == 1 and isinstance(serial, int) and self.lands is not None:
            self.worn[self.lands] = serial
            for slot in self.clears:
                self.worn.pop(slot, None)
            self.items[serial]["container"] = "Worn"

    def swap(self) -> PortalSwap:
        """Return the swap over this gear."""
        return PortalSwap(self.item_get, self.worn_get, self.put, self.equip)

    def raw_swap(self) -> PortalSwap:
        """Return the swap with the raw callables, recording them in ``calls``."""
        return PortalSwap(
            self.item_get,
            self.worn_get,
            self.put,
            self.equip,
            remove=lambda serial: self.calls.append(("remove", serial)),
            wear=lambda serial, loc: self.calls.append(("wear", serial, loc)),
            raw_put=lambda serial, box: self.calls.append(("raw_put", serial, box)),
        )


def test_use_a_portal_from_a_bag_notes_the_slots_wears_and_enters() -> None:
    gear = Gear()
    gear.add(7, "1000")
    gear.add(3, "Worn", itype=7)
    gear.worn["portal"] = 3
    gear.lands = "portal"
    error, taken = gear.swap().use(7, gear.sent.append)
    assert error is None
    assert taken == TakenPortal(
        7, "1000", {"portal": 3, "hold": None, "second": None, "shield": None}
    )
    assert gear.calls == [("equip", 7)]
    assert gear.sent == [["enter"]]


def test_use_a_portal_already_in_a_slot_only_enters() -> None:
    for slot in ("portal", "hold"):
        gear = Gear()
        gear.add(7, "Worn")
        gear.worn[slot] = 7
        error, taken = gear.swap().use(7, gear.sent.append)
        assert (error, taken) == (None, None)
        assert gear.calls == []
        assert gear.sent == [["enter"]]


def test_use_a_worn_portal_only_enters() -> None:
    gear = Gear()
    gear.add(7, "Worn")
    assert gear.swap().use(7, gear.sent.append) == (None, None)
    assert gear.calls == []
    assert gear.sent == [["enter"]]


def test_use_an_unknown_serial_is_an_error() -> None:
    gear = Gear()
    error, taken = gear.swap().use(9, gear.sent.append)
    assert error == "eq does not know item 9"
    assert taken is None
    assert gear.sent == []
    assert gear.calls == []


def test_displaced_slots_portal_slot() -> None:
    gear = Gear()
    gear.add(7, "Worn")
    gear.worn["portal"] = 7
    taken = TakenPortal(7, "1000", {"portal": 3, "hold": None, "second": 4, "shield": None})
    assert gear.swap().displaced_slots(taken) == ["portal"]


def test_displaced_slots_hold_clears_the_second_weapon() -> None:
    gear = Gear()
    gear.add(7, "Worn")
    gear.worn["hold"] = 7
    taken = TakenPortal(7, "1000", {"portal": None, "hold": 3, "second": 4, "shield": None})
    assert gear.swap().displaced_slots(taken) == ["hold", "second"]


def test_displaced_slots_hold_clears_the_shield() -> None:
    gear = Gear()
    gear.add(7, "Worn")
    gear.add(4, "Worn", itype=5)
    gear.worn["hold"] = 7
    gear.worn["second"] = 4
    taken = TakenPortal(7, "1000", {"portal": None, "hold": 3, "second": 4, "shield": 5})
    assert gear.swap().displaced_slots(taken) == ["hold", "shield"]


def test_displaced_slots_unseen_move_returns_the_slots_that_changed() -> None:
    gear = Gear()
    gear.add(7, "Inventory")
    gear.add(3, "Worn", itype=5)
    gear.worn["hold"] = 3
    taken = TakenPortal(7, None, {"portal": None, "hold": 3, "second": 4, "shield": None})
    assert gear.swap().displaced_slots(taken) == ["second"]


def test_restore_puts_the_portal_back_then_wears_the_displaced_item() -> None:
    gear = Gear()
    gear.add(7, "1000")
    gear.add(3, "Worn", itype=7)
    gear.worn["portal"] = 3
    gear.lands = "portal"
    swap = gear.swap()
    _, taken = swap.use(7, gear.sent.append)
    assert taken is not None
    gear.calls.clear()
    assert swap.restore(TakenPortal.from_dict(taken.as_dict())) is True
    assert gear.calls == [("put", 7, "1000"), ("equip", 3, "portal")]


def test_restore_after_a_held_portal_wears_the_held_item_and_the_second_weapon() -> None:
    gear = Gear()
    gear.add(7, "1000")
    gear.add(3, "Worn", itype=5)
    gear.add(4, "Worn", itype=5)
    gear.worn.update({"hold": 3, "second": 4})
    gear.lands = "hold"
    gear.clears = ["second"]
    swap = gear.swap()
    _, taken = swap.use(7, gear.sent.append)
    assert taken is not None
    gear.calls.clear()
    assert swap.restore(taken) is True
    assert gear.calls == [("put", 7, "1000"), ("equip", 3, "hold"), ("equip", 4, "second")]


def test_restore_with_nothing_decided_puts_the_portal_back_and_returns_false() -> None:
    gear = Gear()
    gear.add(7, "1000")
    taken = TakenPortal(7, "1000", {"portal": None, "hold": None, "second": None, "shield": None})
    assert gear.swap().restore(taken) is False
    assert gear.calls == [("put", 7, "1000")]


def test_restore_unseen_swap_removes_puts_and_wears_the_second_weapon() -> None:
    gear = Gear()
    gear.add(7, "1000")
    taken = TakenPortal(7, "1000", {"portal": None, "hold": None, "second": 4, "shield": None})
    assert gear.raw_swap().restore(taken) is False
    assert gear.calls == [("remove", 7), ("raw_put", 7, "1000"), ("wear", 4, "second")]


def test_restore_unseen_swap_wears_held_then_second_then_shield() -> None:
    gear = Gear()
    gear.add(7, "1000")
    taken = TakenPortal(7, "1000", {"portal": 2, "hold": 3, "second": 4, "shield": 5})
    assert gear.raw_swap().restore(taken) is False
    assert gear.calls == [
        ("remove", 7),
        ("raw_put", 7, "1000"),
        ("wear", 3, "hold"),
        ("wear", 4, "second"),
        ("wear", 5, "shield"),
    ]


def test_restore_unseen_swap_with_nothing_displaced_removes_and_puts() -> None:
    gear = Gear()
    gear.add(7, "1000")
    taken = TakenPortal(7, "1000", {"portal": None, "hold": None, "second": None, "shield": None})
    assert gear.raw_swap().restore(taken) is False
    assert gear.calls == [("remove", 7), ("raw_put", 7, "1000")]


def test_restore_unseen_swap_without_a_container_only_removes() -> None:
    gear = Gear()
    gear.add(7, None)
    taken = TakenPortal(7, None, {"portal": None, "hold": 3, "second": None, "shield": None})
    assert gear.raw_swap().restore(taken) is False
    assert gear.calls == [("remove", 7), ("wear", 3, "hold")]


def test_restore_seen_swap_ignores_the_raw_callables() -> None:
    gear = Gear()
    gear.add(7, "1000")
    gear.add(3, "Worn", itype=5)
    gear.worn["hold"] = 3
    gear.lands = "hold"
    swap = gear.raw_swap()
    _, taken = swap.use(7, gear.sent.append)
    assert taken is not None
    gear.calls.clear()
    assert swap.restore(taken) is True
    assert gear.calls == [("put", 7, "1000"), ("equip", 3, "hold")]


def test_the_handle_round_trips_through_a_dict() -> None:
    taken = TakenPortal(7, None, {"portal": 3, "hold": None})
    data = taken.as_dict()
    data["previous"]["portal"] = 99
    assert taken.previous["portal"] == 3
    assert TakenPortal.from_dict(taken.as_dict()) == taken


# finding portals


def stock() -> dict[int, dict[str, Any]]:
    """Portals in the inventory, a bag, the vault and the keyring, and a plain item."""
    gear = Gear()
    gear.add(1, "Inventory", name="a Candlelit Portal")
    gear.add(2, "100", name="a swirling portal to the canyon")
    gear.add(100, "Inventory", name="a bag", itype=11)
    gear.add(3, "Vault", name="a vaulted portal")
    gear.add(4, "Keyring", name="a keyring portal")
    gear.add(5, "Inventory", name="a portal sword", itype=5)
    gear.add(6, "Worn", name="a worn portal")
    return gear.items


def test_find_portals_matches_whole_words_without_case() -> None:
    items = stock()
    assert [i["serial"] for i in find_portals(items, ["CANDLELIT"])] == [1]
    assert [i["serial"] for i in find_portals(items, ["can"])] == []
    assert [i["serial"] for i in find_portals(items, ["canyon"])] == [2]


def test_find_portals_needs_every_keyword() -> None:
    items = stock()
    assert [i["serial"] for i in find_portals(items, ["portal", "swirling"])] == [2]
    assert [i["serial"] for i in find_portals(items, ["swirling", "candlelit"])] == []


def test_find_portals_leaves_out_non_portals_vault_and_keyring() -> None:
    found = [i["serial"] for i in find_portals(stock(), ["portal"])]
    assert found == [1, 2, 6]


def test_find_portals_includes_nested_bags_and_survives_a_loop() -> None:
    items = stock()
    items[100]["container"] = "101"
    items[101] = {"serial": 101, "name": "a bag", "itype": 11, "container": "Inventory"}
    assert [i["serial"] for i in find_portals(items, ["canyon"])] == [2]
    items[101]["container"] = "100"
    assert find_portals(items, ["canyon"]) == []
    assert not is_carried(items, items[2])


def test_find_portals_with_no_keywords_finds_nothing() -> None:
    assert find_portals(stock(), []) == []
    assert find_portals(stock(), [""]) == []


def test_is_carried_an_unknown_bag_is_not_carried() -> None:
    assert not is_carried({}, {"container": "555"})
    assert not is_carried({}, {"container": None})


def test_name_words() -> None:
    assert name_words("A Swirling Portal's-edge, north") == {
        "a",
        "swirling",
        "portal's-edge",
        "north",
    }


def test_choice_lines_name_each_serial() -> None:
    found = find_portals(stock(), ["portal"])
    lines = choice_lines(found, "#bp")
    assert lines[0] == "3 portals match; use one of these serials:"
    assert lines[1].startswith("  #bp.aardwolf.eq.portal 1 ")
    assert "a Candlelit Portal" in lines[1]
    assert len(lines) == 4


# the alias


def test_is_our_alias() -> None:
    ours = {"group": ALIAS_GROUP, "expansion": "#bp.aardwolf.eq.portal"}
    assert is_our_alias(ours)
    assert is_our_alias({**ours, "expansion": "@@.aardwolf.eq.portal"})
    assert not is_our_alias({**ours, "group": ""})
    assert not is_our_alias({**ours, "expansion": "#bp.aardwolf.eq.refresh"})
    assert not is_our_alias({"group": "", "expansion": "recall"})
    assert not is_our_alias(None)


# the carried portals (#318)


def test_carried_portals_lists_worn_inventory_and_carried_bags_by_serial() -> None:
    items = stock()
    assert carried_portals(items) == [
        {"serial": 1, "name": "a Candlelit Portal", "level": 10},
        {"serial": 2, "name": "a swirling portal to the canyon", "level": 10},
        {"serial": 6, "name": "a worn portal", "level": 10},
    ]


def test_carried_portals_leaves_out_other_items_vault_keyring_and_unknown_bags() -> None:
    items = stock()
    items[7] = {"serial": 7, "name": "a lost portal", "itype": 20, "level": 1, "container": "999"}
    items[8] = {"serial": 8, "name": "a vault bag", "itype": 11, "container": "Vault"}
    items[9] = {"serial": 9, "name": "a bagged portal", "itype": 20, "level": 1, "container": "8"}
    assert [p["serial"] for p in carried_portals(items)] == [1, 2, 6]


def test_carried_portals_survives_a_bag_loop() -> None:
    items = stock()
    items[100]["container"] = "101"
    items[101] = {"serial": 101, "name": "a bag", "itype": 11, "container": "100"}
    assert [p["serial"] for p in carried_portals(items)] == [1, 6]


def test_carried_portals_returns_only_three_keys_as_copies() -> None:
    items = stock()
    items[1]["extra"] = "x"
    found = carried_portals(items)
    assert set(found[0]) == {"serial", "name", "level"}
    found[0]["name"] = "changed"
    assert items[1]["name"] == "a Candlelit Portal"
