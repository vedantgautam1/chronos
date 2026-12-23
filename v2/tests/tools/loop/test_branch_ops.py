"""B05K Deliver 2-3: the plain step that brings a build branch up to date.

Run against real git: a bare ``origin`` and a clone, as on GitHub's runner.
"""

from __future__ import annotations

import json
import os
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import branch_ops
import pytest
from lock import GitPushRefs, Lock

pytestmark = pytest.mark.usefixtures("bare_repositories_allowed")  # B05V

BUILD = "B99"
BRANCH = "claude/b99"
STATUS = f"docs/v2/build/status/{BUILD}.json"
CHANGELOG = "docs/v2/CHANGELOG.md"
IDENTITY = {
    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t.invalid",
    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t.invalid",
}


def git(repo: Path, *args: str, check: bool = True) -> str:
    run = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                         env={**os.environ, **IDENTITY}, check=False)
    if check and run.returncode != 0:
        raise AssertionError(f"git {' '.join(args)}: {run.stderr}")
    return run.stdout.strip()


def write(repo: Path, path: str, text: str) -> None:
    (repo / path).parent.mkdir(parents=True, exist_ok=True)
    (repo / path).write_text(text)


def commit(repo: Path, message: str) -> None:
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)


@pytest.fixture
def repos(tmp_path):
    """(origin, seed, work): v2-build with a CHANGELOG and a.txt; claude/b99 off it."""
    origin, seed, work = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "work"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "v2-build", str(origin)], check=True)
    subprocess.run(["git", "clone", "-q", str(origin), str(seed)], check=True,
                   capture_output=True)
    git(seed, "checkout", "-q", "-b", "v2-build")
    write(seed, CHANGELOG, "# Changelog\n\n## base\n")
    write(seed, "a.txt", "one\n")
    commit(seed, "base")
    git(seed, "push", "-q", "origin", "v2-build")
    git(seed, "checkout", "-q", "-b", BRANCH)
    write(seed, STATUS, json.dumps({
        "build": BUILD, "state": "building", "ticks": 1, "head": None,
        "halt_reason": None, "halt_options": ["RECORD of an earlier halt"],
    }, indent=2) + "\n")
    commit(seed, "B99: claim\n\nChronos-Role: builder")
    git(seed, "push", "-q", "origin", BRANCH)
    git(seed, "checkout", "-q", "v2-build")
    subprocess.run(["git", "clone", "-q", "-b", "v2-build", str(origin), str(work)],
                   check=True, capture_output=True)
    return origin, seed, work


def on(seed: Path, branch: str, path: str, text: str, message: str) -> None:
    git(seed, "checkout", "-q", branch)
    write(seed, path, text)
    commit(seed, message)
    git(seed, "push", "-q", "origin", branch)


def sync(work: Path, mode: str = "build") -> str:
    return branch_ops.sync(work, BUILD, mode, session="test-sync", push_remote="origin")


def origin_tip(origin: Path) -> str:
    return git(origin, "rev-parse", f"refs/heads/{BRANCH}")


def ticks_on(origin: Path) -> int:
    return json.loads(git(origin, "show", f"{BRANCH}:{STATUS}"))["ticks"]


def test_no_branch_is_new(repos):
    _origin, seed, work = repos
    git(seed, "push", "-q", "origin", "--delete", BRANCH)
    before = git(work, "rev-parse", "HEAD")
    assert sync(work) == "new"
    assert git(work, "rev-parse", "HEAD") == before


def test_up_to_date_is_current(repos):
    origin, _seed, work = repos
    tip = origin_tip(origin)
    assert sync(work) == "current"
    assert git(work, "rev-parse", "HEAD") == tip
    assert git(work, "branch", "--show-current") == BRANCH


def test_behind_and_clean_is_one_local_merge_commit(repos):
    origin, seed, work = repos
    on(seed, "v2-build", "b.txt", "new on v2-build\n", "v2-build moves on")
    tip_before = origin_tip(origin)
    assert sync(work, "fix-checks") == "merged"
    parents = git(work, "log", "-1", "--format=%P").split()
    assert len(parents) == 2
    v2 = git(work, "rev-parse", "origin/v2-build")
    assert parents == [tip_before, v2]
    message = git(work, "log", "-1", "--format=%B")
    assert message.splitlines()[0] == (
        f"Merge v2-build ({v2[:7]}) into {BRANCH} before the fix-checks round")
    assert "Chronos-Role: builder" in message
    assert origin_tip(origin) == tip_before, "the merge commit is not pushed"
    assert (work / "b.txt").read_text() == "new on v2-build\n"
    assert ticks_on(origin) == 1


