# P-28 simulation: plan and win/lose criteria, written before running

*Written and pushed 27 Dec 2026, before the simulation was run: the commit that adds this file comes before the one that adds the results. Fake data only, no real prices (V2-D60).*

## What is simulated

Streams of **10, 100 and 1,000 ideas**, each tested in order. Each idea has **20 variants** (its screen grid), and all three options keep today's bar too (DSR ≥ 0.95 inside the idea, at N = 20).

- **Returns:** daily, 8.25 years of research history (3,011 days) plus a one-year sealed block (365 days). Student-t with 4 degrees of freedom, scaled to unit variance (fat tails: kurtosis well above normal).
- **Correlated ideas:** every variant's return = its edge + b·(a market factor shared by all ideas) + (a factor shared by the idea's 20 variants) + its own noise. Each idea's loading b is ±0.5 with a random sign, so some pairs of ideas move together and some move opposite (not positive dependence). The variants of one idea correlate at about 0.7. The market factor is fat-tailed too.
- **Pure-noise worlds:** every idea has edge 0.
- **Planted-edge worlds:** 10% of ideas, chosen at random, have a real yearly Sharpe after costs of 1.0 or 1.5 (half each), on every variant; the rest have 0.
- **Each idea's p-value** (B and C): the best variant's one-sided p-value from its t-statistic (standing in for B45's null draws, which give the same thing in the limit), **multiplied by 20 and capped at 1**. The best of 20 variants is picked after seeing them, so its raw p-value is too small; multiplying by the number of variants (Bonferroni within the idea) makes it valid under any dependence between variants. Without this, LOND's guarantee doesn't hold.
- **Options:** A, DSR ≥ 0.95 at N = all trials so far, with the spread of all trials' Sharpe ratios so far; B, reshaped LOND (α = 0.05, the γ sequence of O28-options.md, divided by H_t; bar fixed from the passes before the idea); C, alpha spending, p ≤ 0.05·6/(π²t²). Baseline: today's rules (DSR at N = 20 and the null at p ≤ 0.05).
- **Sealed look,** for an idea that passed: its best variant's t-statistic on the sealed year must reach the bar of S2 (p ≤ 0.5/H_k, k = sealed looks so far, this one included) for every option; the baseline needs only a positive result (today's rule).
- **Runs:** 400 streams of 10 ideas, 200 of 100, 40 of 1,000, for each world. Fixed seeds.
- **Measured:** the share of junk among passes (passes with edge 0 ÷ all passes, summed over runs); the share of real edges found (passes with an edge ÷ ideas with an edge); in pure noise, the share of runs with at least one pass. Each both after the research bar alone and after the sealed look as well.

## Criteria, fixed now

B **loses** if either holds; otherwise B **wins**:

1. **Junk:** in the planted-edge worlds, B's share of junk among passes is **above 5%** after the research bar, at any stream length; or, in pure noise, **more than 5%** of B's runs pass anything after the research bar.
2. **Real edges found:** at 100 or 1,000 ideas, B finds **fewer real edges** (after the sealed look) than another option that meets criterion 1, by more than 2 percentage points (the noise in 200 and 40 runs).

If B loses on 2, the option that beats it is recommended. If B loses on 1, B is rejected whatever its power, and the recommendation is the best option that meets 1. A meeting neither criterion is reported as such.

## What this simulation doesn't test

B45's real null draws and their early stopping (the p-value here is the t-statistic's; the draw procedure is checked when B45 is built); costs (returns are net after costs); chains of linked ideas (O-14); the order in which real ideas arrive.
