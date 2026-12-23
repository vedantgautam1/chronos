```yaml
id: B05V
title: "The loop's tests that work inside bare repositories allow it themselves, so they pass where git sets safe.bareRepository=explicit"
size: M               # amended 22 Dec: S -> M, 11 files with the two below (S allows 8)
model: opus
who: founder          # run by hand: the loop's own tests (21 Dec)
needs: [B05R]
ticks: 3
touches:
  - v2/tests/tools/loop/conftest.py                  # one plain fixture, no autouse
  - v2/tests/tools/loop/test_branch_ops.py           # one pytestmark line
  - v2/tests/tools/loop/test_branch_ops_clear.py     # one pytestmark line
  - v2/tests/tools/loop/test_codex_runner.py         # one pytestmark line
  - v2/tests/tools/loop/test_codex_runner_fixes.py   # one pytestmark line
  - v2/tests/tools/loop/test_halt_answers.py         # one pytestmark line (amended 22 Dec)
  - v2/tests/tools/loop/test_codex_test_isolation.py  # one pytestmark line (amended 22 Dec)
  - v2/tests/tools/loop/test_bare_repositories.py    # new
may_modify_tests:
  - v2/tests/tools/loop/conftest.py
  - v2/tests/tools/loop/test_branch_ops.py
  - v2/tests/tools/loop/test_branch_ops_clear.py
  - v2/tests/tools/loop/test_codex_runner.py
  - v2/tests/tools/loop/test_codex_runner_fixes.py
  - v2/tests/tools/loop/test_halt_answers.py         # amended 22 Dec
  - v2/tests/tools/loop/test_codex_test_isolation.py  # amended 22 Dec
adds_dependencies: []
```

# B05V — bare repositories in the loop's tests

*Found on #146 (B20), 21 Dec 2026: the agent's final-tree check gave 17 failures. Asked for by the founder on 21 Dec, preferring "the tests fixing themselves, so they pass on any machine".*

## Amendment, 22 Dec: two newer files, and the size

Found at the start of the build, before any change [Certain — run on v2-build 7e4ecf1, 22 Dec]. Two loop test files written after this spec (B05T's and B05W's) also work inside a bare repository:
- `test_halt_answers.py` (13 tests);
- `test_codex_test_isolation.py` (1 test).

