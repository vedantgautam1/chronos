```yaml
id: B29
title: "Criterion (d): two strategies, two venues, one node"
size: S
model: sonnet
who: founder          # by hand: the founder's paper account
needs: [B27]
ticks: 2
touches:
  - v2/spike/src/chronos_spike/timed_strategy.py        # new: a strategy that trades by the clock, for tests only
  - v2/spike/src/chronos_spike/two_venues.py            # new: one node, two of them
  - v2/spike/tests/test_timed_strategy.py               # new
  - v2/spike/tests/test_two_venues.py                   # new
  - docs/v2/BUILD_NOTES.md
may_modify_tests: []
adds_dependencies: []
```

# B29 — Two strategies, two venues, one node

*Spike criterion (d) (master doc §9 step 3). Nano Bitcoin on Coinbase Derivatives and Micro Bitcoin (MBT) on CME, one strategy each, in one running Nautilus node on the paper account. Files touched: 5.*

## Why

The plan is several strategies on several markets (V2-D55). If two of them in one node mix up orders, positions or stops, that must be known before the engine is chosen.

## Facts (checked 30 Dec)

- **One IBKR order connection serves every exchange.** The adapter's execution client is built with no fixed venue ("Multi-venue broker - route by account_id instead") [Certain — read, 1.231.0 `execution.py:209`]. Orders for both venues reach it through `RoutingConfig(default=True)` [Certain — read, the v1.231.0 guide].
- So this proves two strategies and two exchanges over **one** broker connection. It doesn't prove two brokers. The report says so.
- The card's other choice, nano plus Kraken spot data, isn't used: only one of the two would trade. BUILD_NOTES §5 also notes that the Kraken adapter delays bars.
- Each strategy needs its own `order_id_tag`, without a hyphen [Certain — read, Nautilus's latest docs; checked again on 1.231.0].

## Steps that need the founder or an account

1. **[FOUNDER — money, level 3b]** CME crypto market data must be on for the paper user, if B26 didn't already settle it.
2. **[FOUNDER — browser]** Check the paper account's margin for 1 MBT. It is ten times a nano contract.
3. **[FOUNDER — Mac]** Run `two_venues` during CME hours, for about 2 hours. Check afterwards that the account is flat.

## Read first

- B26's, B27's and B28's specs, and the reports that exist. Master doc §9 step 3 (d).
- Nautilus 1.231.0's installed source for `TradingNode`, `StrategyConfig`, `RoutingConfig`, order and position ids.
- CME's hours for MBT, fresh.

## Deliver

1. **`timed_strategy.py`:** a strategy with no trading idea in it. On a fixed timetable it goes long 1, flat, short 1, flat. It never holds more than 1 contract and never adds. A quote older than 60 seconds means it does nothing. B30 uses it too.
2. **`two_venues.py`:** one node, through `ib_paper.py`, with two copies of it on different timetables: nano Bitcoin every 10 minutes, MBT every 15. During the run:
   - it logs every order, fill and position change, with the strategy that owns it;
   - halfway through, it stops the nano strategy while the MBT one holds a position, and then starts it again;
   - at the end, both close, and it checks with IBKR that the account is flat.
3. **The check at the end:** every order and fill belongs to exactly one strategy; each strategy's position equals the sum of its own fills; the two together equal IBKR's positions, contract by contract.
4. **BUILD_NOTES §5:** what was learned about running several strategies in one node.

## Steps

1. Tests (red) → both files (green), with Nautilus's own simulated venues, no IBKR.
2. **The founder runs it on paper.**
3. Report, CHANGELOG, status `needs_review`.

## Known answers and checks

- **Simulated, two venues, two strategies:** the exact list of orders each timetable must give, and nothing else. Running either strategy alone gives the same orders for it as running both.
- An error raised inside one strategy: what happens to the other is recorded as found, not assumed.
- Stopping one strategy cancels only its own orders and leaves the other's position alone.
- A stale quote: no order. Never more than 1 contract per strategy, at any point in the log.
- **On paper:** at least 4 round trips on nano and 4 on MBT, and the check in Deliver 3 passes with nothing left over.

## Not in this build

Two brokers, or Kraken in the same node. Profit or loss. Running for days (B30). Position limits across strategies (Nemesis).

## Halt if

- An order or fill can't be traced to one strategy, or one strategy's stop touches the other's orders. That fails criterion (d): report it with the log.
- CME data or MBT margin isn't available on the paper account.

## For the gate

The final check's output, and what one strategy's failure does to the other.
