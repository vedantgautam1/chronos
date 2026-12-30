# Sabotage run on the screening wrapper (`v2/src/chronos2/screen/`, B43)

On 30 Dec 2026 UTC the screening tests caught **191 of 292 changes by a failing test**; **3 more timed out** (the tool counts those as caught, so its own summary line reads 194 caught, 66.44%). **98 changes survived: no test noticed them.** The run took 1 hour 39 minutes (06:11–07:50 UTC).

Every candidate was tried (budget 292 of 292; seed 2 only fixes the order). Each copy ran only `tests/screen/`, with a time limit of three times the unmodified run. Run on the founder's instruction of 30 Dec, on `v2-build` at `e9ad0e1` (B43 merged as `340c5e0`), from `v2/` with every dependency group and local PostgreSQL:

```sh
TZ=UTC uv run --frozen python -B -m tools.sabotage.run screen --seed 2 --budget 292 --jobs 4 --output /tmp/<dir>
```

| File | Tried | Survived |
|---|---:|---:|
| `run.py` | 165 | 52 |
| `reprice.py` | 70 | 28 |
| `strategy.py` | 24 | 14 |
| `returns.py` | 33 | 4 |
| **all** | **292** | **98** |

The three timeouts: draw 16 (`reprice.py:104`, `first += HOUR` → `first -= HOUR`, the funding loop never ends), draw 27 (`reprice.py:46`, `1` → `-1`), draw 266 (`run.py:406`, `records["col"] == col` → `!=`).

## What the survivors say, grouped

This is my reading of the table below, not a run. Nothing here has been fixed; this pull request changes no code or test. Each group says what a test would have to pin.

1. **Refusals that no test reaches (about 30 survivors).** Removing the `raise`, or loosening its condition, changes nothing any test sees:
   - `_check`: VectorBT's `year_freq` (fix 5, draw 129), `freq` not matching the bars (131), a window that isn't a whole number of bars (132), capital and notional positive (133, 134, 162, 163, 184), the hypothesis's strategy class (136).
   - `points_of`: an empty grid axis (124, 125). `_strategy_class`: an unknown hypothesis (126). `_prepare`: no bars inside the window (137).
   - `_column`: a signal column that isn't a Series of the right length (138, 139), that has missing values (140), or that isn't boolean (141). Draw 140 is the spec's "look-ahead hook": its known answer is a test, so that test may be passing for another reason. Worth checking first.
   - `_orders`: a stop outside (0, 1) (143, 197). `run_point`: an unknown `kind` (155). `run_sealed`: an unknown trial or the wrong strategy class (157, 159). B46 isn't built, so the door refuses every sealed read first.
   - `reprice.py`: a missing funding rate (31) or basis (32); a stress run without the protected settings (41). `returns.py`: capital must be positive (75, 76, 84). `_booked`: a position left open at the window's end (176).
