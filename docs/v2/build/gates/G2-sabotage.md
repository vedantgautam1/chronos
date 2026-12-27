# G2 — every sabotage survivor, answered

*Appendix to `G2-report.md` §3. The G2 auditor's run, 27 Dec 2026 UTC, with B22's own change-maker (`v2/tools/sabotage/mutate.py`) and its draw (seed 2, at most 150 changes a folder), on `v2-build` at `c04f7d6`. Each change was first judged by its own folder's tests; survivors in `core`, `costs`, `stats`, `oceanus` and `moirai` were then judged by every product test.*

**same behaviour**: the change makes no difference that matters. **covered**: another test, or a check the auditor ran, catches it. **test owed**: nothing catches it; the fix build in decision 2 adds the test. The answers were assigned by the auditor from reading the line; entries marked with the same wording were answered as a group.

| Folder | Tried | Caught | Survived | Same behaviour | Covered | Test owed |
|---|---|---|---|---|---|---|
| `core` | 67 | 50 | 17 | 3 | 4 | 10 |
| `costs` | 130 | 89 | 41 | 0 | 0 | 41 |
| `stats` | 150 | 131 | 19 | 2 | 6 | 11 |
| `slippage` | 64 | 49 | 15 | 2 | 0 | 13 |
| `moirai` | 49 | 32 | 17 | 2 | 5 | 10 |
| `oceanus` | 150 | 92 | 58 | 19 | 0 | 39 |
| `mnemosyne` | 150 | 115 | 35 | 6 | 2 | 27 |
| `fixtures` | 126 | 102 | 24 | 3 | 0 | 21 |
| `research` | 142 | 68 | 74 | 0 | 63 | 11 |
| **All** | **1028** | **728** | **300** | **37** | **80** | **183** |

## `core`

