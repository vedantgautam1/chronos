# P-28 rerun with timing edges: results

*Run 29 Dec 2026, 19:59 to 21:19 Toronto time, from the approved commit `dda54b1`. Script, seeds, sizes, settings and criteria unchanged; one run, no restarts. Plan and criteria: `timing-rerun-plan.md`. Fake data only.*

## Verdict: B loses

| Criterion (fixed before the run) | B | |
|---|---|---|
| **1. Junk:** at most 5% of passes in the planted world, at every stream length | 1.0% at 10 ideas, 0% at 100, **11.8% at 1,000** | **LOSES** |
| 1. Junk: at most 5% of pure-noise runs pass anything | 0.8%, 0%, 0% | meets |
| **2. Real edges found:** not beaten by more than 2 points, at 100 or 1,000 ideas, by an option that meets criterion 1 | 25.4% against C's 22.7% at 100; 13.5% against C's 7.2% at 1,000 | **WINS** |
| **3. B's bar alone:** the limits of criterion 1, without the DSR's help | 2.1%, 0%, **11.8%** in the planted world; 0.8%, 0%, 2.5% in noise | **LOSES** |

Losing any one criterion means B loses. No replacement is proposed: the choice is the founder's, and any change can only be stricter (V2-D60, V2-D64). B47 stays halted.

**Read §4 with this.** The planted world had a flaw, found after the result, that explains nearly all of B's junk at 1,000 ideas. It doesn't change the verdict.

## 1. Full results

Each cell shows the result after the research bar, then after the sealed look too. "Bbar" is B's bar without the DSR.

| Ideas | Rule | Pure noise: runs passing anything | Planted: junk share among passes | Planted: real edges found |
|---|---|---|---|---|
| 10 | Base (today) | 34.5% / 26.2% | 37.8% (188/497) / 30.9% (117/379) | 75.0% / 63.6% |
| | A | 4.8% / 3.0% | 30.0% (18/60) / 25.5% (12/47) | 10.2% / 8.5% |
| | **B** | 0.8% / 0.2% | 1.0% (2/204) / 0% (0/167) | 49.0% / 40.5% |
| | C | 1.0% / 0.5% | 2.8% (7/249) / 1.5% (3/201) | 58.7% / 48.1% |
| | Bbar | 0.8% / 0.2% | 2.1% (5/234) / 1.1% (2/182) | 55.6% / 43.7% |
| 100 | Base | 93.5% / 86.0% | 36.6% (876/2,395) / 29.4% (546/1,860) | 77.4% / 67.0% |
| | A | 4.0% / 2.5% | 22.5% (9/40) / 19.4% (6/31) | 1.6% / 1.3% |
| | **B** | 0% / 0% | 0% (0/674) / 0% (0/498) | 34.4% / 25.4% |
| | C | 1.0% / 0.5% | 0.7% (4/602) / 0.4% (2/448) | 30.5% / 22.7% |
| | Bbar | 0% / 0% | 0% (0/741) / 0% (0/523) | 37.8% / 26.7% |
| 1,000 | Base | 100% / 100% | 47.9% (2,746/5,729) / 41.6% (1,756/4,218) | 73.8% / 60.9% |
| | A | 7.5% / 7.5% | 27.3% (3/11) / 20.0% (2/10) | 0.2% / 0.2% |
| | **B** | 0% / 0% | **11.8% (120/1,021)** / 7.2% (42/586) | 22.3% / 13.5% |
| | C | 2.5% / 2.5% | 4.9% (22/452) / 4.9% (15/308) | 10.6% / 7.2% |
| | Bbar | 2.5% / 2.5% | 11.8% (125/1,062) / 6.8% (41/605) | 23.2% / 14.0% |

**The other options on criterion 1:** A fails it (22.5–30% junk). C meets it, but at 1,000 ideas only just (4.9% against 5%), and in the same flawed world. At 10 ideas C finds more real edges than B (48.1% against 40.5%); criterion 2 doesn't count that length.

## 2. Costs: "real edges found" is likely optimistic

**The fake trading costs were set below our real venue's** (about 0.10 of yearly Sharpe; plan §2). At real costs, fewer real edges would clear the DSR and the sealed look, so every option's "real edges found" is likely too high for real trading. The same goes for the simple fake prices, which have no calm or wild spells.

## 3. Against the first simulation

With a real timing null and planted timing edges, B finds fewer real edges after the sealed look than first reported: 40.5% against 55% at 10 ideas, 25.4% against 39% at 100, and 13.5% against 29% at 1,000. The worlds differ in several ways (plan §5), so the drop isn't due to the null alone.

## 4. Why B's junk was high at 1,000 ideas (looked into after the result)

**This was done after seeing the result, so it explains the verdict and can't overturn it.** Script: `p28_timing_diagnosis.py`, on the run's own seeds.

**The plan said junk ideas can't inherit a real edge. That was wrong.** Edges were planted only on an idea's own trades, but ideas share half their trades from one schedule, and an idea's own trades never overlap its shared ones. With about 100 planted ideas on one path, the returns in the shared hours drift systematically up or down. Junk ideas trading those hours then have a real advantage over random entries, yet are still counted as junk.

| Ideas in the stream | Planted edge picked up by "junk" ideas (typical size, in null standard deviations) | "Junk" ideas that gained more than 1 |
|---|---|---|
| 10 | 0.08 | 0% |
| 100 | 0.26 | 0.2% |
| 1,000 | **1.03** (largest 4.9) | **12.7%** |

For scale, a planted edge with a yearly Sharpe of 1.0 is worth about 2.9.

**It lines up with where the junk passed.** The four least and four most affected of the 40 streams were picked by that measure, then replayed:

| Streams | Inherited edge | B's junk passes |
|---|---|---|
| Four least affected | 0.39 to 0.46 | 0 of 88 |
| Third and fourth most affected | 1.50, 1.52 | 0 of 46 |
| **Two most affected** | 2.50, 2.57 | **115 of 177** |
| The other 32 | between these | 5 of 710 |

So two streams hold 115 of B's 120 junk passes. In the other 38 together, 5 of 844 passes (0.6%) were junk.

**What this does and doesn't show:**
- The 11.8% is mostly ideas with a real, accidental timing advantage, so it isn't good evidence that B's guarantee fails.
- It isn't evidence that B passes either. This run can't show how B does at 1,000 ideas in a clean world.
- The flaw touches every option at 1,000 ideas, C and today's rules included, and shifts the "real edges found" figures there by an unknown amount. At 10 and 100 ideas it is small.

## For the founder

B lost under rules fixed beforehand, in a world that turned out to be flawed at 1,000 ideas. What happens next, including whether to repair the world and run again, is your decision.
