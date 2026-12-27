"""B04A: nothing waits without a reason; nothing ends silently (V2-D57).

Every reproduction here was red on v2-build at 0866003 (the build report has the
failing summary). Three are the spec's (Deliver 3); the rest are the founder's cases
of 26 Dec:

* B17's lost halt: Codex halted properly but left ``costs/__init__.py`` without its
  final newline, so the runner refused the whole round and the halt was lost.
* B17 then sat "building", lock released, 2 of 2 ticks used: nothing picked it up,
  no halt was written, nobody was told.
* Two Codex builds marked "building" made the runner fail on every run, and nobody
  was told.
* An outdated P1 thread, already settled by the founder's answer, halted B18 when it
  was finished.
"""

from __future__ import annotations

import dataclasses
import json
import os
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import chain
import codex_runner as cr
import levels
import next_action
import pytest
import yaml
from chain import Facts, Pull, decide, plan
from facts import Build
from facts import Facts as NFacts
from ladder import load
from lock import GitPushRefs, ref_for

pytestmark = pytest.mark.usefixtures("bare_repositories_allowed")

HEAD = "a" * 40
OLD = "b" * 40
GREEN = dict.fromkeys(chain.REQUIRED_CHECKS, "pass")
NOW = datetime(2026, 12, 26, 18, 0, tzinfo=UTC)
WORKFLOW = Path(__file__).resolve().parents[4] / ".github/workflows/v2-loop.yml"
CODEOWNERS = (Path(__file__).resolve().parents[4] / ".github/CODEOWNERS").read_text()


def pull(**over) -> Pull:
    base = {"number": 7, "build": "B15", "head": HEAD, "state": "needs_review", "ticks": 1,
            "ticks_allowed": 3, "checks": GREEN, "codex": "completed", "blocking": 0,
            "asked_since_head": True, "notices": frozenset(), "size": "M",
            "files": ("v2/src/chronos2/oceanus/loaders/x.py",)}
    base.update(over)
    return Pull(**base)


def codex_pull(number: int, build: str, **over) -> Pull:
    return pull(**{"number": number, "build": build, "builder": "codex", "codex": "none",
                   "asked_since_head": False, "claude_review": "completed", **over})


def facts(*pulls: Pull, **over) -> Facts:
    base = {"halt_open": False, "agent_build_active": False, "pulls": pulls, "codeowners": CODEOWNERS}
    base.update(over)
    return Facts(**base)


# --- Deliver 3: the three reproductions --------------------------------------


def test_a_a_halted_build_with_its_notice_sent_no_longer_blocks_the_next_start():
    halted = pull(state="halted", reason="why", options=("Carry on.", "Stop."),
                  notices=frozenset({f"halted:{HEAD}"}))
    step = decide(facts(halted, next_kind="START_BUILD", next_id="B18"))
    assert (step.kind, step.build, step.mode) == ("DISPATCH", "B18", "build")


def test_b_a_build_only_ready_to_merge_no_longer_blocks_the_next_start():
    ready = pull(notices=frozenset({f"ready-to-merge:{HEAD}"}))
    step = decide(facts(ready, next_kind="START_BUILD", next_id="B18"))
    assert (step.kind, step.build, step.mode) == ("DISPATCH", "B18", "build")


def test_c_a_running_claude_build_no_longer_blocks_a_clean_codex_pull_request():
    building = pull(number=5, build="B18", state="building")
    clean = codex_pull(8, "B21")
    step = decide(facts(building, clean, agent_build_active=True))
    assert (step.kind, step.pr, step.notice) == ("LABEL", 8, "ready-to-merge")
    merged = decide(facts(building, clean, agent_build_active=True, auto_merge=True))
    assert (merged.kind, merged.pr) == ("MERGE", 8)


# --- the plan ----------------------------------------------------------------


def test_two_clean_codex_pulls_and_a_runnable_claude_build_label_label_dispatch():
    steps = plan(facts(codex_pull(8, "B21"), codex_pull(9, "B22"), next_kind="START_BUILD", next_id="B19"))
    assert [(s.kind, s.pr or s.build) for s in steps] == [("LABEL", 8), ("LABEL", 9), ("DISPATCH", "B19")]


def test_with_the_switch_on_one_merge_per_plan():
    steps = plan(facts(codex_pull(8, "B21"), codex_pull(9, "B22"), next_kind="START_BUILD", next_id="B19",
                       auto_merge=True))
    assert [(s.kind, s.pr or s.build) for s in steps] == [("MERGE", 8), ("LABEL", 9), ("DISPATCH", "B19")]
    assert "one merge per run" in steps[1].reason


def test_one_dispatch_per_plan():
    red = pull(number=5, build="B10", checks={**GREEN, "lint": "fail"})
    steps = plan(facts(red, codex_pull(8, "B21", claude_review="none")))
    assert [s.kind for s in steps].count("DISPATCH") == 1
    _, waits = chain._plan(facts(red, codex_pull(8, "B21", claude_review="none")))
    assert any("one v2-agent-build dispatch per run" in w for w in waits)


def test_v2_build_red_stops_every_merge_and_notifies_once_per_head():
    base = "c" * 40
    steps = plan(facts(codex_pull(8, "B21"), auto_merge=True, base_green=False, base_red=True, base_head=base))
    assert "MERGE" not in [s.kind for s in steps]
    assert [(s.kind, s.notice, s.head) for s in steps if s.notice == "base-red"] == [("NOTIFY", "base-red", base)]
    again = plan(facts(codex_pull(8, "B21"), auto_merge=True, base_green=False, base_red=True, base_head=base,
                       loop_notices=frozenset({f"base-red:{base}"})))
    assert not [s for s in again if s.notice == "base-red"] and "MERGE" not in [s.kind for s in again]


