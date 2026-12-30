"""B04I: Codex at its review limit holds one build, never the others, and is asked again.

On 30 Dec 2026 Codex refused B46's review at 06:13 UTC. Its summary comment said "failed",
which the loop read as "still reviewing": it never asked again, and B46 kept the one Claude
lane all night with B22B and B50 answered and waiting. The comments below are Codex's, as posted.
"""

from __future__ import annotations

import dataclasses
import itertools
import json
import os
import re
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path

import chain
import next_action
import pytest
import yaml
from chain import Facts, Pull
from facts import Build
from facts import Facts as NFacts
from ladder import load

ROOT = Path(__file__).resolve().parents[4]
HEAD, OTHER = "276966e8e33107e8c74aac7eee59ccf53ca3e2e9", "b" * 40
GREEN = dict.fromkeys(chain.REQUIRED_CHECKS, "pass")
CODEX = "chatgpt-codex-connector[bot]"
REFUSAL = ("You have reached your Codex usage limits for code reviews. You can see your limits in the "
           "[Codex usage dashboard](https://chatgpt.com/codex/cloud/settings/usage).")
CODEOWNERS = (ROOT / ".github/CODEOWNERS").read_text()


def at(hour: float) -> datetime:
    """``hour`` hours after B46's refusal of 06:13:34 UTC."""
    return datetime(2026, 12, 30, 6, 13, 34, tzinfo=UTC) + timedelta(hours=hour)


def z(when: datetime) -> str:
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


def summary(status: str, head: str = HEAD, findings: bool = True) -> str:
    state = {"code_review": {"commit_sha": head, "has_any_findings": findings, "has_unresolved_findings": findings,
                             "status": status}, "security_review": {"commit_sha": None, "status": None}}
    return ("<!-- codex-pull-request-review-summary -->\n<!-- codex-review-state:v1 "
            + json.dumps(state, separators=(",", ":")) + " -->\n\n<summary><strong>Codex Review Summary</strong></summary>")


def said(body: str, when: datetime, login: str = CODEX, updated: datetime | None = None) -> dict:
    return {"user": {"login": login}, "body": body, "created_at": z(when), "updated_at": z(updated or when)}


def refused(*hours: float) -> dict:
    """The facts of a limit whose refusals came at these hours."""
    return {"codex_refusals": tuple(z(at(h)) for h in hours), "codex_refused_at": z(at(hours[-1]))}


def pull(**over) -> Pull:
    return Pull(**{"number": 251, "build": "B46", "head": HEAD, "state": "needs_review", "ticks": 1, "ticks_allowed": 3,
                   "checks": GREEN, "codex": "failed", "blocking": 0, "asked_since_head": True, "asks": (z(at(-0.01)),),
                   "notices": frozenset(), "size": "M", "files": ("v2/src/chronos2/oceanus/loaders/x.py",), **over})


def halted(number: int, build: str) -> Pull:
    """Halted, and answered (a) by the founder: a CLEAR is due."""
    return pull(number=number, build=build, head=OTHER, state="halted", codex="none", asked_since_head=False, asks=(),
                reason="why", options=("Carry on.", "Stop."), head_date=z(at(-3)), notices=frozenset({f"halted:{OTHER}"}),
                answers=({"login": "vedantgautam1", "association": "OWNER", "body": "/answer a", "created_at": z(at(-1))},))


def facts(*pulls: Pull, hour: float = 0.05, **over) -> Facts:
    return Facts(**{"halt_open": False, "agent_build_active": False, "pulls": pulls, "codeowners": CODEOWNERS,
                    "now": at(hour), **over})


HELD = frozenset({f"review-held:{HEAD}"})


def kinds(f: Facts) -> list[tuple]:
    return [(s.kind, s.pr or s.build) for s in chain.plan(f)]


# --- reading ------------------------------------------------------------------------------------


def test_a_failed_review_is_not_a_running_one():
    assert chain.codex_state([summary("failed")], HEAD) == "failed"
    assert chain.codex_state([summary("in_progress")], HEAD) == "running"
    assert chain.codex_state([summary("failed", OTHER)], HEAD) == "none"


