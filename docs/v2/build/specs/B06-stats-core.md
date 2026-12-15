```yaml
id: B06
title: Statistics I — the ported core, its known-answer tests, the v1 oracle
size: M
model: opus
who: loop
needs: [G1]
ticks: 3
touches:
  - v2/src/chronos2/stats/**
  - v2/tests/stats/**
  - v2/tests/known_answers/v1_oracle/**
  - v2/tools/v1_oracle/**
  - docs/v2/COMPONENTS.md
  - docs/v2/BUILD_NOTES.md
may_modify_tests: []
```

# B06 — Statistics I

*Amended 15 Dec (founder decision, after B06's halt at step 4 on PR #83). Before, every float had to be within 1e-10 of v1, each number on its own. That depends on the processor, not on the port: numpy hands dot products to a linear-algebra library (OpenBLAS on Linux, Accelerate on a Mac), which adds numbers in a different order on different processors. A value that nearly cancels then moves by more than 1e-10 of itself.*
- *Measured:*
  - *on an AVX-512 runner, one `circ_autocov` value differs by 1.82e-10 relative;*
  - *on an Apple-silicon Mac (Accelerate), the worst is 1.66e-10, measured on inputs rebuilt on the Mac, which differ from v1's in the last bit (second amendment);*
  - *with the same kernel on both sides, all 850 cases match v1 bit for bit.*
- *The amended rule scales the tolerance to the size of the array and the number of values summed (Deliver 4).*
- *Non-floats stay exact.*
- *Planted real bugs must still fail, on the Mac and in CI.*

*Amended again 15 Dec (founder decision, PR #83's review round). On an Apple-silicon Mac, numpy's `rng.uniform` and `rng.normal` round `lo + (hi − lo)·u` and `mean + sd·z` as one fused multiply-add, so the inputs rebuilt from the seeds differ from v1's in the last bit, for 15 of the 17 functions. Exact parity is therefore checked on CI (Linux x86), where v1's inputs rebuild exactly. The planted-bug tests run on the Mac and in CI.*

## Why
These functions decide whether a strategy's result is luck. v1 has them, tested against the published papers, and they pass today (28/28 probe checks, 35 tests) [Certain — run in the pre-build audit]. The job is to move them without changing a digit, and to prove that with a second, independent comparison against v1 itself.

## Read first
- v1 `src/chronos/moirai/statistics.py` (270 lines) and `tests/statistics/` (7 files, 407 lines, 35 tests).
- `BUILD_NOTES.md` §2, the bullets on DSR/PSR conventions.
- `COMPONENTS.md` §2, row "Statistics core".

## Deliver
1. `v2/src/chronos2/stats/core.py` with these 17 functions, same signatures, same maths: `lo_se_sharpe`, `lo_eta`, `newey_west`, `nw_weights`, `circ_autocov`, `pr_lemma1_variance`, `stationary_bootstrap_indices`, `block_p_from_returns`, `sr_star`, `psr`, `dsr`, `per_bar_sharpe`, `sample_skewness`, `sample_kurtosis`, `mean_pairwise_correlation`, `effective_trials`, and `years_to_significance` (v1's `atropos_years`, renamed; docstring says so).
   - Not ported: `sweep_trial_variance` (a v1 measurement helper with a Binance-era cost default).
   - Docstrings keep the paper references. Remove v1 stage numbers ("stage 4.1") from them.
2. `v2/tests/stats/`: the six v1 test files and `conftest.py`, with **only** import paths and the renamed function changed. Same assertions, same tolerances, same seeds.
3. **The v1 oracle.** `v2/tools/v1_oracle/dump_stats.py`, run in the **v1** environment (`uv run python v2/tools/v1_oracle/dump_stats.py` from the repo root), calls v1's functions on fixed inputs and writes `v2/tests/known_answers/v1_oracle/stats.json` (floats by `repr`; a header with the v1 commit, numpy and scipy versions).
   - Inputs: for each function, seeds 1000–1049 into `numpy.random.default_rng`, drawing arguments from ranges written at the top of the script (returns: normal, mean 1e-4, sd 2e-3, length 500–5,000; AR(1) series with φ ∈ {0, 0.3, 0.6}; N ∈ {1.0001, 2, 10, 280, 5,000}; V ∈ [1e-6, 1e-3]; T ∈ [100, 50,000]).
4. `v2/tests/stats/test_v1_parity.py`: every v2 function reproduces the oracle by this rule (amended 15 Dec):
   - **Non-floats are exact.** The bootstrap's integer indices are equal and integer-typed. Every array has v1's shape. NaN and ±inf sit exactly where v1's do.
   - **Floats.** For each call, with v1's result `w` (one number, or an array) and v2's `g`, every element `i` must satisfy

     `|g_i − w_i| ≤ max( 1e-10 · |w_i| ,  k · eps · n · S )`

     where:
     - `eps = 2.220446049250313e-16` (`numpy.finfo(float).eps`);
     - **`n`** is the largest dimension of any array argument of that call, which is the number of observations a sum in it runs over. It is 1 when the call has no array argument;
     - **`S = max_j |w_j|`** over the finite elements of v1's result. For a single number, `S = |w|`;
     - **`k = 4`**.
   - **Why this formula.**
     - *The first term* is the spec's original rule, kept. For single numbers it is the binding one: with `n ≤ 5,000`, `4 · eps · n ≤ 4.4e-12 < 1e-10`. So single-number results are judged exactly as before, and a v1 answer of exactly 0 still needs exactly 0.
     - *The second term* is the size of a summation-order difference. Adding `n` numbers in floating point, in any order, gives a result within about `(n · eps / 2) · Σ|terms|` of the exact sum (the standard error bound for recursive summation; pairwise and blocked summation, which BLAS uses, are tighter). Two different orders are therefore at most `n · eps · Σ|terms|` apart. For the array results here, `Σ|terms|` is at most `S`: for `circ_autocov`, Cauchy–Schwarz gives `Σ_t |x_t x_{t+h}| / n ≤ autocov(0) = S`. So a reordering moves any element by at most `n · eps · S`, however close that element is to zero.
   - **Why k = 4.** `k = 1` is the worst case for the sum alone. The extra factor covers the few roundings around it (centering by the mean, dividing by `n`), with margin.

     Measured on the Mac (Accelerate), on inputs rebuilt there (last-bit different from v1's), the worst drift is 0.002 · eps · n · S (`circ_autocov`, `newey_west`). The builder's measurements under six x86 OpenBLAS kernels give 7.2e-16 · S at `n` up to 4,941, about 0.0007 · eps · n · S. So `k = 4` sits more than 1,000 times above what any machine showed.

     It stays tiny next to a real bug: at `n = 5,000` the allowance is 4.4e-12 · S, while each planted bug below moves values by more than 1e-6 · S. Measured on the Mac, on the oracle's 50 seeds (inputs rebuilt there), all five are caught on 50 of 50 seeds; the smallest move is 2.6e-5 · S (`newey_west` with the window one too long).
   - **Planted bugs must fail.** The test file also checks that the comparison rejects each of these, computed on the oracle's own inputs, and the builder's sabotage runs show the same with `core.py` itself edited, on the Mac and in CI:
     - `circ_autocov` one lag off (the series shifted by one);
     - `circ_autocov` with divisor `n − 1` instead of `n` (wrong `ddof`);
     - `newey_west` with the lag window one too long;
     - `sample_skewness` with its sign flipped;
     - `per_bar_sharpe` with the standard deviation's `ddof` changed.

     A planted bug that passes on either machine is a halt.
   - **Where parity runs** (second amendment): exact parity on CI (Linux x86); planted-bug tests on Mac and CI; on a machine that can't rebuild v1's inputs exactly, the parity test skips with that reason.
   - **`dump_stats.py` keeps its kernel pin** (`OPENBLAS_CORETYPE=Haswell`, one thread). The builder added it in step 3, before any parity result, so that CI can regenerate `stats.json` exactly. It is approved here as part of the amendment.
5. Nothing to add to the workflow: B01's **v1-oracle** job already runs every `v2/tools/v1_oracle/dump_*.py` in the v1 environment and fails if a committed JSON differs. That proves the oracle file really comes from v1.

## Steps
1. Copy the six test files with the import changes; commit (red: module missing).
2. `core.py` → the 35 tests green.
3. `dump_stats.py`; generate and commit `stats.json`.
4. `test_v1_parity.py` → green.
5. The `v1-oracle` job is green on the pull request, and its log shows `dump_stats.py` ran.
6. Docs, report.

## Known answers and checks
- All 35 ported tests pass. Count asserted in the report: block_p 7, effective_trials 10, lo_2002 2, newey_west_1987 5, politis_romano_1994 3, psr_dsr 8.
- `years_to_significance(1.0) == 6.182557232019766`, `(0.5) == 24.730228928079065`, `(2.0) == 1.5456393080049415` (to 1e-12) [Certain — run on v1, 16 Nov].
- `dsr(0.05, T=1000, V=0.0004, N=1) == 0.9428733922457418` and `N=280 → 0.4066753996037846` (to 1e-12) [Certain — run on v1, 16 Nov].
- `sr_star` goes negative for N just above 1 and `dsr(..., floor_at_zero=True)` floors it at 0 (a ported test covers this; confirm it is among the 35).
- Parity: 17 functions × 50 seeds, all within the amended rule (Deliver 4), on CI (Linux x86), with no kernel pin in the test. On a machine that can't rebuild v1's inputs exactly, the parity test skips with that reason.
- The five planted bugs in Deliver 4 each fail the comparison, on the Mac and in CI.
- `stats/core.py` imports only `numpy` and `scipy.stats`.

## Not in this build
The math probe (B07) · mid-rank counters (B07) · outside-library cross-checks (B08) · any use of these functions.

## Halt if
- A ported test needs any change beyond imports and the one rename.
- Parity fails the amended rule (Deliver 4) for any function on CI, or a planted bug passes on either machine. For `stationary_bootstrap_indices` specifically: if the cause is a change in numpy's random methods between versions, say so with the evidence and stop; the fix (compare distributions, or pin the draw order) is a statistical choice.

## For the gate
`COMPONENTS.md` §2 "Statistics core": ported in B06 (this build edits that row). `BUILD_NOTES.md` §2: the oracle method (the v1 environment writes a JSON of known answers; a CI job regenerates and diffs it).
