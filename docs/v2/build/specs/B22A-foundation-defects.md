```yaml
id: B22A
title: "The G2 defects fixed: the data door marks a short read partial, two sessions registering one idea both succeed, a constant series has Sharpe 0, the protected values refuse clearly outside the repository, the Bitstamp licence note (V2-D66)"
size: S
model: opus
who: loop             # level 3 (door.py, protected.py, and from B04E stats/ and mnemosyne/): it merges only with the founder's approval
needs: [G2]
ticks: 2
touches:
  - v2/src/chronos2/oceanus/door.py
  - v2/src/chronos2/mnemosyne/ontology.py
  - v2/src/chronos2/stats/core.py
  - v2/src/chronos2/core/protected.py
  - v2/src/chronos2/oceanus/loaders/bitstamp_minute.py  # the docstring's licence line only
  - v2/tests/oceanus/test_door_edges.py                 # new
  - v2/tests/mnemosyne/test_register_race.py            # new
  - v2/tests/stats/test_constant_series.py              # new
  - v2/tests/core/test_protected_outside_repo.py        # new
  - docs/v2/BUILD_NOTES.md
may_modify_tests: []
adds_dependencies: []
```

# B22A — The G2 defects

*The founder's decision on the G2 write-up, 27 Dec (O-30 option (b), V2-D66): the defects first, in their own build, and B43 waits for it; the owed tests follow in B22B, alongside B43.*

## Why

The G2 audit found five things wrong in the foundations [Certain — run by the auditor, G2 report §3 findings 3 and 7 and "Smaller things"]. Research must not read through the data door before the first one is fixed.

1. **The door calls a short answer complete.** Asked for 1 Feb to 8 Mar from data that begins on 1 Mar, it returned one week marked `partial = False`, with no gap listed. It finds holes between bars, not a missing start or end. A strategy tested on that answer would claim a longer history than it had, and the store would believe it.
2. **Two sessions registering the same idea at the same moment: one fails** (149 of 150 tries). Nothing is lost or counted twice, but a research session dies for no reason. `register_hypothesis` reads, then inserts, so the second insert meets the first one's primary key.
3. **A perfectly constant return series gets a Sharpe near 6 × 10¹⁵ instead of 0.** Rounding leaves a standard deviation of about 10⁻¹⁹, not exactly 0, so `per_bar_sharpe`'s "zero std → 0.0" never fires. This is inherited from v1.
4. **The protected-values file is found only when the code runs from the repository.** The path is computed from the module's own location (`parents[3]`). An installed copy fails with whatever error a missing file gives, not with one that says why.
5. **The Bitstamp loader's docstring says "MIT licence".** The data is CC BY-SA 4.0 and CC BY 4.0. `COMPONENTS.md` was corrected at G2; the code note was not.

