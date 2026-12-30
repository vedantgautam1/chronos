```yaml
id: B24
title: "Criterion (a): v1's MA crossover on Nautilus against v1's own engine, and the five fill tests on Nautilus and ml4t-backtest 0.2.0, every difference explained"
size: M
model: opus
who: founder          # by hand on the founder's Mac: the parity run needs the Kraken file, which can't be in this public repo
needs: [B23]
ticks: 3
touches:
  - v2/spike/pyproject.toml                             # adds ml4t-backtest==0.2.0 (V2-D43)
  - v2/spike/uv.lock
  - v2/spike/src/chronos_spike/fill_cases.py            # new: the five cases as data, with their expected fills
  - v2/spike/src/chronos_spike/fills_nautilus.py        # new: each case on Nautilus 1.231.0
  - v2/spike/src/chronos_spike/fills_ml4t.py            # new: each case on ml4t-backtest 0.2.0
  - v2/spike/src/chronos_spike/parity.py                # new: Nautilus against v1's output, the difference table
  - v2/spike/tests/test_fill_cases.py                   # new
  - v2/spike/tests/test_parity.py                       # new
  - v2/tools/v1_oracle/dump_ma_crossover.py             # new: v1's MA crossover on a synthetic series (the v1-oracle job reruns it)
  - v2/tools/v1_oracle/run_ma_kraken.py                 # new: v1 on the real Kraken window, by hand (not dump_*, so CI never looks for the file)
  - v2/tests/known_answers/v1_oracle/ma_crossover.json  # new: dump_ma_crossover.py's output
  - docs/v2/BUILD_NOTES.md
may_modify_tests: []
adds_dependencies: []   # v2/pyproject.toml is unchanged. The spike's own project adds ml4t-backtest==0.2.0, locked test-only by V2-D43
```

# B24 — Criterion (a): parity and fills

*Spike criterion (a) (master doc §9 step 3): "one MA strategy on Kraken BTC data matches v1 Hephaestus within explainable differences, and the five known-answer fill tests give the same fills on Nautilus and on ml4t-backtest, or every difference is explained (V2-D43)." Files touched: 12, 11 of them new.*

## Why

Before we trust Nautilus with our money, it must agree with the engine whose behaviour we know, on the same strategy and data, and every gap must have a reason. Agreement to the cent isn't expected (BUILD_NOTES §5: "Hephaestus vs Nautilus won't match to the cent"). An **unexplained** difference fails the criterion; an explained one passes.

The five fill tests are where engines quietly flatter results. freqtrade filled a gap-through stop at the stop and booked −5% for a real −10% (S20). So each test runs on two engines with an answer written down first.

## Facts the cases rest on (checked 29 Dec; Nautilus behaviour re-checked by running 1.231.0)

From Nautilus's docs, which now describe 2.x [Certain — read, nautilustrader.io/docs/latest/concepts/backtesting/bar-execution, fill-prices-and-matching]:
- **"No native next-bar-open fill mode":** an order sent from `on_bar` is matched against the book left at that bar's close.
- **Each bar is processed open, high, low, close** by default. `bar_adaptive_high_low_ordering=True` visits the extreme nearer the open first.
- **A stop the bar opens beyond fills at the open.** One crossed later in the bar fills at the trigger.
- **Funding:** 2.x settles perpetual funding from `FundingRateUpdate` data at funding boundaries; a positive rate debits longs. Whether **1.231.0** does is not documented. The build finds out by running it.

From the project's own notes [Certain — run, S33; BUILD_NOTES §5]:
- **ml4t-backtest** fills at the next bar's open, gaps through stops at the open, and resolves a bar touching stop and target **in the order the rules are listed**. So the stop is always listed first.
- It doesn't charge a funding stamp at the entry bar's own timestamp. Commission and slippage default to none.

