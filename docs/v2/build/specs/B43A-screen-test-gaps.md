```yaml
id: B43A
title: "The screener's test gaps closed: entry-bar costs, fractional-contract fees, the funding path, the missing-value refusal; a repeated grid value no longer crashes run_grid"
size: S
model: opus
who: loop
needs: [B43]
ticks: 2
touches:
  - v2/src/chronos2/screen/run.py              # _execute runs each trial id once (Codex's open P2 on #243)
  - v2/tests/screen/test_screen_gaps_b43a.py   # new: every test below
may_modify_tests: []
adds_dependencies: []
```

# B43A: the screener's test gaps closed

## Why

On 30 Dec the founder had the sabotage tool run over the screening wrapper (`docs/v2/build/sabotage/B43-screen.md`, #269). 98 of its 292 changes survived. Four groups are about costs or refusals that a later change could break, making a strategy look cheaper or safer with every test still green. The founder chose to close those four with tests, and to fix in the same build the one open Codex finding on B43 (30 Dec). Look-ahead (draws 284, 290, 292) stays with B44.

1. **Costs booked on the entry bar** (draws 23, 25, 46, 47, 48, 50, 67, 68).
   - `reprice.entry_side_costs` decides the part of a trade's costs booked on its entry bar; the rest goes on the exit bar.
   - Doubling the fees there, or flipping a sign, survives. The trade's total cost doesn't change, so the additive-return identity still holds. No test checks the entry bar itself [Certain — run, #269].
2. **Fees for a fractional contract** (draws 57, 58, 59).
   - `reprice.scaled` multiplies commission, exchange fee and regulatory fee by `q`, the screening unit's contract count.
   - Dividing by `q` instead survives, so no test prices those fees with `q ≠ 1` [Certain — run, #269].
3. **The funding path** (draws 12, 14, 17, 19, 31, 32, 53, 54, 55, 70).
   - The changes that survive: changing the first funding hour; rounding an entry time to the wrong hour; returning nothing; dropping the "no funding rate" or "no basis" refusal.
   - Known answer 4 of B43 uses one constant rate and an entry on the hour [Certain — run, #269].
4. **The missing-value refusal** (draw 140).
   - Removing `_column`'s "has missing values" check survives.
   - B43's test (`test_fixes.py::test_signals_with_missing_values_are_refused`) only checks that the trial ends `errored`, and the series it uses would fail later anyway.
   - Its `boolean` column with `pd.NA` passes the boolean-type check. Without the missing-value check, numpy then refuses to convert it, with a different message. So the test passes for another reason [Certain — run, 30 Dec: without the check, a `boolean` column with `pd.NA` raises numpy's "cannot convert to 'bool'-dtype NumPy array with missing values"; an `object` column with `None` raises "must be boolean, got object"].
5. **Codex's open P2 on #243: a repeated grid value crashes `run_grid`.**
   - `{"fast": [2, 2, 3], "slow": [5]}` gives two identical points. The idempotent `start_trial` returns one trial id for both.
   - `_execute` keeps both, because both are still `started` when it filters. The first completes. The second then fails `store_result`, and its error handler writes a second terminal event: `UniqueViolation` on `trial_event_one_terminal`.
   - The run aborts, with later points left `started`. A second run completes them (the founder's CHANGELOG note, #256) [Certain — run, 30 Dec, on `v2-build` at `bb688d2`: `UniqueViolation duplicate key value violates unique constraint "trial_event_one_terminal"`].

## Read first

- `docs/v2/build/specs/README.md`, in full.
- `docs/v2/build/specs/B43-screening-wrapper.md` ("The rules", "Returns are additive", "Every version is a trial").
- `docs/v2/build/sabotage/B43-screen.md`: groups 1–4, and the survivor table rows for the draws above.
- `v2/src/chronos2/screen/reprice.py`, `returns.py`, `run.py` (`points_of`, `_column`, `_execute`, `_start_all`, `run_grid`).
- `v2/tests/screen/conftest.py` (the `app` and `kit` fixtures) and `test_review_round_3.py` (how a grid is run in a test).
- Codex's comment on #243 at `run.py:386` ("Deduplicate started trial IDs before executing the grid").

## Deliver

1. **`_execute` runs each trial id once.**
   - After its filter on `started`, a trial id already seen earlier in the list is dropped; the first occurrence is kept, in grid order.
   - Nothing else in `run.py` changes. `run_grid` still returns one id per grid point, in grid order, so a repeated point's id appears once for each time it is repeated.
   - The trial count is untouched: `start_trial` already filed one trial for both.
2. **`v2/tests/screen/test_screen_gaps_b43a.py`**, with every known answer below as a test. It uses the existing fixtures only (`app`, `kit`, `tmp_path`); it adds no conftest, hook or fixture file.
   - Tests may call `chronos2.screen.run._column` directly, as `test_review_round_1.py` and `test_screen.py` already reach into `chronos2.screen.run`. The refusal's message can't be seen any other way: through `run_grid` the trial only ends `errored`.

## Steps

1. Write `test_screen_gaps_b43a.py`. Commit (red: the repeated-grid test fails with `UniqueViolation` on the base's `run.py`; the rest pass already, because they pin today's correct behaviour). Paste both results into the report.
2. Deliver 1 in `run.py` (the repeated-grid test goes green). Run the sabotage checks below and undo each one. Then commit the code together with the report, the CHANGELOG section and the status `needs_review` (builder rule 7).

## Known answers and checks

Times are 6 Jan 2025 UTC. `NANO` is `load_venue("ibkr_coinbase_nano_btc")`: multiplier 0.01, commission 0.20, exchange fee 0.10, regulatory fee 0.01 per contract per side, hourly funding. Answers 1–4 were computed with today's code on `v2-build` at `bb688d2`; answer 5 with Deliver 1 applied to a scratch copy of that code, then reverted [Certain — run, 30 Dec].

**1. Costs on the entry bar.**
- Take this long `Trade` (B11):
  - entry 100 at 10:00, exit 110 at 12:00, `contracts=1`, gross 10;
  - commission 1.00, exchange fee 0.50, regulatory fee 0.25, spread 0.42, slippage 0.21, funding 0.30, basis 0;
  - net 7.32.
- `entry_side_costs(trade) == Decimal("1.175")` exactly: half the three fees is 0.875, plus (0.42 + 0.21) × 100 / 210 = 0.3.
- `bar_pnl([Booked(trade, 0, 2, 1.0)], closes=[102.0, 105.0, 108.0])` is `[0.825, 3.0, 3.495]`, each to 1e-12 absolute:
  - entry bar: 2 − 1.175;
  - exit bar: 5 − (2.68 − 1.175).
- Its sum equals the net, 7.32, to 1e-12.

**2. Fees for a fractional contract** (`q = 1000 / (0.01 × 40000) = 2.5`).
- `price_screen_trade` with:
  - `venue=NANO`, a long, `notional=1000`;
  - entry 40,000 at 10:00, exit 41,000 at 12:00, `exit_bar_at` 11:00;
  - zero spread, slippage, funding and basis.
- It gives commission `1.0000000000`, exchange fee `0.5000000000`, regulatory fee `0.0500000000`, gross `25.0000000000`, net `23.4500000000` (each exact as a `Decimal`).

**3. The funding path.**
- Hourly rates: 09:00 → 0.00001, 10:00 → 0.00002, 11:00 → 0.00003, 12:00 → 0.00004, 13:00 → 0.00005, 14:00 → 0.00006, as a mapping of tz-aware datetimes to `Decimal`. Then `funding_path(rates, NANO, entry, exit)` gives:
  - **entry off the hour**, 10:30 to 13:30: `[0.00003, 0.00004, 0.00005]`, the marks 11:00, 12:00 and 13:00;
  - **entry on the hour**, 10:00 to 13:00: `[0.00002, 0.00003, 0.00004]`; 13:00 is not included (half-open);
  - **a missing hour**, 10:30 to 15:30: `ValueError`, with a message containing `no funding rate for 2025-01-06T15:00:00+00:00`;
  - **a venue without funding** (`load_venue("ibkr_cme_mbt")`), same rates, 10:30 to 13:30: `[]` (a list, asserted equal to `[]`).
- `price_screen_trade` as in 2, but 10:30 to 13:30 with those rates (`exit_bar_at` 13:00):
  - funding `0.1200000000` for a long;
  - `-0.1200000000` for a short.
- **Basis from a mapping.** As in 2, but basis `{10:00: 5, 12:00: 8}` (`Decimal`), entry 10:00, exit 12:30, `exit_bar_at` 12:00:
  - basis `-0.0750000000`;
  - with 12:00 missing from the mapping: `ValueError` containing `no basis for 2025-01-06T12:00:00+00:00`.

**4. The missing-value refusal.**
- `_column(Signals(col, col, col, col), "long_entries", 3)` raises `ValueError` with a message containing `signals.long_entries has missing values`, for both:
  - `col = pd.Series([True, False, pd.NA], dtype="boolean")`;
  - `col = pd.Series([True, False, None], dtype=object)`.
- `pytest.raises(..., match=...)` names the message; a bare `pytest.raises(ValueError)` does not pin it (README, "Severity").

**5. A repeated grid value.** Bars as in `test_review_round_3.py`'s `rising(kit)`: 24 hourly bars from 1 Jan 2025 00:00, close 100 + i. The window runs from bar 10 to the end. The run uses `MovingAverageCross`, `NANO`, `kit.costs()`, capital 100,000, notional 10,000 and `freq="1h"`.
- The hypothesis is registered with grid `{"fast": [2, 2, 3], "slow": [5]}`, and `run_grid` runs that grid.
- It returns 3 ids with `ids[0] == ids[1] != ids[2]`.
- `search_n == 2`, and every returned id's `state_of` is `"completed"`.
- No exception is raised.
- On the base's `run.py` this test fails with `UniqueViolation`.

**Everything else unchanged.** All of `v2/tests/screen/` passes unchanged (`frozen_files`), including `test_review_round_3.py`'s repeat, overlap and resume tests.

**Sabotage.** In step 2, each change below is applied by hand to the code with Deliver 1 in place, one at a time, and at least one new test goes red. The report lists each change with the test that caught it.
- Draws 23, 25, 46, 47, 48, 50, 67, 68: known answer 1.
- Draws 57, 58, 59: known answer 2.
- Draws 12, 14, 17, 19, 31, 32, 53, 54, 55, 70: known answer 3.
- Draw 140: known answer 4.
- Removing Deliver 1's line: known answer 5.

The change for each draw is the "Before → After" in `B43-screen.md`'s table.

## Not in this build

- **Look-ahead** in the two example strategies (draws 284, 290, 292): B44.
- **The other survivors in `B43-screen.md`:**
  - the refusals in `_check`, `points_of`, `_orders`, `run_point` and `run_sealed`, and capital in `returns.py`;
  - how bars go to VectorBT;
  - the booking checks' boundaries;
  - the records' hash inputs.
- **Refusing a repeated grid value** instead of running it once: not chosen. Repeats cost nothing once deduplicated, and refusing them would change what `run_grid` accepts.
- Any change to `reprice.py`, `returns.py` or `strategy.py`.

## Halt if

- A known answer above can't be reproduced on the base's code (1–4) or after Deliver 1 (5).
- Any existing test in `v2/tests/screen/` changes result after Deliver 1.
- A listed sabotage change leaves every new test green and no test inside `touches` can catch it without changing product code.

## For the gate

- **The sabotage record:** `B43-screen.md`'s groups 2, 3 and 4 and draw 140 are now caught. The report's list is the evidence. Groups 1 and 5–8 (other than 140) remain, as listed there.
- Codex's P2 on #243 (`run.py:386`) is fixed.
