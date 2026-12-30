```yaml
id: B25
title: "Criterion (b): chronos2.costs prices every Nautilus fill; B16's hand-worked trade to the cent through the engine; an unpriced fill fails"
size: S
model: sonnet
who: loop
needs: [B24]
ticks: 2
touches:
  - v2/spike/src/chronos_spike/costs_bridge.py          # new: the Chronos fee model, the only venue factory, the every-fill check
  - v2/spike/tests/test_costs_bridge.py                 # new
  - v2/spike/tests/test_no_unpriced_fill.py             # new
  - docs/v2/BUILD_NOTES.md
may_modify_tests: []
adds_dependencies: []
```

# B25 — Criterion (b): our cost model in the engine

*Spike criterion (b) (master doc §9 step 3): "our cost/slippage model plugs in". Files touched: 4, three of them new. No file from the founder, no new library: Nautilus and `chronos2` are already in the spike's project (B23).*

*Amended 30 Dec 2026. The fee model's plug-in point was found by running 1.231.0, and the spec now says who runs this build's tests: no GitHub check does.*

## Why

v2's costs are `chronos2.costs` (B16). Every fee comes from `v2/config/venues/` with its source and date, and spread, slippage, funding and basis are charged on both sides. If the engine prices fills its own way, a backtest and the validation would disagree on the same trade. So the engine's commission on every fill must come from `chronos2.costs`, and a fill priced any other way must fail a test. v1 held the same rule as its invariant I2 ("no bypass path").

## Facts (checked 29 Dec; re-checked by running Nautilus 1.231.0)

- Nautilus's fee model base class is `FeeModel`, with `get_commission(order, fill_quantity, fill_px, instrument)`. It ships `MakerTakerFeeModel`, `FixedFeeModel` and `PerContractFeeModel`, and a venue takes one as `fee_model=` in `add_venue(...)` or `BacktestVenueConfig` [Certain — read, nautilustrader.io python API reference, 2.x].
- **How a custom Python subclass plugs in, and what it returns, isn't documented** [Certain — read: no such section]. **On 1.231.0 it works** [Certain — run, 30 Dec, on the founder's Mac]: a Python subclass of `nautilus_trader.backtest.models.FeeModel` that overrides `get_commission(order, fill_qty, fill_px, instrument)` and returns a `Money`, passed as `fee_model=` to `add_venue`. The third argument is `fill_px` and the second `fill_qty`, not the 2.x docs' `fill_quantity`. With `load_venue("ibkr_coinbase_nano_btc").fees_per_side(3)` inside, the hand-worked trade below was charged 0.93 and 0.93. If it doesn't hold on Linux, that's a halt.
- `chronos2.costs` (B16):
  - `load_venue(name) -> Venue` (in `chronos2.costs.venue`), with `Venue.fees_per_side(contracts)` = contracts × (commission + exchange fee + regulatory fee);
  - `price_trade(venue, side, contracts, entry_price, exit_price, hours_held, half_spread, slippage_per_side, funding_rate_path, basis_at_entry, basis_at_exit) -> CostBreakdown`, whose seven Decimal fields are commission, exchange_fee, regulatory_fee, spread, slippage, funding and basis [Certain — read, `v2/src/chronos2/costs/`].

## Read first

- B16's spec (the hand-worked trade, "no cost-free path"), B23's and B24's specs and reports.
- `v2/src/chronos2/costs/model.py`, `venue.py`, `v2/config/venues/ibkr_coinbase_nano_btc.yaml` (read only).
- Nautilus 1.231.0's installed source for `FeeModel`, `add_venue` and `OrderFilled`.

## Deliver

`costs_bridge.py`:
1. **`ChronosFeeModel(venue_name)`**: a Nautilus fee model.
   - Its commission for a fill of `n` contracts is `load_venue(venue_name).fees_per_side(n)`, in USD, as the Money Nautilus expects.
   - It never computes a fee itself.
   - A fractional or zero contract count raises, as B16 does.
2. **`make_venue(engine, venue_name, ...)`**: the only way the spike adds a simulated venue for a priced run. It always attaches `ChronosFeeModel(venue_name)`.
3. **`price_round_trips(fills, venue_name, half_spread, slippage_per_side, funding_rate_path, basis_at_entry, basis_at_exit) -> list[CostBreakdown]`**:
   - pairs the engine's fills into round trips;
   - prices each with `price_trade`;
   - checks that each breakdown's commission + exchange fee + regulatory fee equals the commissions the engine charged on that round trip's two fills, to the cent.

   Spread, slippage, funding and basis aren't engine fees, so they come only from `price_trade`, never from the engine's fill price or its own funding.