v1's engine [Certain — read, `src/chronos/hephaestus/broker.py`, `costs.py`]:
- fills a bar-t order at bar t+1's **open**;
- caps a fill at 5% of the bar's volume, cancelling and recording the rest;
- charges a 10 bps taker fee, plus 1 bp half-spread and 1 bp slippage per side in the adverse direction.

`ml4t-backtest` 0.2.0 exists (22 Oct 2026, MIT, Requires-Python `>=3.12`). 0.2.2 is newer, but V2-D43 locks 0.2.0 [Certain — read, PyPI]. The founder approved it at this pin on 29 Dec, in the spike's project only.

## The file from the founder

The same Kraken `XBTUSD` 60-minute OHLCVT CSV and window as B23 (`[2023-01-01T00:00:00Z, 2025-01-01T00:00:00Z)`). It stays outside the repository.

## Read first

- B23's spec and report. Master doc §9 step 3, V2-D43.
- `BUILD_NOTES.md` §5: the five fill tests, ml4t-backtest, "won't match to the cent".
- v1 `src/chronos/hephaestus/broker.py`, `costs.py`, `strategies/ma_crossover.py`, `run.py` (`run_experiment`), and `tests/hephaestus/test_milestone.py` (`TrendingFake`). Read only: v1 runs only inside `v2/tools/v1_oracle/` scripts, in the v1 environment (`v2/tools/v1_oracle/README.md`).
- ml4t-backtest 0.2.0's installed source for its API.

## Deliver