def test_the_refusals_of_30_december_are_read_as_posted():
    comments = [said(REFUSAL, at(-0.76)), said(REFUSAL, at(0)), said(summary("failed"), at(-0.48), updated=at(-0.001)),
                said("@codex review", at(-0.01), "vedantgautam1")]
    assert chain.codex_limit(comments) == ((z(at(-0.76)), z(at(0))), z(at(0)))


def test_a_completed_review_anywhere_ends_the_limit():
    comments = [said(REFUSAL, at(0)), said(summary("completed", OTHER), at(-9), updated=at(3))]
    assert chain.codex_limit(comments) == ((), z(at(0))), "over, and when it last refused is still known"
    older = [said(summary("completed", OTHER), at(-9), updated=at(-1)), said(REFUSAL, at(0))]
    assert chain.codex_limit(older) == ((z(at(0)),), z(at(0)))
    assert chain.codex_limit([]) == ((), None)


@pytest.mark.parametrize("login", ["mallory", "vedantgautam1", "github-actions[bot]"])
def test_the_refusal_counts_only_from_codexs_own_account(login):
    assert chain.codex_limit([said(REFUSAL, at(0), login)]) == ((), None)


# --- 30 December, replayed ------------------------------------------------------------------------


def test_30_december_replayed():
    b46, b22b, b50 = pull(), halted(249, "B22B"), halted(252, "B50")
    f = facts(b22b, b46, b50, **refused(0))
    assert kinds(f) == [("CLEAR", 249), ("HOLD", 251)]
    hold = chain.plan(f)[1]
    assert hold.notice == "review-held" and "@" not in hold.text and "asks again" in hold.text
    waits = chain._plan(f)[1]
    assert any(w.startswith("#252 B50") and "lane" in w for w in waits), "it waits for B22B"
    marked = dataclasses.replace(b46, notices=HELD)
    for hour in (0.1, 0.5, 0.99):
        assert ("REQUEST_REVIEW", 251) not in kinds(facts(marked, hour=hour, **refused(0)))
    assert kinds(facts(marked, hour=1.01, **refused(0))) == [("REQUEST_REVIEW", 251)]
    said_why = chain._plan(facts(marked, hour=0.5, **refused(0)))[1]
    assert any("#251 B46" in w and "review limit" in w and "07:13" in w for w in said_why), said_why


def test_held_once_and_never_told_twice():
    f = facts(pull(notices=HELD), **refused(0))
    assert kinds(f) == []


def test_a_new_head_nobody_asked_about_is_held_without_asking():
    fresh = pull(codex="none", asked_since_head=False, asks=())
    assert kinds(facts(fresh, **refused(0))) == [("HOLD", 251)]


def test_a_refusal_on_a_pull_request_that_is_no_build_holds_the_builds_too():
    """#263: a document whose review Codex started by itself. Its refusal is the account's."""
    comments = [said(summary("failed", OTHER), at(0)), said(REFUSAL, at(0))]
    refusals, last = chain.codex_limit(comments)
    fresh = pull(codex="none", asked_since_head=False, asks=())
    assert kinds(facts(fresh, codex_refusals=refusals, codex_refused_at=last)) == [("HOLD", 251)]


@pytest.mark.parametrize("over", [{"state": "building"}, {"checks": {**GREEN, "lint": "pending"}}, {"conflict": "changelog"},
                                  {"codex": "running"}, {"builder": "codex", "claude_review": "completed"}])
def test_what_is_never_held(over):
    f = facts(pull(**over), **refused(0))
    assert "HOLD" not in [s.kind for s in chain.plan(f)] and not chain.held(f.pulls[0], f)


# --- the lane ---------------------------------------------------------------------------------------


def _ladder(tmp_path, *ids):
    (tmp_path / "specs").mkdir()
    rows = [('version: "1"\nbuild_branch: v2-build\nbranch_prefix: claude/\nclaim_hours: 2\nmax_review_rounds: 2\n'
             'halt_label: chronos-halt\nladder:\n')]
    for i in ids:
        (tmp_path / "specs" / f"{i}.md").write_text(f"```yaml\nid: {i}\ntouches:\n  - v2/src/{i}/**\n```\n")
        rows.append(f'  - {{id: {i}, title: "t", phase: 1, size: S, model: opus, who: loop, ticks: 2, needs: [], spec: specs/{i}.md}}\n')
    (tmp_path / "LADDER.yaml").write_text("".join(rows))
    return load(tmp_path / "LADDER.yaml", spec_root=tmp_path)


