"""B04E: ``frozen_files`` on the gate move (v2-build into main).

A gate move has no spec of its own, so before B04E every frozen test a phase's
build changed -- as its own spec allowed -- read as an edited frozen file (G2
report, finding 1). After it, a frozen file may differ on the move when the
spec of a build whose status on the head reads ``merged`` lists it in
``may_modify_tests``: the same reading ``_phase_named_libraries`` does for
libraries (B05C). A deletion or rename still fails, and every other branch
kind is judged exactly as before.

Each case is a throwaway repository: ``main`` carries the v2 seed, and
``v2-build`` adds what the phase did on top of it.
"""

from __future__ import annotations

import json
import os

import checks
from gitrepo import Context

FROZEN = "v2/tests/core/test_canonical.py"
CHANGED = "def test_canon():\n    assert 1 == 1  # safe.bareRepository=all\n"


def move_context(repo) -> Context:
    """The gate move exactly as GitHub presents it: head v2-build, base main."""
    return Context(
        repo=repo.path,
        base_sha=repo.sha("main"),
        head_sha=repo.sha("v2-build"),
        head_ref="v2-build",
        base_ref="main",
    )


def text(findings) -> str:
    return " | ".join(f"{f.guard}: {f.message}" for f in findings)


def status(repo, build_id: str, state: str) -> None:
    repo.write(
        f"docs/v2/build/status/{build_id}.json",
        json.dumps(
            {
                "build": build_id,
                "state": state,
                "ticks": 1,
                "head": None,
                "halt_reason": None,
                "halt_options": [],
            }
        ),
    )


def phase(repo_factory, *, state: str, listed: list[str], delete: bool = False):
    """``main`` as the last gate left it; ``v2-build`` with one build (B99)
    whose spec lists ``listed`` in ``may_modify_tests`` and whose status reads
    ``state``, and which changed (or deleted) the frozen ``FROZEN``."""
    repo = repo_factory(base="main", spec_for=None)
    repo.checkout("v2-build", create=True)
    repo.spec("b99", [FROZEN], may_modify_tests=listed)
    status(repo, "B99", state)
    if delete:
        repo.remove(FROZEN)
    else:
        repo.write(FROZEN, CHANGED)
    repo.commit("B99, squash-merged into v2-build")
    return repo


def test_a_frozen_file_a_merged_spec_lists_passes_the_move(repo_factory):
    repo = phase(repo_factory, state="merged", listed=[FROZEN])
    assert checks.frozen_files(move_context(repo)) == []


def test_a_build_still_in_review_does_not_count(repo_factory):
    """A build that has not merged has not finished its review."""
    repo = phase(repo_factory, state="needs_review", listed=[FROZEN])
    found = checks.frozen_files(move_context(repo))
    assert len(found) == 1, text(found)
    assert FROZEN in found[0].message
    assert "contents changed" in found[0].message


def test_a_merged_spec_listing_another_file_does_not_count(repo_factory):
    repo = phase(repo_factory, state="merged", listed=["v2/tests/core/test_other.py"])
    found = checks.frozen_files(move_context(repo))
    assert len(found) == 1, text(found)
    assert FROZEN in found[0].message


def test_a_deleted_frozen_file_fails_the_move_even_when_listed(repo_factory):
    """``may_modify_tests`` allows a change, not a deletion."""
    repo = phase(repo_factory, state="merged", listed=[FROZEN], delete=True)
    found = checks.frozen_files(move_context(repo))
    assert len(found) == 1, text(found)
    assert FROZEN in found[0].message
    assert "is gone" in found[0].message


def test_a_renamed_frozen_file_fails_the_move_even_when_listed(repo_factory):
    repo = repo_factory(base="main", spec_for=None)
    repo.checkout("v2-build", create=True)
    repo.spec("b99", [FROZEN], may_modify_tests=[FROZEN])
    status(repo, "B99", "merged")
    repo.move(FROZEN, "v2/tests/core/test_canonical_renamed.py")
    repo.commit("B99, squash-merged into v2-build")
    found = checks.frozen_files(move_context(repo))
    assert len(found) == 1, text(found)
    assert "is gone" in found[0].message


def test_two_specs_for_one_build_on_the_head_count_for_nothing(repo_factory):
    repo = phase(repo_factory, state="merged", listed=[FROZEN])
    repo.checkout("v2-build")
    repo.spec("b99", [FROZEN], may_modify_tests=[FROZEN], slug="second-copy")
    repo.commit("a second spec file for B99")
    found = checks.frozen_files(move_context(repo))
    assert len(found) == 1, text(found)
    assert FROZEN in found[0].message


def test_plumbing_and_frozen_files_read_merged_specs_through_one_helper(repo_factory):
    """The two gate-move readers share one helper, so "merged" can't drift."""
    repo = phase(repo_factory, state="merged", listed=[FROZEN])
    ctx = move_context(repo)
    specs = checks._merged_specs(ctx)
    assert [list(s.may_modify_tests) for s in specs] == [[FROZEN]]
    assert checks._phase_allowed_tests(ctx) == {FROZEN}


def test_a_build_branch_is_judged_exactly_as_before(repo_factory):
    """A merged spec elsewhere on the branch does not widen a build's own:
    the build is judged by its base spec."""
    repo = repo_factory(touches=[FROZEN], may_modify_tests=[])
    repo.spec("b99", [FROZEN], may_modify_tests=[FROZEN])
    status(repo, "B99", "merged")
    repo.commit("B99 is merged on v2-build")
    repo.checkout("claude/b06", create=True)
    repo.write(FROZEN, CHANGED)
    repo.commit("B06 step 1: edits a frozen test its spec does not list")
    found = checks.frozen_files(
        Context(
            repo=repo.path,
            base_sha=repo.sha("v2-build"),
            head_sha=repo.sha(),
            head_ref="claude/b06",
            base_ref="v2-build",
        )
    )
    assert len(found) == 1, text(found)
    assert found[0].message == (
        f"{FROZEN} existed at the base commit and its contents changed. An earlier "
        "build's assertion is not this build's to edit; if the spec means to "
        "allow it, it must list the file in may_modify_tests."
    )


def test_a_guard_test_sees_no_bare_repository_setting_added():
    """``v2/tests/tools/conftest.py`` adds ``safe.bareRepository=all`` for the
    loop's tests only; a test here sees no such ``GIT_CONFIG_*`` entry."""
    count = int(os.environ.get("GIT_CONFIG_COUNT") or 0)
    entries = [
        (os.environ.get(f"GIT_CONFIG_KEY_{i}"), os.environ.get(f"GIT_CONFIG_VALUE_{i}"))
        for i in range(count)
    ]
    assert ("safe.bareRepository", "all") not in entries
