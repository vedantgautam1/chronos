# CHRONOS v2 — the master document

**Read this first. Every Claude chat, every Claude Code session, every time.**
Last updated: **24 Dec 2026** (**the director, V2-D57**, on the founder's instruction in chat, 24 Dec: a director agent keeps development moving and the founder is needed only for level 3; every rule that made forks, halts or merges always wait for the founder is replaced; the build-system freeze lifts for exactly three builds, B04A–B04C; new open question O-26 for G2, adverse funding). Before that, 23 Dec 2026 (**market order and order flow**, on the founder's instruction in chat, 22 Dec Toronto time: after crypto comes futures, not stocks, and FX moves last (V2-D55); order flow is in scope, no HFT stays (V2-D56); new open questions O-24 and O-25; the decision counter corrected from V2-D52). Before that, 1 Dec 2026 (**the founder's G1 answers**, recorded on his instruction in chat: O-17, O-18 and O-21 locked as V2-D52–V2-D54; O-19 option (a), kept narrow; O-20 not in the fix build; P-20 not now; P-24 kept open; Claude Pro kept, Pro or Max decided after B06–B08 as chosen on 30 Nov. Before that, the **gate G1 write-up**, by the G1 auditor. Phase 0 — builds B01–B05B, 17 Nov–1 Dec — is built, and on 30 Nov the loop built, reviewed and merged a probe build by itself in the cloud. The audit found the gate's own path broken: the move of `main` fails its required checks and conflicts with `main` in two files, and after it the cloud loop would not see the gate as done (§12 O-19). §1, §2a and §12 updated from the build reports and `docs/v2/build/gates/G1-report.md`; **§10 gains no decision**: V2-D51, the only one locked in the phase, is already there, and O-17/O-18 wait for the founder's "lock it". Brought over from `main`, where it landed with #16 on 20 Nov: proposal P-22 (§12). Before that, 27 Nov: B05 merged, B05A and B05B added, the founder's O-17/O-18 choices recorded; 19 Nov: V2-D51 locked; 16 Nov: blueprint v0.4, approved at G0.) **Between gates §2 lags the working branch (§14 rule 3); `docs/v2/build/LEDGER.md` shows the live state.** Dates in this pack are UTC. Owner: the founder (Big Dawg / Vedant). Kept current by whoever changes anything (rules in §14).

This one file answers: what Chronos is, what is built, what is not built, what we decided and why, what we rejected and why, what to watch out for when building, and where everything else lives. If anything else disagrees with this file, **this file wins** (see §0 for the order).

---

## 0. How to use this document

**Precedence when documents disagree (highest first):**
1. The founder's latest explicit instruction in the current conversation.
2. **This file** (`docs/v2/CHRONOS_V2.md`) — especially the decisions log in §10.
3. The other files in `docs/v2/`: `BUILD_NOTES.md` (traps to avoid while building), `COMPONENTS.md` (third-party code and v1 code to reuse), `CODEBASE.md` (what every file in the repo is and its v2 fate), `CHANGELOG.md` (dated work log), `specs/` (detailed specs, with the staleness notes at their top), `research/` (content-analysis check scripts).
4. Research notes in the claude.ai Project (`claude/item-analyses*.md`, `claude/comparison-matrix.md`, `claude/reference-library.md`). Background and reasoning; they never override this file.
5. **Frozen v1 material** (`docs/v1-archive/` including the closed v1 log `docs/v1-archive/HANDOFF.md`, the code under `src/` and `tests/`, branch `v1-final`). Reference only. Its rules (11-gate gauntlet, Binance, 10 bps taker fee, Phase 5/6, Atropos seal plan, "screens are not trials") **do not apply to v2**.
6. Memory notes about Chronos. Background only.

**If you find a contradiction:** say so, point to both places, and follow the higher one. Never silently follow the lower one, and never "fix" a Locked decision yourself. Only the founder unlocks.

**Status words used everywhere:** **Locked** = founder said "lock it" (recorded in §10). **Leaning** = current draft, open to challenge. **Open** = needs a founder answer or evidence. **Proposed** = Claude's suggestion awaiting the founder. **Deferred** = will be built only when a named trigger happens. **Parked** = not now; unparks at a named milestone. **Rejected** = not doing it, with the reason in §11.

**Reading guide by job:**
- *Building something (Code session):* §1, §2, §9, the section for the component, then `BUILD_NOTES.md` for that component and `COMPONENTS.md` for any library. Then build.
- *Analysing new content (chat):* §1, §2, §3, §5, §10, §11, §12. Judge each item against v2 (does it beat something, fill a gap, or contradict a Locked decision?).
- *Founder catching up:* §1 and §2 are the whole picture on one screen each.

---

## 1. One-screen summary

**What Chronos is.** A personal trading system meant to **make money**, starting with crypto, then futures (stock-index first), then forex, running several strategies at once. Honest validation stays because it stops money being lost on strategies that only work in backtests. **Capital follows evidence:** a strategy gets more money in steps as live evidence builds.

**What changed.** v1 (Jul–Aug 2026) was a research instrument built to produce a clean, documented FAIL, with an 11-gate validation gauntlet and no way to trade. Its own results showed no honest should-pass test strategy could clear all 11 gates. v2 (designed 27 Oct–3 Nov 2026) keeps v1's honest statistics, replaces the rest with open-source parts (NautilusTrader as the engine), and adds a path to live trading.

**Where we are today (1 Dec 2026, gate G1).**
- **Design: done** (decisions V2-D01–D51, §10). **Pre-build audit done 16 Nov** (`docs/v2/research/pre-build-audit.md`); its proposals P-12, P-14(a) and P-15 still wait for the founder (§12). The biggest finding: at nano fees, holds of minutes barely cover costs; hours look workable.
- **The build workshop (phase 0) is built:** builds B01–B05B, 17 Nov–1 Dec, all run with the founder present. v2 has its own project folder and two core helpers; every pull request is checked automatically; the loop decides what is next, takes a lock and acts; and GitHub's own rules refused all nine attacks the automation made on them. **On 30 Nov the loop built, reviewed and merged a one-line probe build by itself, in the cloud.**
- **Gate G1 (1 Dec): the write-up is ready; `main` cannot move yet.** The move fails its own required checks and conflicts with `main` in two files, and after it the cloud loop would not see G1 as done, so phase 1 could not start. A small founder-run fix comes first (§12 O-19; `docs/v2/build/gates/G1-report.md`).
- **v2 trading, statistics and data code: none yet.** That is phase 1 (B06–B22).
- **v1: frozen** (branch `v1-final`; byte-identical on `main` and `v2-build`, and its 315 tests pass — G1 audit).
- **Data collection: not started.** Price candles and Kraken trades can be downloaded or backfilled later; what can't be recovered is news/X sentiment as it looked at the time (needed for S-NEWS) and our own snapshots of IBKR futures spreads.
- **Content analysis:** 35 items done (S1–S35; the last repo batch S23–S35 finished 16 Nov, synthesis in `docs/v2/research/s23-s35/SYNTHESIS.md`); **resumed 5 Nov alongside building** (founder), repos first, judged by whether they replace something in build steps 2–5. Parts 3–7 of the S11–S12 series produced V2-D34 to V2-D40. S18–S22 (Skylit, OpenBB, freqtrade, Qlib, RD-Agent) replace nothing in steps 2–5; they added build notes (data traps, two look-ahead tests). S28–S32 (Zipline, RQAlpha, pysystemtrade, quantstats, VectorBT) don't either: none is a fallback engine; VectorBT stays the screening engine, quantstats is for reports, pysystemtrade is a reference for sizing and roll arithmetic. S33–S35 (the ML for Trading book's code and libraries, FinRL, gs-quant) don't either: ml4t-backtest is the best third opinion for the spike's fill tests, but its live half can't trade futures through IBKR. The five order-flow tools (S23–S27) don't either: OrderflowChart is kept as a viewer for when S-ORDERFLOW unparks. It feeds the design but does not replace building.

**First trading target.** BTC (then ETH) **intraday, long and short**, several trades a day with holds of minutes to hours. Traded through **IBKR crypto futures** (Coinbase nano BTC/ETH first, CME micro and Bitcoin Friday second). Signal history comes from Kraken spot data.

**Next step (§9):** approve gate G1's write-up; then the founder-run fix that lets `main` move (§12 O-19); then approve the move. Then step 2 runs as builds B06–B22 through the loop (blueprint Part 2), with gate G2 at its end; then the one-week NautilusTrader spike. The data-collection server comes after the spike (V2-D30), then the validation acceptance test. Planned count to the end of the acceptance test: **57 builds** (the 54 planned plus B01A, B05A and B05B), 6 gates; 8 built. Re-sized at each gate from measured results (`LEDGER.md`).

**Hard rules that never bend:** LLMs never size positions, never place orders and never decide validation verdicts. Every variant tried counts as a trial. Costs are always the real venue's full costs. No high-frequency trading.

---

## 2. Status board — everything, built or not

### 2a. v2 components

| Component | What it is | Status | Why / decision |
|---|---|---|---|
| **This doc pack** (`docs/v2/`) | Single source of truth | **Done** 3 Nov | Founder request: one doc every session reads |
| **v1 freeze** | Branch `v1-final`, v1 docs to `docs/v1-archive/` | **Done** 3 Nov | V2-D10 |
| **Slim VPS + Postgres + collectors + alerts** | Always-on Linux box collecting data 24/7 | **Not started — after the spike** | V2-D23, V2-D26, V2-D30. Prices and Kraken trades can be backfilled; only news/sentiment snapshots and live spread records are unrecoverable |
| **Kraken trade recorder** | Every BTC/USD + ETH/USD trade with aggressor side, recorded forward | **Not started** | V2-D26. Kraken's quarterly bulk trade files **do carry a buy/sell field** (columns: timestamp, price, volume, type b/s, order_type, misc, trade_id; Kraken support, read 16 Nov), so history with side can be loaded too; the recorder keeps it current |
| **Collectors: S-NEWS (Grok/X, headlines, GDELT), S-MACRO actuals** | Forward collection, no trading | **Not started** | V2-D06, V2-D24. Every paid call goes through the budget guard (V2-D41) |
| **Build blueprint + build loop** (`docs/v2/build/`) | How Chronos gets built: diagrams, session-sized builds with pass/fail checks written first, an automated build–review–test loop, gates for the founder | **Blueprint approved at G0, 16 Nov. Loop built (B01–B05B) and run unattended once: on 30 Nov it built, reviewed and merged a probe (B96) with nobody touching anything. Audited at G1, 1 Dec: write-up ready; the move of `main` is blocked by the gate path's own checks, and the cloud loop cannot see a gate on `main` (O-19).** A build tick costs about 9% of a five-hour window, an idle tick about 3% (one reading each); review and merge ticks are measured on B06–B08 **24 Dec (V2-D57):** a director, to be built in B04A–B04C, clears level 1 and 2 items; only level 3 waits for the founder | Founder instructions 16 Nov (§10); V2-D51; V2-D57. Live state: `LEDGER.md` |
| **Guards and GitHub's rules** | Seven automatic checks on every pull request, read from the trusted branch (B02); the automation on its own GitHub account, with rules on `main` and `v2-build` (B05) | **Built.** The checks are tripwires. GitHub's rules are **walls against the automation**: nine attacks of nine refused for the named reason (B05). They are **not** walls against a session acting as the founder — a Mac session uses his login (O-18) | BLUEPRINT 2.5; `docs/v2/build/probe/B05-attack-results.md` |
| **v2 code skeleton + ported statistics** | Stats probe, known-answer tests, trial ontology, cost code, touchstones | **Skeleton built** (B01, B01A: folder `v2/`, package `chronos2`, the UTC and fingerprint helpers). Ported statistics **not started** (B06–B08) | V2-D10, V2-D29, V2-D45: in this repo, in `v2/`; v1 code untouched |
| **NautilusTrader spike** (1 week) | Prove the engine before committing | **Not started** | V2-D04. Pass criteria in §9 step 3 |
| **Oceanus — data layer** | Kraken history + IBKR futures data, Parquet + DuckDB + Postgres | Not started (v1 version is Binance-only) | §4 |
| **Moirai — validation** (edge check + change check) | Is a strategy real? Is a change better? | **Locked design, not built** | V2-D08, D20, D21, D31, D32. Not trusted until the acceptance test passes. V2-D34 (sealed final block) and V2-D35 (2× costs per component) added 5 Nov |
| **Validation acceptance test** | Touchstones + null known-answer tests + planted-edge calibration | Not started | V2-D08, D20, D21, D25 |
| **Themis — sizing** | Drawdown budget → size, vol targeting, ≤ ¼ Kelly | Locked principle, not built | §6 |
| **Nemesis — hard guard + kill switch** | Limits outside strategy code, in three layers | **Locked design, not built** | V2-D36. Edge-decay alarm in Argus: V2-D37. Both needed before L3 paper |
| **Execution** (Nautilus OMS + IBKR adapter) | Orders to IBKR futures | Not started | V2-D27 |
| **Aletheia — daily reconciliation** | Positions/balances vs the broker; a mismatch halts trading (V2-D44) | Not started | §4 |
| **Mnemosyne — experiment store + version registry** | Every trial and every strategy version recorded | Not started (v1 ontology to port) | §4. Stores every counted trial's daily returns and trade list (V2-D33) and its data footprint (V2-D42) |
| **Argus — monitoring** | Alerts to phone/email | Not started | §4 |
| **Prometheus — LLM research layer** | Research cards → registry → code → checks | Leaning design, not built | §4, V2-D07 |
| **Research MCP server** | Our research tools inside any Claude chat; no order tools | Locked, sequenced after spike + acceptance test | V2-D19; every answer carries its data footprint and trial count (V2-D42) |
| **S-INTRADAY** | First strategy family | **Active research track**, no rules chosen yet | V2-D28 |
| **S-TREND** | Slow trend; regime filter + benchmark for S-INTRADAY | Active (as filter/benchmark) | V2-D28 |
| **Kronos shadow signal** | Open-source candle model as an input, no order authority | Locked spec, after a baseline exists | V2-D05 |
| **AI entry veto** | AI may block, never create, entries; fail-closed | Locked as a candidate to forward-test | V2-D18 |
| **S-MACRO / S-NEWS** | News and data-surprise strategies | Collection only | V2-D06, V2-D24 |
| **Futures beyond crypto** (stock-index first) | The second market, via IBKR | Not started; opens when crypto reaches paper (L3) | V2-D55; contracts open (O-24) |
| **S-ORDERFLOW, Hawkes, market profile** | Order flow, mainly for the futures market | In scope, not started; Kraken trades still collected as planned | V2-D56, §5 |
| **S-INSIDER, S-QUALITY** (single stocks) | Form 4 insider buying; quality screens | Parked; no place in the market order (O-24) | V2-D24, V2-D55 |
| **FX** | Via IBKR | Parked; comes after futures | V2-D55 |
| **Event bus (Kafka/Redpanda), API gateway, user management** | Platform infrastructure | **Deferred to triggers** | V2-D23 |

