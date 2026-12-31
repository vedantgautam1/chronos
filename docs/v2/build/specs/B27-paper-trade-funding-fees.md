```yaml
id: B27
title: "Criterion (e): paper-trade nano both ways; funding, fees, nano contract bars"
size: M
model: sonnet
who: founder          # by hand: the founder's paper account, statements and market data
needs: [B26]
ticks: 3
touches:
  - v2/spike/src/chronos_spike/paper_round_trips.py     # new: one long, one short, one contract
  - v2/spike/src/chronos_spike/statement.py             # new: reads the founder's statement, removes the account
  - v2/spike/src/chronos_spike/funding_history.py       # new: the hourly file, its checks, the 95th percentile
  - v2/spike/src/chronos_spike/fetch_nano_bars.py       # new: IBKR history, never past the seal
  - v2/spike/tests/test_statement.py                    # new
  - v2/spike/tests/test_funding_history.py              # new
  - v2/spike/tests/test_paper_round_trips.py            # new
  - v2/src/chronos2/oceanus/loaders/ibkr_bars.py        # new: the nano contract's own bars, through the door
  - v2/tests/oceanus/test_ibkr_bars.py                  # new
  - docs/v2/BUILD_NOTES.md
may_modify_tests: []
adds_dependencies: []
```

# B27 — Trade it, read its funding and fees

*Spike criterion (e), second half (master doc §9 step 3): "Nautilus's IBKR adapter can trade Coinbase perpetual-style nano contracts, and we can read their funding and fees." Also V2-D39's number and the nano contract's own bars (P-15). Answers part of O-4. Files touched: 10.*

*Amended 30 Dec 2026, after reading this spec against the real code. No check changes. Three fixes: a fee that disagrees is reported and not edited here, because the merged tests rely on today's fees; the loader's file format and series are stated; and nothing from after the seal is saved.*

## Why

Our costs come from web pages. Before any result is trusted, one real statement must show the same fees, and must show funding as something we can read and match to the hours held.

## Facts (checked 30 Dec)