2. **Costs booked on the wrong bar (8 survivors, `entry_side_costs`: 23, 25, 46, 47, 48, 50, 67, 68).** Doubling the fees, or flipping a sign, in the part of a trade's costs booked on its entry bar survives. The rest goes on the exit bar, so the trade's total is unchanged, and the additive-return identity (Σ returns × capital = Σ trade nets) still holds. No test checks the cost on the entry bar itself (the spec's rule: "entry-side costs are booked on the entry bar; exit-side costs and funding on the exit bar").
3. **Fee scaling for fractional contracts (3, `scaled`: 57, 58, 59).** Dividing commission, exchange fee or regulatory fee by `q` instead of multiplying survives. So the tests' trades either have `q` = 1 or don't price those fees. This is a cost number, and a wrong one would make a strategy cheaper to run.
4. **The funding path (8, `funding_path` and `_at`: 12, 14, 17, 19, 53, 54, 55, 70).** Changing the first funding hour, or how an entry time is rounded to the hour, survives. Probably no test enters off the hour or uses rates that change hour by hour; known answer 4 uses one constant rate.
5. **How each bar goes to VectorBT (13, `_portfolio`: 150, 151, 173, 174, 203, 248–254, 261).**
   - The half-bar `freq` and the sub-bar times (150, 151, 173, 174, 261) feed only VectorBT's own gross statistics, which never leave `screen/`.
   - `fees=0.0` → `1.0` (203): VectorBT's fees are never read either, but the rule "VectorBT runs at zero cost" isn't pinned.
   - The four signal columns handed to the scheduled-exit stop hold, `adjust_sl_args=(signal(0), signal(1), signal(2), signal(3), …)` (248–254): swapping them survives. So round 1's scheduled-exit tests don't tell the columns apart.
6. **The booking checks' boundaries (5, `_booked`: 179, 181, 208, 211; and `_closes_at_open`: 144, 166, 168, 169; `_hold_stop_for_scheduled_exit`: 172).** Mostly `<` against `<=` at a tolerance edge, or the size passed to VectorBT's resolver. Exercising them needs a value exactly at the edge.
7. **The two example strategies (14, `strategy.py`).** `>` against `>=` at a cross (277, 278, 285, 286), the breakout's look-back shift and warm-up (276, 281, 283, 287, 288), and `_stop` (270). Two of them are **look-ahead**, and no test catches them:
   - `above.shift(1)` → `shift(-1)` in the moving-average cross (290, and 292 for `below`).
   - `bars["low"].rolling(n).min().shift(1)` → `shift(-1)` in the breakout's exit (284). The same change on the entry side, `high`, wasn't drawn as a negation; `shift(2)` there survived (281).

   B44's look-ahead kit is the build meant to catch exactly this, on these two strategies; it isn't built yet.
8. **Records and identity (8).** `describe` and `text` returning `None` (9, 29, 51), feeding the cost-configuration hash; the module constant at `reprice.py:56` (28); `_coordinate` (120); `run_sealed`'s return value (123); `_start_all`'s seed `0` → `1` (247); `price_screen_trade`'s constants (64, 69).
9. **One change that provably keeps behaviour:** draw 78, `b.quantity * (±1.0)` → `b.quantity / (±1.0)`. Dividing by ±1 is multiplying by ±1.

## For the founder

- **The cost groups (2, 3, 4) and the look-ahead pair (7) matter most for "easier to pass"**: each is a way a later change could make a strategy look cheaper or better with every test still green. Groups 2–4 are in B43's code. Group 7 belongs to B44, which should list draws 284, 290 and 292 among its known answers.
- **No pass mark is set** (as at G2). A small fix build could pin groups 1–4 with tests only, no code change; `v2/tests/screen/**` is its natural `touches`.
- The open Codex P2 on B43 (repeated grid values crash `run_grid`) is separate; this run doesn't cover it.

## All survivors in draw order

Locations are relative to `v2/src/chronos2/screen/`. Lines start at one and byte columns at zero. Long code is cut at 70 characters.

| Draw | File, line, column | Function | Change | Before | After |
|---:|---|---|---|---|---|
| 9 | `reprice.py:68:8` | `describe` | return None | `return { "half_spread": str(self.half_spread), "slippage": str(self...` | `return None` |
| 12 | `reprice.py:97:8` | `funding_path` | return None | `return []` | `return None` |
| 14 | `reprice.py:100:8` | `funding_path` | Add | `first += HOUR` | `first -= HOUR` |
| 17 | `reprice.py:109:8` | `funding_path` | return None | `return [rates[m] for m in marks]` | `return None` |
| 19 | `reprice.py:117:8` | `_at` | return None | `return value[when]` | `return None` |
| 23 | `reprice.py:176:11` | `entry_side_costs` | Div | `(trade.commission + trade.exchange_fee + trade.regulatory_fee) / 2` | `(trade.commission + trade.exchange_fee + trade.regulatory_fee) * 2` |
| 25 | `reprice.py:178:11` | `entry_side_costs` | Add | `fees + (trade.spread + trade.slippage) * share` | `fees - (trade.spread + trade.slippage) * share` |
| 28 | `reprice.py:56:58` | `(module)` | increment | `0` | `1` |
| 29 | `reprice.py:66:12` | `text` | return None | `return str(value)` | `return None` |
| 31 | `reprice.py:108:12` | `funding_path` | remove raise | `raise ValueError(f"no funding rate for {missing[0].isoformat()}")` | `pass` |
| 32 | `reprice.py:116:12` | `_at` | remove raise | `raise ValueError(f"no basis for {when.isoformat()}")` | `pass` |
| 41 | `reprice.py:158:12` | `price_screen_trade` | remove raise | `raise ValueError(f"stress {costs.stress!r} needs the protected sett...` | `pass` |
| 46 | `reprice.py:176:12` | `entry_side_costs` | Add | `trade.commission + trade.exchange_fee + trade.regulatory_fee` | `trade.commission + trade.exchange_fee - trade.regulatory_fee` |
| 47 | `reprice.py:176:76` | `entry_side_costs` | increment | `2` | `3` |
| 48 | `reprice.py:176:76` | `entry_side_costs` | negate | `2` | `-2` |
| 50 | `reprice.py:178:18` | `entry_side_costs` | Mult | `(trade.spread + trade.slippage) * share` | `(trade.spread + trade.slippage) / share` |
| 51 | `reprice.py:65:16` | `text` | return None | `return {k.isoformat(): str(v) for k, v in sorted(value.items())}` | `return None` |
| 53 | `reprice.py:98:36` | `funding_path` | increment | `0` | `1` |
| 54 | `reprice.py:98:46` | `funding_path` | increment | `0` | `1` |
| 55 | `reprice.py:98:61` | `funding_path` | increment | `0` | `1` |
| 57 | `reprice.py:126:19` | `scaled` | Mult | `venue.commission * q` | `venue.commission / q` |
| 58 | `reprice.py:127:21` | `scaled` | Mult | `venue.exchange_fee * q` | `venue.exchange_fee / q` |
| 59 | `reprice.py:128:23` | `scaled` | Mult | `venue.regulatory_fee * q` | `venue.regulatory_fee / q` |
| 64 | `reprice.py:164:65` | `price_screen_trade` | increment | `1` | `2` |
| 67 | `reprice.py:176:12` | `entry_side_costs` | Add | `trade.commission + trade.exchange_fee` | `trade.commission - trade.exchange_fee` |
| 68 | `reprice.py:178:19` | `entry_side_costs` | Add | `trade.spread + trade.slippage` | `trade.spread - trade.slippage` |
| 69 | `reprice.py:166:33` | `price_screen_trade` | increment | `0` | `1` |
| 70 | `reprice.py:108:60` | `funding_path` | increment | `0` | `1` |
| 75 | `returns.py:61:7` | `net_returns` | comparison 1 | `capital <= 0` | `capital < 0` |
| 76 | `returns.py:62:8` | `net_returns` | remove raise | `raise ValueError("capital must be positive")` | `pass` |
| 78 | `returns.py:42:12` | `bar_pnl` | Mult | `b.quantity * (1.0 if t.side == "long" else -1.0)` | `b.quantity / (1.0 if t.side == 'long' else -1.0)` |
| 84 | `returns.py:61:18` | `net_returns` | increment | `0` | `1` |
| 120 | `run.py:432:4` | `_coordinate` | return None | `return {**ids.code_coordinate(), "engine": f"vectorbt {vbt.__versio...` | `return None` |
| 123 | `run.py:538:4` | `run_sealed` | return None | `return [tid for tid, _ in started]` | `return None` |
| 124 | `run.py:126:7` | `points_of` | Or | `not grid or any(not values for values in grid.values())` | `not grid and any((not values for values in grid.values()))` |
| 125 | `run.py:127:8` | `points_of` | remove raise | `raise Refused("the grid needs at least one value on every axis")` | `pass` |
| 126 | `run.py:137:8` | `_strategy_class` | remove raise | `raise UnknownHypothesis(f"no hypothesis {hypothesis_id}: register i...` | `pass` |
| 129 | `run.py:146:8` | `_check` | remove raise | `raise Refused(f"VectorBT's year_freq must be {YEAR_FREQ} (fix 5)")` | `pass` |
| 131 | `run.py:149:8` | `_check` | remove raise | `raise Refused(f"freq {freq!r} does not match the bars' timeframe {d...` | `pass` |
| 132 | `run.py:152:8` | `_check` | remove raise | `raise Refused("the window must hold a whole number of bars")` | `pass` |
| 133 | `run.py:153:7` | `_check` | Or | `capital <= 0 or notional <= 0` | `capital <= 0 and notional <= 0` |
| 134 | `run.py:154:8` | `_check` | remove raise | `raise Refused("capital and notional must be positive")` | `pass` |
| 136 | `run.py:156:8` | `_check` | remove raise | `raise Refused(f"the hypothesis is not about strategy class {strateg...` | `pass` |
| 137 | `run.py:172:8` | `_prepare` | remove raise | `raise Refused("no bars inside the window")` | `pass` |
| 138 | `run.py:196:7` | `_column` | Or | `not isinstance(col, pd.Series) or len(col) != n` | `not isinstance(col, pd.Series) and len(col) != n` |
| 139 | `run.py:197:8` | `_column` | remove raise | `raise ValueError(f"signals.{name} must be a Series with one value p...` | `pass` |
| 140 | `run.py:199:8` | `_column` | remove raise | `raise ValueError(f"signals.{name} has missing values (the crudest l...` | `pass` |
| 141 | `run.py:201:8` | `_column` | remove raise | `raise ValueError(f"signals.{name} must be boolean, got {col.dtype}")` | `pass` |
| 143 | `run.py:225:8` | `_orders` | remove raise | `raise ValueError(f"stop must be a fraction in (0, 1), got {stop!r}")` | `pass` |
| 144 | `run.py:242:7` | `_closes_at_open` | Or | `le or se` | `le and se` |
| 150 | `run.py:300:11` | `_portfolio` | Div | `run.freq / 2` | `run.freq * 2` |
| 151 | `run.py:301:12` | `_portfolio` | Add | `times.repeat(2) + pd.TimedeltaIndex(np.tile([pd.Timedelta(0), half]...` | `times.repeat(2) - pd.TimedeltaIndex(np.tile([pd.Timedelta(0), half]...` |
| 155 | `run.py:482:8` | `run_point` | remove raise | `raise Refused(f"kind must be one of {KINDS}")` | `pass` |
| 157 | `run.py:528:8` | `run_sealed` | remove raise | `raise UnknownTrial(f"no trial {trial_id}")` | `pass` |
| 159 | `run.py:531:8` | `run_sealed` | remove raise | `raise Refused(f"trial {trial_id} is not a {strategy.name!r} trial")` | `pass` |
| 162 | `run.py:153:7` | `_check` | comparison 1 | `capital <= 0` | `capital < 0` |
| 163 | `run.py:153:23` | `_check` | comparison 1 | `notional <= 0` | `notional < 0` |
| 166 | `run.py:250:62` | `_closes_at_open` | increment | `1.0` | `2.0` |
| 168 | `run.py:250:89` | `_closes_at_open` | increment | `1.0` | `2.0` |
| 169 | `run.py:250:89` | `_closes_at_open` | negate | `1.0` | `-1.0` |
| 172 | `run.py:262:25` | `_hold_stop_for_scheduled_exit` | increment | `0` | `1` |
| 173 | `run.py:300:22` | `_portfolio` | increment | `2` | `3` |
| 174 | `run.py:300:22` | `_portfolio` | negate | `2` | `-2` |
| 176 | `run.py:343:12` | `_booked` | remove raise | `raise ValueError("a position was left open at the window's end")` | `pass` |
| 179 | `run.py:349:11` | `_booked` | comparison 1 | `abs(booked_value - float(run.notional)) > 1e-9 * float(run.notional)` | `abs(booked_value - float(run.notional)) >= 1e-09 * float(run.notional)` |
| 181 | `run.py:356:18` | `_booked` | comparison 1 | `abs(fill - opens[x]) <= 1e-12 * abs(opens[x])` | `abs(fill - opens[x]) < 1e-12 * abs(opens[x])` |
| 184 | `run.py:153:18` | `_check` | increment | `0` | `1` |
| 187 | `run.py:170:14` | `_prepare` | comparison 1 | `times >= start` | `times > start` |
| 191 | `run.py:221:17` | `_orders` | increment | `1` | `2` |
| 192 | `run.py:221:17` | `_orders` | negate | `1` | `-1` |
| 197 | `run.py:224:32` | `_orders` | comparison 1 | `0 < stop < 1` | `0 <= stop < 1` |
| 203 | `run.py:326:13` | `_portfolio` | increment | `0.0` | `1.0` |
| 208 | `run.py:345:19` | `_booked` | negate | `2` | `-2` |
| 211 | `run.py:356:42` | `_booked` | Mult | `1e-12 * abs(opens[x])` | `1e-12 / abs(opens[x])` |
| 215 | `run.py:224:43` | `_orders` | increment | `1` | `2` |
| 247 | `run.py:422:56` | `_start_all` | increment | `0` | `1` |
| 248 | `run.py:321:31` | `_portfolio` | increment | `0` | `1` |
| 249 | `run.py:321:42` | `_portfolio` | increment | `1` | `2` |
| 250 | `run.py:321:42` | `_portfolio` | negate | `1` | `-1` |
| 251 | `run.py:321:53` | `_portfolio` | increment | `2` | `3` |
| 252 | `run.py:321:53` | `_portfolio` | negate | `2` | `-2` |
| 253 | `run.py:321:64` | `_portfolio` | increment | `3` | `4` |
| 254 | `run.py:321:64` | `_portfolio` | negate | `3` | `-3` |
| 261 | `run.py:301:70` | `_portfolio` | increment | `0` | `1` |
| 270 | `strategy.py:53:4` | `_stop` | return None | `return None if stop is None else float(stop)` | `return None` |
| 276 | `strategy.py:95:15` | `warmup_bars` | Add | `int(params["lookback"]) + 1` | `int(params['lookback']) - 1` |
| 277 | `strategy.py:66:17` | `signals` | comparison 1 | `fast > slow` | `fast >= slow` |
| 278 | `strategy.py:67:17` | `signals` | comparison 1 | `fast < slow` | `fast <= slow` |
| 281 | `strategy.py:88:51` | `signals` | increment | `1` | `2` |
| 283 | `strategy.py:89:49` | `signals` | increment | `1` | `2` |
| 284 | `strategy.py:89:49` | `signals` | negate | `1` | `-1` |
| 285 | `strategy.py:90:19` | `signals` | comparison 1 | `bars["close"] > high` | `bars['close'] >= high` |
| 286 | `strategy.py:91:17` | `signals` | comparison 1 | `bars["close"] < low` | `bars['close'] <= low` |
| 287 | `strategy.py:95:41` | `warmup_bars` | increment | `1` | `2` |
| 288 | `strategy.py:95:41` | `warmup_bars` | negate | `1` | `-1` |
| 290 | `strategy.py:68:34` | `signals` | negate | `1` | `-1` |
| 291 | `strategy.py:69:36` | `signals` | increment | `1` | `2` |
| 292 | `strategy.py:69:36` | `signals` | negate | `1` | `-1` |
