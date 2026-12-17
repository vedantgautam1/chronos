"""B05N: a merge record that never happened is retried once, then reported.

Codex's P2 on #95: a v2-record-merge run that is cancelled, times out or fails
leaves the build's status ``needs_review`` on v2-build, and nothing retried it.
``decide`` stays a pure function of the facts; ``merged_unrecorded`` is read
here with a canned ``gh``.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime

import chain
import pytest
from chain import Facts, Merged, Pull, decide

SHA_A = "a" * 40
SHA_B = "b" * 40
HEAD = "c" * 40
NOW = datetime(2026, 12, 17, 12, 0, tzinfo=UTC)
GREEN = dict.fromkeys(chain.REQUIRED_CHECKS, "pass")


def merged(number=121, build="B08", sha=SHA_A, at="2026-12-16T23:09:32Z", status="needs_review", **kw):
    return Merged(number=number, build=build, merge_sha=sha, merged_at=at, status=status, **kw)


def facts(*merges, **kw):
    kw.setdefault("halt_open", False)
    kw.setdefault("agent_build_active", False)
    kw.setdefault("pulls", ())
    return Facts(merged=merges, **kw)


def pull(**kw):
    return Pull(**{"number": 7, "build": "B10", "head": HEAD, "state": "needs_review", "ticks": 1,
                   "ticks_allowed": 3, "checks": GREEN, "codex": "none", "blocking": 0,
                   "asked_since_head": False, "notices": frozenset(), **kw})


# ------------------------------------------------------------------ decide


def test_an_unrecorded_merge_is_recorded():
    step = decide(facts(merged()))
    assert (step.kind, step.build, step.pr, step.head, step.notice) == ("RECORD", "B08", 121, SHA_A, "record-asked")
    assert "RECORD" in chain.STEP_KINDS


def test_after_one_retry_the_founder_is_told_once_then_nothing():
    asked = merged(notices=frozenset({f"record-asked:{SHA_A}"}))
    step = decide(facts(asked))
    assert (step.kind, step.notice, step.pr, step.head) == ("NOTIFY", "record-failed", 121, SHA_A)
    assert "B08" in step.text and "#121" in step.text and "rule 6" in step.text
    told = merged(notices=frozenset({f"record-asked:{SHA_A}", f"record-failed:{SHA_A}"}))
    assert decide(facts(told)).kind == "NONE"


def test_an_open_record_pull_request_means_no_retry():
    assert decide(facts(merged(record_pr_open=True))).kind == "NONE"


def test_an_active_record_run_means_no_retry():
    assert decide(facts(merged(), record_run_active=True)).kind == "NONE"


def test_a_recorded_build_is_left_alone():
    assert decide(facts(merged(status="merged"))).kind == "NONE"


def test_the_older_merge_comes_first():
    newer = merged(number=128, build="B05M", sha=SHA_B, at="2026-12-17T01:00:33Z")
    older = merged()
    assert decide(facts(newer, older)).pr == 121


def test_an_exhausted_merge_does_not_block_the_next():
    told = merged(notices=frozenset({f"record-asked:{SHA_A}", f"record-failed:{SHA_A}"}))
    newer = merged(number=128, build="B05M", sha=SHA_B, at="2026-12-17T01:00:33Z")
    step = decide(facts(told, newer))
    assert (step.kind, step.pr) == ("RECORD", 128)


def test_the_emergency_stop_comes_first():
    assert decide(facts(merged(), halt_open=True)).kind == "NONE"


def test_the_record_comes_before_a_build_pull_request_and_a_running_build():
    failing = pull(checks={**GREEN, "tests": "fail"})
    assert decide(facts(merged(), pulls=(failing,))).kind == "RECORD"
    assert decide(facts(merged(), agent_build_active=True)).kind == "RECORD"


def test_with_nothing_unrecorded_the_chain_is_unchanged():
    failing = pull(checks={**GREEN, "tests": "fail"})
    assert decide(facts(pulls=(failing,))) == decide(Facts(halt_open=False, agent_build_active=False,
                                                           pulls=(failing,)))


# ------------------------------------------------------------------ reading


def closed(number, ref, merged_at, repo="o/r", sha=None):
    return {"number": number, "merged_at": merged_at, "merge_commit_sha": sha or f"{number:040d}",
            "head": {"ref": ref, "repo": {"full_name": repo} if repo else None}, "base": {"ref": "v2-build"}}


@pytest.fixture
def repo_dir(tmp_path):
    status = tmp_path / "docs/v2/build/status"
    status.mkdir(parents=True)
    for build, state in (("B08", "needs_review"), ("B05M", "merged"), ("B11", "needs_review"),
                         ("B12", "needs_review"), ("B13", "needs_review")):
        (status / f"{build}.json").write_text(json.dumps({"build": build, "state": state}))
    return tmp_path


def test_only_recent_claude_merges_from_this_repository_are_read(monkeypatch, repo_dir):
    pulls = [
        closed(121, "claude/b08", "2026-12-16T23:09:32Z"),
        closed(128, "claude/b05m", "2026-12-17T01:00:33Z"),           # recorded
        closed(90, "claude/b11", "2026-12-01T10:00:00Z"),             # older than 7 days
        closed(91, "claude/b12", None),                               # closed unmerged
        closed(92, "claude/b13", "2026-12-16T10:00:00Z", repo="x/fork"),
        closed(93, "spec/b13-thing", "2026-12-16T10:00:00Z"),
        closed(94, "claude/b13", "2026-12-16T10:00:00Z", repo=None),   # deleted fork
    ]
    comments = [
        {"user": {"login": "github-actions[bot]"}, "body": f"x <!-- chronos-chain:record-asked:{'0' * 37}121 -->"},
        {"user": {"login": "someone"}, "body": f"<!-- chronos-chain:record-failed:{'0' * 37}121 -->"},
    ]

    def items(repo, path):
        if path.startswith("pulls?state=closed"):
            return pulls
        assert path.startswith("issues/121/comments"), path
        return comments

    monkeypatch.setattr(chain, "_items", items)
    open_pulls = [{"number": 133, "head": {"ref": "doc/b05m-merged", "repo": {"full_name": "o/r"}}}]
    got = chain.merged_unrecorded("o/r", repo_dir, open_pulls, NOW)
    assert [(m.number, m.build, m.status) for m in got] == [(121, "B08", "needs_review"), (128, "B05M", "merged")]
    b08 = got[0]
    assert b08.merge_sha == "0" * 37 + "121" and not b08.record_pr_open
    assert b08.notices == frozenset({f"record-asked:{'0' * 37}121"})   # only the bot's marker counts


def test_an_open_record_pull_request_is_seen(monkeypatch, repo_dir):
    monkeypatch.setattr(chain, "_items", lambda repo, path: [closed(121, "claude/b08", "2026-12-16T23:09:32Z")]
                        if path.startswith("pulls") else [])
    open_pulls = [{"number": 125, "head": {"ref": "doc/b08-merged", "repo": {"full_name": "o/r"}}}]
    (got,) = chain.merged_unrecorded("o/r", repo_dir, open_pulls, NOW)
    assert got.record_pr_open