- **The funding rule** [Certain — read, the exchange's CFTC filing, `ptc06262524818.pdf`, Appendix B]: funding is calculated every hour. The clearing house adds up each account's payments at the mid-day and end-of-day margin runs, and they are paid as a **cash adjustment**. Payment = −1 × rate × quantity × multiplier × futures mark price. If the market is closed for a whole hour, no rate is published for it. So a statement should show up to two adjustments a day, not one per hour.
- **IBKR's own explanation** of how this appears on its statements wasn't readable (HTTP 403). The founder opens "Coinbase Perpetual Style Contracts" in the IBKR support pages.
- **Whether a paper account charges funding, or real fees, isn't documented anywhere I could read.** It may not.
- **Funding history exists but isn't open** [Certain — run, 30 Dec]. Coinbase documents `GET https://api.exchange.fairx.net/rest/funding-rate?symbol=BIPZ30&trading_session_date=…`, one trading day at a time, and its specification says no key is needed. In fact it answers 401, "missing request header: CB-ACCESS-KEY", for three dates between launch and the seal. That API looks made for member firms [Likely], so an ordinary customer may not get a key.
- Launch was 21 Jul 2025 [Likely — press reports of the announcement]. The first day of data settles it.
- **The seal:** BTC data from 1 Apr 2026 is sealed (V2-D38). Trading on paper shows today's prices, which is not research. No price from after the seal is stored as data, and no strategy is judged on these trades.

## Steps that need the founder or an account

1. **[FOUNDER — browser]** Open IBKR's support page above and paste the funding part.
2. **[FOUNDER — Mac]** IB Gateway logged in to paper. Run `paper_round_trips` when the session says, and leave it for the hours it states.
3. **[FOUNDER — account]** The next business day, and again after the second trade, download the daily activity statement as CSV to a folder outside the repository, then run `statement`. The file itself is never shared or committed.
4. **[FOUNDER — account, maybe money]** The funding history: ask Coinbase Derivatives support, or IBKR, for the hourly rates of `BIPZ30` from launch to 31 Mar 2026. If the answer is a key, it stays in an environment variable on the Mac. If it costs money, that is a level 3b decision.
5. **[FOUNDER — protected value, V2-D11]** The number goes into `v2/config/protected/validation.yaml` only in the founder's own change. This build proposes it and doesn't touch that file.
6. **[FOUNDER — approval, V2-D68]** Any correction to the venue file, **in its own change after this build.** Fees of 0.31 a side are written into merged tests (`tests/costs/`, `tests/screen/`, `tests/research/`), which this build may not edit. So it reports the difference, with the statement's figures and the list of tests that would change. Until the correction lands, no result may be relied on at the old fees.

## Read first

- B25's and B26's specs and reports. Master doc V2-D35, V2-D38, V2-D39, V2-D58, V2-D68, O-4, P-15.
- `v2/src/chronos2/costs/`, `oceanus/door.py`, `oceanus/instruments.py` (`BIP` and its seal), and `loaders/kraken_ohlcvt.py` as the pattern for a loader.
- IBKR's historical-data limits (contract age, request size, pacing), in the founder's browser.

## Deliver

1. **`paper_round_trips.py`**, through B26's `ib_paper.py` only. Two trades of **one contract**, through Nautilus: long, held for at least 26 hours, then short for the same. Each therefore covers a mid-day and an end-of-day funding run.
   - Entries and exits are limit orders at the far side of the quote, re-priced at most 3 times, then cancelled and reported.
   - It writes each fill, its commission and the hours held to a file under `v2/spike/data/` (not committed).
   - If it stops, starting it again reads the position from IBKR first and never opens a second one.
2. **`statement.py`:** reads the CSV and removes the account number, the name and the address before anything is printed. It gives, per trade: commission, exchange fee, regulatory fee, and each funding adjustment with its date and time. It compares:
   - the fees with `load_venue("ibkr_coinbase_nano_btc").fees_per_side(1)`, to the cent and per component where the statement shows them;
   - the funding with the filing's formula over the hours held, if the hourly rates for those days are available. If not, it reports sign, count and times only.
3. **`funding_history.py`:** takes the hourly file from the founder and checks it: every hour from launch to `2026-04-01T00:00:00Z` is there, or listed as missing with a reason, and nothing is later. It gives the 95th percentile of the absolute hourly rate with NumPy's default method (linear between neighbours; neither V2-D39 nor `validation.yaml` names one, so the report says which was used), with the file's SHA-256, source, row count and first and last hour. The result is written in the report as a proposal.
4. **`fetch_nano_bars.py` and `ibkr_bars.py`:** the nano contract's own 1-minute trade bars from launch to 31 Mar 2026.
   - Every request ends at or before `2026-04-01T00:00:00Z`. The script refuses a later end, drops nothing silently, and paces its requests.
   - Raw replies are saved outside the repository with a SHA-256. `ibkr_bars.py` loads them into the door as their own series, open-stamped: `SeriesKey(instrument_id="BIP", source="ibkr", asset_class="crypto", timeframe=M1)`. `BIP` is already in the door's table, sealed as BTC.
   - The loader goes through `load_candles` (B15), so `fetch_nano_bars.py` also writes the CSV it reads: no header; whole seconds of the bar's open in UTC, then open, high, low, close, volume; strictly in time order. IBKR's own reply is kept beside it, unchanged.
   - It asks for all trading hours. Nautilus's default is regular hours only.
   - The loader refuses a file with any bar at or after the seal, before storing anything. The door would refuse to serve it, but `load_candles` would store it.
   - Gaps are listed: hours with no trades, the Friday pause, and any period IBKR has no data for. IBKR offered this contract from February 2026 [Likely — press], and may not hold bars from before that.
5. **The criterion (e) table** in the report: one row per claim (traded long, traded short, fees read, funding read), each pass or fail with its evidence. Then BUILD_NOTES §5.

## Steps

1. Tests (red) and the four spike files (green), without IBKR. The loader and its test.
2. **The founder runs the two trades and sends the statement output.** The funding request goes out on the first day, because an answer may take days.
3. The bars. The funding number, if the file arrived.
4. The table, report, CHANGELOG, status `needs_review`.

## Known answers and checks

- **The fee comparison:** a made-up statement with 0.20 + 0.10 + 0.01 a side agrees (0.31). One with 0.32 is reported as a difference and names the component, and `v2/config/venues/` is unchanged.
- **The funding formula:** long 1 contract, mark 100,000, rate 0.00001 for 3 hours: −0.03 in total. Short: +0.03.
- A statement holding a made-up account number, name and address: none appears in any output.
- **The percentile:** a synthetic 1,000-hour file with a known answer. A missing hour is reported. A row at `2026-04-01T00:00:00Z` or later is refused.
- **The bars:** a request ending one second past the seal is refused before it is sent. A file with one bar at `2026-04-01T00:00:00Z` is refused by the loader and nothing is stored. The door refuses a sealed read of this series as of any other. Bars arriving twice load once.
- The round-trip script run against a stand-in: started twice, it holds one contract, never two.

**The spike's tests** run from `v2/spike/`, and no GitHub check runs them. As B23 says: v2's lint covers these files, and before the merge a session that didn't build this runs them on the Mac at the pull request's head commit and posts the commit, the command and the last line. No such comment, or any failure: no merge.

## Not in this build

Orders above one contract, any live account, and any judgement of profit. Changing `validation.yaml`. ETH, MBT and BFF fees. The basis check itself (P-15, step 5).

## Halt if

- Nautilus can't open and close the contract both ways. That fails criterion (e): raise it at once.
- **The paper statement shows no funding, or fees that are clearly made up.** Reading real funding would then need one live contract: real money, so the founder decides (level 3b). Report what paper does show.
- **The funding history can't be obtained.** V2-D39 says stop and flag it. Rebuilding the rate from prices isn't the same number, so it isn't done without the founder.
- IBKR has less of the nano bars than launch to 31 Mar 2026. Report what exists; P-15 is then decided on it.

## For the gate

The criterion (e) table. The proposed funding level with its hash. How many bars exist, from when.