def test_pending_v2_build_holds_the_merge_without_a_red_notice():
    steps = plan(facts(codex_pull(8, "B21"), auto_merge=True, base_green=False, base_head="c" * 40))
    assert [(s.kind, s.notice) for s in steps] == [("LABEL", "ready-to-merge")]


def test_a_head_with_no_v2_run_is_woken():
    steps = plan(facts(base_run=False, base_green=False, base_head="c" * 40))
    assert [(s.kind, s.mode) for s in steps] == [("WAKE", "v2")]


def test_an_agent_run_holds_back_only_claude_dispatches_and_clears():
    answered = pull(state="halted", options=("Carry on.",), head_date="2026-12-26T10:00:00Z",
                    answers=({"login": "vedantgautam1", "association": "OWNER", "body": "/answer a",
                              "created_at": "2026-12-26T11:00:00Z"},))
    red = pull(number=6, build="B16", checks={**GREEN, "lint": "fail"})
    record = chain.Merged(number=3, build="B14", merge_sha=OLD, merged_at="2026-12-26T10:00:00+00:00",
                          status="needs_review")
    steps = plan(facts(answered, red, codex_pull(8, "B21"), agent_build_active=True, merged=(record,), now=NOW))
    assert [s.kind for s in steps] == ["RECORD", "LABEL"]
    _, waits = chain._plan(facts(answered, red, agent_build_active=True))
    assert sum("in progress or queued" in w for w in waits) == 2  # the CLEAR and the fix-checks dispatch


# --- every item has a reason ---------------------------------------------------


STATES = [
    {"state": "building"}, {"state": None}, {"state": "changes_requested"},
    {"checks": {**GREEN, "tests": "pending"}}, {"checks": {**GREEN, "tests": "fail"}, "ticks": 3,
                                                  "notices": frozenset({f"ticks-exhausted:{HEAD}"})},
    {"codex": "running"}, {"codex": "none", "asked_since_head": True},
    {"notices": frozenset({f"ready-to-merge:{HEAD}"})},
    {"state": "halted", "options": ("Carry on.",), "notices": frozenset({f"halted:{HEAD}"})},
    {"conflict": "changelog", "notices": frozenset({f"conflict:{HEAD}"})},
    {"blocking": 1, "ticks": 3, "notices": frozenset({f"ticks-exhausted:{HEAD}"})},
]


@pytest.mark.parametrize("builder", ["claude", "codex"])
def test_every_open_pull_request_is_acted_on_or_waits_with_a_reason(builder):
    pulls = tuple(pull(number=10 + i, build=f"B{60 + i}", builder=builder, **s) for i, s in enumerate(STATES))
    f = facts(*pulls, next_kind="START_BUILD", next_id="B90")
    steps, waits = chain._plan(f)
    for p in pulls:
        acted = any(s.pr == p.number for s in steps)
        waiting = [w for w in waits if w.startswith(f"#{p.number} ")]
        assert acted or (waiting and waiting[0].split(": ", 1)[1].strip()), (p, steps, waits)
    assert any(s.build == "B90" for s in steps) or any(w.startswith("B90") for w in waits)


def test_nothing_to_do_names_every_wait():
    f = facts(pull(number=4, build="B10", checks={**GREEN, "tests": "pending"}),
              pull(number=5, build="B11", codex="running"))
    reason = decide(f).reason
    assert "#4 B10: checks pending (tests)" in reason and "#5 B11: Codex reviewing aaaaaaa" in reason


# --- next_action: parked ---------------------------------------------------------


def _ladder(tmp_path, rows):
    """A ladder at tmp/LADDER.yaml with one spec per row (as test_two_builders writes it)."""
    (tmp_path / "specs").mkdir(exist_ok=True)
    lines = [('version: "1"\nbuild_branch: v2-build\nbranch_prefix: claude/\nclaim_hours: 2\n'
              'max_review_rounds: 2\nhalt_label: chronos-halt\nladder:\n')]
    for r in rows:
        touches = "\n".join(f"  - {x}" for x in r["touches"])
        (tmp_path / "specs" / f"{r['id']}.md").write_text(f"```yaml\nid: {r['id']}\ntouches:\n{touches}\n```\n")
        needs = ", ".join(r.get("needs", []))
        lines.append(f'  - {{id: {r["id"]}, title: "t", phase: 1, size: S, model: opus, who: loop, ticks: 2, '
                     f'needs: [{needs}], spec: specs/{r["id"]}.md}}\n')
    (tmp_path / "LADDER.yaml").write_text("".join(lines))
    return load(tmp_path / "LADDER.yaml", spec_root=tmp_path)


FLIGHT = Build(state="needs_review", branch=True, ticks=1)


def test_a_parked_build_is_not_in_flight_and_not_done(tmp_path):
    lad = _ladder(tmp_path, [{"id": "B90", "touches": ["v2/src/a/**"]}, {"id": "B91", "touches": ["v2/src/b/**"]},
                             {"id": "B92", "touches": ["v2/src/c/**"], "needs": ["B90"]}])
    f = NFacts(builds={"B90": FLIGHT})
    assert next_action.decide(lad, f, NOW).kind != "START_BUILD"
    got = next_action.decide(lad, f, NOW, parked=frozenset({"B90"}))
    assert (got.kind, got.id) == ("START_BUILD", "B91")


def test_a_parked_build_of_the_same_builder_still_holds_its_paths(tmp_path):
    lad = _ladder(tmp_path, [{"id": "B90", "touches": ["v2/src/a/**"]}, {"id": "B91", "touches": ["v2/src/a/x.py"]}])
    got = next_action.decide(lad, NFacts(builds={"B90": FLIGHT}), NOW, parked=frozenset({"B90"}))
    assert got.kind == "NONE" and "it touches what B90 (claude) touches" in got.reason