def test_a_held_build_and_a_running_one_are_no_error(tmp_path):
    lad = _ladder(tmp_path, "B46", "B22", "B90")
    world = NFacts(builds={"B46": Build(state="needs_review", branch=True, ticks=1), "B22": Build(state="building", branch=True, ticks=1)})
    f = facts(pull(notices=HELD), **refused(0))
    parked = frozenset(p.build for p in f.pulls if chain.parked(p, f))
    assert parked == {"B46"}
    got = next_action.decide(lad, world, at(0), parked=parked)
    assert got.id == "B22", "and no second build is started"


def test_a_held_build_lets_the_next_one_start():
    f = facts(pull(notices=HELD), next_kind="START_BUILD", next_id="B90", **refused(0))
    assert kinds(f) == [("DISPATCH", "B90")]


def test_the_late_reviews_fix_waits_for_the_lane_and_then_goes_first():
    late = pull(notices=HELD, codex="completed", blocking=1)
    building = pull(number=249, build="B22B", head=OTHER, state="building", codex="none", asks=(), asked_since_head=False)
    steps, waits = chain._plan(facts(building, late))
    assert not [s for s in steps if s.pr == 251] and any(w.startswith("#251 B46") and "lane" in w for w in waits)
    free = facts(halted(200, "B22B"), late, next_kind="START_BUILD", next_id="B90")
    steps, waits = chain._plan(free)
    assert [(s.kind, s.mode, s.pr) for s in steps] == [("DISPATCH", "fix-review", 251)]
    assert any(w.startswith("#200 B22B") and "lane" in w for w in waits)


def test_a_late_clean_review_goes_on_whatever_else_is_running():
    late = pull(notices=HELD, codex="completed")
    building = pull(number=249, build="B22B", head=OTHER, state="building", codex="none", asks=(), asked_since_head=False)
    assert ("LABEL", 251) in kinds(facts(building, late))
    assert ("MERGE", 251) in kinds(facts(building, late, auto_merge=True))


# --- never without the review ------------------------------------------------------------------------


def test_no_mix_of_facts_merges_a_build_codex_has_not_reviewed():
    for codex, limited, auto, hour, marked, asked in itertools.product(
            ("none", "running", "failed"), (True, False), (True, False), (0.05, 2, 200), (True, False), (True, False)):
        p = pull(codex=codex, notices=HELD if marked else frozenset(), asked_since_head=asked, asks=(z(at(-0.01)),) if asked else ())
        got = [s.kind for s in chain.plan(facts(p, hour=hour, auto_merge=auto, **(refused(0) if limited else {})))]
        assert not {"MERGE", "LABEL"} & set(got), (codex, limited, auto, hour, marked, asked, got)


def test_a_head_reviewed_once_and_then_refused_is_asked_about_again():
    """#246: a refused second request turned a reviewed head into "failed", findings and all."""
    assert chain.codex_state([summary("failed", findings=True)], HEAD) == "failed"
    assert ("REQUEST_REVIEW", 251) in kinds(facts(pull(), hour=1.1, **refused(0)))


# --- asking again ------------------------------------------------------------------------------------


def test_hourly_for_six_hours_then_every_three():
    asked, refusals = [], [0.0]
    for minutes in range(0, 12 * 60 + 1, 5):
        hour = minutes / 60
        p = pull(notices=HELD, asks=tuple(z(at(h)) for h in (-0.01, *asked)))
        if ("REQUEST_REVIEW", 251) in kinds(facts(p, hour=hour, **refused(*refusals))):
            asked.append(hour)
            refusals.append(hour)
    assert asked == [1, 2, 3, 4, 5, 6, 9, 12]


