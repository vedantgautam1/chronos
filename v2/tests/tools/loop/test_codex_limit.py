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
