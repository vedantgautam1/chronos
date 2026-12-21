"""B05X known answers: chronos-test's copy is a one-commit git repository of its own,
and the VPS setup gives other users no access to the runner's folder.

Codex P1 on #165: the copy came from ``git archive`` with no ``.git``, so B10's
``test_code_coordinate_of_this_repository`` (``git status``, ``git rev-parse HEAD``)
failed in every Codex suite run. Codex P2 on #165: HANDBOOK §2A step 2 and the
service's umask left ``/var/lib/chronos-codex`` readable by ``chronos-tester``.
"""

from __future__ import annotations

import io
import os
import re
import subprocess
import tarfile
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[4]
LOOP = REPO_ROOT / "v2" / "tools" / "loop"
SCRIPT = LOOP / "vps" / "chronos-test.sh"
SERVICE = LOOP / "vps" / "chronos-codex.service"
HANDBOOK = REPO_ROOT / "docs" / "v2" / "build" / "HANDBOOK.md"
IDENTITY = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t.invalid",
            "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t.invalid"}

# A fake uv that, on every call, logs what git sees in its working folder.
FAKE_UV = """#!/bin/sh
{{ printf 'call=%s\\n' "$1"
  printf 'head=%s\\n' "$(git rev-parse HEAD 2>&1)"
  printf 'rc=%s\\n' "$(git rev-parse HEAD >/dev/null 2>&1; echo $?)"
  printf 'status=[%s]\\n' "$(git status --porcelain 2>&1)"
  printf 'subject=%s\\n' "$(git log -1 --format=%s 2>&1)"
  printf 'remotes=[%s]\\n' "$(git remote 2>&1)"
  printf 'files=%s\\n' "$(git ls-files --full-name | tr '\\n' ' ')"
  printf 'toplevel=%s\\n' "$(git rev-parse --show-toplevel 2>&1)"; }} >> "{log}"
exit 0
"""

# A fake uv that runs B10's two git calls the way its test does, and fails like it would.
B10_UV = """#!/bin/sh
[ "$1" = run ] || exit 0
dirty=$(git status --porcelain --untracked-files=all -- src) || exit 3
[ -z "$dirty" ] || exit 4
git rev-parse HEAD >/dev/null || exit 5
exit 0
"""


def _git(repo: Path, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          env={**os.environ, **IDENTITY}, check=True)
    return done.stdout.strip()


def _script(tmp_path: Path, uv_text: str) -> tuple[Path, Path]:
    """The script with B05T's two fixed lines pointed at a temporary home and a fake uv."""
    home, bin_dir = tmp_path / "home", tmp_path / "bin"
    home.mkdir()
    bin_dir.mkdir()
    uv = bin_dir / "uv"
    uv.write_text(uv_text)
    uv.chmod(0o755)
    text = SCRIPT.read_text()
    assert text.count("\nBASE=/var/lib/chronos-tester\n") == 1
    assert text.count("\nSAFE_PATH=/usr/local/bin:/usr/bin:/bin\n") == 1
    text = text.replace("\nBASE=/var/lib/chronos-tester\n", f"\nBASE={home}\n")
    text = text.replace("\nSAFE_PATH=/usr/local/bin:/usr/bin:/bin\n", f"\nSAFE_PATH={bin_dir}:/usr/bin:/bin\n")
    script = tmp_path / "chronos-test"
    script.write_text(text)
    script.chmod(0o755)
    return script, home


def _run(script: Path, archive: bytes, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["bash", str(script), *args], input=archive, capture_output=True,
                          env={**os.environ, "GH_TOKEN": "secret-push-token"}, check=False)


def _small_repo(tmp_path: Path) -> tuple[Path, str]:
    repo = tmp_path / "src-repo"
    (repo / "v2" / "src").mkdir(parents=True)
    (repo / "v2" / "tests").mkdir()
    (repo / "v2" / "src" / "x.py").write_text("X = 1\n")
    (repo / "v2" / "tests" / "test_x.py").write_text("def test_x():\n    pass\n")
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "small")
    return repo, _git(repo, "rev-parse", "HEAD")


def _archive_of(repo: Path, commit: str) -> bytes:
    return subprocess.run(["git", "-C", str(repo), "archive", commit], capture_output=True,
                          check=True).stdout


def _plain_tar() -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tf:
        data = b"def test_x():\n    pass\n"
        info = tarfile.TarInfo("v2/tests/test_x.py")
        info.size = len(data)
        tf.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def _log(tmp_path: Path) -> list[dict[str, str]]:
    calls, cur = [], {}
    for line in (tmp_path / "uv.log").read_text().splitlines():
        key, _, value = line.partition("=")
        if key == "call" and cur:
            calls.append(cur)
            cur = {}
        cur[key] = value
    if cur:
        calls.append(cur)
    return calls


