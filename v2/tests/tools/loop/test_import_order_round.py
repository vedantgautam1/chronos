"""B04I: on a review-only round a script puts imports in order, so lint can't halt the round.

B50's review-only round of 30 Dec 2026 halted a second time over the order of imports in two test
files: v2-build had changed what counts as the project's own module, and such a round may change only
the status and the report. A real repository and the project's own ruff settings, throughout.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import branch_ops
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[4]
RUFF = (str(Path(sys.executable).with_name("ruff")),)
BUILD = "B50"
ONE, TWO = "v2/tests/themis/test_one.py", "v2/tests/themis/test_two.py"
OLD = "v2/tests/themis/test_old.py"
GOOD = '"""A test."""\n\nimport os\nimport sys\n\nprint(os, sys)\n'
BAD = '"""A test."""\n\nimport sys\nimport os\n\nprint(os, sys)\n'
SPEC = "# B50\n\n```yaml\nid: B50\ntouches:\n  - v2/src/x.py\nmay_modify_tests: {}\n```\n"


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                          check=True, capture_output=True, text=True).stdout.strip()


def commit(repo: Path, files: dict[str, str], message: str) -> str:
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", message)
    return git(repo, "rev-parse", "HEAD")


@pytest.fixture
def round_of(tmp_path):
    """A clone on claude/b50, one commit past origin/v2-build."""
    def make(branch: dict[str, str], base: dict[str, str] | None = None, may: str = "[]") -> Path:
        repo = tmp_path / "repo"
        repo.mkdir()
        git(repo, "init", "-qb", "v2-build")
        (repo / "v2").mkdir()
        shutil.copy(ROOT / "v2/pyproject.toml", repo / "v2")
        commit(repo, {"docs/v2/build/specs/B50-x.md": SPEC.format(may), OLD: GOOD, **(base or {})}, "base")
        git(repo, "update-ref", "refs/remotes/origin/v2-build", "HEAD")
        git(repo, "checkout", "-qb", "claude/b50")
        commit(repo, branch, "B50 step 1")
        return repo
    return make


def nothing_done(repo: Path, ruff=RUFF) -> bool:
    head = git(repo, "rev-parse", "HEAD")
    files = {p: p.read_text() for p in repo.rglob("*.py")}
    answer = branch_ops.import_order(repo, BUILD, ruff)
    return (answer is None and git(repo, "rev-parse", "HEAD") == head and git(repo, "status", "--porcelain") == ""
            and files == {p: p.read_text() for p in repo.rglob("*.py")})


def test_b50_replayed(round_of):
    repo = round_of({ONE: BAD, TWO: BAD, "docs/v2/build/reports/B50.md": "x\n"})
    before = git(repo, "rev-parse", "HEAD")
    new = branch_ops.import_order(repo, BUILD, RUFF)
    assert new == git(repo, "rev-parse", "HEAD") and git(repo, "rev-parse", "HEAD^") == before, "one commit"
    assert git(repo, "diff", "--name-only", before, new).splitlines() == [ONE, TWO]
    assert (repo / ONE).read_text() == GOOD
    message = git(repo, "log", "-1", "--format=%B")
    assert "import order only, by script" in message and message.splitlines()[-1] == "Chronos-Role: builder"
    assert subprocess.run([*RUFF, "check", "."], cwd=repo / "v2", check=False, capture_output=True).returncode == 0
    commit(repo, {"docs/v2/build/status/B50.json": "{}\n", "docs/v2/build/reports/B50.md": "y\n"}, "needs_review")
    assert branch_ops.review_round_problems(repo, BUILD, new, "HEAD") == []
    assert branch_ops.review_round_problems(repo, BUILD, before, "HEAD") == [ONE, TWO], "the check itself is as strict as ever"


def test_green_lint_changes_nothing(round_of):
    assert nothing_done(round_of({ONE: GOOD}))


def test_a_second_kind_of_lint_error_changes_nothing(round_of):
    assert nothing_done(round_of({ONE: BAD, TWO: GOOD.replace("print(os, sys)", "print(sys)")}))


def test_a_file_the_branch_did_not_touch_changes_nothing(round_of):
    assert nothing_done(round_of({ONE: BAD}, base={"v2/src/other.py": BAD}))


def test_an_earlier_test_needs_the_specs_leave(round_of):
    assert nothing_done(round_of({OLD: BAD}))


@pytest.mark.parametrize("may", [f"[{OLD}]", f"\n  - {OLD}  # its import"])
def test_an_earlier_test_the_spec_lists_is_put_in_order(round_of, may):
    repo = round_of({OLD: BAD}, may=may)
    assert branch_ops.import_order(repo, BUILD, RUFF) and (repo / OLD).read_text() == GOOD


def test_a_longer_path_in_the_spec_is_not_leave_for_a_shorter_one(round_of):
    assert nothing_done(round_of({OLD: BAD}, may=f"[{OLD}i]"))


def test_a_source_file_the_branch_changed_is_put_in_order(round_of):
    repo = round_of({"v2/src/x.py": BAD}, base={"v2/src/x.py": GOOD})
    assert branch_ops.import_order(repo, BUILD, RUFF) and (repo / "v2/src/x.py").read_text() == GOOD


@pytest.mark.parametrize("fixed", [GOOD.replace("print(os, sys)", "print(sys, os)"),
                                   GOOD.replace("import sys\n", "import sys\nimport json\n"),
                                   GOOD.replace("import os\n", ""),
                                   GOOD.replace("import sys\n\nprint(os, sys)", "\nprint(os, sys)\nimport sys")])
def test_a_sort_that_changes_anything_but_import_order_is_undone(round_of, tmp_path, fixed):
    """The "ruff" here finds the I001, then writes something else and calls it green."""
    repo = round_of({ONE: BAD})
    (tmp_path / "fixed").write_text(fixed)
    fake = tmp_path / "ruff"
    fake.write_text(f'#!/bin/sh\ncase "$*" in *--fix*) touch "{tmp_path}/fixing"; cp "{tmp_path}/fixed" "{repo}/{ONE}"; echo "[]"; exit 0 ;; esac\n'
                    f'if cmp -s "{tmp_path}/fixed" "{repo}/{ONE}"; then echo "[]"; else exec {RUFF[0]} "$@"; fi\n')
    fake.chmod(0o755)
    assert nothing_done(repo, (str(fake),))
    assert (tmp_path / "fixing").exists(), "the refusal came after the fix, not before it"


@pytest.mark.parametrize("ruff", [("/nonexistent/ruff",), ("false",), ("echo", "not json")])
def test_a_ruff_that_cannot_run_leaves_the_round_as_it_was(round_of, ruff):
    assert nothing_done(round_of({ONE: BAD}), ruff)


def test_imports_inside_a_function_and_split_ones_count_as_the_same():
    before = "import a, b\nfrom c import (e,\n    d)\n\ndef f():\n    import z\n    import y\n    return z, y\n"
    after = "import a\nimport b\nfrom c import d, e\n\ndef f():\n    import y\n    import z\n    return z, y\n"
    assert branch_ops.apart_from_import_order(before) == branch_ops.apart_from_import_order(after)
    assert branch_ops.apart_from_import_order(before) != branch_ops.apart_from_import_order(after.replace("d, e", "d, e as g"))


# --- the workflow ---------------------------------------------------------------------------------------


def _steps() -> dict[str, dict]:
    jobs = yaml.safe_load((ROOT / ".github/workflows/v2-agent-build.yml").read_text())["jobs"]
    return {s["name"]: s for s in jobs["build"]["steps"] if "name" in s}


def test_the_step_runs_before_the_session_only_on_a_review_only_round():
    steps, names = _steps(), list(_steps())
    step = steps["Review-only round: put imports in order"]
    assert names.index("Bring the branch up to date") < names.index(step["name"]) < names.index("Install the role-trailer hook")
    assert step["if"].strip() == "steps.sync.outputs.review != ''"
    assert "token" not in str(step.get("env", {})).lower() and "secrets" not in str(step)
    check = steps["Check the halt's options"]["env"]["BEFORE"]
    assert check == f"${{{{ steps.{step['id']}.outputs.before || steps.sync.outputs.before }}}}"
    assert "import order" in steps["Build"]["with"]["prompt"]


def test_the_step_gives_the_new_before(round_of, tmp_path):
    repo = round_of({ONE: BAD})
    for name in ("branch_ops.py", "lock.py"):
        commit(repo, {f"v2/tools/loop/{name}": (ROOT / "v2/tools/loop" / name).read_text()}, "tools")
    base = git(repo, "rev-parse", "HEAD")
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    (bin_ / "uv").write_text(f'#!/bin/sh\nshift 3\n[ "$1" = ruff ] && shift\nexec {RUFF[0]} "$@"\n')  # uv run -q --frozen ruff …
    (bin_ / "uv").chmod(0o755)
    out = tmp_path / "out"
    done = subprocess.run(["bash", "-c", _steps()["Review-only round: put imports in order"]["run"]], cwd=repo, check=False,
                          capture_output=True, text=True,
                          env={**os.environ, "PATH": f"{bin_}:{os.environ['PATH']}", "RUNNER_TEMP": str(tmp_path),
                               "GITHUB_OUTPUT": str(out), "GITHUB_SHA": base, "BUILD": BUILD})
    assert done.returncode == 0, done.stderr
    assert out.is_file(), done.stdout + done.stderr
    assert out.read_text() == f"before={git(repo, 'rev-parse', 'HEAD')}\n" and git(repo, "rev-parse", "HEAD^") == base
