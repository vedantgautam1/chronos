```yaml
id: B04E
title: "G2's move of main passes main's own guard: four loop test files back as they are on main, their git setting in one new file; frozen_files accepts on a move what a merged spec allowed; the level 3 list widened (V2-D65, V2-D68)"
size: S
model: opus
who: founder          # built by hand: the guards, the loop's tests and the level 3 list are 3e (V2-D57)
needs: [B04D]
ticks: 2
touches:
  - v2/tests/tools/loop/conftest.py                     # back to main's copy
  - v2/tests/tools/loop/test_lock.py                    # back to main's copy
  - v2/tests/tools/loop/test_lock_by_push.py            # back to main's copy
  - v2/tests/tools/loop/test_lock_release_marker.py     # back to main's copy
  - v2/tests/tools/conftest.py                          # new: the git setting the loop's tests need
  - v2/tools/guards/checks.py                           # frozen_files on a gate move
  - v2/tests/tools/guards/test_gate_move_frozen.py      # new
  - v2/tools/loop/level3.yaml                           # V2-D68: four hard paths added
  - v2/tests/tools/loop/test_levels.py                  # five assertions that pinned the old list
  - v2/tests/tools/loop/test_levels_wider.py            # new: V2-D68's known answers
  - v2/tests/tools/loop/test_chain_merge.py             # one row: stats/core.py is now blocked (29 Dec)
may_modify_tests:
  - v2/tests/tools/loop/conftest.py
  - v2/tests/tools/loop/test_lock.py
  - v2/tests/tools/loop/test_lock_by_push.py
  - v2/tests/tools/loop/test_lock_release_marker.py
  - v2/tests/tools/loop/test_levels.py
  - v2/tests/tools/loop/test_chain_merge.py             # added 29 Dec: the build's halt at step 3
  - v2/tests/tools/conftest.py                          # new, but listed so earlier-tests copies it into its hybrid tree (Codex, #233)
adds_dependencies: []
```

# B04E — G2's move of `main` passes its own check

