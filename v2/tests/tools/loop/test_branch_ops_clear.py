"""B05M: ``branch_ops.py clear`` (an answer clears a halt) and ``halt`` (ticks
ran out), on real git with a bare origin."""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

import branch_ops
import pytest
from lock import GitPushRefs

pytestmark = pytest.mark.usefixtures("bare_repositories_allowed")  # B05V

BUILD = "B99"
BRANCH = "claude/b99"
STATUS = f"docs/v2/build/status/{BUILD}.json"
REASON = "The library disagrees with check 2. Which way should it go?"
OPTIONS = ["Spec change: check 2 compares the factor instead.", "Carry on without it.",
           "RECORD of an earlier halt."]
IDENTITY = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t.invalid",
            "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t.invalid"}


def git(repo: Path, *args: str) -> str:
    run = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                         env={**os.environ, **IDENTITY}, check=False)
    assert run.returncode == 0, f"git {' '.join(args)}: {run.stderr}"
    return run.stdout.strip()


def make(tmp_path: Path, status: dict) -> tuple[Path, Path]:
    origin, work = tmp_path / "origin.git", tmp_path / "work"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "v2-build", str(origin)], check=True)
    subprocess.run(["git", "clone", "-q", str(origin), str(work)], check=True, capture_output=True)
    git(work, "checkout", "-q", "-b", "v2-build")
    (work / "a.txt").write_text("one\n")
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", "base")
    git(work, "push", "-q", "origin", "v2-build")
    git(work, "checkout", "-q", "-b", BRANCH)
    (work / STATUS).parent.mkdir(parents=True)
    (work / STATUS).write_text(json.dumps(status, indent=2) + "\n")
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", "B99: halted\n\nChronos-Role: builder")
    git(work, "push", "-q", "origin", BRANCH)
    git(work, "checkout", "-q", "v2-build")
    return origin, work


def halted(**over) -> dict:
    return {"build": BUILD, "state": "halted", "ticks": 2, "head": None,
            "halt_reason": REASON, "halt_options": list(OPTIONS), **over}


def status_on(origin: Path) -> dict:
    return json.loads(git(origin, "show", f"{BRANCH}:{STATUS}"))


def tip(origin: Path) -> str:
    return git(origin, "rev-parse", f"refs/heads/{BRANCH}")


def lock_free(work: Path) -> bool:
    return GitPushRefs(work).read("refs/heads/lock/b99") is None


def test_clear_records_the_answer_and_resumes(tmp_path):
    origin, work = make(tmp_path, halted())
    before = tip(origin)
    branch_ops.clear(work, BUILD, head=before, letter="b", session="t", push_remote="origin")
    status = status_on(origin)
    assert status["state"] == "building"
    assert status["halt_reason"] is None
    assert status["ticks"] == 2
    record = status["halt_options"][0]
    assert re.fullmatch(
        r"RECORD of the halt and the founder's answer, \d{4}-\d{2}-\d{2} \d{2}:\d{2} UTC: "
        r"option \(b\), Carry on without it\. The halt's reason was: " + re.escape(REASON), record)
    assert status["halt_options"][1:] == OPTIONS
    assert git(origin, "rev-parse", f"{tip(origin)}^") == before
    assert "Chronos-Role: builder" in git(origin, "log", "-1", "--format=%B", tip(origin))
    assert lock_free(work)


def test_clear_after_a_merged_spec_change_names_it(tmp_path):
    origin, work = make(tmp_path, halted())
    branch_ops.clear(work, BUILD, head=tip(origin), letter="a", spec_pr=42, session="t",
                     push_remote="origin")
    record = status_on(origin)["halt_options"][0]
    assert "option (a), Spec change: check 2 compares the factor instead.; spec amended by #42." in record


@pytest.mark.parametrize(
    ("status", "head", "letter", "why"),
    [
        (halted(state="building"), None, "a", "not halted"),
        (halted(), "b" * 40, "a", "moved"),
        (halted(), None, "c", "no option (c)"),
    ],
)
def test_clear_refuses_and_pushes_nothing(tmp_path, status, head, letter, why):
    origin, work = make(tmp_path, status)
    before = tip(origin)
    with pytest.raises(branch_ops.BranchOpsError, match=re.escape(why)):
        branch_ops.clear(work, BUILD, head=head or before, letter=letter, session="t",
                         push_remote="origin")
    assert tip(origin) == before
    assert lock_free(work)


def test_halt_when_ticks_run_out(tmp_path):
    origin, work = make(tmp_path, halted(state="needs_review", halt_reason=None,
                                         halt_options=["RECORD of an earlier halt."]))
    branch_ops.halt_ticks(work, BUILD, head=tip(origin), why="required checks failed: lint",
                          ticks_allowed=2, session="t", push_remote="origin")
    status = status_on(origin)
    assert status["state"] == "halted"
    assert status["ticks"] == 2
    assert status["halt_reason"] == (
        "This build used all 2 of its ticks without finishing (required checks failed: lint). "
        "Should it get more?")
    assert status["halt_options"] == [
        "Spec change: give this build one more tick (extra_ticks: 1 on its ladder row).",
        "Spec change: give this build two more ticks (extra_ticks: 2 on its ladder row).",
        "RECORD of an earlier halt.",
    ]
    assert "Chronos-Role: builder" in git(origin, "log", "-1", "--format=%B", tip(origin))
    assert lock_free(work)


def test_the_command_line_clears_and_halts(tmp_path):
    origin, work = make(tmp_path, halted())
    script = Path(branch_ops.__file__)
    common = ["--repo", str(work), "--build", BUILD, "--session", "cli", "--push-remote", "origin"]
    run = subprocess.run(["python3", "-I", str(script), "clear", *common, "--head", tip(origin),
                          "--letter", "b"], capture_output=True, text=True, check=False)
    assert run.returncode == 0, run.stderr
    assert run.stdout.strip().splitlines()[-1] == "cleared"
    run = subprocess.run(["python3", "-I", str(script), "halt", *common, "--head", tip(origin),
                          "--why", "checks failed", "--ticks-allowed", "2"],
                         capture_output=True, text=True, check=False)
    assert run.returncode == 0, run.stderr
    assert run.stdout.strip().splitlines()[-1] == "halted"
    assert status_on(origin)["state"] == "halted"