def test_one_question_at_a_time_and_the_second_only_after_a_review():
    one, two = pull(notices=HELD), pull(number=260, build="B50", head=OTHER, notices=frozenset({f"review-held:{OTHER}"}))
    assert kinds(facts(two, one, hour=1.1, **refused(0))) == [("REQUEST_REVIEW", 251)]
    asked = dataclasses.replace(one, asks=(*one.asks, z(at(1.1))), codex="running")
    assert kinds(facts(asked, two, hour=1.2, **refused(0))) == [], "the answer to the first is still to come"
    done = dataclasses.replace(asked, codex="completed", notices=HELD | {f"ready-to-merge:{HEAD}"})
    assert kinds(facts(done, two, hour=1.3, codex_refused_at=z(at(0)))) == [("REQUEST_REVIEW", 260)]


def test_a_build_that_finishes_long_after_the_refusal_is_simply_asked_about():
    fresh = pull(codex="none", asked_since_head=False, asks=())
    assert kinds(facts(fresh, hour=9, **refused(0))) == [("REQUEST_REVIEW", 251)]
    asked = pull(codex="none", asks=(z(at(9)),))
    assert kinds(facts(asked, hour=9.05, **refused(0))) == [], "asked, and not refused: not held"


def test_a_failure_that_is_no_refusal_is_asked_once_more_then_told_once():
    one = pull(asks=(z(at(0)),))
    assert kinds(facts(one, hour=0.5)) == []
    assert kinds(facts(one, hour=1.1)) == [("REQUEST_REVIEW", 251)]
    two = pull(asks=(z(at(0)), z(at(1.1))))
    assert kinds(facts(two, hour=1.5)) == []
    told = chain.plan(facts(two, hour=2.2))
    assert [(s.kind, s.notice) for s in told] == [("NOTIFY", "review-failed")] and "twice" in told[0].text
    assert kinds(facts(dataclasses.replace(two, notices=frozenset({f"review-failed:{HEAD}"})), hour=9)) == []


def test_failures_after_a_refusal_keep_their_one_retry_and_never_hold_up_the_next_build():
    """Codex P1 on #275: one old refusal switched the count off, and #251 was asked about every hour for ever."""
    two = pull(number=260, build="B50", head=OTHER, codex="none", asks=(), asked_since_head=False, notices=frozenset({f"review-held:{OTHER}"}))
    once = pull(notices=HELD, asks=(z(at(1.1)),))
    assert kinds(facts(once, hour=2.2, **refused(0))) == [("REQUEST_REVIEW", 251)]
    spent = dataclasses.replace(once, asks=(z(at(1.1)), z(at(2.2))))
    assert kinds(facts(spent, two, hour=2.5, **refused(0))) == [], "the answer may still come"
    steps = chain.plan(facts(spent, two, hour=3.3, **refused(0)))
    assert [(s.kind, s.pr, s.notice) for s in steps if s.kind == "NOTIFY"] == [("NOTIFY", 251, "review-failed")]
    assert [s.pr for s in steps if s.kind == "REQUEST_REVIEW"] == [260]
    told = dataclasses.replace(spent, notices=HELD | {f"review-failed:{HEAD}"})
    assert kinds(facts(told, hour=9, **refused(0))) == [] and chain.parked(told, facts(told, hour=9, **refused(0)))
    assert "asks again" not in chain._why_waiting(told, facts(told, hour=9, **refused(0)))
    assert kinds(facts(told, hour=11.1, **refused(0, 8))) == [("REQUEST_REVIEW", 251)], "refused since: that is the limit again"


def test_a_request_codex_never_answers_lets_the_next_build_have_its_turn():
    silent = pull(notices=HELD, codex="none", asks=(z(at(1.1)),))
    two = pull(number=260, build="B50", head=OTHER, codex="none", asks=(), asked_since_head=False, notices=frozenset({f"review-held:{OTHER}"}))
    assert kinds(facts(silent, two, hour=2.2, **refused(0))) == [("REQUEST_REVIEW", 260)]


# --- from GitHub's answers to the plan -------------------------------------------------------------------


