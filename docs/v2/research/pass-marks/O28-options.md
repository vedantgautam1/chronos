# A pass mark that gets stricter with the number of ideas tested (P-28, for O-28)

> **Approved 27 Dec (founder): option B, with the S2 sealed bar and the counting rule; p multiplied by the idea's actual number of variants, not a fixed 20. Locked as V2-D64.** The figures below use 20 variants as an example.
>
> **Corrected after Codex's review of #229, 27 Dec, on the founder's instruction:** (1) the null's draw cap is 10 × variants ÷ bar, not 10 ÷ bar, and the compute table in §1 is redone; (2) S2 is a tightening rule of thumb with no error guarantee (§4); (3) the simulation's "real edges found" figures are unproven, because it used a zero-mean test instead of B45's random-entry timing null (§6); it is rerun with a real timing null before B47 is built, and B47 halts until the founder has seen that result (§7).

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

**Fix 1: enough draws for the current bar, stopping early when an idea is clearly failing (recommended).** Draw in batches and stop as soon as 10 draws beat the candidate. The p-value stays B45's `(1 + G + E/2)/(1 + B)` over the draws made, which at a stop is never below the standard sequential Monte Carlo p-value of Besag and Clifford (1991), 10 / (draws so far) [Likely: standard, not re-read today]. A junk idea (p near 0.5) stops after about 20 draws.

**The cap is 10 × variants ÷ bar** (corrected 27 Dec; the first version said 10 ÷ bar, which Codex showed can never pass): the idea passes only if `variants × p ≤ bar`, so the raw p-value must reach `bar ÷ variants`, and B45's p-value can't go below `1/(1 + draws)`. Written out: `cap = max(1,000, ceil(10 × N / bar))`, with N the idea's actual number of variants. A run that stops on its 10th hit always fails its bar; a run that reaches the cap can pass. An idea with a real edge runs to the cap, so **every passing idea pays the full cap.** B45's "at least 1,000 draws" is then a floor for ideas that run to the end, and stopping a clearly failing idea early would need a one-line change to the B45/B47 specs, made with the P-28 approval.

Compute, at 5.4 ms per draw (measured 27 Dec on a prototype: 8.25 years of minute bars, 6,000 trades, summed in Decimal as B45 does) [Certain — run, on the prototype, not B45's code, which isn't built]:

| Idea (no earlier passes) | Reshaped LOND bar on `variants × p` | Cap at 20 variants: 10 × 20 ÷ bar | Time at the cap, 1 core | On the VPS's 6 cores | A clearly failing idea |
|---|---|---|---|---|---|
| 1st | 0.0055 | 36,574 | 3.3 min | 33 s | about 20 draws, under 1 s |
| 10th | 0.00014 | 1.47 million | 2.2 h | 22 min | under 1 s |
| 100th | 0.0000082 | 24.4 million | 37 h | 6.1 h | under 1 s |
| 1,000th | 0.00000053 | 380 million | 571 h (24 days) | 95 h (4 days) | under 1 s |

The cap grows in proportion to the variants: 200 variants cost ten times these. Earlier passes raise the bar and shrink the cap in proportion (three passes, a third of the draws).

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

On a block this short, S1 throws away most good strategies by the 10th look. S2 still tightens, and cuts a single junk candidate's chance of passing from about 50% to 17% by the 10th look.

**S2 is a tightening rule of thumb with no error guarantee** (corrected 27 Dec after Codex's review; the first version claimed it held under any dependence, which is wrong). Dividing a cutoff by H_k is not LOND: it has no spending sequence and no count of passes, and it controls neither the chance of any false pass nor the false-discovery rate across looks. With independent junk candidates, two looks give a 2/3 chance that at least one passes, and ten looks about 95%. The guarantee in this design comes from the research bar (§2); the sealed look adds a bar that rises with the number of looks, and nothing more is claimed for it. The founder kept the rule as it is (27 Dec). Only candidates that already passed the research bar get a sealed look, so k grows slowly.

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

> **What the simulation did not test (corrected 27 Dec after Codex's review of #229).** For the null test it used a one-sided test of zero mean return on each variant, not B45's random-entry timing null, and its planted edges were a plain extra return on every day, not a timing advantage. Those test different things: B45's known answer (d2) shows a trend with no timing passing the mean test in at least 95% of worlds and the timing null in at most 10%. So the **"real edges found" figures below are unproven** for the rule as it will run. The junk figures are about pure noise, where both tests should agree, but they too used the stand-in. **B stays approved (V2-D64).** Before B47 is built the simulation is rerun with planted *timing* edges and a real random-entry null (§7), with its win/lose criteria written first, and B47 halts until the founder has seen the result.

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

**Reshaped LOND on the null test's p-value multiplied by the variant count (Fix 1: sequential draws with a cap of 10 × variants ÷ bar), plus S2 for the sealed look, with the counting rule of §5.** It met both criteria fixed before the simulation, though that simulation's power figures are unproven for the timing null (§6). It's the only option whose research bar has a guarantee that holds for an endless stream of dependent ideas (S2 adds none). Failing ideas stop in under a second; a passing idea pays the full cap, minutes for the first ideas and days by the 1,000th (§1).

The final choice between A, B and C is made on planted, fake data only (pure-noise worlds: the share of junk among passes; planted-edge worlds: the share of real edges found), then locked before any real idea is tested.

**Where it goes:** the bars in B47 (criterion 2's companion) and B48 (the sealed confirm); the numbers (α = 0.05, the γ sequence, 0.5 for the sealed look, 10 hits, the cap rule) in the protected file `v2/config/protected/edge_check.yaml` (P-22a). B47's spec halts until P-28 is approved, and (27 Dec) until the founder has seen the rerun in §7.

## 7. The rerun before B47 (the founder, 27 Dec)

- **What:** the same comparison, on fake data only, with **planted timing edges** (returns that are higher only in the periods an idea's rule picks, like B45's test (c)) and a **real random-entry null** built as B45 specifies (matched trade count, holding times, sides and costs; draws stopping early as Fix 1, to the corrected cap). Pure-noise streams as before.
- **Order:** the win/lose criteria are written and pushed first, then the run.
- **When:** before B47 is built. B47 halts until the founder has seen the result.
- **If B fails its criteria:** the choice goes back to the founder, and any change can only make passing harder (V2-D60).
