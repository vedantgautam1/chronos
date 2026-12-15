# COMPONENTS — where every piece comes from

Companion to `docs/v2/CHRONOS_V2.md`. Lists **what we take from outside** (open-source libraries, services, data) and **what we reuse from v1**, with source, licence, version checked, and how far we tested it. Re-check version and licence before adopting anything; repos change.

Check levels: **Run** = we ran it and saw results · **Read** = read its code or docs · **Listed** = known by name only.

Things we're *not* using yet (with the trigger that would make them useful) live in the Project doc `claude/reference-library.md`. Rejected items are in CHRONOS_V2 §11.

---

## 1. Third-party: in the v2 plan

| Component | Role in v2 | Get it from | Licence | Version checked | Check | Notes / traps |
|---|---|---|---|---|---|---|
| **NautilusTrader** | Engine: backtest = paper = live; OMS; IBKR adapter | github.com/nautechsystems/nautilus_trader · PyPI `nautilus_trader` | LGPL-3.0 (fine for personal use) | 1.231.0 on PyPI (27 Oct) | Listed (spike pending) | Front-runner until the spike passes (V2-D04). Fast-moving: pin the version. Python 3.12–3.14 (v2 uses 3.14, V2-D45); macOS wheels need macOS 26+ on Apple Silicon (founder's Mac: macOS 26). BUILD_NOTES §5 |
| **Interactive Brokers** (account, IB Gateway, market-data subscriptions) | Crypto futures execution now; FX/equities later | ibkr.com | Commercial | — | Founder account; eligibility confirmed | Per contract per side: Coinbase nano USD 0.20 + 0.10 exchange + 0.01 NFA on tiered pricing (read 16 Nov); BFF 0.25, MBT 0.85 + CME fees (unread). Market-data cost unchecked (O-4). Nautilus's IBKR adapter lists no Coinbase venue (BUILD_NOTES §5) |
| **Kraken** (historical OHLCVT files + REST/WebSocket API) | Signal history; trade history with buy/sell field (quarterly files); forward trade recording (V2-D26) | kraken.com (support downloads; public API) | Exchange terms | — | Read (docs) | REST OHLC returns a limited recent window: use the files for history. Trade files: timestamp, price, volume, type b/s, order_type, misc, trade_id; SHA256 published. **Data only:** Kraken Derivatives isn't available in Canada (Kraken support, 16 Nov). BUILD_NOTES §4 |
| **PostgreSQL** | Operational tables, experiment store, registry | postgresql.org | PostgreSQL licence (permissive) | — | — | On the VPS |
| **Parquet (pyarrow) + DuckDB** | Processed data store and queries | PyPI `pyarrow`, `duckdb` | Apache-2.0 / MIT | pyarrow ≥ 24 already in v1 | v1 uses pyarrow | — |
| **numpy, scipy, pandas** | Series maths | PyPI | BSD | in v1 `pyproject.toml` | v1 uses them | — |
| **v2's own environment** (B01, adopted in phase 0) | Runtime: numpy, scipy, pandas, pyarrow. Development only: pytest, ruff, pyyaml | PyPI, pinned in `v2/uv.lock` | numpy BSD-3-Clause (+ bundled 0BSD, MIT, Zlib); scipy BSD-3-Clause; pandas BSD-3-Clause; pyarrow Apache-2.0; pytest MIT; ruff MIT; PyYAML MIT [Certain — read, installed package metadata, 1 Dec] | numpy 2.5.5, scipy 1.18.1, pandas 3.1.1, pyarrow 26.0.1, pytest 9.2.0, ruff 0.17.5, PyYAML 6.0.3, on Python 3.14 [Certain — read, `v2/uv.lock`] | Installed and tested by B01 (CI green on every build since) | Recorded at gate G1 from B01's report. A library added later must be named in its build's spec (`adds_dependencies`) and passes the founder's review; the `plumbing` guard flags any other |
| **arch** (Kevin Sheppard) | EWMA/GARCH vol baselines; cross-checking our Newey–West and block bootstrap; SPA/StepM/MCS over stored trial returns (V2-D33) | github.com/bashtage/arch · PyPI `arch` | NCSA (permissive) | 8.0.0 (3 Nov) | **Run** (S10) | Matched hand-computed Newey–West exactly; SPA size 4% at 5%. **Trap:** multiple-comparison classes take *losses*; passing returns silently picks the worst variant. BUILD_NOTES §2 |
| **VectorBT** | Fast counted screening sweeps | PyPI `vectorbt` · github.com/polakowo/vectorbt | Apache-2.0 + Commons Clause (personal use fine, not for sale) | 1.2.0 (repo `c923f74`, 3 Nov) | **Run** (S32: fills, costs, stops, stats, speed, look-ahead) | Every screened variant is a trial (V2-D03). Use only through the screening wrapper (BUILD_NOTES §2): next-open fills, OHLC for stops, `stopmarket` stop exits, our own funding step, explicit `freq`. Its test suite: 1,269 pass, 1 utility test fails |
| **quantstats** | Argus reports (daily/paper/live tearsheets); second opinion for our Sharpe, Sortino, PSR in known-answer tests | PyPI `quantstats` · github.com/ranaroussi/quantstats | Apache-2.0 | 0.0.86 (repo `d1a214f`) | **Run** (S31: 225/225 tests; formulas exact; HTML offline) | **Always pass `periods`** (365 daily, 8,760 hourly): every function defaults to 252. No DSR. BUILD_NOTES §2 |
| **ml4t-backtest** (test oracle only) | Third opinion for the five known-answer fill tests in the spike (V2-D43, locked) | PyPI `ml4t-backtest` · github.com/ml4t/backtest | MIT | 0.2.0 (tag `45becfb`) | **Run** (S33: 3,162 tests; all eight fill checks pass) | Not an engine for us: its live half trades only US stocks through IBKR. Commission/slippage default to none; stop-vs-target on one bar decided by rule order. BUILD_NOTES §5 |
| **ml4t-diagnostic** (test oracle only) | Second opinion for DSR, White's Reality Check and purged walk-forward in Moirai's known-answer tests | PyPI `ml4t-diagnostic` · github.com/ml4t/diagnostic | MIT | 0.2.1 (tag `166b2a8`) | **Run** (S33: 9,047 tests; size tests) | Its DSR is the 2025 form (ignores skew/kurtosis against 0; table capped at N = 100): label it, never swap it for v1's. RAS only on standardised returns. Its latest version can't be installed with ml4t-live. BUILD_NOTES §2 |
| **Kronos** (candle model) | Shadow signal, three roles | github.com/shiyu-coder/Kronos · Hugging Face `NeoQuasar/Kronos-small`, `-base` | MIT [Likely — model card] | — | Listed | Confirm training cutoff and API from the repo before use. Spec `specs/kronos-shadow.md` |
| **xAI Grok API** | Live X/news retrieval and scoring (S-NEWS collection) | x.ai | Commercial API | Grok 4.1 Fast listed at $0.20/$0.50 per M tokens (Jan 2026, third-party) | Listed | Pin model versions; verify search-tool fees |
| **Anthropic Claude API** | Second intensity scorer; research agents | anthropic.com | Commercial API | — | — | Pin model versions |
| **GDELT** | Free news volume + tone history and 15-min feed | gdeltproject.org | Free | — | Listed | Crude dictionary tone; a lower bound |
| **SEC EDGAR** (Form 4, XBRL company facts) | S-INSIDER, S-QUALITY (parked) | sec.gov | Public | — | Read (rules) | ≤ 10 req/s, declared User-Agent (generic project name) |
| **Official macro releases** (BLS, BEA, Fed, StatCan, BoC) | S-MACRO actuals | Agency sites | Public | — | — | Store with release timestamps |
| **Whisper** (local) | Press-conference transcription; Instagram intake on the Mac | github.com/openai/whisper | MIT | — | Used in intake | Already running in `~/chronos-intake` |
| **tick** | Hawkes fits on recorded trades (parked thesis) | github.com/X-DataInitiative/tick · PyPI `tick` | BSD-3 | 0.8.0.2 (revived Apr–May 2026; macOS arm64 wheels) | **Run** (S10) | **Must also `pip install numpydoc`** or every Hawkes learner crashes. Likelihood fit errors by default; use least squares. Seasonality trap: BUILD_NOTES §8 |

## 2. From v1 (frozen under branch `v1-final`) — port, don't extend

| v1 asset | Path | Port as | Notes |
|---|---|---|---|
| Statistics core — ported in B06 | `src/chronos/moirai/statistics.py` | `chronos2.stats.core` | **Ported in B06**: 17 functions, same maths, `atropos_years` renamed `years_to_significance`. Checked against a v1 oracle (`v2/tools/v1_oracle/dump_stats.py` → `stats.json`, 17 functions × 50 seeds). Lo SE, Newey–West, stationary bootstrap, PSR/DSR (floored `SR*`), effective trials |
| Known-answer tests | `tests/statistics/` (Lo 2002, Newey–West 1987, Politis–Romano 1994, PSR/DSR, block p, effective trials) + `chronos_math_probe.py` (28 checks) | v2 test suite | **Add** the mid-rank permutation-tie case (V2-D21) and null tests (a)–(d) |
| Trial ontology | `src/chronos/run.py` (`run_experiment`, `RunKind` SEARCH/VERIFICATION, `register_search`, `compute_search_n`) | Mnemosyne core | Keep `kind=` explicit everywhere; add per-trial daily return and trade-list storage (V2-D33) |
| Cost and slippage measurement | `src/chronos/hephaestus/costs.py`, `measure_slippage.py` | Cost-model reference | v1 numbers are Binance-specific (10 bps taker, ~1 bps slippage): **do not reuse the numbers**, only the method |
| Touchstones + regime generator — generator ported in B19 | `src/chronos/moirai/calibration/touchstones.py`, `generator.py`, `fixtures/` | Acceptance test; generator as `chronos2.fixtures.generator` | T-b, T-d, T-e must still FAIL; T-a2 should PASS once sized by drawdown budget. **Generator ported in B19** (`GENERATOR_VERSION` still `"v1"`, same draws in the same order): v2's frames have exactly v1's `snapshot_hash` on the five touchstone frames (T-a1, T-a2, T-b, T-c, T-d; seeds 314, 271, 20260202, 20260303, 20260404) and five extras (`v2/tools/v1_oracle/dump_generator.py`), across v1's numpy 2.5.1 and v2's 2.5.5. Frames stay in memory; nothing is written. Touchstone definitions are B20 |
| Null benchmark | `src/chronos/moirai/stages/null_bench.py` | Reference only | **Strict `<` rank at ~line 125: replace with mid-rank.** v2 null recipe differs (CHRONOS_V2 §6) |
| Search-fragmentation screen | `src/chronos/moirai/stages/eligibility.py` step (f) (`_fragmentation_screen`, `_grid_axes`); sibling matching reused by `stages/plateau.py`; spec `docs/v1-archive/SPEC_MOIRAI.md` §4.0(f); tests `test_eligibility_fragmentation_screen_union_n` and probe G6a | Edge-check warning (V2-D31) | Warn-only; report DSR at the union N. Window from config (90 days in v1) |
| Bar schema and Parquet store — ported in B12 | `src/chronos/oceanus/model.py`, `store.py` | `chronos2.oceanus.schema`, `chronos2.oceanus.store` | **Ported in B12.** `Timeframe`, `BAR_COLUMNS`, `Bar` and the versioned Parquet store as v1; v2 adds `SeriesKey` (instrument, source, asset class, timeframe), one series per folder (each file records its key), refusal of stacked multi-asset frames, and half-open `get_range` that refuses bare dates. `snapshot_hash` gives exactly v1's hash (20 of 20 oracle frames, `v2/tools/v1_oracle/dump_snapshot_hashes.py`), built a column at a time: about 3 s per million one-minute bars against v1's 6 s, on a 2-vCPU cloud machine. The Binance fetch path (`ingest.py`, ccxt) is not ported |
| Holdout seal | `src/chronos/oceanus/seal.py` | Reference for V2-D34 | Additive-only sealing and an access log with reasons. **It doesn't limit looks:** V2-D34 needs a database record per look (instrument + date range + lineage) that refuses overlaps (BUILD_NOTES §2) |
| Data validation/cleaning policy | `src/chronos/oceanus/validate.py`, `clean.py` | Oceanus reference | Policy: never interpolate gaps; flag outliers; drop only provably impossible rows, reporting each |
| v1 findings | `docs/v1-archive/` (SESSION_FINDINGS, SPEC_MOIRAI, handoffs) | Background | DSR laundering demo: same strategy 0.563 at N = 1 vs 0.054 at N = 280 |

## 3. Code packs from content sources (licence not stated: ask before copying verbatim)

| Pack | What's useful | Check | Notes |
|---|---|---|---|
| `mathlab` (S2) | Ruin, Kelly, streaks, years-to-significance, PSR/DSR | Run (37/37) | **Fix the ruin `× L` bug** before use (BUILD_NOTES §3) |
| `ultimate-lab` (S1) | `ResearchCard` validator, role permissions, bounded-proposal validator, Šidák bar | Run (30/30) | Remove the trade-less bias in its gate (BUILD_NOTES §2) |
| DaruFinance `Monte-Carlo-paper` | `fp_pitfall_demo.py`: floating-point tie reproducer | Run | Port as a known-answer test |
| `agentlab-lab` Parts 1–7 (S11–S17, Arwaz Az; full pack ships with Part 7) | Look-ahead nudge probe (`engine.causality_ok`); Bonferroni lesson miner; episode schema; ledger id scheme, database-enforced append-only, `reproduce()` / `compare()`; deny-by-default tool broker + trigger-enforced proposal states (`agents.py`); risk engine with frozen limits, latched kill, reduce-only exits, self-test, separate-process client (`risk.py`); hash-chained audit log with anchor (`audit.py`); stage registry with rollback (`registry.py`); CUSUM/rolling-z monitors + calibration (`monitor.py`) | Run (157/157; every Part 3–7 figure reproduced (0 differences in 38,480 values)) | Counts attempts per family (fixed in v2 by V2-D31); code hash covers one file only (BUILD_NOTES §6). **Traps found (S13–S17 checks):** `SealedTest` is per object and per file hash (BUILD_NOTES §2); promotion accepts caller-supplied evidence (§6); halt table not append-only; the process boundary covers the risk logic but not broker access (§11). Not committed here (licence not stated); source: the founder's Drive folder "SERIES: Self Improving AI" |

## 4. Deferred to triggers (V2-D23)

| Component | Trigger | Candidate | Reference |
|---|---|---|---|
| Event bus | A second consumer process or machine needs the live stream | Redpanda or Apache Kafka (choose then) | QuantDinger (Apache-2.0, Run): process split, leases, fencing tokens, audit worker |
| API gateway | An external client needs authenticated access | FastAPI behind a TLS reverse proxy | QuantDinger |
| User management | A second person needs access | — | QuantDinger (users, MFA, scoped tokens) |
| Monitoring dashboards | More than one live process to watch | Grafana + Prometheus (the tool) | — |
| Portfolio allocation across sleeves | Several strategies live | skfolio; Riskfolio-Lib (convex risk parity) | Equal-risk sleeves first (1/N is hard to beat) |
