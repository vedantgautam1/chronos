"""B22B: the guard survivors G2's sabotage run marked "test owed" (7 rows).

Each test names the row it closes in ``docs/v2/build/gates/G2-sabotage.md``
(file, line at the audited commit c04f7d6, change; where the line has moved
since, the current line too). Every test fails with its row's change applied
and passes on the real code. One row is shown to be an equivalent change
instead (``checks.py:699``, now 702); it gets no test, and
``docs/v2/build/sabotage/G2-owed-closed.md`` gives the reason.

The guards are outside B22's change-maker (it takes ``src/chronos2`` modules),
so the proof for these rows is the small driver at the bottom of this file
(spec B22B, Deliver 2). Run it from ``v2/``::

    TZ=UTC uv run python -I tests/tools/guards/test_g2_owed_guards.py

It copies ``v2/`` to a temporary folder outside the repository, applies each
row's change there with B22's ``mutate.py``, runs this file on the copy, and
prints one line a row. It never writes to the repository. It is not a test.
"""

from __future__ import annotations

import sys
from pathlib import Path

if __name__ == "__main__":  # run as the driver's script: conftest.py has not set the path
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools" / "guards"))

import checks
import earlier_tests
import pytest
from gitrepo import Context, GuardError, parse_spec_header


def context(repo, head_ref="claude/b06", base_ref="v2-build", is_fork=False):
    return Context(repo=repo.path, base_sha=repo.sha(base_ref), head_sha=repo.sha(),
                   head_ref=head_ref, base_ref=base_ref, is_fork=is_fork)


def text(findings) -> str:
    return " | ".join(f"{f.guard}: {f.message}" for f in findings)


def test_a_gate_move_with_only_an_old_gate_report_fails(repo_factory):
    """Closes `gitrepo.py:236`, return None:
    `return self._git_ok("cat-file", "-e", f"{sha}:{path}")` -> `return None` (``exists_at``).

    A move of ``main`` must bring a NEW gate report. G0's report is already on
    ``main``; editing it is not a new one, so ``branch_kind`` fails."""
    repo = repo_factory(base="main")
    repo.checkout("v2-build", create=True)
    repo.write("docs/v2/build/gates/G0-report.md", "# G0\n\nan edit to the old report\n")
    repo.commit("edit an old gate report, add no new one")
    found = checks.branch_kind(context(repo, head_ref="v2-build", base_ref="main"))
    assert found and "must bring the next gate report" in text(found)


def test_a_gate_branch_aimed_at_main_is_refused(repo_factory):
    """Closes `checks.py:158`, And: `re.match(r"^gate/g\\d+$", head) and base == "v2-build"` -> `... or ...`.

    ``gate/g9`` goes into ``v2-build`` only; into ``main`` it is not a branch kind."""
    repo = repo_factory(base="main")
    repo.checkout("gate/g9", create=True)
    repo.write("docs/v2/build/gates/G9-report.md", "# G9\n")
    repo.commit("a gate write-up aimed at main")
    found = checks.branch_kind(context(repo, head_ref="gate/g9", base_ref="main"))
    assert found and "'gate/g9' into 'main' is not a branch kind" in text(found)


def test_a_pull_request_from_a_fork_fails_branch_kind(repo_factory):
    """The spec's known answer for a fork, on the guards' side: ``branch_kind`` fails.
    (The loop's side, `chain.py:1156`, is in ``tests/tools/loop/test_g2_owed_loop.py``.)"""
    repo = repo_factory()
    repo.checkout("gate/g1", create=True)
    repo.write("docs/v2/build/gates/G1-report.md", "# G1\n")
    repo.commit("a gate write-up, from a fork")
    found = checks.branch_kind(context(repo, head_ref="gate/g1", is_fork=True))
    assert found and "fork" in text(found)


def test_an_unreadable_pyproject_is_an_error_not_a_pass(repo_factory):
    """Closes `checks.py:654` (now 657), remove raise:
    `raise GuardError(f"{path} at {sha[:8]} is not valid TOML: {exc}")`."""
    repo = repo_factory()
    repo.checkout("claude/b06", create=True)
    repo.write("v2/pyproject.toml", "[project\nname = 'broken'\n")
    head = repo.commit("B06 step 1: a broken pyproject")
    with pytest.raises(GuardError, match=f"v2/pyproject.toml at {head[:8]} is not valid TOML"):
        checks.plumbing(context(repo))


def test_a_one_line_list_in_a_spec_header_keeps_its_first_item():
    """Closes `gitrepo.py:314`, increment: `1` -> `2` (`value[1:-1]`)."""
    header = parse_spec_header(
        "```yaml\nid: B06\ntouches: [v2/src/chronos2/stats/**, v2/tests/stats/**]\n"
        "may_modify_tests: []\nadds_dependencies: [arch]\n```\n"
    )
    assert tuple(header.touches) == ("v2/src/chronos2/stats/**", "v2/tests/stats/**")
    assert tuple(header.adds_dependencies) == ("arch",)


