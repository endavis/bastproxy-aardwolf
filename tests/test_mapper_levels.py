"""A room exit and a portal with the same level are judged separately (#438), on the real core."""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from mapper_core import PORTAL, CoreWorld, core_world

from aardwolf.mapper.libs import GMCP_LEVEL, GMCP_TIER, portal_marker, portal_requirement

LEVEL = {"level": 100}
# the locked room exit 1 -> 50, and the portal or recall to 60
LOCKED_ROOM = "50"
PORTAL_ROOM = "60"
# behind 60, over another locked room exit: a search meets the portal first
BEHIND_ROOM = "70"
GATE = "enter gate"

kinds = pytest.mark.parametrize("kind", ["*", "**"])
orders = pytest.mark.parametrize("portal_first", [True, False])


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[CoreWorld]:
    """A character of level 95, tier 1, in room 1."""
    with core_world(monkeypatch, tmp_path) as made:
        made.fake.gmcp[GMCP_LEVEL] = 95
        made.fake.gmcp[GMCP_TIER] = 1
        for uid in (LOCKED_ROOM, PORTAL_ROOM, BEHIND_ROOM):
            made.add_room(uid, "aylor")
        yield made


def store(world: CoreWorld, kind: str, portal_first: bool) -> None:
    """Store the locked room exits and the portal or recall, all with the same level."""
    exits = [("1", "e", LOCKED_ROOM), (PORTAL_ROOM, "n", BEHIND_ROOM)]
    exits.insert(0 if portal_first else len(exits), (kind, GATE, PORTAL_ROOM))
    for fromuid, direction, touid in exits:
        world.core._api_exit_add(fromuid, direction, touid, 1, dict(LEVEL))


def reload_map(world: CoreWorld) -> None:
    """Build the core mapper's graph from its database again, as a restart does."""
    world.core.graph = world.core.store.load_graph()


def goto(world: CoreWorld, target: str) -> bool:
    """Type a goto from room 1 and say whether it sent anything to the MUD.

    One that does is the last of a test: the next goto would wait for it to end.
    """
    world.type_line(f"goto {target}")
    world.search()
    return bool(world.mud)


def has_path(world: CoreWorld, target: str) -> bool:
    """Say whether path.get finds a path from room 1."""
    return world.core._api_path_get("1", target) is not None


def command(world: CoreWorld, name: str, **args: object) -> None:
    """Run a command of the Aardwolf mapper."""
    world.fake.args = args
    result = getattr(world.plugin, f"_command_{name}")()
    assert result.success, result.message


@pytest.mark.parametrize("reloaded", [False, True])
@kinds
@orders
def test_goto_judges_each_kind(
    world: CoreWorld, kind: str, portal_first: bool, reloaded: bool
) -> None:
    store(world, kind, portal_first)
    if reloaded:
        reload_map(world)
    assert not goto(world, LOCKED_ROOM)
    assert not goto(world, BEHIND_ROOM)
    assert goto(world, PORTAL_ROOM)


def test_goto_sends_the_portal(world: CoreWorld) -> None:
    store(world, "*", portal_first=False)
    world.type_line(f"goto {PORTAL_ROOM}")
    world.search()
    assert world.mud[0] == GATE


@pytest.mark.parametrize("reloaded", [False, True])
@kinds
@orders
def test_path_judges_each_kind(
    world: CoreWorld, kind: str, portal_first: bool, reloaded: bool
) -> None:
    store(world, kind, portal_first)
    if reloaded:
        reload_map(world)
    assert not has_path(world, LOCKED_ROOM)
    assert not has_path(world, BEHIND_ROOM)
    assert has_path(world, PORTAL_ROOM)


@pytest.mark.parametrize("recall", [False, True])
@orders
def test_levels_set_by_the_commands(world: CoreWorld, recall: bool, portal_first: bool) -> None:
    world.core._api_exit_add("1", "e", LOCKED_ROOM)

    def lock() -> None:
        command(world, "lockexit", room="1", exit=["e"], level=100)

    if not portal_first:
        lock()
    command(world, "portal", command=[GATE], touid=PORTAL_ROOM, recall=recall, level=100)
    if portal_first:
        lock()
    assert not goto(world, LOCKED_ROOM)
    assert has_path(world, PORTAL_ROOM)

    # level 105 is the most a level 95, tier 1 character reaches with a portal
    command(world, "portallevel", ref="#1", level=106)
    assert not goto(world, PORTAL_ROOM)
    command(world, "portallevel", ref="#1", level=105)
    command(world, "lockexit", room="1", exit=["e"], level=105)
    assert not goto(world, LOCKED_ROOM)
    assert goto(world, PORTAL_ROOM)


@kinds
@orders
def test_tier_0_judges_both_alike(world: CoreWorld, kind: str, portal_first: bool) -> None:
    world.fake.gmcp[GMCP_TIER] = 0
    store(world, kind, portal_first)
    assert not goto(world, LOCKED_ROOM)
    assert not goto(world, PORTAL_ROOM)
    world.fake.gmcp[GMCP_LEVEL] = 100
    assert has_path(world, LOCKED_ROOM)
    assert goto(world, PORTAL_ROOM)


@orders
def test_item_portal(world: CoreWorld, portal_first: bool) -> None:
    world.fake.eq.add(PORTAL)
    exits: list[tuple[str, str, str, dict[str, Any]]] = [
        ("1", "e", LOCKED_ROOM, dict(LEVEL)),
        ("*", portal_marker(PORTAL), PORTAL_ROOM, portal_requirement(PORTAL, 100)),
    ]
    for fromuid, direction, touid, requirement in reversed(exits) if portal_first else exits:
        world.core._api_exit_add(fromuid, direction, touid, 1, requirement)
    assert has_path(world, PORTAL_ROOM)
    assert not has_path(world, LOCKED_ROOM)

    world.fake.eq.items[PORTAL]["container"] = "Vault"
    assert not has_path(world, PORTAL_ROOM)
