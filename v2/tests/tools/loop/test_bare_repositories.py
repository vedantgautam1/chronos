"""B05V: every loop test that makes a bare repository passes under safe.bareRepository=explicit.

claude-code-action sets that in the runner's global git config, and git then refuses to
work inside a bare repository found by its current directory. The loop's tests that
make a bare "origin" opt in to ``bare_repositories_allowed`` (conftest.py). This test
runs every such file in a subprocess, with that setting and no other git config
entries, so a new file that forgets to opt in turns this test red.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

LOOP_TESTS = Path(__file__).resolve().parent
V2 = LOOP_TESTS.parents[2]


def _files_with_bare_repositories() -> list[str]:
    me = Path(__file__).resolve()
    return sorted(str(p.relative_to(V2)) for p in LOOP_TESTS.glob("*.py")
                  if p.resolve() != me and "--bare" in p.read_text())


def test_every_file_that_makes_a_bare_repository_passes_under_explicit(tmp_path):
    files = _files_with_bare_repositories()
    assert files, "no loop test makes a bare repository; this guard has nothing to check"
    config = tmp_path / "gitconfig"
    config.write_text("[safe]\n\tbareRepository = explicit\n"
                      "[user]\n\tname = bare-test\n\temail = bare-test@example.invalid\n")
    env = {k: v for k, v in os.environ.items()
           if k != "GIT_CONFIG_COUNT" and not k.startswith(("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_"))}
    env.update(GIT_CONFIG_GLOBAL=str(config), TZ="UTC")
    run = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *files],
                         cwd=V2, env=env, capture_output=True, text=True, check=False)
    tail = "\n".join((run.stdout + run.stderr).splitlines()[-40:])
    assert run.returncode == 0, f"under safe.bareRepository=explicit:\n{tail}"


def test_the_fixture_appends_after_earlier_entries(monkeypatch, request):
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "core.abbrev")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "12")
    request.getfixturevalue("bare_repositories_allowed")
    assert os.environ["GIT_CONFIG_COUNT"] == "2"
    assert (os.environ["GIT_CONFIG_KEY_0"], os.environ["GIT_CONFIG_VALUE_0"]) == ("core.abbrev", "12")
    assert (os.environ["GIT_CONFIG_KEY_1"], os.environ["GIT_CONFIG_VALUE_1"]) == ("safe.bareRepository", "all")
    got = subprocess.run(["git", "config", "--get", "safe.bareRepository"], capture_output=True,
                         text=True, check=False)
    assert got.stdout.strip() == "all"
