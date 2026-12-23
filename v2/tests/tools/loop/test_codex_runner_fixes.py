"""B05R known answer 4 (amendment #150): two fixes to B05Q's runner, from Codex's review of #152.

1. The service runs ``--repo .``. Step 1's test run then used the relative
   ``v2/.venv/bin/python`` from inside a temporary checkout, and the round crashed.
2. A stale-lock resume skipped the tick limit.
"""

from __future__ import annotations

import io
import os
import subprocess
import sys
import tarfile
from pathlib import Path

import chain
import codex_runner as cr
import pytest
from chain import Pull

pytestmark = pytest.mark.usefixtures("bare_repositories_allowed")  # B05V

BUILD = "B98"
IDENTITY = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t.invalid",
            "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t.invalid"}
FAKE = '''\
import json, sys
from pathlib import Path
wt = Path(sys.argv[1])
(wt / "v2/tests").mkdir(parents=True, exist_ok=True)
(wt / "v2/tests/test_x.py").write_text("def test_x():\\n    assert False\\n")
(wt / ".codex-steps.json").write_text(json.dumps({"steps": [
    {"subject": "B98 step 1: tests", "paths": ["v2/tests/test_x.py"]}]}))
'''


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          env={**os.environ, **IDENTITY}, check=True).stdout.strip()


def test_a_relative_repo_completes_a_build_round(tmp_path, monkeypatch):
    origin, work = tmp_path / "origin.git", tmp_path / "work"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "v2-build", str(origin)], check=True)
    subprocess.run(["git", "clone", "-q", str(origin), str(work)], check=True, capture_output=True)
    git(work, "checkout", "-q", "-b", "v2-build")
    (work / "docs/v2/build/specs").mkdir(parents=True)
    (work / "docs/v2/build/specs/B98-x.md").write_text("# B98 spec\n")
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", "base")
    git(work, "push", "-q", "origin", "v2-build")
    fake = tmp_path / "fake_codex.py"
    fake.write_text(FAKE)
    seen = []

    def sh(argv, cwd, env=None, stdin=None):  # B05T: the tester gets an archive on stdin
        if "tests" in argv and "tests/test_x.py" in argv:
            seen.append(stdin)
            assert not any(a.endswith("/python") for a in argv), f"no interpreter path is passed: {argv}"
            with tarfile.open(fileobj=io.BytesIO(stdin)) as tf:
                names = tf.getnames()
            assert "v2/tests/test_x.py" in names, "the tester gets step 1's archive"
            return 1, "1 failed"
        return 0, "ok"

    monkeypatch.chdir(work)
    ok = cr.run_round(Path("."), cr.Work("ROUND", "next", BUILD, "build", new=True, ticks_allowed=3),
                      session="test", spec="docs/v2/build/specs/B98-x.md",
                      codex_cmd=[sys.executable, str(fake), "{worktree}"], gh=lambda *a: "", sh=sh)
    assert ok is True and seen
    step1 = git(origin, "log", "-1", "--format=%B", "claude/b98")
    assert "Step-1 tests: 1 failed" in step1


def test_a_stale_resume_with_no_ticks_left_is_the_ticks_halt():
    p = Pull(number=7, build=BUILD, head="a" * 40, state="building", ticks=3, ticks_allowed=3,
             checks=dict.fromkeys(chain.REQUIRED_CHECKS, "pass"), codex="none", blocking=0,
             asked_since_head=False, notices=frozenset(), builder="codex")
    work = cr.work_for((p,), {}, frozenset({BUILD}))
    assert (work.kind, work.build, work.ticks_allowed) == ("HALT_TICKS", BUILD, 3)