# --- the founder's case: B17's lost halt, and a round that ends with nothing ----------------

STATUS = "docs/v2/build/status/B98.json"
BRANCH = "claude/b98"
FAKE = r'''
import json, sys
from pathlib import Path
wt, mode = Path(sys.argv[1]), sys.argv[2]
sys.stdin.read()
status = wt / "docs/v2/build/status/B98.json"
if mode == "halt-leftover":
    s = json.loads(status.read_text())
    s.update(state="halted", halt_reason="B16's test forbids these functions in costs/. Where should they live?",
             halt_options=["Spec change: put them in their own package.", "Spec change: exempt them."])
    status.write_text(json.dumps(s, indent=2) + "\n")
    init = wt / "v2/src/chronos2/costs/__init__.py"
    init.write_text(init.read_text().rstrip("\n"))   # restored, but its final newline lost
    (wt / ".codex-steps.json").write_text(json.dumps({"steps": [
        {"subject": "B98: halt for the costs/ conflict", "paths": ["docs/v2/build/status/B98.json"]}]}))
elif mode == "usage":
    import subprocess
    seen = subprocess.run(["git", "-C", str(wt), "ls-remote", "origin", "refs/heads/claude/b98"],
                          capture_output=True, text=True).stdout
    (wt.parent / "seen-during-round.txt").write_text(seen)
    print("ERROR: You've hit your usage limit. Try again in 42 minutes.")
    sys.exit(1)
elif mode == "envfail":
    print("bwrap: setting up uid map: Permission denied")
    sys.exit(1)
elif mode == "stray":
    (wt / "v2/src/stray.py").write_text("X = 1\n")
    (wt / ".codex-steps.json").write_text(json.dumps({"steps": [{"subject": "x", "paths": ["v2/src/other.py"]}]}))
'''


def git(cwd, *args):
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t.invalid",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t.invalid"}
    return subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True,
                          env=env).stdout


@pytest.fixture
def world(tmp_path, monkeypatch):
    """A bare origin with v2-build and claude/b98 (building, tick 1), a runner clone, a fake codex."""
    origin, work = tmp_path / "origin.git", tmp_path / "runner" / "repo"
    work.parent.mkdir()
    subprocess.run(["git", "init", "-q", "--bare", "-b", "v2-build", str(origin)], check=True)
    subprocess.run(["git", "clone", "-q", str(origin), str(work)], check=True, capture_output=True)
    git(work, "checkout", "-q", "-b", "v2-build")
    for rel, text in (("docs/v2/build/specs/B98-x.md", "# B98\n"), ("docs/v2/CHANGELOG.md", "# Changelog\n"),
                      ("v2/src/chronos2/costs/__init__.py", '"""costs"""\n')):
        (work / rel).parent.mkdir(parents=True, exist_ok=True)
        (work / rel).write_text(text)
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", "base")
    git(work, "push", "-q", "origin", "v2-build")
    git(work, "checkout", "-q", "-b", BRANCH)
    (work / STATUS).parent.mkdir(parents=True, exist_ok=True)
    (work / STATUS).write_text(json.dumps({"build": "B98", "state": "building", "ticks": 1, "head": None,
                                           "halt_reason": None, "halt_options": []}) + "\n")
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", "B98: claim, status building")
    git(work, "push", "-q", "origin", BRANCH)
    fake = tmp_path / "fake_codex.py"
    fake.write_text(FAKE)
    gh_calls: list = []

    def run(mode, new=False):
        item = cr.Work("ROUND", "resume", "B98", "build", pr=7, head=HEAD, ticks_allowed=3, new=new)
        return cr.run_round(work, item, session="t", spec="docs/v2/build/specs/B98-x.md",
                            codex_cmd=[sys.executable, str(fake), "{worktree}", mode],
                            gh=lambda *a: gh_calls.append(a) or "", sh=lambda *a, **k: (0, "ok"))

    return origin, work, run


def remote_log(origin) -> list[str]:
    return git(origin, "log", "--format=%s", f"v2-build..{BRANCH}").splitlines()


def alerts(origin) -> list[dict]:
    month = f"{datetime.now(UTC):%Y-%m}"
    try:
        text = git(origin, "show", f"{levels.LOG_BRANCH}:log/{month}.jsonl")
    except subprocess.CalledProcessError:
        return []
    return [e for e in map(json.loads, text.splitlines()) if e.get("action") == "alert"]


def test_b17_a_halt_with_leftover_changes_keeps_the_halt_and_discards_the_rest(world):
    origin, _, run = world
    assert run("halt-leftover") is True
    assert remote_log(origin)[:2] == ["B98: halted by Codex in its build round", "B98: tick 2, the build round"]
    status = json.loads(git(origin, "show", f"{BRANCH}:{STATUS}"))
    assert status["state"] == "halted" and "costs/" in status["halt_reason"] and status["ticks"] == 2
    assert git(origin, "show", f"{BRANCH}:v2/src/chronos2/costs/__init__.py") == '"""costs"""\n', \
        "the unlisted leftover is never pushed"
    found = alerts(origin)
    assert found and "v2/src/chronos2/costs/__init__.py" in found[-1]["text"]


def test_b17_a_refused_round_is_told_to_the_founder_with_its_reason(world):
    origin, _, run = world
    assert run("stray") is False
    assert remote_log(origin) == ["B98: tick 2, the build round", "B98: claim, status building"]
    found = alerts(origin)
    assert found and found[-1]["kind"] == "round-refused" and "changed but is in no step" in found[-1]["text"]


def test_a_usage_limit_uses_no_tick_pushes_nothing_and_waits_for_the_reset(world):
    origin, work, run = world
    assert run("usage") is False
    assert remote_log(origin) == ["B98: claim, status building"], "no tick was pushed"
    assert json.loads(git(origin, "show", f"{BRANCH}:{STATUS}"))["ticks"] == 1
    assert 41 * 60 <= cr.usage_waiting(work) <= 42 * 60
    assert alerts(origin)[-1]["kind"] == "usage-limit"


