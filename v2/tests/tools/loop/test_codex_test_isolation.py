"""B05T known answers: the Codex runner runs Codex's code only as ``chronos-tester``.

Codex P1 on #152: ruff, the suite and step 1's tests ran Codex-written code as
``chronos-runner``, which holds the push token. A process under the same uid can
read the runner's token from ``/proc/<pid>/environ``. So the runner pipes a
``git archive`` of the commit to ``/usr/local/bin/chronos-test`` through
``sudo -u chronos-tester``, and never runs ``uv``, ``pytest`` or ``ruff`` itself.
"""

from __future__ import annotations

import io
import os
import shutil
import stat
import subprocess
import sys
import tarfile
from pathlib import Path

import codex_runner as cr
import pytest

pytestmark = pytest.mark.usefixtures("bare_repositories_allowed")  # B05V

REPO_ROOT = Path(__file__).resolve().parents[4]
VPS = REPO_ROOT / "v2" / "tools" / "loop" / "vps"
SCRIPT = VPS / "chronos-test.sh"
HANDBOOK = REPO_ROOT / "docs" / "v2" / "build" / "HANDBOOK.md"
BUILD, BRANCH, HEAD = "B98", "claude/b98", "a" * 40
WRAPPER = ["sudo", "-n", "-u", "chronos-tester", "--", "/usr/local/bin/chronos-test"]
IDENTITY = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t.invalid",
            "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t.invalid"}
FAKE_CODEX = '''\
import json, sys
from pathlib import Path
wt = Path(sys.argv[1])
for rel, text in (("v2/tests/test_x.py", "def test_x():\\n    assert False\\n"), ("v2/src/x.py", "X = 1\\n")):
    f = wt / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(f.read_text() + "# again\\n" if f.exists() else text)
(wt / ".codex-steps.json").write_text(json.dumps({"steps": [
    {"subject": "B98 step 1: tests", "paths": ["v2/tests/test_x.py"]},
    {"subject": "B98 step 2: code", "paths": ["v2/src/x.py"]}]}))
'''


def git(repo: Path, *args: str) -> str:
    run = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                         env={**os.environ, **IDENTITY}, check=False)
    assert run.returncode == 0, f"git {' '.join(args)}: {run.stderr}"
    return run.stdout.strip()


class Recorder:
    """A fake ``sh`` that records every command, its env and its standard input."""

    def __init__(self):
        self.calls: list[dict] = []

    def __call__(self, argv, cwd, env=None, stdin=None):
        self.calls.append({"argv": list(argv), "env": dict(env or {}), "stdin": stdin})
        if argv[:len(WRAPPER)] == WRAPPER and argv[len(WRAPPER)] == "tests":
            return 1, "F\n1 failed in 0.01s\n"
        return 0, "All checks passed!\n1 passed in 0.01s\n"


@pytest.fixture
def world(tmp_path, monkeypatch):
    origin, work = tmp_path / "origin.git", tmp_path / "work"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "v2-build", str(origin)], check=True)
    subprocess.run(["git", "clone", "-q", str(origin), str(work)], check=True, capture_output=True)
    git(work, "checkout", "-q", "-b", "v2-build")
    (work / "docs/v2/build/specs").mkdir(parents=True)
    (work / "docs/v2/build/specs/B98-x.md").write_text("# B98 spec\n")
    (work / "docs/v2/CHANGELOG.md").write_text("# Changelog\n")
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", "base")
    git(work, "push", "-q", "origin", "v2-build")
    fake = tmp_path / "fake_codex.py"
    fake.write_text(FAKE_CODEX)
    monkeypatch.setenv("GH_TOKEN", "secret-push-token")
    rec = Recorder()

    def run(item=None):
        item = item or cr.Work("ROUND", "next", BUILD, "build", new=True, ticks_allowed=3)
        return cr.run_round(work, item, session="t", spec="docs/v2/build/specs/B98-x.md",
                            codex_cmd=[sys.executable, str(fake), "{worktree}"], gh=lambda *a: "", sh=rec)

    return origin, work, rec, run


# 1. Who runs what --------------------------------------------------------------


