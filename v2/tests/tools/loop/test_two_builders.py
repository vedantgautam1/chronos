"""B05L: two builders on the ladder (Claude and Codex), one build in flight
each; two builders' builds never share a path; the reviewer is always the
other vendor. ``decide`` in both scripts stays a pure function of its inputs.
"""

from __future__ import annotations

import itertools
import json
from datetime import UTC, datetime
from pathlib import Path

import chain
import ladder as ladder_mod
import pytest
from chain import Facts as ChainFacts
from chain import Pull
from facts import Build, Facts
from next_action import LoopError, decide

NOW = datetime(2026, 12, 17, 12, 0, tzinfo=UTC)
HEAD = "d" * 40
GREEN = dict.fromkeys(chain.REQUIRED_CHECKS, "pass")
HEADER = """\
version: "1"
build_branch: v2-build
branch_prefix: claude/
claim_hours: 2
max_review_rounds: 2
halt_label: chronos-halt
ladder:
"""


def write_ladder(tmp: Path, rows: list[dict]) -> Path:
    """A ladder at tmp/LADDER.yaml, with one spec per row under tmp/specs."""
    (tmp / "specs").mkdir(exist_ok=True)
    lines = [HEADER]
    for r in rows:
        touches = "\n".join(f"  - {t}" for t in r.get("touches", ["v2/src/x.py"]))
        (tmp / "specs" / f"{r['id']}.md").write_text(
            f"```yaml\nid: {r['id']}\ntouches:\n{touches}\n```\n\n# {r['id']}\n")
        extra = f", builder: {r['builder']}" if "builder" in r else ""
        needs = ", ".join(r.get("needs", []))
        lines.append(f'  - {{id: {r["id"]}, title: "t", phase: 1, size: S, model: opus, who: loop, ticks: 2, '
                     f'needs: [{needs}], spec: specs/{r["id"]}.md{extra}}}\n')
    path = tmp / "LADDER.yaml"
    path.write_text("".join(lines))
    return path


def load(tmp, rows):
    return ladder_mod.load(write_ladder(tmp, rows), spec_root=tmp)


FLIGHT = Build(state="building", ticks=1, branch=True)


# ------------------------------------------------------------------ the ladder


def test_the_builder_field(tmp_path):
    lad = load(tmp_path, [{"id": "B90", "builder": "codex"}, {"id": "B91"}])
    assert [e.builder for e in lad] == ["codex", "claude"]
    assert ladder_mod.BUILDERS == ("claude", "codex")


def test_an_unknown_builder_is_refused(tmp_path):
    with pytest.raises(ladder_mod.LadderError, match="allowed"):
        load(tmp_path, [{"id": "B90", "builder": "gpt"}])


def test_touches_are_read_from_the_spec_only_with_a_spec_root(tmp_path):
    lad = load(tmp_path, [{"id": "B90", "touches": ["v2/src/a/**", "docs/v2/CHANGELOG.md"]}])
    assert lad.get("B90").touches == ("v2/src/a/**", "docs/v2/CHANGELOG.md")
    assert ladder_mod.load(tmp_path / "LADDER.yaml").get("B90").touches == ()


def test_the_real_ladder_is_all_claude_for_now():
    # B05Q (spec amendment #151): "for now" ended with Codex's runner. The name stays, so the
    # earlier-tests job still collects it. Every build is Claude's or Codex's, and a Codex
    # build always runs unattended: the founder's builds stay Claude's.
    root = Path(__file__).parents[4] / "docs/v2/build"
    lad = ladder_mod.load(root / "LADDER.yaml", spec_root=root)
    builds = [e for e in lad if not e.gate]
    assert {e.builder for e in builds} <= {"claude", "codex"}
    assert all(e.who == "loop" for e in builds if e.builder == "codex")


# ------------------------------------------------------------------ next_action


def two(tmp, a_touches=("v2/src/a.py",), b_touches=("v2/src/b.py",)):
    return load(tmp, [{"id": "B90", "touches": list(a_touches)},
                      {"id": "B91", "builder": "codex", "touches": list(b_touches)}])