> **29 Dec, the founder's approved deviation:** Deliver 4, 5 and 6 (V2-D68's list and its test rows) were not built here. They moved to B04G, after B04F lets `earlier-tests` accept a renamed test case. B04E merged without them (#235).

*The founder's decisions on the G2 write-up, 27 Dec: O-29 option (a) (V2-D65) and O-31 option (a) (V2-D68), "in O-29 if the size limit allows"; "keep O-29 as small as possible". Files touched: 11, four of them only put back. Amended 29 Dec: `test_chain_merge.py` added after the build halted on it at step 3.*

## Why

**The move fails `frozen_files`** (G2 report, finding 1) [Certain — run by the auditor; the four files' difference read again for this spec].
- B05E and B05V changed four frozen files in `v2/tests/tools/loop/`, as their specs allowed. The change only adds `safe.bareRepository=all` to git's environment, because claude-code-action sets `explicit` globally and these tests run git inside bare repositories.
- A gate move has no spec, so `main`'s guard sees four changed frozen files and fails. The guard that judges the move is `main`'s own copy, so no change to the guard on `v2-build` can help this move.
- The auditor's way round: put the four files back as they are on `main`, and hold the setting in one new file. All seven guards then passed, and so did the 804 loop tests with git set the strict way.

**G3 would meet the same wall.** So the guard on `v2-build` (which becomes `main`'s at this move) learns to accept, on a move, a test change a merged spec allowed. It reads the merged specs the same way it already does for libraries (B05C, `_phase_named_libraries`).

**The level 3 list leaves out the fee files and the statistics, cost and trial-store code** (G2 report, finding 8). Since 27 Dec the loop can merge a fee cut without the founder. V2-D68 adds them until the acceptance test passes.

## Read first

- G2 report §3 findings 1 and 8. `v2/tools/guards/checks.py`: `frozen_files`, `_is_gate_move`, `_phase_named_libraries`, and B05C's tests in `test_gate_move_plumbing.py` (the throwaway-repository pattern to copy).
- The four files' difference: `git diff origin/main origin/v2-build -- v2/tests/tools/loop/{conftest,test_lock,test_lock_by_push,test_lock_release_marker}.py`.
- `v2/tools/loop/level3.yaml`, `levels.py`, `test_levels.py`.

## Deliver

1. **The four files, back to `main`'s copy**, byte for byte (`git show origin/main:<path>`).
2. **`v2/tests/tools/conftest.py`** (new). It holds:
   - an autouse fixture that, only for tests under `v2/tests/tools/loop/`, appends `safe.bareRepository=all` to `GIT_CONFIG_COUNT`/`KEY`/`VALUE` after any entries already there, through `monkeypatch`;
   - B05V's `bare_repositories_allowed` fixture, by that name, for the tests that list it.

   Tests outside `loop/` are untouched. It defines no pytest hook and sets no `pytest_plugins`. The guards print a note for the autouse fixture, and the report answers it.

   **It is listed in `may_modify_tests` although it is new.** The `earlier-tests` check builds its tree from the base's tests plus only the test files `may_modify_tests` names (`earlier_tests._build_hybrid`). Without the listing, the restored `loop/conftest.py` arrives but the new file doesn't, and every unchanged loop test that asks for `bare_repositories_allowed` errors with "fixture not found". This was reproduced with the real builder on a local commit holding this deliver: listing the file is the difference between red and green (see the PR thread).
3. **`frozen_files` on a gate move:** a frozen file may differ if the spec of a build whose status on the head reads `merged` lists it in `may_modify_tests`. That spec must be one single spec on the head, as `_phase_named_libraries` finds them.
   - The two readers share one helper, so the rule for "merged" can't drift apart.
   - Every other branch kind is judged exactly as before.
   - A file deleted or renamed on the move still fails: `may_modify_tests` allows a change, not a deletion. That is today's rule for builds too.
4. **`level3.yaml`:** four hard paths, reason `3c`, each with its `why`. The header comment names V2-D68 and "until the acceptance test passes; then the founder revisits it".
   - `v2/config/venues/**`
   - `v2/src/chronos2/stats/**`
   - `v2/src/chronos2/costs/**`
   - `v2/src/chronos2/mnemosyne/**`
5. **`test_levels.py`:** the five assertions that pinned the old list change to the new answer, and nothing else in the file changes. Each new value is the stricter one:

   | Case | Before | After |
   |---|---|---|
   | known answer: a pull request on `stats/x.py` | 2 | 3 |
   | known answer: a P3 finding on `config/venues/x.yaml` | 1 | 3 |
   | "not hard rules": `costs/model.py` | 2 | moved to the new file, 3 |
   | "not hard rules": `mnemosyne/lineage.py` | 2 | moved to the new file, 3 |
   | a halt on `stats/x.py` | 2 | 3 (the test's point, that an option's paths decide, is kept with `oceanus/loaders/x.py` at 2) |

   These are policy changes the founder made (V2-D68), not loosened checks. `test_levels_wider.py` adds the new paths' known answers.
6. **`test_chain_merge.py`** (added 29 Dec): in `test_founder_owned_is_the_last_matching_codeowners_line`, the row `("v2/src/chronos2/stats/core.py", False)` becomes `True`: under V2-D68 `merge_blocker` blocks it as level 3 (3c). Nothing else in the file changes. The build halted at step 3 on this row: the test pinned the old list and wasn't listed here. `test_levels_wider.py` adds the other side: an ordinary product file not on the list, `v2/src/chronos2/oceanus/loaders/x.py`, gets no merge blocker, so the loop can still merge it without the founder.

## Steps

1. The new guard tests (red), then `frozen_files` → green.
2. The four files back, `tools/conftest.py`, and the whole `v2/tests/tools/` suite run twice: once as CI runs it, once with `GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.bareRepository GIT_CONFIG_VALUE_0=explicit` (the strict way).
3. `level3.yaml`, `test_levels.py`, `test_chain_merge.py`'s one row, `test_levels_wider.py`.
4. **The move, rehearsed:** `main`'s own guard code (`git show origin/main:v2/tools/guards/…` into a temporary folder) run on `v2-build` with this branch merged, against `main`. The report quotes the output: `frozen_files` must pass. Nothing is pushed to `main` or `v2-build`.
5. Report, CHANGELOG, status `needs_review`.

## Known answers and checks

- **The four files equal `main`'s:** `git diff origin/main -- <the four>` is empty.
- **The setting reaches the loop's tests:** with git strict (step 2), the whole `v2/tests/tools/loop/` suite passes. A test under `v2/tests/tools/guards/` sees no `safe.bareRepository` entry added to `GIT_CONFIG_*`.
- **`frozen_files` on a move,** in throwaway repositories as in B05C:
  - A frozen file changed on `v2-build`, with B99 `merged` and listing it in `may_modify_tests`: no finding.
  - The same with B99 `needs_review`: a finding.
  - The same with B99 merged but listing another file: a finding.
  - A frozen file deleted, with a merged spec listing it: a finding.
  - Two specs on the head for B99: a finding.
  - A build branch (not a move) changing a frozen file its own base spec doesn't list: a finding, exactly as before.
- **The move rehearsed with `main`'s guard:** seven guards pass.
- **V2-D68:** a pull request on each of the four new paths is level 3, with reason `3c`. Paths beside them stay level 2: `oceanus/loaders/x.py`, `research/x.py`, `moirai/x.py`, `docs/v2/COMPONENTS.md`.
- **The loop still merges ordinary product code:** `merge_blocker` on a pull request touching only `v2/src/chronos2/oceanus/loaders/x.py` returns no blocker; on `v2/src/chronos2/stats/core.py` it returns the level 3 blocker.

## Not in this build

Any other test file; the loop's or the director's behaviour beyond the list; the move itself (opened afterwards by the automation's account, once V2-D67 is done); B04B's exam, which another session is building (if its cases assumed `stats/` is level 2, that session adjusts them).

## Halt if

- `main`'s guard still fails on the move after steps 1–3. Report its findings; don't switch a required check off (V2-D65 chose not to).
- Any loop test fails with git strict after the four files go back.
- A test other than the five rows above and the one `test_chain_merge.py` row (Deliver 6) would have to change.

## For the gate

The rehearsal's output. G3's move should need none of this: the guard on `main` will then know merged specs.
