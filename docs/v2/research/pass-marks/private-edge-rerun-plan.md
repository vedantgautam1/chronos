# P-28: one possible rerun with the fake market repaired

*Written 30 Dec 2026. **Nothing is decided.** The scored comparison has not been run, and no option's pass rates have been computed in the repaired market. The script refuses to run it without an explicit approval flag. Fake data only.*

## In short

- **Option B lost the last run** (`timing-rerun-results.md`): 11.8% of its passes at 1,000 ideas were junk, against a limit of 5%. **That verdict stands unless the founder decides otherwise.**
- Most of that junk traced to a flaw in the fake market: "junk" ideas picked up other ideas' planted edges.
- The flaw is repaired here, and the repair is proven on separate seeds.
- If the founder approves a rerun, it is **one run**, with the same options, criteria and limits. **If B loses again, it's out.**

## 1. The repair

**Before:** every planted edge was added to the one price path all ideas share.

**Now:** each planted edge is added only to that idea's own private copy of the path. A junk idea is tested on the shared path, which has no edge in it. A planted idea sees its own edge and nobody else's.

**What is still shared:** the market's noise, its trend, and the schedule ideas take half their trades from. So ideas are still linked, as they are on one BTC history.

**Nothing else changes.** Script: `p28_private_sim.py`. It imports the last run's code for the null, the shortcut, the statistics, the costs and the planting. Its `same` mode checks that the rules, from the bars to the sealed look, are the last run's line for line, and prints every line that differs before them. The last run's proof of the null and check of the shortcut still apply: that code is unchanged.

## 2. Proof of the repair

**The measure** is the one from `p28_timing_diagnosis.py`: how much planted edge an idea picks up from other ideas, over random entries, in null standard deviations. A planted Sharpe of 1.0 is worth about 2.9. It is taken from the path each idea is really tested on, less the noise drawn a second time from the seed, so a leak into the shared path would show.

Limits were committed in the script (`9563efa`) before the first run. Seeds `[29100, ideas, k]`, 40 streams per size. No option was judged.

| Ideas | Junk ideas | Planted ideas | Largest edge picked up from another idea (limit 0.000001) | Planted edge, largest error (limit 0.000001) | Same measure, last run's market: typical / largest |
|---|---|---|---|---|---|
| 10 | 364 | 36 | 0.000000000000001 | under 0.0000000000001 | 0.07 / 0.39 |
| 100 | 3,579 | 421 | 0.000000000000002 | under 0.0000000000001 | 0.30 / 1.33 |
| 1,000 | 36,106 | 3,894 | 0.000000000000002 | under 0.0000000000001 | **1.02 / 5.16** |

- **Inherited edge is zero,** to rounding, for every idea, all 20 variants, in both the research and the sealed years.
- **Each planted idea still has exactly the edge it was given.**
- **The measure works:** on the same ideas it still sees the old flaw (it had to be at least 0.5 at 1,000 ideas).

**What this doesn't prove:** that the fake market has no other flaw. It shows this one is gone.

## 3. The run, if approved

| Ideas per stream | Streams, noise world | Streams, planted world |
|---|---|---|
| 10 | 400 | 400 |
| 100 | 200 | 200 |
| 1,000 | 40 | 40 |

- **Same sizes as the last run. New seeds:** stream `k` uses `[29000, world, ideas, k]` (world 0 noise, 1 planted).
- **One run only.** The script won't overwrite a finished part. A part that crashes restarts with the same seeds. No seed, size, setting or criterion changes after a result is seen.
- **Time:** the last run took 80 minutes; expect about the same.

## 4. Criteria: the last run's, unchanged

B **loses** if any of these holds; otherwise B **wins**.

1. **Junk:** in the planted world, more than 5% of B's passes after the research bar are junk, at any stream length; or, in pure noise, more than 5% of B's runs pass anything after the research bar.
2. **Real edges found:** at 100 or 1,000 ideas, B finds fewer real edges after the sealed look than another option that meets criterion 1, by more than 2 percentage points.
3. **Junk, B's bar alone:** Bbar breaks either limit in criterion 1.

The options are as in `timing-rerun-plan.md` §2. Figures are compared as computed, without rounding.

**If B loses:** B is out. There is no further rerun, and no replacement is proposed: the choice is the founder's, and it can only be stricter (V2-D60, V2-D64).

**If B wins:** nothing is settled by itself. Both runs are reported together, the loss first, and the founder decides whether B47 may go ahead.

## 5. Read this before approving

- **This would be a second try after a loss.** The flaw is real and was found with evidence, but it was only looked for because B lost. That's why the seeds, criteria and "one run" are fixed here first.
- **The repaired market is cleaner than real life.** In a real market an idea can pick up part of another idea's edge by overlapping with it. The rerun tests B's guarantee against ideas with no edge at all, which is what the guarantee is about.
- **Still not tested:** real costs (the fake ones are lower, so "real edges found" is likely optimistic), calm and wild spells, other grid sizes and trade rates, and B45's own code.

## To run, only once approved

```
caffeinate -dis uv run --isolated --no-project --python 3.14 --with numba==0.68.1 --with numpy==2.5.5 \
    --with scipy==1.18.1 python docs/v2/research/pass-marks/p28_private_sim.py run --founder-approved OUTDIR
```
