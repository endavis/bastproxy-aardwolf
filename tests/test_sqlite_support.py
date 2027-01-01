"""The test databases skip the disk syncs, which are slow on Windows (#485)."""

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

import eqdb_support
import pytest
import statdb_support
from mapper_core import core_world

if TYPE_CHECKING:
    from bastproxy.plugins.core.sqldb.libs._sqlite import Sqldb


@pytest.fixture(autouse=True)
def home(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Importing bastproxy needs an existing BASTPROXY_HOME."""
    home_dir = tmp_path / "home"
    home_dir.mkdir()
    monkeypatch.setenv("BASTPROXY_HOME", str(home_dir))


@pytest.mark.parametrize("make_db", [statdb_support.make_db, eqdb_support.make_db])
@pytest.mark.parametrize("journal_mode", [None, "wal"])
def test_a_database_makes_no_syncs(
    tmp_path: Path, make_db: "Callable[..., Sqldb]", journal_mode: str | None
) -> None:
    """Also after it was closed and opened again; the journal mode asked for stays."""
    database = make_db(tmp_path / "db", journal_mode=journal_mode)
    try:
        for _ in range(2):
            assert database.select("PRAGMA synchronous") == [{"synchronous": 0}]
            mode = database.select("PRAGMA journal_mode")
            assert mode == [{"journal_mode": journal_mode or "delete"}]
            database.close()
    finally:
        database.close()


def test_the_map_makes_no_syncs(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The map of the mapper tests too."""
    with core_world(monkeypatch, tmp_path) as world:
        assert world.database.select("PRAGMA synchronous") == [{"synchronous": 0}]
