```yaml
id: B04G
title: "The level 3 list adds the fee files and the statistics, cost and trial-store code until the acceptance test passes (V2-D68; moved here from B04E)"
size: S
model: opus
who: founder          # built by hand: the level 3 list and the loop's tests are 3e (V2-D57)
needs: [B04F]
ticks: 2
touches:
  - v2/tools/loop/level3.yaml                           # V2-D68: four hard paths added
  - v2/tests/tools/loop/test_levels.py                  # five rows that pinned the old list
  - v2/tests/tools/loop/test_chain_merge.py             # one row: stats/core.py is now blocked
  - v2/tests/tools/loop/test_levels_wider.py            # new: V2-D68's known answers
may_modify_tests:
  - v2/tests/tools/loop/test_levels.py
  - v2/tests/tools/loop/test_chain_merge.py
adds_dependencies: []
```

# B04G — V2-D68: the wider level 3 list

*The founder's decision of 29 Dec: V2-D68 came out of B04E as an approved deviation (B04E's Deliver 4, 5 and 6), because changing its test rows renames parametrized test cases, and `earlier-tests` refused that. It comes back here, after B04F lets `earlier-tests` accept a rename the spec allows. It must merge before B48 starts. Files touched: 4.*

## Why

**The level 3 list leaves out the fee files and the statistics, cost and trial-store code** (G2 report, finding 8). Since 27 Dec the loop can merge a fee cut or a change to the statistics without the founder. V2-D68 adds them until the acceptance test passes.

**It was built once already** [Certain — `claude/b04e` at `0939be1`, 29 Dec]. `v2/tests/tools/` passed in full (984) both as CI runs it and with git strict, and Codex found no major issues on that version. The only failure was `earlier-tests`' name check: 5 case names missing and 3 unexpected, every one of them a case the spec allowed to change. This spec takes that work back and changes one thing so it passes B04F's rule: two rows of `test_statistics_costs_data_and_architecture_paths_are_not_hard_rules` are **replaced** by other level 2 paths, not removed. B04F accepts a rename, never a drop.

**Why before B48:** B48 builds the edge check's null test, neighbourhood and sealed-look confirmation (Edge check II). From then on, a change to `stats/`, `costs/` or `mnemosyne/` can decide whether a strategy passes, so the founder sees each one first (founder, 29 Dec).

## Read first

- B04E's spec, Deliver 4–6, and its report (the deviation). B04F's spec (the rename rule).
- `v2/tools/loop/level3.yaml`, `levels.py`, `test_levels.py`, `test_chain_merge.py` (`test_founder_owned_is_the_last_matching_codeowners_line`).
- `git show 0939be1 -- v2/tools/loop/level3.yaml v2/tests/tools/loop/` (branch `claude/b04e`): the version already built.

## Deliver

1. **`level3.yaml`:** four hard paths, reason `3c`, each with its `why`. The header comment names V2-D68 and says "until the acceptance test passes; then the founder revisits it".
   - `v2/config/venues/**`
   - `v2/src/chronos2/stats/**`
   - `v2/src/chronos2/costs/**`
   - `v2/src/chronos2/mnemosyne/**`
2. **`test_levels.py`:** the five rows that pinned the old list change to the new answer, and nothing else in the file changes. Each new value is the stricter one:

   | Case | Before | After |
   |---|---|---|
   | known answer: a pull request on `stats/x.py` | 2 | 3 |
   | known answer: a P3 finding on `config/venues/x.yaml` | 1 | 3 |
   | "not hard rules": `costs/model.py` | 2 | replaced by `v2/src/chronos2/research/x.py` (2); `costs/model.py` moves to the new file, at 3 |
   | "not hard rules": `mnemosyne/lineage.py` | 2 | replaced by `v2/src/chronos2/moirai/x.py` (2); `mnemosyne/lineage.py` moves to the new file, at 3 |
   | a halt on `stats/x.py` | 2 | the test's point, that an option's paths decide, is kept with `oceanus/loaders/x.py` at 2; `stats/x.py` at 3 moves to the new file |

3. **`test_chain_merge.py`:** in `test_founder_owned_is_the_last_matching_codeowners_line`, the row `("v2/src/chronos2/stats/core.py", False)` becomes `True`. Under V2-D68, `merge_blocker` blocks it as level 3 (3c). Nothing else in the file changes.
4. **`test_levels_wider.py`** (new): the four new paths' known answers. It also covers the other side: an ordinary product file not on the list, `v2/src/chronos2/oceanus/loaders/x.py`, gets no merge blocker, so the loop can still merge it without the founder. Its helpers are its own; it imports nothing from another test file.

These are policy changes the founder made (V2-D68), not loosened checks.

## Steps

1. `level3.yaml`, the six rows, `test_levels_wider.py`. The whole `v2/tests/tools/` suite, run both as CI runs it and with git strict (`GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.bareRepository GIT_CONFIG_VALUE_0=explicit`).
2. The real `earlier-tests` job run locally (`run_guards.sh --earlier-tests`, every dependency group, PostgreSQL 16). It must pass with exactly the renames below printed. The report quotes the list.
3. Report, CHANGELOG, status `needs_review`.

## Known answers and checks

- **V2-D68:** a pull request on each of the four new paths is level 3, with reason `3c`. Paths beside them stay level 2: `oceanus/loaders/x.py`, `research/x.py`, `moirai/x.py`, `docs/v2/COMPONENTS.md`.
- **The loop still merges ordinary product code:** `merge_blocker` on a pull request touching only `v2/src/chronos2/oceanus/loaders/x.py` returns no blocker. On `v2/src/chronos2/stats/core.py` it returns the level 3 blocker.
- **`earlier-tests` passes, with these renames printed and no others:**
  - `test_levels.py::test_the_known_answers`: `[item0-2]` → `[item0-3]`, `[item7-1]` → `[item7-3]`.
  - `test_levels.py::test_statistics_costs_data_and_architecture_paths_are_not_hard_rules`: `[v2/src/chronos2/costs/model.py]` and `[v2/src/chronos2/mnemosyne/lineage.py]` → `[v2/src/chronos2/research/x.py]` and `[v2/src/chronos2/moirai/x.py]`.
  - `test_chain_merge.py::test_founder_owned_is_the_last_matching_codeowners_line`: `[v2/src/chronos2/stats/core.py-False]` → `[v2/src/chronos2/stats/core.py-True]`.

## Not in this build

Any other path on the list. The director's exam (B04B): its case 15 already uses a loader file (#234). If any of its other cases assumed `stats/` is level 2, the B04B session adjusts them.

## Halt if

- `earlier-tests` prints a rename not in the list above, or fails.
- A test other than the six rows above would have to change.

## For the gate

The rename list from this build's `earlier-tests` run. V2-D68 is to be revisited once the acceptance test passes.
