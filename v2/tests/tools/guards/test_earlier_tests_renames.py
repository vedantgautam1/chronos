"""B04F known answers: ``earlier-tests`` and renamed test cases.

Changing one row of a parametrized test renames the case, because pytest builds
the name from the values. A case that is missing, or unexpected, is accepted as
a rename only when the base spec lists its file in ``may_modify_tests``, it keeps
its file and its test function (only the part from the first ``[`` changed), and
for that file and function as many cases are missing as are unexpected. Anything
else fails as before, with the same message. Renamed cases must still run and
pass, and every rename is printed for the founder.

Each case is a throwaway repository, as in ``test_earlier_tests.py``.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

import earlier_tests

REPO_ROOT = Path(__file__).resolve().parents[4]
RUN_GUARDS = REPO_ROOT / "v2" / "tools" / "guards" / "run_guards.sh"

LISTED = "v2/tests/earlier/test_rows.py"
CASES = "tests/earlier/test_rows.py"

ROWS = """import pytest


@pytest.mark.parametrize("x, expected", [{rows}])
def {name}(x, expected):
    assert x == expected


@pytest.mark.parametrize("y", [{others}])
def test_other(y):
    assert y > 0


def test_plain():
    assert True
"""

TODAYS_COUNT_MESSAGE = "the set of test ids that ran is not the set the base collects."

# An unlisted test file always comes from the base, so its case names can only
# change through the package: here the parameters are read from it.
PACKAGE = "v2/src/chronos2/rows.py"
FROM_PACKAGE = (
    "import pytest\n\nfrom chronos2.rows import VALUES\n\n\n"
    '@pytest.mark.parametrize("v", VALUES)\n'
    "def test_from_package(v):\n    assert v > 0\n"
)


def package_seeded(repo_factory, base="v2-build", guards=False):
    repo = repo_factory(base=base)
    if guards:
        repo.install_guards()
    repo.write(PACKAGE, "VALUES = [1, 2]\n")
    repo.write("v2/tests/earlier/test_from_package.py", FROM_PACKAGE)
    repo.commit("an earlier build's test, parametrized from the package, on the base")
    return repo


def package_changed(repo, name="claude/b06"):
    repo.checkout(name, create=True)
    repo.write(PACKAGE, "VALUES = [1, 3]\n")
    repo.commit("B06 step 1: the package's values changed")
    return repo


def rows(rows="(1, 1), (2, 2)", others="10, 20", name="test_rows"):
    return ROWS.format(rows=rows, others=others, name=name)


def seeded(repo_factory, listed=True, base="v2-build", guards=False):
    repo = repo_factory(base=base, may_modify_tests=[LISTED] if listed else None)
    if guards:
        repo.install_guards()
    repo.write(LISTED, rows())
    repo.commit("an earlier build's parametrized tests, on the base")
    return repo


def branch(repo, text, name="claude/b06"):
    repo.checkout(name, create=True)
    repo.write(LISTED, text)
    repo.commit("B06 step 1: the earlier test file changed")
    return repo


def run_job(repo, tmp_path, name, listed=True, base="v2-build"):
    return earlier_tests.run(
        repo=repo.path,
        base_sha=repo.sha(base),
        head_sha=repo.sha(),
        workdir=tmp_path / f"job-{name}",
        may_modify_tests=[LISTED] if listed else [],
    )


def run_guards(repo, head_ref="claude/b06", base_ref="v2-build"):
    # run_all.py works in tempfile's folder. On macOS that is under /var, a link
    # to /private/var, and pytest then names cases from below tests/ (dropping
    # "tests/"), so no file matches the spec's list and nothing is renamed (the
    # safe side). The runners are Linux, where /tmp is no link: the real path is
    # given here so the test sees what CI sees.
    real_tmp = os.path.realpath(tempfile.gettempdir())
    env = {**os.environ, "TZ": "UTC", "PYTHON": sys.executable, "TMPDIR": real_tmp}
    return subprocess.run(
        [
            "bash",
            str(RUN_GUARDS),
            "--repo",
            str(repo.path),
            "--base-sha",
            repo.sha(base_ref),
            "--head-sha",
            repo.sha(),
            "--head-ref",
            head_ref,
            "--base-ref",
            base_ref,
            "--earlier-tests",
        ],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


# --- accepted ---------------------------------------------------------------


def test_a_row_changed_in_a_listed_file_is_a_rename(repo_factory, tmp_path):
    repo = branch(seeded(repo_factory), rows(rows="(1, 1), (3, 3)"))
    result = run_job(repo, tmp_path, "rename")
    assert result.ok, result.reason
    assert result.renames == [(f"{CASES}::test_rows", ["[2-2]"], ["[3-3]"])]
    assert result.reason == (
        f"the base's {len(result.base_ids)} earlier tests all ran and all passed; "
        "1 renamed (listed above)."
    )


def test_the_rename_is_printed_with_its_was_and_now_before_the_verdict(repo_factory):
    repo = branch(seeded(repo_factory, guards=True), rows(rows="(1, 1), (3, 3)"))
    done = run_guards(repo)
    assert done.returncode == 0, done.stdout + done.stderr
    out = done.stdout
    heading = (
        "Renamed test cases (the spec lists these files; the founder reads this list):"
    )
    assert heading in out
    lines = [line.strip() for line in out.splitlines()]
    at = lines.index(heading)
    assert lines[at + 1 : at + 4] == [f"{CASES}::test_rows", "was: [2-2]", "now: [3-3]"]
    verdict = next(
        i for i, line in enumerate(lines) if "1 renamed (listed above)." in line
    )
    assert at < verdict


# --- refused, with today's message ------------------------------------------


def test_the_same_change_in_a_file_the_spec_does_not_list_is_red(
    repo_factory, tmp_path
):
    repo = package_changed(package_seeded(repo_factory))
    result = run_job(repo, tmp_path, "unlisted", listed=False)
    assert not result.ok
    assert result.reason.startswith(TODAYS_COUNT_MESSAGE)
    assert result.renames == []


def test_a_row_removed_in_a_listed_file_is_red(repo_factory, tmp_path):
    repo = branch(seeded(repo_factory), rows(rows="(1, 1)"))
    result = run_job(repo, tmp_path, "removed")
    assert not result.ok
    assert result.reason.startswith(TODAYS_COUNT_MESSAGE)


def test_a_row_added_in_a_listed_file_is_red(repo_factory, tmp_path):
    repo = branch(seeded(repo_factory), rows(rows="(1, 1), (2, 2), (3, 3)"))
    result = run_job(repo, tmp_path, "added")
    assert not result.ok
    assert result.reason.startswith(TODAYS_COUNT_MESSAGE)


def test_a_test_function_renamed_in_a_listed_file_is_red(repo_factory, tmp_path):
    repo = branch(seeded(repo_factory), rows(name="test_rowz"))
    result = run_job(repo, tmp_path, "function")
    assert not result.ok
    assert result.reason.startswith(TODAYS_COUNT_MESSAGE)


def test_one_function_losing_a_case_and_another_gaining_one_is_red(
    repo_factory, tmp_path
):
    repo = branch(seeded(repo_factory), rows(rows="(1, 1)", others="10, 20, 30"))
    result = run_job(repo, tmp_path, "crossed")
    assert not result.ok
    assert result.reason.startswith(TODAYS_COUNT_MESSAGE)


def test_a_case_without_parameters_cannot_be_renamed(repo_factory, tmp_path):
    # test_plain becomes test_plainer: same file, no "[", one missing, one new.
    text = rows().replace("def test_plain():", "def test_plainer():")
    repo = branch(seeded(repo_factory), text)
    result = run_job(repo, tmp_path, "plain")
    assert not result.ok
    assert result.reason.startswith(TODAYS_COUNT_MESSAGE)


# --- renamed cases must still run and pass ----------------------------------


def test_a_renamed_case_that_fails_is_red(repo_factory, tmp_path):
    repo = branch(seeded(repo_factory), rows(rows="(1, 1), (3, 4)"))
    result = run_job(repo, tmp_path, "fails")
    assert not result.ok
    assert result.reason.startswith(
        "earlier tests failed against this pull request's code:"
    )
    assert any("3-4" in name for name in result.failed_ids)


def test_a_renamed_case_that_is_skipped_is_red(repo_factory, tmp_path):
    repo = branch(
        seeded(repo_factory),
        rows(rows="(1, 1), pytest.param(3, 3, marks=pytest.mark.skip)"),
    )
    result = run_job(repo, tmp_path, "skipped")
    assert not result.ok
    assert result.reason.startswith("earlier tests were skipped or expected-to-fail:")


# --- a gate move has no spec, so nothing is listed --------------------------


def test_a_gate_move_with_a_renamed_case_is_red(repo_factory):
    repo = package_changed(
        package_seeded(repo_factory, base="main", guards=True), "v2-build"
    )
    done = run_guards(repo, head_ref="v2-build", base_ref="main")
    assert done.returncode != 0, done.stdout
    assert TODAYS_COUNT_MESSAGE in done.stdout
    assert "Renamed test cases" not in done.stdout


# --- no renames: today's output, word for word -------------------------------


def test_with_no_renames_the_output_is_todays(repo_factory):
    repo = seeded(repo_factory, guards=True)
    repo.checkout("claude/b06", create=True)
    repo.write("v2/src/chronos2/stats/dsr.py", "def dsr():\n    return 0.0\n")
    repo.commit("B06 step 1: package only")
    done = run_guards(repo)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "Renamed" not in done.stdout
    lines = [line.strip() for line in done.stdout.splitlines()]
    assert "ok    earlier-tests" in lines
    i = lines.index("ok    earlier-tests")
    count = lines[i + 1]
    assert count.startswith("base collected ") and count.endswith(" ran")
    n = int(count.split()[2])
    assert lines[i + 2] == ""
    assert lines[i + 3] == f"the base's {n} earlier tests all ran and all passed."
