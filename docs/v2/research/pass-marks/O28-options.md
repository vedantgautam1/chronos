# A pass mark that gets stricter with the number of ideas tested (P-28, for O-28)

*Written 27 Dec 2026; revised the same day after the founder's review (LOND's bar falls below what 1,000 null draws can show; dependence between ideas; plain Sharpe terms). A proposal, not a decision. Every option only adds a bar: the existing criteria all stay.*

**How the choice is made (founder, 27 Dec; V2-D60):** the option is chosen on planted, fake data only (the acceptance test's planted-edge and pure-noise worlds), and locked before any real idea is tested. No switching to an easier option afterwards.

## The problem

V2-D60 allows any number of ideas. Criterion 2 (DSR at honest N) counts trials only inside one hypothesis, and the fragmentation check (V2-D31) only warns. So the 500th idea faces the same bar as the 1st, and an endless search passes junk by luck. The sealed look (criterion 6) has no significance bar: 200 trades and net positive after 2× costs.

## Assumptions behind every number below

- **Research history: 8.25 years** of pre-seal hourly data (2018-01-01 to the seal), as in B48's planted-edge world [Certain — read, B48 spec].
- **20 variants per idea** (the screen's grid), all counted in that idea's DSR [Guessing: a typical grid].
- Sharpe is yearly, after 1× costs. Its standard error over T years is √((1 + SR²/2)/T), the usual large-sample formula for an i.i.d. Sharpe ratio [Likely: fat tails and serial dependence make it wider]. So the pass chances are best cases.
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
| **1st** | A, B, C (today's bar decides) | 1.23 | 29% | 70% |
| **10th** | A. Global DSR count | 1.54 | 10% | 47% |
| | B. Reshaped LOND | 1.27 | 27% | 68% |
| | C. Alpha spending | 1.23 | 29% | 70% |
| **100th** | A | 1.77 | 3% | 30% |
| | B | 1.50 | 12% | 50% |
| | C | 1.57 | 9% | 44% |
| **1,000th** | A | 1.97 | 1% | 17% |
| | B | 1.70 | 5% | 35% |
| | C | 1.89 | 2% | 22% |

A strategy with a real yearly Sharpe of 1.0 is already more likely to fail than pass on 8.25 years, even under today's bar. That's the price of honest counting on a short history, not something an option can fix.

## 4. The sealed look

Today it has no significance bar. Two ways to make it rise with the number of sealed looks taken so far (k, all lineages); each adds a bar and removes none. Sealed block assumed one year long (it began on 1 Apr 2026).

| Sealed looks so far | **S1. Best of k noise looks** (first proposal): t ≥ | Pass chance, Sharpe 1.0 / 1.5 | **S2. Reshaped budget 0.5/H_k**: p ≤ (t ≥) | Pass chance, Sharpe 1.0 / 1.5 |
|---|---|---|---|---|
| 1 | 0 (as today) | 79% / 85% | 0.50 (0) | 79% / 85% |
| 10 | 1.57 | 32% / 48% | 0.17 (0.95) | 52% / 65% |
| 100 | 2.53 | 11% / 24% | 0.096 (1.30) | 40% / 55% |

On a block this short, S1 throws away most good strategies by the 10th look. S2 still tightens, holds under any dependence (the same reshaping as §2), and cuts a junk candidate's chance of passing from about 50% to 17% by the 10th look. Only candidates that already passed the research bar get a sealed look, so k grows slowly.

## Recommendation

**Reshaped LOND on the null test's p-value (Fix 1: sequential draws with a cap of 10 ÷ bar), plus S2 for the sealed look.** It's the only option with a guarantee that holds for an endless stream of dependent ideas, and it costs the least power of the three at 100 and 1,000 ideas. Compute stays small: failing ideas stop in under a second, and only an idea near the bar costs minutes to hours.

The final choice between A, B and C is made on planted, fake data only (pure-noise worlds: the share of junk among passes; planted-edge worlds: the share of real edges found), then locked before any real idea is tested.

**Where it goes:** the bars in B47 (criterion 2's companion) and B48 (the sealed confirm); the numbers (α = 0.05, the γ sequence, 0.5 for the sealed look, 10 hits, the cap rule) in the protected file `v2/config/protected/edge_check.yaml` (P-22a). B47's spec halts until P-28 is approved.
