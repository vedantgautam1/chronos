"""B05U known answers: the commit-msg hook keeps the session's Chronos-Role line in
the commit's final trailer block.

Found on #146 (B20): halt commit 791b041 had ``Chronos-Role: builder`` and its
``Co-Authored-By`` line as two paragraphs. Git reads only the last paragraph as
trailers, so the roles guard found no role.
"""

from __future__ import annotations

import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

import branch_ops
import pytest

REPO_ROOT = Path(__file__).resolve().parents[4]
LOOP_DIR = REPO_ROOT / "v2" / "tools" / "loop"
GUARDS_DIR = REPO_ROOT / "v2" / "tools" / "guards"
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "v2-agent-build.yml"

SUBJECT = "B20: halted in fix-checks (earlier-tests fails in the guard's git-less copy, not B20's code)"
ROLE = "Chronos-Role: builder"
COAUTHOR = "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
# 791b041's message, byte for byte as git stored it (git cat-file commit 791b041).
STORED = f"{SUBJECT}\n\n{ROLE}\n\n{COAUTHOR}\n"
FIXED = f"{SUBJECT}\n\n{ROLE}\n{COAUTHOR}\n"
IDENTITY = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t.invalid",
            "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t.invalid"}
# The hook, written the way the workflow's "Install the role-trailer hook" step writes it.
HOOK = '#!/bin/sh\nexec python3 -I "{lib}/branch_ops.py" commit-msg "$1"\n'


def git(repo: Path, *args: str, check: bool = True) -> str:
    run = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                         env={**os.environ, **IDENTITY}, check=False)
    if check:
        assert run.returncode == 0, f"git {' '.join(args)}: {run.stderr}"
    return run.stdout.strip()


def parsed_trailers(message: str) -> list[str]:
    run = subprocess.run(["git", "interpret-trailers", "--parse"], input=message,
                         capture_output=True, text=True, check=True)
    return run.stdout.splitlines()


def repository(tmp_path: Path, *, hook: bool) -> Path:
    work = tmp_path / "work"
    subprocess.run(["git", "init", "-q", "-b", "v2-build", str(work)], check=True)
    (work / "a.txt").write_text("base\n")
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", "base")
    git(work, "checkout", "-q", "-b", "claude/b20")
    if hook:
        lib = tmp_path / "hooks"
        lib.mkdir()
        for name in ("branch_ops.py", "lock.py"):
            shutil.copy(LOOP_DIR / name, lib / name)
        path = lib / "commit-msg"
        path.write_text(HOOK.format(lib=lib))
        path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        git(work, "config", "core.hooksPath", str(lib))
    return work


def commit_with(work: Path, tmp_path: Path, message: str) -> str:
    (work / "a.txt").write_text("changed\n")
    git(work, "add", "-A")
    msg = tmp_path / "msg.txt"
    msg.write_text(message)
    git(work, "commit", "-q", "-F", str(msg))
    return git(work, "rev-parse", "HEAD")


def role_of(work: Path, sha: str) -> str:
    return git(work, "log", "-1", "--format=%(trailers:key=Chronos-Role,valueonly)", sha).strip()


# 1. 791b041's exact message ---------------------------------------------------


@pytest.mark.parametrize("message", [STORED, STORED + "\n"], ids=["as-stored", "as-git-log-prints-it"])
def test_791b041s_message_gets_one_trailer_block(message):
    assert ROLE not in parsed_trailers(message)  # the bug, as git sees it
    out = branch_ops.fix_role_trailer(message)
    assert out == FIXED
    assert parsed_trailers(out) == [ROLE, COAUTHOR]


# 2. Through real git ----------------------------------------------------------


def test_without_the_hook_git_finds_no_role(tmp_path):
    """The red half: the test sees the bug."""
    work = repository(tmp_path, hook=False)
    assert role_of(work, commit_with(work, tmp_path, STORED)) == ""


def test_with_the_hook_git_finds_the_role(tmp_path):
    work = repository(tmp_path, hook=True)
    sha = commit_with(work, tmp_path, STORED)
    assert role_of(work, sha) == "builder"
    assert git(work, "log", "-1", "--format=%B", sha).rstrip("\n") == FIXED.rstrip("\n")


# 3. The roles guard agrees ----------------------------------------------------


def _roles_findings(work: Path) -> list[str]:
    if str(GUARDS_DIR) not in sys.path:
        sys.path.insert(0, str(GUARDS_DIR))
    import checks
    from gitrepo import Context

    ctx = Context(repo=work, base_sha=git(work, "rev-parse", "v2-build"),
                  head_sha=git(work, "rev-parse", "HEAD"), head_ref="claude/b20",
                  base_ref="v2-build", is_fork=False)
    return [f.message for f in checks.roles(ctx)]


