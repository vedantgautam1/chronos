## Deliver
1. `research/cost_feasibility.py`: for each calendar year from 2020 to the last full pre-seal year, and each horizon in {5 min, 15 min, 30 min, 1 h, 2 h, 4 h, 8 h, 24 h}: the median and mean absolute log move over non-overlapping windows; the round-trip cost in bps at that year's median price for nano BTC and for MBT, built with B16's model from **fees plus an assumed spread-and-slippage figure**, at 1× and at 2× frictions; and the break-even hit rate under two payoff shapes: symmetric (win = loss = the mean absolute move) and 3:1 (`25% + cost ÷ (4 × stop distance)`, stop = the mean absolute move).
   - **The assumed spread-and-slippage figure, fixed here:** three levels, **2, 5 and 10 bps per round trip** [Guessing — nothing measured exists yet; the spike measures it]. Every table shows all three. Funding and basis are left out and the tables say so (over these holding times they are small next to fees, and they can be income; the edge check prices them per trade).
   - A fees-only column is shown for comparison and is never the basis of a conclusion (CLAUDE.md hard rule 3).
2. `docs/v2/research/cost-feasibility/RESULTS.md`: the tables, the footprint, and one paragraph: "the shortest horizon at which the break-even hit rate **at 2× frictions with 5 bps assumed spread-and-slippage** is at or below 55% (symmetric) in every year from 2022 on is H", followed by the same H at 2 and at 10 bps. The **55%**, **2022** and **5 bps** are fixed here, now. H is **provisional** and is recomputed with measured spreads after the spike.
3. `docs/v2/research/cost-feasibility/PREREGISTERED.md`: this spec's method section copied verbatim, committed in step 1 before any number is computed.
4. Tests on synthetic data.

## Steps
1. `PREREGISTERED.md` + tests (red). 2. The calculation. 3. Run on real data through the door. 4. `RESULTS.md`. 5. Report.

## Known answers and checks
- **Synthetic check:** 43,800 hourly log returns (five years) drawn as `numpy.random.default_rng(5).normal(0, 0.005, 43800)`. The mean absolute 1-hour move is `0.5% × sqrt(2/π) = 0.3989%` (± 0.01%), and over non-overlapping 4-hour windows `0.7979%` (± 0.03%). The length and the tolerances are fixed here: the tolerances are about 7 and 5 standard errors at this length (a shorter sample would fail a correct build by chance). [Certain — run 16 Nov with exactly this call: 0.39897% and 0.80745%.]
- **Cost columns:** the fees-only column equals B16's `fees_in_bps` at the same price (exact); the full column equals fees plus the assumed figure; the 2× column is exactly twice the 1× column (no funding or basis here, so everything doubles).
- **Break-even formulas, by hand:** mean move 37.0 bps, cost 9.7 bps → symmetric `p = 0.5 + 9.7 / (2 × 37.0) = 63.1%`; 3:1 with the stop at 37.0 bps → `25% + 9.7 / (4 × 37.0) = 31.6%`. With 5 bps added and everything doubled (cost 29.4 bps): symmetric `0.5 + 29.4 / 74.0 = 89.7%`.
- **Seal:** asking the script for a year that reaches past 31 Mar 2026 fails at the door, not in the script.
- **Reproduces the audit:** if run on the Bitstamp set for 2024, the 1-hour median absolute move is 24.4 bps and the mean 37.0 bps (± 0.5 bps) [Certain — pre-build audit run; re-run 24 Dec on the pinned 2024 file above, close-to-close over clock hours: 24.37 and 37.04 bps]. If run on Kraken data the numbers will differ somewhat; the report shows both sets side by side when both are available.
- `RESULTS.md` states the horizon H, or states plainly that no horizon up to 24 h meets the rule.