| File, line | Change | Before → after | Answer |
|---|---|---|---|
| `canonical.py:24` | remove raise | `raise ValueError("datetime must be timezone-aware")` → `pass` | **covered** — caught when every product test runs, not only this folder's |
| `canonical.py:26` | remove raise | `raise ValueError("datetime must be in UTC")` → `pass` | **covered** — caught when every product test runs, not only this folder's |
| `canonical.py:29` | Add | `base += f".{dt.microsecond:06d}".rstrip("0")` → `base -= f'.{dt.microsecond:06d}'.rstrip('0')` | **covered** — caught when every product test runs, not only this folder's |
| `canonical.py:49` | return None | `return _canonical(obj.value)` → `return None` | **test owed** — an edge of this check or default is not pinned |
| `canonical.py:57` | return None | `return None` → `return None` | **same behaviour** — the replacement is identical to the original |
| `canonical.py:59` | remove raise | `raise TypeError("sets have no canonical order")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `protected.py:66` | remove raise | `raise ProtectedValuesError(f"{where}: {raw!r} is not a value this file may hold"` → `pass` | **test owed** — this refusal is never exercised by a test |
| `protected.py:113` | remove raise | `raise ProtectedValuesError(f"{path}: 'seal' is empty")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `protected.py:73` | increment | `1` → `2` | **same behaviour** — line number in a message |
| `protected.py:73` | negate | `1` → `-1` | **same behaviour** — line number in a message |
| `protected.py:78` | remove raise | `raise ProtectedValuesError(f"{where}: not a line this reader accepts: {line!r}")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `protected.py:87` | remove raise | `raise ProtectedValuesError(f"{where}: {key!r} is given twice")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `protected.py:82` | And | `block is not None and indent in (None, depth) and raw is not None` → `block is not None or indent in (None, depth) or raw is not None` | **test owed** — an edge of this check or default is not pinned |
| `protected.py:85` | remove raise | `raise ProtectedValuesError(f"{where}: unexpected indentation or nesting")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `timeutil.py:24` | remove raise | `raise ValueError("datetime must be timezone-aware (got a naive datetime)")` → `pass` | **covered** — caught when every product test runs, not only this folder's |
| `timeutil.py:47` | comparison 1 | `start >= end` → `start > end` | **test owed** — an empty range (G1 found this too) |
| `timeutil.py:55` | comparison 1 | `self.start <= ts < self.end` → `self.start < ts < self.end` | **test owed** — a time exactly at the start of a range (G1 found this too) |

## `costs`

| File, line | Change | Before → after | Answer |
|---|---|---|---|
| `model.py:52` | remove raise | `raise ValueError("expected long or short")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `model.py:53` | Or | `type(hours_held) is not int or hours_held < 0` → `type(hours_held) is not int and hours_held < 0` | **test owed** — an edge of this check or default is not pinned |
| `model.py:54` | remove raise | `raise ValueError("hours_held must count hourly accruals")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `model.py:69` | Or | `min(entry_price, exit_price) <= 0 or min(half_spread, slippage_per_side) < 0` → `min(entry_price, exit_price) <= 0 and min(half_spread, slippage_per_side) < 0` | **test owed** — an edge of this check or default is not pinned |
| `model.py:70` | remove raise | `raise ValueError("expected positive prices and nonnegative execution costs")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `model.py:53` | comparison 1 | `hours_held < 0` → `hours_held <= 0` | **test owed** — an edge of this check or default is not pinned |
| `model.py:67` | Or | `not isinstance(amount, Decimal) or not amount.is_finite()` → `not isinstance(amount, Decimal) and (not amount.is_finite())` | **test owed** — an edge of this check or default is not pinned |
| `model.py:68` | remove raise | `raise ValueError("prices, costs and rates must be finite Decimals")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `model.py:69` | comparison 1 | `min(entry_price, exit_price) <= 0` → `min(entry_price, exit_price) < 0` | **test owed** — an edge of this check or default is not pinned |
| `model.py:69` | comparison 1 | `min(half_spread, slippage_per_side) < 0` → `min(half_spread, slippage_per_side) <= 0` | **test owed** — an edge of this check or default is not pinned |
| `model.py:53` | increment | `0` → `1` | **test owed** — an edge of this check or default is not pinned |
| `model.py:69` | increment | `0` → `1` | **test owed** — an edge of this check or default is not pinned |
| `model.py:69` | increment | `0` → `1` | **test owed** — an edge of this check or default is not pinned |
| `model.py:80` | Mult | `2 * quantity * slippage_per_side` → `2 * quantity / slippage_per_side` | **test owed** — THE ONE THAT MATTERS MOST: the slippage charge can be divided instead of multiplied; my hand-worked trade gives the right 0.18 |
| `stress.py:35` | remove raise | `raise ValueError(f"unknown stress mode {mode}")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `stress.py:37` | remove raise | `raise ValueError("adverse funding requires a priced trade")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `stress.py:46` | Or | `not rate.is_finite() or rate < 0` → `not rate.is_finite() and rate < 0` | **test owed** — an edge of this check or default is not pinned |
| `stress.py:47` | remove raise | `raise FundingLevelNotSet(venue.name)` → `pass` | **test owed** — this refusal is never exercised by a test |
| `stress.py:23` | Or | `not factor.is_finite() or factor < 1` → `not factor.is_finite() and factor < 1` | **test owed** — an edge of this check or default is not pinned |
| `stress.py:24` | remove raise | `raise ValueError("invalid friction multiplier")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `stress.py:46` | comparison 1 | `rate < 0` → `rate <= 0` | **test owed** — an edge of this check or default is not pinned |
| `stress.py:23` | comparison 1 | `factor < 1` → `factor <= 1` | **test owed** — an edge of this check or default is not pinned |
| `stress.py:23` | increment | `1` → `2` | **test owed** — an edge of this check or default is not pinned |
| `stress.py:23` | negate | `1` → `-1` | **test owed** — an edge of this check or default is not pinned |
| `units.py:9` | Or | `not Decimal(price).is_finite() or price <= 0` → `not Decimal(price).is_finite() and price <= 0` | **test owed** — an edge of this check or default is not pinned |
| `units.py:10` | remove raise | `raise ValueError("price must be finite and positive")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `units.py:9` | comparison 1 | `price <= 0` → `price < 0` | **test owed** — an edge of this check or default is not pinned |
| `units.py:9` | increment | `0` → `1` | **test owed** — an edge of this check or default is not pinned |
| `venue.py:17` | remove raise | `raise ValueError("duplicate venue key")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `venue.py:44` | remove raise | `raise ValueError("invalid contract name")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `venue.py:46` | Or | `not isinstance(data, dict) or data.keys() != { "multiplier", "commission", "exch` → `not isinstance(data, dict) and data.keys() != {'multiplier', 'commission', 'exch` | **test owed** — an edge of this check or default is not pinned |
| `venue.py:53` | remove raise | `raise ValueError("invalid venue fields")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `venue.py:78` | comparison 1 | `values["multiplier"] <= 0` → `values['multiplier'] < 0` | **test owed** — an edge of this check or default is not pinned |
| `venue.py:79` | remove raise | `raise ValueError("multiplier must be positive")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `venue.py:59` | Or | `not isinstance(item, dict) or not required <= item.keys() <= required \| flags.k` → `not isinstance(item, dict) and (not required <= item.keys() <= required \| flags` | **test owed** — an edge of this check or default is not pinned |
| `venue.py:62` | remove raise | `raise ValueError(f"invalid {key} metadata")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `venue.py:64` | Or | `source.scheme != "https" or not source.hostname` → `source.scheme != 'https' and (not source.hostname)` | **test owed** — an edge of this check or default is not pinned |
| `venue.py:65` | remove raise | `raise ValueError(f"invalid {key} source")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `venue.py:72` | And | `key == "funding" and value in ("hourly", "none")` → `key == 'funding' or value in ('hourly', 'none')` | **test owed** — an edge of this check or default is not pinned |
| `venue.py:69` | remove raise | `raise ValueError(f"invalid {flag}")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `venue.py:60` | comparison 2 | `required <= item.keys() <= required \| flags.keys()` → `required <= item.keys() < required \| flags.keys()` | **test owed** — an edge of this check or default is not pinned |

## `stats`

| File, line | Change | Before → after | Answer |
|---|---|---|---|
| `core.py:103` | comparison 1 | `rng.random(N) < p` → `rng.random(N) <= p` | **same behaviour** — the random number would have to equal p exactly |
| `core.py:163` | increment | `0.0` → `1.0` | **test owed** — an edge of this check or default is not pinned |
| `core.py:106` | increment | `0` → `1` | **covered** — v1 parity test on Linux CI; skipped on this Mac |
| `core.py:211` | comparison 1 | `r.size < 2` → `r.size <= 2` | **test owed** — an edge of this check or default is not pinned |
| `core.py:107` | Add | `jump[seg] + (np.arange(N) - seg)` → `jump[seg] - (np.arange(N) - seg)` | **covered** — v1 parity test on Linux CI; my own check that blocks run forward (0.8036 against 0.804) |
| `core.py:93` | Sub | `1.0 - i / N` → `1.0 + i / N` | **covered** — v1 parity test on Linux CI; my exact Markov-chain variance (agrees to 4e-15) |
| `core.py:140` | increment | `1.0` → `2.0` | **test owed** — an edge of this check or default is not pinned |
| `core.py:211` | increment | `2` → `3` | **test owed** — an edge of this check or default is not pinned |
| `core.py:150` | negate | `1.0` → `-1.0` | **test owed** — an edge of this check or default is not pinned |
| `core.py:212` | return None | `return 3.0` → `return None` | **test owed** — an edge of this check or default is not pinned |
| `core.py:132` | negate | `3` → `-3` | **test owed** — an edge of this check or default is not pinned |
| `core.py:104` | increment | `0` → `1` | **covered** — v1 parity test on Linux CI |
| `core.py:107` | Sub | `np.arange(N) - seg` → `np.arange(N) + seg` | **covered** — v1 parity test on Linux CI; my own check that blocks run forward (0.8036 against 0.804) |
| `core.py:211` | negate | `2` → `-2` | **test owed** — an edge of this check or default is not pinned |
| `core.py:199` | Or | `r.size < 2 or r.std() == 0` → `r.size < 2 and r.std() == 0` | **test owed** — an edge of this check or default is not pinned |
| `core.py:50` | comparison 1 | `abs(rho) < 1e-15` → `abs(rho) <= 1e-15` | **same behaviour** — only a correlation of exactly 1e-15 differs |
| `ranks.py:34` | remove raise | `raise ValueError(f"null must be one-dimensional, got shape {values.shape}")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `core.py:163` | increment | `3.0` → `4.0` | **test owed** — an edge of this check or default is not pinned |
| `core.py:110` | increment | `5` → `6` | **covered** — v1 parity test on Linux CI |

## `slippage`

| File, line | Change | Before → after | Answer |
|---|---|---|---|
| `measure.py:19` | increment | `50` → `51` | **same behaviour** — one extra digit of working precision |
| `measure.py:29` | remove raise | `raise ValueError("no adjacent opposite-aggressor trades in window")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `tape.py:13` | remove raise | `raise ValueError("expected a decimal amount") from exc` → `pass` | **test owed** — this refusal is never exercised by a test |
| `tape.py:23` | Or | `not frame.columns.is_unique or not { "at", "price", "size", "aggressor", } <= se` → `not frame.columns.is_unique and (not {'at', 'price', 'size', 'aggressor'} <= set` | **test owed** — an edge of this check or default is not pinned |
| `tape.py:29` | remove raise | `raise ValueError("expected at, price, size and aggressor")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `tape.py:50` | comparison 1 | `start >= end` → `start > end` | **test owed** — an edge of this check or default is not pinned |
| `tape.py:51` | remove raise | `raise ValueError("empty or reversed window")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `tape.py:48` | Or | `not isinstance(boundary, datetime) or str(boundary.tzinfo) != "UTC"` → `not isinstance(boundary, datetime) and str(boundary.tzinfo) != 'UTC'` | **test owed** — an edge of this check or default is not pinned |
| `tape.py:49` | remove raise | `raise ValueError("expected UTC window endpoints")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `tape.py:57` | increment | `0` → `1` | **test owed** — the route for a tape that is out of time order is never run by a test |
| `tape.py:57` | comparison 1 | `self._times >= start` → `self._times > start` | **test owed** — the route for a tape that is out of time order is never run by a test |
| `tape.py:57` | comparison 1 | `self._times < end` → `self._times <= end` | **test owed** — the route for a tape that is out of time order is never run by a test |
| `walk.py:29` | remove raise | `raise ValueError("expected buy or sell")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `walk.py:31` | increment | `50` → `51` | **same behaviour** — one extra digit of working precision |
| `walk.py:41` | comparison 1 | `available < remaining` → `available <= remaining` | **test owed** — an edge of this check or default is not pinned |

## `moirai`

| File, line | Change | Before → after | Answer |
|---|---|---|---|
| `fragmentation.py:93` | return None | `return build_warning( hypothesis_id, sr_hat, T, V, skew, kurt, sibling_ids=direc` → `return None` | **covered** — caught when every product test runs, not only this folder's |
| `fragmentation.py:63` | return None | `return None` → `return None` | **same behaviour** — the replacement is identical to the original |
| `fragmentation.py:82` | increment | `0.0` → `1.0` | **covered** — caught when every product test runs, not only this folder's |
| `fragmentation.py:83` | increment | `3.0` → `4.0` | **covered** — caught when every product test runs, not only this folder's |
| `fragmentation.py:83` | negate | `3.0` → `-3.0` | **covered** — caught when every product test runs, not only this folder's |
| `fragmentation.py:90` | return None | `return None` → `return None` | **same behaviour** — the replacement is identical to the original |
| `fragmentation.py:102` | Sub | `second - lineage` → `second + lineage` | **covered** — caught when every product test runs, not only this folder's |
| `fragmentation.py:71` | increment | `1` → `2` | **test owed** — an edge of this check or default is not pinned |
| `fragmentation.py:71` | negate | `1` → `-1` | **test owed** — an edge of this check or default is not pinned |
| `legacy_grid.py:29` | Or | `not description or not str(description).strip()` → `not description and (not str(description).strip())` | **test owed** — an edge of this check or default is not pinned |
| `legacy_grid.py:30` | remove raise | `raise GridUnparseable("empty or absent grid description")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `legacy_grid.py:57` | And | `spec.startswith("[") and spec.endswith("]")` → `spec.startswith('[') or spec.endswith(']')` | **test owed** — an edge of this check or default is not pinned |
| `legacy_grid.py:35` | remove raise | `raise GridUnparseable(f"empty grid segment in {description!r}")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `legacy_grid.py:37` | Or | `not sep or not name.strip()` → `not sep and (not name.strip())` | **test owed** — an edge of this check or default is not pinned |
| `legacy_grid.py:38` | remove raise | `raise GridUnparseable(f"segment is not '<axis> in <spec>': {token!r}")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `legacy_grid.py:60` | remove raise | `raise GridUnparseable(f"empty value list {spec!r}")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `legacy_grid.py:64` | remove raise | `raise GridUnparseable(f"non-integer value in list {spec!r}") from exc` → `pass` | **test owed** — this refusal is never exercised by a test |

## `oceanus`

| File, line | Change | Before → after | Answer |
|---|---|---|---|
| `clean.py:160` | comparison 1 | `o <= 0` → `o < 0` | **test owed** — an edge of this check or default is not pinned |
| `schema.py:161` | remove raise | `raise ValueError("open_time has missing values")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `loaders/_common.py:221` | Sub | `n - 1` → `n + 1` | **same behaviour** — row number in a message |
| `loaders/_common.py:83` | increment | `0` → `1` | **test owed** — an edge of this check or default is not pinned |
| `clean.py:164` | increment | `0` → `1` | **test owed** — an edge of this check or default is not pinned |
| `loaders/_common.py:141` | remove raise | `raise LoaderError(f"{older[-1].name} has no record, so {version.name}'s file his` → `pass` | **test owed** — this refusal is never exercised by a test |
| `store.py:106` | Or | `table.schema.metadata or {}` → `table.schema.metadata and {}` | **test owed** — an edge of this check or default is not pinned |
| `schema.py:84` | comparison 1 | `self.low > self.high` → `self.low >= self.high` | **test owed** — a flat bar (high equals low) |
| `loaders/_common.py:211` | negate | `1` → `-1` | **same behaviour** — wording of a message |
| `validate.py:132` | Sub | `len(naive_rows) - 5` → `len(naive_rows) + 5` | **same behaviour** — count in a message |
| `store.py:49` | increment | `16` → `17` | **same behaviour** — size of the pieces hashed; the hash of the whole is the same |
| `loaders/_common.py:221` | increment | `1` → `2` | **same behaviour** — row number in a message |
| `schema.py:94` | comparison 1 | `self.volume < 0` → `self.volume <= 0` | **test owed** — an edge of this check or default is not pinned |
| `schema.py:90` | comparison 1 | `self.low <= self.close <= self.high` → `self.low < self.close <= self.high` | **test owed** — an edge of this check or default is not pinned |
| `loaders/_common.py:162` | remove raise | `raise LoaderError(f"the file is not UTF-8 text: {exc}") from exc` → `pass` | **test owed** — this refusal is never exercised by a test |
| `clean.py:164` | comparison 1 | `v < 0` → `v <= 0` | **test owed** — an edge of this check or default is not pinned |
| `validate.py:202` | comparison 1 | `h < lo` → `h <= lo` | **test owed** — a flat bar (high equals low) |
| `validate.py:156` | negate | `1` → `-1` | **same behaviour** — wording of a message |
| `validate.py:227` | increment | `0` → `1` | **test owed** — an edge of this check or default is not pinned |
| `validate.py:205` | comparison 2 | `lo <= o <= h` → `lo <= o < h` | **test owed** — an edge of this check or default is not pinned |
| `validate.py:130` | comparison 1 | `len(naive_rows) > 5` → `len(naive_rows) >= 5` | **same behaviour** — when a summary message appears |
| `loaders/_common.py:168` | remove raise | `raise LoaderError("the file has no data rows")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `store.py:49` | increment | `1` → `2` | **same behaviour** — size of the pieces hashed; the hash of the whole is the same |
| `loaders/_common.py:77` | increment | `0` → `1` | **test owed** — an edge of this check or default is not pinned |
| `loaders/_common.py:78` | increment | `1` → `2` | **test owed** — an edge of this check or default is not pinned |
| `store.py:238` | return None | `return []` → `return None` | **test owed** — an edge of this check or default is not pinned |
| `validate.py:132` | increment | `5` → `6` | **same behaviour** — count in a message |
| `store.py:181` | remove raise | `raise ValueError(f"cannot hash a frame without {missing}")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `loaders/_common.py:217` | increment | `0` → `1` | **test owed** — an edge of this check or default is not pinned |
| `validate.py:227` | comparison 1 | `closes[i - 1] > 0` → `closes[i - 1] >= 0` | **test owed** — an edge of this check or default is not pinned |
| `loaders/_common.py:222` | remove raise | `raise LoaderError(f"row {n}: timestamp is earlier than row {n - 1} (the file is ` → `pass` | **test owed** — this refusal is never exercised by a test |
| `store.py:104` | remove raise | `raise FileExistsError(f"{path} already exists; versions are never overwritten")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `loaders/_common.py:222` | increment | `1` → `2` | **same behaviour** — row number in a message |
| `store.py:172` | comparison 1 | `chunk >= _BULK_TIMES[1]` → `chunk > _BULK_TIMES[1]` | **same behaviour** — both routes write the same text at the boundary [Likely] |
| `loaders/_common.py:222` | negate | `1` → `-1` | **same behaviour** — row number in a message |
| `door.py:193` | comparison 1 | `last >= seal` → `last > seal` | **same behaviour** — cannot be reached: the range check above already refused; a second lock on the same door |
| `clean.py:177` | increment | `1` → `2` | **test owed** — an edge of this check or default is not pinned |
| `clean.py:177` | negate | `1` → `-1` | **test owed** — an edge of this check or default is not pinned |
| `validate.py:226` | increment | `1` → `2` | **test owed** — an edge of this check or default is not pinned |
| `schema.py:82` | increment | `0` → `1` | **test owed** — an edge of this check or default is not pinned |
| `validate.py:132` | negate | `5` → `-5` | **same behaviour** — count in a message |
| `validate.py:214` | comparison 1 | `lo <= c <= h` → `lo < c <= h` | **test owed** — an edge of this check or default is not pinned |
| `door.py:118` | return None | `return None` → `return None` | **same behaviour** — the replacement is identical to the original |
| `loaders/_common.py:141` | negate | `1` → `-1` | **test owed** — an edge of this check or default is not pinned |
| `clean.py:206` | remove raise | `raise ValueError("the report names no series (key), so the bar step is unknown")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `clean.py:162` | comparison 1 | `lo <= 0` → `lo < 0` | **test owed** — an edge of this check or default is not pinned |
| `clean.py:161` | increment | `0` → `1` | **test owed** — an edge of this check or default is not pinned |
| `clean.py:163` | comparison 1 | `c <= 0` → `c < 0` | **test owed** — an edge of this check or default is not pinned |
| `validate.py:130` | increment | `5` → `6` | **same behaviour** — when a summary message appears |
| `clean.py:204` | remove raise | `raise TypeError(f"report must be a ValidationReport, got {type(report).__name__}` → `pass` | **test owed** — this refusal is never exercised by a test |
| `clean.py:159` | comparison 1 | `c > h` → `c >= h` | **test owed** — a bar that closes exactly at its high |
| `store.py:172` | comparison 1 | `chunk < _BULK_TIMES[0]` → `chunk <= _BULK_TIMES[0]` | **same behaviour** — both routes write the same text at the boundary [Likely] |
| `loaders/_common.py:154` | negate | `2` → `-2` | **same behaviour** — layout of a record file |
| `loaders/_common.py:208` | increment | `0` → `1` | **test owed** — an edge of this check or default is not pinned |
| `clean.py:215` | remove raise | `raise ValueError( f"the report does not describe this frame: its row {issue.row}` → `pass` | **test owed** — this refusal is never exercised by a test |
| `store.py:201` | comparison 1 | `len(instruments) > 1` → `len(instruments) >= 1` | **test owed** — an edge of this check or default is not pinned |
| `clean.py:178` | comparison 1 | `moves > policy.outlier_threshold` → `moves >= policy.outlier_threshold` | **test owed** — an edge of this check or default is not pinned |
| `validate.py:234` | negate | `1` → `-1` | **same behaviour** — wording of a message |

## `mnemosyne`

| File, line | Change | Before → after | Answer |
|---|---|---|---|
| `audit.py:102` | increment | `1` → `2` | **test owed** — the row number the audit names is not asserted |
| `result.py:92` | return None | `return NotImplemented` → `return None` | **same behaviour** — both compare as "not equal" |
| `store.py:95` | And | `isinstance(v, Decimal) and v.is_finite() and v.as_tuple().exponent <= 0` → `isinstance(v, Decimal) or v.is_finite() or v.as_tuple().exponent <= 0` | **test owed** — an edge of this check or default is not pinned |
| `store.py:204` | remove raise | `raise` → `pass` | **test owed** — this refusal is never exercised by a test |
| `ids.py:176` | remove raise | `raise RuntimeError( f"git {' '.join(args)} failed in {v2_dir}: {(done.stderr or ` → `pass` | **test owed** — this refusal is never exercised by a test |
| `store.py:117` | And | `isinstance(a, str) and a` → `isinstance(a, str) or a` | **test owed** — an edge of this check or default is not pinned |
| `migrate.py:75` | increment | `4` → `5` | **same behaviour** — wording of a message |
| `lineage.py:107` | return None | `return False` → `return None` | **same behaviour** — None and False both read as "not siblings" |
| `ontology.py:211` | remove raise | `raise ValueError("note must be a string or None")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `store.py:52` | increment | `1` → `2` | **test owed** — an edge of this check or default is not pinned |
| `lineage.py:59` | return None | `return None` → `return None` | **same behaviour** — the replacement is identical to the original |
| `ids.py:66` | Or | `not isinstance(values, (list, tuple)) or not values` → `not isinstance(values, (list, tuple)) and (not values)` | **test owed** — an edge of this check or default is not pinned |
| `store.py:100` | comparison 1 | `t.contracts > 0` → `t.contracts >= 0` | **test owed** — an edge of this check or default is not pinned |
| `audit.py:98` | increment | `0` → `1` | **test owed** — a deleted FIRST row is not tested |
| `lineage.py:105` | return None | `return False` → `return None` | **same behaviour** — None and False both read as "not siblings" |
| `ids.py:91` | remove raise | `raise ValueError("window must be a (start, end) pair")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `store.py:198` | remove raise | `raise UnknownTrial(f"no trial {tid}: register it before storing its result") fro` → `pass` | **test owed** — this refusal is never exercised by a test |
| `store.py:102` | comparison 1 | `getattr(t, c) >= 0` → `getattr(t, c) > 0` | **test owed** — a cost of exactly zero; my end-to-end run stored several |
| `store.py:124` | comparison 1 | `require_utc(start) < require_utc(end)` → `require_utc(start) <= require_utc(end)` | **test owed** — an edge of this check or default is not pinned |
| `result.py:62` | Add | `self.start + self.n * self.step` → `self.start - self.n * self.step` | **test owed** — the end time of a result calendar is never asserted |
| `lineage.py:93` | negate | `1` → `-1` | **same behaviour** — last item and second item of a pair are the same item |
| `store.py:111` | And | `isinstance(cal, Calendar) and isinstance(fp, Footprint)` → `isinstance(cal, Calendar) or isinstance(fp, Footprint)` | **test owed** — an edge of this check or default is not pinned |
| `store.py:200` | remove raise | `raise ResultRefused(f"trial {tid} already has a stored result") from None` → `pass` | **test owed** — this refusal is never exercised by a test |
| `ids.py:61` | Or | `not isinstance(grid, dict) or not grid` → `not isinstance(grid, dict) and (not grid)` | **test owed** — an edge of this check or default is not pinned |
| `ids.py:35` | negate | `3` → `-3` | **covered** — read by the test that needs a git checkout, which my copies are not; it passes in the full run |
| `audit.py:102` | negate | `1` → `-1` | **test owed** — the row number the audit names is not asserted |
| `ids.py:67` | remove raise | `raise ValueError(f"grid axis {axis!r} must be a non-empty list of values")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `migrate.py:58` | remove raise | `raise MigrationError( f"the migrations folder {directory} does not exist or is n` → `pass` | **test owed** — this refusal is never exercised by a test |
| `store.py:100` | And | `t.side in ("long", "short") and type(t.contracts) is int and t.contracts > 0` → `t.side in ('long', 'short') or type(t.contracts) is int or t.contracts > 0` | **test owed** — an edge of this check or default is not pinned |
| `ids.py:105` | remove raise | `raise TypeError("seed must be an int")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `store.py:213` | remove raise | `raise UnknownResult(f"no stored result for trial {trial_id}")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `store.py:113` | increment | `0` → `1` | **test owed** — an edge of this check or default is not pinned |
| `ontology.py:104` | return None | `return row_hash` → `return None` | **test owed** — an edge of this check or default is not pinned |
| `ids.py:35` | increment | `3` → `4` | **covered** — read by the test that needs a git checkout, which my copies are not; it passes in the full run |
| `ids.py:64` | Or | `not isinstance(axis, str) or not axis` → `not isinstance(axis, str) and (not axis)` | **test owed** — an edge of this check or default is not pinned |

## `fixtures`

| File, line | Change | Before → after | Answer |
|---|---|---|---|
| `generator.py:77` | comparison 1 | `n_bars < 2` → `n_bars <= 2` | **test owed** — an edge of this check or default is not pinned |
| `generator.py:78` | remove raise | `raise ValueError(f"n_bars must be >= 2, got {n_bars}")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `generator.py:79` | comparison 1 | `ann_vol <= 0` → `ann_vol < 0` | **test owed** — an edge of this check or default is not pinned |
| `generator.py:80` | remove raise | `raise ValueError(f"ann_vol must be > 0, got {ann_vol}")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `generator.py:132` | comparison 1 | `rng.random(n_bars) < (1.0 / half_life_bars)` → `rng.random(n_bars) <= 1.0 / half_life_bars` | **same behaviour** — the random number would have to equal the threshold exactly |
| `generator.py:159` | remove raise | `raise ValueError(f"n_bars must be >= 2, got {n_bars}")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `generator.py:160` | comparison 1 | `ann_vol <= 0` → `ann_vol < 0` | **test owed** — an edge of this check or default is not pinned |
| `generator.py:161` | remove raise | `raise ValueError(f"ann_vol must be > 0, got {ann_vol}")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `generator.py:162` | comparison 1 | `half_life_days <= 0` → `half_life_days < 0` | **test owed** — an edge of this check or default is not pinned |
| `generator.py:163` | remove raise | `raise ValueError(f"half_life_days must be > 0, got {half_life_days}")` → `pass` | **test owed** — this refusal is never exercised by a test |
| `generator.py:187` | return None | `return 0.0` → `return None` | **test owed** — an edge of this check or default is not pinned |
| `generator.py:77` | increment | `2` → `3` | **test owed** — an edge of this check or default is not pinned |
| `generator.py:77` | negate | `2` → `-2` | **test owed** — an edge of this check or default is not pinned |
| `generator.py:158` | negate | `2` → `-2` | **test owed** — an edge of this check or default is not pinned |
| `generator.py:173` | increment | `1.0` → `2.0` | **test owed** — an edge of this check or default is not pinned |
| `generator.py:173` | negate | `1.0` → `-1.0` | **test owed** — an edge of this check or default is not pinned |
| `generator.py:186` | increment | `0` → `1` | **test owed** — an edge of this check or default is not pinned |
| `generator.py:187` | increment | `0.0` → `1.0` | **test owed** — an edge of this check or default is not pinned |
| `touchstone_schema.py:68` | return None | `return value` → `return None` | **same behaviour** — nothing uses the returned value |
| `touchstone_schema.py:76` | return None | `return value` → `return None` | **same behaviour** — nothing uses the returned value |
| `touchstone_schema.py:199` | return None | `return doc` → `return None` | **test owed** — an edge of this check or default is not pinned |
| `touchstone_schema.py:105` | Or | `not isinstance(arguments, dict) or not arguments` → `not isinstance(arguments, dict) and (not arguments)` | **test owed** — an edge of this check or default is not pinned |
| `touchstone_schema.py:112` | Or | `not isinstance(n_bars, int) or _utc("world.arguments.start", arguments.get("star` → `not isinstance(n_bars, int) and _utc('world.arguments.start', arguments.get('sta` | **test owed** — an edge of this check or default is not pinned |
| `touchstone_schema.py:181` | And | `isinstance(digest, str) and len(digest) == 64 and set(digest) <= set("0123456789` → `isinstance(digest, str) or len(digest) == 64 or set(digest) <= set('0123456789ab` | **test owed** — an edge of this check or default is not pinned |

## `research`

| File, line | Change | Before → after | Answer |
|---|---|---|---|
| `bitstamp_input.py:8` | Div | `Path(__file__).resolve().parents[4] / "data" / "b21"` → `Path(__file__).resolve().parents[4] / 'data' * 'b21'` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_input.py:32` | comparison 1 | `__name__ == "__main__"` → `__name__ != '__main__'` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_input.py:8` | Div | `Path(__file__).resolve().parents[4] / "data"` → `Path(__file__).resolve().parents[4] * 'data'` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_input.py:11` | increment | `2020` → `2021` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_input.py:11` | negate | `2020` → `-2020` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_input.py:12` | increment | `2021` → `2022` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_input.py:12` | negate | `2021` → `-2021` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_input.py:13` | increment | `2022` → `2023` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_input.py:13` | negate | `2022` → `-2022` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_input.py:14` | increment | `2023` → `2024` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_input.py:14` | negate | `2023` → `-2023` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_input.py:15` | increment | `2024` → `2025` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_input.py:15` | negate | `2024` → `-2024` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_input.py:16` | increment | `2025` → `2026` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_input.py:16` | negate | `2025` → `-2025` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_input.py:17` | increment | `2026` → `2027` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_input.py:17` | negate | `2026` → `-2026` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_input.py:23` | Div | `INBOX / f"bitstamp_btcusd_1min_{year}.csv"` → `INBOX * f'bitstamp_btcusd_1min_{year}.csv'` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_input.py:24` | comparison 1 | `sha256(path.read_bytes()).hexdigest() != expected` → `sha256(path.read_bytes()).hexdigest() == expected` | **test owed** — the check on the downloaded file has no test; I checked both fingerprints myself |
| `bitstamp_input.py:25` | remove raise | `raise ValueError(f"Bitstamp SHA-256 mismatch for {year}")` → `pass` | **test owed** — the check on the downloaded file has no test; I checked both fingerprints myself |
| `bitstamp_input.py:27` | comparison 1 | `loaded.sha256 != expected` → `loaded.sha256 == expected` | **test owed** — the check on the downloaded file has no test; I checked both fingerprints myself |
| `bitstamp_input.py:28` | remove raise | `raise ValueError(f"Bitstamp file changed during load for {year}")` → `pass` | **test owed** — the check on the downloaded file has no test; I checked both fingerprints myself |
| `bitstamp_input.py:8` | increment | `4` → `5` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_input.py:8` | negate | `4` → `-4` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:68` | comparison 1 | `__name__ == "__main__"` → `__name__ != '__main__'` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:28` | increment | `2026` → `2027` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:28` | negate | `2026` → `-2026` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:35` | Or | `fp.partial or len(frame) != (end - start).days * 1440` → `fp.partial and len(frame) != (end - start).days * 1440` | **test owed** — the check on the downloaded file has no test; I checked both fingerprints myself |
| `bitstamp_results.py:36` | remove raise | `raise ValueError(f"Incomplete Bitstamp clock grid in {y}")` → `pass` | **test owed** — the check on the downloaded file has no test; I checked both fingerprints myself |
| `bitstamp_results.py:44` | comparison 1 | `y == 2024` → `y != 2024` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:60` | Add | `"\nZero-volume minutes by year — " + ", ".join(zeros) + "."` → `'\nZero-volume minutes by year — ' + ', '.join(zeros) - '.'` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:29` | increment | `1` → `2` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:29` | negate | `1` → `-1` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:29` | increment | `1` → `2` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:29` | negate | `1` → `-1` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:35` | comparison 1 | `len(frame) != (end - start).days * 1440` → `len(frame) == (end - start).days * 1440` | **test owed** — the check on the downloaded file has no test; I checked both fingerprints myself |
| `bitstamp_results.py:44` | increment | `2024` → `2025` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:44` | negate | `2024` → `-2024` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:60` | Add | `"\nZero-volume minutes by year — " + ", ".join(zeros)` → `'\nZero-volume minutes by year — ' - ', '.join(zeros)` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:35` | Mult | `(end - start).days * 1440` → `(end - start).days / 1440` | **test owed** — the check on the downloaded file has no test; I checked both fingerprints myself |
| `bitstamp_results.py:50` | Add | `"\|---:" * 11 + "\|"` → `'\|---:' * 11 - '\|'` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:30` | Add | `y + 1` → `y - 1` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:30` | increment | `4` → `5` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:30` | negate | `4` → `-4` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:35` | increment | `1440` → `1441` | **test owed** — the check on the downloaded file has no test; I checked both fingerprints myself |
| `bitstamp_results.py:35` | negate | `1440` → `-1440` | **test owed** — the check on the downloaded file has no test; I checked both fingerprints myself |
| `bitstamp_results.py:50` | Mult | `"\|---:" * 11` → `'\|---:' / 11` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:65` | Or | `shortest(values) or 'no qualifying horizon through 24 h'` → `shortest(values) and 'no qualifying horizon through 24 h'` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:30` | increment | `1` → `2` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:30` | negate | `1` → `-1` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:35` | Sub | `end - start` → `end + start` | **test owed** — the check on the downloaded file has no test; I checked both fingerprints myself |
| `bitstamp_results.py:37` | increment | `0` → `1` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:38` | comparison 1 | `y == 2026` → `y != 2026` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:45` | increment | `60` → `61` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:45` | negate | `60` → `-60` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:50` | increment | `11` → `12` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:50` | negate | `11` → `-11` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:38` | increment | `2026` → `2027` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:38` | negate | `2026` → `-2026` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:38` | comparison 1 | `frame.volume == 0` → `frame.volume != 0` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `bitstamp_results.py:38` | increment | `0` → `1` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `cost_feasibility.py:15` | increment | `2` → `3` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `cost_feasibility.py:15` | negate | `2` → `-2` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `cost_feasibility.py:15` | increment | `5` → `6` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `cost_feasibility.py:15` | negate | `5` → `-5` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `cost_feasibility.py:15` | increment | `10` → `11` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `cost_feasibility.py:15` | negate | `10` → `-10` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `cost_feasibility.py:16` | increment | `2020` → `2021` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `cost_feasibility.py:16` | negate | `2020` → `-2020` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `cost_feasibility.py:20` | increment | `1` → `2` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `cost_feasibility.py:20` | increment | `1` → `2` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `cost_feasibility.py:48` | comparison 1 | `abs(median - 24.4) > 0.5` → `abs(median - 24.4) >= 0.5` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `cost_feasibility.py:48` | comparison 1 | `abs(mean - 37.0) > 0.5` → `abs(mean - 37.0) >= 0.5` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |
| `cost_feasibility.py:21` | increment | `1` → `2` | **covered** — the script that prints B21's tables; I rebuilt all 288 rows without it |

## `v2/tools/guards` (outside B22's reach; a draw of 48, 16 survived)

| File, line | Change | Before → after | Answer |
|---|---|---|---|
| `checks.py:248` | return None | `return []` → `return None` | **same behaviour** — the caller reads None and an empty list alike [Likely] |
| `checks.py:935` | negate | `8` → `-8` | **same behaviour** — length of a commit id in a message |
| `checks.py:699` | increment | `1` → `2` | **test owed** — an instruction file in a folder: which part of the path is its name |
| `gitrepo.py:304` | Or | `path or 'spec'` → `path and 'spec'` | **same behaviour** — wording of a message |
| `gitrepo.py:314` | increment | `1` → `2` | **test owed** — a one-line list in a spec header |
| `checks.py:362` | negate | `8` → `-8` | **same behaviour** — length of a commit id in a message |
| `gitrepo.py:46` | return None | `return f"{self.guard}: {self.message}"` → `return None` | **same behaviour** — how a finding prints |
| `checks.py:379` | negate | `8` → `-8` | **same behaviour** — length of a commit id in a message |
| `checks.py:371` | negate | `8` → `-8` | **same behaviour** — length of a commit id in a message |
| `earlier_tests.py:180` | return None | `return f"pytest exited {result.returncode} with no failure recorded:\n{result.ou` → `return None` | **test owed** — **matters:** a test run that crashes without recording a failure must still count as a failure |
| `gitrepo.py:236` | return None | `return self._git_ok("cat-file", "-e", f"{sha}:{path}")` → `return None` | **test owed** — **matters:** a move of `main` must bring a NEW gate report; nothing tests that an old one is refused |
| `checks.py:654` | remove raise | `raise GuardError(f"{path} at {sha[:8]} is not valid TOML: {exc}")` → `pass` | **test owed** — an unreadable `pyproject.toml` |
| `gitrepo.py:204` | comparison 1 | `len(parents) > 1` → `len(parents) >= 1` | **test owed** — which commits count as merges |
| `checks.py:158` | And | `re.match(r"^gate/g\d+$", head) and base == "v2-build"` → `re.match('^gate/g\\d+$', head) or base == 'v2-build'` | **test owed** — **matters:** a `gate/` branch aimed at `main` must be refused |
| `checks.py:475` | increment | `8` → `9` | **same behaviour** — length of a commit id in a message |
| `checks.py:846` | And | `body and AUTOUSE.search(body)` → `body or AUTOUSE.search(body)` | **same behaviour** — a note, not a failure [Likely] |

## `v2/tools/loop` (outside B22's reach; a draw of 32, 13 survived)

| File, line | Change | Before → after | Answer |
|---|---|---|---|
| `chain.py:1165` | Or | `not own or any(p.state not in (*REVIEW_READY, "halted") for p in own)` → `not own and any((p.state not in (*REVIEW_READY, 'halted') for p in own))` | **test owed** — when the loop asks for the next build while others are open |
| `chain.py:1097` | Or | `runs.get("workflow_runs") or []` → `runs.get('workflow_runs') and []` | **test owed** — reading the live test run of `v2-build`; the reading code is tested only through stand-ins. A wrong answer stops merging, it does not start it |
| `chain.py:987` | increment | `0` → `1` | **test owed** — ticks default when a status file has none |
| `lock.py:274` | Or | `json.loads(out) or {}` → `json.loads(out) and {}` | **test owed** — the lock's older route through GitHub's API |
| `lock.py:164` | return None | `return False` → `return None` | **same behaviour** — None and False both read as "not ours" |
| `chain.py:1137` | return None | `return tuple(out)` → `return None` | **test owed** — runner alerts read from the log |
| `lock.py:273` | remove raise | `raise LockError(f"could not write a lock commit: {out[:200]}")` → `pass` | **test owed** — a refused lock commit on the older route; the next line then fails anyway [Likely] |
| `chain.py:994` | Or | `entry.size or ""` → `entry.size and ''` | **test owed** — an unknown size stops a merge, so the wrong value fails safe |
| `chain.py:291` | Or | `c.get("created_at") or ""` → `c.get('created_at') and ''` | **test owed** — the order of two `/answer` comments |
| `chain.py:991` | comparison 1 | `c["created_at"] >= when` → `c['created_at'] > when` | **same behaviour** — only a comment in the same second as the push differs |
| `chain.py:945` | return None | `return pr["number"], "merged" if pr.get("merged_at") else pr["state"]` → `return None` | **test owed** — finding the pull request that an answer opened |
| `chain.py:1156` | comparison 1 | `pr["head"]["repo"]["full_name"] == repo` → `pr['head']['repo']['full_name'] != repo` | **test owed** — **matters:** a pull request from someone else's copy of this public repository must be ignored |
| `chain.py:1127` | remove raise | `raise ChainError(f"the decision log can't be read: {done.stderr.strip()[:200]}")` → `pass` | **test owed** — an unreadable decision log must stop the step |
