```yaml
id: B19
title: Synthetic world generator
size: S
model: opus
who: loop
needs: [B12]
ticks: 2
touches:
  - v2/src/chronos2/fixtures/**
  - v2/tests/fixtures/**
  - v2/tests/known_answers/v1_oracle/**
  - v2/tools/v1_oracle/**
  - docs/v2/COMPONENTS.md
may_modify_tests: []
```

# B19 — Synthetic world generator

*Amended 14 Dec (founder decision, after PR #88's first CI run): the floats in a generated frame can differ in the last bit between machines and numpy builds (`np.exp`, `np.log`), so cross-machine parity is now exact on everything that is not a float and within 1e-12 on floats. `snapshot_hash` stays in the oracle as a recorded fingerprint; it is no longer asserted across machines.*

## Why
To know whether a validation check works, you test it on made-up markets where you planted the answer yourself: pure noise, a known edge, a regime that flips. v1's generator makes those markets, reproducibly from a seed. The touchstones (B20) and the whole acceptance test (phase 4) are built on it, so it must produce exactly what v1's produced.

## Read first
- v1 `src/chronos/moirai/calibration/generator.py` (184 lines) and `tests/moirai/test_calibration_generator.py` (78 lines, 5 tests).

## Deliver
1. `fixtures/generator.py`: `GENERATOR_VERSION` (kept `"v1"`: same algorithm), `provenance()`, `generate_frame(...)`, `regime_drift_schedule(...)`, `generate_regime_frame(...)`, `realized_annualized_sharpe(frame)`; same signatures, same random draws in the same order. Output frames pass B12's `validate_frame_shape`.
2. The 5 v1 tests, imports changed only.
3. Oracle: `v2/tools/v1_oracle/dump_generator.py` (v1 environment) writes, for the exact argument sets the six touchstones use (seeds 314, 271, 20260202, 20260303, 20260404; windows and Sharpe targets as in v1's `touchstones.py`) plus 5 small extra cases, v1's generated frame itself, every column, one **Parquet** file per case under `v2/tests/known_answers/v1_oracle/` (zstd-compressed, written with pyarrow, which v1 and v2 both already depend on and v2's own store uses; no new library; written so that the same frame always gives the same bytes; founder decision 14 Dec: compressed binary, not JSON), its `snapshot_hash` (a recorded fingerprint, not asserted across machines) and its realised Sharpe. B01's `v1-oracle` job picks it up automatically.
4. `tests/fixtures/test_generator_parity.py`.

Oracle size, measured on 14 Dec in the v1 environment for the 10 cases (95,374 rows): **5.2 MB** as zstd Parquet (pyarrow 24.0.0; two writes of the same frame gave identical bytes). For comparison: npz 4.0 MB, but its zip entries carry the write time, so its bytes change on every run; JSON about 12 MB. The JSON oracle file keeps, per case, the arguments, the number of bars, `snapshot_hash` and realised Sharpe.

## Steps
1. Ported tests + parity test (red). 2. Port. 3. Oracle file. 4. Green. 5. Report.

## Known answers and checks
- The 5 ported tests pass.
- **Parity** (amended 14 Dec): for every oracle case, v2's frame matches v1's recorded frame:
  - **exactly** on everything that is not a float: the column names and their order, the dtypes, the number of rows, `open_time` and `is_final`;
  - **within `rtol=1e-12`, `atol=1e-12`** on every float column (`open`, `high`, `low`, `close`, `volume`), element by element (`numpy.testing.assert_allclose` or equal);
  - realised annual Sharpe **within 1e-12** of v1's (absolute), with NaN equal to NaN (the two-bar case).

  `snapshot_hash` is recorded in the oracle but **not asserted** between v1's machine and v2's. A difference beyond these tolerances is a real difference, not rounding; if it comes from numpy's random methods changing between the two environments, that is the halt condition below, not something to paper over.
- **The parity tests catch a real bug:** each of these, planted in v2's port, turns them red: prices shifted by one bar; the sign of the log-returns flipped. Shown red, then reverted and shown green, in the report.
- **Determinism:** on one machine, the same seed twice gives the same hash; a different seed gives a different one.
- **The planted answer is there** (v1's own known-answer test, ported unchanged): for each rung of v1's Sharpe ladder, 1,000 frames of 35,040 hourly bars, seeds drawn from `numpy.random.SeedSequence(2026)` exactly as v1 draws them; the **mean** realised annual Sharpe is within **±0.05** of the target. (One frame can't show this: a single 4-year draw is off target by about ±0.5. And seed 314 belongs to a regime world, where the target isn't one number.) This test is slow; it stays in the suite, unskipped.
- **Provenance stamp:** `provenance() == "synthetic:v1@7c0b19aa"`, as in v1 (the suffix names the v1 data snapshot the volume profile came from; it is a label, not a hash of this code).
- **Quarantine:** `fixtures/` has no function that writes into a data root; frames are returned in memory. A test asserts `generate_*` creates no files.

## Not in this build
Touchstone definitions (B20) · intraday-style planted edges (phase 4, B52: new worlds, pre-registered there).

## Halt if
- Parity (as amended above) fails because of a numpy version difference in random number methods. Report which method and both versions. The options (pin numpy for fixtures; commit generated frames as files; accept statistical equivalence and re-pin every touchstone) are not equivalent, and the founder's reviewer-of-record for statistics (Claude under V2-D25) decides with the evidence at a gate, not inside the build.

## For the gate
`COMPONENTS.md` §2 "Touchstones + regime generator" (this build edits it): generator ported in B19.