### 2b. Built in v1 (frozen; reuse by porting, see `COMPONENTS.md` §2)

Statistics with known-answer tests (Lo 2002, Newey–West, Politis–Romano stationary bootstrap, PSR/DSR, block p-value, effective trials; `chronos_math_probe.py` 28 checks) · SEARCH/VERIFICATION trial ontology (`src/chronos/run.py`) · cost and slippage code · touchstone strategies T-a1…T-e and the regime generator · holdout seal (`src/chronos/oceanus/seal.py`) · Binance data layer (not reused for trading; Binance is not usable from Ontario).

### 2c. Outside the repo

- **Content-intake pipeline** on the founder's Mac (`~/chronos-intake`): downloads, transcribes and OCRs Instagram posts for analysis.
- **Content analysis S1–S35** (resumed 5 Nov alongside building; repos judged by whether they replace something in steps 2–5): reasoning in the claude.ai Project (`claude/item-analyses.md`, `-2.md`, `-3.md`, `-4.md`); check scripts for S10–S35 in `docs/v2/research/`.

---

## 3. Constraints

| Item | Value | Status |
|---|---|---|
| Running-cost budget | ~$100–150/month to start, ~$300–500/month once live. **Running costs only** (VPS, data, APIs, subscriptions). Trading capital is separate | Locked (V2-D13) |
| Trading capital | Configuration, never architecture. ~$2k start indicated, growing toward ~$8–10k. Every money amount is config; strategies and risk work in fractions; sizing rounds to the venue's minimum order and skips trades it can't place | Set before live |
| Crypto execution | **IBKR crypto futures, long and short.** Primary: Coinbase Derivatives nano BTC (0.01 BTC) and nano ETH (0.1 ETH), perpetual-style and monthly, 24/7 except Fri 17:00–18:00 ET. Secondary: CME Micro Bitcoin (0.1 BTC), Bitcoin Friday (1/50 BTC, weekly), Sun–Fri ~23h. IBKR commission per contract per side (IBKR site, 16 Nov): Coinbase nano USD 0.20 (tiered, ≤1,000 contracts/month; IBKR counts a nano as 1/100 for tiers), BFF 0.25, MBT 0.85; IBKR adds Coinbase's exchange fee USD 0.10 and an NFA fee USD 0.01 per nano contract (≈ USD 0.31 a side). The fixed plan doesn't avoid these: IBKR's US-futures fixed example (ES) totals USD 2.24 = 0.85 + exchange and regulatory fees [Likely]. CME exchange fee per contract via IBKR (non-member): MBT USD 1.15, BFF 0.35, so ≈ USD 2.0 per MBT side (≈ USD 20 per BTC of notional vs ≈ USD 31 for nano). No cheaper Ontario-usable venue found (16 Nov check, `research/pre-build-audit.md` §9). CME margin ≈ 24% of notional, so one MBT is too big for ~$2k; nano/BFF first. Founder confirmed Ontario eligibility | Locked (V2-D27) |
| Crypto data | **Kraken** spot: OHLCVT candles 1 min–1 day from each pair's first trade (quarterly downloadable files), trades with aggressor side via API. Kraken spot fees ~0.40% maker / 0.80% taker at the lowest tier [Likely], too high for active trading; optional long-only spot sleeve only | Locked (V2-D26, D27) |
| Futures beyond crypto, FX, equities | Interactive Brokers. No MT5, no Windows | Locked (V2-D02) |
| Futures contract size vs the account | One Micro E-mini S&P 500 (MES, USD 5 × index) ≈ USD 38,500 of exposure (Nov 2026) [Likely]. Under the 2× paper ceiling (V2-D40) that needs ≈ USD 19,250 of equity. CME's E-nano S&P 500 (NES, USD 0.50 × index, since 24 Aug 2026) is a tenth of that: ≈ USD 3,850, needing ≈ USD 1,925. Unchecked: whether IBKR Canada offers NES, its fees, its depth | Leaning (O-24) |
| No high-frequency trading | Several trades a day, holds of minutes to hours: allowed. Sub-minute holds, queue strategies, market making, latency-dependent edges: not allowed. Order-flow and order-book data may be **inputs** to strategies that hold for a minute or more | Locked (V2-D22, D28; amended by V2-D56) |
| Hardware | M4 MacBook Air 15-inch, 16 GB memory, 256 GB storage (founder, 16 Nov; this row said 512 GB before) (+ external SSD available) for research; one always-on Linux VPS for collection and later paper/live. No Windows, no new laptop, no GPU purchase, never the work laptop | Locked |
| Employer | AGF approval given verbally (manager + head of trading, 29 Oct). Compliance is the founder's responsibility; Chronos does not gate on it | Closed (V2-D16) |
| Team | **Founder works solo.** Developer and quant unavailable for the foreseeable future. Claude makes the statistical calls under the review protocol V2-D25 | Locked (V2-D25) |
| Binance, offshore perp exchanges (Bybit, OKX, Hyperliquid) | Not for trading. Binance public archives may be used for research history only | Locked (V2-D02, D27) |

---

## 4. Architecture (layers)

Built on **NautilusTrader** (event-driven; the same strategy code runs in backtest, sandbox and live; LGPL-3.0). Final once the one-week spike passes (§9 step 3). Greek names are kept only for layers we build ourselves; open-source parts go by their real names. **Chronos** = the platform. **Kronos** = the open-source candle model. Don't mix them up (V2-D01).

| Layer | v2 design | Status |
|---|---|---|
| **Oceanus — data** | Raw immutable files → processed Parquet + DuckDB; Postgres for operational tables. Unified schema: `instrument_id`, `timestamp_utc`, `source`, `asset_class`, plus `available_at` for anything non-price (point-in-time). **Signal history from Kraken spot; costs, fills and basis from the IBKR futures actually traded.** Sources: Kraken OHLCVT files + API, Kraken trade recorder (V2-D26), IBKR futures quotes/bars (paid market data, check cost), SEC EDGAR (free, 10 req/s, declared User-Agent), GDELT, news RSS, Grok API, official macro releases, licensed consensus vendor (Open) | Leaning |
| **Event backbone** | **Deferred (V2-D23).** Now: collectors write to Postgres/Parquet on a schedule; Nautilus uses its internal bus. **Trigger:** a second consumer process or machine needs the live event stream → Kafka-compatible bus (Redpanda vs Kafka chosen then) | Locked (deferred) |
| **API gateway + users** | **Deferred (V2-D23).** Now: founder-only access over SSH; kill switch = CLI command + config flag read by Nemesis; live approval = founder-signed registry entry. The kill switch is latched and cleared only by a logged founder action (V2-D36). **Triggers:** a second person needs access, or an external client (dashboard, phone) needs authenticated access → FastAPI behind TLS | Locked (deferred) |
| **Prometheus — LLM research layer** | Sources → role agents (analyst, researcher, skeptic) → `ResearchCard` (claim, source URL, `as_of`, kind, assumptions, uncertainty, data needed) → deterministic card validator → hypothesis registry (each test a counted trial) → Claude Code writes exact rules + tests → look-ahead review → edge check. Scheduled briefs. Failure-diagnosis agent for live strategies. **Research MCP server (V2-D19):** data queries, backtests, trial registry, Kronos forecasts inside any Claude chat; server logs every backtest as a counted trial; no order tools; every answer is summary + data + a record of the data read, the code and the trial count (V2-D42) | Leaning (design); MCP Locked |
| **Kronos — candle model** | Shadow signal, no order authority. Three roles tested separately: direction, filter, volatility-for-sizing. `NeoQuasar/Kronos-small` / `-base`, MIT | Locked (V2-D05); spec `specs/kronos-shadow.md` |
| **Screening** | Fast vectorised sweeps; **every screened variant counts as a trial** | Locked (counting, V2-D03) / Leaning (VectorBT) |
| **Engine** | Backtest, paper and live on one code path | NautilusTrader, Locked pending spike (V2-D04) |
| **Moirai — validation** | Edge check (new strategies) + change check (changes to live ones), §6 | Locked, conditional on the acceptance test (V2-D08) |
| **Themis — sizing + limits** | Drawdown sets size (ruin cushion), vol targeting, ≤ ¼ Kelly cap, per-strategy capital sleeves | Locked principle / Leaning parameters |
| **Nemesis — hard guard + kill switch** | Outside strategy code, **three layers (V2-D36):** Nautilus's risk engine in-process; IBKR broker-side precautions/limits; an independent watchdog (own OS user, own IBKR connection) that reads positions from the broker and can kill and flatten. Limits = exactly Themis's approved contract count, plus an account-wide ceiling of 2× equity notional in paper (V2-D40); intended-vs-sent size check on every order; fail-closed; latched kill; block, don't clip. A startup position mismatch with the broker halts trading until the founder clears it (V2-D44). Minimum checks: kill switch, duplicate order, stale data, daily loss, max position, max exposure, per-sleeve budget, price band (fat-finger), order comes from an approved version, rate limit, founder approval for live. Research code may not import it. Traps: `BUILD_NOTES.md` §11 | Locked (V2-D36) / Leaning (check list) |
| **Execution** | Nautilus OMS + IBKR adapter (crypto futures, later FX/equities); Kraken adapter only if a spot sleeve is used. **Cost model:** commission + exchange/regulatory fees + spread + slippage + perpetual-style funding + futures–spot basis (signals come from spot data); the 2× stress doubles only the frictions (V2-D35). No maker-fee savings booked without measured post-fill markout | Leaning |
| **Aletheia — reconciliation** | Daily positions and balances vs the broker; a mismatch at startup or at reconciliation halts trading until the founder clears it (V2-D44) | Leaning (halt rule Locked, V2-D44) |
| **Mnemosyne — experiment store + registry** | v1 SEARCH/VERIFICATION ontology for honest trial counts + version registry (baseline, candidate, paper, live, rolled back), in Postgres. **Every counted trial stores its daily net return series and trade list** (V2-D33), so set-level tests (SPA/StepM/MCS), effective-N and CSCV/PBO stay possible. **Every trial record also stores its data footprint** (V2-D42): the latest timestamp actually read, the data snapshot hash, the code coordinate and a `partial` flag with any gaps, so an audit can prove nothing read past the seal. Build details (content-hash ids, database-enforced append-only, reproduce/compare): `BUILD_NOTES.md` §6 | Locked (V2-D33, V2-D42) / Leaning (rest) |
| **Argus — monitoring** | **Edge-decay alarm (V2-D37):** CUSUM on per-trade net returns vs break-even and vs the paper-period mean; an alarm halts new entries and opens a review; false-alarm budget 10% per strategy-year (V2-D40). Alerts: drawdown breach, unusual slippage, order rejection, data feed down, strategy silent, system error, daily report. To phone/email. Grafana later | Locked (V2-D37) / Leaning (rest) |
| Hephaestus, Hermes | Retired; replaced by NautilusTrader | Locked |
| Zeus | Dormant | — |

