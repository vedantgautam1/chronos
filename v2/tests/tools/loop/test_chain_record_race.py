"""B05R known answers 1-2: the merge-record retry waits an hour and reads the live status.

B05N's retry recorded B05L's merge a second time (#140, #142): a v2-loop run's
checkout still said ``needs_review`` 40 seconds after the record had merged.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

import chain
import pytest
from chain import Facts, Merged, decide

SHA = "b" * 40
NOW = datetime(2026, 12, 21, 12, 0, tzinfo=UTC)


def merged_ago(minutes, status="needs_review"):
    at = (NOW - timedelta(minutes=minutes)).isoformat().replace("+00:00", "Z")
    return Merged(number=147, build="B05S", merge_sha=SHA, merged_at=at, status=status)


def facts(*merges):
    return Facts(halt_open=False, agent_build_active=False, pulls=(), merged=merges, now=NOW)


@pytest.mark.parametrize(("minutes", "kind"), [(11, "NONE"), (61, "RECORD"), (60, "RECORD")])
def test_a_merge_younger_than_an_hour_is_left_alone(minutes, kind):
    assert chain.RECORD_GRACE_MINUTES == 60
    assert decide(facts(merged_ago(minutes))).kind == kind


def test_a_young_merge_whose_retry_was_asked_is_not_reported_either():
    young = Merged(number=147, build="B05S", merge_sha=SHA, merged_at=merged_ago(11).merged_at,
                   status="needs_review", notices=frozenset({f"record-asked:{SHA}"}))
    assert decide(facts(young)).kind == "NONE"


# ------------------------------------------------------------------ the live status


def closed(number=147, ref="claude/b05s", merged_at="2026-12-21T02:14:00Z"):
    return {"number": number, "merged_at": merged_at, "merge_commit_sha": SHA,
            "head": {"ref": ref, "repo": {"full_name": "o/r"}}, "base": {"ref": "v2-build"}}


@pytest.fixture
def checkout(tmp_path, monkeypatch):
    status = tmp_path / "docs/v2/build/status"
    status.mkdir(parents=True)
    (status / "B05S.json").write_text(json.dumps({"build": "B05S", "state": "needs_review"}))
    monkeypatch.setattr(chain, "_items", lambda repo, path: [closed()] if path.startswith("pulls") else [])
    return tmp_path


def test_the_live_status_wins_over_the_checkout(checkout):
    asked = []

    def live(repo, build):
        asked.append((repo, build))
        return "merged"

    (got,) = chain.merged_unrecorded("o/r", checkout, [], NOW, read_status=live)
    assert asked == [("o/r", "B05S")]
    assert got.status == "merged"
    assert decide(Facts(halt_open=False, agent_build_active=False, pulls=(), merged=(got,),
                        now=NOW)).kind == "NONE"


def test_a_failed_live_read_is_a_chain_error(checkout):
    def broken(repo, build):
        raise chain.ChainError("gh api contents failed: HTTP 502")

    with pytest.raises(chain.ChainError):
        chain.merged_unrecorded("o/r", checkout, [], NOW, read_status=broken)


def test_the_api_reader_asks_v2_build_for_the_status_file(monkeypatch):
    calls = []

    def gh(*args):
        calls.append(args)
        return json.dumps({"build": "B05S", "state": "merged"})

    monkeypatch.setattr(chain, "_gh", gh)
    assert chain.live_status("o/r", "B05S") == "merged"
    assert any("repos/o/r/contents/docs/v2/build/status/B05S.json?ref=v2-build" in a for a in calls[0])
