"""Use a portal item by name and put the gear back afterward. No bastproxy imports."""

import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from aardwolf._libs.itemu import OBJECTTYPESREV

# the wear slot of a portal item the character has bought, and the one a portal is held in
# otherwise; a plain wear puts the portal in the right one. Both are eq's wear location names.
PORTAL_WEARLOC = "portal"
HELD_WEARLOC = "hold"
# a held portal takes the hand, so wearing it can clear the off-hand slots: a second weapon or a
# shield. They are noted before the wear and worn back after the portal is put away.
SECOND_WEARLOC = "second"
SHIELD_WEARLOC = "shield"
OFFHAND_WEARLOCS = (SECOND_WEARLOC, SHIELD_WEARLOC)
PORTAL_ITYPE = OBJECTTYPESREV["portal"]

# seconds the portal command waits for a new room before it puts the portal back
PORTAL_TIMEOUT = 5.0

# the GMCP room event of core, listened to by name
EVENT_GMCP_ROOM = "ev_libs.net.mud_gmcp_room.info"
# raised once the plugins loaded at startup are all loaded; the plugin loaded events are not
# raised during startup
EVENT_POST_STARTUP = "ev_bastproxy.libs.plugins.loader_post_startup_plugins_loaded"
# the aliases plugin is optional: its APIs are used by name, and only when they exist
EVENT_ALIASES_LOADED = "ev_plugins.client.aliases_loaded"
API_ALIAS_ADD = "plugins.client.aliases:alias.add"
API_ALIAS_GET = "plugins.client.aliases:alias.get"
API_ALIAS_REMOVE = "plugins.client.aliases:alias.remove"
ALIAS_NAME = "port"
ALIAS_GROUP = "aardwolf_eq"
# the end of the command the alias runs; the command prefix comes first
PORTAL_COMMAND_TAIL = ".aardwolf.eq.portal"

# containers whose items the character can reach without a trip to a bank
_CARRIED = ("Worn", "Inventory")
_WORD_REGEX = re.compile(r"[\w'-]+")


