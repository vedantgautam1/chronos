# P-28 rerun with the fake market repaired: results

*Run 30 Dec 2026, 10:24 to 11:31 Toronto time, from the approved commit `2b31f8e`. Script, seeds, sizes, settings and criteria unchanged; one run, no restarts. Plan and criteria: `private-edge-rerun-plan.md` (#259). Every figure was counted again from the run's raw files and matches. Fake data only.*

## Verdict: B lost the first run and won this one

**First run (29 Dec, `timing-rerun-results.md`): B lost.** 11.8% of its passes at 1,000 ideas were junk, against a limit of 5%. The fake market had a flaw that explained nearly all of it, found only after the result.

**This run, with the flaw repaired: B wins**, by the same criteria:

| Criterion (fixed before the run) | B | |
|---|---|---|
| **1. Junk:** at most 5% of passes in the planted world, at every stream length | 0% at 10 ideas, 0.4% at 100, 0.1% at 1,000 | meets |
| 1. Junk: at most 5% of pure-noise runs pass anything | 1.2%, 0.5%, **5.0% (2 of 40)** | **meets, exactly on the limit** |
| **2. Real edges found:** not beaten by more than 2 points, at 100 or 1,000 ideas, by an option that meets criterion 1 | 25.1% against C's 22.9% at 100; 16.2% against C's 7.2% at 1,000 | meets |
| **3. B's bar alone:** the limits of criterion 1, without the DSR's help | 1.0%, 0.8%, 0.1% in the planted world; 1.8%, 0.5%, 2.5% in noise | meets |

**This settles nothing by itself.** The plan says so: you see both runs together and decide whether B47 may go ahead. Until then B47 stays halted.

## Read this before deciding

1. **One figure sits exactly on its limit.** In pure noise at 1,000 ideas, B passed something in 2 of 40 runs: 5.0%. The rule is "more than 5% loses", so it meets it. Had a third of the 40 passed something, B would have lost. Forty runs can't measure this well: the true rate could be anywhere from about 0.6% to 17%. In the first run the same figure was 0 of 40. The flaw didn't touch that world, because nothing was planted in it, so the two runs together give 2 of 80, or 2.5%. Adding them up wasn't in the plan; it is context and not a criterion.
2. **This was a second try after a loss.** The flaw was real and its repair was proven first, on separate seeds. But it was looked for only because B lost.
3. **The repaired market is cleaner than real life.** In a real market, ideas can pick up part of each other's edges. This run tests B's guarantee against ideas with no edge at all.
4. **Fake trading costs were below our real venue's,** so "real edges found" is likely too high for every option.
5. **B finds few real edges at long streams:** 16.2% at 1,000 ideas. That is the price of the strict bar.

## Full results

Each cell shows the result after the research bar, then after the sealed look too. "Bbar" is B's bar without the DSR.

| Ideas | Rule | Pure noise: runs passing anything | Planted: junk share among passes | Planted: real edges found |
|---|---|---|---|---|
| 10 | Base (today) | 37.8% / 28.0% | 41.8% (224/536) / 36.3% (149/411) | 76.7% / 64.4% |
| | A | 7.5% / 4.2% | 41.7% (30/72) / 38.2% (21/55) | 10.3% / 8.4% |
| | **B** | 1.2% / 0.5% | 0% (0/183) / 0% (0/151) | 45.0% / 37.1% |
| | C | 2.0% / 1.2% | 2.6% (6/227) / 2.2% (4/181) | 54.3% / 43.5% |
| | Bbar | 1.8% / 0.8% | 1.0% (2/205) / 0.6% (1/161) | 49.9% / 39.3% |
| 100 | Base | 91.0% / 81.5% | 37.1% (871/2,345) / 29.9% (542/1,815) | 75.8% / 65.5% |
| | A | 6.5% / 5.0% | 21.6% (8/37) / 7.1% (2/28) | 1.5% / 1.3% |
| | **B** | 0.5% / 0.5% | 0.4% (3/688) / 0.2% (1/488) | 35.2% / 25.1% |
| | C | 1.5% / 1.0% | 0.6% (4/616) / 0.2% (1/447) | 31.5% / 22.9% |
| | Bbar | 0.5% / 0.5% | 0.8% (6/750) / 0.4% (2/515) | 38.3% / 26.4% |
| 1,000 | Base | 100% / 100% | 36.6% (1,743/4,760) / 28.4% (1,035/3,639) | 75.5% / 65.1% |
| | A | 10.0% / 7.5% | 18.2% (2/11) / 12.5% (1/8) | 0.2% / 0.2% |
| | **B** | **5.0% (2/40)** / 2.5% (1/40) | 0.1% (1/1,158) / 0% (0/648) | 28.9% / 16.2% |
| | C | 5.0% (2/40) / 2.5% (1/40) | 0% (0/469) / 0% (0/288) | 11.7% / 7.2% |
| | Bbar | 2.5% / 2.5% | 0.1% (1/1,258) / 0% (0/673) | 31.4% / 16.8% |

- **C meets criterion 1 too,** with the same 2 of 40 in noise. At 10 ideas it finds more real edges than B (43.5% against 37.1%); criterion 2 doesn't count that length.
- **A and today's rules fail criterion 1.**
- **B's junk isn't hidden in a few streams this time.** No stream held more than one junk pass, at any length. The average junk share per stream, which is what LOND's guarantee is about, is 0%, 0.7% and 0.1%.
- **Why B passed one more noise idea than "B's bar alone" at 1,000 ideas:** each rule makes its own random draws, so they can differ on a borderline idea.

## Still not tested

Real costs, calm and wild spells, other numbers of variants and trade rates, and B45's own code. The repair's proof shows that this flaw is gone, not that there is no other.

## For the founder

1. **May B47 go ahead with option B?** If yes, P-28's row in the master doc needs your acknowledgement of both runs, as B47's spec asks.
2. **Is "exactly 5.0%" good enough for you?** By the rule fixed beforehand, it is. The plan allows no further rerun, so this can't be settled with more runs unless you decide so.
