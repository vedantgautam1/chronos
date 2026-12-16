"""B05G: what the chain does next, decided by a pure function (Deliver 1)."""

from __future__ import annotations

import dataclasses
import json

import chain
import pytest
from chain import Facts, Pull, decide

HEAD = "a" * 40
GREEN = dict.fromkeys(chain.REQUIRED_CHECKS, "pass")


def pull(**over) -> Pull:
    base = {
        "number": 7, "build": "B10", "head": HEAD, "state": "needs_review", "ticks": 1,
        "ticks_allowed": 3, "checks": GREEN, "codex": "completed", "blocking": 0,
        "asked_since_head": True, "notices": frozenset(),
    }
    base.update(over)
    return Pull(**base)


def facts(**over) -> Facts:
    base = {"halt_open": False, "agent_build_active": False, "pulls": (pull(),)}
    base.update(over)
    return Facts(**base)


def checks(**states) -> dict:
    out = dict(GREEN)
    out.update({chain.REQUIRED_CHECKS[int(k[1:])]: v for k, v in states.items()})
    return out


# ------------------------------------------------------------- first match wins


def test_an_open_halt_stops_everything():
    step = decide(facts(halt_open=True, pulls=(pull(checks=checks(c0="fail")),)))
    assert step.kind == "NONE" and "halt" in step.reason


def test_a_running_agent_build_stops_everything_but_the_halt():
    step = decide(facts(agent_build_active=True, pulls=(pull(checks=checks(c0="fail")),)))
    assert step.kind == "NONE" and "in progress" in step.reason


def test_a_halted_build_is_notified_once_per_head():
    step = decide(facts(pulls=(pull(state="halted", checks=checks(c0="fail")),)))
    assert (step.kind, step.notice, step.pr, step.head) == ("NOTIFY", "halted", 7, HEAD)
    again = decide(facts(pulls=(pull(state="halted", notices=frozenset({f"halted:{HEAD}"})),)))
    assert again.kind == "NONE"


def test_pending_checks_wait():
    assert decide(facts(pulls=(pull(checks=checks(c2="pending")),))).kind == "NONE"


def test_a_missing_check_counts_as_pending():
    missing = {k: v for k, v in GREEN.items() if k != "lint"}
    assert decide(facts(pulls=(pull(checks=missing),))).kind == "NONE"


def test_a_failed_check_dispatches_fix_checks_within_ticks():
    step = decide(facts(pulls=(pull(checks=checks(c1="fail"), ticks=2),)))
    assert (step.kind, step.build, step.mode) == ("DISPATCH", "B10", "fix-checks")


def test_a_failed_check_with_ticks_used_up_notifies_once():
    step = decide(facts(pulls=(pull(checks=checks(c1="fail"), ticks=3),)))
    assert (step.kind, step.notice) == ("NOTIFY", "ticks-exhausted")
    seen = frozenset({f"ticks-exhausted:{HEAD}"})
    assert decide(facts(pulls=(pull(checks=checks(c1="fail"), ticks=3, notices=seen),))).kind == "NONE"


def test_a_pending_check_is_waited_for_even_beside_a_failed_one():
    """The spec's order: pending before failed. fix-checks (B05F) refuses while
    checks are still running, so dispatching it now would waste a run."""
    step = decide(facts(pulls=(pull(checks=checks(c0="pending", c1="fail")),)))
    assert step.kind == "NONE"


def test_an_open_p0_p1_dispatches_fix_review_within_ticks():
    step = decide(facts(pulls=(pull(blocking=2),)))
    assert (step.kind, step.mode) == ("DISPATCH", "fix-review")
    used = decide(facts(pulls=(pull(blocking=2, ticks=3),)))
    assert (used.kind, used.notice) == ("NOTIFY", "ticks-exhausted")


def test_a_clean_codex_review_labels_and_notifies_once():
    step = decide(facts())
    assert (step.kind, step.notice, step.pr) == ("LABEL", "ready-to-merge", 7)
    seen = frozenset({f"ready-to-merge:{HEAD}"})
    assert decide(facts(pulls=(pull(notices=seen),))).kind == "NONE"


def test_codex_not_asked_since_the_head_is_asked():
    step = decide(facts(pulls=(pull(codex="none", asked_since_head=False),)))
    assert (step.kind, step.pr) == ("REQUEST_REVIEW", 7)


def test_codex_asked_but_not_finished_waits():
    for state in ("none", "running"):
        assert decide(facts(pulls=(pull(codex=state, asked_since_head=True),))).kind == "NONE"