@dataclass
class TakenPortal:
    """A portal item taken for a use: where it came from and what the slots it can clear held.

    ``previous`` holds the portal, held, second-weapon and shield slots.
    """

    serial: int
    container: str | None
    previous: dict[str, int | None]

    def as_dict(self) -> dict[str, Any]:
        """Return the handle as plain data, the form the APIs pass around."""
        return {
            "serial": self.serial,
            "container": self.container,
            "previous": dict(self.previous),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "TakenPortal":
        """Build the handle from ``as_dict`` data."""
        container = data.get("container")
        return cls(
            serial=int(data["serial"]),
            container=str(container) if container else None,
            previous=dict(data.get("previous") or {}),
        )


def _serial_of(item: Mapping[str, Any] | None) -> int | None:
    """Return the serial of an item dict, or None."""
    if not item:
        return None
    try:
        return int(item["serial"])
    except (KeyError, TypeError, ValueError):
        return None


class PortalSwap:
    """The steps of using a portal item: wear it, enter, and put the gear back.

    The callables are the eq plugin's own: ``item_get(serial)`` and ``worn_get(location)`` give an
    item dict or None, ``put(serial, container)`` puts an item away and ``equip(serial,
    location=None)`` wears it. ``remove(serial)``, ``raw_put(serial, container)`` and
    ``wear(serial, location)`` are optional and send the raw command with no check of what eq has
    seen; ``restore`` uses them when eq has not yet seen where the portal went. Without
    ``remove`` the unseen case keeps the checked path: the slots whose item changed are worn
    back. Without ``raw_put`` the checked ``put`` is used; without ``wear`` no item is worn.
    """

    def __init__(
        self,
        item_get: Callable[[int], dict[str, Any] | None],
        worn_get: Callable[[str], dict[str, Any] | None],
        put: Callable[..., object],
        equip: Callable[..., object],
        *,
        remove: Callable[[int], object] | None = None,
        wear: Callable[[int, str], object] | None = None,
        raw_put: Callable[[int, str], object] | None = None,
    ) -> None:
        """Keep the callables."""
        self._raw_put = raw_put or put
        self._remove = remove
        self._wear = wear
        self._item_get = item_get
        self._worn_get = worn_get
        self._put = put
        self._equip = equip

    def worn_serial(self, location: str) -> int | None:
        """Return the serial of the item eq lists in a wear location, or None."""
        return _serial_of(self._worn_get(location))

    def use(
        self, serial: int, send: Callable[[list[str]], None]
    ) -> tuple[str | None, TakenPortal | None]:
        """Take a portal item, wear it and send enter; return ``(error, taken)``.

        A plain wear puts the portal in the portal slot when the character has bought it and
        holds it otherwise. A held portal can also clear the second weapon or the shield, so the
        items of the portal, held, second and shield slots are all noted for ``restore`` to wear
        back once the portal is put away and the hand is free. A portal already in the portal or
        held slot, or worn, only gets ``enter`` and ``taken`` is None.
        """
        item = self._item_get(serial)
        if item is None:
            return f"eq does not know item {serial}", None
        previous = {
            loc: self.worn_serial(loc) for loc in (PORTAL_WEARLOC, HELD_WEARLOC, *OFFHAND_WEARLOCS)
        }
        in_hand = serial in (previous[PORTAL_WEARLOC], previous[HELD_WEARLOC])
        if in_hand or item.get("container") == "Worn":
            send(["enter"])
            return None, None
        self._equip(serial)
        container = item.get("container")
        taken = TakenPortal(serial, str(container) if container else None, previous)
        send(["enter"])
        return None, taken

    def displaced_slots(self, taken: TakenPortal) -> list[str]:
        """Return the wear locations whose previous item the portal replaced.

        A portal in the portal slot displaced that slot's item only. A portal held in the hand
        displaced the held item and may have cleared the second weapon or the shield, so the
        held slot comes first, then each off-hand slot that held something and now holds
        another item or nothing. When eq has not yet seen where the portal went, every slot
        whose item changed since it was noted is returned, the portal slot first. The caller
        wears these back only after the portal is put away, so the hand is free.
        """
        if self.worn_serial(PORTAL_WEARLOC) == taken.serial:
            return [PORTAL_WEARLOC]
        if self.worn_serial(HELD_WEARLOC) == taken.serial:
            return [HELD_WEARLOC] + [
                loc
                for loc in OFFHAND_WEARLOCS
                if taken.previous.get(loc) is not None
                and self.worn_serial(loc) != taken.previous[loc]
            ]
        return [loc for loc, was in taken.previous.items() if self.worn_serial(loc) != was]

    def restore(self, taken: TakenPortal) -> bool:
        """Put the taken portal back where it came from and wear what it displaced.

        When eq lists the portal in the portal or held slot, the portal is put away and the
        displaced items are worn back as eq reports them; return True. When eq has not yet seen
        where the portal went, the portal is assumed to be held: raw ``remove`` and ``put`` send
        it back, then the noted held, second and shield items are worn (a wear of an item that
        never left its slot fails harmlessly); return False, as the swap was not seen.
        """
        seen = HELD_WEARLOC if self.worn_serial(HELD_WEARLOC) == taken.serial else None
        if self.worn_serial(PORTAL_WEARLOC) == taken.serial:
            seen = PORTAL_WEARLOC
        if seen is None and self._remove is not None:
            self._restore_unseen(taken)
            return False
        slots = self.displaced_slots(taken)
        if taken.container:
            self._put(taken.serial, taken.container)
        if not slots:
            return False
        for loc in slots:
            was = taken.previous[loc]
            if was:
                self._equip(was, loc)
        return True

    def _restore_unseen(self, taken: TakenPortal) -> None:
        """Send the commands that undo a swap eq has not seen."""
        if self._remove is not None:
            self._remove(taken.serial)
        if taken.container:
            self._raw_put(taken.serial, taken.container)
        if self._wear is None:
            return
        for loc in (HELD_WEARLOC, *OFFHAND_WEARLOCS):
            was = taken.previous.get(loc)
            if was:
                self._wear(was, loc)


def is_carried(items: Mapping[int, Mapping[str, Any]], item: Mapping[str, Any]) -> bool:
    """Return True when the item is worn, in the inventory or in a bag that is.

    The vault and the keyring are not carried. A bag that eq does not know, or a loop of bags,
    is not carried.
    """
    seen: set[int] = set()
    current: Mapping[str, Any] | None = item
    while current is not None:
        container = current.get("container")
        if container in _CARRIED:
            return True
        if not isinstance(container, str) or not container.isdecimal():
            return False
        bag = int(container)
        if bag in seen:
            return False
        seen.add(bag)
        current = items.get(bag)
    return False


def name_words(name: str) -> set[str]:
    """Return the lower-case words of an item name."""
    return set(_WORD_REGEX.findall(name.lower()))


def find_portals(
    items: Mapping[int, Mapping[str, Any]], keywords: Iterable[str]
) -> list[dict[str, Any]]:
    """Return the carried portal items whose name has every keyword as a whole word.

    The match is not case sensitive. The result is sorted by serial.
    """
    wanted = [word.lower() for word in keywords if word]
    if not wanted:
        return []
    found: list[dict[str, Any]] = []
    for serial in sorted(items):
        item = items[serial]
        if item.get("itype") != PORTAL_ITYPE or not is_carried(items, item):
            continue
        if set(wanted) <= name_words(str(item.get("name") or "")):
            found.append(dict(item))
    return found


def carried_portals(items: Mapping[int, Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Return the carried portal items as ``{serial, name, level}``, sorted by serial.

    The vault and the keyring are not carried. The entries are new dicts.
    """
    return [
        {
            "serial": int(items[serial].get("serial", serial)),
            "name": str(items[serial].get("name") or ""),
            "level": int(items[serial].get("level") or 0),
        }
        for serial in sorted(items)
        if items[serial].get("itype") == PORTAL_ITYPE and is_carried(items, items[serial])
    ]


def choice_lines(portals: Sequence[Mapping[str, Any]], prefix: str) -> list[str]:
    """Return the lines that list several matching portals, each with a way to pick it."""
    lines = [f"{len(portals)} portals match; use one of these serials:"]
    lines.extend(
        f"  {prefix}.aardwolf.eq.portal {item.get('serial')}   {item.get('name', '')}"
        f" (level {item.get('level', 0)})"
        for item in portals
    )
    return lines


def is_our_alias(alias: Mapping[str, Any] | None) -> bool:
    """Return True when an alias is the ``port`` alias this plugin added."""
    if not alias:
        return False
    return alias.get("group") == ALIAS_GROUP and str(alias.get("expansion", "")).endswith(
        PORTAL_COMMAND_TAIL
    )