def test_the_whole_way_from_the_comments_to_the_plan(tmp_path, monkeypatch, capsys):
    """The join: what GitHub returns, through ``gather``, gives the hold and the logged wait."""
    refusal = datetime.now(UTC) - timedelta(minutes=5)
    mine = [said("@codex review", refusal - timedelta(seconds=10), "vedantgautam1"),
            said(summary("failed"), refusal - timedelta(minutes=29), updated=refusal - timedelta(seconds=2)), said(REFUSAL, refusal)]
    entry = {"number": 251, "html_url": "u", "head": {"sha": HEAD, "ref": "claude/b46", "repo": {"full_name": "o/r"}}}
    asked_for = []

    def gh(*args):
        path = args[-1] if "--jq" not in args else args[-3]
        asked_for.append(path)
        if "contents/docs" in path:
            return json.dumps({"build": "B46", "state": "needs_review", "ticks": 1})
        if "check-runs" in path:
            return json.dumps({"check_runs": [{"id": i, "name": n, "status": "completed", "conclusion": "success"}
                                              for i, n in enumerate(chain.REQUIRED_CHECKS)]})
        if "/commits/" in path:
            return json.dumps({"commit": {"committer": {"date": z(refusal - timedelta(minutes=20))}}})
        if "issues/comments?since=" in path or "issues/251/comments" in path:
            return "\n".join(json.dumps(c) for c in mine)
        if "pulls?state=open" in path:
            return json.dumps(entry)
        if "workflow" in path:
            return json.dumps({"workflow_runs": []})
        if "/branches/" in path:
            return json.dumps({"commit": {"sha": OTHER}})
        return ""
    monkeypatch.setattr(chain, "_gh", gh)
    monkeypatch.setattr(chain, "halt_from_timelines", lambda *a: False)
    monkeypatch.setattr(chain, "review_threads", lambda *a: [])
    monkeypatch.setattr(chain, "recent_log", lambda *a, **k: [])
    monkeypatch.setattr(chain, "conflict_with_base", lambda *a: "none")
    monkeypatch.setattr(chain.facts_mod, "gather", lambda *a: NFacts(builds={"B46": Build(state="needs_review", branch=True, ticks=1)}))
    _ladder(tmp_path, "B46", "B90")
    assert chain.main(["--ladder", str(tmp_path / "LADDER.yaml"), "--repo", str(tmp_path), "--github-repo", "o/r", "--plan"]) == 0
    plan = json.loads(capsys.readouterr().out)
    assert [(s["kind"], s.get("pr") or s["build"]) for s in plan["steps"] if s["kind"] in ("HOLD", "DISPATCH")] == [
        ("HOLD", 251), ("DISPATCH", "B90")]
    assert plan["waits"] == [{"vendor": "codex-review", "until": (refusal.replace(microsecond=0) + timedelta(hours=1)).isoformat()}]
    assert sum("issues/comments?since=" in p for p in asked_for) == 1, "one read of the repository's comments"


# --- 30 Dec, 18:45 UTC: two builds counted as in flight stopped every run of the loop ---------------------------


READY, SYNCED = "c6ce2daf3afa4f1ef87b79afca68016a70aec5f4", "5b16b42" + "0" * 33


def b50(**over) -> Pull:
    """Finished and told ready to merge at READY; then the runner's CHANGELOG sync gave it a new head."""
    return pull(**{"number": 252, "build": "B50", "head": SYNCED, "synced": (READY,), "codex": "none", "asked_since_head": False, "asks": (),
                   "notices": frozenset({f"ready-to-merge:{READY}"}), **over})


def b46(**over) -> Pull:
    return pull(**{"head": OTHER, "state": "building", "codex": "none", "asked_since_head": False, "asks": (), **over})


def _repo(tmp_path):
    def git(*args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@x.invalid", "-c", "commit.gpgsign=false", *args], cwd=tmp_path,
                              check=True, capture_output=True, text=True).stdout.strip()

    def write(**files):
        for name, body in files.items():
            path = tmp_path / {"log": "docs/v2/CHANGELOG.md", "code": "code.py", "other": "other.py"}[name]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body)
        git("add", "-A")
    git("init", "-q", "-b", "v2-build")
    write(log="old\n", code="a = 1\n")
    git("commit", "-qm", "start")
    git("checkout", "-qb", "build")
    write(log="mine\nold\n", code="a = 2\n")
    git("commit", "-qm", "the build, reviewed")
    git("checkout", "-q", "v2-build")
    write(log="theirs\nold\n", other="b = 1\n")
    git("commit", "-qm", "another merge")
    git("update-ref", "refs/remotes/origin/v2-build", "HEAD")
    git("checkout", "-q", "build")
    return git, write


