"""B05Z Deliver 5-8: a finished build that conflicts with v2-build.

``Pull.conflict`` is read with ``git merge-tree``. A Codex-built pull request in
``needs_review`` is brought up to date by the runner (no tick, no Codex); a
Claude-built one gets one notice per head. Real git: a bare ``origin`` and clones.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import chain
import codex_runner as cr
import pytest
from chain import Facts, Pull

pytestmark = pytest.mark.usefixtures("bare_repositories_allowed")

BUILD = "B97"
BRANCH = "claude/b97"
STATUS = f"docs/v2/build/status/{BUILD}.json"
CHANGELOG = "docs/v2/CHANGELOG.md"
HEAD = "c" * 40
GREEN = dict.fromkeys(chain.REQUIRED_CHECKS, "pass")
IDENTITY = {
    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t.invalid",
    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t.invalid",
}


def git(repo: Path, *args: str) -> str:
    run = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                         env={**os.environ, **IDENTITY}, check=False)
    assert run.returncode == 0, f"git {' '.join(args)}: {run.stderr}"
    return run.stdout.strip()


def put(repo: Path, branch: str, files: dict[str, str], message: str) -> None:
    git(repo, "checkout", "-q", branch)
    for path, text in files.items():
        (repo / path).parent.mkdir(parents=True, exist_ok=True)
        (repo / path).write_text(text)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)
    git(repo, "push", "-q", "origin", branch)


@pytest.fixture
def repos(tmp_path):
    """(origin, seed, work): v2-build with a CHANGELOG and a.py; claude/b97 in needs_review."""
    origin, seed, work = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "work"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "v2-build", str(origin)], check=True)
    subprocess.run(["git", "clone", "-q", str(origin), str(seed)], check=True, capture_output=True)
    git(seed, "checkout", "-q", "-b", "v2-build")
    (seed / "docs/v2").mkdir(parents=True)
    (seed / CHANGELOG).write_text("# Changelog\n\n## base\n")
    (seed / "a.py").write_text("x = 1\n")
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "base")
    git(seed, "push", "-q", "origin", "v2-build")
    git(seed, "checkout", "-q", "-b", BRANCH)
    status = {"build": BUILD, "state": "needs_review", "ticks": 2, "head": None,
              "halt_reason": None, "halt_options": []}
    put(seed, BRANCH, {STATUS: json.dumps(status, indent=2) + "\n",
                       CHANGELOG: "# Changelog\n\n## 22 Dec — B97 work\n\n## base\n"}, "B97 done")
    subprocess.run(["git", "clone", "-q", "-b", "v2-build", str(origin), str(work)],
                   check=True, capture_output=True)
    return origin, seed, work


def fetch(work: Path) -> None:
    git(work, "fetch", "-q", "--prune", "origin", "+refs/heads/*:refs/remotes/origin/*")


# --- 5. Pull.conflict -------------------------------------------------------


def test_no_conflict_is_none(repos):
    _origin, seed, work = repos
    put(seed, "v2-build", {"b.py": "y = 2\n"}, "v2-build moves on")
    fetch(work)
    assert chain.conflict_with_base(work, BRANCH) == "none"


def test_a_changelog_only_conflict_is_changelog(repos):
    _origin, seed, work = repos
    put(seed, "v2-build", {CHANGELOG: "# Changelog\n\n## 23 Dec — B96 merged\n\n## base\n"}, "B96")
    fetch(work)
    assert chain.conflict_with_base(work, BRANCH) == "changelog"


def test_a_changelog_and_a_code_conflict_is_other(repos):
    _origin, seed, work = repos
    put(seed, BRANCH, {"a.py": "x = 'branch'\n"}, "B97 fix")
    put(seed, "v2-build", {CHANGELOG: "# Changelog\n\n## 23 Dec — B96 merged\n\n## base\n",
                           "a.py": "x = 'base'\n"}, "B96")
    fetch(work)
    assert chain.conflict_with_base(work, BRANCH) == "other"


def test_a_missing_ref_or_no_checkout_is_unknown(repos):
    _origin, _seed, work = repos
    fetch(work)
    assert chain.conflict_with_base(work, "claude/b00") == "unknown"
    assert chain.conflict_with_base(None, BRANCH) == "unknown"


def test_the_default_is_none():
    p = Pull(number=1, build=BUILD, head=HEAD, state="needs_review", ticks=1, ticks_allowed=2, checks=GREEN,
             codex="none", blocking=0, asked_since_head=False, notices=frozenset())
    assert p.conflict == "none"


# --- 6. the runner's sync rule ---------------------------------------------


def pull(builder="codex", **kw):
    return Pull(**{"number": 7, "build": BUILD, "head": HEAD, "state": "needs_review", "ticks": 1,
                   "ticks_allowed": 2, "checks": GREEN, "codex": "none", "blocking": 0,
                   "asked_since_head": False, "notices": frozenset(), "builder": builder, **kw})


@pytest.mark.parametrize("kind", ["changelog", "other"])
def test_a_conflicting_codex_pull_gets_a_sync_round_even_with_no_ticks_left(kind):
    work = cr.work_for((pull(conflict=kind, ticks=2, ticks_allowed=2, checks={}),), {}, frozenset())
    assert (work.kind, work.mode, work.build, work.pr) == ("ROUND", "sync", BUILD, 7)


@pytest.mark.parametrize("kind", ["none", "unknown"])
def test_no_conflict_gives_nothing_new(kind):
    work = cr.work_for((pull(conflict=kind),), {}, frozenset())
    assert work.kind == "NONE"


def test_a_claude_built_conflict_is_not_the_runners():
    assert cr.work_for((pull("claude", conflict="changelog"),), {}, frozenset()).kind == "NONE"


def test_a_conflict_while_building_is_not_a_sync_round():
    work = cr.work_for((pull(state="building", conflict="changelog"),), {}, frozenset())
    assert work.kind == "NONE"


def sync_work() -> cr.Work:
    return cr.Work("ROUND", "conflicts with v2-build", BUILD, "sync", pr=7, head=HEAD, ticks_allowed=2)


@pytest.fixture
def tripwire(tmp_path, monkeypatch):
    """Fake ``sudo``, ``codex`` and ``uv`` first on PATH, each leaving a mark if run.

    Codex and the tester are reached only through ``sudo`` (``codex_argv``, ``run_tester``),
    so no mark means neither ran. Only the environment changes: no module is patched."""
    bin_dir, mark = tmp_path / "tripwire", tmp_path / "tripped"
    bin_dir.mkdir()
    for name in ("sudo", "codex", "uv"):
        tool = bin_dir / name
        tool.write_text(f'#!/bin/sh\necho "{name} $*" >> "{mark}"\nexit 1\n')
        tool.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}")
    return mark


def test_a_changelog_only_sync_round_merges_pushes_and_uses_no_tick(repos, capsys, tripwire):
    origin, seed, work = repos
    put(seed, "v2-build", {CHANGELOG: "# Changelog\n\n## 23 Dec — B96 merged\n\n## base\n"}, "B96")
    before = git(origin, "rev-parse", f"refs/heads/{BRANCH}")
    assert cr.sync_round(work, sync_work(), session="test-sync") is True
    tip = git(origin, "rev-parse", f"refs/heads/{BRANCH}")
    parents = git(origin, "log", "-1", "--format=%P", tip).split()
    assert parents == [before, git(origin, "rev-parse", "refs/heads/v2-build")]
    text = git(origin, "show", f"{tip}:{CHANGELOG}")
    assert text == "# Changelog\n\n## 23 Dec — B96 merged\n## 22 Dec — B97 work\n\n## base"  # git() strips
    status = json.loads(git(origin, "show", f"{tip}:{STATUS}"))
    assert (status["state"], status["ticks"]) == ("needs_review", 2)
    assert git(origin, "for-each-ref", "refs/heads/chronos-lock/") == "", "the lock is released"
    assert f"{BUILD}: brought up to date with v2-build (CHANGELOG only), no tick" in capsys.readouterr().out
    assert not tripwire.exists(), tripwire.read_text()


def test_another_conflict_halts_and_pushes_nothing_else(repos, capsys, tripwire):
    origin, seed, work = repos
    put(seed, BRANCH, {"a.py": "x = 'branch'\n"}, "B97 fix")
    put(seed, "v2-build", {"a.py": "x = 'base'\n"}, "B96")
    before = git(origin, "rev-parse", f"refs/heads/{BRANCH}")
    assert cr.sync_round(work, sync_work(), session="test-sync") is True
    tip = git(origin, "rev-parse", f"refs/heads/{BRANCH}")
    assert git(origin, "log", "-1", "--format=%P", tip).split() == [before], "only the halt commit"
    assert git(origin, "diff", "--name-only", before, tip) == STATUS
    status = json.loads(git(origin, "show", f"{tip}:{STATUS}"))
    assert status["state"] == "halted" and status["ticks"] == 2
    assert status["halt_options"][0] == cr.branch_ops.CONFLICT_OPTION
    assert f"{BUILD}: conflicts with v2-build in 1 file(s): halted" in capsys.readouterr().out
    assert not tripwire.exists(), tripwire.read_text()


def test_the_tripwire_trips(tripwire):
    """The fixture's own check: a call through sudo leaves the mark."""
    subprocess.run(["sudo", "-n", "-u", "chronos-agent", "--", "codex", "exec"], check=False)
    assert tripwire.read_text().startswith("sudo ")


