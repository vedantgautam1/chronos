```yaml
id: B04F
title: "earlier-tests accepts a renamed test case, only in a file the spec lists, with every rename shown to the founder"
size: S
model: opus
who: founder          # built by hand: the guards are 3e (V2-D57)
needs: [B04E]
ticks: 2
touches:
  - v2/tools/guards/earlier_tests.py                    # the rename rule in _verdict; Result carries the renames
  - v2/tools/guards/run_all.py                          # _earlier_tests prints every rename
  - v2/tests/tools/guards/test_earlier_tests_renames.py  # new
may_modify_tests: []
adds_dependencies: []
```

# B04F — `earlier-tests` and renamed test cases

*The founder's instruction of 29 Dec, after B04E (#235): "a safe way for earlier-tests to handle renamed test cases: only in files the spec lists, with every rename shown to me." No required check is switched off (V2-D65). Files touched: 3.*

## Why

**Changing one row of a parametrized test renames the test case** [Certain — B04E's run on #235, 29 Dec]. Pytest builds a case's name from its values. So when B04E changed `("v2/src/chronos2/stats/core.py", False)` to `True`, the case `test_founder_owned_is_the_last_matching_codeowners_line[v2/src/chronos2/stats/core.py-False]` became `[...-True]`. The same happened to `test_the_known_answers[item0-2]`, which became `[item0-3]`.

**`earlier-tests` refuses any change to the set of case names**, even in a file the base spec lists in `may_modify_tests` (`_verdict`: "a pull request cannot change which of them count"). So a spec can allow a row to change, and the required check still fails on that change. On #235, 1722 of 1722 cases ran and passed, and the check was red: 5 names missing, 3 unexpected. The founder took V2-D68 out of B04E rather than switch the check off. B04G brings it back and needs this rule first.

**Why a separate build:** `earlier-tests` runs the base branch's copy of the guard code (`run_guards.sh`). A rule change only takes effect for pull requests opened after it merges, so B04G needs B04F merged first.

## Read first

- `v2/tools/guards/earlier_tests.py` (the module docstring, `_collect`, `_verdict`) and `run_all.py` (`_earlier_tests`).
- `v2/tests/tools/guards/test_earlier_tests.py`: the throwaway-repository pattern and the red-team tricks it already stops.
- #235's failed `earlier-tests` log: the 5 missing and 3 unexpected names.

## Deliver

1. **The rule.** A case name that is missing, or unexpected, is accepted as a **rename** only if all of these hold:
   - The base spec lists the case's file in `may_modify_tests`. The file is the case name up to `::`, read against `v2/`.
   - The case keeps its file and its test function. The name up to the first `[` is the same, so only the parameter part changed. A case with no `[` can't be renamed.
   - For each file and function, the number of missing cases equals the number of unexpected ones. A case can be renamed, never dropped or added.

   Anything else fails exactly as today, with today's message. A gate move has no spec, so nothing is listed and no rename is accepted.

   The renamed cases must still run and pass. The skip and failure checks run after the rename rule, unchanged.
2. **Every rename shown.** `Result` carries the accepted renames. When there is at least one, `run_all.py` prints, before the verdict, under the heading `Renamed test cases (the spec lists these files; the founder reads this list):`, each file and function with its old and new parameter parts. For example:
   ```
   tests/tools/loop/test_levels.py::test_the_known_answers
       was: [item0-2] [item7-1]
       now: [item0-3] [item7-3]
   ```
   The job's output already goes to the run's summary page (`v2-guards.yml`, `tee` into `$GITHUB_STEP_SUMMARY`), so the list appears there. The verdict line says how many were renamed: "the base's N earlier tests all ran and all passed; R renamed (listed above)."
3. **Nothing else changes.** The tree, the paths taken from the pull request, plugin loading and the base's pytest settings all stay as they are.

## Steps

1. The known answers below as tests (red), then `_verdict` → green.
2. The printing in `run_all.py`; the whole `v2/tests/tools/guards/` suite.
3. Report, CHANGELOG, status `needs_review`.

## Known answers and checks

In throwaway repositories, as in `test_earlier_tests.py`:
- A parametrized row changed in a listed file (one case renamed): green, and the rename is printed with its was and now.
- The same change in a file the spec doesn't list: red, today's message.
- A row removed in a listed file (one missing, none unexpected): red.
- A row added in a listed file: red.
- A test function renamed in a listed file: red.
- In a listed file, one function loses a case and another gains one: red, because the counts are checked per function.
- A renamed case that fails, or is skipped: red, with the failure or skip message.
- A gate move (head `v2-build`, base `main`) with any renamed case: red.
- With no renames, the output is the same as today's, word for word.

## Not in this build

V2-D68's list (B04G). Any change to how `frozen_files` reads a gate move (B04E).

## Halt if

- An existing test in `test_earlier_tests.py` or `test_earlier_tests_loop.py` would have to change.
- The rule can't tell a rename from a drop with the names `_collect` gives. Report a case that shows it.

## For the gate

The renames printed by every pull request since this build, from the run summaries.