@pytest.mark.parametrize(("how", "synced"), [("sync", True), ("sync and code", False), ("commit", False), ("another branch", False)])
def test_only_a_merge_of_v2_build_that_settles_the_changelog_is_a_sync(tmp_path, how, synced):
    git, write = _repo(tmp_path)
    before = git("rev-parse", "HEAD")
    if how == "another branch":  # the same merge, of a branch v2-build doesn't have
        git("update-ref", "refs/remotes/origin/v2-build", "v2-build~1")
    if how == "commit":
        write(code="a = 3\n")
        git("commit", "-qm", "more work")
    else:
        with pytest.raises(subprocess.CalledProcessError):  # the CHANGELOG conflicts
            git("merge", "-q", "--no-commit", "v2-build")
        write(log="theirs\nmine\nold\n", **({"code": "a = 3\n"} if how == "sync and code" else {}))
        git("commit", "-qm", "Merge v2-build")
        assert git("rev-parse", "HEAD^1", "HEAD^2").split() == [before, git("rev-parse", "v2-build")], "a real merge"
    assert chain.synced_from(tmp_path, git("rev-parse", "HEAD")) == ((before,) if synced else ())


def test_a_synced_build_stays_out_of_the_lane_but_needs_everything_it_did():
    p = b50()
    assert chain.parked(p, facts(p)) and not chain.parked(dataclasses.replace(p, synced=()), facts(p))
    assert ("REQUEST_REVIEW", 252) in kinds(facts(b46(), p)), "the new head is reviewed as before"
    for over in ({}, {"codex": "completed", "blocking": 1}, {"codex": "completed", "checks": GREEN | {"tests": "fail"}},
                 {"codex": "completed", "checks": {}}):
        assert not {"MERGE", "LABEL"} & {k for k, _ in kinds(facts(b46(), b50(**over), auto_merge=True))}, over
    assert ("MERGE", 252) in kinds(facts(b46(), b50(codex="completed"), auto_merge=True))


def test_a_held_build_that_is_synced_stays_held():
    p = b50(notices=frozenset({f"review-held:{READY}"}))
    assert chain.held(p, facts(p, **refused(0))) and chain.parked(p, facts(p, **refused(0)))


@pytest.mark.parametrize("notices", [frozenset({f"ready-to-merge:{READY}"}), frozenset({f"ready-to-merge:{SYNCED}"})])
def test_a_finished_builds_fix_waits_for_the_build_in_progress(notices):
    red = b50(checks=GREEN | {"tests": "fail"}, notices=notices)
    going = {"next_kind": "RESUME_BUILD", "next_id": "B46", "next_reason": "cleared"}
    steps, waits = chain._plan(facts(red, b46(), **going))
    assert [(s.kind, s.build) for s in steps] == [("DISPATCH", "B46")]
    assert any("B50" in w and "lane" in w for w in waits)
    assert kinds(facts(red)) == [("DISPATCH", 252)], "with the lane free it is fixed"


def _gathered(tmp_path, monkeypatch, pulls, builds, *ids):
    """The live path: ``gather`` with GitHub's answers put in, then the plan."""
    by_ref = {f"claude/{p.build.lower()}": p for p in pulls}
    opened = [{"number": p.number, "head": {"sha": p.head, "ref": ref, "repo": {"full_name": "o/r"}}} for ref, p in by_ref.items()]
    monkeypatch.setattr(chain, "_items", lambda repo, path: opened if "pulls?state=open" in path else [])
    monkeypatch.setattr(chain, "_pull", lambda repo, pr, entry, *a, **k: by_ref[pr["head"]["ref"]])
    monkeypatch.setattr(chain, "_runs_active", lambda *a: False)
    monkeypatch.setattr(chain, "halt_from_timelines", lambda *a: False)
    monkeypatch.setattr(chain, "recent_log", lambda *a, **k: [])
    monkeypatch.setattr(chain, "failed_runs", lambda *a, **k: ())
    monkeypatch.setattr(chain, "base_state", lambda *a: (True, "c" * 40, True, False))
    monkeypatch.setattr(chain, "conflict_with_base", lambda *a: "none")
    monkeypatch.setattr(chain, "synced_from", lambda repo, head: (READY,) if head == SYNCED else ())
    monkeypatch.setattr(chain.facts_mod, "gather", lambda *a: NFacts(builds=builds))
    return chain.gather(_ladder(tmp_path, *ids), tmp_path, "o/r", "vedantgautam1")