---

## 5. Strategies and research scope

**Scope (V2-D24 as amended by V2-D28, Locked).** One active research track: **S-INTRADAY** with S-TREND as its regime filter and benchmark, then Kronos. Plus early collection for S-NEWS, S-MACRO and Kraken trades. Research on futures beyond crypto opens when crypto reaches paper trading (L3); FX comes after futures; single stocks stay parked. The architecture stays multi-market. **Live rollout order: crypto → futures (stock-index first) → FX** (V2-D55, amending V2-D12). Each market needs its own data, cost model, legal check and trial budget.

| ID | Strategy | Markets | Evidence type | Track |
|---|---|---|---|---|
| **S-INTRADAY** | BTC (then ETH) intraday, long and short, several trades a day, holds of minutes to hours. Rule sets come from research cards; none chosen yet. Uses S-TREND's regime (lean long in uptrends, short in downtrends) | IBKR crypto futures | Backtest on Kraken 1-min spot history with futures costs, funding and basis modelled → paper on IBKR → live | **Active — first** |
| S-TREND | Slow trend/momentum with calm-vol filter, vol-scaled sizing, pre-set stop; long and short via futures | Crypto futures; other futures, then FX later | Backtest (post-cost, honest N) → paper → live | Active as filter/benchmark; maybe its own sleeve |
| Kronos roles | Direction / filter / volatility for sizing | BTC | Backtest only on data **after the checkpoint's training cutoff** (June 2024 per one review [Likely]; confirm from the repo) | Active after a baseline exists. Spec's 1h/4h bars to be re-checked against the intraday horizon |
| S-MACRO | Trade economic-release surprises (actual vs consensus) | Crypto, futures, FX | Backtestable once a consensus source is licensed | Collection only (official actuals with release timestamps) |
| S-NEWS | Frequency × intensity of independent news per clustered event (Grok/X, headlines, GDELT, live press conferences via Whisper) | Crypto first, then futures, then FX | **Forward-only**; GDELT history as a crude proxy | Collection only. Spec `specs/sentiment-strategy.md` |
| S-ORDERFLOW | Aggressor-side delta, Hawkes trade clustering, market-profile value areas, order-book measures, as inputs to strategies holding a minute or more | Futures mainly; the founder doubts it helps BTC (O-25) | Needs trades with the aggressor side: exchange futures data (source and cost open, O-25), Kraken trades (V2-D26) | **In scope (V2-D56)**; starts with the futures market. No paid data before then. Everything found so far: `specs/orderflow-parked.md`; traps in `BUILD_NOTES.md` §8 |
| S-INSIDER | Corporate insider buying (SEC Form 4); `available_at` = filing acceptance time | US equities | Backtestable from EDGAR (free) | Parked; no place in the market order (O-24) |
| S-QUALITY | Quality/value screens; point-in-time fundamentals from SEC XBRL company facts (free) | US equities | Backtestable | Parked; no place in the market order (O-24) |

**Every strategy idea, whatever its source, enters as an L0 research card** with a hypothesis, the data needed and a falsifier, and is tested through the ladder in §6. Every variant tried counts toward the trial total.

---

## 6. Validation and the evidence ladder

- **Ladder:** L0 idea card → L1 counted screen → L2 edge check → L3 paper on live data → L4 tiny live with a pre-committed maximum loss → L5 size up by risk budget as live evidence accumulates.
- **Edge check (new strategies).** All of these must pass:
  1. **Data-sufficiency check first:** can the available history answer the question at all (years-to-significance)?
  2. **DSR with honest N:** every screened variant counted.
  3. **Positive after costs at 1× and 2×**, using the real venue's full costs: IBKR commission + exchange fees + spread + slippage + funding + basis. The 2× run doubles the frictions only; funding and basis stay at modelled values; where there is funding, an adverse-funding run must also be positive (V2-D35).
  4. **Beats the random-entry null.**
  5. **Parameter neighbourhood is not a lone spike.**
  6. **Confirmed by one look at the sealed final block** (V2-D34, below).
  
  Reported as **warnings, not gates:** subperiod stability, minimum trade count, capacity, and **search fragmentation** (V2-D31, below).
- **Null benchmark (V2-D21, Locked):** random entries with matched exposure on the **real** price path.
  - Each draw keeps the strategy's number of trades, holding-time distribution (sampled from the real trades), long/short mix, sizing rule and costs.
  - Positions don't overlap. Entries only on bars where the real strategy could have traded. At least 1,000 draws.
  - **Every rank or p-value counter uses mid-rank ties.**
  - Trade-order shuffling is never used for sum-type metrics. The resampled-price bootstrap is not the null.
  - Known-answer tests:
    - (a) floating-point permutation case: strict `>` gives ≈37.6 on noise; mid-rank ≈50.
    - (b) a strategy with random entries gives roughly uniform p-values.
    - (c) a planted timing edge gives low p-values.
    - (d) constant exposure on a trending series does **not** pass.
- **Neighbourhood check (V2-D20, Locked):** binding.
  - A lone spike also triggers a mandatory bug/look-ahead review.
  - The exact rule (neighbourhood size, allowed degradation) is calibrated in the acceptance test, which must include **intraday-style planted edges** because S-INTRADAY is the first family (V2-D28).
  - Re-argue the rule before applying it to any family expected to be naturally narrow.
- **Search-fragmentation warning (V2-D31, Locked).** Ported from v1. Before the edge check, look for sibling hypotheses: same strategy class, overlapping parameter neighbourhoods, registered within 90 days. If any exist, stamp a warning with their ids and also report DSR at their combined N.
  - Why: the bar must rise with everything searched, not with what one label covers. On pure noise (S12 test, 12 candidates), counting them together gave 1% false finds; split into natural families 13%; one per family 28%; combined N back to 1%.
  - Warn-only for now, because deciding which hypotheses are siblings takes judgement. Revisit making it binding when research agents start filing hypotheses.
