# A pass mark that gets stricter with the number of ideas tested (P-28, for O-28)

> **Approved 27 Dec (founder): option B, with the S2 sealed bar and the counting rule; p multiplied by the idea's actual number of variants, not a fixed 20. Locked as V2-D64.** The figures below use 20 variants as an example.

*Written 27 Dec 2026; revised twice the same day after the founder's reviews (LOND's bar falls below what 1,000 null draws can show; dependence between ideas; plain Sharpe terms; then: a simulation run before B47, when an idea counts, and the standard error corrected). A proposal, not a decision. Every option only adds a bar: the existing criteria all stay.*

**How the choice is made (founder, 27 Dec; V2-D60):** the option is chosen on planted, fake data only (the acceptance test's planted-edge and pure-noise worlds), and locked before any real idea is tested. No switching to an easier option afterwards.

## The problem

V2-D60 allows any number of ideas. Criterion 2 (DSR at honest N) counts trials only inside one hypothesis, and the fragmentation check (V2-D31) only warns. So the 500th idea faces the same bar as the 1st, and an endless search passes junk by luck. The sealed look (criterion 6) has no significance bar: 200 trades and net positive after 2× costs.

## Assumptions behind every number below

- **Research history: 8.25 years** of pre-seal hourly data (2018-01-01 to the seal), as in B48's planted-edge world [Certain — read, B48 spec].
- **20 variants per idea** (the screen's grid), all counted in that idea's DSR [Guessing: a typical grid].
- Sharpe is yearly, after 1× costs. **Standard error (corrected 27 Dec):** the large-sample formula √((1 + SR²/2)/n) (Lo 2002) holds for the **per-period** Sharpe over n periods [Likely: from memory of Lo 2002, not re-read today]. With daily returns the per-day Sharpe is SR/√365, so the yearly standard error is √((1 + SR²/730)/T), about 1/√T: 0.35 over 8.25 years. The first version put the yearly Sharpe into the formula (0.43), which understated every pass chance. With a per-period Sharpe this small, fat tails barely change the formula (Mertens 2002 adds skew and kurtosis terms multiplied by the per-period Sharpe) [Likely: from memory]; serial dependence in returns would widen it [Likely].
- **Each idea's p-value is multiplied by its number of variants, capped at 1** (20 in these figures; in use, the idea's actual number of variants, as the founder set on approval, V2-D64) (found while writing the simulation): the best of 20 is chosen after seeing them, so its own p-value is too small to be valid for LOND or C. Bonferroni inside the idea fixes that under any dependence between variants. B's and C's bars below include it.
- "Pass chance" is the chance that a strategy with that true Sharpe clears the bar on the research history alone. The sealed look is a separate, later step (last section).
- **Today's bar** already demands a lot: DSR ≥ 0.95 at 20 variants needs a yearly **Sharpe of about 1.23** over 8.25 years. The null test at p ≤ 0.05 is weaker. So a new bar only matters once it rises above 1.23.

## 1. Option B as first written breaks: from which idea

B45's p-value is `(1 + G + E/2) / (1 + B)`, so with its default B = 1,000 draws the smallest p-value it can return is 1/1001 ≈ 0.001 [Certain — read, B45 spec]. With no idea passed yet:

| Version | Bar falls below 0.001 at |
|---|---|
| LOND as first written | **idea 4** |
| LOND after 3 ideas have passed | idea 13 |
| Reshaped LOND (needed for dependence, §2) | **idea 2** |
| Alpha spending (option C) | idea 6 |

From that idea on, nothing could pass, whatever its edge. So any option on the null test's p-value needs one of these fixes:

**Fix 1: enough draws for the current bar, stopping early when an idea is clearly failing (recommended).** Draw in batches and stop as soon as 10 draws beat the candidate. The p-value is then 10 / (draws so far), the standard sequential Monte Carlo p-value of Besag and Clifford (1991) [Likely: standard, not re-read today]. A junk idea (p near 0.5) stops after about 20 draws. Only an idea near the bar runs up to the cap of 10 ÷ bar draws. The cap keeps the Monte Carlo error small next to the bar. B45's "at least 1,000 draws" is then a floor for ideas that run to the end, and stopping a clearly failing idea early would need a one-line change to the B45/B47 specs, made with the P-28 approval.

Compute, at 5.4 ms per draw (measured 27 Dec on a prototype: 8.25 years of minute bars, 6,000 trades, summed in Decimal as B45 does) [Certain — run, on the prototype, not B45's code, which isn't built]:

| Idea | Reshaped LOND bar | Cap (draws), only for an idea near the bar | Time at the cap, 1 core | On the VPS's 6 cores | A clearly failing idea |
|---|---|---|---|---|---|
| 1st | p ≤ 0.0055 | 1,829 | 10 s | 2 s | about 20 draws, under 1 s |
| 10th | p ≤ 0.00014 | 73,533 | 6.6 min | 1.1 min | under 1 s |
| 100th | p ≤ 0.0000082 | 1.22 million | 1.8 h | 18 min | under 1 s |
| 1,000th | p ≤ 0.00000053 | 19 million | 29 h | 4.8 h | under 1 s |

**Fix 2: the p-value from 1 − DSR.** No draws and no compute. But DSR's p-value comes from a normal approximation (with skew and kurtosis terms), which isn't reliable at p-values of one in a million on fat-tailed crypto returns [Likely]. It also tests something else: DSR asks whether the best variant beats luck across variants, and the null asks whether the timing beats random entries. Using it would quietly turn the null test back into a fixed 0.05 check. Not recommended, except as a second bar on top.

## 2. Dependence: our ideas share the same BTC history

**The source:** Zrnic, Ramdas and Jordan, *Asynchronous Online Testing of Multiple Hypotheses*, JMLR 2021, Theorem 4 [Certain — read, arXiv 1812.05068, the HTML version]:
- (a) "The LOND algorithm satisfies FDR(t) ≤ α for all t under positive dependence (PRDS)."
- (b) "Reshaped LOND satisfies FDR(t) ≤ α for all t under arbitrary dependence." Its bar is LOND's, divided by the harmonic number H_t = 1 + 1/2 + … + 1/t (the Benjamini–Yekutieli reshaping).

In that paper LOND's bar is α·γ_t·max(passes so far, 1).

**Is our dependence positive (PRDS)?** Not reliably. Two ideas on the same history are often positively related (two trend rules), but a long rule and its short mirror, or a trend rule and a mean-reversion rule, are negatively related. PRDS can't be assumed, so plain LOND's guarantee doesn't hold for us. **Reshaped LOND does**, at the cost of a stricter bar: divided by 2.9 at the 10th idea, 5.2 at the 100th and 7.5 at the 1,000th. All the B numbers here are the reshaped ones.

Option C (alpha spending) rests on the union bound, which holds under any dependence. Option A has no formal guarantee under any dependence.

## 3. In plain terms: the Sharpe each option demands, and the chance a good strategy passes

The bar is the stricter of today's (1.23) and the option's. Research history only; the sealed look is §4. No idea has passed yet in this table, which is B's strictest case.

| Idea | Option | Yearly Sharpe needed | Pass chance, true Sharpe 1.0 | Pass chance, true Sharpe 1.5 |
|---|---|---|---|---|
| **1st** | A, B, C (today's bar decides) | 1.23 | 25% | 78% |
| **10th** | A. Global DSR count | 1.54 | 6% | 46% |
| | B. Reshaped LOND | 1.51 | 7% | 48% |
| | C. Alpha spending | 1.45 | 10% | 55% |
| **100th** | A | 1.77 | 1% | 22% |
| | B | 1.72 | 2% | 27% |
| | C | 1.78 | 1% | 21% |

*(Recomputed 27 Dec with the corrected standard error and the ×20 p-value. "Today's bar" here assumes the 20 variants are independent, the strictest case; variants of one idea are in fact strongly correlated, which makes DSR's bar lower, so the simulation below finds more edges than this table suggests.)*

A strategy with a real yearly Sharpe of 1.0 is already more likely to fail than pass on 8.25 years, even under today's bar. That's the price of honest counting on a short history, not something an option can fix.

## 4. The sealed look

Today it has no significance bar. Two ways to make it rise with the number of sealed looks taken so far (k, all lineages); each adds a bar and removes none. Sealed block assumed one year long (it began on 1 Apr 2026).

| Sealed looks so far | **S1. Best of k noise looks** (first proposal): t ≥ | **S2. Reshaped budget 0.5/H_k**: p ≤ (t ≥) | S2 pass chance, Sharpe 1.0 / 1.5 |
|---|---|---|---|
| 1 | 0 (as today) | 0.50 (0) | 84% / 93% |
| 10 | 1.57 | 0.17 (0.95) | 52% / 71% |
| 100 | 2.53 | 0.096 (1.30) | 38% / 58% |

*(S2's pass chances recomputed with the corrected standard error.)*

On a block this short, S1 throws away most good strategies by the 10th look. S2 still tightens, holds under any dependence (the same reshaping as §2), and cuts a junk candidate's chance of passing from about 50% to 17% by the 10th look. Only candidates that already passed the research bar get a sealed look, so k grows slowly.

## 5. When an idea counts (the founder, 27 Dec)

- **An idea counts from its first test on real price history,** quick screens included. Tests on synthetic data don't count.
- **Its place in the stream is fixed then,** and so is its bar: LOND's bar for idea t uses only the passes decided before its first real test. Its result can't change its own bar.
- **An idea dropped early keeps its place, with p = 1.** It can't pass, but it still tightens the bars after it.
- **A reworked idea counts as a new idea,** with a new place and a new bar.
- **Which spec enforces it:** none yet, because B43–B48 aren't built. When P-28 is approved, two spec amendments carry it:
  - **B43** (the screening wrapper): at the first trial on real prices it registers the idea's place and bar in Mnemosyne, and refuses a real-price trial for an idea with no place;
  - **B47** (the decision): reads the stored bar, multiplies by the variant count, and records p = 1 for an idea closed without a decision.
  - Mnemosyne already refuses edits to a registered hypothesis (B10).

## 6. The simulation (run 27 Dec, criteria fixed beforehand)

Plan and criteria: `simulation-plan.md`, pushed before the run (commit f7993c6, 04:17 EST). Script: `p28_sim.py` (fixed seeds; about 7 minutes). Full output: `simulation-results.md`. "Base" is today's rules. Each cell shows the result after the research bar, then after the sealed look too.

| Ideas | Rule | Pure noise: runs passing anything | Planted: junk share among passes | Planted: real edges found |
|---|---|---|---|---|
| 10 | Base | 25% / 16% | 23% / 16% | 95% / 86% |
| | A | 3.2% / 1.5% | 15% / 11% | 12% / 11% |
| | **B** | **0.2% / 0%** | **0.4% / 0.5%** | **63% / 55%** |
| | C | 2.0% / 1.0% | 1.9% / 0.4% | 71% / 62% |
| 100 | Base | 89% / 69% | 25% / 15% | 95% / 86% |
| | A | 5.5% / 1.5% | 9.7% / 1.7% | 3.3% / 2.9% |
| | **B** | **1.0% / 0.5%** | **0.3% / 0%** | **48% / 39%** |
| | C | 2.0% / 1.0% | 0.6% / 0% | 42% / 35% |
| 1,000 | Base | 100% / 100% | 29% / 18% | 94% / 84% |
| | A | 5.0% / 2.5% | 12% / 0% | 0.6% / 0.5% |
| | **B** | **2.5% / 2.5%** | **0.1% / 0%** | **44% / 29%** |
| | C | 5.0% / 2.5% | 0% / 0% | 19% / 13% |

**Against the criteria fixed beforehand: B wins.**
- **Criterion 1:** B's junk share stays at 0.4% or less, and at most 2.5% of its pure-noise runs pass anything.
- **Criterion 2:** C also meets criterion 1, and B finds more real edges than C at 100 ideas (39% against 35% after the sealed look) and at 1,000 (29% against 13%).
- **A fails criterion 1:** 9.7–15% junk among passes. Measuring the spread across all ideas' variants also makes it nearly blind to real edges.
- **C finds more at 10 ideas** (62% against 55%); criterion 2 was set at 100 and 1,000 only.
- **Today's rules** find about 85% of real edges, but at 1,000 ideas every pure-noise run passes something, and 15–29% of all passes are junk.

## Recommendation

**Reshaped LOND on the null test's p-value multiplied by the variant count (Fix 1: sequential draws with a cap of 10 ÷ bar), plus S2 for the sealed look, with the counting rule of §5.** It met both criteria fixed before the simulation. It's the only option with a guarantee that holds for an endless stream of dependent ideas, and it costs the least power of the three at 100 and 1,000 ideas. Compute stays small: failing ideas stop in under a second, and only an idea near the bar costs minutes to hours.

The final choice between A, B and C is made on planted, fake data only (pure-noise worlds: the share of junk among passes; planted-edge worlds: the share of real edges found), then locked before any real idea is tested.

**Where it goes:** the bars in B47 (criterion 2's companion) and B48 (the sealed confirm); the numbers (α = 0.05, the γ sequence, 0.5 for the sealed look, 10 hits, the cap rule) in the protected file `v2/config/protected/edge_check.yaml` (P-22a). B47's spec halts until P-28 is approved.