def test_a_new_builds_claim_is_published_before_codex_runs_and_withdrawn_if_no_tick_is_used(world):
    """Codex P2 on #217: while Codex works on a new build, its branch must exist, or the other
    builder's touches-overlap check can't see it. A round that then uses no tick leaves no branch."""
    origin, work, run = world
    git(work, "checkout", "-q", "--detach", "origin/v2-build")
    git(work, "push", "-q", "origin", f":{BRANCH}")
    git(work, "branch", "-q", "-D", BRANCH)
    assert run("usage", new=True) is False
    assert "refs/heads/claude/b98" in (work.parent / "seen-during-round.txt").read_text()
    assert git(origin, "ls-remote", ".", f"refs/heads/{BRANCH}") == "", "the claim is withdrawn"
    assert alerts(origin)[-1]["kind"] == "usage-limit"


def test_an_environment_failure_uses_no_tick(world):
    origin, _, run = world
    assert run("envfail") is False
    assert remote_log(origin) == ["B98: claim, status building"]
    assert alerts(origin)[-1]["kind"] == "environment"


def test_b17_building_out_of_ticks_with_its_lock_released_is_halted_not_ignored():
    b17 = pull(build="B17", builder="codex", state="building", ticks=2, ticks_allowed=2, codex="none")
    nxt = {"kind": "HALT", "id": "B17", "reason": "B17 has used its 2 build ticks and is not finished"}
    work = cr.work_for((b17,), nxt, frozenset())
    assert (work.kind, work.build, work.ticks_allowed) == ("HALT_TICKS", "B17", 2)


def test_the_same_alert_is_written_once_a_day(world):
    _, work, _ = world
    assert cr.alert(work, "x broke", kind="runner-error", now=NOW) is True
    assert cr.alert(work, "x broke", kind="runner-error", now=NOW + timedelta(hours=1)) is False
    assert cr.alert(work, "x broke", kind="runner-error", now=NOW + timedelta(hours=25)) is True


# --- the founder's case: two Codex builds marked building ---------------------------


def test_two_codex_builds_building_reach_the_founder_as_an_alert(world, monkeypatch, tmp_path):
    origin, work, _ = world

    def loop_error(*a, **k):
        raise next_action.LoopError("one active loop build at a time, and B17, B21 are all active.")

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(cr, "idle", lambda *a, **k: False)
    monkeypatch.setattr(cr, "api_used", lambda *a: None)
    monkeypatch.setattr(cr.subprocess, "run", _signed_in(cr.subprocess.run))
    monkeypatch.setattr(cr, "sandbox_status", lambda repo: (0, ""))
    monkeypatch.setattr(cr.ladder_mod, "load", lambda *a, **k: [])
    monkeypatch.setattr(cr.chain, "gather", lambda *a, **k: Facts(halt_open=False, agent_build_active=False, pulls=()))
    monkeypatch.setattr(cr.facts_mod, "gather", lambda *a, **k: None)
    monkeypatch.setattr(cr.next_action, "decide", loop_error)
    assert cr.main(["--repo", str(work)]) == 1
    found = alerts(origin)
    assert found and found[-1]["kind"] == "runner-error" and "B17, B21 are all active" in found[-1]["text"]


def _signed_in(real):
    def run(argv, *a, **k):
        if list(argv)[5:7] == ["codex", "login"]:
            return subprocess.CompletedProcess(argv, 0, stdout=cr.CHATGPT_SIGN_IN, stderr="")
        return real(argv, *a, **k)
    return run


def test_chain_posts_a_runner_alert_once_on_the_loop_issue():
    aid = "d" * 40
    alert = {"id": aid, "text": "the runner failed", "build": "B17"}
    steps = plan(facts(alerts=(alert,)))
    assert [(s.kind, s.notice, s.head, s.pr) for s in steps] == [("NOTIFY", "runner-alert", aid, None)]
    assert "the runner failed" in steps[0].text
    assert plan(facts(alerts=(alert,), loop_notices=frozenset({f"runner-alert:{aid}"}))) == ()


# --- the founder's case: an outdated, settled P1 halted a finished build ---------------


def _thread(tid, *, sev="P1", login="chatgpt-codex-connector", outdated=False, resolved=False, replies=()):
    first = {"author": {"login": login}, "body": f"**<sub>![{sev} Badge](x)</sub>** a finding"}
    rest = [{"author": {"login": who}, "body": body} for who, body in replies]
    return {"id": tid, "isResolved": resolved, "isOutdated": outdated, "path": "v2/src/x.py", "line": 3,
            "comments": {"nodes": [first, *rest]}}


def _canned_pull(monkeypatch, nodes, codex_head=HEAD, builder="claude", extra=()):
    codex_body = ('<!-- codex-review-state:v1 {"code_review":{"commit_sha":"' + codex_head
                  + '","status":"completed"}} -->')

    def gh(*args):
        url = args[-1]
        if "contents/" in url:
            return json.dumps({"state": "needs_review", "ticks": 3})
        if "check-runs" in url:
            return json.dumps({"check_runs": [{"id": i, "name": n, "status": "completed", "conclusion": "success"}
                                              for i, n in enumerate(chain.REQUIRED_CHECKS)]})
        return json.dumps({"commit": {"committer": {"date": "2026-12-26T17:00:00Z"}}})

    monkeypatch.setattr(chain, "_gh", gh)
    monkeypatch.setattr(chain, "_items", lambda repo, path: [
        {"user": {"login": "chatgpt-codex-connector[bot]"}, "body": codex_body,
         "created_at": "2026-12-26T17:10:00Z"}, *extra] if "issues/" in path else [])
    monkeypatch.setattr(chain, "review_threads", lambda repo, number: nodes)
    entry = type("E", (), {"id": "B18", "size": "M", "builder": builder, "allowed": 3, "ticks": 3})()
    return chain._pull("o/r", {"number": 206, "head": {"sha": HEAD}, "html_url": ""}, entry)