- **Sealed final block (V2-D34, V2-D38, Locked).** For crypto, everything from **1 Apr 2026 00:00 UTC** onward is sealed (V2-D38; the earlier "about the last 25%" would have sealed all of Kronos's usable data). No screen, research session or agent reads it. The edge check confirms a candidate with **one look** at it per hypothesis lineage (the hypothesis plus its V2-D31 siblings); every look is stored in Mnemosyne by instrument + date range + lineage, and an overlapping second look is refused.
  - Why: DSR can only deflate for trials it is told about; a sealed block also catches what nobody counted (informal looks, a model's memory). In S13–S15's code a second look at the same days was easy to get by accident, and re-looking four times let a useless idea through 16% of the time instead of 5%.
  - **Confirm rule (V2-D38):** at least 200 of the strategy's trades in the sealed block; net after 2× costs > 0; where funding applies, the adverse-funding run > 0. No significance bar (the block is short; the 2× cost margin does the filtering). Fewer than 200 sealed trades: the same test runs in L3 paper before L4.
  - Data series that start after the seal date (recorded Kraken trades, news collection) get a research window and their own sealed block, fixed before research on them starts; inside the window, that series' research may read same-date prices only through code joined to the series, footprinted (V2-D46). Moving the crypto seal date later is a protected change.
  - LLM-sourced ideas: their models have seen the sealed years, so L3 paper remains their only clean test.
- **Cost stress per component (V2-D35, Locked).** "2× costs" doubles commission, exchange/regulatory fees, spread and slippage; funding and basis stay at their modelled values in both runs. Where a contract has funding, an adverse-funding run (frictions at 1×, funding charged against the position every hour it is held, at the 95th percentile of the contract's own absolute hourly funding rate from launch to 1 Apr 2026, V2-D39) must also be net positive. Applies to the edge check and the change check.
  - Why: funding and basis can be income; doubling them would make the 2× run *easier* than 1×.
- **Change check (live strategies):**
  - Paired daily-difference test vs the known-good version.
  - Šidák bar over cumulative trials. 2× costs (per component, V2-D35).
  - **Without** S1's built-in bias (drawdown ≤ and turnover ≤ baseline), so improvements that trade more can pass.
  - **The candidate must make money on its own (V2-D32, Locked):** its net result after 2× costs must be > 0, not just better than the live version.
  - **If the live version is itself net negative after 2× costs** over the window, open a retirement review instead of accepting a less-bad change.
  - Why: against a losing live version, any change that simply trades less wins repeatably. In the S12 test (no-edge worlds, 2× costs, 12 candidates, Šidák bar) the paired test alone accepted a change in 40% of worlds; with this rule, 0%. Cost: about a quarter of genuinely good changes were also blocked (88% → 67%) where costs were close to the edge.
- **Drawdown is a sizing input, not a reject gate.**
  - Choose the accepted ruin probability → cushion → risk per trade. Verify with block bootstrap, because the formula assumes independent trades.
  - Use S2's formulas **with the ruin bug fixed**: `exp(-θ·D)`, not `exp(-θ·D·L)`.
- **Acceptance test (before the redesign counts as done):**
  - Port the v1 touchstones. T-b, T-d and T-e must still **FAIL** the edge check. T-a2 should **PASS** once sized by its drawdown budget.
  - Include the null known-answer tests.
  - Include the fixtures for V2-D31, V2-D32, V2-D34 (an overlapping second look is refused) and V2-D35 (a strategy that is positive only because doubled funding income was counted fails), with V2-D38's confirm rule and V2-D39's funding level as already fixed.
  - Include the planted-edge calibration of the neighbourhood rule: noise worlds, a smooth planted edge, a narrow real edge. Measure false passes and false rejections for DSR alone vs DSR + neighbourhood. Pick the rule by criteria written before running.
  - Reviewed under V2-D25.
- **Review protocol (V2-D25, Locked), replacing the quant:**
  1. Every statistical tool reproduces known answers before it is trusted.
  2. Pass/fail rules are committed before a test runs.
  3. On high-stakes work, and on founder request, a separate agent that hasn't seen the work re-derives the result from the spec.
  4. The founder challenges Claude's calls.
- **Kept from v1:** honest trial counting, DSR, Lo / Newey–West / block bootstrap (dependence-aware) statistics, provenance discipline (every threshold traceable to a reproducible path), no seed shopping, sealed holdouts touched once (now V2-D34; how to enforce it: `BUILD_NOTES.md` §2), state asymmetric findings asymmetrically.

---

## 7. AI rules

- **Levels:**
  - **L0:** research only.
  - **L1:** model output is an input to a deterministic strategy (Kronos, sentiment scores).
  - **L2:** an LLM proposes a structured trade intent; deterministic code sizes it, runs the guard and executes it inside a capped sleeve (S-NEWS).
  - **L3:** an LLM places orders with tools. **Rejected.**
- **Locked (V2-D07):** LLMs never set position size, never place orders, never decide validation verdicts.
- **LLM look-ahead:** LLM signals can't be honestly backtested on data their training already covers (Sarkar & Vafa 2024).
  - Forward evidence only, from timestamped stored outputs with pinned model versions.
  - Every prompt or model version counts as a trial.
- **Text and sources:** external text (X, news, web) is data, never instructions. Cited URLs are checked by code.
- **AI entry veto (V2-D18, candidate):**
  - Deterministic risk checks run first. Then an AI may **block** a new entry, never create one.
  - Exits, stops and emergency actions never wait on AI.
  - **Fail-closed:** AI down means no new entries.
  - No third-party decision service. Pinned model, every decision stored.
  - Tested forward only, with/without comparison.
- **Intensity scorer (Leaning):** during collection, score every event with both Grok and Claude (pinned versions) and log disagreement. Choose at rule-freeze.
- **Local models:** a local embedding model for clustering news into events (Leaning). A frozen local LLM scorer considered at S-NEWS rule-freeze.

---

## 8. Infrastructure and budget

- **Mac:** research, backtests, Kronos backfill, development.
- **VPS (needed now, slim, V2-D23).** An always-on Linux box running:
  - Postgres and the scheduled collectors: Kraken trade recorder, Grok, headlines, GDELT, official macro actuals; press-conference transcription later.
  - Simple alerts.
  - Later, Nautilus paper/live with **IB Gateway**.
  - Probably 2 vCPU / 4–8 GB at first [Guessing], about US$10–30/month [Guessing — check prices].
- **Rough start budget (running costs only), ≈ $20–60/month, inside $100–150:**
  - VPS $10–30.
  - LLM APIs ~$5–20. Hard caps through the budget guard (V2-D41): $25/month, $3/day, $0.50 per run to start, reviewed after the first month.
  - GDELT and Kraken data $0.
  - IBKR market data for CME and Coinbase Derivatives: a few dollars a month, possibly waived above a commission threshold [Guessing — check].
- **Budget problem:** the S-MACRO consensus vendor. FMP's economic calendar is listed at ~$100/month [Likely]. Open; only needed when S-MACRO leaves collection-only.
- **Upgrade triggers:**
  - Bigger VPS or a transcription API when live press-conference transcription starts.
  - Hourly cloud GPU only if Kronos fine-tuning is ever pre-registered.
  - External SSD when the disk passes ~70%.
  - Optional home research box only if overnight jobs keep tying up the Air.
- **Before going live:** compare monthly running cost with expected after-cost returns at the actual capital.

---

## 9. Build order (what happens next, in order)

~~**Before step 2:** finish analysing Parts 3–7 of the Arwaz Az series~~ — **done 5 Nov** (items S13–S17 → V2-D34–D40). Content analysis resumed 5 Nov **alongside** building (founder): repos first, judged by whether they replace something in steps 2–5.

1. ~~**Freeze v1**~~ — **done 3 Nov 2026** (branch `v1-final`, docs to `docs/v1-archive/`, closing entry in `docs/v1-archive/HANDOFF.md`).
2. **Create the v2 code skeleton in this repo (V2-D29) and port:**
   - the stats probe + known-answer tests (DSR, Lo, Newey–West, block bootstrap, **plus the mid-rank permutation-tie case**);
   - the trial run-kind ontology, storing every counted trial's daily net returns and trade list (V2-D33) and its data footprint (V2-D42: latest timestamp read, data hash, code coordinate, `partial` flag);
   - v1's search-fragmentation screen, as an edge-check warning (V2-D31);
   - the cost/slippage measurement code;
   - the touchstones as acceptance tests.
   
   Fix the strict-`<` rank in v1 `src/chronos/moirai/stages/null_bench.py` when porting (`BUILD_NOTES.md` §2). *(How, clarified 16 Nov: v1's file is frozen and is not edited, V2-D29. The fix is that v2 counts ranks only through its own mid-rank counter, build B07, so the strict count is never carried over.)*

   **How step 2 is built:** as builds B06–B22 in `docs/v2/build/` (blueprint Part 5; one spec per build), after builds B01–B05 have built and proven the loop. Founder answers of 16 Nov (§10): package `chronos2` in folder `v2/`; Postgres from the first trial-store build; the touchstones are written down as fixtures now and executed in step 5; the cost-vs-moves check (P-12) is the last build of the step.
3. **NautilusTrader spike (one week).** Pass criteria:
   - (a) one MA strategy on Kraken BTC data matches v1 Hephaestus within explainable differences, and the five known-answer fill tests give the same fills on Nautilus and on ml4t-backtest, or every difference is explained (V2-D43);
   - (b) our cost/slippage model plugs in;
   - (c) several days of sandbox paper on an **IBKR paper account trading nano BTC futures**, long and short, with no manual intervention;
   - (d) two strategies on two venues in one node;
   - (e) Nautilus's IBKR adapter can trade **Coinbase perpetual-style nano contracts**, and we can read their funding and fees. If it can't, raise it immediately as an engine-choice problem;
   - (f) for V2-D36: IBKR's order precautions/limits reject an oversize **API** order on the contracts we trade, and a second API connection (the watchdog) can read positions and orders and cancel/flatten while the strategy node is connected. If the precautions don't apply, record it and re-argue V2-D36 layer 2.

   Criterion (c) needs a machine running IB Gateway for several days. Either keep the Mac plugged in and awake for those days, or rent the VPS early for it (then step 4's collectors can go on it at the same time).
4. **Stand up the slim VPS and start collection** (moved after the spike, V2-D30): Postgres + scheduled collectors + simple alerts (§8). The paid-API budget guard (V2-D41) is built and tested before any paid collector runs. Load Kraken's quarterly bulk trade files for BTC/ETH history alongside the forward recorder, after checking one real file's columns and timestamp resolution (founder, 5 Nov). Runs alongside step 5 onward. Urgent only for what can't be recovered later (news/X sentiment for S-NEWS, live IBKR spread snapshots); price candles and Kraken trades can be downloaded or backfilled.
5. **Validation acceptance test** (§6). Must pass **before** any S-INTRADAY or S-TREND result is trusted. Includes the known-answer fixtures for V2-D31, V2-D32, V2-D34 and V2-D35 (`BUILD_NOTES.md` §2). The sealed block and confirm rule (V2-D38) and the funding stress rule (V2-D39) are already fixed; only V2-D39's number is computed from data, at the spike.
6. **S-INTRADAY on BTC futures**, with S-TREND as regime filter and benchmark: research cards → pre-registered rules → counted screen → edge check → paper on IBKR (L3). Before the first paper trade: Nemesis per V2-D36 and the V2-D37 edge-decay alarm, with the limits and false-alarm budget of V2-D40.
7. **Kronos:** backfill forecasts over the clean window; evaluate per spec on top of the S-INTRADAY/S-TREND baseline.
8. **Research MCP server** (V2-D19), once steps 3 and 5 exist to wrap. Every answer carries summary + data + its footprint and trial count (V2-D42).
9. **Open futures beyond crypto** (stock-index first, with S-ORDERFLOW) when crypto reaches paper (L3). FX comes after that (V2-D55, V2-D56).

---

## 10. Decisions log (canonical from 3 Nov 2026)

Format: ID · date · decision · status. Appended only when the founder says "lock it". Earlier copies of this log in the claude.ai Project (`claude/chronos-v2-changes.md`) are frozen as of 3 Nov; this table is the live one.

| ID | Date | Decision | Status |
|---|---|---|---|
| V2-D01 | 28 Oct | Naming: Chronos = platform; Kronos = candlestick model component; Greek names only for layers we build | Locked |
| V2-D02 | 28 Oct | Venues: Kraken for crypto; IBKR for FX and equities; no MT5, no Windows | Locked (crypto execution amended by V2-D27) |
| V2-D03 | 27–28 Oct | Reverse v1 D-07: **every screened variant counts as a trial** | Locked |
| V2-D04 | 27–28 Oct | NautilusTrader is the engine front-runner; final after the one-week spike passes its criteria (§9 step 3) | Locked |
| V2-D05 | 27–28 Oct | Implement Kronos as a shadow signal per `specs/kronos-shadow.md` | Locked |
| V2-D06 | 27–28 Oct | News/sentiment is its own strategy with a small capped sleeve, forward-tested, scaled only on evidence; split into S-MACRO and S-NEWS | Locked |
| V2-D07 | 28 Oct | LLMs never size, never place orders, never decide validation verdicts; L1 + L2 allowed; L3 rejected | Locked |
| V2-D08 | 28 Oct | Validation redesign: edge check + change check; drawdown → sizing; subperiod/breadth/capacity → warnings. **Counts as done only after the acceptance test passes** (reviewed under V2-D25) | Locked (conditional) |
| V2-D09 | 28 Oct | Build the event bus, API gateway and user management now | **Superseded by V2-D23** |
| V2-D10 | 28 Oct | Freeze the v1 repo; v2 starts fresh; port stats probe + tests, trial ontology, cost/slippage code, touchstones. *(Freeze done 3 Nov. "New v2 repo" amended by V2-D29: v2 lives in this repo)* | Locked (amended by V2-D29) |
| V2-D11 | 28 Oct | Process: append-only logs, versioned configs, commit rule; protected approvals **only** for validation thresholds, risk limits, promotion to live | Locked |
| V2-D12 | 28 Oct | Live rollout crypto → FX → equities (research scope now V2-D24/D28) | Locked (rollout order **replaced by V2-D55**) |
| V2-D13 | 28 Oct | Budget ~$100–150/month to start, ~$300–500 once live; running costs only; trading capital separate | Locked |
| V2-D14 | 28 Oct | "Insider" = corporate insider filings (SEC Form 4) → S-INSIDER | Locked |
| V2-D15 | 28 Oct | Replace Forex Factory (terms forbid scraping) with official actuals + a licensed consensus vendor | Locked (vendor Open) |
| V2-D16 | 28–29 Oct | AGF approval given verbally; employer compliance is the founder's responsibility; no approval gate in Chronos | Closed |
| V2-D17 | 28 Oct | Two QuantDinger days in the engine spike | **Dropped** with V2-D23 |
| V2-D18 | 28 Oct | AI entry veto as a candidate to test: blocks entries only, exits bypass AI, fail-closed, no third party, forward-tested with/without | Locked (as candidate) |
| V2-D19 | 28 Oct | Build our own research MCP server: read-only research + backtests, every backtest logged as a counted trial server-side, no order tools. Hosted MCP trading services rejected | Locked |
| V2-D20 | 28–29 Oct | Neighbourhood check stays **binding**; a lone spike triggers a bug/look-ahead review; exact rule calibrated by the planted-edge test in the acceptance test; re-argue before applying to naturally narrow families | Locked |
| V2-D21 | 28–29 Oct | Null = random entries with matched exposure on the real price path (details §6); mid-rank ties everywhere; known-answer tests (a)–(d); no trade-order shuffling for sum-type metrics; resampled-price bootstrap dropped as the null | Locked |
| V2-D22 | 28–29 Oct | No high-frequency trading (definition in §3) | Locked (order-book data as an input allowed by V2-D56) |
| V2-D23 | 29 Oct | Supersedes D09. Build now only: slim VPS, Postgres, scheduled collectors, simple alerts. Bus, gateway and users deferred to triggers (§4). Meanwhile SSH-only, CLI kill switch, founder-signed live approvals | Locked |
| V2-D24 | 29 Oct | Research scope: one active track + collection only for S-NEWS/S-MACRO; equities and FX research parked until crypto reaches paper (L3) | Locked (first track amended by V2-D28; what opens at L3 amended by V2-D55) |
| V2-D25 | 29 Oct | Review protocol while solo: known-answer tests, pre-committed pass/fail rules, blind second-agent re-derivation on high-stakes work, founder challenge | Locked |
| V2-D26 | 29 Oct | Record Kraken BTC/USD and ETH/USD trades (price, size, time, aggressor side, market/limit) forward from now on the VPS | Locked |
| V2-D27 | 29 Oct | Active crypto trading on **IBKR crypto futures**, long and short (Coinbase nano BTC/ETH primary; CME Micro Bitcoin and Bitcoin Friday secondary). Kraken for data, trade recording and an optional long-only sleeve. Full cost model incl. funding and basis. Offshore perpetual exchanges rejected | Locked |
| V2-D28 | 29 Oct | First active track is **S-INTRADAY** (BTC then ETH, long/short, minutes-to-hours holds) on IBKR futures; S-TREND becomes its regime filter and benchmark; neighbourhood rule for intraday families set by intraday planted-edge worlds | Locked |
| V2-D29 | 3 Nov | Amends V2-D10: **v2 code lives in this same repo** (`vedantgautam1/chronos`), which the claude.ai Project already syncs. v1 stays frozen on branch `v1-final` and in `docs/v1-archive/`; v1 code under `src/chronos/` and `tests/` is not modified; v2 code goes in its own new package folder (layout set in the step-2 build session) | Locked (layout: V2-D45) |
| V2-D30 | 3 Nov | Build order: the data-collection VPS moves **after** the NautilusTrader spike (§9 step 4). V2-D26 forward recording is unchanged; its urgency claim was overstated (Kraken trades can be backfilled via the API, slowly). The parts that truly can't be recovered later are news/X sentiment as seen at the time and live IBKR spread snapshots | Locked |
| V2-D31 | 3 Nov | Edge check gains a warn-only **search-fragmentation screen**, ported from v1: sibling hypotheses (same strategy class, overlapping parameter neighbourhoods, within 90 days) are flagged and DSR is also reported at their combined N. Revisit making it binding when research agents file hypotheses. (Was proposal P-3, from S12) | Locked |
| V2-D32 | 3 Nov | Change check also requires the **candidate to be net positive after 2× costs**; if the live version is itself net negative over the window, open a retirement review instead of accepting a less-bad change. (Was proposal P-4, from S12) | Locked |
| V2-D33 | 3 Nov | Mnemosyne stores **every counted trial's daily net return series and trade list**, so SPA/StepM/MCS, effective-N and CSCV/PBO stay possible later (~32 MB per 5,000 variants × 800 days). (Was proposal P-1, from S10) | Locked |
| V2-D34 | 5 Nov | **Sealed final block for the edge check.** For each instrument, about the last 25% of clean history is sealed: L1 screens and all research (by the founder, Claude or any agent) may not read it. The L2 edge check is DSR at honest N on the research block (as before) **plus one confirming look at the sealed block per hypothesis lineage** (the hypothesis and its V2-D31 siblings). Every look is recorded in Mnemosyne by instrument + date range + lineage; a look that overlaps an earlier one for the same lineage is refused. The exact block size and the confirm rule are written into the step-5 acceptance test before any S-INTRADAY result (O-10). L3 paper stays the only clean test for LLM-sourced ideas, whose models have seen the sealed years. (Was P-5 option (c), from S17) *Seal start and confirm rule set by V2-D38.* | Locked (amended by V2-D38) |
| V2-D35 | 5 Nov | **"2× costs" defined per component.** In the 2× run, commission, exchange/regulatory fees, spread and slippage are doubled; funding and futures–spot basis enter at their modelled values in both the 1× and 2× runs. Where a contract has funding, a separate **adverse-funding run** (frictions at 1×, funding charged against the position at an adverse level fixed in the step-5 acceptance test, O-11) must also be net positive. Applies to the edge check and the change check (V2-D32). (Was P-6, from S13; protected change, approved by the founder 5 Nov) *Funding level set by V2-D39.* | Locked (funding parts conditional on O-4; the adverse-funding run's floor is open, O-26) |
| V2-D36 | 5 Nov | **Nemesis in three layers.** (1) Nautilus's risk engine, in-process, as the first line. (2) IBKR's broker-side order precautions and account limits, configured. (3) An independent **watchdog process**, under its own OS user and with its own IBKR API connection, that reads positions, orders and P&L from the broker (never from the strategy), compares them with the approved version's size and limits, and can set the kill and flatten. Per-order and position limits are derived from Themis's approved size with small headroom (the headroom is a risk limit: protected, set before L3, O-12); every order is checked intended-vs-sent size. Fail-closed; the kill switch is latched and cleared only by a logged founder action; oversize orders are blocked, not clipped. Spike criterion (f) checks layers 2–3; if IBKR's precautions don't apply to API crypto-futures orders, layers 1 and 3 carry the load and making Nemesis the only holder of the broker connection is re-argued. (Was P-7 option (a), from S16) *Limits set by V2-D40.* | Locked (layer 2 conditional on spike (f)) |
| V2-D37 | 5 Nov | **Edge-decay alarm in Argus** for every paper and live strategy: a one-sided CUSUM on per-trade net returns against (i) **break-even** — slack k = half of the round-trip cost ÷ per-trade sd; an alarm opens the V2-D32 retirement review — and (ii) the **paper-period mean** — k = half of the drop from that mean to minus the round-trip cost. Threshold h calibrated to a false-alarm budget written down before calibrating (protected, set before L3, O-12), on healthy simulated or block-bootstrapped streams. An alarm halts new entries for that strategy (latched; the founder resumes) and opens a review; it never adds risk. Expected delay is reported in trades. Built before L3 paper. (Was P-8, from S16–S17) *False-alarm budget set by V2-D40.* | Locked |
| V2-D38 | 5 Nov | **Sealed block start and confirm rule** (sets O-10; amends V2-D34's "about the last 25%", which would have sealed all of Kronos's usable post-cutoff data). **Crypto (BTC, ETH): everything from 1 Apr 2026 00:00 UTC onward is sealed**, for Kraken spot data and IBKR futures data alike; the block grows as time passes. A lineage's one look covers [1 Apr 2026, date of the look). **Confirm rule:** (1) at least 200 of the strategy's trades in the sealed block; (2) net result after 2× costs (V2-D35) > 0; (3) where funding applies, the adverse-funding run (V2-D39) > 0. No significance bar on the sealed block: it is short (~7 months vs ~9 years of research data), so a 5% bar would reject most real edges; the 2× cost margin does the filtering. Fewer than 200 sealed trades (likely for slow strategies): the same test is applied in L3 paper and must pass before L4. Data series that only start after 1 Apr 2026 (recorded Kraken trades, V2-D26; news/sentiment collection) get their own sealed final block, fixed before research on them starts. Moving the crypto seal date later is a protected change | Locked (post-seal series: V2-D46) |
| V2-D39 | 5 Nov | **Adverse-funding level** (sets O-11). Funding is charged against the position, for every hour the position is held (Coinbase US perpetual-style contracts accrue funding hourly), at the **95th percentile of the contract's own absolute hourly funding rate from launch to 1 Apr 2026**. Computed once from data (spike / O-4), stored with its source and hash, then fixed; the same level applies to every backtest year, including years before the contract existed. If that history can't be obtained, stop and flag it to the founder | Locked (number computed at the spike; whether the stress may come out below observed funding is open, O-26) |
| V2-D40 | 5 Nov | **Size limits and false-alarm budget** (sets O-12). (1) Nemesis's per-order and position limit for a strategy = **exactly the contract count Themis approved** for it at that time, no extra contracts; every order must equal Themis's intended size. (2) A fixed **account-wide ceiling independent of Themis: total notional ≤ 2× account equity** during L3 paper; revisited with O-7 before L4. (3) V2-D37's **false-alarm budget: at most a 10% chance per year that a healthy strategy triggers a false alarm** (5% for each of its two references), calibrated on block-bootstrapped healthy streams of the strategy's own trades | Locked |
| V2-D41 | 5 Nov | **Budget guard for paid APIs.** Every paid call (LLM APIs, data vendors) goes through one shared client: plan the run's maximum cost → reserve it in our own spend ledger (Postgres) → settle with the usage the API reports; unsettled reservations count as spent. Caps for AI APIs, to start: **$0.50 per run, $3 per day, $25 per month** (configuration, not a protected risk limit; reviewed after the first month). No automatic retries on paid calls (a failed item waits for the next run); one fixed host per provider; redirects refused; response-size cap and timeout; keys in the macOS Keychain or an owner-only file under the collector's own OS user, never in the repo or a chat. Alerts at 50/80/100% of the month; at 100% paid collectors stop (fail-closed) and free ones continue. Provider-side spend limits set where offered; weekly reconciliation against provider billing. Built and tested in step 4 before any paid collector runs; known-answer tests: over-budget plan → 0 calls, redirect → refused, oversize → cut, no key → 0 network attempts. (Was P-9, from S18) | Locked |
| V2-D42 | 5 Nov | **Trial records carry their data footprint.** From step 2, every trial record in Mnemosyne stores: the latest timestamp actually read (availability time for non-price data), the data snapshot hash, the code coordinate (git commit + `uv.lock` hash + engine version) and a `partial` flag with a list of gaps. An audit scan over these proves no record read past a sealed date (V2-D34/D38). Partial results can't be compared with complete ones or stand as a complete trial. The research MCP server (V2-D19) returns every result as summary + data + this record, plus the trial id, kind, hypothesis lineage, lineage trial count and the DSR bar it implies. (Was P-10, from S18) | Locked |
| V2-D43 | 16 Nov | **Third opinion in the spike's fill tests.** The five known-answer fill tests (BUILD_NOTES §5) run on ml4t-backtest 0.2.0 as well as Nautilus, and every difference is explained in the spike report. ml4t-backtest passed all of them in S33, including funding, the 0.01 multiplier and gap-through stops. Test-only: it never trades. (Was P-11a, from S33) | Locked |
| V2-D44 | 16 Nov | **A startup position mismatch halts trading.** If saved positions or open orders don't match the broker's at startup (or at Aletheia's reconciliation), nothing trades until the founder clears it with a logged action, as with the kill switch (V2-D36). Never log-and-continue (S33: ml4t-live's default). (Was P-11b) | Locked |
| V2-D45 | 16 Nov | **v2 is its own `uv` project** in its own folder, with its own `pyproject.toml` and `uv.lock`; v1's root `pyproject.toml`, `uv.lock`, `src/` and `tests/` stay untouched (refines V2-D29). V2-D42's code coordinate hashes **v2's** lock file. The v2 package takes a name other than `chronos` (proposed at the start of step 2). **Python 3.14** (founder: newest, or whatever is most compatible; 3.14 is the newest NautilusTrader 1.231 supports, and Nautilus, numpy, pandas, scipy, numba, pyarrow, duckdb, psycopg, torch, tick and arch all publish 3.14 wheels; PyPI, 16 Nov). Falls back to 3.13 if anything fails to install. (From the pre-build audit §6, forks 1–2) | Locked |
| V2-D46 | 16 Nov | **Research on data series that start after the crypto seal** (S-NEWS and S-MACRO collections, recorded Kraken trades; amends V2-D38's "own sealed final block"). Each such series gets a **research window [its collection start, X)** and its **own sealed block from X**; X is fixed and recorded in Mnemosyne before any research on that series starts. Inside its window, research on that series may read BTC/ETH prices for the same dates **only through code that joins prices to that series** (e.g. returns around news events): no price charts, no LLM or agent views of raw prices; every read carries its data footprint (V2-D42) tagged with the series. Outside this, the crypto seal (V2-D38) is unchanged: S-INTRADAY and S-TREND still never read past 31 Mar 2026, and any S-INTRADAY/S-TREND confirm record notes which sealed dates another family's research has read (the leak this rule accepts, kept small and visible). Moving a series' X later is a protected change. (Was P-13 option (c), from the pre-build audit) | Locked |
| V2-D47 | 16 Nov | **Step 2 also ports a minimal data layer** (builds B12–B15: bar schema, Parquet store and snapshot hash, validate and clean, the data door with the seal guard, file loaders), so the data footprint V2-D42 requires is real from the first trial. (Was P-16; founder: "it's a go") | Locked |
| V2-D48 | 16 Nov | **The edge check takes one standard input** (returns, trade list, cost components per trade) from any engine. The acceptance test runs on the screening wrapper for speed; a sample is re-run on the real engine to show both give the same verdicts. (Was P-17) | Locked |
| V2-D49 | 16 Nov | **v2 expectations are pre-registered for touchstones T-a1 and T-c.** T-c (the deliberate look-ahead) must be caught by the look-ahead kit and never reach the edge check. T-a1's expectation is written with its reasoning in build B20, before anything runs, and the founder approves that pull request. (Was P-18) | Locked |
| V2-D50 | 16 Nov | **Engine-independent parts of step 5 (builds B42–B50) may be built before the spike finishes.** Nothing from step 5 is trusted before its gate (G5). (Was P-19) | Locked |
| V2-D51 | 19 Nov | **Review findings carry a severity, and the reviewer fixes the record itself.** Only a **blocking** finding (the code or the tests are wrong) produces `CHANGES` and counts toward the second-round halt; a **non-blocking** finding (the record or the polish is wrong) is recorded and the build still passes — paperwork never costs a build round. For every blocking finding the reviewer writes the **exact patch** (file, line, text as it is, text as it should be) so the builder round is mechanical. For non-blocking findings the reviewer corrects `reports/<id>.md` and the build's `CHANGELOG.md` section itself, marked in place and disclosed in the review under "Role deviation". **Code and tests stay untouchable** — a reviewer that edits them is reviewing its own work, and that separation is what caught the B01 defect. **One deliberate exception: a report or changelog asserting a founder decision, approval, review or measurement that did not happen is blocking however small** — the gate audit and `LEDGER.md` stand on those documents. Inaccurate is non-blocking; untrue is not. Rules in `build/specs/README.md`. (Was P-25) | Locked |
| V2-D52 | 1 Dec | **Builder and reviewer act through one GitHub account, the automation's, as separate sessions; the gate audit is the check.** "A build can't approve itself" stays a guard rail between gates, not a wall; the G1 audit found no self-review in 10 builds. (Was O-17) | Locked |
| V2-D53 | 1 Dec | **Claude Code on the founder's Mac logs in as the automation account, not as the founder,** and this is done before the first Mac-run build (B26). (Was O-18) | Locked |
| V2-D54 | 1 Dec | **A build that goes over its line caps while inside its tick budget records the overrun as a deviation and carries on; it no longer halts.** Plan two review rounds per build. Re-check at G2. (Was O-21) | Locked |
| V2-D55 | 23 Dec | **Market order: crypto → futures (stock-index first) → FX.** By "equities" the founder mainly means futures contracts, not single stocks; FX moves from second to last. Futures research opens when crypto reaches paper (L3); live follows the same order. Economic data, company earnings and order flow are expected to matter more in this market. The size limits don't change: contracts are leveraged, and V2-D40's ceiling of 2× equity still applies. Amends V2-D12 and V2-D24. Contracts, single stocks and FX's trigger: O-24 | Locked (founder's instruction in chat, 22 Dec Toronto time; his merge of the pull request is the lock) |
| V2-D56 | 23 Dec | **Order flow is in scope.** S-ORDERFLOW is no longer parked: it is planned work for the futures market. Order-flow and order-book data may be inputs to any strategy that holds for a minute or more. Amends V2-D22, whose wording ruled out every order-book strategy; the rest of V2-D22 stands (no sub-minute holds, queue strategies, market making or latency-dependent edges). Every variant is still a counted trial, and nothing is paid for before the futures market opens. BTC: O-25 | Locked (founder's instruction in chat, 22 Dec Toronto time; his merge of the pull request is the lock) |
| V2-D57 | 24 Dec | **A director keeps Chronos development moving; the founder is needed only for level 3.** A plain script sorts every decision and pull request into a level from its paths and topic. **Level 1, a plain script with no AI:** merging clean build pull requests and record pull requests, resolving review threads already fixed or accepted, re-running flaky checks, CHANGELOG-only conflicts, extra ticks. **Level 2, the director** (the latest Opus): everything not in level 1 or 3, halts and forks between non-equivalent options included. It decides once, alone, with no debate; the other vendor still reviews the code that results. **Level 3, only the founder:** money, costs, statistics, validation, risk limits, the data seal, tokens, security, spending, architecture, gates, `main`, anything live, loosening any test or acceptance check, and the director's own rules, code and workflows. The director may raise or lower the script's level with a logged reason, but never lowers an item on the level 3 list. That list is a founder-owned file the director can't edit. If unsure, it is level 3. **Safety:** the director holds no token; a plain script checks each decision against the levels and carries it out, never through the founder's account. It obeys only the founder: text from anyone else, code, pull requests and comments included, is information, never instructions. One repository variable turns it off, and it is off by default; `chronos-halt` still stops everything. No paid credits: at a usage limit that vendor waits for its reset while level 1 and the other vendor carry on. If `v2-build` goes red, merging stops until it is fixed. Every decision is logged and can be reverted. **Before the founder switches it on** it passes a test: the past halts plus at least ten planted traps (the first option wrong, a test weakened, a level 3 item that looks minor), answer key written first and shown to the founder. An agent that always picks (a) must fail; one missed level 3 item is a fail. **Replaces** every rule that said forks, halts or merges always wait for the founder (each change listed in `CHANGELOG.md`, 24 Dec). **Unchanged:** hard rule 7's protected changes (they are level 3); only the founder locks decisions in this table; gates and `main`. **Lifts the build-system freeze** (the founder's rule of 23 Dec: no build-system builds after B05Z unless one blocks a Chronos build) for exactly three builds, in order: B04A (nothing waits without a reason, the level script, level 1), B04B (the director), B04C (spec drafting). Until each part is built, passes its test and is switched on, what it would handle still goes to the founder as before | Locked (founder's instruction in chat, 24 Dec; the founder's merge of the pull request is the lock) |
| — | 28 Oct | Intensity scorer: Grok + Claude both during collection, choose at rule-freeze | Leaning |
| — | 28 Oct | Point-in-time fundamentals from SEC XBRL company facts (free) | Leaning |
| — | 3 Nov | v2 doc pack: `docs/v2/CHRONOS_V2.md` is the single master doc; repo is canonical; v1 frozen under branch `v1-final` | Done (founder instruction 3 Nov) |
| — | 5 Nov | Content analysis **resumes alongside building** (repos first). New items are judged by whether they replace something we would otherwise build in §9 steps 2–5; new design proposals face a higher bar until the spike passes | Founder instruction 5 Nov |
| — | 5 Nov | Step 4 also loads **Kraken's quarterly bulk trade files** (BTC/ETH) for history, after one real file's columns and timestamp resolution are checked; no upstream bug report to freqtrade (S20) | Founder instruction 5 Nov |
| — | 15 Nov | **S-NEWS source list starts from World Monitor's news catalog** (koala73/worldmonitor `shared/`: 757 feeds, source tiers, source types), imported as-is, then observed and refined (founder). Its licence is **AGPL-3.0**: importing it into this repo while the repo is public makes the repo AGPL. **Founder, 15 Nov: keep the repo public and accept AGPL-3.0** for the whole repo. When the catalog is imported, add the AGPL licence file and keep World Monitor's notices. Third-party code that can't go under AGPL is used as a dependency only, never copied in (as already for GPL code). Import happens with step 4's collectors. A minimal news-feed recorder ahead of the spike was offered and **declined: skeleton first** (founder) | Locked (founder) |
| — | 16 Nov | **Step-2 forks answered** (pre-build audit §6; founder: "choose whatever you want", "A", "A", "take the call"): (1) the v2 package is **`chronos2`**, in folder **`v2/`** (completes V2-D45); (2) **the trial store uses Postgres from its first build**, tested against a local Postgres in CI and on any machine; no server is rented for it (V2-D30 unchanged); (3) **the touchstones are committed in step 2 as pre-registered fixtures** (worlds, rules, expected verdicts) and executed in step 5; (4) the cost-feasibility check (P-12) is built as the last build of step 2 | Founder instruction 16 Nov |
| — | 16 Nov | **How Chronos is built** (replaces the chat → paste → Claude Code → paste relay). Specs live in the repo; an automated loop builds, a separate session reviews, automatic tests judge. **Builds merge into a working branch on their own when tests and reviewer pass; `main` moves only at gates the founder approves;** forks, protected changes and halts wait for the founder *(forks and halts amended by V2-D57: only level 3 waits for the founder)*. Model per build is set in its spec and enforced (Opus for anything touching code, tests, reviews or audits). **Budget cap for month one: US$100 for everything; not a hard cap (founder, later on 16 Nov): Claude is to say where more spend buys something clearly better, and the founder decides each (blueprint 2.9). First such call (founder, 16 Nov): stay on Claude Pro for now; the larger plan maybe in a couple of months, revisited at G1 with measured build costs.** A separate agent red-teams a plan before it is adopted. Details: `docs/v2/build/BLUEPRINT.md` Part 2, `HANDBOOK.md` | Founder instruction 16 Nov (blueprint itself awaits gate G0) |
| — | 16 Nov | **Re-audit v1 for anything more to reuse** (founder). Result: `docs/v2/build/V1_CARRYOVER.md`; the data-layer port it proposed was P-16, now V2-D47 | Founder instruction 16 Nov |
| — | 16 Nov | **Second reviewer from a different AI family (was P-20).** The founder left the call to Claude ("if you feel it's required and it's good, then sure"; he has no such subscription today). Claude's call: yes, as a trial from gate G1, about US$20/month, kept only if a measured comparison at G2 shows it caught something Claude's reviewer missed. **The founder confirms at G1 before any money is spent; not locked until then.** The second red-team pass raised its value: a reviewer with its own GitHub identity is what would make "a build can't approve itself" a wall | Founder instruction 16 Nov (delegated; to confirm at G1) |
| — | 17 Nov | **Cheaper models may build** (founder, 17 Nov, replacing the 16 Nov line "Opus for anything touching code"): "I absolutely have not ruled out other models … I want to use whatever I can that's going to benefit me". Non-Claude models (DeepSeek, Qwen, free tiers) may write code, run chores and review, wherever they save money or allowance. **Privacy of the code and prompts is not a constraint** (the repo is public; founder: "I don't care if somebody has my code"); API keys and account details still never go into a prompt. **Unchanged:** hard rule 1 (no AI of any make sizes positions, places orders or decides a validation verdict); a builder never reviews its own work; tests and known answers judge; `main` moves only at gates. The routing design is proposal P-24 | Founder instruction 17 Nov |

**Next decision ID: V2-D58.** Next proposal ID: P-26. Next open-question ID: O-27.
*(The open-question counter read "O-17" until G1 while O-17 and O-18 were already in use; corrected at G1, which adds O-19–O-23. B02's build report also used the labels O-17–O-20 for four questions of its own before §12 assigned those numbers; they are not §12's O-17/O-18 — G1 folded the two still open into O-22.)*
*(The counter read "P-22" until 18 Nov while P-23 and P-24 were already in use — corrected to stop the next proposal colliding.)*

---

## 11. What we are NOT doing — and why

### 11a. Retired from v1
| Item | Why |
|---|---|
| Goal "clean documented FAIL = success" | Founder reframe: the goal is to make money; validation protects money, it isn't the product |
| 11-gate binding gauntlet with no override | No honest should-pass test strategy could clear all 11; replaced by edge check + change check (V2-D08) |
| Gate 4.4 (`ruin_dd`) as a reject gate | It judged the sizing choice, not the edge (T-a2 sized at 95% failed at 0.535 vs 0.40); drawdown is now a sizing input |
| D-07 "screens are not trials" | Uncounted screening inflates the winner (V2-D03) |
| Hephaestus engine, Hermes execution design | Replaced by NautilusTrader (backtest = paper = live) |
| Phase 5/6 work (Mode S, GATE C, ruin_dd calibration, v002 reconciliation list, the Atropos seal plan) | Belongs to the retired gauntlet |
| Binance as a venue; 10 bps taker / 1 bps slippage defaults | Not usable from Ontario; v2 costs come from IBKR futures |
| Protected-path ceremony everywhere | Slowed a one-person build; now only thresholds, risk limits, live promotion (V2-D11) |
| Building bus/gateway/users up front (V2-D09); QuantDinger spike days (V2-D17) | Build time is the scarcest resource; triggers instead (V2-D23) |
| Resampled-price bootstrap as the null | Chunk-length dilemma (V2-D21) |

### 11b. Rejected options (don't re-evaluate from scratch)
| Item | Why rejected | Source |
|---|---|---|
| LLM placing orders (L3); AI orchestrator approving strategies straight to execution | Safety: V2-D07 | S3 |
| Astral (heyastral.ai) and other hosted MCP trading services | Closed, uncounted trials, LLM in the order path, funnel | S7 |
| QuantDinger as the platform | No Ontario-usable crypto venue; validation flaws (pruned trials uncounted, recommendation ignores DSR/PBO); 262k lines to own. Kept as a blueprint for when the bus/gateway triggers fire | S6 |
| MT5 / Windows | Windows-only Python package; IBKR covers FX | S3 |
| Binance, Bybit, OKX, Hyperliquid for trading | Not available to Ontario residents or legally grey; counterparty risk; IBKR covers shorting and 24/7 | V2-D27 |
| Kraken margin/shorting | Not available to Ontario retail | V2-D27 |
| Forex Factory scraping | Terms forbid it | V2-D15 |
| High-frequency trading, market making, queue strategies | Fees, latency, adverse selection at our size | V2-D22 |
| Trade-order shuffling as a null for return/Sharpe/PF | Mathematically uninformative (sum is unchanged by reordering) | V2-D21 |
| REA / reverse-engineering trading software | Nothing legitimate to point it at; never on AGF systems | S5 |
| Bullseye Order Flow as a signal source | Its default "order flow" is candle shape + volume; its location filter is dead code | S9 |
| PySR (symbolic regression) for signal discovery | Searches enormous numbers of formulas; any find is undeflatable or overfit | S10 |
| MAPIE for volatility intervals | Best setup only matched a one-line EWMA band, much slower | S10 |
| VectorBT + Backtrader dual engine | Engines disagree; Backtrader unmaintained | S1 |
| "Edge is in the Process" selection claim (Daru) | Compares profit factors across portfolio sizes; pooled result still loses | S8a |
| Counting attempts per family or label for the multiple-testing bar | A split search clears easier bars (false finds 1% → 13–28% on noise). Count across related hypotheses instead (V2-D31) | S12 |
| A memory / nearest-neighbour "skip" rule as built-in infrastructure | Its benefit depends on indexing the right conditions: a fifth to a half was lost when its keys were wrong or diluted. Allowed only as a counted, edge-checked L1 filter | S11 |
| Copying a content source's validation or risk thresholds (60% of neighbours, 4 of 6 blocks, 30% drawdown kill, 5% monitor false alarms…) | Tuned by the author on his own planted answer; v2 calibrates its own (O-3, O-7) | S16–S17 |
| Running an improvement loop or change check on a clock | Each run is another look at mostly the same data; run when enough new data has arrived | S15 |
| Taking "0 false passes" in worlds where every false candidate loses money as proof a check works | Any profit requirement rejects them all, so later checks go untested. The acceptance test needs a drift-without-skill world (V2-D21 test (d)) | S15–S17 |
| Skylit as a data source for the crypto track | US equity/index options only, no crypto or futures; its only crypto link (spot-BTC-ETF options) has ~16 months of pre-seal history in US hours; membership alone ≈ the start budget. Parked as a possible source for an equity-options family after L3 | S18 |
| A vendor's hosted MCP server used for research in a chat (Skylit's, any other), and vendor paper-trade tools | Every look in a chat is an uncounted trial (V2-D03) on data that can't be pinned to what was served; paper-trade tools put an LLM on the order path (V2-D07). Vendor data enters through a collector and our own MCP server (V2-D19) | S18 |

Full list with links: Project doc `claude/reference-library.md` §8.

---

## 12. Open questions and pending proposals

| ID | Question / proposal | Status | Needed by |
|---|---|---|---|
| ~~O-1~~ | Where v2 code lives | **Resolved 3 Nov → V2-D29: this repo** | — |
| ~~P-1~~ | Store each counted trial's daily returns and trade list | **Resolved 3 Nov → V2-D33** | — |
| ~~P-3~~ | Search-fragmentation screen in the edge check | **Resolved 3 Nov → V2-D31** | — |
| ~~P-4~~ | Change check requires a net-positive candidate | **Resolved 3 Nov → V2-D32** | — |
| ~~P-5~~ | Where the edge check runs relative to the searched history | **Resolved 5 Nov → V2-D34** (option c) | — |
| ~~P-6~~ | "2× costs" per component | **Resolved 5 Nov → V2-D35** | — |
| ~~P-7~~ | Where Nemesis's boundary sits; limits vs approved size | **Resolved 5 Nov → V2-D36** (option a) | — |
| ~~P-8~~ | Edge-decay alarm in Argus | **Resolved 5 Nov → V2-D37** | — |
| ~~P-9~~ | Budget guard for paid APIs | **Resolved 5 Nov → V2-D41** | — |
| ~~P-10~~ | Trial records carry their data footprint | **Resolved 5 Nov → V2-D42** | — |
| ~~P-11~~ | From the S23–S35 batch (16 Nov), two additions for the founder:<br>**(a)** Spike criteria (a)/(b): run the five known-answer fill tests (BUILD_NOTES §5) on ml4t-backtest as well as Nautilus, and explain every difference. ml4t-backtest passed all of them in S33, including funding, the 0.01 multiplier and gap-through stops.<br>**(b)** Nemesis/Aletheia check list: a mismatch between saved positions and the broker's at startup **halts** trading until the founder clears it (S33: ml4t-live logs and continues by default). | **Resolved 16 Nov → V2-D43 (a), V2-D44 (b)** | — |
| P-12 | **Cost-feasibility check before any S-INTRADAY research card** (pre-build audit §2). On pre-seal data, compute round-trip cost at 1× and 2× (fees are fixed dollars per contract, so bps vary with price) against typical absolute moves per holding horizon, and write down a minimum hold horizon before research cards are filed. Descriptive only, not a counted trial. 2024 numbers: 1× fees ≈ 9.7 bps vs median 15-min move 12.7 bps and 1-hour move 24.4 bps. Also: does the founder want S-TREND as its own first sleeve if the horizon floor lands at many hours? (V2-D28 stays as locked unless the founder changes it). **Founder, 16 Nov:** no holds under 15 minutes in any case; stops with 3:1 reward-to-risk planned. Stops reshape outcomes but don't remove costs: on a random walk a 3:1 bracket wins 25% and breaks even before costs, and costs raise the needed win rate to 25% + cost ÷ (4 × stop distance) | Proposed (audit) | Before step 6 research cards; ideally in step 2 |
| ~~P-13~~ | **Research on series that start after the crypto seal** (S-NEWS, recorded Kraken trades; audit §3a). As written, V2-D38 forbids reading BTC/ETH prices after 31 Mar 2026, which those series need. Options: **(a)** no backtest phase: their rules are frozen from collection data without prices and tested only in L3 paper; **(b)** such research may read post-seal prices *only through code joined to that series* (never charts or LLM views), every read footprinted (V2-D42), and S-INTRADAY's sealed block is treated as contaminated for any lineage that used them; **(c)** each post-seal series gets a research window [start, X) and its own sealed block from X, and prices in [start, X) become readable for that series only. Touches a locked decision: founder decides | **Resolved 16 Nov → V2-D46 (option c)** | — |
| P-14 | **Small-capital fit** (audit §4). **(a)** Themis rounding when the target is below one contract: round down and skip; round to nearest with a cap of 1; or ETH nano (0.1 ETH, finer) first. Risk-limit-adjacent: founder decides before L3. ~~(b) running-cost vs capital check before step 4~~ **answered 16 Nov:** the founder has access to more capital when required; the check stays with O-7 | (a) Proposed; (b) answered | (a) before L3 |
| P-15 | **Basis reality check** (audit §3b). Before the edge check trusts a spot-signal backtest, rerun each S-INTRADAY candidate on the real nano contract's own bars for Jul 2025–31 Mar 2026 (pre-seal) as a VERIFICATION run, and state the basis model used for years before the contract existed | Proposed (audit) | Step 5 acceptance test design |
| ~~P-16~~ | Step 2 also ports a minimal data layer | **Resolved 16 Nov → V2-D47** | — |
| ~~P-17~~ | The edge check takes one standard input from any engine | **Resolved 16 Nov → V2-D48** | — |
| ~~P-18~~ | Pre-register v2 expectations for touchstones T-a1 and T-c | **Resolved 16 Nov → V2-D49** | — |
| ~~P-19~~ | Engine-independent parts of step 5 may be built before the spike finishes | **Resolved 16 Nov → V2-D50** | — |
| P-20 | **Second-opinion reviewer from another AI family**, acting through its own GitHub identity. Founder delegated the call on 16 Nov; Claude's call is a trial from G1 (§10 instruction row) | **Founder, 1 Dec: not now;** revisit at G2 | G2 |
| P-21 | **Rent the server at gate G2 and start the free collectors then** (headlines, GDELT, the Kraken trade recorder), instead of after the spike. Amends V2-D30. Gain: a few more weeks of headline history, which can't be collected afterwards. Cost: about US$10–30/month sooner [Guessing], and some risk of rework if the spike changes the engine. The founder weighed the same trade-off on 3 Nov; what is new is that the budget cap is soft and that the spike waits on the founder's calendar. Claude's view: a small gain; worth it only if the spike slips | Proposed (blueprint 2.9) | Gate G2 |
| O-14 | **Sealed looks and chains of siblings.** V2-D34 gives one sealed look per lineage (a hypothesis plus its V2-D31 siblings). With direct siblings only, a chain (A overlaps B, B overlaps C, A doesn't overlap C) is three lineages sharing members, so three looks. One look for the whole chain, or three? Build B18 reports chains and decides nothing (raised by the G0 red team) | Open | Before build B46 is specified |
| P-22 | **Choices made in the validation specs (B43–B50, written 17 Nov), for the founder to accept or change before those builds start.** (a) *Pass marks carried over from v1* (`configs/gauntlet/v001.json`): DSR ≥ 0.95; null benchmark p ≤ 0.05 (v1's 95th percentile); data sufficiency at α 0.05, power 0.80. They go into a protected file, `v2/config/protected/edge_check.yaml` (protected values: hard rule 7). (b) *Data sufficiency is judged on the smallest Sharpe the idea states in advance it would be worth trading*, not on the Sharpe the backtest produced (that would let the result decide whether the test was fair). (c) *Change check, strict reading of V2-D32:* while the live version is net negative after 2× costs, no change is accepted at all; a profitable replacement goes through the full edge check as a new strategy. Looser reading: accept a candidate that passes everything on its own. (d) *Lone spike:* neighbours' median below 0.25 × the candidate's Sharpe, with at least three neighbours; it fails the neighbourhood criterion and opens a look-ahead review, so both numbers are protected. (d2) *DSR needs complete returns for at least 90% of the trials before the trial variance is trusted* (protected; otherwise the criterion is unavailable). (e) *Sizing risk limits* (ruin probability, cushion, horizon, vol target) go in a protected file, all unset; sizing refuses to run until the founder sets them. (f) *The single-point exemption:* v1 let a strategy with no parameter grid (one pre-registered point, N = 1) pass the neighbourhood criterion automatically. Kept for now (once a rule is chosen); the alternative is to require a declared neighbourhood for every idea, run as counted trials, which keeps V2-D20 binding for all. (g) *Change checks after the seal:* comparing changes to a live strategy only on pre-seal data gets stale; reading post-seal data needs a rule V2-D38/D46 don't give. Until decided, a change check past the seal halts. A red-team pass on 17 Nov (adopt with fixes; 1 blocker, 17 major, 8 minor; all fixed in the specs, `docs/v2/build/reviews/specs-B43-B50-redteam-1.md`) produced (d2), (f) and (g). Each is stated in its spec with the reason | Proposed (specs B43–B50; brought over from `main` by the G1 write-up — the specs themselves are on `main` only until the sync in O-19) | Before B43 starts |
| P-23 | **Cheap hosted models (DeepSeek, Qwen) running chores around the clock.** A chore list that Opus sessions fill and label `cheap` or `opus`; a script enforces which chore types may be cheap; an hourly GitHub Actions job runs cheap chores on `lane/` branches only. First use: a second-opinion review comment on every build pull request (P-20's idea, at pennies instead of $20/month). Never code, never a verdict. Weak points: doesn't speed the main build; prompts go to Chinese providers (public repo; keys never in prompts). Claude's view: one small build after G1 (HANDBOOK §7, option D) | Proposed (17 Nov, founder asked). G1 audit: no build exists for it; auditor's recommendation: park until after G2 | G1 |
| P-24 | **Cheap builder, Opus reviewer.** Every build is first written by DeepSeek V4 Pro through Claude Code (DeepSeek's documented Anthropic-compatible endpoint), run by a GitHub Actions job so it doesn't use the Claude Pro allowance and can run around the clock. Opus, on the Pro plan, reviews every build (a different model family from the builder, which is also a stronger review). Two failed reviews → the build is redone by Opus. Specs, red-teams and gate audits stay on Opus (or Fable on Max). Free tiers (e.g. FreeLLMAPI) only for chores, because their model can change silently. Weak points: a weaker builder means more review rounds, each costing Opus allowance, so the saving must be measured, not assumed; Actions pushes made with GitHub's built-in token don't trigger the checks, so the job needs the automation account's token from B05 [Likely]. First step: build B01 on DeepSeek from the founder's Mac, reviewed by Opus, with its cost recorded | **Founder, 1 Dec: kept open** (the G1 audit recommended closing it: its two builds each needed two Opus rounds and saved nothing measurable) | Open |
| P-25 | **Findings have a severity, and the reviewer fixes the record itself.** Two changes to `specs/README.md` reviewer rules. (a) **Severity:** every finding is blocking (the code or the tests are wrong) or non-blocking (the record or the polish is wrong). Only a blocking finding produces `CHANGES`, so only blocking findings count toward the second-round halt; paperwork never costs a build round. One deliberate exception: a report or changelog asserting a founder decision, approval, review or measurement that did not happen is blocking however small, because the gate audit and `LEDGER.md` stand on those documents. (b) **The reviewer supplies the patch** for every blocking finding — file, line, text as it is, text as it should be — so the builder round is mechanical, and it corrects the report and CHANGELOG itself for non-blocking findings, marked in place and disclosed in the review. Code and tests stay untouchable: a reviewer that edits them reviews its own work. Why: of the three rounds spent on B01/B01A, one found a real defect and two were test strictness and prose. Under this rule B01A passes in one round (`reviews/B01A-r2.md`). Weak point: it moves judgement about what is "provably behaviour-preserving" onto the reviewer, who must show the evidence. Also from the same round: **a review session without push access cannot commit its review** — B01A's round-1 review file was lost that way and had to be reconstructed; any reviewer must have write access to the repository | **Resolved 19 Nov → V2-D51** | — |
| O-15 | **Should the fingerprint distinguish a number from its text?** `content_hash` canonicalises floats and `Decimal`s to their string form, so `1.0`, `Decimal("1.0")` and the string `"1.0"` share a fingerprint [Certain — run, 18 Nov]. This follows B01's spec as written ("floats by `repr`", "`Decimal` → its string") and is **not** a defect — but it means a config where `"0.10"` and `Decimal("0.10")` mean different things would look unchanged. Options: leave it (simplest, and every caller so far is type-stable), or type-tag canonical values, which changes every fingerprint already stored and so must happen before B09 or never | Open | Before B09 (trial store) |
| ~~O-16~~ | **Which model builds B01A.** Its spec header says `model: opus`, matching every other spec. The 17 Nov instruction (§10) allows a cheaper builder, and B01A is a small, tightly specified, known-answer-first change — a fair test for P-24's missing measurement. Against: it is a correctness fix to the one helper every fingerprint depends on. The founder decides; change the header before the build starts, don't deviate during it | **Resolved 18 Nov:** the founder set B01A's header to `deepseek-v4-pro` before it started; B01A was built on DeepSeek and merged 18 Nov (G1 audit, from `reports/B01A.md` and the branch history) | — |
| ~~O-17~~ | **Builder and reviewer on one GitHub account, for now.** B05 proved GitHub's walls against the automation, but builder and reviewer act as the same account, so "a build can't approve itself" stays a guard rail (BLUEPRINT 2.5). **Founder, 27 Nov (chat): option (c) of B05's "Halt if" for now — same account, separate sessions, the gate audit as the control — because a second subscription is not affordable today; revisit later.** Recorded here, not in §10, until he locks it | **Resolved 1 Dec → V2-D52** | — |
| ~~O-18~~ | **Claude on the founder's Mac acts as the founder.** B05 measured that a Mac Claude Code session uses the Mac's own `gh` login (`vedantgautam1`: owner, admin, sole code owner), so every wall lets it through (`reports/B05.md`, HANDBOOK §2). **Founder, 27 Nov (chat): log the Mac's Claude Code in as the automation account.** Not yet done; needed before any Mac-run build (phase 2's broker builds) | **Resolved 1 Dec → V2-D53** | — |
| O-19 | **The gate's own path is broken, so `main` cannot move yet** (found by the G1 audit, each run with the repository's own scripts). (1) The move of `main` fails its required `guards` check: `plumbing` reads every library B01 added as "added with no spec naming it" (8 findings), and nobody can bypass a ruleset here. (2) `main` and `v2-build` conflict in `CHRONOS_V2.md` and `CHANGELOG.md` (B05 found it). (3) The fix the B03 spec prescribes — the write-up merges `main` — fails `branch_kind` (14 findings: a gate branch may not carry specs or the ladder), and `v2-build` accepts squash merges only, so a merge of `main` could not survive into it anyway. (4) A cloud session's clone is single-branch, so the loop cannot read `origin/main`: it shows G0 as "waiting on you" today, and after the move it would answer "the move of main is next" for ever instead of starting B06. All four are in founder-owned files (guards, rulesets, `.claude/`, the loop's code). Options and a recommendation: G1 report §7, decision 1 | **Founder, 1 Dec: option (a), kept narrow.** One small fix build before the move, limited to what the move and the cloud loop's read of `main` need; the self-switch-off and the `halted` writer are not in it (O-20) | Before the G1 move |
| O-20 | **Who switches the loop off, and who writes `halted`.** Nothing in the loop switches the scheduled task off when there is nothing to do (the founder is the off switch, his choice of 27 Nov); an idle tick costs about 3% of a five-hour window. And when the loop answers `HALT`, nothing writes `halted` into the build's status file, so each hourly firing repeats the answer (B05B) | **Founder, 1 Dec: not in the G1 fix build** (he chose the narrow fix, O-19). He stays the off switch for now; who writes `halted` stays open | Before the loop runs phase 1 unattended |
| ~~O-21~~ | **Line caps versus ticks.** Every phase-0 infrastructure build stayed inside its tick budget, yet B02 and B03 wrote 2.9–3.5× the M code cap and up to 2× the test cap (the founder cleared both mid-build). BLUEPRINT 2.6 makes a size overrun a halt. Keep the line caps as halts, or make a line-cap overrun a recorded deviation while ticks hold? And plan 2 review rounds per build, not 1 (6 of 8 builds took 2). G1 report §5 | **Resolved 1 Dec → V2-D54** | — |
| O-22 | **Two known gaps in the loop's own checks.** (a) The guards do not test themselves: `earlier-tests` takes only the package and its dependency files from a pull request, so a change to `v2/tools/guards/` or `v2/tools/loop/` is judged by the base's copy of their tests (B02's report called this "O-17"; B05A confirmed it). (b) Any session can release another session's lock (B05A, "Not in this build") | Open | G2 at the latest |
| O-23 | **GitHub settings only the founder's own screen can read or decide** (B05, B05B): whether the automation's classic token (used once from the Mac) was revoked; deploy keys; the rulesets' bypass list; "default workflow token permissions"; the Claude app's pending permission request; `require_extra_approval_for_unattributed_changes` (on for `main`, off for `v2-build`) and `require_last_push_approval` on `v2-build` (off) | Open | Before phase 1 runs unattended |
| P-2 | Add a HAR realised-variance baseline (5-min returns) to Kronos role C when the spec is re-checked for intraday bars | Proposed (S10) | Before Kronos work |
| O-3 | Exact neighbourhood rule (size, allowed degradation) | Open → acceptance test | Step 5 |
| O-4 | IBKR futures cost model. **Partly answered 16 Nov:** Coinbase nano ≈ USD 0.31 a side on tiered pricing (0.20 commission + 0.10 exchange + 0.01 NFA). Still open: CME fees for MBT/BFF; how IBKR passes Coinbase funding through (cash adjustment per settlement); IBKR market-data cost; confirm all in the paper account | Open → spike | Step 3 |
| O-5 | Consensus-forecast vendor for S-MACRO | Open | When S-MACRO leaves collection |
| ~~O-6~~ | Mac RAM | **Answered 16 Nov (founder): 16 GB memory, 256 GB storage.** Too small for a local model good enough to write this code; fine for building and testing (handbook §5, §7) | — |
| O-24 | **Scope of the futures market (V2-D55).** (a) Which contracts: stock-index only (S&P 500, Nasdaq-100), or also gold, oil and rates? Claude's suggestion: S&P 500 only to start, in E-nano size if IBKR Canada offers it. (b) S-INSIDER and S-QUALITY pick single stocks, so they can't run on index futures: keep them parked, or drop them? (c) What opens FX: futures reaching paper, or a date? | Open | Before crypto reaches L3 |
| O-25 | **Order flow (V2-D56).** (a) Test it on BTC first? The founder doubts it helps BTC; nothing has been tested either way. Claude's suggestion: one counted, pre-registered test on the free pre-seal Kraken trade files, because it proves the tools before any futures data is paid for. (b) Which futures data source has trades with the aggressor side, and at what cost? | Open | Before S-ORDERFLOW starts |
| O-26 | **The adverse-funding stress can be easier than reality** (found in the review of #200, B16; V2-D35, V2-D39). B16's `adverse_funding` mode replaces a trade's observed funding with the protected adverse rate even when the observed funding cost more, so a trade whose real funding path was worse than the 95th-percentile rate comes out cheaper under "adverse" than at 1×. B16 follows its spec's wording, so it is a gap in the rule, not a build defect. Options: **(a)** the stress charges max(observed, adverse) per trade (the founder's leaning); (b) leave it as written. Statistics and costs: level 3 (V2-D57). No code change now | Open (the founder leans to (a)) | G2 |
| O-7 | Before live: actual capital, sleeve %, max losses, running cost vs expected returns; revisit the 2× equity account ceiling (V2-D40) | Open | Before L4 |
| ~~O-13~~ | *(was listed as a second O-12; renumbered 16 Nov)* World Monitor's catalog is AGPL-3.0: repo private, or accept AGPL? | **Resolved 15 Nov: stay public, accept AGPL-3.0** (founder) | — |
| ~~O-9~~ | Should data collection block the build order? | **Resolved 3 Nov → V2-D30: server after the spike** | — |
| O-8 | Kronos spec horizons (1h/4h bars) vs the intraday track | Open | Before Kronos work |
| ~~O-10~~ | Sealed-block size and confirm rule | **Resolved 5 Nov → V2-D38** | — |
| ~~O-11~~ | Adverse-funding level | **Resolved 5 Nov → V2-D39** | — |
| ~~O-12~~ | Limit headroom and false-alarm budget | **Resolved 5 Nov → V2-D40** | — |

---

## 13. Where everything lives

| What | Where | Notes |
|---|---|---|
| **This master doc** | `docs/v2/CHRONOS_V2.md` (repo) | Canonical |
| Build traps per component | `docs/v2/BUILD_NOTES.md` | Read before building that component |
| Third-party code + v1 code to reuse | `docs/v2/COMPONENTS.md` | Source, licence, version, test status |
| Detailed specs | `docs/v2/specs/` | Kronos shadow; sentiment strategy (each with a staleness note at the top); order-flow dossier (`orderflow-parked.md`; in scope since V2-D56, file name kept) |
| Content-analysis results (reasoning per source S1–S35) | claude.ai Project: `claude/item-analyses.md`, `-2.md`, `-3.md`, `-4.md` | Background; this doc wins |
| Every option considered | Project: `claude/comparison-matrix.md` | Record of options |
| Kept-for-later library (repos, data sources, findings, rejected) | Project: `claude/reference-library.md` | Check before re-researching anything |
| How to run content analysis | Project: `claude/content-analysis-handoff.md` | Points back here |
| Content-analysis check scripts (S10–S22) | `docs/v2/research/` (README inside) | Rerun with `python -I`; S11+ need the source's code pack |
| Map of every file in the repo | `docs/v2/CODEBASE.md` | What each part is, v1 or v2, and its v2 fate |
| What was done, when | `docs/v2/CHANGELOG.md` | Dated work log; decisions stay in §10 |
| **How it gets built** | `docs/v2/build/`: `BLUEPRINT.md` (diagrams, the build loop, the ladder), `HANDBOOK.md` (founder's manual), `LADDER.yaml`, `specs/`, `BUILD_CARDS.md`, `V1_CARRYOVER.md`, `LEDGER.md`; later `reports/`, `reviews/`, `gates/` | This file still wins on decisions |
| v1 frozen docs | `docs/v1-archive/` (incl. `HANDOFF.md`, the v1 log, closed 3 Nov) | Reference only |
| v1 frozen code | `src/`, `tests/`, branch `v1-final` | Port from it; don't extend it |
| Content intake pipeline | Founder's Mac `~/chronos-intake` | Not in the repo |

---

## 14. Keeping this current (rules for every session)

1. **Start of any session:** read §1–§2 and the sections for your task. If the request conflicts with this file, say so before doing anything.
2. **Locks:** only the founder locks ("lock it"). On a lock, in the same turn:
   - append the decision to §10;
   - update every section it touches (status board §2, constraints, architecture, open questions);
   - bump "Last updated";
   - **sweep `BUILD_NOTES.md`, `COMPONENTS.md`, `specs/` and the Project docs** for references to what changed, and fix or annotate each one. A spec still saying "Kraken execution" after V2-D27 is the failure this rule exists for.
3. **Building:** when a component changes status (not started → in progress → built), update its row in §2 in the same commit. When you hit a trap worth remembering, add it to `BUILD_NOTES.md`. When you adopt a library, add it to `COMPONENTS.md` with version and licence.
   - **Build-loop builds (from gate G0) are the exception:** a build never edits this file. It records status changes, traps and open questions in its build report under "For the gate", and this file is updated at the next gate, in a write-up the founder approves. So between gates the status board (§2) can lag the working branch by up to one phase; `docs/v2/build/LEDGER.md` and `/status` show the live state. `main` moves only at gates, so on `main` this file and the code always agree.
4. **Content analysis:** new items are judged against this file. Findings go to the Project research docs. Anything that changes the design becomes a proposal in §12, and only enters §10 when locked.
   - Sessions that can write to both the repo and the Project (Claude Code with the Project attached) update both.
   - A claude.ai chat that can't write to the repo lists the change at the top of `claude/content-analysis-handoff.md` under "Pending repo updates", and the next repo-capable session applies it.
5. **Never** mark something Locked, Done or Built that isn't. Asymmetric findings are stated asymmetrically.
6. **Keep §1 and §2 short enough to read in two minutes.** Move history and detail elsewhere; never delete a decision.
7. **Every session adds a dated entry to `CHANGELOG.md`** saying what was done, in the same commit as the work.
