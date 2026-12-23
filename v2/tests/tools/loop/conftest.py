"""Path setup for the loop tests (B03 step 1).

Fixtures and helpers only. No ``pytest_*`` hooks, no ``autouse``, nothing that
changes which tests run or how they are collected -- the ``plumbing`` guard
forbids exactly that.

One import-affecting line lives here, disclosed in the build report and copied
from the precedent B02 set in ``tests/tools/guards/conftest.py``: the loop code
is at ``v2/tools/loop/``, outside the ``chronos2`` package, and B03's spec does
not list ``v2/pyproject.toml`` in ``touches``, so ``pythonpath`` cannot be set
there. The path is added here instead.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[4]
LOOP_DIR = REPO_ROOT / "v2" / "tools" / "loop"
if str(LOOP_DIR) not in sys.path:
    sys.path.insert(0, str(LOOP_DIR))

FIXTURES = Path(__file__).resolve().parent / "fixtures"


@pytest.fixture
def bare_repositories_allowed(monkeypatch):
    """B05V: let git work inside a bare repository found by its current directory.

    claude-code-action sets ``safe.bareRepository=explicit`` in the runner's global
    git config, and the tests that opt in (``pytestmark``) run git, themselves or
    through the code under test, inside the bare "origin" they make. This appends
    git's own default, ``safe.bareRepository=all``, to ``GIT_CONFIG_COUNT``/``KEY``/
    ``VALUE`` after any entries already there, as B05E's lock tests do. The code
    under test inherits it through ``os.environ``. ``monkeypatch`` undoes it when
    the test ends, so it changes git's config for that test only.
    """
    count = int(os.environ.get("GIT_CONFIG_COUNT") or 0)
    monkeypatch.setenv("GIT_CONFIG_COUNT", str(count + 1))
    monkeypatch.setenv(f"GIT_CONFIG_KEY_{count}", "safe.bareRepository")
    monkeypatch.setenv(f"GIT_CONFIG_VALUE_{count}", "all")