def test_the_roles_guard_flags_the_commit_without_the_hook(tmp_path):
    work = repository(tmp_path, hook=False)
    commit_with(work, tmp_path, STORED)
    assert any("carries no Chronos-Role trailer" in m for m in _roles_findings(work))


def test_the_roles_guard_passes_the_commit_with_the_hook(tmp_path):
    work = repository(tmp_path, hook=True)
    commit_with(work, tmp_path, STORED)
    assert _roles_findings(work) == []


# 4 and 5. Left alone, byte for byte; never adds a role ------------------------


@pytest.mark.parametrize("message", [
    f"{SUBJECT}\n\n{ROLE}\n",
    f"{SUBJECT}\n\n{ROLE}\n{COAUTHOR}\n",
    f"{SUBJECT}\n\nChronos-Role: reviewer\n",
    f"{SUBJECT}\n\nSome body.\n{ROLE}\n\nA prose paragraph after it.\n",
    f"{SUBJECT}\n\n{ROLE}\n\nA prose paragraph after it.\n",
    f"{SUBJECT}\n",
    f"{ROLE}\n",
    f"{SUBJECT}\n\n{COAUTHOR}\n",
    "",
], ids=["role-last", "role-and-coauthor", "reviewer", "role-in-body", "role-then-prose",
        "subject-only", "role-as-subject", "coauthor-only-never-adds", "empty"])
def test_left_alone(message):
    assert branch_ops.fix_role_trailer(message) == message


def test_the_reviewer_role_is_moved_too():
    message = f"{SUBJECT}\n\nChronos-Role: reviewer\n\n{COAUTHOR}\n"
    assert branch_ops.fix_role_trailer(message) == f"{SUBJECT}\n\nChronos-Role: reviewer\n{COAUTHOR}\n"


def test_three_trailer_paragraphs_join_in_order():
    message = f"{SUBJECT}\n\nBody.\n\n{ROLE}\n\nSigned-off-by: t <t@t.invalid>\n\n{COAUTHOR}\n"
    assert branch_ops.fix_role_trailer(message) == (
        f"{SUBJECT}\n\nBody.\n\n{ROLE}\nSigned-off-by: t <t@t.invalid>\n{COAUTHOR}\n")


# 6. Comments --------------------------------------------------------------------


def test_comment_lines_stay_at_the_end():
    comments = "# Please enter the commit message for your changes.\n# On branch claude/b20\n"
    out = branch_ops.fix_role_trailer(f"{STORED}\n{comments}")
    assert out == f"{FIXED}\n{comments}"


# 7. The workflow ----------------------------------------------------------------


def _steps() -> list[tuple[str, str]]:
    """(name, the step's text) for each step under the job, in order."""
    text = WORKFLOW.read_text()
    blocks = text.split("\n      - name: ")[1:]
    return [(b.split("\n", 1)[0].strip().strip('"'), b) for b in blocks]


def test_the_workflow_installs_the_hook_before_build():
    steps = _steps()
    names = [n for n, _ in steps]
    assert "Install the role-trailer hook" in names
    hook_i, build_i = names.index("Install the role-trailer hook"), names.index("Build")
    assert hook_i == build_i - 1
    hook, build = steps[hook_i][1], steps[build_i][1]
    cond = next(line.strip() for line in build.splitlines() if line.strip().startswith("if:"))
    assert cond in hook
    assert "$RUNNER_TEMP" in hook and "cp v2/tools/loop/branch_ops.py v2/tools/loop/lock.py" in hook
    assert 'branch_ops.py" commit-msg "$1"' in hook
    assert "git config core.hooksPath" in hook


def test_the_prompt_says_where_the_role_goes():
    assert ("Put Chronos-Role: builder in the last paragraph, with any other trailers and no "
            "blank line between them.") in " ".join(WORKFLOW.read_text().split())


# 8. commit-msg always exits 0 ---------------------------------------------------


@pytest.mark.parametrize("content", [STORED, FIXED, ""], ids=["changes", "leaves-alone", "empty"])
def test_commit_msg_exits_0(tmp_path, content):
    path = tmp_path / "COMMIT_EDITMSG"
    path.write_text(content)
    assert branch_ops.main(["commit-msg", str(path)]) == 0
    assert path.read_text() == branch_ops.fix_role_trailer(content)
