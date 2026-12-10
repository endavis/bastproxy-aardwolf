"""Shared helpers for the statdb and eqdb backup timer tests. Not a test module.

They run the arguments a plugin gave ``timer.add`` through the core's own ``Timer``, its
``_schedule_error`` validator and its catch-up rule, at a made-up current time.
"""

import datetime
from collections.abc import Callable
from types import SimpleNamespace
from typing import TYPE_CHECKING, cast

import pytest

if TYPE_CHECKING:
    from bastproxy.plugins.core.timers.plugin._timers import Timer

NOW = datetime.datetime(2030, 1, 15, 15, 30, tzinfo=datetime.UTC)


def _fixed_datetime(now: datetime.datetime) -> type[datetime.datetime]:
    class FixedDatetime(datetime.datetime):
        @classmethod
        def now(cls, tz: datetime.tzinfo | None = None) -> "FixedDatetime":
            return cls.fromtimestamp(now.timestamp(), tz or datetime.UTC)

    return FixedDatetime


class MemoryState(dict[str, int]):
    """An in-memory stand-in for the core's persistent catch-up store."""

    def sync(self) -> None:
        """Do nothing: the store is in memory."""


def add_with_core(
    monkeypatch: pytest.MonkeyPatch,
    recorded: tuple[str, Callable[[], None], float, dict[str, object]],
    *,
    now: datetime.datetime,
    stored: datetime.datetime | None,
) -> "Timer":
    """Add a recorded ``timer.add`` call as the core does, at ``now``.

    ``stored`` is the last fire the core kept for the timer, or None when it has none. Returns
    the core ``Timer``; it is due when its ``next_fire_datetime`` is not after ``now``.
    """
    from bastproxy.plugins.core.timers.plugin import _timers

    name, func, seconds, kwargs = recorded
    assert _timers._schedule_error(seconds, kwargs) is None
    monkeypatch.setattr(
        _timers,
        "datetime",
        SimpleNamespace(
            datetime=_fixed_datetime(now), timedelta=datetime.timedelta, UTC=datetime.UTC
        ),
    )
    timer = _timers.Timer(
        name, func, seconds, "plugins.aardwolf.test", **cast("dict[str, bool]", kwargs)
    )
    state = MemoryState()
    if stored is not None:
        state[f"{timer.owner_id}:{timer.name}"] = int(stored.timestamp())
    if kwargs.get("catchup"):
        owner = SimpleNamespace(catchup_state=state, _catchup_key=_timers.TimersPlugin._catchup_key)
        _timers.TimersPlugin._apply_catchup(cast("_timers.TimersPlugin", owner), timer)
    return timer