def test_every_command_that_runs_branch_code_goes_through_the_tester(world):
    origin, _work, rec, run = world
    assert run() is True
    fix = cr.Work("ROUND", "a required check failed", BUILD, "fix-checks", pr=7, head=HEAD,
                  ticks_allowed=3, details="tests")
    assert run(fix) is True
    argvs = [c["argv"] for c in rec.calls]
    assert argvs, "the round ran nothing through sh"
    for argv in argvs:
        assert argv[:len(WRAPPER)] == WRAPPER, f"not through the tester: {argv}"
    kinds = [a[len(WRAPPER)] for a in argvs]
    assert kinds.count("ruff") == 2 and kinds.count("suite") == 2 and kinds.count("tests") == 1
    joined = [" ".join(a) for a in argvs]
    for word in ("uv sync", "uv run", "pytest", ".venv/bin/python"):
        assert not any(word in j for j in joined), f"{word!r} ran outside the wrapper"
    step1 = git(origin, "log", "--format=%B", "--grep=B98 step 1", BRANCH)
    assert "Step-1 tests: 1 failed, 0 passed" in step1


def test_step_one_tests_are_named_relative_to_v2(world):
    _, _, rec, run = world
    run()
    tests_call = next(c for c in rec.calls if c["argv"][len(WRAPPER)] == "tests")
    assert tests_call["argv"][len(WRAPPER) + 1:] == ["tests/test_x.py"]


# 2. The archive ----------------------------------------------------------------


def _names(tar_bytes: bytes) -> list[str]:
    with tarfile.open(fileobj=io.BytesIO(tar_bytes)) as tf:
        return tf.getnames()


