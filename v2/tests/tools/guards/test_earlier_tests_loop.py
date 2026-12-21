"""B05S known answers: the ``earlier-tests`` job and ``v2/tools/loop/``.

The loop's tests import from ``v2/tools/loop/`` (their ``conftest.py`` puts it
on ``sys.path``), so for them that folder plays the part the package plays for
every other test. When the base spec lets a pull request edit a loop test, the
job takes ``v2/tools/loop/**`` from the pull request too; otherwise, and for
``v2/tools/guards/**`` always, the base's copy stays.

Found on #143 (B05P): its edited ``test_two_builders.py`` was run against the
base's ``chain.py``.
"""

from __future__ import annotations

import earlier_tests

LOOP_TEST = "v2/tests/tools/loop/test_loopmod.py"
GUARDS_TEST = "v2/tests/tools/guards/test_guardmod.py"
EARLIER_TEST = "v2/tests/earlier/test_ok.py"

PATH_CONFTEST = (
    "import sys\n"
    "from pathlib import Path\n\n"
    "HERE = Path(__file__).resolve().parents[3] / 'tools' / '{tool}'\n"
    "if str(HERE) not in sys.path:\n"
    "    sys.path.insert(0, str(HERE))\n"
)


def tool_test(module: str, value: int) -> str:
    return f"import {module}\n\n\ndef test_{module}():\n    assert {module}.VALUE == {value}\n"


def seed_tool(repo, tool: str, module: str) -> None:
    """``v2/tools/<tool>/<module>.py`` with VALUE = 1, and a test that pins it."""
    repo.write(f"v2/tools/{tool}/{module}.py", "VALUE = 1\n")
    repo.write(f"v2/tests/tools/{tool}/conftest.py", PATH_CONFTEST.format(tool=tool))
    repo.write(f"v2/tests/tools/{tool}/test_{module}.py", tool_test(module, 1))


def seed_earlier(repo) -> None:
    repo.write(EARLIER_TEST, "def test_ok():\n    assert 1 == 1\n")


def run_job(repo, tmp_path, name, may_modify_tests):
    return earlier_tests.run(
        repo=repo.path,
        base_sha=repo.sha("v2-build"),
        head_sha=repo.sha(),
        workdir=tmp_path / f"job-{name}",
        may_modify_tests=may_modify_tests,
    )


def base_with(repo_factory, may_modify_tests, tool="loop", module="loopmod"):
    repo = repo_factory(may_modify_tests=may_modify_tests)
    seed_tool(repo, tool, module)
    seed_earlier(repo)
    repo.commit("earlier build: a tool module and the test that pins it")
    repo.checkout("claude/b05x", create=True)
    return repo


def test_a_listed_loop_test_meets_the_pull_requests_loop_code(repo_factory, tmp_path):
    """Known answer 1: the listed loop test and ``v2/tools/loop/`` both come
    from the pull request, so the edit meets the code it was written for."""
    repo = base_with(repo_factory, [LOOP_TEST])
    repo.write("v2/tools/loop/loopmod.py", "VALUE = 2\n")
    repo.write(LOOP_TEST, tool_test("loopmod", 2))
    repo.commit("B05X: loop code and its test, as the spec allows")
    result = run_job(repo, tmp_path, "listed", [LOOP_TEST])
    assert result.ok, f"reason: {result.reason} failed={result.failed_ids}"
    assert set(result.ran_ids) == set(result.base_ids)


def test_without_the_listing_the_loop_code_stays_the_bases(repo_factory, tmp_path):
    """Known answer 2: nothing listed, so the base's loop test meets the base's
    ``loopmod.py`` (green), although the head changed it."""
    repo = base_with(repo_factory, [])
    repo.write("v2/tools/loop/loopmod.py", "VALUE = 2\n")
    repo.commit("B05X: loop code only")
    result = run_job(repo, tmp_path, "unlisted", [])
    assert result.ok, f"reason: {result.reason} failed={result.failed_ids}"


def test_guards_are_never_taken_from_the_pull_request(repo_factory, tmp_path):
    """Known answer 3: a listed guards test is taken, but ``v2/tools/guards/``
    is not, so the edit meets the base's guards and fails."""
    repo = base_with(repo_factory, [GUARDS_TEST], tool="guards", module="guardmod")
    repo.write("v2/tools/guards/guardmod.py", "VALUE = 2\n")
    repo.write(GUARDS_TEST, tool_test("guardmod", 2))
    repo.commit("B05X: guards code and its test")
    result = run_job(repo, tmp_path, "guards", [GUARDS_TEST])
    assert not result.ok, f"the job must be red; reason: {result.reason}"
    assert any("test_guardmod" in t for t in result.failed_ids), result.failed_ids


def test_a_listing_outside_the_loop_takes_no_loop_code(repo_factory, tmp_path):
    """Known answer 4: a listed test elsewhere does not bring the loop folder;
    the base's loop test meets the base's ``loopmod.py``."""
    repo = base_with(repo_factory, [EARLIER_TEST])
    repo.write("v2/tools/loop/loopmod.py", "VALUE = 2\n")
    repo.write(EARLIER_TEST, "def test_ok():\n    assert 2 == 2\n")
    repo.commit("B05X: an earlier test the spec allows, and a loop change")
    result = run_job(repo, tmp_path, "elsewhere", [EARLIER_TEST])
    assert result.ok, f"reason: {result.reason} failed={result.failed_ids}"


GIT_TEST = (
    "import subprocess\n"
    "from pathlib import Path\n\n"
    "ROOT = Path(__file__).resolve().parents[2]\n\n\n"
    "def git(*args):\n"
    "    return subprocess.run(\n"
    "        ('git', '-C', str(ROOT), *args), capture_output=True, text=True, check=True\n"
    "    ).stdout\n\n\n"
    "def test_its_own_checkout_is_clean_and_committed():\n"
    "    assert git('status', '--porcelain') == ''\n"
    "    assert len(git('rev-parse', 'HEAD').strip()) == 40\n"
)


def test_the_hybrid_tree_is_a_git_repository(repo_factory, tmp_path):
    """Known answer 5: a base test that reads its own checkout passes."""
    repo = repo_factory()
    repo.write("v2/tests/earlier/test_checkout.py", GIT_TEST)
    repo.commit("earlier build: a test that reads its own checkout")
    repo.checkout("claude/b05x", create=True)
    repo.write(
        "v2/src/chronos2/core/canonical.py", "def canon(x):\n    return x  # same\n"
    )
    repo.commit("B05X: a package change")
    result = run_job(repo, tmp_path, "git", [])
    assert result.ok, (
        f"reason: {result.reason} failed={result.failed_ids}\n{result.output[-1500:]}"
    )
