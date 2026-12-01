"""B05C known answers 6-8: the loop reads ``main`` from a clone that holds only
``v2-build``.

A gate is done when its report is on ``main``. A clone made with
``--single-branch --branch v2-build`` has no ``origin/main``, so before B05C
``facts`` read every gate as not done -- after G1's move the loop would answer
``OPEN_GATE_MOVE G1`` for ever (G1 audit, finding 3; sabotage survivor F4).

Real git, in temporary folders: a working repository pushed to a bare
"remote", then cloned the way a cloud session clones. The GitHub API is
replaced by a stub that reports no pull requests, no issues and no checks.
"""

from __future__ import annotations

import os
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import facts as facts_mod
import ladder as ladder_mod
import pytest
from next_action import decide

NOW = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
REPO = "owner/repo"
OWNER = "owner"

LADDER = """\
version: test
build_branch: v2-build
branch_prefix: claude/
claim_hours: 3
max_review_rounds: 2
halt_label: chronos-halt

ladder:
  - {id: B05, title: "the last build before the gate", phase: 0, size: S, model: opus, who: founder, ticks: 2, needs: [], spec: specs/B05.md}
  - {id: G1, gate: true, title: "The loop is proven", phase: 0, needs: [B05]}
  - {id: B06, title: "the first build after the gate", phase: 1, size: M, model: opus, who: loop, ticks: 3, needs: [G1], spec: specs/B06.md}
"""

STATUS_MERGED = (
    '{"build": "B05", "state": "merged", "ticks": 1, "head": null, '
    '"halt_reason": null, "halt_options": []}\n'
)
REPORT = "docs/v2/build/gates/G1-report.md"


def git(cwd: Path, *args: str) -> str:
    env = dict(os.environ)
    env.update(
        GIT_AUTHOR_NAME="Test Session",
        GIT_AUTHOR_EMAIL="test@example.invalid",
        GIT_COMMITTER_NAME="Test Session",
        GIT_COMMITTER_EMAIL="test@example.invalid",
    )
    done = subprocess.run(
        ("git", "-C", str(cwd)) + args,
        capture_output=True,
        text=True,
        check=True,
        env=env,
    )
    return done.stdout.strip()


def write(root: Path, rel: str, body: str) -> None:
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(body)


def stub_api(path, *, repo):
    return {"check_runs": []} if "check-runs" in path else []


def remote(tmp_path: Path, *, report_on_main: bool, with_main: bool = True) -> Path:
    """A bare remote with ``v2-build`` (B05 merged, G1's report written) and,
    unless ``with_main`` is false, ``main`` (with or without G1's report)."""
    work = tmp_path / "work"
    work.mkdir()
    git(work, "init", "-q", "-b", "main" if with_main else "v2-build")
    git(work, "config", "commit.gpgsign", "false")
    write(work, "README.md", "the repository\n")
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", "start")
    if with_main:
        if report_on_main:
            write(work, REPORT, "# G1\n")
            git(work, "add", "-A")
            git(work, "commit", "-q", "-m", "Gate G1: move main")
        git(work, "checkout", "-q", "-b", "v2-build")
    write(work, "docs/v2/build/status/B05.json", STATUS_MERGED)
    write(work, REPORT, "# G1\n")
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", "B05 merged; G1 write-up")
    bare = tmp_path / "remote.git"
    subprocess.run(
        ("git", "clone", "-q", "--bare", str(work), str(bare)),
        check=True,
        capture_output=True,
    )
    return bare


def clone(bare: Path, dest: Path, *, single: bool) -> Path:
    args = ["git", "clone", "-q"]
    if single:
        args += ["--single-branch", "--branch", "v2-build"]
    else:
        args += ["--branch", "v2-build"]
    subprocess.run(args + [str(bare), str(dest)], check=True, capture_output=True)
    return dest


@pytest.fixture
def ladder(tmp_path):
    path = tmp_path / "LADDER.yaml"
    path.write_text(LADDER)
    return ladder_mod.load(path)


def answer(ladder, clone_dir: Path):
    gathered = facts_mod.gather(ladder, clone_dir, REPO, OWNER, api=stub_api)
    return decide(ladder, gathered, NOW)


# ----------------------------------------------------------------------- 6


def test_6_a_single_branch_clone_sees_the_gate_on_main_and_starts_the_next_build(
    tmp_path, ladder
):
    """The audit's survivor F4: this is the read that kept answering
    OPEN_GATE_MOVE for ever."""
    bare = remote(tmp_path, report_on_main=True)
    action = answer(ladder, clone(bare, tmp_path / "cloud", single=True))
    assert action.kind == "START_BUILD", action
    assert action.id == "B06"


def test_6_a_full_clone_gives_the_same_answer(tmp_path, ladder):
    bare = remote(tmp_path, report_on_main=True)
    action = answer(ladder, clone(bare, tmp_path / "full", single=False))
    assert (action.kind, action.id) == ("START_BUILD", "B06")


# ----------------------------------------------------------------------- 7


@pytest.mark.parametrize("single", [True, False], ids=["single-branch", "full"])
def test_7_a_report_not_yet_on_main_still_asks_for_the_move(tmp_path, ladder, single):
    bare = remote(tmp_path, report_on_main=False)
    action = answer(ladder, clone(bare, tmp_path / "c", single=single))
    assert (action.kind, action.id) == ("OPEN_GATE_MOVE", "G1")


# ----------------------------------------------------------------------- 8


def test_8_a_remote_with_no_main_stops_the_loop_with_a_reason_naming_main(
    tmp_path, ladder
):
    """Never an OPEN_GATE_MOVE, and never a gate listed as waiting, because a
    read failed."""
    bare = remote(tmp_path, report_on_main=False, with_main=False)
    cloud = clone(bare, tmp_path / "cloud", single=True)
    with pytest.raises(facts_mod.FactsError) as raised:
        answer(ladder, cloud)
    assert "main" in str(raised.value)