1. **The five cases** (`fill_cases.py`), as data. One nano-style future (multiplier 0.01, 1 contract unless stated), hourly bars, UTC, and an expected fill written before any engine runs:

   | # | Case | Bars (O / H / L / C, USD) | Expected |
   |---|---|---|---|
   | 1 | Next-bar-open entry | signal on bar 10 (close 100,050); bar 11 opens 100,100 | long entry at **100,100** (bar 11's open), not 100,050 |
   | 2 | Fees both sides | long 3 contracts 100,000 → 100,500, fee 0.31 USD per contract per side | fees **1.86**; net **13.14** (15.00 − 1.86) |
   | 3 | Gap through the stop | long at 100,000, sell stop 99,000; next bar 98,000 / 99,800 / 97,500 / 99,500 | exit at **98,000** (the open): **−20.00**, not −10.00 |
   | 4 | Stop and target in one bar | long at 100,000, stop 99,000, target 101,000; bar 100,000 / 101,500 / 98,600 / 100,200 | **stop first**: exit 99,000, **−10.00** |
   | 5 | Funding at the edges | long from 10:00 to 15:00 UTC, hourly stamps 10:00…15:00, rate +0.001% per hour (longs pay), notional 1,000 | stamps 11:00–14:00: **0.04**. Stamps at exactly 10:00 and 15:00: charged or not as Coinbase's rule says (below) |

   - **Case 5's edge rule:** the build reads Coinbase Derivatives' published rule on whether a position opened or closed exactly at a funding timestamp accrues that hour, and records the source and date. If no public source settles it, the expected value is "0.04 certain; the two edges are an open question for criterion (e)". That is recorded, not halted on.
2. **Each case on both engines** (`fills_nautilus.py`, `fills_ml4t.py`). Each returns the fills (time, side, quantity, price), the fees, the funding and the net, as Decimal.
   - Nautilus runs case 4 twice: with default ordering and with `bar_adaptive_high_low_ordering=True`.
   - ml4t-backtest runs it with the stop listed first, as BUILD_NOTES says.
   - Neither engine's own behaviour is changed or patched to make a case pass.
3. **v1's outputs.**
   - `dump_ma_crossover.py` runs v1's `MACrossover` in the v1 environment, through `run_experiment` with a fake exchange as v1's milestone test does. It uses a fixed synthetic series: v1's `TrendingFake`, 200 hourly bars, `fast=5`, `slow=20`, `fraction=0.9`, seed 1. It writes every fill (time, side, quantity, price, fee, spread, slippage) and the final equity to `v2/tests/known_answers/v1_oracle/ma_crossover.json`. The v1-oracle CI job reruns it, and the output must not change.
   - `run_ma_kraken.py` does the same on the real Kraken window, from a CSV path given on the command line. The founder runs it on the Mac. Its output goes outside the repository, and the report quotes its summary.
4. **`parity.py`**: runs B23's Nautilus MA strategy on the same bars with v1's settings, as far as Nautilus can express them:
   - a 10 bps taker fee through `MakerTakerFeeModel`;
   - 2 bps adverse per side applied to the fill price, or recorded as a difference if that can't be done without patching.

   It lines up the two fill lists and writes the difference table: one row per difference *kind*, with count, total effect on equity, and the explanation. Every fill pair is either matched or assigned to a kind; nothing is left over. The founder's run on the real file uses the same code (`uv run python -m chronos_spike.parity --kraken-csv <path> --v1-output <path>`).
5. **The output table** in the report: one row per case per engine (expected, Nautilus, Nautilus adaptive for case 4, ml4t-backtest, difference, explanation). Then the parity table, for the synthetic series and for the real window.
6. **BUILD_NOTES §5:** each Nautilus 1.231.0 fill behaviour found by running it, and what case 5 found about funding in 1.231.0.

## Steps

1. The tests below (red).
2. `fill_cases.py`, `fills_nautilus.py`, `fills_ml4t.py` → the case tests green.
3. `dump_ma_crossover.py` and its JSON (run in the v1 environment from the repository root), `parity.py` → the parity tests green.
4. `run_ma_kraken.py`, then **the founder runs both real-file commands on the Mac**. The report quotes them.
5. Report, CHANGELOG, status `needs_review`.

## Known answers and checks

- **The expected column is fixed by this spec.** `test_fill_cases.py` asserts each engine's result against it: **equal**, or **different with a written explanation attached to that case**. An engine result with no explanation fails the test, and so does an expected value changed after a run.
- **Already known, so asserted as differences with their explanations:**
  - Nautilus case 1 fills at bar 10's close (100,050), not bar 11's open: "no native next-bar-open fill mode".
  - Nautilus case 4 with default ordering exits at the **target** (+10.00): it visits the high before the low. With adaptive ordering it exits at the stop: the open is nearer the low (1,400 against 1,500).
- **Asserted equal on both engines:** case 2 (1.86 and 13.14, to the cent) and case 3 (98,000 and −20.00).
- **ml4t-backtest case 5** charges no stamp at the entry bar (S33). Asserted as what it does, with the comparison against Coinbase's rule written beside it.
- **v1 oracle:** `python v2/tools/v1_oracle/dump_ma_crossover.py`, run twice in the v1 environment, writes byte-identical JSON, and the v1-oracle job passes.
- **Parity on the synthetic series:** every v1 fill is matched to a Nautilus fill or assigned to an explained difference kind. The expected kinds are next-bar open against same-bar close, the 5% participation cap, and the spread and slippage model; a new kind needs its own explanation. The equity difference is the sum of the kinds' effects, to the cent.
- **Parity on the real window** (the founder's run): the same table. No unexplained row. Only the report records this.

## Not in this build

Our cost model in the engine (B25). IBKR, paper trading, nano contract lookup, real funding data (B26 onward, criteria (c)–(f)). Changing either engine. The spike's tests in CI (as in B23).

## Halt if

- A difference can't be explained after reading both engines' source. Report it with the bars that show it: that's the criterion's failure, not a test to adjust.
- ml4t-backtest 0.2.0 won't install on Python 3.14. Report it; don't switch versions (V2-D43 locks 0.2.0).
- The v1 dump isn't deterministic.
- A case's expected value turns out to contradict BUILD_NOTES §5 as written.

## For the gate

The two tables, the real-window parity result, and whether Nautilus 1.231.0 settles funding in backtests (for criterion (e) and B25). Case 5's venue rule, with its source.
