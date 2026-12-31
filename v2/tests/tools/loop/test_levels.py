"""B04A Deliver 6: the level script, its hard path rules and the decision log (V2-D57)."""

from __future__ import annotations

import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import levels
import pytest
from levels import Level, easier_to_pass, effective_level, level_of

pytestmark = pytest.mark.usefixtures("bare_repositories_allowed")

ROOT = Path(__file__).resolve().parents[4]


def pull(*paths, **over):
    return {"kind": "pull", "paths": paths, "base": "v2-build", **over}


# --- the spec's known answers -------------------------------------------------------


@pytest.mark.parametrize(("item", "n"), [
    (pull("v2/src/chronos2/stats/x.py"), 3),                    # statistics is a hard rule (V2-D68)
    (pull("v2/config/protected/validation.yaml"), 3),
    (pull(".github/workflows/x.yml"), 3),
    (pull("v2/tests/tools/loop/test_x.py"), 3),
    (pull("docs/v2/build/reports/B18.md"), 2),                   # a build
    (pull("docs/v2/build/reports/B18.md", record=True), 1),      # a record pull request
    ({"kind": "halt", "paths": (), "options": ("Review: record the overrun", "Spec change: split it")}, 2),
    ({"kind": "finding", "severity": "P3", "paths": ("v2/config/venues/x.yaml",)}, 3),
    (pull("v2/src/chronos2/stats/x.py", base="main"), 3),
    ({"kind": "mystery", "paths": ()}, 3),
])
def test_the_known_answers(item, n):
    assert level_of(item).n == n, level_of(item)


@pytest.mark.parametrize(("path", "reason"), [
    ("v2/config/protected/risk.yaml", "3c"),
    ("v2/src/chronos2/core/protected.py", "3c"),
    ("v2/src/chronos2/fixtures/touchstones/t1.json", "3c"),
    ("v2/src/chronos2/oceanus/instruments.py", "3c"),
    ("v2/src/chronos2/oceanus/door.py", "3c"),                   # the founder, 26 Dec
    ("v2/tools/loop/chain.py", "3e"),
    ("v2/tools/loop/level3.yaml", "3e"),
    ("v2/tests/tools/guards/test_x.py", "3e"),
    ("v2/tools/guards/checks.py", "3e"),
    (".github/CODEOWNERS", "3e"),
    ("CODEOWNERS", "3e"),
    ("CLAUDE.md", "3e"),
    ("v2/CLAUDE.md", "3e"),
    ("AGENTS.md", "3e"),
    (".claude/agents/chronos-reviewer.md", "3e"),
    ("docs/v2/CHRONOS_V2.md", "3e"),
    (".claude/agents/chronos-builder-opus.md", "3e"),
    ("docs/v2/build/HANDBOOK.md", "3e"),
    ("docs/v2/build/specs/README.md", "3e"),
    ("docs/v2/build/gates/G2.md", "3f"),
    ("v2/pyproject.toml", "3b"),
    ("v2/uv.lock", "3b"),
    ("pyproject.toml", "3b"),
    ("uv.lock", "3b"),
])
def test_each_hard_path_rule_makes_level_3_with_its_reason(path, reason):
    got = level_of(pull(path))
    assert got.n == 3 and got.hard and got.reasons[0].startswith(f"{reason}: {path}")


@pytest.mark.parametrize("path", [
    "v2/src/chronos2/research/x.py", "v2/src/chronos2/oceanus/loaders/bitstamp_minute.py",
    "v2/src/chronos2/moirai/x.py", "v2/tests/stats/test_x.py", "docs/v2/COMPONENTS.md",
    "docs/v2/build/specs/B30-x.md", "docs/v2/CHANGELOG.md",
])
def test_statistics_costs_data_and_architecture_paths_are_not_hard_rules(path):
    assert level_of(pull(path)).n == 2


def test_there_is_no_word_list():
    """The founder's test: B10's and B11's "limit of 400 lines" are not level 3; nor is a halt's text."""
    halt = {"kind": "halt", "paths": (), "reason": "the 400-line limit of B10 was passed; risk limit; seal"}
    assert level_of(halt).n == 2
    assert "words" not in levels.LIST_FILE.read_text().split("hard_paths:")[1]


def test_a_halts_level_comes_from_the_option_not_the_build():
    """A size halt on a data loader build is 2 to answer; an option that edits a protected file is 3."""
    assert level_of({"kind": "halt", "paths": ("v2/src/chronos2/oceanus/loaders/x.py",)}).n == 2
    assert level_of({"kind": "halt", "paths": ("v2/config/protected/validation.yaml",)}).n == 3


# --- the review question ------------------------------------------------------------