def test_b18_an_outdated_settled_p1_does_not_halt_a_finished_build(monkeypatch):
    p = _canned_pull(monkeypatch, [_thread("T1", outdated=True), _thread("T2", sev="P2")])
    assert p.blocking == 0 and p.settled == ("T1",)
    steps = plan(facts(p))
    assert [s.kind for s in steps] == ["RESOLVE", "LABEL"]
    assert steps[0].threads == ("T1",)
    assert p.minor and p.minor[0].startswith("Codex P2 v2/src/x.py:3")


def test_a_live_p1_still_blocks_and_nothing_is_resolved(monkeypatch):
    p = _canned_pull(monkeypatch, [_thread("T1", outdated=True), _thread("T3")])
    assert p.blocking == 2 and p.settled == ()


def test_an_outdated_p1_is_not_settled_until_codex_reviews_the_head(monkeypatch):
    p = _canned_pull(monkeypatch, [_thread("T1", outdated=True)], codex_head=OLD)
    assert p.blocking == 1 and p.settled == ()


def test_a_thread_the_founder_accepted_is_settled(monkeypatch):
    p = _canned_pull(monkeypatch, [_thread("T4", replies=(("vedantgautam1", "Accepted: (a) settles it"),)),
                                   _thread("T5", replies=(("someone", "accepted"),))])
    assert p.settled == ("T4",) and p.blocking == 1


# --- flaky checks ---------------------------------------------------------------------


def test_a_transient_failure_is_rerun_once_per_head_then_fixed():
    runs = [{"id": 1, "name": "tests", "status": "completed", "conclusion": "failure",
             "details_url": "https://github.com/o/r/actions/runs/555/job/777"}]
    flaky = chain.flaky_checks("o/r", runs, read=lambda job: "Error: Data limit exceeded\n" if job == "777" else "")
    assert flaky == (("tests", "555"),)
    red = pull(checks={**GREEN, "tests": "fail"}, flaky=flaky)
    step = decide(facts(red))
    assert (step.kind, step.run, step.notice) == ("RERUN", "555", "rerun")
    again = decide(facts(dataclasses.replace(red, notices=frozenset({f"rerun:{HEAD}"}))))
    assert (again.kind, again.mode) == ("DISPATCH", "fix-checks")
    assert chain.flaky_checks("o/r", runs, read=lambda job: "AssertionError") == ()


def test_the_runner_waits_for_the_rerun_before_a_fix_round():
    red = codex_pull(8, "B21", checks={**GREEN, "tests": "fail"}, flaky=(("tests", "555"),))
    assert cr.work_for((red,), {}, frozenset()).kind == "NONE"
    done = dataclasses.replace(red, notices=frozenset({f"rerun:{HEAD}"}))
    assert cr.work_for((done,), {}, frozenset()).mode == "fix-checks"


# --- extra ticks (level 1) --------------------------------------------------------------


def test_a_ticks_halt_with_only_the_tick_options_gets_one_more_tick_once_per_build():
    import branch_ops

    halted = pull(state="halted", options=tuple(branch_ops.TICK_OPTIONS), reason="all 3 ticks used")
    step = decide(facts(halted))
    assert (step.kind, step.mode, step.letter, step.notice) == ("DISPATCH", "amend-spec", "a", "extra-tick")
    waiting = dataclasses.replace(halted, notices=frozenset({f"extra-tick:{HEAD}"}), spec_pr=300,
                                  spec_pr_state="open")
    assert decide(facts(waiting)).kind == "NONE"
    merged = dataclasses.replace(waiting, spec_pr_state="merged")
    assert (decide(facts(merged)).kind, decide(facts(merged)).letter) == ("CLEAR", "a")
    second = dataclasses.replace(halted, head=OLD, notices=frozenset({f"extra-tick:{HEAD}"}))
    assert (decide(facts(second)).kind, decide(facts(second)).notice) == ("NOTIFY", "halted")


# --- the merge rule ---------------------------------------------------------------------


def test_a_level_3_path_never_merges_by_itself():
    door = pull(files=("v2/src/chronos2/oceanus/door.py",))
    blocker = chain.merge_blocker(door, facts(door, auto_merge=True))
    assert blocker and "level 3 path" in blocker


def test_a_changed_existing_test_merges_only_with_easier_to_pass_no():
    p = pull(modified_tests=("v2/tests/stats/test_x.py",), files=("v2/tests/stats/test_x.py",))
    assert "Easier to pass" in chain.merge_blocker(p, facts(p, auto_merge=True))
    ok = dataclasses.replace(p, easier="no")
    assert chain.merge_blocker(ok, facts(ok, auto_merge=True)) is None


# --- the idle check -----------------------------------------------------------------------


def test_an_idle_run_makes_no_gather_and_no_codex_call(tmp_path, monkeypatch):
    repo = tmp_path / "runner" / "repo"
    repo.mkdir(parents=True)
    counted = {"gather": 0, "codex": 0, "get": 0}
    refs = subprocess.CompletedProcess([], 0, stdout="abc\trefs/heads/v2-build\n", stderr="")

    def get(path, etag):
        counted["get"] += 1
        return (304, etag) if etag else (200, f'W/"{path}"')

    real, world = cr.fingerprint, {"refs": refs}
    monkeypatch.setattr(cr, "fingerprint",
                        lambda r, n, s, **k: real(r, n, s, ls_remote=lambda: world["refs"], get=get))
    monkeypatch.setattr(cr.chain, "gather", lambda *a, **k: counted.__setitem__("gather", counted["gather"] + 1))
    monkeypatch.setattr(cr.subprocess, "run", lambda argv, *a, **k: counted.__setitem__("codex", counted["codex"] + 1))
    assert cr.idle(repo, "o/r") is False  # the first look has nothing to compare with
    cr.remember(repo)
    assert cr.idle(repo, "o/r") is True
    assert cr.main(["--repo", str(repo)]) == 0
    assert counted["gather"] == 0 and counted["codex"] == 0
    world["refs"] = subprocess.CompletedProcess([], 0, stdout="def\trefs/heads/v2-build\n", stderr="")
    assert cr.idle(repo, "o/r") is False