def test_each_builder_starts_its_own(tmp_path):
    lad = two(tmp_path)
    assert (decide(lad, Facts(), NOW).kind, decide(lad, Facts(), NOW).id) == ("START_BUILD", "B90")
    got = decide(lad, Facts(), NOW, builder="codex")
    assert (got.kind, got.id) == ("START_BUILD", "B91")


def test_one_in_flight_per_builder(tmp_path):
    lad = two(tmp_path)
    facts = Facts(builds={"B90": FLIGHT})
    got = decide(lad, facts, NOW, builder="codex")
    assert (got.kind, got.id) == ("START_BUILD", "B91")
    assert decide(lad, Facts(builds={"B91": FLIGHT}), NOW).id == "B90"


@pytest.mark.parametrize(("a", "b"), [
    (["v2/src/x/**"], ["v2/src/x/**"]),            # the same pattern
    (["v2/src/x/a.py"], ["v2/src/x/**"]),          # a pattern matching the other's literal path
    (["v2/src/x/**"], ["v2/src/x/deep/b.py"]),
])
def test_shared_paths_wait(tmp_path, a, b):
    lad = two(tmp_path, a, b)
    got = decide(lad, Facts(builds={"B90": FLIGHT}), NOW, builder="codex")
    assert got.kind == "NONE" and "it touches what B90 (claude) touches" in got.reason
    back = decide(lad, Facts(builds={"B91": FLIGHT}), NOW)
    assert back.kind == "NONE" and "it touches what B91 (codex) touches" in back.reason


def test_the_record_files_do_not_count(tmp_path):
    shared = ["docs/v2/CHANGELOG.md", "docs/v2/build/LEDGER.md", "docs/v2/build/status/**",
              "docs/v2/build/reports/B90.md"]
    lad = two(tmp_path, ["v2/src/a.py", *shared], ["v2/src/b.py", "docs/v2/build/reports/**", *shared[:3]])
    got = decide(lad, Facts(builds={"B90": FLIGHT}), NOW, builder="codex")
    assert (got.kind, got.id) == ("START_BUILD", "B91")


def test_two_claude_builds_in_flight_is_still_an_error(tmp_path):
    lad = load(tmp_path, [{"id": "B90"}, {"id": "B91"}])
    with pytest.raises(LoopError):
        decide(lad, Facts(builds={"B90": FLIGHT, "B91": FLIGHT}), NOW)


def test_needs_cross_builders(tmp_path):
    lad = load(tmp_path, [{"id": "B90", "builder": "codex"}, {"id": "B91", "needs": ["B90"]}])
    assert decide(lad, Facts(), NOW).kind == "NONE"
    got = decide(lad, Facts(builds={"B90": Build(state="merged", done=True)}), NOW)
    assert (got.kind, got.id) == ("START_BUILD", "B91")


def test_a_codex_build_is_never_resumed_or_reviewed_for_claude(tmp_path):
    lad = load(tmp_path, [{"id": "B90", "builder": "codex"}])
    for build in (FLIGHT, Build(state="needs_review", ticks=1, branch=True, pr="open", checks="green")):
        got = decide(lad, Facts(builds={"B90": build}), NOW)
        assert got.id != "B90" or got.kind in ("NONE", "WAIT_FOUNDER"), got


# ------------------------------------------------------------------ chain


def pull(builder="claude", **kw):
    return Pull(**{"number": 9, "build": "B91", "head": HEAD, "state": "needs_review", "ticks": 1,
                   "ticks_allowed": 2, "checks": GREEN, "codex": "none", "blocking": 0,
                   "asked_since_head": False, "notices": frozenset(), "builder": builder, **kw})


def cfacts(*pulls, **kw):
    return ChainFacts(halt_open=False, agent_build_active=False, pulls=pulls, **kw)


