# P-28 rerun with timing edges: plan and win/lose criteria, written before running

*Written 29 Dec 2026, before the comparison was run (V2-D64; `O28-options.md` §7). Fake data only, no prices read. Script: `p28_timing_sim.py`. **Waiting for the coordinator's check; nothing below has been run except the null's proof, the shortcut's check and timings.** The timing runs threw their results away unseen, so no option's figures are known.*

## In short

- The null works: a trend with no timing passes about 1 time in 20, a real timing edge passes 90–100% of the time.
- The full comparison takes **about 1 hour 35 minutes** on this Mac (allow 2 hours).
- B is judged by the old criteria plus one stricter one. If B loses, no replacement is proposed: that is the founder's decision.

## 1. The null, proven first

Thresholds were committed in the script (`dbe18a0`) before the first run. All passed, first time.

| Known answer | Needed | Result |
|---|---|---|
| Random entries (B45 b, 1,000 worlds): mean p | 0.466 to 0.539 | 0.4936 |
| Random entries: distance from uniform (KS) | below 0.067 | 0.023 |
| Random entries: share with p ≤ 0.05 | 0.022 to 0.078 | 0.058 |
| Timing edge (B45 c, 200 worlds): share passing | at least 95% | 100% |
| **Trend, no timing** (B45 d2, 300 worlds): share passing | at most 10% | **3.0%** |
| The same worlds under the old mean-return test | at least 95% fooled | 100% |
| **Trend, no timing, at this simulation's size** (400 worlds) | at most 10% | **4.5%** |
| The same worlds under the old mean-return test | at least 95% fooled | 99.3% |
| **Timing edge, yearly Sharpe 1.5, at this size** (400 worlds) | at least 95% | **99.8%** |
| Timing edge, yearly Sharpe 1.0, at this size (400 worlds) | at least 80% | 89.5% |

"Passing" here is p ≤ 0.05 for one rule, with no best-of-20 and no tightening bar. B45 (d1), always in the market, isn't run: it needs B45's dense placement, and every rule here is in the market 22% of the time, so only the sparse method is used.

## 2. What is simulated

Streams of **10, 100 and 1,000 ideas**, 20 variants each, tested in order on **one shared price path per stream**, as our ideas share one BTC history.

- **Bars:** hourly; 3,011 days of research (8.25 years) and a sealed year. Returns are Student-t, 4 degrees of freedom, plus a market trend worth a yearly Sharpe of 1.0 to anyone always long.
- **Trades:** 300 a year per variant (2,475 in research, 300 sealed), held 2, 4, 8 or 12 hours, never overlapping. Half the ideas trade one side only, so some ride the trend with no timing; the other half mix long and short.
- **Junk ideas** pick their moments with no knowledge of the path.
- **Planted ideas** (10% in the planted world): returns are higher only in the hours the idea's own trades cover, in the trade's direction. The bump's average over all hours is taken off again, so it adds no trend. Size: a yearly Sharpe of 1.0 or 1.5 (half each) **over random entries**.
- **Linked ideas:** each idea takes half its trades from a schedule shared by the stream, as it is or mirrored, so ideas correlate at about ±0.25 (measured −0.25 for mirrored mixed ideas, −0.38 for one-sided ones). Edges are planted only on an idea's other half, so junk ideas can't inherit a real edge and be miscounted.
- **Variants:** the base rule plus 19 that keep 84% of its trades and move the rest at random (correlation 0.70). The variant with the best net Sharpe is the candidate.
- **Costs:** a flat cost per trade, the same for candidate and null, doubled in the sealed look (B47). It is small, about 0.10 of yearly Sharpe, and below our real venue's cost. That is deliberate: it cancels out in the null, and a real-size cost would let the DSR and sealed bars settle most ideas and hide the difference between A, B and C.

**The null** is B45's sparse method: matched trade count, holding times resampled with replacement, the candidate's sides in random order, the same costs, longest trade first, no overlap, B07's p-value. It stops at 10 hits; otherwise it runs to `max(1,000, ceil(10 × 20 ÷ bar))`.

**The options.** Every option keeps today's rules and adds its bar:

| Rule | Passes the research bar if |
|---|---|
| Base (today) | DSR ≥ 0.95 at N = 20, and null p ≤ 0.05 at 1,000 draws |
| A | Base, and DSR ≥ 0.95 at N = all trials so far |
| **B** | Base, and 20 × p ≤ reshaped LOND's bar |
| C | Base, and 20 × p ≤ 0.05 × 6 ÷ (π²t²) |
| Bbar | B's bar alone, without the DSR (used only in criterion 1) |

