```yaml
id: B48
title: Edge check II — evidence for the null, the neighbourhood and the sealed look; warnings; break-even cost multiple
size: M
model: opus
who: loop
needs: [B45, B47]
ticks: 3
touches:
  - v2/migrations/0007_search_freeze.sql
  - v2/src/chronos2/mnemosyne/ontology.py
  - v2/src/chronos2/screen/run.py                       # run_sealed reads through B46's sealed read
  - v2/src/chronos2/moirai/null/**                      # speed only: the same draws, bit for bit
  - v2/src/chronos2/moirai/edge/**
  - v2/src/chronos2/moirai/neighbourhood/**
  - v2/src/chronos2/moirai/warnings/**
  - v2/config/edge_warnings.yaml
  - v2/tests/moirai/edge/**
  - v2/tests/moirai/neighbourhood/**
  - v2/tests/moirai/warnings/**
  - v2/tests/mnemosyne/test_ontology.py                 # one assertion, made stricter (see "Fixed against the code")
  - docs/v2/BUILD_NOTES.md
may_modify_tests:
  - v2/tests/mnemosyne/test_ontology.py
```

# B48 — Edge check II: the rest of the evidence

*Amended 27 Dec 2026 (V2-D62, V2-D63, V2-D64: the founder's G2 answers and approval of P-28):*
- *Every candidate must declare a neighbourhood and run it as counted trials: the stricter (f) of P-22, so the "no grid, N = 1" exemption is gone.*
- *C4's null runs sequentially, with a cap set by the idea's bar.*
- *C6's evidence adds the sealed p-value and the look's number k.*
- *A sibling's look is spent for the whole chain (B46).*
- *The world for a sibling after a look is resized, so its null fits in CI.*

*Amended 30 Dec 2026, after reading this spec against the real code (B43 merged; B45 merged since; B46 on its branch). No pass mark, world, seed, draw count or verdict changes. Five things would have halted the builder:*
- *`run_sealed` (`screen/run.py`) can't read sealed data through B46's door, and the file wasn't in `touches`.*
- *The VERIFICATION wall breaks one assertion in `test_ontology.py`.*
- *The planted world's null would take about 41 minutes, against this spec's own two-minute halt. A faster way to make the same draws is specified and measured.*
- *The worlds' data must not be stored as synthetic, or no idea gets a place and nothing can pass.*
- *Two known answers used a searched hypothesis with no grid, which the store refuses.*

*The choices the spec left open are fixed in "Fixed against the code".*

## Why
B47 wrote the decision table and gathered the evidence for the first three criteria. This build gathers the other three (does it beat random timing; is it a broad hill or a lone spike; does it hold up on the sealed data), adds the warnings, and puts the steps in the one order that keeps the trial count honest. After this build the edge check runs end to end, and the only thing that stops a strategy from passing is that the neighbourhood rule hasn't been chosen yet (that happens with planted edges in B53, V2-D20).

## Read first
- Master doc §6 (all); §10 V2-D20, V2-D21, V2-D31, V2-D34, V2-D38, V2-D46. `BUILD_NOTES.md` §2.
- v1 `src/chronos/moirai/stages/plateau.py` (the docstring: neighbours, freezing N) and `tests/moirai/test_plateau.py`. v1 `configs/gauntlet/v001.json` (`plateau`, `subperiod`, `eligibility`, `capacity`).
- Specs B43 (the screening runner), B45 (`null_benchmark`), B46 (`take_look`, the door's `sealed_look`), B47 (all of it), B18 (`fragmentation_warning`).

## The rules (fixed here)

**The order of a run.** Running a missing neighbour is a new search try and raises N. So N can only be read after the neighbourhood is complete:
1. C1 (data sufficiency). If it fails, stop.
2. **Neighbourhood:** if `neighbourhood_rule` is `null`, C5 is unavailable and no neighbour is run (red team F24). Otherwise find the neighbours; run each one not yet in the store as a SEARCH trial of the same hypothesis; then **freeze the search** (a row in `mnemosyne.search_freeze` for the hypothesis). After that, starting another SEARCH trial for it is refused. If a later candidate of the same hypothesis has a neighbour that was never run, C5 is **unavailable** with reason `search_frozen_missing_neighbours`; the founder decides whether to open a new hypothesis (red team F14).
3. C2 (DSR at the now-final N), C3 (costs), C4 (null), C5 (rule), warnings. Decide (B47).
4. Only if the verdict is `PENDING_SEALED_LOOK`: take the look (B46), run the candidate on the sealed block as a VERIFICATION trial, gather C6, decide again, store the final verdict.

B47's `run_edge_check` is rewritten to follow this order; its signature stays one parameter.

**Neighbours.** From the hypothesis's grid (structured, B10): every grid point that differs from the candidate on exactly one axis, by 1 or 2 steps along that axis's list of values. A point off the grid → `grid_unparseable`, C5 fails. **Every candidate declares a neighbourhood (V2-D62, P-22 (f), the stricter option).** A hypothesis with no grid fails C5, whatever its N: with N = 1, reason `no_neighbourhood_declared`; with N > 1, `undeclared_search_breadth` (a searched point wearing a pre-registered label). v1 let a single pre-registered point pass C5 with nothing to compare; the founder chose to require a declared neighbourhood for every idea, run as SEARCH trials, which raises N honestly and keeps V2-D20's "binding" for every idea. While the rule is `null`, C5 is unavailable before any of this is looked at.

**The neighbourhood rule is pluggable.** A rule takes the candidate's per-bar Sharpe and its neighbours' and returns pass or fail with a reason. Two are built:
- `v1_plateau`: pass if the neighbours' median is at least `0.5 ×` the candidate's, **and** no more than 25% of neighbours are negative while the candidate is positive (v1's values, `plateau.median_frac` and `plateau.max_cliff`) [Certain — read];
- `test_rule`: always pass; tests only, refused by the loader for real runs.
Which rule is active is `neighbourhood_rule` in the protected file (B47). It stays `null` until G5, so C5 is unavailable and nothing passes.

**Lone spike** (independent of the active rule): the candidate's per-bar Sharpe is positive, there are at least `lone_spike.min_neighbours` (3) neighbours, and their median is below `lone_spike.frac` (0.25) × the candidate's. Both values come from the protected file (B47). A lone spike **fails C5** and opens a row in `mnemosyne.lookahead_review`. While a hypothesis has an open review, `run_edge_check` refuses every candidate of it; a review closes only with a row in `lookahead_review_resolution` that names the B44 report it rests on. (Who writes that row is a guard rail: the code can check the report exists, not that a person read it.)

**C4 evidence** = B45's `null_benchmark` on the candidate's trades over the research window, with the seed derived in the frozen config, `min_draws` = the protected `null_min_draws`, and (V2-D64) `stop_after_hits` = `null_stop_hits` and `max_draws` = the idea's cap from B47 (`max(null_min_draws, ceil(null_stop_hits × N / bar_t))`, N read after the neighbourhood is frozen). The evidence carries `null_p`, the draws made, `stopped_on_hits`, N, and the idea's place and R (B43). If the idea's bar is 0 (placed after `lond.gamma_terms`), no cap is computed and the null isn't run: C4 fails with `no_bar_left` (B47). A clearly failing candidate stops in a few dozen draws; one near or past its bar runs to the cap, which grows with N and with the idea's place. **Eligible bars** = bars not inside a gap the door reported, at or after `warmup_bars`, and inside the strategy's `trading_hours` if it declares them (B43). **One pricer:** B45's `OpenToOpenPricer` with the candidate's venue and cost inputs prices both the candidate's statistic and every draw (red team F12).

**C6 evidence.** The look is taken for the config (B46), with `look_end` from the config. One VERIFICATION trial of the candidate's strategy and parameters is started, bound to the look as its only reader, and run on `[seal date, look end)` through B43's `run_sealed` (it never raises N). Evidence: sealed trade count, `net_x2`, and `net_adverse` where funding applies, computed exactly as C3; and (V2-D64) `sealed_p` from the sealed run's per-bar net returns at 2× costs, and `k`, the look's number in the ledger (B47's C6 rule). The record also lists any post-seal dates of this asset that other families' research has read through series joins (V2-D46), from the stored footprints: reported, never decisive.

**Warnings** (`v2/config/edge_warnings.yaml`, an ordinary file: warnings never decide, so these are not protected values; starting values are v1's [Certain — read]):
- *subperiods:* 12-month windows; warn if fewer than 60% have a positive mean net return, or one window holds more than 60% of total net P&L;
- *trade count:* warn below 30 round trips;
- *capacity* (v1's rule, ported [Certain — read, v1 `stages/capacity.py`, `v001.json`]): re-run the candidate at 10× its size with each trade capped at 5% of its bar's volume; warn if the per-bar Sharpe falls by more than 30%, or if more than 20% of the wanted size couldn't be filled;
- *fragmentation:* B18's warning, with the DSR at union N.

**Break-even cost multiple** (reported, never decides): the largest k for which the net result with frictions × k is still positive: `k* = (Σ gross − Σ funding − Σ basis) ÷ Σ frictions`, frictions being the five that the 2× run doubles. `k* > 2` is the same statement as "passes the 2× run".

## Fixed against the code (30 Dec 2026)

**The sealed run** (`run_sealed`, B43). Today it reads before it starts its trial, through `get_bars`, which refuses every sealed read. B46's sealed read is `get_sealed_bars(key, start, end, look_id=, trial_id=, conn=, root=)`: it needs the trial to exist and be bound first, and serves nothing before the look's start. So, with the signature unchanged, the order becomes:
1. Check that the look exists, that its candidate is `trial_id`, that its asset is the series', and that `window` is exactly the look's range. Otherwise `SealedDataError`, and no trial starts (B43's test of this stays as it is).
2. Start the VERIFICATION trial. Its `dataset_hash` covers the series and the look id, because the snapshots aren't known before the read; the stored footprint names them.
3. Bind it (`bind_reader`).
4. Read the warm-up, `[start − warm-up, start)`, with `get_bars(purpose="research")`, or nothing if the warm-up is 0. Read the window with `get_sealed_bars`. Join them.
5. Run and store. The footprint is the sealed read's, look id included, with the warm-up's snapshots and gaps added.

A failure after step 2 ends the trial `errored`, and the verdict is `INCOMPLETE`, `sealed_run_errored` (B47).

**The VERIFICATION wall.** `start_trial` gains `of_trial: str | None = None`. For a VERIFICATION trial it writes the `verification_of` row in the same transaction, naming `of_trial`, or if that is `None` the earliest SEARCH trial with the same hypothesis, strategy class and parameters. With none, it raises `ValueError` and stores nothing.
- The other tests that file VERIFICATION trials already have such a SEARCH trial (checked 30 Dec; B47 sees to B46's).
- One doesn't: the last line of `test_a_search_trial_needs_a_hypothesis_with_a_grid` accepts a VERIFICATION trial under a hypothesis with no grid. It becomes an assertion that this is refused and nothing is stored. That is stricter, and nothing else in the file changes.

**The null's speed** [Certain — run, 30 Dec, on B45's code as merged (#257), on the founder's Mac]. For the planted world's 3,012 trades over 72,288 bars, B45's code takes about 90–105 ms a draw, nearly all of it placing trades: about 41 minutes for 27,431 draws. Two changes, neither of which changes a draw:
- **Placement:** `_sparse` finds the r-th legal start with a counting tree (a Fenwick tree) compiled with numba, instead of listing every legal start for each trade. The generator is asked for the same numbers in the same order. The prototype gave the same starts and left the generator in the same state for 25 draws with one holding time and 25 with five: 109 → 1.2 ms and 111 → 3.8 ms. The starting trees are built once per set of holding times.
- **Prices:** each distinct (entry, exit, side, contracts) is priced once per run and remembered, as the same Decimal.

Together: 2.3 ms a draw, so about 62 s for 27,431 draws and 86 s for 37,841. GitHub's runner will be slower.
- **Known answer:** a copy of the old `_sparse` kept in the test, against the new one: equal starts, restarts and generator state for 25 draws, with one holding time and with five, and with ineligible bars. B45's own tests pass unmodified.

**The worlds' data and ideas.** Bars are stored as source `kraken`, instrument `XBTUSD`, hourly, in the test's own folder, as B43's tests do. Data stored as `synthetic` gives an idea no place (V2-D64), so C4 would be unavailable and the planted world could only end `INCOMPLETE`. Each bar opens at the previous close (the first at 100); high and low are the larger and smaller of open and close; volume is 1e9. Capital and notional are both 100,000. The test venue is a `Venue` built in the test with zero fees and no funding; the 5 bps are a half-spread of 0.00025 a side.
- The world's strategy lives in the test. It decides on the close of the bar before hour `h`, needs no warm-up, and **declares no `trading_hours`**: if it did, the null would draw only from the planted hours.
- Its look-ahead report comes from B44's `check_strategy`, run for real on the research window.

**Neighbours.**
- PostgreSQL's `jsonb` doesn't keep a grid's key order, so "the grid's order" is the axes' **name order**, as B43's `points_of`. The known answers below are unchanged.
- The candidate's parameters must be exactly the grid's axes; otherwise `grid_unparseable`.
- A neighbour is already in the store if the hypothesis has a **completed** SEARCH trial with its parameters and the candidate's window, `dataset_hash` and `cost_config_hash`. Missing ones run through `run_point` with the config's inputs and code coordinate. If one errors, C5 is **unavailable** (`neighbour_errored`).

**Eligible bars and bar numbers.** `n_bars` counts the bars present in the window. `bar_of(t)` is the first present bar opening at or after `t`, or the last bar. A bar is eligible if at least `warmup_bars` bars come before it, warm-up included, and its hour is in `trading_hours` when declared. A missing bar isn't in the list, so nothing can enter on it.

**A candidate with no trades:** C4 is **unavailable** (`no_trades`), decided before any bar is read and without calling the null.

**`k`** is the number of rows in `sealed_look` up to and including this look, counted. Its `seq` can't be used: a refused look leaves a hole.

**Which rule is active.** Tests use `test_rule` through B47's `_run`. There is no other way in.

**Capacity** is worked out from the stored trades and the door's volumes, never by another trial. For each trade: wanted = 10 × notional ÷ entry price; filled share `f` = min(1, 5% of the entry bar's volume ÷ wanted). Each trade's per-bar P&L is multiplied by its `f`, exits are assumed to fill, and the per-bar Sharpe of that series is compared with the original's as v1 does (it may fall by at most 30% of its absolute value). The unfilled share is the mean of `1 − f`.

**Files, exactly 14:** `0007_search_freeze.sql`; `mnemosyne/ontology.py`; `screen/run.py`; `moirai/null/placement.py` and `benchmark.py`; `moirai/edge/gather.py` and `run.py`; `moirai/neighbourhood/rules.py`; `moirai/warnings/checks.py`; `edge_warnings.yaml`; `BUILD_NOTES.md`; tests `moirai/edge/test_edge_worlds.py`, `moirai/neighbourhood/test_neighbourhood_and_warnings.py` and `mnemosyne/test_ontology.py`. As in B45, no `__init__.py`.

## Deliver
1. `moirai/neighbourhood/`: `neighbours(grid, point, steps=2)`, the two rules, `lone_spike(...)`, `NeighbourhoodResult`.
2. `0007_search_freeze.sql`: `mnemosyne.search_freeze`, with a trigger refusing SEARCH inserts for a frozen hypothesis; `mnemosyne.verification_of` (`trial_id` primary key, `search_trial_id`) with a constraint trigger, deferred to commit, that refuses a VERIFICATION trial without a row naming a SEARCH trial of the same hypothesis, strategy class and parameters (red team F6: this makes B43's rule a wall); `mnemosyne.lookahead_review` and `lookahead_review_resolution`. All append-only, hashed, journaled.
3. `moirai/edge/gather.py`: `gather_c4`, `gather_c5` (runs missing neighbours through B43's runner, then freezes the search), `gather_c6`. `moirai/edge/run.py`: the order above.
4. `moirai/warnings/`: the four warnings and `break_even_multiple`.
5. `v2/config/edge_warnings.yaml`.
6. Tests, including the end-to-end worlds below.

## Steps
1. Tests (red). 2. Neighbourhood and rules. 3. Search freezing, the VERIFICATION wall, `run_sealed`. 4. The null's speed; `gather_c4`, `gather_c5`, `gather_c6`; the new `run.py`. 5. Warnings, break-even. 6. End-to-end worlds. 7. Report.

## Known answers and checks

**Neighbours.** Grid `{fast: [5, 10, 20, 40], slow: [50, 100, 200]}`, candidate `(10, 100)`: neighbours are `(5,100)`, `(20,100)`, `(40,100)`, `(10,50)`, `(10,200)`: five, in this order (axes in name order, then values in the axis's order). Candidate `(5, 50)`: `(10,50)`, `(20,50)`, `(5,100)`, `(5,200)`. Candidate `(7, 100)` → `grid_unparseable`.

**Rules** (candidate per-bar Sharpe 1.0):

| Neighbours | `v1_plateau` | Lone spike |
|---|---|---|
| 0.9, 0.8, 0.7, 0.6 | pass | no |
| 0.45, 0.40, 0.42, 0.38 (median 0.41) | fail (median) | no |
| 0.9, 0.8, −0.1, −0.2 (median 0.35; 50% negative) | fail (both) | no |
| 0.9, 0.8, 0.7, −0.1, −0.2 (median 0.7; 40% negative) | fail (**cliff only**) | no |
| 0.1, −0.2, 0.05, −0.1 (median −0.025) | fail | **yes** |
| 0.1, 0.05 (two neighbours) | fail | no (fewer than three) |
| candidate −0.5, neighbours anything | — | no (candidate not positive) |

**The count stays honest.** A hypothesis with 6 SEARCH trials, candidate `(10, 100)`, two of its five neighbours not yet run. After C5: `search_n == 8`, the C2 evidence shows `N == 8` (not 6), and a 9th `start_trial(kind=SEARCH)` for that hypothesis is refused. VERIFICATION trials (the sealed run) are still accepted.

**No grid** (with `test_rule` active), on the pure neighbourhood function, given the grid and N as arguments: the store refuses a SEARCH trial without a grid (B10), so neither case can be built there. N = 1, no grid → C5 `fail`, `no_neighbourhood_declared` (V2-D62). N = 3, no grid → C5 `fail`, `undeclared_search_breadth`. With the rule `null`: both → C5 unavailable.

**After the freeze.** A second candidate `(40, 200)` of the same hypothesis, whose neighbour `(20, 200)` was never run → C5 unavailable, `search_frozen_missing_neighbours`; `search_n` unchanged.

**VERIFICATION is a wall now.** Inserting a VERIFICATION trial with no `verification_of` row → refused at commit; one naming a SEARCH trial of another hypothesis, or with other parameters → refused.

**Lone-spike review.** A candidate that is a lone spike → `FAIL`, one `lookahead_review` row; a second candidate of the same hypothesis → refused before anything is read; after a resolution row naming a passing B44 report → accepted.

**The sealed look is taken only when allowed.** A candidate that fails C3: no look row exists afterwards. A candidate whose verdict is `PENDING_SEALED_LOOK` (with `test_rule`): exactly one look row, one VERIFICATION trial with a footprint naming the look, and a second `run_edge_check` on the same config returns the stored final verdict and writes nothing (B47's one-final-verdict rule). `LOOK_SPENT` appears only for a config whose lineage's look was used by **another** config: H2's candidate, after H1 (its sibling) has looked.

**The null, sequentially (V2-D64).** For the planted-edge candidate (place 1, R 0, N 15) the null's cap is 27,431 draws and it runs to the cap (no draw beats it), so `p_idea = 15 × null_p ≤ 0.0054683716054007535`. For the noise world's candidate the run stops on its 10th hit, long before 1,000 draws, and C4 fails. Both runs are recorded with their draws made and the time taken.

**Ideas and looks counted (V2-D64).** After the planted-edge world passes, its idea's outcome says `lond_pass` true. The next idea entered has R = 1. Its sealed look, if it gets one, is k = 2, with bar `0.5 / 1.5 = 0.3333…`.

**Warnings.**
- Subperiods: four windows with mean returns `+, +, +, −` → no warning; `+, +, −, −` → warning (50%). Window P&Ls `10, 1, 1, 1` → warning (10/13 = 76.9%).
- Trade count: 29 → warning; 30 → none.
- Break-even: trade A of B47 (gross 10, frictions 8, funding −5): `k* = 15/8 = 1.875`. Trades A and B together: `k* = 40/16 = 2.5`. With all frictions zero → `k*` is reported as unbounded, not a division error.
- A result with every warning raised and a passing table still ends `PASS` (repeats B47 row 23, end to end).

**End-to-end worlds**, pinned here so the pass/fail is committed before anything runs (red team F13). All use B43's runner, `test_rule` as the active rule, the null drawn sequentially to the idea's cap (V2-D64), and a **test venue** whose costs at 1× are 5 bps per round trip, with no funding.
- *The planted-edge world* [values from a prototype, run 17 Nov]. Hourly bars from `2018-01-01T00:00Z` to `2026-11-01T00:00Z` (77,424 bars; 72,288 before the seal, 8.25 years). Hourly log returns `0.004 × standard normal` from `numpy.random.default_rng(48001)`, plus `0.25 × 0.004 = 0.001` in every hour from 03:00 to 06:59 UTC. Prices `100 × exp(cumulative sum)`. The strategy: go long at the start of UTC hour `h` and hold `d` hours; grid `h ∈ {1, 2, 3, 4, 5}`, `d ∈ {2, 4, 6}`, all 15 run with `run_grid` (N = 15); candidate `(3, 4)`; target Sharpe 1.0 (C1 needs 6.18 years); `look_end = 2026-11-01T00:00Z`. Expected: `PENDING_SEALED_LOOK` before the look; 214 sealed trades; `sealed_p` at most 0.5 at look k = 1; then **`PASS`**. The prototype's candidate DSR was 1.0000 at N = 15 already with half this edge; each planted trade earns about 40 bps before costs.
- *Noise:* the same world with the planted 0.001 removed, the same grid and candidate: **`FAIL`**, with C3 failing (about 3,000 trades at 10 bps each against no edge).
- *T-e:* B47's 280-trial construction, given a 280-point grid (all 280 points are already trials, so no neighbour runs): **`FAIL`**, with C2 failing. (T-e has returns, not trades, so C3 fails too and C4 is unavailable; a fail outranks a gap.)
- *Doubled funding income* (B47's trade A pattern repeated): `FAIL`, on C3 only. The trades are stored by hand and `gather_c3` reads them. The other criteria's evidence is B47's row 1, because no bars stand behind these trades. The venue has funding and its adverse level isn't set; the 2× run's fail outranks that gap.
- *A sibling after a look:* H1 and H2 are siblings; H1's candidate (the planted world) looks. H2, entered after H1's pass (place 2, R 1, bar `0.0007927986306097622`), has the grid `h ∈ {2, 3, 4}`, `d = 4` (N = 3, a null cap of 37,841 draws) and candidate `(3, 4)`. It reaches `PENDING_SEALED_LOOK` and ends `LOOK_SPENT`.
- Every verdict row points to a frozen config, and every trial it read has a footprint inside the research window except the one sealed run.

## Not in this build
Choosing the neighbourhood rule (B52, B53) · the look-ahead kit itself (B44; this build only raises the flag) · the basis check (P-15, not accepted) · running on the real engine (after G3).

## Halt if
- Running missing neighbours needs something B43's runner doesn't offer.
- Freezing the search can't be done as one new append-only table, `mnemosyne.search_freeze` (`hypothesis_id` primary key, `frozen_at`), checked by a trigger on `trial` inserts of kind SEARCH (migration `0007`). That is the design; anything else is a halt.
- A deferred constraint trigger for `verification_of` isn't possible with B09's append-only machinery.
- A null run to its cap takes more than about two minutes in CI (V2-D64). Report the draws and time; don't lower the cap or the hits.
- The faster placement gives any draw that differs from B45's.
- An existing test other than the one line in `test_ontology.py` would have to change, or the build needs a 15th file (M's file cap). Going over a line cap is recorded in the report, not a halt (V2-D54).
- The planted-edge world doesn't end `PASS`: report which criterion stopped it, with its numbers. Don't change the world, the seed or the strategy.
- The end-to-end worlds take more than about five minutes in CI.

## For the gate
`BUILD_NOTES.md` §2 (this build edits it): "neighbour runs raise N; N is frozen before the DSR is read (B48)". The G2-onwards status board: edge check runs end to end; cannot pass until the neighbourhood rule is chosen at G5.