BUILDING, FINISHED = Build(state="building", branch=True, ticks=1), Build(state="needs_review", branch=True, ticks=1)


def test_30_december_at_1845_replayed(tmp_path, monkeypatch):
    f = _gathered(tmp_path, monkeypatch, [b46(), b50(synced=())], {"B46": BUILDING, "B50": FINISHED}, "B46", "B50", "B90")
    assert kinds(f) == [("DISPATCH", 251), ("REQUEST_REVIEW", 252)] and len(f.flight) < 2


def test_a_merged_build_waiting_for_its_record_is_not_in_flight(tmp_path, monkeypatch):
    merged = dataclasses.replace(FINISHED, pr="merged")
    f = _gathered(tmp_path, monkeypatch, [b46()], {"B46": BUILDING, "B50": merged}, "B46", "B50", "B90")
    assert kinds(f) == [("DISPATCH", 251)] and len(f.flight) < 2


def test_the_next_build_starts_while_a_record_is_on_its_way(tmp_path, monkeypatch):
    merged = dataclasses.replace(FINISHED, pr="merged")
    f = _gathered(tmp_path, monkeypatch, [], {"B50": merged}, "B50", "B90")
    assert kinds(f) == [("DISPATCH", "B90")]
    (tmp_path / "alone").mkdir()
    f = _gathered(tmp_path / "alone", monkeypatch, [], {"B50": merged}, "B50")
    assert kinds(f) == [] and "record" in chain.decide(f).reason and "waits only on you" not in chain.decide(f).reason


def test_a_merged_builds_branch_worked_on_again_is_in_flight(tmp_path, monkeypatch):
    f = _gathered(tmp_path, monkeypatch, [], {"B50": dataclasses.replace(BUILDING, pr="merged")}, "B50", "B90")
    assert (f.next_kind, f.next_id) == ("RESUME_BUILD", "B50")


@pytest.mark.parametrize(("one", "two", "goes", "waits"), [
    (b46(), b50(synced=(), notices=frozenset(), head=READY), "B46", "B50"),              # the one in progress before the finished one
    (b46(state="needs_review", checks={}), b50(synced=(), notices=frozenset(), head=READY, state="building"), "B50", "B46"),
    (b46(), b50(synced=(), notices=frozenset(), head=READY, state="building"), "B46", "B50"),  # both in progress: the ladder's first
    (b46(), None, "B46", "B50"), (None, b50(state="building", head=READY, notices=frozenset()), "B46", "B50")])  # a branch, no pull request
def test_two_in_flight_one_goes_on_the_other_waits_and_the_founder_is_told_once(one, two, goes, waits, tmp_path, monkeypatch):
    pulls = [p for p in (one, two) if p]
    state = {"B46": one.state if one else "building", "B50": two.state if two else "building"}
    builds = {b: Build(state=x, branch=True, ticks=1) for b, x in state.items()}
    f = _gathered(tmp_path, monkeypatch, [*pulls, halted(200, "B22B")], {**builds, "B22B": Build(state="halted", branch=True)},
                  "B22B", "B46", "B50", "B90")
    steps = chain.plan(f)
    assert [s.build for s in steps if s.kind == "DISPATCH"] == [goes]
    assert not [s for s in steps if s.kind == "CLEAR"], "and no third build joins them"
    [told] = [s for s in steps if s.notice == "two-in-flight"]
    assert told.text.startswith("@vedantgautam1 B46 and B50") and f"carries on with {goes}" in told.text and f"{waits} waits" in told.text
    assert chain.MARK.search(f"<!-- chronos-chain:{told.notice}:{told.head} -->")
    again = dataclasses.replace(f, loop_notices=frozenset({f"two-in-flight:{told.head}"}))
    assert not [s for s in chain.plan(again) if s.notice == "two-in-flight"]
    assert [s.build for s in chain.plan(again) if s.kind == "DISPATCH"] == [goes]


