"""Pure helpers for publishing named values through core's ``state.value`` APIs.

A plugin publishes a value under a name that starts with its plugin id without the leading
``plugins.``. A plugin's ``libs`` keep only the part after that prefix; the plugin builds the
full name from ``self.plugin_id``. The ``set`` and ``remove`` calls stay in the plugin, because
core identifies the caller by the plugin that makes them. This module imports nothing from
bastproxy.
"""

from collections.abc import Mapping
from typing import Any


def own_value(plugin_id: str, suffix: str) -> str:
    """Return the full name of a value a plugin publishes, for example ``aardwolf.quest.state``."""
    return f"{plugin_id.removeprefix('plugins.')}.{suffix}"


def own_values(plugin_id: str, values: Mapping[str, Any]) -> dict[str, Any]:
    """Return ``values`` re-keyed from suffixes to full names, in the same order."""
    return {own_value(plugin_id, suffix): value for suffix, value in values.items()}


def same_value(left: object, right: object) -> bool:
    """Whether two values are equal and of the same type, element by element for lists.

    This is the comparison core makes, so ``True`` and ``1`` differ.
    """
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(
            same_value(a, b) for a, b in zip(left, right, strict=True)
        )
    return type(left) is type(right) and bool(left == right)


def value_changes(
    published: Mapping[str, Any], wanted: Mapping[str, Any]
) -> tuple[dict[str, Any], list[str]]:
    """Return what to set and what to remove to turn ``published`` into ``wanted``.

    The first item holds each name that is new or whose value differs (type-aware), the second
    each published name that ``wanted`` no longer has, sorted. The arguments are not changed.
    """
    to_set = {
        name: value
        for name, value in wanted.items()
        if name not in published or not same_value(published[name], value)
    }
    to_remove = sorted(name for name in published if name not in wanted)
    return to_set, to_remove