def test_a_codex_pull_with_a_failed_check_gets_no_fix_round():
    step = chain.decide(cfacts(pull("codex", checks={**GREEN, "tests": "fail"})))
    assert step.kind == "NONE"


def test_a_green_codex_pull_is_not_sent_to_codex():
    # B05P (spec amendment #141): it now gets the Claude review; still never Codex's.
    step = chain.decide(cfacts(pull("codex")))
    assert (step.kind, step.mode) == ("DISPATCH", "review")
    assert step.kind != "REQUEST_REVIEW"


def test_a_claude_pull_is_unchanged():
    assert chain.decide(cfacts(pull())).kind == "REQUEST_REVIEW"
    assert chain.decide(cfacts(pull())) == chain.decide(cfacts(pull(builder="claude")))


def test_a_codex_build_in_progress_is_never_dispatched():
    step = chain.decide(cfacts(pull("codex", state="building"), next_kind="RESUME_BUILD", next_id="B91"))
    assert step.kind == "NONE"


def test_an_open_codex_pull_does_not_stop_the_claude_start():
    # B05P (spec amendment #141): a Codex-built pull request already waiting on its Claude review.
    waiting = pull("codex", notices=frozenset({f"review-asked:{HEAD}"}))
    step = chain.decide(cfacts(waiting, next_kind="START_BUILD", next_id="B90", next_reason="next"))
    assert (step.kind, step.build, step.mode) == ("DISPATCH", "B90", "build")
    blocked = chain.decide(cfacts(pull(checks={**GREEN, "tests": "pending"}), next_kind="START_BUILD",
                                  next_id="B90"))
    assert blocked.kind == "NONE"


def test_the_reviewer_is_always_the_other_vendor():
    # B05P (spec amendment #141): the walk gains the Claude review states.
    walk = itertools.product(("claude", "codex"), ("needs_review", "building"), ("pass", "fail", "pending"),
                             ("none", "running", "completed"), (0, 1), (False, True), (False, True),
                             ("none", "completed", "blocking=1"), (0, 1))
    for builder, state, check, codex, blocking, asked, auto, review, review_blocking in walk:
        p = pull(builder, state=state, checks={**GREEN, "tests": check}, codex=codex, blocking=blocking,
                 asked_since_head=asked, size="S", files=("v2/src/x.py",), claude_review=review,
                 claude_blocking=review_blocking)
        step = chain.decide(cfacts(p, auto_merge=auto, codeowners="", next_kind="RESUME_BUILD", next_id="B91"))
        if builder == "codex":
            assert step.kind != "REQUEST_REVIEW", (builder, state, check, codex, step)
            assert step.kind != "DISPATCH" or step.mode == "review", step
            if step.kind in ("LABEL", "MERGE"):
                assert review != "none" and not review_blocking, "only a clean Claude review clears a Codex-built pull"
        else:
            assert step.mode != "review", step


def test_the_pull_builder_comes_from_the_ladder(tmp_path, monkeypatch):
    lad = load(tmp_path, [{"id": "B91", "builder": "codex"}])

    def gh(*args):
        path = next(a for a in args if a.startswith("repos/") or a == "graphql")
        if path == "graphql":
            return json.dumps({"data": {"repository": {"pullRequest": {"reviewThreads": {
                "nodes": [], "pageInfo": {"hasNextPage": False, "endCursor": None}}}}}})
        if "/contents/" in path:
            return json.dumps({"state": "needs_review", "ticks": 1})
        if path.endswith("check-runs?per_page=100"):
            return json.dumps({"check_runs": []})
        return json.dumps({"commit": {"committer": {"date": "2026-12-17T10:00:00Z"}}})

    monkeypatch.setattr(chain, "_gh", gh)
    monkeypatch.setattr(chain, "_items", lambda repo, path: [])
    pr = {"number": 9, "head": {"sha": HEAD, "ref": "claude/b91", "repo": {"full_name": "o/r"}}}
    assert chain._pull("o/r", pr, lad.get("B91")).builder == "codex"
