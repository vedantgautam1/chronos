"""B05Q known answers: the Codex runner on the VPS.

The decision is pure (``work_for``). A round runs against real git (a bare
``origin`` and a clone), a fake ``codex`` script that writes files and records
its environment, a stub ``gh`` and stubbed checks. Codex never commits: its
sandbox keeps ``.git`` read-only (spec amendment #151), so the runner commits
from the step list Codex writes.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import chain
import codex_runner as cr
import pytest
from chain import Pull
from lock import GitPushRefs, ref_for

pytestmark = pytest.mark.usefixtures("bare_repositories_allowed")  # B05V

HEAD = "a" * 40
GREEN = dict.fromkeys(chain.REQUIRED_CHECKS, "pass")
BUILD = "B98"
BRANCH = "claude/b98"
STATUS = f"docs/v2/build/status/{BUILD}.json"
IDENTITY = {
    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t.invalid",
    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t.invalid",
}


def pull(builder="codex", **kw):
    return Pull(**{"number": 7, "build": BUILD, "head": HEAD, "state": "needs_review", "ticks": 1,
                   "ticks_allowed": 3, "checks": GREEN, "codex": "none", "blocking": 0,
                   "asked_since_head": False, "notices": frozenset(), "builder": builder, **kw})


FAILED = {**GREEN, "tests": "fail"}
BLOCKED = {"claude_review": "blocking=2"}


# --- 1. the decision -------------------------------------------------------


def test_fix_checks_before_fix_review_before_resume_before_start():
    checks = pull(number=1, build="B91", checks=FAILED)
    review = pull(number=2, build="B92", **BLOCKED)
    resume = pull(number=3, build="B93", state="building")
    start = {"kind": "START_BUILD", "id": "B94", "reason": "next"}
    stale = frozenset({"B93"})
    assert cr.work_for((review, resume, checks), start, stale).mode == "fix-checks"
    assert cr.work_for((resume, review), start, stale).mode == "fix-review"
    work = cr.work_for((resume,), start, stale)
    assert (work.kind, work.build, work.mode, work.new) == ("ROUND", "B93", "build", False)
    work = cr.work_for((), start, stale)
    assert (work.kind, work.build, work.mode, work.new) == ("ROUND", "B94", "build", True)


def test_a_building_pull_with_a_live_lock_is_left_alone():
    work = cr.work_for((pull(state="building"),), {"kind": "WAIT"}, frozenset())
    assert work.kind == "NONE"


def test_a_claude_built_pull_is_never_picked():
    work = cr.work_for((pull("claude", checks=FAILED), pull("claude", **BLOCKED)), {}, frozenset())
    assert work.kind == "NONE"


def test_halted_is_nothing():
    work = cr.work_for((pull(state="halted", checks=FAILED),), {}, frozenset())
    assert work.kind == "NONE"


def test_a_fix_round_with_no_ticks_left_is_the_ticks_halt():
    work = cr.work_for((pull(checks=FAILED, ticks=3, ticks_allowed=3),), {}, frozenset())
    assert (work.kind, work.build, work.ticks_allowed) == ("HALT_TICKS", BUILD, 3)


def test_resume_build_from_next_action_is_a_round():
    work = cr.work_for((), {"kind": "RESUME_BUILD", "id": "B95", "reason": "parked"}, frozenset())
    assert (work.kind, work.build, work.new) == ("ROUND", "B95", False)


# --- 2. no API key ---------------------------------------------------------


def test_an_api_key_in_the_environment_stops_the_run():
    why = cr.refusal({"OPENAI_API_KEY": "x"}, "Logged in using ChatGPT", halt_open=False)
    assert why and "OPENAI_API_KEY" in why


def test_an_api_key_sign_in_stops_the_run():
    why = cr.refusal({}, "Logged in using an API key - sk-***", halt_open=False)
    assert why and "ChatGPT" in why


def test_the_emergency_stop_stops_the_run():
    assert cr.refusal({}, "Logged in using ChatGPT", halt_open=True)


def test_a_chatgpt_sign_in_and_no_stop_runs():
    assert cr.refusal({"GH_TOKEN": "x"}, "Logged in using ChatGPT", halt_open=False) is None


# --- the step list ---------------------------------------------------------


STEPS = {"steps": [{"subject": "B98 step 1: tests", "paths": ["v2/tests/test_x.py"]},
                   {"subject": "B98 step 2: code", "paths": ["v2/src/x.py", STATUS]}]}


def test_a_valid_step_list_is_accepted_in_order():
    changed = ["v2/src/x.py", "v2/tests/test_x.py", STATUS]
    assert [s["subject"] for s in cr.plan_steps(STEPS, changed)] == ["B98 step 1: tests",
                                                                     "B98 step 2: code"]


@pytest.mark.parametrize(("data", "changed", "why"), [
    (None, ["a"], "steps"),
    ({"steps": []}, ["a"], "no step"),
    (STEPS, ["v2/src/x.py", "v2/tests/test_x.py", STATUS, "v2/src/y.py"], "no step"),
    ({"steps": [{"subject": "s1", "paths": ["a"]}, {"subject": "s2", "paths": ["a"]}]}, ["a"], "two"),
    (STEPS, ["v2/src/x.py", STATUS], "didn't change"),
    ({"steps": [{"subject": "s", "paths": [".github/workflows/x.yml"]}]}, [".github/workflows/x.yml"],
     ".github"),
    ({"steps": [{"subject": "", "paths": ["a"]}]}, ["a"], "subject"),
])
def test_a_faulty_step_list_is_refused(data, changed, why):
    with pytest.raises(cr.RunnerError, match=why):
        cr.plan_steps(data, changed)


# --- 3. a round, against a fake codex -------------------------------------


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          env={**os.environ, **IDENTITY}, check=True).stdout.strip()


FAKE = '''\
import json, os, sys
from pathlib import Path
wt = Path(sys.argv[1]); out = Path(sys.argv[2]); mode = sys.argv[3]
out.write_text(json.dumps({"env": dict(os.environ), "prompt": sys.stdin.read()}))
(wt / "v2/tests").mkdir(parents=True, exist_ok=True); (wt / "v2/src").mkdir(parents=True, exist_ok=True)
for rel, text in (("v2/tests/test_x.py", "def test_x():\\n    assert False\\n"), ("v2/src/x.py", "X = 1\\n")):
    f = wt / rel
    f.write_text(f.read_text() + "# again\\n" if f.exists() else text)
steps = [{"subject": "B98 step 1: tests", "paths": ["v2/tests/test_x.py"]},
         {"subject": "B98 step 2: code", "paths": ["v2/src/x.py"]}]
if mode == "stray":
    (wt / "v2/src/stray.py").write_text("")
if mode != "nofile":
    (wt / ".codex-steps.json").write_text(json.dumps({"steps": steps}))
'''


@pytest.fixture
def world(tmp_path, monkeypatch):
    origin, work = tmp_path / "origin.git", tmp_path / "work"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "v2-build", str(origin)], check=True)
    subprocess.run(["git", "clone", "-q", str(origin), str(work)], check=True, capture_output=True)
    git(work, "checkout", "-q", "-b", "v2-build")
    (work / "docs/v2/build/specs").mkdir(parents=True)
    (work / "docs/v2/build/specs/B98-x.md").write_text("# B98 spec\n")
    (work / "docs/v2/CHANGELOG.md").write_text("# Changelog\n")
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", "base")
    git(work, "push", "-q", "origin", "v2-build")
    fake = tmp_path / "fake_codex.py"
    fake.write_text(FAKE)
    record = tmp_path / "codex-run.json"
    calls: dict[str, list] = {"gh": [], "sh": [], "order": []}
    monkeypatch.setenv("GH_TOKEN", "secret-push-token")

    def gh(*args):
        calls["gh"].append(args)
        calls["order"].append("pr" if args[:2] == ("pr", "create") else "gh")
        return "https://github.com/o/r/pull/7\n"

    def sh(argv, cwd, env=None, stdin=None):  # B05T: the tester gets an archive on stdin
        calls["sh"].append(list(argv))
        return (1, "1 failed") if "tests" in argv and "tests/test_x.py" in argv else (0, "ok")

    def run(mode="ok", work_item=None):
        item = work_item or cr.Work("ROUND", "next", BUILD, "build", new=True, ticks_allowed=3)
        argv = [sys.executable, str(fake), "{worktree}", str(record), mode]
        return cr.run_round(work, item, session="test-codex", spec="docs/v2/build/specs/B98-x.md",
                            codex_cmd=argv, gh=gh, sh=sh)

    return origin, work, record, calls, run


def test_a_round_claims_commits_each_step_pushes_and_releases(world):
    origin, work, _record, calls, run = world
    assert run() is True
    log = git(origin, "log", "--format=%s%n%b%x00", f"v2-build..{BRANCH}").split("\x00")
    subjects = [entry.strip().splitlines()[0] for entry in log if entry.strip()][::-1]
    assert subjects == [f"{BUILD}: claim, status building", "B98 step 1: tests", "B98 step 2: code"]
    assert all("Chronos-Role: builder" in e for e in log if e.strip())
    step1 = next(e for e in log if e.strip().startswith("B98 step 1"))
    assert "Step-1 tests: 1 failed" in step1
    files = git(origin, "ls-tree", "-r", "--name-only", BRANCH).split()
    assert ".codex-steps.json" not in files
    status = json.loads(git(origin, "show", f"{BRANCH}:{STATUS}"))
    assert (status["state"], status["ticks"]) == ("building", 1)
    assert any(a[:2] == ("pr", "create") for a in calls["gh"])
    assert GitPushRefs(work).read(ref_for(BUILD)) is None, "the lock is released"


def test_codex_runs_with_no_push_token_in_its_environment(world):
    _, _, record, _, run = world
    run()
    seen = json.loads(record.read_text())
    assert "GH_TOKEN" not in seen["env"]
    assert not any("secret-push-token" in v for v in seen["env"].values())
    assert "Act under AGENTS.md" in seen["prompt"] and "B98 spec" in seen["prompt"]


def test_a_stray_path_pushes_nothing_and_the_round_is_red(world):
    origin, _, _, _, run = world
    assert run("stray") is False
    log = git(origin, "log", "--format=%s", f"v2-build..{BRANCH}").splitlines()
    assert log == [f"{BUILD}: claim, status building"]


def test_a_missing_step_list_pushes_nothing_and_the_round_is_red(world):
    origin, _, _, _, run = world
    assert run("nofile") is False
    assert git(origin, "log", "--format=%s", f"v2-build..{BRANCH}").splitlines() == [
        f"{BUILD}: claim, status building"]


def test_a_fix_round_syncs_and_uses_a_tick(world):
    origin, work, _, _, run = world
    run()
    item = cr.Work("ROUND", "a required check failed", BUILD, "fix-checks", pr=7, head=HEAD,
                   ticks_allowed=3, details="tests")
    git(work, "checkout", "-q", "v2-build")
    (work / "docs/v2/CHANGELOG.md").write_text("# Changelog\n\nmoved on\n")
    git(work, "commit", "-qam", "v2-build moved")
    git(work, "push", "-q", "origin", "v2-build")
    assert run(work_item=item) is True
    assert json.loads(git(origin, "show", f"{BRANCH}:{STATUS}"))["ticks"] == 2
    assert git(origin, "merge-base", "--is-ancestor", "v2-build", BRANCH) == ""


# --- 4. the units ----------------------------------------------------------


UNITS = Path(__file__).resolve().parents[3] / "tools" / "loop" / "vps"


def test_the_units_say_what_the_spec_says():
    service = (UNITS / "chronos-codex.service").read_text()
    timer = (UNITS / "chronos-codex.timer").read_text()
    for line in ("Type=oneshot", "User=chronos-runner", "EnvironmentFile=/etc/chronos-codex.env",
                 "ProtectSystem=strict"):
        assert line in service
    assert "OnUnitActiveSec=20min" in timer


def test_codex_is_run_through_sudo_as_the_agent_in_the_sandbox():
    argv = cr.codex_argv("/w")
    assert argv[:5] == ["sudo", "-n", "-u", "chronos-agent", "--"]
    assert argv[5:] == ["codex", "exec", "--sandbox", "workspace-write",
                        "-c", 'approval_policy="never"', "-c", "sandbox_workspace_write.network_access=false",
                        "--cd", "/w", "-"]
