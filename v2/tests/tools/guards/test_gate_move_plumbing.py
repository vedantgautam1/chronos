"""B05C known answers 1-5: ``plumbing`` on the gate move (v2-build into main).

A gate move has no spec of its own, so before B05C every library the phase
added read as "added with no spec naming it" (G1 audit, finding 1). After it, a
library counts as named on the gate move when the spec of a build whose status
file on the head reads ``merged`` names it in ``adds_dependencies``. Every
other branch kind is judged exactly as before (case 5).

Each case is a throwaway repository: ``main`` carries the v2 seed (numpy,
pytest), and ``v2-build`` adds what the phase added on top of it.
"""

from __future__ import annotations

import json

import checks
from gitrepo import Context

ARCH_LOCK = (
    'version = 1\n\n[[package]]\nname = "numpy"\nversion = "2.0.0"\n'
    '\n[[package]]\nname = "arch"\nversion = "7.0.0"\n'
    'dependencies = [\n    { name = "arch-helper" },\n]\n'
    '\n[[package]]\nname = "arch-helper"\nversion = "1.0.0"\n'
)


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


def add_libraries(repo, *names: str) -> None:
    pyproject = (repo.path / "v2" / "pyproject.toml").read_text()
    extra = "".join(f'\n    "{name}",' for name in names)
    repo.write(
        "v2/pyproject.toml", pyproject.replace('    "numpy",', '    "numpy",' + extra)
    )


def phase(repo_factory, *, state: str, named: list[str], added: list[str]):
    """``main`` as the last gate left it; ``v2-build`` with one build (B07)
    whose spec names ``named`` and whose status reads ``state``, and whose
    code added ``added`` to ``v2/pyproject.toml``."""
    repo = repo_factory(base="main", spec_for=None)
    repo.checkout("v2-build", create=True)
    repo.spec("b07", ["v2/pyproject.toml", "v2/uv.lock"], adds_dependencies=named)
    status(repo, "B07", state)
    add_libraries(repo, *added)
    repo.commit("B07, squash-merged into v2-build")
    return repo


# ----------------------------------------------------------------- 1, 2, 3


def test_1_a_library_named_by_a_merged_builds_spec_passes_the_gate_move(repo_factory):
    repo = phase(repo_factory, state="merged", named=["arch"], added=["arch"])
    assert checks.plumbing(move_context(repo)) == []


def test_2_a_library_no_merged_spec_names_fails_the_gate_move_by_name(repo_factory):
    repo = phase(
        repo_factory, state="merged", named=["arch"], added=["arch", "statsmodels"]
    )
    found = checks.plumbing(move_context(repo))
    assert len(found) == 1, text(found)
    assert "statsmodels" in found[0].message
    assert "'arch'" not in found[0].message


def test_3_a_spec_whose_build_is_only_passed_does_not_count(repo_factory):
    """A build that has not merged has not finished its review."""
    repo = phase(repo_factory, state="passed", named=["arch"], added=["arch"])
    found = checks.plumbing(move_context(repo))
    assert len(found) == 1, text(found)
    assert "arch" in found[0].message


# ----------------------------------------------------------------------- 4


def test_4_a_lock_whose_new_packages_all_come_from_named_libraries_passes(repo_factory):
    """``arch-helper`` is not named anywhere, but ``arch`` depends on it in the
    lock, so it came in with a library a merged spec named."""
    repo = phase(repo_factory, state="merged", named=["arch"], added=["arch"])
    repo.checkout("v2-build")
    repo.write("v2/uv.lock", ARCH_LOCK)
    repo.commit("B07 lock, squash-merged")
    assert checks.plumbing(move_context(repo)) == []


def test_4_a_lock_with_one_unnamed_package_fails_naming_it(repo_factory):
    repo = phase(repo_factory, state="merged", named=["arch"], added=["arch"])
    repo.checkout("v2-build")
    repo.write(
        "v2/uv.lock",
        ARCH_LOCK + '\n[[package]]\nname = "pytest-sneaky"\nversion = "0.1.0"\n',
    )
    repo.commit("B07 lock, with a passenger")
    found = checks.plumbing(move_context(repo))
    assert len(found) == 1, text(found)
    assert "pytest-sneaky" in found[0].message
    assert "arch-helper" not in found[0].message


# ----------------------------------------------------------------------- 5


def test_5_a_build_branch_is_judged_exactly_as_before(repo_factory):
    """A merged spec elsewhere on the branch does not widen a build's own:
    the build is judged by its base spec, as before B05C."""
    repo = repo_factory(touches=["v2/pyproject.toml"], adds_dependencies=[])
    repo.spec("b07", ["v2/pyproject.toml"], adds_dependencies=["arch"])
    status(repo, "B07", "merged")
    repo.commit("B07 is merged on v2-build")
    repo.checkout("claude/b06", create=True)
    add_libraries(repo, "arch")
    repo.commit("B06 step 1: an unnamed dependency")
    found = checks.plumbing(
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
        "v2/pyproject.toml: the dependency 'arch' is added, and the spec at the "
        "base commit names no new library in adds_dependencies. Adding a library "
        "needs the founder's review."
    )


def test_5_a_doc_branch_lock_change_is_judged_exactly_as_before(repo_factory):
    repo = repo_factory()
    repo.spec("b07", ["v2/uv.lock"], adds_dependencies=["arch"])
    status(repo, "B07", "merged")
    repo.commit("B07 is merged on v2-build")
    repo.checkout("doc/a-note", create=True)
    repo.write("v2/uv.lock", ARCH_LOCK)
    repo.commit("a doc branch that changes the lock")
    found = checks.plumbing(
        Context(
            repo=repo.path,
            base_sha=repo.sha("v2-build"),
            head_sha=repo.sha(),
            head_ref="doc/a-note",
            base_ref="v2-build",
        )
    )
    assert len(found) == 1, text(found)
    assert found[0].message == (
        "v2/uv.lock changed in a build whose spec at the base commit names no new "
        "library in adds_dependencies: arch 7.0.0 added; arch-helper 1.0.0 added."
    )
