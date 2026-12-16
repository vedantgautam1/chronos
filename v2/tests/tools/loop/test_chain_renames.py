"""B05I: the merge gate judges both paths of a renamed file (Codex P2 on #112)."""

from __future__ import annotations

import json
from pathlib import Path

import chain
import pytest
from chain import Facts, Pull, merge_blocker

HEAD = "a" * 40
GREEN = dict.fromkeys(chain.REQUIRED_CHECKS, "pass")
CODEOWNERS = (Path(__file__).resolve().parents[4] / ".github/CODEOWNERS").read_text()


def canned(monkeypatch, records, changed_files):
    monkeypatch.setattr(chain, "_items", lambda repo, path: records)
    monkeypatch.setattr(chain, "_gh", lambda *a: json.dumps({"changed_files": changed_files}))


def blocker_for(files):
    p = Pull(number=7, build="B10", head=HEAD, state="needs_review", ticks=1, ticks_allowed=3, checks=GREEN,
             codex="completed", blocking=0, asked_since_head=True, notices=frozenset(), size="M",
             codex_comments=0, files=files)
    return merge_blocker(p, Facts(halt_open=False, agent_build_active=False, pulls=(p,), auto_merge=True,
                                  codeowners=CODEOWNERS))


def rename(src, dst):
    return {"filename": dst, "previous_filename": src, "status": "renamed"}


def test_a_rename_out_of_a_founder_owned_path_returns_both_and_blocks(monkeypatch):
    canned(monkeypatch, [rename("v2/tools/loop/chain.py", "v2/src/chronos2/chain.py")], 1)
    files = chain.changed_files("o/r", 7)
    assert set(files) == {"v2/tools/loop/chain.py", "v2/src/chronos2/chain.py"}
    blocker = blocker_for(files)
    assert blocker is not None and "v2/tools/loop/chain.py" in blocker


def test_a_rename_inside_unowned_paths_is_allowed(monkeypatch):
    canned(monkeypatch, [rename("v2/src/chronos2/a.py", "v2/src/chronos2/b.py")], 1)
    assert blocker_for(chain.changed_files("o/r", 7)) is None


def test_a_rename_into_github_blocks(monkeypatch):
    canned(monkeypatch, [rename("v2/src/chronos2/x.yml", ".github/workflows/x.yml")], 1)
    assert ".github/workflows/x.yml" in blocker_for(chain.changed_files("o/r", 7))


@pytest.mark.parametrize(("count", "complete"), [(2, True), (3, False), (1, False)])
def test_completeness_counts_api_records_not_paths(monkeypatch, count, complete):
    records = [rename("v2/src/chronos2/a.py", "v2/src/chronos2/b.py"), {"filename": "v2/src/chronos2/c.py"}]
    canned(monkeypatch, records, count)
    files = chain.changed_files("o/r", 7)
    if complete:
        assert sorted(files) == ["v2/src/chronos2/a.py", "v2/src/chronos2/b.py", "v2/src/chronos2/c.py"]
    else:
        assert files is None
