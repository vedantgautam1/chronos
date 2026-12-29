"""B04E: the git setting the loop's tests need, kept out of their frozen files.

claude-code-action sets ``safe.bareRepository=explicit`` in the runner's global git
config, and the loop's tests run git inside the bare "origin" repositories they make.
B05E and B05V allowed that by editing four frozen files; a gate move has no spec to
allow those edits, so G2's move of ``main`` failed ``frozen_files`` (G2 report,
finding 1). The four files are back as they are on ``main``, and the setting lives
here instead.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

LOOP_TESTS = Path(__file__).resolve().parent / "loop"


def _allow_bare_repositories(monkeypatch) -> None:
    """Append git's own default, ``safe.bareRepository=all``, after any entries
    already in ``GIT_CONFIG_COUNT``/``KEY``/``VALUE``. Subprocesses inherit it through
    ``os.environ``; ``monkeypatch`` undoes it when the test ends."""
    count = int(os.environ.get("GIT_CONFIG_COUNT") or 0)
    monkeypatch.setenv("GIT_CONFIG_COUNT", str(count + 1))
    monkeypatch.setenv(f"GIT_CONFIG_KEY_{count}", "safe.bareRepository")
    monkeypatch.setenv(f"GIT_CONFIG_VALUE_{count}", "all")


@pytest.fixture(autouse=True)
def _loop_tests_may_use_bare_repositories(request, monkeypatch):
    """Every test under ``loop/`` gets the setting; tests elsewhere are untouched."""
    if LOOP_TESTS in Path(str(request.path)).resolve().parents:
        _allow_bare_repositories(monkeypatch)


@pytest.fixture
def bare_repositories_allowed(monkeypatch):
    """B05V's opt-in fixture, by its old name, for the tests that list it."""
    _allow_bare_repositories(monkeypatch)