4. **`assert_every_fill_priced(engine, venue_name)`**: raises `UnpricedFill` naming the fill if any `OrderFilled` event's commission differs from `ChronosFeeModel`'s value for that fill, or if the venue's fee model isn't a `ChronosFeeModel`.
5. **BUILD_NOTES §5:** how a custom fee model plugs into Nautilus 1.231.0 (the method, its return type, where it's called), found by running it.

## Steps

1. The tests below (red).
2. `ChronosFeeModel`, `make_venue` → the engine-commission tests green.
3. `price_round_trips`, `assert_every_fill_priced` → all green.
4. Report, CHANGELOG, status `needs_review`.

## Known answers and checks

Synthetic bars. Venue `ibkr_coinbase_nano_btc` (0.20 + 0.10 + 0.01 = 0.31 USD per contract per side). The spike's tests run from `v2/spike/` (`TZ=UTC uv run pytest -q`), and v2's suite, lint and guards from `v2/`. v2's lint covers the spike's files too.

**Who runs the spike's tests.** No GitHub check does, and Codex reviews without running them. So:
- The builder installs with `uv sync --frozen` and runs them on GitHub's runner. The report quotes the head commit, the command and the full last line. If the install fails there, the build **halts**; it never reports the tests as passed.
- Before the merge, a session that didn't build it runs B23's, B24's and this build's spike tests on the Mac at the pull request's head commit, and posts the commit, the command and the last line on the pull request. No such comment, or any failure: no merge. The founder's approval is needed for `v2/spike/` anyway.

- **B16's hand-worked trade, through the engine:** long 3 nano BTC, entry 100,000, exit 100,500, held 5 hours. The engine fills at exactly those prices (bars built so the fills land there, with no slippage in the fill model).
  - **Engine commissions:** 0.93 on entry and 0.93 on exit, **1.86** in all. Of that, commission 1.20, exchange 0.60 and regulatory 0.06.
  - **`price_round_trips`** with half-spread 2.50, slippage 1.00 per side, funding 0.001% per hour for 5 hours and no basis returns B16's breakdown exactly: commission 1.20, exchange 0.60, regulatory 0.06, spread 0.15, slippage 0.06, funding 0.15, basis 0. Gross 15.00 and **net 12.78**, to the cent.
- **The short side:** the same trade short, with the price falling 500, gives the same engine commissions (1.86) and funding −0.15 (income), as B16's short case.
- **An unpriced fill fails** (`test_no_unpriced_fill.py`). Each of these makes `assert_every_fill_priced` raise `UnpricedFill`, naming the fill:
  - a venue added directly with `MakerTakerFeeModel(0, 0)`, not through `make_venue`;
  - a `ChronosFeeModel` for the wrong venue (`ibkr_cme_mbt`), whose commissions differ;
  - a fill whose commission was altered after the run, made in the test by building the event list by hand.

  The same run through `make_venue` doesn't raise.
- **No fee arithmetic outside `chronos2.costs`:** an AST scan of `costs_bridge.py` finds no numeric literal used in a fee calculation, and every amount comes from `load_venue` or `price_trade`. The scan is in `test_costs_bridge.py`.

## Not in this build

Funding from real Coinbase data, and Nautilus's own funding settlement (B24 records whether 1.231.0 has it; criterion (e)). Slippage measured from fills (B17's method applies later). IBKR's real commissions, confirmed against paper statements (B26 onward). The spike's tests in CI (as in B23).

## Halt if

- Nautilus 1.231.0 doesn't accept a Python `FeeModel` subclass. Report what it accepts; don't price fees outside the engine and call that a pass.
- The engine's fills can't be made to land at the hand-worked prices without patching the engine.
- Any amount would need a number not in `v2/config/venues/` or B16's arguments.

## For the gate

Criterion (b)'s result. How the custom fee model plugs in on 1.231.0. That spread, slippage, funding and basis are priced outside the engine's fill model, and whether that should change after the spike.

## Why not Codex

It needs no protected file, no PostgreSQL and no new library. But installing the spike's project (`uv sync` in `v2/spike/`) needs the network, which Codex's sandbox on the VPS doesn't have. So it stays with Claude, whose builder runs on GitHub's runner.