def test_changelog_only_conflict_keeps_both_v2_build_first(repos):
    _origin, seed, work = repos
    on(seed, "v2-build", CHANGELOG, "# Changelog\n\n## base\n\n## B98 merged\n", "B98")
    on(seed, BRANCH, CHANGELOG, "# Changelog\n\n## base\n\n## B99 work\n", "B99 step")
    assert sync(work) == "merged"
    text = (work / CHANGELOG).read_text()
    assert text == "# Changelog\n\n## base\n\n## B98 merged\n## B99 work\n"
    for mark in ("<<<<<<<", "=======", ">>>>>>>"):
        assert mark not in text
    assert len(git(work, "log", "-1", "--format=%P").split()) == 2


def test_resolve_changelog_orders_each_block():
    text = ("top\n<<<<<<< HEAD\nours 1\n=======\ntheirs 1\n>>>>>>> origin/v2-build\n"
            "middle\n<<<<<<< HEAD\nours 2\n||||||| base\nold\n=======\ntheirs 2\n"
            ">>>>>>> origin/v2-build\nend\n")
    assert branch_ops.resolve_changelog(text) == (
        "top\ntheirs 1\nours 1\nmiddle\ntheirs 2\nours 2\nend\n")
    with pytest.raises(branch_ops.BranchOpsError):
        branch_ops.resolve_changelog("<<<<<<< HEAD\nno end\n")


@pytest.mark.parametrize("with_changelog", [False, True])
def test_another_conflict_halts_pushed_under_the_lock(repos, with_changelog):
    origin, seed, work = repos
    on(seed, "v2-build", "a.txt", "two\n", "a on v2-build")
    on(seed, BRANCH, "a.txt", "three\n", "a on the branch")
    if with_changelog:
        on(seed, "v2-build", CHANGELOG, "# Changelog\n\n## B98\n", "B98")
        on(seed, BRANCH, CHANGELOG, "# Changelog\n\n## B99\n", "B99")
    tip_before = origin_tip(origin)
    assert sync(work) == "halted"
    git(work, "fetch", "-q", "origin", BRANCH)
    tip = origin_tip(origin)
    assert git(origin, "rev-parse", f"{tip}^") == tip_before, "one new commit"
    assert len(git(origin, "log", "-1", "--format=%P", tip).split()) == 1, "no merge commit"
    assert "Chronos-Role: builder" in git(origin, "log", "-1", "--format=%B", tip)
    status = json.loads(git(origin, "show", f"{BRANCH}:{STATUS}"))
    assert status["state"] == "halted"
    assert status["ticks"] == 1
    assert status["halt_reason"] == (
        "This build's branch can't take in the latest v2-build: both changed the same "
        "lines in 1 file(s) besides the changelog. How should it go on?")
    assert status["halt_options"][0] == (
        "I resolve the conflict on the branch myself; the next round brings it up to "
        "date again and the build carries on.")
    assert status["halt_options"][1:] == ["RECORD of an earlier halt"]
    assert "/" not in status["halt_reason"].replace("v2-build", "")
    refs = GitPushRefs(work)
    assert refs.read("refs/heads/lock/b99") is None, "the lock is released afterwards"


def test_a_live_lock_held_elsewhere_stops_everything(repos):
    origin, seed, work = repos
    on(seed, "v2-build", "a.txt", "two\n", "a on v2-build")
    on(seed, BRANCH, "a.txt", "three\n", "a on the branch")
    other = Lock(refs=GitPushRefs(seed), build_id=BUILD, session="someone-else")
    assert other.acquire("build", datetime.now(UTC))
    tip_before = origin_tip(origin)
    with pytest.raises(branch_ops.BranchOpsError, match="the lock is held"):
        sync(work)
    assert origin_tip(origin) == tip_before
    assert ticks_on(origin) == 1


def test_cli_prints_the_state(repos):
    _origin, _seed, work = repos
    script = Path(branch_ops.__file__)
    run = subprocess.run(
        ["python3", "-I", str(script), "sync", "--repo", str(work), "--build", BUILD,
         "--mode", "build", "--session", "cli", "--push-remote", "origin"],
        capture_output=True, text=True, check=False,
    )
    assert run.returncode == 0, run.stderr
    assert run.stdout.strip().splitlines()[-1] == "current"