def test_a_lock_due_to_go_stale_wakes_an_idle_runner(tmp_path):
    repo = tmp_path / "runner" / "repo"
    repo.mkdir(parents=True)
    refs = subprocess.CompletedProcess([], 0, stdout="abc\trefs/heads/v2-build\n", stderr="")
    get = lambda path, etag: (304, etag) if etag else (200, "W/1")
    assert cr.idle(repo, "o/r", ls_remote=lambda: refs, get=get) is False
    cr.remember(repo, stale_due=NOW.timestamp())
    assert cr.idle(repo, "o/r", now=NOW - timedelta(minutes=1), ls_remote=lambda: refs, get=get) is True
    assert cr.idle(repo, "o/r", now=NOW + timedelta(minutes=1), ls_remote=lambda: refs, get=get) is False


def test_the_runner_keeps_under_its_hourly_api_cap(tmp_path, monkeypatch):
    repo = tmp_path / "runner" / "repo"
    repo.mkdir(parents=True)
    monkeypatch.setattr(cr, "idle", lambda *a, **k: False)
    full = []
    monkeypatch.setattr(cr, "_full_run", lambda r, a: full.append(1) or 0)
    used = iter([100, 141, 141, 182])
    monkeypatch.setattr(cr, "api_used", lambda *a: next(used))
    assert cr.main(["--repo", str(repo)]) == 0 and cr.api_spent(repo) == 41
    cr.record_spend(repo, cr.API_BUDGET, now=datetime.now(UTC) - timedelta(minutes=30))
    assert cr.main(["--repo", str(repo)]) == 0 and len(full) == 1, "over the cap: no full run"
    cr.save_state(repo, {**cr.load_state(repo), "spend": [[(datetime.now(UTC) - timedelta(hours=2)).timestamp(), 999]]})
    assert cr.main(["--repo", str(repo)]) == 0 and len(full) == 2, "an hour later it goes ahead"


def test_an_unreadable_fingerprint_is_never_idle(tmp_path):
    repo = tmp_path / "runner" / "repo"
    repo.mkdir(parents=True)
    bad = subprocess.CompletedProcess([], 128, stdout="", stderr="fatal")
    assert cr.idle(repo, "o/r", ls_remote=lambda: bad, get=lambda p, e: (200, "x")) is False


# --- the Claude-built CHANGELOG sync ------------------------------------------------------


@pytest.fixture
def claude_world(tmp_path):
    origin, work = tmp_path / "origin.git", tmp_path / "runner" / "repo"
    work.parent.mkdir()
    subprocess.run(["git", "init", "-q", "--bare", "-b", "v2-build", str(origin)], check=True)
    subprocess.run(["git", "clone", "-q", str(origin), str(work)], check=True, capture_output=True)
    git(work, "checkout", "-q", "-b", "v2-build")
    (work / "docs/v2").mkdir(parents=True)
    (work / "docs/v2/CHANGELOG.md").write_text("# CHANGELOG\n\n---\n\n## old\n")
    (work / "a.txt").write_text("a\n")
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", "base")
    git(work, "push", "-q", "origin", "v2-build")
    git(work, "checkout", "-q", "-b", "claude/b97")
    (work / "docs/v2/CHANGELOG.md").write_text("# CHANGELOG\n\n---\n\n## B97\n\n## old\n")
    git(work, "commit", "-qam", "B97")
    git(work, "push", "-q", "origin", "claude/b97")
    git(work, "checkout", "-q", "v2-build")
    (work / "docs/v2/CHANGELOG.md").write_text("# CHANGELOG\n\n---\n\n## B96\n\n## old\n")
    git(work, "commit", "-qam", "B96")
    git(work, "push", "-q", "origin", "v2-build")
    return origin, work


def _claude_work():
    return cr.Work("ROUND", "changelog", "B97", "sync-claude", 9, HEAD, 3)


def test_the_runner_syncs_a_claude_built_changelog_conflict_and_keeps_both_entries(claude_world):
    origin, work = claude_world
    assert cr.claude_sync_for((pull(build="B97", conflict="changelog"),)).mode == "sync-claude"
    assert cr.claude_sync_round(work, _claude_work(), session="t") is True
    text = git(origin, "show", "claude/b97:docs/v2/CHANGELOG.md")
    assert "## B97" in text and "## B96" in text
    assert git(origin, "merge-base", "--is-ancestor", "v2-build", "claude/b97") == ""
    assert GitPushRefs(work).read(ref_for("B97")) is None


def test_a_claude_built_conflict_in_any_other_file_is_refused(claude_world):
    origin, work = claude_world
    git(work, "checkout", "-q", "claude/b97")
    (work / "a.txt").write_text("branch\n")
    git(work, "commit", "-qam", "branch a")
    git(work, "push", "-q", "origin", "claude/b97")
    git(work, "checkout", "-q", "v2-build")
    (work / "a.txt").write_text("base\n")
    git(work, "commit", "-qam", "base a")
    git(work, "push", "-q", "origin", "v2-build")
    before = git(origin, "rev-parse", "claude/b97")
    assert cr.claude_sync_round(work, _claude_work(), session="t") is False
    assert git(origin, "rev-parse", "claude/b97") == before
    assert cr.claude_sync_for((pull(build="B97", conflict="other"),)).kind == "NONE"


