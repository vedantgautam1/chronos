# A pass mark that gets stricter with the number of ideas tested (P-28, for O-28)

*Written 27 Dec 2026 for the founder's G2 answer to O-28. A proposal, not a decision: the founder approves one option before build B47 is built. Every option only makes passing harder: each new bar is applied **on top of** the existing ones, never instead of them.*

## The problem

The founder chose no limit on the number of ideas (V2-D60). The edge check's criterion 2 (DSR at honest N) counts the trials **inside one hypothesis**, and the search-fragmentation warning (V2-D31) only adds siblings from the last 90 days, and only as a warning. So the bar for the 500th idea is the same as for the 1st. Test enough unrelated junk and some of it passes by luck. S12's noise test showed the size of the effect: 12 candidates counted together gave 1% false finds; one per family, 28%.

The sealed look (criterion 6) has no significance bar at all: at least 200 trades, net positive after 2× costs (V2-D38). That is a fair filter for one candidate, but if hundreds of lineages each get their one look, some junk will come out positive by chance.

## Three options

The numbers below are the bar each option sets, computed 27 Dec [Certain — run]. "sd" means standard deviations of the trial Sharpe ratios (what DSR measures against). "p" is the probability of a result at least this good from an idea with no edge.

| | **A. One global count (DSR at all-ideas N)** | **B. Online false-discovery control (LOND)** | **C. Alpha spending (family-wise)** |
|---|---|---|---|
| How it works | Besides today's DSR inside the hypothesis, compute DSR again with N = **every trial of every idea ever tested** (and the variance of all their Sharpe ratios). Both must reach 0.95. | Each idea, in the order it is tested, gets its own p-value bar α_i from a fixed budget of 5%. Each discovery earns some budget back. Guarantees that, on average, at most 5% of everything ever passed is junk, however many ideas follow. | Like B, but no budget comes back: guarantees that the chance of passing even one junk idea, ever, stays under 5%. |
| 1st idea | sd bar 0 (as today) | p ≤ 0.0056 | p ≤ 0.030 |
| 10th | 1.57 sd | p ≤ 0.00041 (0.0016 after 3 passes) | p ≤ 0.0003 |
| 100th | 2.53 sd | p ≤ 0.00004 | p ≤ 0.000003 |
| 1000th | 3.26 sd | p ≤ 0.000004 | p ≤ 0.00000003 |
| Gets stricter | slowly (like the square root of the logarithm of N) | quickly at first, then steadily; eases after discoveries | very quickly; no way back |
| Guarantee | none formal; the same logic as DSR, and S12's "combined N back to 1%" | formal: false discoveries ≤ 5% on average, for an endless stream (valid when the ideas' p-values are independent; dependent ideas need a stricter variant) | formal and strongest |
| What it needs | a global trial counter and all trials' Sharpe ratios: Mnemosyne already stores every counted trial (V2-D33) | one p-value per idea (the null benchmark's, B45, or 1 − DSR), and the order ideas were tested in, from Mnemosyne | the same as B |
| Cost to build | smallest: B47 already computes DSR; one more call | small: about 30 lines and a stored "budget" history | small |
| Risk | may be too gentle for a truly endless search | very strict for the first ideas: a real edge needs a strong p-value | after a few dozen ideas nothing can pass |

## The sealed look

Today: at least 200 sealed trades and net positive after 2× costs; no significance bar. The proposal adds one bar that rises with the number of sealed looks taken so far (k, across all lineages): the sealed block's net return after 2× costs, as a t-statistic over its trades, must reach the expected best of k pure-noise looks. That is the same formula as option A, applied to looks instead of trials:

| Sealed looks so far (k) | Bar (t-statistic of sealed net after 2× costs) |
|---|---|
| 1 | 0 (as today: just positive) |
| 10 | 1.57 |
| 100 | 2.53 |
| 1000 | 3.26 |

With 200 trades, a t-statistic of 1.57 means an average net profit per trade of about 0.11 of its standard deviation: reachable by a real edge, rare by luck after many looks. Under option B, the sealed look would instead get its own LOND sequence (its own 5% budget).

## Recommendation

**Option B (LOND), on the null benchmark's p-value, plus the rising sealed-look bar.** It's the only option with a guarantee that holds for an endless stream of ideas, which is exactly what V2-D60 allows, and it eases off when ideas really do pass. Its cost is that the first ideas need a strong result (p ≤ 0.0056 for the first), which suits a strategy that has to beat doubled costs anyway. Option A is the fallback if B proves too strict in the acceptance test's planted-edge cases (step 5): it's the gentlest, and needs the least new code. Option C is too strict to use.

How it fits: the new bars sit in B47 (criterion 2) and B48 (sealed-look confirm), their numbers in the protected file `v2/config/protected/edge_check.yaml` (P-22a), and the acceptance test gets a known-answer case: 200 pure-noise ideas through the full check pass at most about 5% junk among those passed (B), and a planted edge still passes.
