"""B05H: the auto-merge switch in chain.py (Deliver 1, check 1).

``test_chain.py`` is B05G's and frozen, so B05H's tests live here (spec
amended 15 Dec).
"""

from __future__ import annotations

from pathlib import Path

import chain
import pytest
from chain import Facts, Pull, decide, merge_blocker

HEAD = "a" * 40
GREEN = dict.fromkeys(chain.REQUIRED_CHECKS, "pass")
CODEOWNERS = (Path(__file__).resolve().parents[4] / ".github/CODEOWNERS").read_text()


def pull(**over) -> Pull:
    base = {
        "number": 7, "build": "B10", "head": HEAD, "state": "needs_review", "ticks": 1,
        "ticks_allowed": 3, "checks": GREEN, "codex": "completed", "blocking": 0,
        "asked_since_head": True, "notices": frozenset(), "size": "M", "codex_comments": 0,
        "files": ("v2/src/chronos2/trials/ids.py", "v2/tests/trials/test_ids.py",
                  "docs/v2/build/status/B10.json", "docs/v2/build/reports/B10.md"),
    }
    base.update(over)
    return Pull(**base)


def facts(*pulls: Pull, **over) -> Facts:
    base = {"halt_open": False, "agent_build_active": False, "pulls": pulls or (pull(),),
            "auto_merge": True, "codeowners": CODEOWNERS}
    base.update(over)
    return Facts(**base)


def test_switch_off_labels():
    step = decide(facts(auto_merge=False))
    assert (step.kind, step.notice) == ("LABEL", "ready-to-merge")


def test_the_switch_is_off_by_default():
    step = decide(Facts(halt_open=False, agent_build_active=False, pulls=(pull(),), codeowners=CODEOWNERS))
    assert step.kind == "LABEL"


def test_switch_on_with_every_condition_met_merges():
    step = decide(facts())
    assert (step.kind, step.pr, step.head, step.notice) == ("MERGE", 7, HEAD, "merged-automatically")
    assert merge_blocker(pull(), facts()) is None


@pytest.mark.parametrize(
    ("over", "named"),
    [
        ({"checks": {**GREEN, "lint": "fail"}}, "required checks"),
        ({"checks": {**GREEN, "tests": "pending"}}, "required checks"),
        ({"codex": "running"}, "Codex"),
        ({"codex": "none", "asked_since_head": True}, "Codex"),
        ({"blocking": 1}, "Codex"),  # B04A (V2-D57): a P2/P3 comment no longer blocks; a P0/P1 does (same test id)
        ({"size": "L"}, "size"),
        ({"size": ""}, "size"),
        ({"files": ("v2/src/chronos2/x.py", ".github/workflows/v2.yml")}, "founder-owned"),
    ],
)
def test_each_condition_failing_on_its_own_is_named(over, named):
    blocker = merge_blocker(pull(**over), facts())
    assert blocker is not None and named in blocker, blocker


# B04A (V2-D57): {"codex_comments": 1} merges now; an existing test changed without "Easier to pass: no" labels.
@pytest.mark.parametrize("over", [{"modified_tests": ("v2/tests/trials/test_ids.py",)}, {"size": "L"},
                                  {"files": (".github/CODEOWNERS",)}])
def test_a_failing_condition_labels_and_names_it_in_the_notice(over):
    step = decide(facts(pull(**over)))
    assert (step.kind, step.notice) == ("LABEL", "ready-to-merge")
    assert "not merged automatically" in step.reason


def test_red_checks_never_merge_even_with_the_switch_on():
    step = decide(facts(pull(checks={**GREEN, "lint": "fail"})))
    assert step.kind == "DISPATCH" and step.mode == "fix-checks"


def test_a_p3_only_codex_comment_labels():
    # B04A (V2-D57): P2/P3 findings never hold a pull request. A P3-only comment now
    # merges, and the finding travels with the MERGE step to be logged.
    finding = "Codex P3 v2/config/venues/x.yaml:3 typo in the fee table's comment"
    step = decide(facts(pull(codex_comments=1, blocking=0, minor=(finding,))))
    assert step.kind == "MERGE" and step.minor == (finding,)


def test_a_codex_review_of_an_older_commit_labels_not_merges():
    # codex_state reports "none" when the latest review names another commit.
    body = '<!-- codex-review-state:v1 {"code_review":{"commit_sha":"%s","status":"completed"}} -->' % ("b" * 40)
    assert chain.codex_state([body], HEAD) == "none"
    assert merge_blocker(pull(codex="none"), facts()) is not None


def test_codex_comments_are_counted_on_the_head_commit_only():
    comments = [
        {"user": {"login": "chatgpt-codex-connector[bot]"}, "original_commit_id": HEAD, "body": "**![P3 Badge](x)**"},
        {"user": {"login": "chatgpt-codex-connector[bot]"}, "original_commit_id": "b" * 40, "body": "old"},
        {"user": {"login": "vedantgautam1"}, "original_commit_id": HEAD, "body": "mine"},
    ]
    assert chain.codex_comments_on(comments, HEAD) == 1


@pytest.mark.parametrize(
    ("path", "owned"),
    [
        (".github/workflows/v2-loop.yml", True),
        (".github/CODEOWNERS", True),
        ("v2/src/chronos2/stats/core.py", False),
        ("v2/tests/stats/test_core.py", False),
        ("docs/v2/build/status/B10.json", False),
        ("v2/pyproject.toml", True),
        ("v2/src/chronos2/fixtures/touchstones/a.json", True),
        ("CLAUDE.md", True),
        ("v2/CLAUDE.md", True),
        ("docs/v2/build/specs/B10-trial-ontology.md", True),
    ],
)
def test_founder_owned_is_the_last_matching_codeowners_line(path, owned):
    blocker = merge_blocker(pull(files=(path,)), facts())
    assert (blocker is not None) is owned, (path, blocker)


def test_an_unreadable_file_list_labels():
    assert "founder-owned" in merge_blocker(pull(files=None), facts())
    assert decide(facts(pull(files=None))).kind == "LABEL"


def test_an_unreadable_codeowners_labels():
    assert merge_blocker(pull(), facts(codeowners=None)) is not None


def test_auto_merge_reads_exactly_on():
    for value, want in (("on", True), ("ON", False), ("true", False), ("", False), (" on", False)):
        assert chain.switch_on(value) is want, value


def test_a_merge_notice_already_sent_is_not_sent_again():
    step = decide(facts(pull(notices=frozenset({f"merged-automatically:{HEAD}"}))))
    assert step.kind == "NONE"