# --- v2-loop's act step, dry-run against a stub gh -------------------------------------------


def _act_script() -> str:
    jobs = yaml.safe_load(WORKFLOW.read_text())["jobs"]["chain"]["steps"]
    return next(s for s in jobs if s.get("name") == "Carry out the plan")["run"]


@pytest.fixture
def dry(tmp_path):
    bin_dir, calls = tmp_path / "bin", tmp_path / "calls.txt"
    bin_dir.mkdir()
    for name in ("gh", "uv", "python3"):
        (bin_dir / name).write_text(f'#!/bin/sh\necho "{name} $*" >> "{calls}"\n'
                                    'case "$*" in *"issue list"*) echo 41;; '
                                    f'*sys.executable*) echo "{bin_dir}/python3";; esac\nexit 0\n')
        (bin_dir / name).chmod(0o755)
    (bin_dir / "git").write_text("#!/bin/sh\nexit 0\n")
    (bin_dir / "git").chmod(0o755)
    loop = tmp_path / "v2/tools/loop"
    loop.mkdir(parents=True)
    for name in ("branch_ops.py", "lock.py", "levels.py", "level3.yaml"):
        (loop / name).write_text("")

    def run(steps):
        plan_file = tmp_path / "plan.json"
        plan_file.write_text(json.dumps({"steps": [s.as_dict() for s in steps]}))
        env = {"PATH": f"{bin_dir}:{os.environ['PATH']}", "PLAN": str(plan_file), "STEP": str(tmp_path / "s.json"),
               "RUNNER_TEMP": str(tmp_path), "GITHUB_REPOSITORY": "o/r", "GITHUB_SERVER_URL": "https://github.com",
               "GITHUB_RUN_ID": "1", "FOUNDER": "vedantgautam1", "SESSION": "s", "PUSH_TOKEN": "t",
               "GH_TOKEN": "t"}
        done = subprocess.run(["bash", "-c", _act_script()], env=env, capture_output=True, text=True,
                              cwd=tmp_path, check=False)
        assert done.returncode == 0, done.stderr
        return calls.read_text().splitlines() if calls.exists() else []

    return run


def test_two_ready_pull_requests_are_both_handled_in_one_run(dry):
    steps = plan(facts(codex_pull(8, "B21"), codex_pull(9, "B22")))
    lines = dry(steps)
    assert sum("--add-label ready-to-merge" in x for x in lines) == 2
    assert any("pr edit 8" in x for x in lines) and any("pr edit 9" in x for x in lines)


def test_a_merge_dispatches_the_record_v2_on_v2_build_and_the_loop(dry):
    finding = "Codex P3 v2/config/venues/x.yaml:3 typo"
    steps = plan(facts(codex_pull(8, "B21", minor=(finding,)), auto_merge=True))
    lines = dry(steps)
    merge = next(i for i, x in enumerate(lines) if "pr merge 8" in x)
    after = lines[merge:]
    for workflow in ("v2-record-merge.yml", "v2.yml", "v2-loop.yml"):
        assert any(f"workflow run {workflow}" in x for x in after), workflow
    logged = next(i for i, x in enumerate(lines) if "levels.py log" in x and "finding-logged" in x)
    assert logged < merge, "the P3 is logged before the merge"
    notice = "\n".join(after)
    assert "P2/P3 findings logged" in notice and "x.yaml:3 typo" in notice


def test_v2_build_red_stops_merging_in_the_dry_run_too(dry):
    steps = plan(facts(codex_pull(8, "B21"), auto_merge=True, base_green=False, base_red=True, base_head="c" * 40))
    lines = dry(steps)
    assert not any("pr merge" in x for x in lines)
    assert any("issue comment 41" in x and "v2-build is red" in x for x in lines)


def test_every_step_is_logged(dry):
    steps = plan(facts(codex_pull(8, "B21"), codex_pull(9, "B22")))
    lines = dry(steps)
    assert sum("levels.py log" in x for x in lines) == len(steps)


def test_lifting_the_emergency_stop_wakes_an_idle_runner():
    """Codex P1 on #217: the open chronos-halt issues are always among the idle reads, so
    closing one changes the fingerprint even with no Codex pull request open."""
    assert cr.HALT_READ in cr.idle_reads({})
    assert cr.HALT_READ in cr.idle_reads({"watch": [[7, HEAD]]})


def test_an_environment_refusal_is_looked_at_again_on_the_next_look(tmp_path, monkeypatch):
    repo = tmp_path / "runner" / "repo"
    repo.mkdir(parents=True)
    remembered = []
    monkeypatch.setattr(cr, "remember", lambda *a, **k: remembered.append(a))
    monkeypatch.setattr(cr, "alert", lambda *a, **k: True)
    monkeypatch.setattr(cr, "sandbox_status", lambda r: "ok")
    monkeypatch.setattr(cr.ladder_mod, "load", lambda *a, **k: None)
    monkeypatch.setattr(cr.subprocess, "run",
                        lambda *a, **k: subprocess.CompletedProcess([], 1, stdout="Not logged in", stderr=""))
    args = cr.argparse.Namespace(ladder="x", github_repo="o/r", owner="f")
    for halt_open, want in ((False, 0), (True, 1)):
        remembered.clear()
        monkeypatch.setattr(cr.chain, "gather", lambda *a, h=halt_open, **k: Facts(
            halt_open=h, agent_build_active=False, pulls=()))
        assert cr._full_run(repo, args) == 0
        assert len(remembered) == want


