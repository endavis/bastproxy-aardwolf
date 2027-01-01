"""Open test databases without disk syncs. Not a test module.

The databases are thrown away after each test, so they need not survive a crash, and waiting
for the disk after every write is slow on the Windows CI runners (#485). They stay real files:
reopening, WAL and a second connection work as in production.

``skip_syncs`` imports bastproxy, which raises unless ``BASTPROXY_HOME`` is an existing
directory, so a test sets that with ``monkeypatch.setenv`` before it calls it.
"""

import functools
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import sqlite3

    from bastproxy.plugins.core.sqldb.libs._sqlite import Sqldb


def skip_syncs() -> None:
    """Make every connection ``Sqldb`` opens from now on skip the syncs, also a reopened one."""
    from bastproxy.plugins.core.sqldb.libs._sqlite import Sqldb

    connect = Sqldb._connect
    if getattr(connect, "skips_syncs", False):
        return

    @functools.wraps(connect)
    def connect_without_syncs(self: "Sqldb") -> "sqlite3.Connection":
        # the switch to WAL syncs too, so it comes after the syncs are off
        journal_mode, self.journal_mode = self.journal_mode, None
        try:
            connection = connect(self)
        finally:
            self.journal_mode = journal_mode
        connection.execute("PRAGMA synchronous=OFF")
        if journal_mode is not None:
            self._apply_journal_mode(connection, journal_mode)
        return connection

    setattr(connect_without_syncs, "skips_syncs", True)  # noqa: B010  # mypy knows no such attribute
    setattr(Sqldb, "_connect", connect_without_syncs)  # noqa: B010  # mypy refuses the assignment