# --- 7. Claude-built: one notice per head ------------------------------------


def facts(*pulls) -> Facts:
    return Facts(halt_open=False, agent_build_active=False, pulls=pulls)


def test_a_claude_pull_with_a_changelog_conflict_gets_one_notice():
    step = chain.decide(facts(pull("claude", conflict="changelog", checks={})))
    assert (step.kind, step.notice, step.pr, step.head) == ("NOTIFY", "conflict", 7, HEAD)
    assert "CHANGELOG" in step.text and "#7" in step.text and BUILD in step.text
    assert "newest first" in step.text


def test_the_other_conflict_notice_asks_for_a_hand_merge():
    step = chain.decide(facts(pull("claude", conflict="other", checks={})))
    assert step.notice == "conflict" and "by hand" in step.text


def test_the_same_head_gets_no_second_notice():
    step = chain.decide(facts(pull("claude", conflict="changelog", checks={},
                                   notices=frozenset({f"conflict:{HEAD}"}))))
    assert step.kind == "NONE" and "#7" in step.reason


@pytest.mark.parametrize("kind", ["none", "unknown"])
def test_no_conflict_is_todays_step(kind):
    assert chain.decide(facts(pull("claude", conflict=kind))) == chain.decide(facts(pull("claude")))
    assert chain.decide(facts(pull("claude", conflict=kind))).kind == "REQUEST_REVIEW"


def test_a_codex_pull_with_a_conflict_waits_for_the_runner():
    step = chain.decide(facts(pull(conflict="changelog", checks={})))
    assert step.kind == "NONE"
    assert "conflicts with v2-build; Codex's runner brings it up to date (B05Z)" in step.reason