A prototype of fixes 1 and 3 was written for this spec. All 599 product tests in `oceanus`, `stats`, `research`, `fixtures`, `costs`, `slippage`, `core` and `moirai` still passed unchanged (15 skipped, the v1 comparisons that need GitHub's machine) [Certain — run, 27 Dec]. No frozen test needs to change.

## Read first

- G2 report §3 findings 3 and 7, "Smaller things".
- `oceanus/door.py` (`_read_checked`, `_gap`), `oceanus/validate.py` (the gap rule: consecutive bars one duration apart).
- `mnemosyne/ontology.py` (`register_hypothesis`, `start_trial`), `stats/core.py` (`per_bar_sharpe`), `core/protected.py`.

## Deliver

1. **The door's edges.** With `d` = the series' bar duration and the bars returned opening at `first`…`last`:
   - a **start gap** `[window.start, first)` exists when `first − d ≥ window.start`, meaning a bar could have opened inside the window before the first one returned;
   - an **end gap** `[last + d, window.end)` exists when `last + d < window.end`.

   Edge gaps join the gaps between bars in the footprint, in time order, and `partial` is true exactly when any gap exists (as now). Seals, refusals and the frame returned are unchanged. A window that ends at the seal and whose data ends earlier gets an end gap, which is right.
2. **The race.** `register_hypothesis` survives a concurrent insert of the same hypothesis: if its insert meets a unique violation on `hypothesis_id`, it rolls back to a savepoint and returns the stored record. The id is a content hash, so the stored record is the same idea. No other error is swallowed. The test races `start_trial` the same way; if that fails too, it gets the same fix and the report says so.
3. **The constant series.** `per_bar_sharpe` returns `0.0` when every value in the series is equal (`numpy.ptp(r) == 0`), before dividing. Nothing else in the function changes.
4. **Protected values outside the repository.** When the file `load_validation` would read doesn't exist, it raises `ProtectedValuesError`. The message names the path and says that protected values are read only from a repository checkout, and how to run from one.
   - There is no environment variable or second copy to fall back on, because either would let a run point at a weaker file.
   - Every other behaviour is unchanged.
5. **The licence line:** "MIT licence" → "CC BY-SA 4.0 and CC BY 4.0 for the data". Nothing else in the loader changes.
6. `BUILD_NOTES.md` §3, two traps:
   - "a short read is partial at its edges too (B22A)";
   - "a 'zero' standard deviation is rarely exactly zero: test for a constant series, not for sd == 0".

## Steps

1. The four new test files (red: each known answer below fails on `v2-build` today).
2. The five fixes → green.
3. The whole suite, unchanged tests included.
4. Report, CHANGELOG, status `needs_review`.

## Known answers and checks

**The door** (hourly synthetic BTC bars stored from `2026-03-01T00:00Z` to `2026-03-08T00:00Z`, 168 bars, none missing):

| Window | Bars returned | `partial` | Gaps |
|---|---|---|---|
| `[03-01, 03-08)` | 168 | false | none |
| `[02-01, 03-08)` (the auditor's case) | 168 | **true** | `[02-01, 03-01)` |
| `[03-01, 03-10)` | 168 | **true** | `[03-08, 03-10)` |
| `[02-28T23:00, 03-08T01:00)` | 168 | **true** | `[02-28T23:00, 03-01)`, `[03-08, 03-08T01:00)` |
| `[02-28T23:30, 03-08)` (start not on a bar boundary) | 168 | false | none: no bar could open between 23:30 and 00:00 |
| the 03-01 store with bars 03-04 10:00–12:00 removed, window `[02-01, 03-08)` | 165 | true | `[02-01, 03-01)`, `[03-04T10:00, 03-04T13:00)`, in that order |

The seal still refuses `[03-01, 04-01T01:00)` before anything is read.

**The race:** 150 tries, each with two connections registering the same hypothesis at the same moment (a barrier, as the auditor did). Every call returns, both records are equal, there is one row and one journal line. The same for `start_trial` with an identical trial.

**The constant series:**
- `per_bar_sharpe([0.001] * 1000) == 0.0` and `per_bar_sharpe([0.0] * 10) == 0.0`.
- `per_bar_sharpe([0.001] * 999 + [0.0011])` is finite and positive (not 0: the series isn't constant).
- The v1 comparison tests still pass unchanged: their inputs are random, never constant.

**Protected values:**
- `load_validation(tmp_path / "missing.yaml")` raises `ProtectedValuesError`, whose message contains the path and "repository".
- A copy of `v2/src/chronos2` placed in a temporary folder and imported from there by a subprocess run with `python -I` gives the same error from `load_validation()`, not `FileNotFoundError`. No module an earlier build delivered is patched (README rule 5).

**The licence:** the loader's source contains "CC BY-SA 4.0" and no "MIT".

## Not in this build

The owed tests (B22B). The other smaller findings: a SEARCH trial outside its grid is still counted (honest N holds), and repeated searching filed as VERIFICATION (B43 and B48 close that). Any change to the frame the door returns.

## Halt if

- A frozen test fails after a fix. Name it; don't edit it.
- The door's edge rule would need a market calendar (for crypto there is none: every hour is a bar). The rule above is crypto's, and futures sessions come with their loaders.
- Catching the unique violation would also hide a different idea that happens to share the id. It can't: the id is the content hash of the idea's fields. Halt if the code shows otherwise.

## For the gate

The door finding closed with the auditor's own case as a test. BUILD_NOTES' two traps.