**Sealed look:** p ≤ 0.5/H_k on the sealed year's net returns at 2× costs. Base needs only a positive result.

## 3. Run sizes and seeds

| Ideas per stream | Streams, noise world | Streams, planted world |
|---|---|---|
| 10 | 400 | 400 |
| 100 | 200 | 200 |
| 1,000 | 40 | 40 |

The same sizes as the first simulation. Stream `k` uses the seed `[28000, world, ideas, k]` (world 0 noise, 1 planted), so the figures don't depend on how the work is split. One run. A crash is restarted with the same seeds; no seed, size or setting changes after a result is seen.

## 4. The shortcut, and its check

**Why one is needed:** the null's cap is 380 million draws for the 1,000th idea, about 9 core-hours for that single idea.

**What it does:**
1. Every idea gets real draws, up to 1,000. An idea with 10 hits has failed B and C, exactly as in the full method. (Draws go on to 50 hits, to settle today's p ≤ 0.05; that can't change a decision.)
2. If fewer than 10 hit, the chance `q` that one more draw is a hit is worked out by weighted sampling: 1,000 draws that favour good entries, each carrying the exact correction for that.
3. The hits in the remaining draws, up to the cap, are then one binomial draw with chance `q`. Draws are independent, so given `q` this is exact. **The only approximation is the error in `q`.**

**The check** (limits committed in `dbe18a0` before it ran; passed first time):

| Check | Limit | Result |
|---|---|---|
| 22 worlds, 16.8 million full draws, chances from 1 in 700 to 1 in 180,000: shortcut ÷ full method, pooled | 0.90 to 1.10 | **1.012** |
| Largest gap in any one world | 4 standard errors | 1.7 |
| 6 worlds beyond the reach of full draws (down to 3 in 10 billion): two different weightings against each other | 4 standard errors | 1.3 |

**Not checked by full draws:** chances below about 1 in 200,000, where the bars for later ideas sit. There the evidence is the agreement of the two weightings, and that the method is unbiased by construction.

## 5. Criteria, fixed now

B **loses** if any of these holds; otherwise B **wins**.

1. **Junk (as before):** in the planted world, more than 5% of B's passes after the research bar are junk, at any stream length; or, in pure noise, more than 5% of B's runs pass anything after the research bar.
2. **Real edges found (as before):** at 100 or 1,000 ideas, B finds fewer real edges after the sealed look than another option that meets criterion 1, by more than 2 percentage points.
3. **Junk, B's bar alone (new, stricter):** Bbar breaks either limit in criterion 1. The guarantee is claimed for B's bar itself, so the DSR must not be what holds the junk down.

Figures are compared as computed, without rounding. Today's rules (Base) are shown for reference and can't beat B under criterion 2 unless they meet criterion 1.

**Also stricter than the first simulation:** the planted Sharpe is before costs, not after; only the base variant has the full edge, not all 20; A must also pass the null test; some junk rides a trend; the sealed look is at 2× costs.

**If B loses:** the result is reported as it is, with no replacement proposed. The choice is the founder's, and any change can only be stricter (V2-D60, V2-D64).

## 6. How long it takes

Measured on this Mac with other work running, 8 processes: 33 ms per idea in the noise world and 55 ms in the planted world, for 64,000 ideas in each. That is about 35 + 60 minutes, **1 hour 35 minutes** in all. Each of the six cells can run on its own, so an interruption loses only one cell. The six run one after another: running them together would only overload the Mac.

## 7. What this doesn't test

- **Real price behaviour:** quiet and wild spells, daily patterns, gaps, restricted trading hours. Returns here are independent from hour to hour.
- **Our real costs** (see §2), funding, and varying position sizes.
- **Other trade frequencies or grid sizes:** every idea has 20 variants and 300 trades a year.
- **Criteria 1, 3 and 5 of the edge check,** and chains of linked ideas sharing one sealed look (V2-D63).
- **B45's own code,** which isn't built. This is a separate implementation of its spec.

## To run, once approved

```
uv run --isolated --no-project --python 3.14 --with numba==0.68.1 --with numpy==2.5.5 \
    --with scipy==1.18.1 python docs/v2/research/pass-marks/p28_timing_sim.py run
```