def test_a_running_codex_review_is_not_asked_again():
    assert decide(facts(pulls=(pull(codex="running", asked_since_head=False),))).kind == "NONE"


def test_findings_are_not_acted_on_until_the_checks_are_green():
    step = decide(facts(pulls=(pull(blocking=1, checks=checks(c3="pending")),)))
    assert step.kind == "NONE"


# ------------------------------------------------------- no open pull request


@pytest.mark.parametrize("kind", ["START_BUILD", "RESUME_BUILD"])
def test_no_pull_request_starts_what_next_action_names(kind):
    step = decide(facts(pulls=(), next_kind=kind, next_id="B11"))
    assert (step.kind, step.build, step.mode) == ("DISPATCH", "B11", "build")


@pytest.mark.parametrize("kind", ["WAIT_FOUNDER", "REVIEW", "MERGE", "HALT", "NONE", None])
def test_no_pull_request_and_nothing_startable_does_nothing(kind):
    step = decide(facts(pulls=(), next_kind=kind, next_id="B11", next_reason="why"))
    assert step.kind == "NONE"


def test_a_pull_request_that_is_waiting_lets_nothing_else_start():
    """One build at a time: a waiting pull request is not overtaken."""
    step = decide(facts(pulls=(pull(checks=checks(c0="pending")),), next_kind="START_BUILD", next_id="B11"))
    assert step.kind == "NONE"


def test_the_first_pull_request_with_something_to_do_wins():
    waiting = pull(number=5, build="B10", checks=checks(c0="pending"))
    red = pull(number=6, build="B12", checks=checks(c0="fail"))
    step = decide(facts(pulls=(waiting, red)))
    assert (step.build, step.pr) == ("B12", 6)


# ------------------------------------------------------------- reading GitHub


def test_codex_state_is_read_from_the_summary_comment():
    body = (
        '<!-- codex-review-state:v1 {"code_review":{"commit_sha":"%s","has_any_findings":false,'
        '"has_unresolved_findings":false,"status":"%s"},"security_review":{}} -->'
    )
    assert chain.codex_state([body % (HEAD, "completed")], HEAD) == "completed"
    assert chain.codex_state([body % (HEAD, "in_progress")], HEAD) == "running"
    assert chain.codex_state([body % ("b" * 40, "completed")], HEAD) == "none"
    assert chain.codex_state(["no state here"], HEAD) == "none"


def test_check_runs_are_reduced_to_pass_fail_pending_by_latest_run():
    runs = [
        {"id": 1, "name": "tests", "status": "completed", "conclusion": "failure"},
        {"id": 2, "name": "tests", "status": "completed", "conclusion": "success"},
        {"id": 3, "name": "lint", "status": "in_progress", "conclusion": None},
        {"id": 4, "name": "v1-oracle", "status": "completed", "conclusion": "cancelled"},
    ]
    got = chain.check_states(runs)
    assert got["tests"] == "pass" and got["lint"] == "pending" and got["v1-oracle"] == "fail"
    assert chain.REQUIRED_CHECKS[3] not in got


def test_notice_markers_are_read_back():
    body = "Ready.\n\n" + chain.marker("ready-to-merge", HEAD)
    assert chain.notices_in([body, "other"]) == frozenset({f"ready-to-merge:{HEAD}"})


def test_blocking_threads_are_unresolved_codex_p0_p1_only():
    def thread(resolved, login, sev):
        return {"isResolved": resolved, "comments": {"nodes": [
            {"author": {"login": login}, "body": f"**![{sev} Badge](x)** text"}]}}
    nodes = [
        thread(False, "chatgpt-codex-connector", "P1"),
        thread(False, "chatgpt-codex-connector", "P0"),
        thread(True, "chatgpt-codex-connector", "P0"),
        thread(False, "chatgpt-codex-connector", "P2"),
        thread(False, "someone", "P1"),
    ]
    assert chain.blocking_threads(nodes) == 2


# ------------------------------------------------------------------- the shape


def test_decide_does_no_io():
    import socket
    import subprocess

    def boom(*a, **k):  # pragma: no cover - raising is the point
        raise AssertionError("decide() must not do I/O")

    saved = [(m, n, getattr(m, n)) for m, n in ((subprocess, "run"), (subprocess, "Popen"), (socket, "socket"))]
    for module, name, _ in saved:
        setattr(module, name, boom)
    try:
        assert decide(facts()).kind == "LABEL"
    finally:
        for module, name, original in saved:
            setattr(module, name, original)


def test_steps_print_as_json_with_every_field():
    step = decide(facts(pulls=(pull(checks=checks(c1="fail")),)))
    assert set(step.as_dict()) == {f.name for f in dataclasses.fields(chain.Step)}
    assert step.as_dict()["kind"] in chain.STEP_KINDS