# 1. The tester's repository.

def test_the_copy_is_a_one_commit_repository_named_after_the_archives_commit(tmp_path):
    script, home = _script(tmp_path, FAKE_UV.format(log=tmp_path / "uv.log"))
    repo, commit = _small_repo(tmp_path)
    done = _run(script, _archive_of(repo, commit), "suite")
    assert done.returncode == 0, done.stderr
    calls = _log(tmp_path)
    assert [c["call"] for c in calls] == ["sync", "run"]
    first = calls[0]
    assert first["rc"] == "0", first["head"]
    assert first["status"] == "[]", "the copy is not clean before uv sync"
    assert first["subject"] == f"chronos-test: archive of {commit}"
    assert first["remotes"] == "[]", "the tester's repository has a remote"
    assert "archive.tar" not in first["files"]
    assert first["files"].split() == ["v2/src/x.py", "v2/tests/test_x.py"]
    assert first["toplevel"].startswith(str(home)) and first["toplevel"].endswith("/tree")
    assert not [d for d in home.iterdir() if d.name.startswith("work.")], "the copy is left behind"


def test_a_tar_with_no_commit_id_names_an_unknown_commit(tmp_path):
    script, _ = _script(tmp_path, FAKE_UV.format(log=tmp_path / "uv.log"))
    done = _run(script, _plain_tar(), "ruff")
    assert done.returncode == 0, done.stderr
    first = _log(tmp_path)[0]
    assert first["rc"] == "0"
    assert first["subject"] == "chronos-test: archive of an unknown commit"
    assert first["status"] == "[]"


# 2. B10's test, for real.

def test_b10s_git_calls_pass_through_the_script(tmp_path):
    script, _ = _script(tmp_path, B10_UV)
    repo, commit = _small_repo(tmp_path)
    done = _run(script, _archive_of(repo, commit), "suite")
    assert done.returncode == 0, done.stderr


# 3. No hook runs.

def test_the_commit_runs_no_hook():
    text = SCRIPT.read_text()
    commit_lines = [line for line in text.splitlines() if re.search(r"\bcommit\b.*-m|\bcommit -q", line)]
    assert commit_lines, "no commit line in chronos-test.sh"
    assert all("--no-verify" in line for line in commit_lines)
    assert "core.hooksPath=/dev/null" in text


# 4. The service.

def test_the_service_makes_nothing_world_readable():
    lines = SERVICE.read_text().splitlines()
    assert "UMask=0007" in lines
    assert "UMask=0002" not in lines


# 5. The HANDBOOK.

def _section_2a() -> str:
    text = HANDBOOK.read_text()
    start = text.index("Create the three users")
    return text[start:text.index("4. **Sign Codex in", start)]


def test_step_2_gives_other_users_no_access():
    section = _section_2a()
    assert "sudo chmod 2770 /var/lib/chronos-codex\n" in section
    assert "sudo chmod -R o-rwx /var/lib/chronos-codex/repo\n" in section
    assert "2775" not in section


@pytest.mark.parametrize("line", [
    "sudo -u chronos-tester ls /var/lib/chronos-codex",
    "sudo -u chronos-tester cat /var/lib/chronos-codex/repo/.git/config",
    "sudo -u chronos-tester ls /home/chronos-agent/.codex",
    "sudo grep -nE 'github_pat_|ghp_|x-access-token' /var/lib/chronos-codex/repo/.git/config",
])
def test_the_access_check_is_in_step_3(line):
    section = _section_2a()
    step3 = section[section.index("3. **The sudo rule"):]
    assert f"   {line}\n" in step3
    assert "Permission denied" in step3
    assert "must print nothing" in step3


# 6. No token in git config, from the code.

@pytest.mark.parametrize("name", ["codex_runner.py", "branch_ops.py", "lock.py"])
def test_the_runner_code_never_writes_a_credential_into_git_config(name):
    text = (LOOP / name).read_text()
    for needle in ("remote add", '"remote", "add"', "set-url", "x-access-token", "credential.helper"):
        assert needle not in text, f"{name} contains {needle!r}"
    for call in re.findall(r"_git\([^)]*\)|\[\"git\"[^\]]*\]", text):
        assert "GH_TOKEN" not in call and "GITHUB_TOKEN" not in call, f"{name}: {call}"