def test_the_one_that_waits_is_never_fixed_meanwhile_but_may_finish(tmp_path, monkeypatch):
    red = b50(synced=(), notices=frozenset(), head=READY, checks=GREEN | {"tests": "fail"})
    builds = {"B46": BUILDING, "B50": FINISHED}
    f = _gathered(tmp_path, monkeypatch, [b46(), red], builds, "B46", "B50")
    assert [(s.kind, s.build) for s in chain.plan(f) if s.kind != "NOTIFY"] == [("DISPATCH", "B46")]
    (tmp_path / "older").mkdir()  # the waiting one's pull request is the older, so its step comes first
    f = _gathered(tmp_path / "older", monkeypatch, [dataclasses.replace(red, number=240), b46()], builds, "B46", "B50")
    assert [(s.kind, s.build) for s in chain.plan(f) if s.kind != "NOTIFY"] == [("DISPATCH", "B46")]
    (tmp_path / "clean").mkdir()
    f = _gathered(tmp_path / "clean", monkeypatch, [b46(), dataclasses.replace(red, checks=GREEN, codex="completed")], builds, "B46", "B50")
    assert ("LABEL", 252) in kinds(f)


@pytest.mark.parametrize("beside", [pull(notices=HELD, codex="completed", blocking=1), halted(200, "B46"),
                                    b50(build="B46", checks=GREEN | {"tests": "fail"})])
def test_a_build_with_a_branch_and_no_pull_request_holds_the_lane(beside, tmp_path, monkeypatch):
    """Codex P1 on #275: B22 waited to be resumed, and B46's late fix (or an answered halt's clear) went beside it."""
    state = Build(state=beside.state, branch=True, ticks=1)
    f = _gathered(tmp_path, monkeypatch, [beside], {"B22": BUILDING, "B46": state}, "B46", "B22", "B90")
    steps, waits = chain._plan(f)
    assert [(s.kind, s.build) for s in steps] == [("DISPATCH", "B22")], "and nobody is told: only one is in flight"
    assert any("B46" in w and "lane" in w for w in waits)
    (tmp_path / "locked").mkdir()  # being built right now, or by a session: nothing to resume, and still no second one
    locked = dataclasses.replace(BUILDING, lock_at=datetime.now(UTC))
    f = _gathered(tmp_path / "locked", monkeypatch, [beside], {"B22": locked, "B46": state}, "B46", "B22", "B90")
    assert kinds(f) == []


def test_a_finished_branch_whose_pull_request_was_closed_holds_nothing(tmp_path, monkeypatch):
    closed = dataclasses.replace(FINISHED, pr="closed_unmerged")
    f = _gathered(tmp_path, monkeypatch, [halted(200, "B46")], {"B22": closed, "B46": Build(state="halted", branch=True)}, "B46", "B22")
    assert kinds(f) == [("CLEAR", 200)]


# --- the workflow -----------------------------------------------------------------------------------------


def _carry_out() -> str:
    steps = yaml.safe_load((ROOT / ".github/workflows/v2-loop.yml").read_text())["jobs"]["chain"]["steps"]
    return next(s["run"] for s in steps if "HOLD)" in s.get("run", ""))


def test_the_workflow_posts_the_hold_without_naming_the_founder(tmp_path):
    body = re.search(r"^ *HOLD\)\n(.*?);;", _carry_out(), re.DOTALL | re.MULTILINE).group(1)
    (tmp_path / "gh").write_text('#!/bin/sh\nprintf "%s\\n" "$@" >> "$OUT"\n')
    (tmp_path / "gh").chmod(0o755)
    text = chain.plan(facts(pull(), **refused(0)))[0].text
    script = ('set -euo pipefail\nlog_step() { echo "log $1" >> "$OUT"; }\nR=o/r; pr=251; notice=review-held; '
              f'head={HEAD}; run_url=https://run; FOUNDER=vedantgautam1\ntext="$TEXT"\n' + body)
    out = tmp_path / "out"
    subprocess.run(["bash", "-c", script], check=True,
                   env={**os.environ, "PATH": f"{tmp_path}:{os.environ['PATH']}", "OUT": str(out), "TEXT": text})
    posted = out.read_text()
    assert text in posted and "@" not in posted and "log hold" in posted
    assert chain.notices_in([posted]) == HELD
