# P-28 simulation output (27 Dec 2026)

Produced by `p28_sim.py` with the plan and criteria in `simulation-plan.md`. Copied as printed. "base" is today's rules.

> **What the simulation did not test (corrected 27 Dec after Codex's review of #229).** For the null test it used a one-sided test of zero mean return on each variant, not B45's random-entry timing null, and its planted edges were a plain extra return on every day, not a timing advantage. Those test different things: B45's known answer (d2) shows a trend with no timing passing the mean test in at least 95% of worlds and the timing null in at most 10%. So the **"real edges found" figures below are unproven** for the rule as it will run. The junk figures are about pure noise, where both tests should agree, but they too used the stand-in. **B stays approved (V2-D64).** Before B47 is built the simulation is rerun with planted *timing* edges and a real random-entry null (`O28-options.md` §7), with its win/lose criteria written first, and B47 halts until the founder has seen the result.


| World | Ideas | Rule | Junk share among passes (research / +sealed) | Real edges found (research / +sealed) | Runs with any pass (noise) |
|---|---|---|---|---|---|
| noise | 10 | base | 100.0% / 100.0% | n/a | 25.0% / 16.2% |
| noise | 10 | A | 100.0% / 100.0% | n/a | 3.2% / 1.5% |
| noise | 10 | B | 100.0% / no passes | n/a | 0.2% / 0.0% |
| noise | 10 | C | 100.0% / 100.0% | n/a | 2.0% / 1.0% |
| noise | 100 | base | 100.0% / 100.0% | n/a | 88.5% / 68.5% |
| noise | 100 | A | 100.0% / 100.0% | n/a | 5.5% / 1.5% |
| noise | 100 | B | 100.0% / 100.0% | n/a | 1.0% / 0.5% |
| noise | 100 | C | 100.0% / 100.0% | n/a | 2.0% / 1.0% |
| noise | 1000 | base | 100.0% / 100.0% | n/a | 100.0% / 100.0% |
| noise | 1000 | A | 100.0% / 100.0% | n/a | 5.0% / 2.5% |
| noise | 1000 | B | 100.0% / 100.0% | n/a | 2.5% / 2.5% |
| noise | 1000 | C | 100.0% / 100.0% | n/a | 5.0% / 2.5% |
| planted | 10 | base | 23.2% / 16.2% | 95.2% / 85.8% |  |
| planted | 10 | A | 15.1% / 10.9% | 12.1% / 11.0% |  |
| planted | 10 | B | 0.4% / 0.5% | 62.5% / 55.2% |  |
| planted | 10 | C | 1.9% / 0.4% | 70.5% / 61.9% |  |
| planted | 100 | base | 24.7% / 15.2% | 95.2% / 85.8% |  |
| planted | 100 | A | 9.7% / 1.7% | 3.3% / 2.9% |  |
| planted | 100 | B | 0.3% / 0.0% | 48.2% / 39.0% |  |
| planted | 100 | C | 0.6% / 0.0% | 42.2% / 34.8% |  |
| planted | 1000 | base | 28.7% / 18.3% | 94.1% / 84.3% |  |
| planted | 1000 | A | 11.5% / 0.0% | 0.6% / 0.5% |  |
| planted | 1000 | B | 0.1% / 0.0% | 44.0% / 28.6% |  |
| planted | 1000 | C | 0.0% / 0.0% | 18.7% / 13.4% |  |