# ---------------------------------------------- review round 1 (Codex on #108)
# P1: only a review-ready status enters the review chain.


@pytest.mark.parametrize("state", ["building", None, "changes_requested"])
def test_a_pull_request_not_ready_for_review_is_never_asked_or_labelled(state):
    for codex, asked in (("completed", True), ("none", False)):
        step = decide(facts(pulls=(pull(state=state, codex=codex, asked_since_head=asked),)))
        assert step.kind not in ("LABEL", "REQUEST_REVIEW"), (state, codex, step)


def test_a_stale_building_pull_request_goes_back_through_next_action_resume():
    step = decide(facts(pulls=(pull(state="building"),), next_kind="RESUME_BUILD", next_id="B10",
                        next_reason="lock went stale part-built"))
    assert (step.kind, step.build, step.mode) == ("DISPATCH", "B10", "build")


def test_a_building_pull_request_that_next_action_would_not_resume_waits():
    for kind, bid in (("NONE", "B10"), ("RESUME_BUILD", "B11"), ("REVIEW", "B10")):
        step = decide(facts(pulls=(pull(state="building"),), next_kind=kind, next_id=bid))
        assert step.kind == "NONE", (kind, bid, step)


def test_a_building_pull_request_out_of_ticks_is_notified_once():
    step = decide(facts(pulls=(pull(state="building", ticks=3),), next_kind="HALT", next_id="B10"))
    assert (step.kind, step.notice) == ("NOTIFY", "ticks-exhausted")


def test_a_building_pull_request_with_red_checks_is_resumed_not_fixed():
    step = decide(facts(pulls=(pull(state="building", checks=checks(c0="fail")),),
                        next_kind="RESUME_BUILD", next_id="B10"))
    assert step.mode == "build"


# P1: the emergency stop is read by facts.halt_in_force (owner-only release).


def test_gather_reads_the_halt_from_timelines_not_open_issues(monkeypatch):
    released_by_someone_else = [{"number": 3, "timeline": [
        {"event": "labeled", "actor": {"login": "vedantgautam1"}},
        {"event": "closed", "actor": {"login": "the-automation"}},
    ]}]
    monkeypatch.setattr(chain.facts_mod, "_halt_issues", lambda api, repo, label: released_by_someone_else)

    def no_more(*args):  # pragma: no cover - reaching here is the failure
        raise AssertionError(f"gather read past a halt in force: gh {args}")

    monkeypatch.setattr(chain, "_gh", no_more)
    got = chain.gather(ladder=(), repo_dir=None, repo="o/r", owner="vedantgautam1")
    assert got.halt_open is True


def test_gather_lets_the_owner_release_the_halt(monkeypatch):
    released = [{"number": 3, "timeline": [
        {"event": "labeled", "actor": {"login": "someone"}},
        {"event": "closed", "actor": {"login": "vedantgautam1"}},
    ]}]
    monkeypatch.setattr(chain.facts_mod, "_halt_issues", lambda api, repo, label: released)
    assert chain.halt_from_timelines("o/r", "vedantgautam1") is False


# P2: every page of review threads is read, or nothing is declared.


def _thread(sev, resolved=False):
    return {"isResolved": resolved, "comments": {"nodes": [
        {"author": {"login": "chatgpt-codex-connector"}, "body": f"**![{sev} Badge](x)**"}]}}


def _page(nodes, cursor=None):
    return json.dumps({"data": {"repository": {"pullRequest": {"reviewThreads": {
        "nodes": nodes, "pageInfo": {"hasNextPage": cursor is not None, "endCursor": cursor}}}}}})


def test_review_threads_are_read_to_the_last_page(monkeypatch):
    pages = {"": _page([_thread("P2", resolved=True)] * 100, "c1"), "c1": _page([_thread("P1")])}
    seen = []

    def gh(*args):
        after = next((a.split("=", 1)[1] for a in args if a.startswith("after=")), "")
        seen.append(after)
        return pages[after]

    monkeypatch.setattr(chain, "_gh", gh)
    nodes = chain.review_threads("o/r", 7)
    assert seen == ["", "c1"] and len(nodes) == 101 and chain.blocking_threads(nodes) == 1


def test_an_incomplete_thread_read_refuses_instead_of_guessing(monkeypatch):
    monkeypatch.setattr(chain, "_gh", lambda *a: _page([], "again"))
    with pytest.raises(chain.ChainError, match="review threads"):
        chain.review_threads("o/r", 7)