Under the same `GIT_CONFIG_GLOBAL`, `TZ=UTC uv run pytest -q tests/tools/loop` now gives **31 failures** across six files (5 + 7 + 4 + 1 + 13 + 1), with 627 passed. The other `--bare` files pass: the three lock files (B05E's own helpers) and `test_facts_main.py`.

So:
- **The two newer files** opt in the same way, with one `pytestmark` line each. They're added to `touches` and `may_modify_tests`.
- **Wherever this spec says "the four files" or "17",** read "the six files" and "31".
- **Size:** with them, the build changes 11 files (the conftest, six opted-in files, the new guard test, and report, CHANGELOG and status), over S's 8. It becomes **M, 3 ticks**. The code and test lines stay far inside S.

## Why

- **What happened** [Certain — read, B20's halt on `claude/b20` 63db16d; reproduced 21 Dec]:
  - claude-code-action sets `safe.bareRepository=explicit` in the runner's global git config. The workflow keeps that setting on purpose (`v2-agent-build.yml`, the comment above "Build").
  - Under it, git refuses to work inside a bare repository found by its current directory (`cannot use bare repository`).
  - 17 tests in four files run git, directly or through the code under test, inside the bare "origin" they create: `test_branch_ops.py` (5), `test_branch_ops_clear.py` (7), `test_codex_runner.py` (4) and `test_codex_runner_fixes.py` (1).
  - With `GIT_CONFIG_GLOBAL` pointing at a file holding only that setting, `TZ=UTC uv run pytest -q tests/tools/loop` gives exactly those 17 failures, 490 passed.
  - GitHub's `tests` job doesn't set it, so the checks stay green. But every agent build's final-tree check is red, and B20 halted on it twice.
- **Why the tests and not the runner:** the lock tests (B05E) already allow bare repositories in their own git environment, through `GIT_CONFIG_COUNT`/`KEY`/`VALUE`, and they pass on that runner. The four files above came later and never did. Fixing the tests makes them pass on any machine with that setting. Changing the runner would fix only one machine and loosen a protection the action chose.

## Read first

- `docs/v2/build/specs/README.md`, in full.
- `v2/tests/tools/loop/conftest.py`: its docstring. Fixtures and helpers only: no `pytest_*` hooks, no `autouse`.
- `v2/tests/tools/loop/test_lock.py`: `_git_env`, the B05E pattern.
- The four files above: how each makes its bare remote, and which git calls run inside it.

## Deliver

1. **A fixture in `conftest.py`, `bare_repositories_allowed`**, not autouse. Through `monkeypatch.setenv`, it appends one entry, `safe.bareRepository=all` (git's default), to `GIT_CONFIG_COUNT`/`GIT_CONFIG_KEY_<n>`/`GIT_CONFIG_VALUE_<n>`, after any entries already there, as B05E's helpers do. The code under test inherits it, since `branch_ops`, `lock` and `codex_runner` run git with `os.environ`. The docstring says why, and that it changes git's config for that test only.
2. **The four files opt in**, each with one line: `pytestmark = pytest.mark.usefixtures("bare_repositories_allowed")`. Nothing else in them changes: no assertion, known answer or case.
3. **`test_bare_repositories.py`**, the guard against a fifth file. It:
   - finds every file under `v2/tests/tools/loop/` whose text contains `--bare`, except itself;
   - runs them in one `python -m pytest -q -p no:cacheprovider` subprocess, from `v2/`, with `TZ=UTC`, `GIT_CONFIG_GLOBAL` set to a temporary file holding `[safe] bareRepository = explicit` plus a test identity, and every `GIT_CONFIG_COUNT`/`KEY_*`/`VALUE_*` removed from the environment it passes;
   - asserts the run exits 0, and shows the run's last 40 lines when it doesn't.

## Steps

1. Red: `test_bare_repositories.py`. On v2-build it fails with the 17 failures named above. Commit, with the red output in the message.
2. The fixture and the four `pytestmark` lines: green. Commit.
3. Report, CHANGELOG, status. Commit.

## Known answers and checks

1. **Red first:** on v2-build, `test_bare_repositories.py` fails, and its output names exactly the 17 tests above.
2. **Green:** after step 2 it passes. So does the whole loop folder, run by hand under the same `GIT_CONFIG_GLOBAL`: `507 passed` (or the folder's count at the time), 0 failed.
3. **Without the setting:** the whole suite is unchanged (same pass count plus the new test) with no `GIT_CONFIG_GLOBAL`.
4. **The fixture leaves earlier entries alone:** with `GIT_CONFIG_COUNT=1` and an entry 0 already in the environment, a test using the fixture sees `GIT_CONFIG_COUNT=2`, entry 0 unchanged and entry 1 `safe.bareRepository=all`. Through `git config --get safe.bareRepository`, it gives `all`.
5. **The four files' diffs** are one import (if needed) and one `pytestmark` line each.
6. **Guards:** all seven pass. In particular, `plumbing` (no hook, no `pytest_plugins`) and `frozen_files` (every edited test is in `may_modify_tests` and `touches`). **Full suite and ruff:** green.

## Not in this build

- `v2-agent-build.yml` and the runner's git config. The action's protection stays.
- The lock tests' own helpers (B05E). They already pass; folding them into the fixture would edit three more frozen tests for nothing.
- B05T's tests. B05T builds after this, and its new tests that work inside a bare repository opt in the same way. `test_bare_repositories.py` makes sure of it.

## Halt if

- A test still fails under the setting after it opts in. That would mean the code under test, not the test, works inside a bare repository; that's a different fix, and the founder chooses.
- Making a file pass needs more than the `pytestmark` line.

## For the gate

- What this changes: git's config for the tests that opt in, and only for the duration of each test (`monkeypatch`). It sets git's own default, `all`.
- What it proves: any loop test that works inside a bare repository passes on a machine with `safe.bareRepository=explicit`, such as claude-code-action's runner.
