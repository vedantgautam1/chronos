```yaml
id: B21
title: Costs vs typical price moves by holding time (proposal P-12)
size: S
model: sonnet
who: loop
needs: [B15, B16]
ticks: 2
touches:
  - v2/src/chronos2/research/**
  - v2/tests/research/**
  - docs/v2/research/cost-feasibility/**
  - docs/v2/research/README.md
may_modify_tests: []
```

# B21 — Costs vs typical price moves

*Amended 24 Dec 2026 (the founder, on B21's halt for missing data): the Bitstamp set's licence corrected (its data is CC BY-SA 4.0 and CC BY 4.0, not MIT), its attribution added, the source pinned to one commit with the SHA-256 of both files, the files' place on the server named, and the rule that no raw or cut data is ever committed. The founder puts the files in place before answering the halt.*

## Why
Before anyone designs a strategy that holds for 20 minutes, we should know whether a 20-minute move is even bigger than the cost of trading it. The pre-build audit's rough numbers said: at these fees, holds under about 15 minutes barely cover costs, and hours look workable. This build does that calculation properly, on our own data door and cost model, and writes down a **minimum holding time** to design against. It describes the market; it tests no strategy, so it isn't a counted trial.

*Placed here, last in step 2, by the founder's delegation (16 Nov: "take a call when it should be").*

## Data
One of, in this order:
1. A Kraken BTC/USD 1-minute OHLCVT file supplied by the founder (loaded with B15's Kraken loader; this is also the real-file check that lets its `VERIFIED_AGAINST_REAL_FILE` become true, with the evidence file).
2. If none has been supplied when this build is reached: the public Bitstamp minute set the audit used, loaded with B15's Bitstamp loader, every output labelled "Bitstamp, not Kraken". Details below.

### The Bitstamp set: source, files, licence

- **Source, pinned:** `github.com/ff137/bitstamp-btcusd-minute-data` at commit `812b2457b5ebf23d47236307080cc22d3bfded70` (24 Dec 2026). Two files [Certain — downloaded and hashed 24 Dec; each matches the git blob at that commit]:

  | File in the set | SHA-256 | Rows |
  |---|---|---|
  | `data/historical/btcusd_bitstamp_1min_2012-2025.csv.gz` | `1be152060b39327b669cbed236eeb283191fadaf3862f76c1e974be54ceb1a20` | to 7 Jan 2025 00:00 UTC |
  | `data/updates/btcusd_bitstamp_1min_latest.csv` (at that commit; the file grows daily) | `860f1196467e3bef04c6c9e1bc220375083cc1379acef92db2a0c49de6b3f573` | from 7 Jan 2025 00:01 UTC |

- **On the server:** the founder decompresses the first, cuts both into calendar-year files that keep only 1 Jan 2020 00:00 to 31 Mar 2026 23:59 UTC (nothing from the sealed period is ever stored), and puts them, read-only to the build, in `/var/lib/chronos-codex/inbox/bitstamp-812b245/`, with `SOURCE.txt` (the pin, the hashes and the attribution). Every file keeps the set's header and rows byte for byte. **The build checks each file's SHA-256 before loading it; any mismatch halts.**

  | File | SHA-256 | Data rows |
  |---|---|---|
  | `bitstamp_btcusd_1min_2020.csv` | `1e8febc4ba08ee0a15d96ee125340a0d9f58de419c91020d335d43ab6560aeb4` | 527,040 |
  | `bitstamp_btcusd_1min_2021.csv` | `f2f3984d8f573ce3ce23285336ed86b031932f2d078729843a74d7060e3edf9b` | 525,600 |
  | `bitstamp_btcusd_1min_2022.csv` | `4b1d1c680fa12580b30a04aad95472a67647263700dba11ae79b41eaed3babab` | 525,600 |
  | `bitstamp_btcusd_1min_2023.csv` | `678817164493526e3b85365596e0d897eea7a4a02204a7861bc574560248b681` | 525,600 |
  | `bitstamp_btcusd_1min_2024.csv` | `db1800cb417c79575feb9ad4db4bf6d22680fb46b910a8dd12b6d0a3a22b0423` | 527,040 |
  | `bitstamp_btcusd_1min_2025.csv` | `6ccb235d114a284f984777e658050f5aa31b6c7dfb9e40576779a4140da0d6dd` | 525,600 |
  | `bitstamp_btcusd_1min_2026.csv` (to 31 Mar) | `cbd65caacef8c883791a6e26b6814828ce57a4c5e280eb6501eb391cb402ad39` | 129,600 |

  Each file is loaded in turn with `load_bitstamp_minute(path, root=…)` into a store root under the repository's `data/` folder, which git ignores. The 2026 file is loaded so the door's footprint shows the seal holding; B21's years stop at 2025 either way.
- **Licence: not MIT.** The set's MIT licence covers its code only. Its `DATA_LICENSE` at that commit [Certain — read]: rows to 7 Jan 2025 00:00 UTC are derived from Kaggle's "Bitcoin Historical Data" (version 706) and are **CC BY-SA 4.0**; rows from 7 Jan 2025 00:01 UTC were collected from Bitstamp's public API by the set's own tooling and are **CC BY 4.0**; a file that joins the two (here, `2025`) is CC BY-SA 4.0. The set is not affiliated with Bitstamp.
- **Attribution,** copied word for word into `RESULTS.md` under its tables:
  > Price data: "Zielak (mczielinski), Bitcoin Historical Data, Kaggle" (CC BY-SA 4.0), and "Bitstamp BTC/USD minute data, github.com/ff137/bitstamp-btcusd-minute-data" (CC BY 4.0), commit 812b245. Cut to 2020-01-01 to 2026-03-31 UTC; summary statistics only. Not affiliated with or endorsed by Bitstamp Ltd.
- **Never commit the data.** No raw, cut or stored file of the set goes into this public repository, in any form; the build commits code, tests, `PREREGISTERED.md` and `RESULTS.md` (tables of summary numbers). The report states that `git status --ignored` shows the store only under `data/`.
- **Filled minutes.** From 7 Jan 2025 the set fills minutes Bitstamp's API omits with flat zero-volume candles (listed in the set's provenance sidecar); 2025 has 5,918 zero-volume minutes of 525,600. `RESULTS.md` states the count of zero-volume minutes per year in one line.

Either way the data goes through the door, so nothing from 1 Apr 2026 onward can be read, and the report prints the footprint.

## Read first
- `docs/v2/research/pre-build-audit.md` §2. Master doc §12 P-12 (including the founder's note: no holds under 15 minutes; 3:1 reward-to-risk stops planned). `BUILD_NOTES.md` §5 (nano fees in bps move with price).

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

## Not in this build
Any strategy, signal or filter · measured spreads (the placeholder column says so) · a decision about S-TREND as its own sleeve (that question is the founder's, with these tables in hand).

## Halt if
- Neither data source is reachable from the session.
- A Bitstamp file's SHA-256 differs from the table above.
- The result contradicts the audit's direction (short holds looking cheap): re-check the units before believing it, then report it either way.

## For the gate
Master doc §12 P-12: "computed in B21; provisional minimum horizon H = … (at 5 bps assumed spread-and-slippage; … at 2, … at 10); awaiting the founder". `docs/v2/research/README.md` (this build edits it): one row.