def test_a_plain_commit_is_not_read_as_a_merge(repo_factory):
    """Closes `gitrepo.py:204`, comparison 1: `len(parents) > 1` -> `len(parents) >= 1`.

    A one-parent commit that renames a file names only the new path (``git diff
    -M``); read as a merge (``diff-tree --cc``, no rename detection) it would
    name the old path too."""
    repo = repo_factory()
    repo.checkout("claude/b06", create=True)
    repo.move("v2/src/chronos2/core/canonical.py", "v2/src/chronos2/core/canon.py")
    sha = repo.commit("B06 step 1: a rename")
    assert context(repo).paths_in(sha) == ("v2/src/chronos2/core/canon.py",)


def test_a_test_run_that_crashes_without_naming_a_failure_is_a_failure():
    """Closes `earlier_tests.py:180`, return None:
    `return f"pytest exited {result.returncode} with no failure recorded:\\n{result.output[-2000:]}"`
    -> `return None`.

    Every earlier test ran, none failed or was skipped, but pytest exited 3
    (an internal error): the verdict is a failure that says so."""
    ids = ["tests/core/test_a.py::test_one"]
    crashed = earlier_tests.Result(ok=False, reason="", base_ids=ids, ran_ids=ids, returncode=3,
                                   output="INTERNALERROR> boom")
    verdict = earlier_tests._verdict(crashed)
    assert verdict.startswith("pytest exited 3 with no failure recorded:")
    assert verdict.endswith("INTERNALERROR> boom")
    passed = earlier_tests.Result(ok=False, reason="", base_ids=ids, ran_ids=ids, returncode=0)
    assert earlier_tests._verdict(passed) == ""


# --------------------------------------------------------------------------
# The row-by-row driver (Deliver 2). Not a test: run this file as a script.
# --------------------------------------------------------------------------

# (file under v2/tools/guards, audited line, current line, column, change, before)
ROWS = [
    ("checks.py", 699, 702, 32, "increment", "1"),
    ("gitrepo.py", 314, 314, 51, "increment", "1"),
    ("earlier_tests.py", 180, 180, 8, "return None", 'return f"pytest exited'),
    ("gitrepo.py", 236, 236, 8, "return None", 'return self._git_ok("cat-file"'),
    ("checks.py", 654, 657, 8, "remove raise", "raise GuardError("),
    ("gitrepo.py", 204, 204, 11, "comparison 1", "len(parents) > 1"),
    ("checks.py", 158, 158, 9, "And", 're.match(r"^gate/g\\d+$", head)'),
]
EQUIVALENT = {
    ("checks.py", 699): "`path.rsplit(\"/\", 1)[-1]` -> `path.rsplit(\"/\", 2)[-1]`: the last "
                        "piece of a split from the right is the file name whatever the limit (>= 1)",
}


def _drive(rows, equivalent, target):  # pragma: no cover - a script, run by hand
    import os
    import shutil
    import subprocess
    import sys
    import tempfile
    from pathlib import Path

    v2 = Path(__file__).resolve().parents[3]
    sys.path.insert(0, str(v2))
    from tools.sabotage.mutate import mutations

    folder, test_file = target
    tmp = Path(tempfile.mkdtemp(prefix="b22b-guards-"))
    assert not tmp.resolve().is_relative_to(v2.parent), "the copy must be outside the repository"
    work = tmp / "v2"
    shutil.copytree(v2, work, ignore=shutil.ignore_patterns(".venv", "__pycache__", "*.pyc",
                                                            ".pytest_cache", ".ruff_cache"))

    def judge():
        done = subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-x", "-rfE", "-p",
                               "no:cacheprovider", test_file], cwd=work, capture_output=True,
                              text=True, env=dict(os.environ, TZ="UTC"), check=False)
        out = done.stdout.strip().splitlines() or [""]
        by = next((ln.split("::", 1)[-1].split(" - ")[0] for ln in out
                   if ln.startswith(("FAILED ", "ERROR "))), "")
        return done.returncode, f"{out[-1]}" + (f" [caught by {by}]" if by else "")

    code, tail = judge()
    if code != 0:
        raise SystemExit(f"the new tests fail on the unmodified copy: {tail}")
    counts = {"caught": 0, "equivalent": 0, "other": 0}
    for name, audited, line, column, change, before in rows:
        path = work / folder / name
        original = path.read_bytes()
        hits = [code for info, code in mutations(path) if (info["line"], info["column"],
                info["mutation"]) == (line, column, change) and info["before"].startswith(before)]
        if len(hits) != 1:
            raise SystemExit(f"{name}:{line}:{column} {change}: {len(hits)} matches")
        path.write_bytes(hits[0])
        try:
            code, tail = judge()
        finally:
            path.write_bytes(original)
        is_same = (name, audited) in equivalent
        outcome = ("equivalent" if is_same and code == 0 else "caught" if not is_same and code in (1, 2)
                   else "other")
        counts[outcome] += 1
        print(f"{name}:{audited} (now {line}:{column}) {change}: exit {code}, {outcome} -- {tail}")
    shutil.rmtree(tmp)
    print(f"{len(rows)} rows re-applied: {counts['caught']} caught, {counts['equivalent']} "
          f"equivalent (survive, as expected), {counts['other']} other")


if __name__ == "__main__":  # pragma: no cover
    _drive(ROWS, EQUIVALENT, ("tools/guards", "tests/tools/guards/test_g2_owed_guards.py"))