def test_the_tester_gets_git_archive_of_the_commit_and_nothing_else(tmp_path):
    repo = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    (repo / "v2/tests").mkdir(parents=True)
    (repo / "v2/tests/test_a.py").write_text("def test_a():\n    pass\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "one")
    (repo / "planted.txt").write_text("untracked\n")
    (repo / "v2/.venv/bin").mkdir(parents=True)
    (repo / "v2/.venv/bin/python").write_text("")
    (repo / ".codex-steps.json").write_text("{}")
    rec = Recorder()
    code, out = cr.run_tester(repo, "HEAD", ["suite"], rec)
    assert code == 0 and "1 passed" in out
    (call,) = rec.calls
    assert call["argv"] == [*WRAPPER, "suite"]
    expected = subprocess.run(["git", "-C", str(repo), "archive", "--format=tar", "HEAD"],
                              capture_output=True, check=True).stdout
    assert call["stdin"] == expected
    names = _names(call["stdin"])
    assert "v2/tests/test_a.py" in names
    assert not any(n.startswith((".git", "v2/.venv")) or n in ("planted.txt", ".codex-steps.json")
                   for n in names)


# 3. The environment -------------------------------------------------------------


def test_no_command_carries_the_push_token(world):
    _, _, rec, run = world
    run()
    for call in rec.calls:
        assert "GH_TOKEN" not in call["env"]
        assert not any("secret-push-token" in v for v in call["env"].values())
        assert not any("secret-push-token" in a for a in call["argv"])


def test_the_real_sh_hands_sudo_a_clean_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("GH_TOKEN", "secret-push-token")
    code, out = cr._sh(["env"], tmp_path)
    assert code == 0
    assert "secret-push-token" not in out and "GH_TOKEN" not in out


# 4. Hooks -------------------------------------------------------------------------


def test_commit_steps_never_runs_a_hook(tmp_path):
    repo = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    (repo / "a.txt").write_text("a\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    marker = tmp_path / "hook-ran"
    for name in ("pre-commit", "commit-msg", "post-commit"):
        hook = repo / ".git/hooks" / name
        hook.write_text(f"#!/bin/sh\ntouch {marker}\nexit 1\n")
        hook.chmod(hook.stat().st_mode | stat.S_IXUSR)
    (repo / "b.txt").write_text("b\n")
    cr.commit_steps(repo, [{"subject": "B98 step 2: code", "paths": ["b.txt"]}], False, Recorder())
    assert git(repo, "log", "-1", "--format=%s") == "B98 step 2: code"
    assert not marker.exists(), "a hook ran"


# 5. chronos-test.sh ----------------------------------------------------------------


FAKE_UV = """#!/bin/sh
{{ printf 'argv=%s\\n' "$*"; printf 'cwd=%s\\n' "$(pwd)"; printf 'tz=%s\\n' "$TZ";
  printf 'token=%s\\n' "${{GH_TOKEN:-}}"; }} >> "{log}"
exit $(cat "{code}")
"""


@pytest.fixture
def tester(tmp_path):
    """The script with its two fixed lines pointed at a temporary home and a fake uv."""
    home, bin_dir, log, code = tmp_path / "home", tmp_path / "bin", tmp_path / "uv.log", tmp_path / "code"
    home.mkdir()
    bin_dir.mkdir()
    code.write_text("0")
    uv = bin_dir / "uv"
    uv.write_text(FAKE_UV.format(log=log, code=code))
    uv.chmod(0o755)
    text = SCRIPT.read_text()
    assert text.count("\nBASE=/var/lib/chronos-tester\n") == 1
    assert text.count("\nSAFE_PATH=/usr/local/bin:/usr/bin:/bin\n") == 1
    text = text.replace("\nBASE=/var/lib/chronos-tester\n", f"\nBASE={home}\n")
    text = text.replace("\nSAFE_PATH=/usr/local/bin:/usr/bin:/bin\n", f"\nSAFE_PATH={bin_dir}:/usr/bin:/bin\n")
    script = tmp_path / "chronos-test"
    script.write_text(text)
    script.chmod(0o755)
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tf:
        data = b"def test_x():\n    pass\n"
        info = tarfile.TarInfo("v2/tests/test_x.py")
        info.size = len(data)
        tf.addfile(info, io.BytesIO(data))
    archive = buf.getvalue()

    def run(*args: str, exit_code: int = 0):
        code.write_text(str(exit_code))
        if log.exists():
            log.unlink()
        done = subprocess.run(["bash", str(script), *args], input=archive, capture_output=True,
                              env={**os.environ, "GH_TOKEN": "secret-push-token"}, check=False)
        return done.returncode, (log.read_text() if log.exists() else ""), home

    return run


@pytest.mark.parametrize(("args", "expected"), [
    (("ruff",), "argv=run ruff check ."),
    (("suite",), "argv=run pytest -q -p no:cacheprovider"),
    (("tests", "tests/test_x.py"), "argv=run pytest -q -p no:cacheprovider tests/test_x.py"),
])
def test_the_script_runs_the_right_uv_command_in_the_copy(tester, args, expected):
    code, log, home = tester(*args)
    assert code == 0, log
    lines = log.splitlines()
    assert lines[0] == "argv=sync -q --frozen --all-groups"
    assert expected in lines
    cwds = [line.removeprefix("cwd=") for line in lines if line.startswith("cwd=")]
    assert len(cwds) == 2 and all(c.startswith(f"{home}/work.") and c.endswith("/v2") for c in cwds)
    assert "tz=UTC" in lines
    assert not [d for d in home.iterdir() if d.name.startswith("work.")], "the copy is left behind"


@pytest.mark.parametrize("args", [("tests", "../x"), ("tests", "tests/../../x"), ("tests", "/etc/passwd"),
                                  ("tests",), ("bogus",), (), ("ruff", "extra")])
def test_the_script_refuses_anything_else(tester, args):
    code, log, _ = tester(*args)
    assert code == 2
    assert log == "", "uv ran"


def test_a_red_run_still_deletes_the_copy_and_passes_the_code_on(tester):
    code, _, home = tester("suite", exit_code=1)
    assert code == 1
    assert not [d for d in home.iterdir() if d.name.startswith("work.")]


def test_the_script_never_passes_the_callers_environment_on(tester):
    _, log, _ = tester("suite")
    assert "token=" in log and "token=secret-push-token" not in log


# 7. The shipped files ----------------------------------------------------------------


def test_the_service_lets_the_tester_write_its_home():
    service = (VPS / "chronos-codex.service").read_text()
    line = next(ln for ln in service.splitlines() if ln.startswith("ReadWritePaths="))
    assert "/var/lib/chronos-tester" in line.split("=", 1)[1].split()


def test_the_handbook_sets_the_tester_up():
    text = HANDBOOK.read_text()
    assert "useradd --system --create-home --home-dir /var/lib/chronos-tester --shell /usr/sbin/nologin" in text
    assert "chronos-runner ALL=(chronos-tester) NOPASSWD: /usr/local/bin/chronos-test" in text
    assert ("install -o root -g root -m 755 /var/lib/chronos-codex/repo/v2/tools/loop/vps/chronos-test.sh "
            "/usr/local/bin/chronos-test") in text
    assert "chmod 700 /var/lib/chronos-tester" in text


def test_the_script_is_a_bash_script_that_cleans_up():
    text = SCRIPT.read_text()
    assert text.startswith(("#!/usr/bin/env bash\n", "#!/bin/bash\n"))
    assert "trap" in text and "EXIT" in text and "mktemp -d" in text
    assert shutil.which("bash")