@pytest.mark.parametrize(("text", "want"), [
    ("Easier to pass: no", "no"),
    ("easier to pass: Unsure", "unsure"),
    ("Summary.\n\n**Easier to pass: yes** because the threshold moved", "yes"),
    ("Does this make it easier to pass? ...\nEasier to pass: no", "no"),
    ("nothing about it", None),
    ("", None),
    (None, None),
])
def test_easier_to_pass(text, want):
    assert easier_to_pass(text) == want


@pytest.mark.parametrize(("review", "n"), [("Easier to pass: no", 2), ("Easier to pass: yes", 3),
                                            ("Easier to pass: unsure", 3), ("", 3)])
def test_a_spec_change_needs_the_review_question_and_a_missing_answer_is_unsure(review, n):
    assert level_of({"kind": "spec", "paths": ("docs/v2/build/specs/B30-x.md",), "review": review}).n == n


def test_a_build_that_changes_an_existing_test_needs_no_from_the_review():
    item = pull("v2/tests/stats/test_x.py", needs_review_question=True)
    assert level_of({**item, "review": "Easier to pass: no"}).n == 2
    assert level_of(item).n == 3


# --- effective_level ------------------------------------------------------------------


def test_effective_level_known_answers():
    assert effective_level(3, 1, "x", hard=True) == 3
    assert effective_level(2, 1, "", hard=False) == 2
    assert effective_level(2, 1, "record only", hard=False) == 1
    assert effective_level(1, 3, "x", hard=False) == 3
    assert effective_level(2, 1, "x", hard=False, easier="yes") == 3
    assert effective_level(2, 1, "x", hard=False, easier="unsure") == 3
    assert effective_level(2, None) == 2


# --- the list is founder-owned twice ----------------------------------------------------


def test_the_list_is_in_the_guards_founder_owned_paths():
    guards = str(ROOT / "v2/tools/guards")
    sys.path.insert(0, guards)
    try:
        import checks
        from gitrepo import matches
    finally:
        sys.path.remove(guards)
    for path in ("v2/tools/loop/level3.yaml", "v2/tools/loop/levels.py"):
        assert any(matches(p, path) for p in checks.FOUNDER_OWNED), path


def test_the_list_has_an_owner_in_codeowners():
    import chain

    rules = chain.codeowners.CodeOwners((ROOT / ".github/CODEOWNERS").read_text())
    assert rules.owners_of("v2/tools/loop/level3.yaml") and rules.owners_of("v2/tools/loop/levels.py")


def test_an_unreadable_list_is_an_error_never_level_1(tmp_path):
    bad = tmp_path / "level3.yaml"
    bad.write_text("hard_paths: []\n")
    with pytest.raises(levels.LevelError):
        level_of(pull("v2/src/x.py"), list_file=bad)
    assert Level(1).n == 1


# --- the decision log --------------------------------------------------------------------


def _git(cwd, *args):
    return subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True).stdout


def test_the_log_is_created_on_first_use_and_read_back(tmp_path):
    origin, work = tmp_path / "origin.git", tmp_path / "work"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "v2-build", str(origin)], check=True)
    subprocess.run(["git", "clone", "-q", str(origin), str(work)], check=True, capture_output=True)
    at = datetime(2026, 12, 26, 18, 0, tzinfo=UTC)
    first = levels.log({"actor": "script", "item": "B21 #210", "level": 1, "reasons": ["clean"],
                        "action": "merge", "made": "abc", "undo": "revert abc"}, repo=work, now=at)
    levels.log({"actor": "director", "item": "B17", "level": 2, "action": "answer", "undo": "x"}, repo=work, now=at)
    entries = levels.read_log(repo=work, month="2026-12")
    assert [e["actor"] for e in entries] == ["script", "director"]
    assert entries[0]["undo"] == "revert abc" and entries[0]["at"].startswith("2026-12-26T18:00")
    assert _git(origin, "rev-parse", f"{levels.LOG_BRANCH}~1") == first + "\n"
    assert _git(work, "branch", "--show-current").strip() in ("", "v2-build"), "the caller's checkout is untouched"


def test_a_log_push_that_loses_a_race_is_retried_on_top(tmp_path):
    origin, a, b = tmp_path / "origin.git", tmp_path / "a", tmp_path / "b"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "v2-build", str(origin)], check=True)
    for clone in (a, b):
        subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, capture_output=True)
    at = datetime(2026, 12, 26, tzinfo=UTC)
    levels.log({"action": "one"}, repo=a, now=at)
    levels.log({"action": "two"}, repo=b, now=at)  # b has never fetched a's commit
    assert [e["action"] for e in levels.read_log(repo=a, month="2026-12")] == ["one", "two"]
