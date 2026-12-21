```yaml
id: B05S
title: "The earlier-tests job takes v2/tools/loop from the pull request when the spec lets it edit a loop test, and runs in a git repository"
size: S
model: opus
who: founder          # run by hand: it changes v2/tools/guards (20 Dec)
needs: [B05L]
ticks: 2
touches:
  - v2/tools/guards/earlier_tests.py
  - v2/tools/guards/run_all.py
  - v2/tests/tools/guards/test_earlier_tests_loop.py    # new
may_modify_tests: []
adds_dependencies: []
```

# B05S — earlier-tests and the loop's own code

*Found on #143 (B05P), 17 Dec 2026. Asked for by the founder on 20 Dec (option 2).*

## Why

- **What happened** [Certain — run, #143 earlier-tests job 154653006554]:
  1. Spec amendment #141 lets B05P edit `v2/tests/tools/loop/test_two_builders.py`.
  2. The earlier-tests job took that file from the pull request, as `may_modify_tests` says.
  3. It ran the file against the **base's** `v2/tools/loop/chain.py`. From the pull request the job takes only the package, the migrations, the two dependency files and the listed test files.
  4. Two of B05P's edited tests failed: `test_a_green_codex_pull_is_not_sent_to_codex` and `test_the_reviewer_is_always_the_other_vendor`. They describe B05P's `chain.py`, and the base's `chain.py` predates B05P.
- **Why this is the job's fault, not B05P's** [Certain — read]: the loop's tests import from `v2/tools/loop/` (their `conftest.py` puts it on `sys.path`). For those tests, that folder plays the part the package plays for every other test. So an edited loop test can only pass against the loop code it was written for.
- **A second break, found while writing this spec** [Certain — run, #145 earlier-tests, 21 Dec]: since B10 (#134), every pull request's earlier-tests is red, a spec-only one included. B10's `test_code_coordinate_of_this_repository` runs `git status` in its own checkout. The hybrid tree is a `git archive` export with no `.git`, so git exits 128.
- **The cost:** every by-hand build that changes `v2/tools/loop` and edits a loop test is red until bypassed. That means B05P now, and B05Q and B05R next.

## Read first

- `docs/v2/build/specs/README.md`, in full.
- `v2/tools/guards/earlier_tests.py`: the module docstring (red-team finding f), `FROM_HEAD_DIRS`, `FROM_HEAD_FILES` and `_build_hybrid`.
- `v2/tools/guards/run_all.py`: `_earlier_tests`.
- `v2/tests/tools/guards/test_earlier_tests.py`: its fixtures.

## Deliver

1. **The rule.** When the base spec's `may_modify_tests` lists at least one path under `v2/tests/tools/loop/`, the hybrid tree also takes `v2/tools/loop/**` from the pull request, as a whole folder, the way it takes `v2/src/chronos2`.
   - Otherwise `v2/tools/loop/` stays the base's copy, as now.
   - A listed path anywhere else (for example `v2/tests/tools/guards/…`) takes no code folder.
2. **Never from the pull request:** `v2/tools/guards/**`, in every case.
   - A spec that lists a test under `v2/tests/tools/guards/` still runs it against the base's guards.
   - The new path is a constant beside `FROM_HEAD_DIRS`, not a pattern the spec supplies.
3. **Said where it's read.**
   - When the rule applies, `_earlier_tests` prints one line: `  v2/tools/loop/ is taken from this pull request: the base spec lets it edit a loop test.`
   - The failure text ("everything under v2/ except the package, …") names `v2/tools/loop/` when it was taken.
   - The module docstring gains the exception in one bullet.
4. **The hybrid tree is a git repository** (the second break). After it is built, the job runs `git init` in it and commits the whole tree as one commit with a fixed throwaway identity. So a test that reads its own checkout sees a clean, committed tree.
   - The commit is made from the hybrid tree alone. Nothing beyond the paths above comes from the pull request, and no history comes with it.
5. **Unchanged:** everything else in the job, including the collected-set comparison, plugins off, the base's pytest settings, the conftest cut-off, and every other path.

## Steps

1. `test_earlier_tests_loop.py`, committed red.
2. `earlier_tests.py` and `run_all.py` (green; every existing guards test green unchanged).
3. Report, CHANGELOG and status. Then the full suite, ruff and guards; status `needs_review`.

## Known answers and checks

Each case is a temp repository from the existing `repo_factory`. The base has `v2/tools/loop/mod.py` with `VALUE = 1` and a loop test that asserts `mod.VALUE == 1`. The head changes both to `2`.

1. **The listed loop test is taken, with the loop code:**
   - with `may_modify_tests: [v2/tests/tools/loop/test_mod.py]` → the job is green.
2. **Without the listing, the loop code stays the base's:**
   - the head changes only `mod.py` (to `VALUE = 2`), with `may_modify_tests: []` → green. The base's test met the base's `mod.py`, so the folder was not taken.
3. **Guards are never taken:**
   - the same shape under `v2/tools/guards/` and `v2/tests/tools/guards/`, with the guards test listed → red. The head's edited test runs against the base's `v2/tools/guards/`.
4. **A listing outside the loop takes no loop code:**
   - a listed test under `v2/tests/earlier/`, plus a head change to `mod.py` (to `VALUE = 2`) with the loop test unchanged → green. The folder was not taken, so the base's loop test met the base's `mod.py`.
5. **The hybrid tree is a git repository:** a base test that asserts `git status --porcelain` is empty and `git rev-parse HEAD` succeeds in its own checkout → green.
6. **The base's tests still all run:** with the rule applied, the set that ran equals the set the base collects (the existing comparison, unchanged).
7. **Everything that was green stays green:** `test_earlier_tests.py` passes unchanged.
8. **Guards:** all seven pass. **Full suite and ruff:** green.
9. **After merge, for the founder:** #143 is brought up to date with v2-build, and its earlier-tests job is re-run and green.

## Not in this build

- Taking any other tools folder (`v2/tools/v1_oracle`, `v2/tools/guards`) from the pull request.
- Changing what `may_modify_tests` may list, or who approves it.

## Halt if

- Keeping `test_earlier_tests.py` green would need an edit to it.
- The rule turns out to need any path from the pull request beyond `v2/tools/loop/**`.
- With both fixes in, an earlier test on v2-build still fails in the hybrid tree for a reason that has nothing to do with the pull request.

## For the gate

- What this widens: a spec that lists a loop test now lets that pull request's loop code meet the base's other loop tests. That's the same trust the job already gives the package. The reviewer's reading of the diff covers it, as for the package (the docstring's "what it still does not stop").
