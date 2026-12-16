```yaml
id: B08
title: Statistics III — cross-checks against outside libraries
size: S
model: opus
who: loop
needs: [B07]
ticks: 2
touches:
  - v2/pyproject.toml
  - v2/uv.lock
  - v2/tests/stats/oracles/**
  - v2/tests/test_oracles_are_test_only.py
  - docs/v2/COMPONENTS.md
  - docs/v2/BUILD_NOTES.md
may_modify_tests: []
adds_dependencies: [arch, quantstats, ml4t-diagnostic]   # v2/pyproject.toml is founder-owned: this build's pull request needs the founder's review
```

# B08 — Statistics III

*Amended 16 Dec 2026 (founder decision on B08's halt, option (a)), after tick 1 halted. ml4t-diagnostic 0.2.1 did not behave as the original ml4t checks said:*
- *its N = 100 cap applies only to the variance-shrink factor, not to the expected maximum it subtracts, so its DSR at N = 1,000 is not its DSR at N = 100;*
- *its default DSR from raw returns scales the Sharpe variance by (1 + ρ)/(1 − ρ), ρ the sample lag-1 autocorrelation, which `BUILD_NOTES.md` §2 didn't record.*

*Checks 1 and 3 are now made in its i.i.d. form, check 2 is restated, check 4 records the trap, and step 4 adds the trap to `BUILD_NOTES.md` §2. The numbers below are from the halted tick [Certain — run, B08 tick 1, `claude/b08` at `b9353fe`]. Nothing else changes; the tick-1 commits (the dependency group, and arch and quantstats green at `9489b53`) stand.*

## Why
B06 proved v2 equals v1. This build asks a different question: does v1 equal the rest of the world? Three well-tested libraries compute some of the same things. Where they agree with us, good. Where they differ, the difference must be one we already know about and have written down, and nothing else.

These libraries are **test-only**: nothing under `v2/src/` may import them.

## Read first
- `COMPONENTS.md` §1 rows `arch`, `quantstats`, `ml4t-diagnostic`. `BUILD_NOTES.md` §2: the quantstats bullet, the "Not every DSR is v1's DSR" bullet, the bootstrap-coverage bullet.

## Deliver
1. A `oracles` dependency group in `v2/pyproject.toml`: `arch`, `quantstats`, `ml4t-diagnostic`, pinned by the lock. CI's **tests** job already installs all groups (B01).
2. `v2/tests/stats/oracles/test_arch.py`, `test_quantstats.py`, `test_ml4t_diagnostic.py`.
3. `v2/tests/test_oracles_are_test_only.py`: fails if any file under `v2/src/` imports one of the three.

## Steps
1. Add the group, lock, confirm all three install on Python 3.14 together with the rest. Commit.
2. Commit the three test files (red where our function isn't imported yet; then green).
3. The test-only guard.
4. Docs, report (with the installed versions). `BUILD_NOTES.md` §2 gains the autocorrelation trap, as a sub-bullet of "Not every DSR is v1's DSR": ml4t-diagnostic's default DSR from raw returns multiplies the Sharpe variance by (1 + ρ)/(1 − ρ), ρ the sample lag-1 autocorrelation. Pass `autocorrelation=0.0` for the i.i.d. form, the one that matches ours. On series A the default gives 0.382813 against 0.378506.

## Known answers and checks
Fixed inputs: series A = 2,000 normals (mean 2e-4, sd 1e-2), seed 101; series B = AR(1) with φ = 0.5 on the same shocks.

- **arch, Newey–West:** our `newey_west(B − mean(B), m)` for m ∈ {0, 4, 12} equals arch's Bartlett-kernel long-run variance at the same lag to a relative **1e-10**. (Sort out the convention first, in the test's docstring: population vs sample scaling, whether the mean is removed. The tolerance isn't negotiable; the convention mapping is the work.)
- **arch, stationary bootstrap:** with block probability p from our `block_p_from_returns(B)`: the bootstrap variance of the mean from **40,000** resamples with ours (`numpy.random.default_rng(301)`) and from 40,000 with arch (seed 302) agree within **6%** of each other, and each is within 6% of `pr_lemma1_variance(B, p)`. (Same band and resample count as v1's probe. At 5,000 resamples this check would fail a correct implementation about one run in twenty, which invites re-running until it passes.)
- **quantstats:** with `periods=365`, its Sharpe on A equals `per_bar_sharpe(A) · sqrt(365)` to **1e-9**. Called without `periods`, the two differ by the factor `sqrt(252/365)`: assert that too, as the trap on record.
- **ml4t-diagnostic DSR**, four checks whose expected results are stated here, not derived by the builder. Checks 1–3 call it with **`autocorrelation=0.0`**, its i.i.d. form:
  1. *It ignores skew and kurtosis when testing against zero.* Two series with the same mean, standard deviation and length but different skew and kurtosis (series A; and A with its largest 1% of values doubled, then rescaled to A's mean and standard deviation) get the **same** ml4t DSR at N = 1 (to 1e-12; tick 1 measured 0.3785060954502793 for both, 4e-16 apart), while ours differ.
  2. *Its table stops at N = 100, for the variance-shrink factor only.* On series A with V = 1e-4:
     - its variance-shrink factor at N = 1,000 equals its factor at N = 100, to 1e-12 (tick 1: 0.42942 at both);
     - its DSR at N = 1,000 equals the value rebuilt from **N = 1,000's** expected maximum, √V · E[max of 1,000 normals], and **N = 100's** factor, to 1e-12;
     - its DSR at N = 1,000 is **not** its DSR at N = 100 (tick 1: 1.98e-5 against 3.96e-4), asserted as the reason the original check was wrong.
  3. *T, not T − 1, and variance at the threshold.* At N = 1 with benchmark 0, its value equals `Φ(SR · sqrt(T))` to 1e-9 (tick 1: 0.378506), where ours is `Φ(SR · sqrt(T − 1) / sqrt(1 − skew·SR + (kurt − 1)/4 · SR²))`.
  4. *The trap on record: its default corrects for autocorrelation.* Called **without** `autocorrelation` (its default, from the raw returns), at N = 1 with benchmark 0, its value equals `Φ(SR · sqrt(T) · sqrt((1 − ρ)/(1 + ρ)))` to 1e-9, where ρ is the sample lag-1 autocorrelation of the series. On series A that is 0.382813, which is neither check 3's value nor ours (0.378527).
- No file under `v2/src/` imports `arch`, `quantstats` or `ml4t_diagnostic`.

## Not in this build
SPA/StepM/MCS (need stored trial returns and a use for them) · reports with quantstats.

## Halt if
- A library disagrees with us beyond the stated tolerance for a reason not already in `BUILD_NOTES.md` §2. That is a finding, possibly about v1: write up both numbers and the suspected cause, and stop.
- `ml4t-diagnostic` can't be installed alongside the others (its notes say it conflicts with `ml4t-live`, which we don't install).

## For the gate
`COMPONENTS.md` §1 (this build edits those three rows): versions installed, "test-only, B08". `BUILD_NOTES.md` §2: any convention mapping that took effort to find.
