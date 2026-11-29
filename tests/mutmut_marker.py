"""Marker for tests that mutmut's rewritten copy of ``src/`` breaks (#219).

mutmut runs the selected tests against ``mutants/``, a copy of ``src/`` in which
every function is wrapped in a trampoline. A test that reads the call stack or
the package source sees those wrappers, so it fails in mutmut's stats run before
any mutant is checked. mutmut sets ``MUTANT_UNDER_TEST`` in its own process
(``"stats"``, ``"fail"``, then a mutant name or ``""``) and the variable is
absent in a normal pytest run.
"""

from __future__ import annotations

import os

import pytest

skip_under_mutmut = pytest.mark.skipif(
    "MUTANT_UNDER_TEST" in os.environ,
    reason="reads the call stack or package source, which mutmut's trampolines change",
)
