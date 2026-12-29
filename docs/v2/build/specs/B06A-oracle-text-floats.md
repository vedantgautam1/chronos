```yaml
id: B06A
title: "The oracle check reads B06's text-encoded floats as numbers, under B19's tolerance"
size: S
model: opus
who: founder          # run by hand on the founder's instruction (15 Dec)
needs: [B06]
ticks: 2
touches:
  - v2/tools/v1_oracle/compare_oracle_outputs.py
  - v2/tests/tools/v1_oracle/test_compare_oracle_outputs.py     # new
may_modify_tests:
  - v2/tools/v1_oracle/compare_oracle_outputs.py
adds_dependencies: []
```

# B06A — the oracle check reads text-encoded floats

*Founder decision, 15 Dec 2026: fix the `v1-oracle` flake before the loop builds (B05G, B05H) start, because a check that fails at random would set the loop's `fix-checks` chasing it.*

## Why

CI's `v1-oracle` job re-runs every v1 dump script and compares the result with the committed oracle using `compare_oracle_outputs.py`. Under B19's parity rule (B05E):
- JSON floats are allowed `rtol = 1e-12, atol = 1e-12`, except `realized_sharpe` at `1e-12` absolute;
- strings must match exactly.

B06's `stats.json` stores every float **as text**, its `repr`, so that the file is exact: `{"float": "0.0077931068686586695"}` and `{"float[]": ["…", …]}`. The compare script sees strings and compares them character by character, so a last-bit difference fails.

On #104 (a documentation-only PR) the job failed twice in a row on `cases/sample_skewness/5/out/float`: `'0.0077931068686586695' != '0.007793106868658686'`. That's a difference of about 1.7e-17, or 2e-15 relative [Certain — run, `v2` workflow on `spec/b05g-continuous-loop`, 15 Dec 17:50 and 17:57 UTC].

It passed on every other recent run, so it depends on the runner. `dump_stats.py` pins OpenBLAS's kernel, but numpy's own vector code (in `mean` and `sum`, which `scipy.stats.skew` uses) still varies with the processor [Likely — not confirmed from the logs, which don't name the processor].

## Read first

- `docs/v2/build/specs/README.md`, in full.
- `v2/tools/v1_oracle/compare_oracle_outputs.py`, `v2/tools/v1_oracle/stats_inputs.py` (`encode_out`), `.github/workflows/v2.yml` (the `v1-oracle` job).
- `docs/v2/build/specs/B06-stats-core.md`, Deliver 3.

## Deliver

1. **`compare_json` reads text floats as numbers.**
   - **Which values:** a dict with exactly one key, `"float"` whose value is a string, or `"float[]"` whose value is a list of strings. Its numbers are `float(text)`, compared under the existing rule:
     - `rtol = 1e-12, atol = 1e-12`, or `1e-12` absolute where the path's last key is `realized_sharpe`;
     - NaN equals NaN; `inf` and `-inf` exact.
   - `float[]` lists must have the same length.
   - **Text that `float()` can't parse** on either side is a difference, named.
   - **Everything else stays exact,** including `"int"`, `"int[]"`, `"array"` (shape plus sha256 of the arguments), `"bool"` and `"rng"`, and every other string.
   - **The docstring** states the new case.
2. **Tests, red first,** in a new file `v2/tests/tools/v1_oracle/test_compare_oracle_outputs.py`. It loads the script by path, because `v2/tools/v1_oracle` isn't a package:
   - **the #104 case passes:** `{"float": "0.0077931068686586695"}` vs `{"float": "0.007793106868658686"}`;
   - **a change of 1e-9 relative fails,** naming the path, both as `float` and as one element of a `float[]`;
   - `float[]` of different lengths fails;
   - `"nan"` vs `"nan"` passes; `"inf"` vs `"1e308"` fails;
   - unparseable text fails;
   - an `"int"` value differing by 1 fails (still exact);
   - an `"array"` sha256 differing fails (still exact);
   - **whole trees:** `compare_trees` on two copies of the committed `stats.json`, one with that `sample_skewness` value edited to `0.007793106868658686`, exits 0; with a 1e-9 change, it exits 1.

## Steps

1. Write the test file; commit (red: the #104 case and the tree case fail against today's script).
2. Deliver 1; commit (green).
3. Report, CHANGELOG and status; full suite, ruff and guards; status `needs_review`.

## Known answers and checks

- Every test in Deliver 2 passes. Step 1's commit shows the #104 case failing, and the report pastes the output.
- `compare_oracle_outputs.py <committed> <committed>` still exits 0 on the real oracle tree.
- The real tree with that one `sample_skewness` value edited exits 0; with a 1e-9 edit it exits 1.
- **Sabotage:** turning the tolerance down to 0 for text floats makes the #104 test fail.
- CI's `v1-oracle` job is green on the PR.

## Not in this build

- Any change to `stats.json`, `dump_stats.py`, `stats_inputs.py`, the tolerances, or the `v1-oracle` job.
- Pinning numpy's vector code (for example `NPY_DISABLE_CPU_FEATURES`). It's an alternative, but it changes the oracle's generation, not the check.

## Halt if

- A value in the committed oracle would be read differently by the new rule in a way that hides a real difference. For example, a dict with a single key `"float"` that isn't B06's encoding.
- The fix needs a change to any file under `v2/tests/` or `v2/tools/v1_oracle/` other than the one listed in `may_modify_tests`.

## For the gate

`BUILD_NOTES.md` §2's oracle note already says floats are stored by `repr`. No change. The report names #104's two failed runs.