@pytest.mark.parametrize(("files", "want"), [
    ([{"filename": "v2/tests/stats/test_a.py", "status": "modified"}], ("v2/tests/stats/test_a.py",)),
    ([{"filename": "v2/tests/stats/test_a.py", "status": "removed"}], ("v2/tests/stats/test_a.py",)),
    ([{"filename": "v2/tests/stats/archived.txt", "previous_filename": "v2/tests/stats/test_old.py",
       "status": "renamed"}], ("v2/tests/stats/test_old.py",)),
    ([{"filename": "docs/old_test.py", "previous_filename": "v2/tests/x/test_b.py", "status": "renamed"}],
     ("v2/tests/x/test_b.py",)),
    ([{"filename": "v2/tests/stats/test_new.py", "status": "added"}], ()),
    ([{"filename": "v2/src/x.py", "status": "modified"}], ()),
])
def test_a_renamed_test_counts_by_its_old_path(files, want):
    """Codex P2 on #217: moving a test away can't skip "Easier to pass: no"."""
    assert chain.modified_tests(files) == want


@pytest.mark.parametrize(("open_prs", "created"), [("0\n", True), ("1\n", False), ("", False)])
def test_a_resumed_build_with_no_pull_request_gets_one(open_prs, created):
    """Codex P2 on #217: a first round killed after its claim was published leaves a branch with
    no pull request; the next round opens it. An unreadable answer opens nothing."""
    calls = []

    def gh(*args):
        calls.append(args)
        return open_prs if args[:2] == ("pr", "list") else "https://github.com/o/r/pull/9\n"

    cr._open_pr(cr.Work("ROUND", "resume", "B98", "build", new=False), gh, "B98", BRANCH)
    assert any(a[:2] == ("pr", "create") for a in calls) is created


def test_an_accepted_claude_finding_settles_the_review_for_the_runner_too(monkeypatch):
    """Codex P2 on #217: on a Codex-built pull request, the founder's "accepted" on a Claude P1
    settles the review marker as well, so the runner doesn't spend a tick changing accepted code."""
    claude_p1 = {"id": "T9", "isResolved": False, "isOutdated": False, "path": "v2/src/x.py", "line": 3,
                 "comments": {"nodes": [{"author": {"login": "github-actions"}, "body": "**[P1]** a finding"},
                                        {"author": {"login": "vedantgautam1"}, "body": "accepted, as specced"}]}}
    marker = {"user": {"login": "github-actions[bot]"}, "created_at": "2026-12-26T17:20:00Z",
              "body": '<!-- chronos-claude-review:v1 {"head": "' + HEAD + '", "blocking": 1} -->'}
    p = _canned_pull(monkeypatch, [claude_p1], builder="codex", extra=(marker,))
    assert p.settled == ("T9",) and p.claude_blocking == 0 and p.claude_review == "completed"
    assert cr.work_for((p,), {}, frozenset()).mode != "fix-review"
    unsettled = dict(claude_p1, comments={"nodes": claude_p1["comments"]["nodes"][:1]})
    q = _canned_pull(monkeypatch, [unsettled], builder="codex", extra=(marker,))
    assert q.claude_review == "blocking=1" and cr.work_for((q,), {}, frozenset()).mode == "fix-review"


def test_two_answered_claude_halts_clear_one_at_a_time():
    """Codex P2 on #217: two Claude CLEARs in one plan would leave two Claude builds building,
    and the next run's next_action raises LoopError. The second waits for the lane."""
    def answered(number, build):
        return pull(number=number, build=build, state="halted", options=("Carry on.",),
                    head_date="2026-12-26T10:00:00Z",
                    answers=({"login": "vedantgautam1", "association": "OWNER", "body": "/answer a",
                              "created_at": "2026-12-26T11:00:00Z"},))
    steps, waits = chain._plan(facts(answered(5, "B15"), answered(6, "B16")))
    assert [s.kind for s in steps].count("CLEAR") == 1
    assert any("one Claude lane" in w for w in waits)


def test_two_answered_codex_halts_clear_one_at_a_time():
    """Codex P2 on #217: the one-build rule holds for Codex clears too."""
    def answered(number, build):
        return codex_pull(number, build, state="halted", options=("Carry on.",), head_date="2026-12-26T10:00:00Z",
                          answers=({"login": "vedantgautam1", "association": "OWNER", "body": "/answer a",
                                    "created_at": "2026-12-26T11:00:00Z"},))
    steps, waits = chain._plan(facts(answered(8, "B21"), answered(9, "B17")))
    assert [s.kind for s in steps].count("CLEAR") == 1
    assert any("one Codex lane" in w for w in waits)


def test_a_no_tick_round_gets_a_retry_time_so_idle_wakes(world):
    """Codex P2 on #217: an environment fix or a usage reset changes nothing on GitHub, so the
    idle check must wake by itself: 10 minutes after an environment failure, at the reset after a limit."""
    _, work, run = world
    assert run("envfail") is False
    state = cr.load_state(work)
    assert 590 <= state["retry_at"] - datetime.now(UTC).timestamp() <= 600
    refs = subprocess.CompletedProcess([], 0, stdout="abc\trefs/heads/v2-build\n", stderr="")
    look = {"ls_remote": lambda: refs, "get": lambda path, etag: (304, "W/\"t\"")}
    cr.idle(work, "o/r", **look)  # reads the fingerprint
    same = cr.load_state(work)["seen"]
    future = datetime.now(UTC).timestamp() + 300
    cr.save_state(work, {**cr.load_state(work), "fingerprint": same, "retry_at": future})
    assert cr.idle(work, "o/r", **look) is True, "nothing changed and the retry isn't due"
    cr.save_state(work, {**cr.load_state(work), "retry_at": future - 600})
    assert cr.idle(work, "o/r", **look) is False, "the retry is due"
    assert run("usage") is False
    assert cr.load_state(work)["retry_at"] == cr.load_state(work)["usage_until"]
