"""B04G (V2-D68; moved here from B04E): the fee files and the statistics, cost and trial-store code are level 3.

Until the acceptance test passes; then the founder revisits the list. Paths beside the
four new rules stay level 2.
"""

from __future__ import annotations

from pathlib import Path

import chain
import pytest
from chain import Facts, Pull, merge_blocker
from levels import level_of


def pull(*paths, **over):
    return {"kind": "pull", "paths": paths, "base": "v2-build", **over}


NEW_PATHS = [
    "v2/config/venues/x.yaml",
    "v2/src/chronos2/stats/x.py",
    "v2/src/chronos2/costs/x.py",
    "v2/src/chronos2/mnemosyne/x.py",
]


@pytest.mark.parametrize("path", NEW_PATHS + [
    "v2/config/venues/bitstamp/fees.yaml",
    "v2/src/chronos2/costs/model.py",                # moved here from test_levels.py
    "v2/src/chronos2/mnemosyne/lineage.py",          # moved here from test_levels.py
])
def test_a_pull_request_on_each_new_path_is_level_3_with_reason_3c(path):
    got = level_of(pull(path))
    assert got.n == 3 and got.hard and got.reasons[0].startswith(f"3c: {path}"), got


@pytest.mark.parametrize("path", [
    "v2/src/chronos2/oceanus/loaders/x.py",
    "v2/src/chronos2/research/x.py",
    "v2/src/chronos2/moirai/x.py",
    "docs/v2/COMPONENTS.md",
    "v2/src/chronos2/statistics.py",                 # "stats/**" is a folder, not a prefix
    "v2/config/venues.yaml",
])
def test_paths_beside_them_stay_level_2(path):
    assert level_of(pull(path)).n == 2, level_of(pull(path))


def test_a_halt_whose_option_touches_statistics_is_level_3():
    """test_levels.py kept its point (an option's paths decide) with a loader at 2."""
    assert level_of({"kind": "halt", "paths": ("v2/src/chronos2/stats/x.py",)}).n == 3


def test_a_p3_finding_on_a_fee_file_is_level_3():
    item = {"kind": "finding", "severity": "P3", "paths": ("v2/config/venues/x.yaml",)}
    assert level_of(item).n == 3


# --- the loop still merges ordinary product code (spec amended 29 Dec, #234) ----------


CODEOWNERS = (Path(__file__).resolve().parents[4] / ".github/CODEOWNERS").read_text()


def _ready_pull(path: str) -> Pull:
    """A green, reviewed pull request touching ``path``, as in test_chain_merge.py."""
    return Pull(
        number=7, build="B15", head="a" * 40, state="needs_review", ticks=1,
        ticks_allowed=3, checks=dict.fromkeys(chain.REQUIRED_CHECKS, "pass"),
        codex="completed", blocking=0, asked_since_head=True, notices=frozenset(),
        size="M", codex_comments=0, files=(path,),
    )


def _facts(*pulls: Pull) -> Facts:
    return Facts(halt_open=False, agent_build_active=False, pulls=pulls,
                 auto_merge=True, codeowners=CODEOWNERS)


def test_an_ordinary_loader_file_can_still_merge_without_the_founder():
    """``merge_blocker`` (the auto-merge switch) gives no blocker for a pull request
    touching only an oceanus loader; ``stats/core.py`` gets the level 3 blocker."""
    loader = _ready_pull("v2/src/chronos2/oceanus/loaders/x.py")
    assert merge_blocker(loader, _facts(loader)) is None
    stats = _ready_pull("v2/src/chronos2/stats/core.py")
    blocker = merge_blocker(stats, _facts(stats))
    assert blocker is not None and "level 3" in blocker and "3c" in blocker, blocker
