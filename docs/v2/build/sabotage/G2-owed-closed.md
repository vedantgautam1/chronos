# G2's owed sabotage survivors, closed (B22B)

*B22B, 30 Dec 2026 UTC. Every row that `docs/v2/build/gates/G2-sabotage.md` marks **test owed** (183 in the product, 7 in `v2/tools/guards`, 11 in `v2/tools/loop`: 201), the test that now catches it, or why it has none. Measured on branch `claude/b22b` [Certain — run].*

## The count

| Where | Owed | Caught by a new test | Equivalent (no test) | Open |
|---|---:|---:|---:|---:|
| `core` | 10 | 10 | 0 | 0 |
| `costs` | 41 | 41 | 0 | 0 |
| `stats` | 11 | 10 | 1 | 0 |
| `slippage` | 13 | 13 | 0 | 0 |
| `moirai` | 10 | 10 | 0 | 0 |
| `oceanus` | 39 | 35 | 4 | 0 |
| `mnemosyne` | 27 | 26 | 1 | 0 |
| `fixtures` | 21 | 20 | 1 | 0 |
| `research` | 11 | 11 | 0 | 0 |
| `v2/tools/guards` | 7 | 6 | 1 | 0 |
| `v2/tools/loop` | 11 | 11 | 0 | 0 |
| **All** | **201** | **193** | **8** | **0** |

Caught plus equivalent is **201** = 183 + 18. No row is left open. The four `research/bitstamp_input.py` rows (lines 24, 25, 27 and 28) were open when the build first halted; the founder's answer to that halt, option (c), amended the spec (#254) to let their tests point the module's inbox and store at temporary folders, and they are now caught (see "The Bitstamp rows" below).

## How the run was made

- **The rows.** Parsed from `G2-sabotage.md` (every row whose answer says *test owed*). The audit ran on `c04f7d6`. Each row was found there by file, line, change and before-text with B22's change-maker (`v2/tools/sabotage/mutate.py`, used as it stands). Where a line holds two candidates with the same change and text, the auditor's own draw was re-made (seed 2, at most 150 a folder, `random.Random(2).sample` over the sorted candidates, exactly as `tools/sabotage/run.py` draws) to pin the column the auditor tried. The re-made draw tried 67, 130, 150, 64, 49, 150, 150, 126 and 142 changes in the nine folders: the same as the audit's *Tried* column.
- **The lines since.** Each row's line was carried from `c04f7d6` to today's file through a line diff, and the change regenerated there by the same change-maker at the same column. Ten lines moved (`core/protected.py`, `stats/core.py`, `mnemosyne/ontology.py`, `guards/checks.py`, `loop/chain.py`). One loop row's line no longer exists: B04B split the function holding `chain.py:1137` (`return tuple(out)`, runner alerts) into `runner_alerts` and `_alerts_in`; the row is applied to both returns, and both are caught.
- **The product (183 rows).** For each row, a temporary copy of `v2/` outside the repository gets the one change, and only that folder's new test file runs on it (`pytest -q -x`). The unmodified copy passes first. The driver is in the appendix; from `v2/`: `TZ=UTC uv run python -I drive.py --jobs 4` (with `rows.py` beside it).
- **The guards and the loop (18 rows).** Outside B22's tool, which takes `src/chronos2` modules only. Each test file carries its own small driver, run as a script from `v2/`: `TZ=UTC uv run python -I tests/tools/guards/test_g2_owed_guards.py` and the same for `tests/tools/loop/test_g2_owed_loop.py`. Same method: a copy outside the repository, one change, that file's tests.

**Outputs** (the last lines, as printed):

```text
183 owed rows re-applied: 176 caught, 7 equivalent (survive, as expected), 0 other; 128 s
7 rows re-applied: 6 caught, 1 equivalent (survive, as expected), 0 other
12 changes re-applied (11 rows): 12 caught, 0 not caught
```

Re-run on 30 Dec after the Bitstamp tests, on commit `e496c69`, with the driver as it stands in the appendix (its set of rows expected to stay open is removed). The whole run took about two and a half minutes on the runner, well inside the spec's 30.

## `core` — 10 rows, tests in `v2/tests/core/test_g2_owed_core.py`

| File, line (audited → now:col) | Change | Before → after | Outcome | Caught by |
|---|---|---|---|---|
| `canonical.py:49` (:8) | return None | `return _canonical(obj.value)` → `return None` | caught | `test_an_enum_is_written_as_its_value` |
| `canonical.py:59` (:8) | remove raise | `raise TypeError("sets have no canonical order")` → `pass` | caught | `test_a_set_is_refused_with_its_own_reason` |
| `protected.py:66` (:4) | remove raise | `raise ProtectedValuesError(f"{where}: {raw!r} is not a valu…` → `pass` | caught | `test_an_unquoted_word_is_not_a_value_the_file_may_hold` |
| `protected.py:78` (:12) | remove raise | `raise ProtectedValuesError(f"{where}: not a line this reade…` → `pass` | caught | `test_a_line_the_reader_does_not_accept_is_refused` |
| `protected.py:82` (:13) | And | `block is not None and indent in (None, depth) and raw is no…` → `block is not None or indent in (None, d…` | caught | `test_an_indented_line_under_a_scalar_is_refused` |
| `protected.py:85` (:12) | remove raise | `raise ProtectedValuesError(f"{where}: unexpected indentatio…` → `pass` | caught | `test_an_indented_line_under_a_scalar_is_refused` |
| `protected.py:87` (:12) | remove raise | `raise ProtectedValuesError(f"{where}: {key!r} is given twic…` → `pass` | caught | `test_a_key_given_twice_is_refused` |
| `protected.py:113` → 123:8 | remove raise | `raise ProtectedValuesError(f"{path}: 'seal' is empty")` → `pass` | caught | `test_an_empty_seal_is_refused` |
| `timeutil.py:47` (:11) | comparison 1 | `start >= end` → `start > end` | caught | `test_an_empty_range_is_refused` |
| `timeutil.py:55` (:15) | comparison 1 | `self.start <= ts < self.end` → `self.start < ts < self.end` | caught | `test_a_time_exactly_at_the_start_is_inside` |

## `costs` — 41 rows, tests in `v2/tests/costs/test_g2_owed_costs.py`

| File, line (audited → now:col) | Change | Before → after | Outcome | Caught by |
|---|---|---|---|---|
| `model.py:52` (:8) | remove raise | `raise ValueError("expected long or short")` → `pass` | caught | `test_a_side_that_is_neither_long_nor_short_is_refused` |
| `model.py:53` (:7) | Or | `type(hours_held) is not int or hours_held < 0` → `type(hours_held) is not int and hours_h…` | caught | `test_hours_held_must_be_a_nonnegative_int[hours0]` |
| `model.py:53` (:38) | comparison 1 | `hours_held < 0` → `hours_held <= 0` | caught | `test_a_trade_closed_within_the_hour_has_no_funding` |
| `model.py:53` (:51) | increment | `0` → `1` | caught | `test_a_trade_closed_within_the_hour_has_no_funding` |
| `model.py:54` (:8) | remove raise | `raise ValueError("hours_held must count hourly accruals")` → `pass` | caught | `test_hours_held_must_be_a_nonnegative_int[hours0]` |
| `model.py:67` (:11) | Or | `not isinstance(amount, Decimal) or not amount.is_finite()` → `not isinstance(amount, Decimal) and (no…` | caught | `test_amounts_must_be_finite_decimals[entry_price-100000.0]` |
| `model.py:68` (:12) | remove raise | `raise ValueError("prices, costs and rates must be finite De…` → `pass` | caught | `test_amounts_must_be_finite_decimals[entry_price-100000.0]` |
| `model.py:69` (:7) | Or | `min(entry_price, exit_price) <= 0 or min(half_spread, slipp…` → `min(entry_price, exit_price) <= 0 and m…` | caught | `test_a_price_of_zero_is_refused[entry_price]` |
| `model.py:69` (:7) | comparison 1 | `min(entry_price, exit_price) <= 0` → `min(entry_price, exit_price) < 0` | caught | `test_a_price_of_zero_is_refused[entry_price]` |
| `model.py:69` (:39) | increment | `0` → `1` | caught | `test_small_positive_prices_and_costs_are_allowed` |
| `model.py:69` (:44) | comparison 1 | `min(half_spread, slippage_per_side) < 0` → `min(half_spread, slippage_per_side) <= 0` | caught | `test_zero_spread_and_zero_slippage_are_allowed` |
| `model.py:69` (:82) | increment | `0` → `1` | caught | `test_zero_spread_and_zero_slippage_are_allowed` |
| `model.py:70` (:8) | remove raise | `raise ValueError("expected positive prices and nonnegative …` → `pass` | caught | `test_a_price_of_zero_is_refused[entry_price]` |
| `model.py:80` (:17) | Mult | `2 * quantity * slippage_per_side` → `2 * quantity / slippage_per_side` | caught | `test_the_slippage_charge_multiplies_by_the_slippage_per_side` |
| `stress.py:23` (:11) | Or | `not factor.is_finite() or factor < 1` → `not factor.is_finite() and factor < 1` | caught | `test_a_friction_multiplier_below_one_is_refused[0.5]` |
| `stress.py:23` (:37) | comparison 1 | `factor < 1` → `factor <= 1` | caught | `test_a_friction_multiplier_of_one_leaves_frictions_unchanged` |
| `stress.py:23` (:46) | increment | `1` → `2` | caught | `test_a_friction_multiplier_of_one_leaves_frictions_unchanged` |
| `stress.py:23` (:46) | negate | `1` → `-1` | caught | `test_a_friction_multiplier_below_one_is_refused[0.5]` |
| `stress.py:24` (:12) | remove raise | `raise ValueError("invalid friction multiplier")` → `pass` | caught | `test_a_friction_multiplier_below_one_is_refused[0.5]` |
| `stress.py:35` (:8) | remove raise | `raise ValueError(f"unknown stress mode {mode}")` → `pass` | caught | `test_an_unknown_stress_mode_is_refused` |
| `stress.py:37` (:8) | remove raise | `raise ValueError("adverse funding requires a priced trade")` → `pass` | caught | `test_adverse_funding_needs_a_priced_trade` |
| `stress.py:46` (:7) | Or | `not rate.is_finite() or rate < 0` → `not rate.is_finite() and rate < 0` | caught | `test_a_negative_adverse_rate_is_refused` |
| `stress.py:46` (:31) | comparison 1 | `rate < 0` → `rate <= 0` | caught | `test_an_adverse_rate_of_zero_is_allowed` |
| `stress.py:47` (:8) | remove raise | `raise FundingLevelNotSet(venue.name)` → `pass` | caught | `test_a_negative_adverse_rate_is_refused` |
| `units.py:9` (:7) | Or | `not Decimal(price).is_finite() or price <= 0` → `not Decimal(price).is_finite() and pric…` | caught | `test_a_price_that_is_not_positive_is_refused[price0]` |
| `units.py:9` (:41) | comparison 1 | `price <= 0` → `price < 0` | caught | `test_a_price_that_is_not_positive_is_refused[price1]` |
| `units.py:9` (:50) | increment | `0` → `1` | caught | `test_a_price_below_one_is_converted` |
| `units.py:10` (:8) | remove raise | `raise ValueError("price must be finite and positive")` → `pass` | caught | `test_a_price_that_is_not_positive_is_refused[price0]` |
| `venue.py:17` (:8) | remove raise | `raise ValueError("duplicate venue key")` → `pass` | caught | `test_a_duplicate_key_is_refused` |
| `venue.py:44` (:8) | remove raise | `raise ValueError("invalid contract name")` → `pass` | caught | `test_an_invalid_contract_name_is_refused` |
| `venue.py:46` (:7) | Or | `not isinstance(data, dict) or data.keys() != { "multiplier"…` → `not isinstance(data, dict) and data.key…` | caught | `test_a_schedule_with_the_wrong_fields_is_refused[list]` |
| `venue.py:53` (:8) | remove raise | `raise ValueError("invalid venue fields")` → `pass` | caught | `test_a_schedule_with_the_wrong_fields_is_refused[list]` |
| `venue.py:59` (:12) | Or | `not isinstance(item, dict) or not required <= item.keys() <…` → `not isinstance(item, dict) and (not req…` | caught | `test_a_field_with_the_wrong_metadata_is_refused[1]` |
| `venue.py:60` (:19) | comparison 2 | `required <= item.keys() <= required \| flags.keys()` → `required <= item.keys() < required \| fl…` | caught | `test_a_field_carrying_both_flags_is_accepted` |
| `venue.py:62` (:12) | remove raise | `raise ValueError(f"invalid {key} metadata")` → `pass` | caught | `test_a_field_with_the_wrong_metadata_is_refused[1]` |
| `venue.py:64` (:11) | Or | `source.scheme != "https" or not source.hostname` → `source.scheme != 'https' and (not sourc…` | caught | `test_a_source_that_is_not_an_https_address_is_refused[http://www.interactivebrokers.ca/x]` |
| `venue.py:65` (:12) | remove raise | `raise ValueError(f"invalid {key} source")` → `pass` | caught | `test_a_source_that_is_not_an_https_address_is_refused[http://www.interactivebrokers.ca/x]` |
| `venue.py:69` (:16) | remove raise | `raise ValueError(f"invalid {flag}")` → `pass` | caught | `test_a_flag_that_is_not_a_boolean_is_refused[yes]` |
| `venue.py:72` (:11) | And | `key == "funding" and value in ("hourly", "none")` → `key == 'funding' or value in ('hourly',…` | caught | `test_an_unknown_funding_kind_is_refused` |
| `venue.py:78` (:7) | comparison 1 | `values["multiplier"] <= 0` → `values['multiplier'] < 0` | caught | `test_a_multiplier_of_zero_is_refused` |
| `venue.py:79` (:8) | remove raise | `raise ValueError("multiplier must be positive")` → `pass` | caught | `test_a_multiplier_of_zero_is_refused` |

## `stats` — 11 rows, tests in `v2/tests/stats/test_g2_owed_stats.py`

| File, line (audited → now:col) | Change | Before → after | Outcome | Caught by |
|---|---|---|---|---|
| `core.py:132` (:11) | negate | `3` → `-3` | caught | `test_block_p_of_an_empty_series_is_one` |
| `core.py:140` (:14) | increment | `1.0` → `2.0` | caught | `test_block_p_cap_floor_is_one` |
| `core.py:150` (:77) | negate | `1.0` → `-1.0` | **equivalent** | — |
| `core.py:163` (:34) | increment | `0.0` → `1.0` | caught | `test_psr_defaults_are_the_normal_baseline` |
| `core.py:163` (:44) | increment | `3.0` → `4.0` | caught | `test_psr_defaults_are_the_normal_baseline` |
| `core.py:199` → 201:7 | Or | `r.size < 2 or r.std() == 0` → `r.size < 2 and r.std() == 0` | caught | `test_skewness_of_a_flat_or_empty_series_is_zero[series0]` |
| `core.py:211` → 213:7 | comparison 1 | `r.size < 2` → `r.size <= 2` | caught | `test_kurtosis_of_two_points` |
| `core.py:211` → 213:16 | increment | `2` → `3` | caught | `test_kurtosis_of_two_points` |
| `core.py:211` → 213:16 | negate | `2` → `-2` | caught | `test_kurtosis_of_an_empty_series_is_the_normal_default` |
| `core.py:212` → 214:8 | return None | `return 3.0` → `return None` | caught | `test_kurtosis_of_an_empty_series_is_the_normal_default` |
| `ranks.py:34` (:8) | remove raise | `raise ValueError(f"null must be one-dimensional, got shape …` → `pass` | caught | `test_a_two_dimensional_null_is_refused` |

## `slippage` — 13 rows, tests in `v2/tests/slippage/test_g2_owed_slippage.py`

| File, line (audited → now:col) | Change | Before → after | Outcome | Caught by |
|---|---|---|---|---|
| `measure.py:29` (:12) | remove raise | `raise ValueError("no adjacent opposite-aggressor trades in …` → `pass` | caught | `test_a_window_with_no_opposite_neighbours_is_refused` |
| `tape.py:13` (:8) | remove raise | `raise ValueError("expected a decimal amount") from exc` → `pass` | caught | `test_a_price_that_is_not_a_number_is_refused` |
| `tape.py:23` (:11) | Or | `not frame.columns.is_unique or not { "at", "price", "size",…` → `not frame.columns.is_unique and (not {'…` | caught | `test_a_frame_without_exactly_the_four_columns_is_refused[duplicate]` |
| `tape.py:29` (:12) | remove raise | `raise ValueError("expected at, price, size and aggressor")` → `pass` | caught | `test_a_frame_without_exactly_the_four_columns_is_refused[duplicate]` |
| `tape.py:48` (:15) | Or | `not isinstance(boundary, datetime) or str(boundary.tzinfo) …` → `not isinstance(boundary, datetime) and …` | caught | `test_window_endpoints_must_be_utc_datetimes[boundary0]` |
| `tape.py:49` (:16) | remove raise | `raise ValueError("expected UTC window endpoints")` → `pass` | caught | `test_window_endpoints_must_be_utc_datetimes[boundary0]` |
| `tape.py:50` (:11) | comparison 1 | `start >= end` → `start > end` | caught | `test_an_empty_or_reversed_window_is_refused[end0]` |
| `tape.py:51` (:12) | remove raise | `raise ValueError("empty or reversed window")` → `pass` | caught | `test_an_empty_or_reversed_window_is_refused[end0]` |
| `tape.py:57` (:24) | comparison 1 | `self._times >= start` → `self._times > start` | caught | `test_an_out_of_order_tape_keeps_arrival_order_inside_a_half_open_window` |
| `tape.py:57` (:49) | comparison 1 | `self._times < end` → `self._times <= end` | caught | `test_an_out_of_order_tape_keeps_arrival_order_inside_a_half_open_window` |
| `tape.py:57` (:79) | increment | `0` → `1` | caught | `test_an_out_of_order_tape_keeps_arrival_order_inside_a_half_open_window` |
| `walk.py:29` (:8) | remove raise | `raise ValueError("expected buy or sell")` → `pass` | caught | `test_a_side_that_is_neither_buy_nor_sell_is_refused` |
| `walk.py:41` (:15) | comparison 1 | `available < remaining` → `available <= remaining` | caught | `test_a_print_that_exactly_fills_the_notional_completes_the_walk` |

## `moirai` — 10 rows, tests in `v2/tests/moirai/test_g2_owed_moirai.py`

| File, line (audited → now:col) | Change | Before → after | Outcome | Caught by |
|---|---|---|---|---|
| `fragmentation.py:71` (:60) | increment | `1` → `2` | caught | `test_a_lineage_count_of_zero_or_one_is_deflated_at_n_one[0]` |
| `fragmentation.py:71` (:60) | negate | `1` → `-1` | caught | `test_a_lineage_count_of_zero_or_one_is_deflated_at_n_one[0]` |
| `legacy_grid.py:29` (:7) | Or | `not description or not str(description).strip()` → `not description and (not str(descriptio…` | caught | `test_an_empty_or_absent_description_is_refused[   ]` |
| `legacy_grid.py:30` (:8) | remove raise | `raise GridUnparseable("empty or absent grid description")` → `pass` | caught | `test_an_empty_or_absent_description_is_refused[]` |
| `legacy_grid.py:35` (:12) | remove raise | `raise GridUnparseable(f"empty grid segment in {description!…` → `pass` | caught | `test_an_empty_segment_is_refused` |
| `legacy_grid.py:37` (:11) | Or | `not sep or not name.strip()` → `not sep and (not name.strip())` | caught | `test_a_segment_without_in_is_refused` |
| `legacy_grid.py:38` (:12) | remove raise | `raise GridUnparseable(f"segment is not '<axis> in <spec>': …` → `pass` | caught | `test_a_segment_without_in_is_refused` |
| `legacy_grid.py:57` (:7) | And | `spec.startswith("[") and spec.endswith("]")` → `spec.startswith('[') or spec.endswith('…` | caught | `test_a_list_missing_its_closing_bracket_is_refused` |
| `legacy_grid.py:60` (:12) | remove raise | `raise GridUnparseable(f"empty value list {spec!r}")` → `pass` | caught | `test_an_empty_list_is_refused` |
| `legacy_grid.py:64` (:12) | remove raise | `raise GridUnparseable(f"non-integer value in list {spec!r}"…` → `pass` | caught | `test_a_list_with_a_word_in_it_is_refused` |

## `oceanus` — 39 rows, tests in `v2/tests/oceanus/test_g2_owed_oceanus.py`

| File, line (audited → now:col) | Change | Before → after | Outcome | Caught by |
|---|---|---|---|---|
| `clean.py:159` (:15) | comparison 1 | `c > h` → `c >= h` | caught | `test_clean_keeps_a_flat_bar` |
| `clean.py:160` (:15) | comparison 1 | `o <= 0` → `o < 0` | **equivalent** | — |
| `clean.py:161` (:20) | increment | `0` → `1` | caught | `test_clean_keeps_bars_priced_below_one` |
| `clean.py:162` (:15) | comparison 1 | `lo <= 0` → `lo < 0` | caught | `test_clean_drops_a_bar_with_a_low_of_zero` |
| `clean.py:163` (:15) | comparison 1 | `c <= 0` → `c < 0` | **equivalent** | — |
| `clean.py:164` (:15) | comparison 1 | `v < 0` → `v <= 0` | caught | `test_clean_keeps_a_bar_with_little_or_no_volume[0]` |
| `clean.py:164` (:19) | increment | `0` → `1` | caught | `test_clean_keeps_a_bar_with_little_or_no_volume[0]` |
| `clean.py:177` (:39) | increment | `1` → `2` | caught | `test_clean_drops_only_the_bar_that_moved` |
| `clean.py:177` (:44) | negate | `1` → `-1` | caught | `test_clean_drops_only_the_bar_that_moved` |
| `clean.py:178` (:23) | comparison 1 | `moves > policy.outlier_threshold` → `moves >= policy.outlier_threshold` | caught | `test_a_move_exactly_at_the_threshold_is_not_dropped` |
| `clean.py:204` (:8) | remove raise | `raise TypeError(f"report must be a ValidationReport, got {t…` → `pass` | caught | `test_clean_refuses_something_that_is_not_a_report` |
| `clean.py:206` (:8) | remove raise | `raise ValueError("the report names no series (key), so the …` → `pass` | caught | `test_clean_refuses_a_report_that_names_no_series` |
| `clean.py:215` (:12) | remove raise | `raise ValueError( f"the report does not describe this frame…` → `pass` | caught | `test_clean_refuses_a_report_about_another_frame` |
| `loaders/_common.py:77` (:46) | increment | `0` → `1` | caught | `test_the_record_names_the_first_and_last_bar_of_the_file` |
| `loaders/_common.py:78` (:46) | increment | `1` → `2` | caught | `test_the_record_names_the_first_and_last_bar_of_the_file` |
| `loaders/_common.py:83` (:104) | increment | `0` → `1` | **equivalent** | — |
| `loaders/_common.py:141` (:8) | remove raise | `raise LoaderError(f"{older[-1].name} has no record, so {ver…` → `pass` | caught | `test_a_repair_over_an_unrecorded_older_version_is_refused` |
| `loaders/_common.py:141` (:36) | negate | `1` → `-1` | caught | `test_a_repair_over_an_unrecorded_older_version_is_refused` |
| `loaders/_common.py:162` (:8) | remove raise | `raise LoaderError(f"the file is not UTF-8 text: {exc}") fro…` → `pass` | caught | `test_a_file_that_is_not_utf8_is_refused` |
| `loaders/_common.py:168` (:8) | remove raise | `raise LoaderError("the file has no data rows")` → `pass` | caught | `test_an_empty_file_is_refused` |
| `loaders/_common.py:208` (:44) | increment | `0` → `1` | caught | `test_the_earliest_bad_row_is_named_whichever_column_it_is_in` |
| `loaders/_common.py:217` (:33) | increment | `0` → `1` | caught | `test_bars_one_second_apart_are_in_time_order` |
| `loaders/_common.py:222` (:8) | remove raise | `raise LoaderError(f"row {n}: timestamp is earlier than row …` → `pass` | caught | `test_a_file_out_of_time_order_is_refused_with_the_row` |
| `schema.py:82` (:27) | increment | `0` → `1` | caught | `test_a_bar_priced_below_one_can_exist` |
| `schema.py:84` (:11) | comparison 1 | `self.low > self.high` → `self.low >= self.high` | caught | `test_a_flat_bar_can_exist` |
| `schema.py:90` (:16) | comparison 1 | `self.low <= self.close <= self.high` → `self.low < self.close <= self.high` | caught | `test_a_flat_bar_can_exist` |
| `schema.py:94` (:11) | comparison 1 | `self.volume < 0` → `self.volume <= 0` | caught | `test_a_bar_with_no_volume_can_exist` |
| `schema.py:161` (:8) | remove raise | `raise ValueError("open_time has missing values")` → `pass` | caught | `test_a_frame_with_a_missing_time_is_refused` |
| `store.py:104` (:8) | remove raise | `raise FileExistsError(f"{path} already exists; versions are…` → `pass` | caught | `test_a_version_stored_by_another_writer_is_never_overwritten` |
| `store.py:106` (:19) | Or | `table.schema.metadata or {}` → `table.schema.metadata and {}` | caught | `test_a_stored_version_keeps_pyarrows_own_metadata` |
| `store.py:181` (:8) | remove raise | `raise ValueError(f"cannot hash a frame without {missing}")` → `pass` | caught | `test_a_frame_without_the_bar_columns_cannot_be_hashed` |
| `store.py:201` (:11) | comparison 1 | `len(instruments) > 1` → `len(instruments) >= 1` | caught | `test_a_frame_naming_one_instrument_is_stored` |
| `store.py:238` (:8) | return None | `return []` → `return None` | **equivalent** | — |
| `validate.py:202` (:11) | comparison 1 | `h < lo` → `h <= lo` | caught | `test_a_flat_bar_has_no_ohlc_problem` |
| `validate.py:205` (:20) | comparison 2 | `lo <= o <= h` → `lo <= o < h` | caught | `test_a_flat_bar_has_no_ohlc_problem` |
| `validate.py:214` (:20) | comparison 1 | `lo <= c <= h` → `lo < c <= h` | caught | `test_a_flat_bar_has_no_ohlc_problem` |
| `validate.py:226` (:19) | increment | `1` → `2` | caught | `test_a_large_move_on_the_second_bar_is_an_outlier` |
| `validate.py:227` (:11) | comparison 1 | `closes[i - 1] > 0` → `closes[i - 1] >= 0` | caught | `test_a_close_of_zero_does_not_stop_validation` |
| `validate.py:227` (:27) | increment | `0` → `1` | caught | `test_a_move_from_a_close_below_one_is_measured` |

## `mnemosyne` — 27 rows, tests in `v2/tests/mnemosyne/test_g2_owed_mnemosyne.py`

| File, line (audited → now:col) | Change | Before → after | Outcome | Caught by |
|---|---|---|---|---|
| `audit.py:98` (:15) | increment | `0` → `1` | caught | `test_a_deleted_first_row_is_a_gap` |
| `audit.py:102` (:53) | negate | `1` → `-1` | caught | `test_a_deleted_first_row_is_a_gap` |
| `audit.py:102` (:87) | increment | `1` → `2` | caught | `test_a_deleted_first_row_is_a_gap` |
| `ids.py:61` (:7) | Or | `not isinstance(grid, dict) or not grid` → `not isinstance(grid, dict) and (not gri…` | caught | `test_a_grid_must_be_a_non_empty_dict[fast in [1, 2]]` |
| `ids.py:64` (:11) | Or | `not isinstance(axis, str) or not axis` → `not isinstance(axis, str) and (not axis)` | caught | `test_a_grid_axis_must_be_a_non_empty_name[]` |
| `ids.py:66` (:11) | Or | `not isinstance(values, (list, tuple)) or not values` → `not isinstance(values, (list, tuple)) a…` | caught | `test_a_grid_axis_must_list_its_values[values0]` |
| `ids.py:67` (:12) | remove raise | `raise ValueError(f"grid axis {axis!r} must be a non-empty l…` → `pass` | caught | `test_a_grid_axis_must_list_its_values[values0]` |
| `ids.py:91` (:8) | remove raise | `raise ValueError("window must be a (start, end) pair")` → `pass` | caught | `test_a_window_must_be_a_pair` |
| `ids.py:105` (:8) | remove raise | `raise TypeError("seed must be an int")` → `pass` | caught | `test_a_seed_must_be_an_int[7]` |
| `ids.py:176` (:8) | remove raise | `raise RuntimeError( f"git {' '.join(args)} failed in {v2_di…` → `pass` | caught | `test_a_failed_git_command_is_refused` |
| `migrate.py:58` (:8) | remove raise | `raise MigrationError( f"the migrations folder {directory} d…` → `pass` | caught | `test_a_missing_migrations_folder_is_refused` |
| `ontology.py:104` → 105:4 | return None | `return row_hash` → `return None` | **equivalent** | — |
| `ontology.py:211` → 225:8 | remove raise | `raise ValueError("note must be a string or None")` → `pass` | caught | `test_a_note_that_is_not_text_is_refused` |
| `result.py:62` (:15) | Add | `self.start + self.n * self.step` → `self.start - self.n * self.step` | caught | `test_a_calendar_ends_n_steps_after_it_starts` |
| `store.py:52` (:28) | increment | `1` → `2` | caught | `test_the_stored_step_is_counted_in_microseconds` |
| `store.py:95` (:16) | And | `isinstance(v, Decimal) and v.is_finite() and v.as_tuple().e…` → `isinstance(v, Decimal) or v.is_finite()…` | caught | `test_a_money_amount_must_be_an_exact_decimal[value0]` |
| `store.py:100` (:12) | And | `t.side in ("long", "short") and type(t.contracts) is int an…` → `t.side in ('long', 'short') or type(t.c…` | caught | `test_a_trade_needs_a_side_and_a_positive_contract_count[changes0]` |
| `store.py:100` (:73) | comparison 1 | `t.contracts > 0` → `t.contracts >= 0` | caught | `test_a_trade_needs_a_side_and_a_positive_contract_count[changes1]` |
| `store.py:102` (:16) | comparison 1 | `getattr(t, c) >= 0` → `getattr(t, c) > 0` | caught | `test_a_cost_of_exactly_zero_is_stored` |
| `store.py:111` (:12) | And | `isinstance(cal, Calendar) and isinstance(fp, Footprint)` → `isinstance(cal, Calendar) or isinstance…` | caught | `test_a_calendar_that_is_not_a_calendar_is_refused` |
| `store.py:113` (:43) | increment | `0` → `1` | caught | `test_a_one_bar_calendar_is_stored` |
| `store.py:117` (:39) | And | `isinstance(a, str) and a` → `isinstance(a, str) or a` | caught | `test_every_asset_in_the_footprint_is_a_name[assets0]` |
| `store.py:124` (:16) | comparison 1 | `require_utc(start) < require_utc(end)` → `require_utc(start) <= require_utc(end)` | caught | `test_an_empty_gap_is_refused` |
| `store.py:198` (:8) | remove raise | `raise UnknownTrial(f"no trial {tid}: register it before sto…` → `pass` | caught | `test_a_result_for_an_unregistered_trial_is_refused` |
| `store.py:200` (:8) | remove raise | `raise ResultRefused(f"trial {tid} already has a stored resu…` → `pass` | caught | `test_a_second_result_for_the_same_trial_is_refused` |
| `store.py:204` (:8) | remove raise | `raise` → `pass` | caught | `test_any_other_check_the_database_refuses_is_raised` |
| `store.py:213` (:12) | remove raise | `raise UnknownResult(f"no stored result for trial {trial_id}…` → `pass` | caught | `test_any_other_check_the_database_refuses_is_raised` |

## `fixtures` — 21 rows, tests in `v2/tests/fixtures/test_g2_owed_fixtures.py`

| File, line (audited → now:col) | Change | Before → after | Outcome | Caught by |
|---|---|---|---|---|
| `generator.py:77` (:7) | comparison 1 | `n_bars < 2` → `n_bars <= 2` | caught | `test_two_bars_is_the_shortest_frame` |
| `generator.py:77` (:16) | increment | `2` → `3` | caught | `test_two_bars_is_the_shortest_frame` |
| `generator.py:77` (:16) | negate | `2` → `-2` | caught | `test_fewer_than_two_bars_are_refused[1]` |
| `generator.py:78` (:8) | remove raise | `raise ValueError(f"n_bars must be >= 2, got {n_bars}")` → `pass` | caught | `test_fewer_than_two_bars_are_refused[1]` |
| `generator.py:79` (:7) | comparison 1 | `ann_vol <= 0` → `ann_vol < 0` | caught | `test_a_volatility_that_is_not_positive_is_refused[0.0]` |
| `generator.py:80` (:8) | remove raise | `raise ValueError(f"ann_vol must be > 0, got {ann_vol}")` → `pass` | caught | `test_a_volatility_that_is_not_positive_is_refused[0.0]` |
| `generator.py:158` (:16) | negate | `2` → `-2` | caught | `test_a_regime_frame_of_fewer_than_two_bars_is_refused[1]` |
| `generator.py:159` (:8) | remove raise | `raise ValueError(f"n_bars must be >= 2, got {n_bars}")` → `pass` | caught | `test_a_regime_frame_of_fewer_than_two_bars_is_refused[1]` |
| `generator.py:160` (:7) | comparison 1 | `ann_vol <= 0` → `ann_vol < 0` | caught | `test_a_regime_volatility_that_is_not_positive_is_refused[0.0]` |
| `generator.py:161` (:8) | remove raise | `raise ValueError(f"ann_vol must be > 0, got {ann_vol}")` → `pass` | caught | `test_a_regime_volatility_that_is_not_positive_is_refused[0.0]` |
| `generator.py:162` (:7) | comparison 1 | `half_life_days <= 0` → `half_life_days < 0` | caught | `test_a_half_life_that_is_not_positive_is_refused[0.0]` |
| `generator.py:163` (:8) | remove raise | `raise ValueError(f"half_life_days must be > 0, got {half_li…` → `pass` | caught | `test_a_half_life_that_is_not_positive_is_refused[0.0]` |
| `generator.py:173` (:25) | increment | `1.0` → `2.0` | caught | `test_a_half_life_under_one_bar_flips_the_regime_every_bar` |
| `generator.py:173` (:25) | negate | `1.0` → `-1.0` | **equivalent** | — |
| `generator.py:186` (:13) | increment | `0` → `1` | caught | `test_a_flat_price_path_has_a_sharpe_of_zero` |
| `generator.py:187` (:8) | return None | `return 0.0` → `return None` | caught | `test_a_flat_price_path_has_a_sharpe_of_zero` |
| `generator.py:187` (:15) | increment | `0.0` → `1.0` | caught | `test_a_flat_price_path_has_a_sharpe_of_zero` |
| `touchstone_schema.py:105` (:7) | Or | `not isinstance(arguments, dict) or not arguments` → `not isinstance(arguments, dict) and (no…` | caught | `test_world_arguments_must_be_a_non_empty_mapping[arguments0]` |
| `touchstone_schema.py:112` (:8) | Or | `not isinstance(n_bars, int) or _utc("world.arguments.start"…` → `not isinstance(n_bars, int) and _utc('w…` | caught | `test_the_frame_window_must_match_the_arguments[n_bars]` |
| `touchstone_schema.py:181` (:16) | And | `isinstance(digest, str) and len(digest) == 64 and set(diges…` → `isinstance(digest, str) or len(digest) …` | caught | `test_the_returns_file_digest_must_be_64_lowercase_hex_characters[ABC]` |
| `touchstone_schema.py:199` (:4) | return None | `return doc` → `return None` | caught | `test_a_valid_touchstone_is_returned_unchanged` |

## `research` — 11 rows, tests in `v2/tests/research/test_g2_owed_research.py`

| File, line (audited → now:col) | Change | Before → after | Outcome | Caught by |
|---|---|---|---|---|
| `bitstamp_input.py:24` (:11) | comparison 1 | `sha256(path.read_bytes()).hexdigest() != expected` → `sha256(path.read_bytes()).hexdigest() =…` | caught | `test_a_file_matching_its_pin_is_loaded` |
| `bitstamp_input.py:25` (:12) | remove raise | `raise ValueError(f"Bitstamp SHA-256 mismatch for {year}")` → `pass` | caught | `test_a_file_not_matching_its_pin_is_refused_before_loading` |
| `bitstamp_input.py:27` (:11) | comparison 1 | `loaded.sha256 != expected` → `loaded.sha256 == expected` | caught | `test_a_file_matching_its_pin_is_loaded` (first to fail under `-x`; `test_a_load_reporting_the_pin_finishes` is written for it) |
| `bitstamp_input.py:28` (:12) | remove raise | `raise ValueError(f"Bitstamp file changed during load for {y…` → `pass` | caught | `test_a_load_reporting_another_fingerprint_is_refused` |
| `bitstamp_results.py:35` (:11) | Or | `fp.partial or len(frame) != (end - start).days * 1440` → `fp.partial and len(frame) != (end - sta…` | caught | `test_a_full_count_that_is_still_partial_is_refused` |
| `bitstamp_results.py:35` (:25) | comparison 1 | `len(frame) != (end - start).days * 1440` → `len(frame) == (end - start).days * 1440` | caught | `test_a_complete_year_passes_the_grid_check` |
| `bitstamp_results.py:35` (:39) | Mult | `(end - start).days * 1440` → `(end - start).days / 1440` | caught | `test_a_complete_year_passes_the_grid_check` |
| `bitstamp_results.py:35` (:40) | Sub | `end - start` → `end + start` | caught | `test_a_complete_year_passes_the_grid_check` |
| `bitstamp_results.py:35` (:60) | increment | `1440` → `1441` | caught | `test_a_complete_year_passes_the_grid_check` |
| `bitstamp_results.py:35` (:60) | negate | `1440` → `-1440` | caught | `test_a_complete_year_passes_the_grid_check` |
| `bitstamp_results.py:36` (:12) | remove raise | `raise ValueError(f"Incomplete Bitstamp clock grid in {y}")` → `pass` | caught | `test_an_incomplete_year_is_refused` |

## `v2/tools/guards` — tests in `v2/tests/tools/guards/test_g2_owed_guards.py`

| File, line (audited → now:col) | Change | Outcome | Caught by |
|---|---|---|---|
| `checks.py:699` → 702:32 | increment | **equivalent** | — |
| `gitrepo.py:314` (:51) | increment | caught | `test_a_one_line_list_in_a_spec_header_keeps_its_first_item` |
| `earlier_tests.py:180` (:8) | return None | caught | `test_a_test_run_that_crashes_without_naming_a_failure_is_a_failure` |
| `gitrepo.py:236` (:8) | return None | caught | `test_a_gate_move_with_only_an_old_gate_report_fails` |
| `checks.py:654` → 657:8 | remove raise | caught | `test_an_unreadable_pyproject_is_an_error_not_a_pass` |
| `gitrepo.py:204` (:11) | comparison 1 | caught | `test_a_plain_commit_is_not_read_as_a_merge` |
| `checks.py:158` (:9) | And | caught | `test_a_gate_branch_aimed_at_main_is_refused` |

## `v2/tools/loop` — tests in `v2/tests/tools/loop/test_g2_owed_loop.py`

| File, line (audited → now:col) | Change | Outcome | Caught by |
|---|---|---|---|
| `chain.py:1165` → 1586:7 | Or | caught | `test_with_no_pull_request_open_the_loop_asks_for_the_next_build` |
| `chain.py:1097` → 1510:23 | Or | caught | `test_v2_builds_live_run_is_read` |
| `chain.py:987` → 1397:41 | increment | caught | `test_a_status_file_without_ticks_counts_none_and_the_size_is_the_ladders` |
| `lock.py:274` (:16) | Or | caught | `test_the_older_lock_route_returns_the_new_commit` |
| `chain.py:1137` → 1551:4 | return None | caught | `test_the_runners_fresh_alerts_are_read_from_the_log` |
| `chain.py:1137` → 1557:4 | return None | caught | `test_the_runners_fresh_alerts_are_read_from_the_log` |
| `lock.py:273` (:12) | remove raise | caught | `test_a_refused_lock_commit_on_the_older_route_raises` |
| `chain.py:994` → 1404:13 | Or | caught | `test_a_status_file_without_ticks_counts_none_and_the_size_is_the_ladders` |
| `chain.py:291` → 342:45 | Or | caught | `test_the_latest_answer_wins_whatever_order_github_lists_them` |
| `chain.py:945` → 1355:4 | return None | caught | `test_the_pull_request_an_answer_opened_is_found` |
| `chain.py:1156` → 1577:11 | comparison 1 | caught | `test_a_pull_request_from_a_fork_is_ignored` |
| `chain.py:1127` → 1540:12 | remove raise | caught | `test_an_unreadable_decision_log_stops_the_step` |

## The equivalent rows: why each has no test

Each was run all the same, and survives as expected. None of the auditor's answers is changed here; these are listed so the G3 auditor can check the reasoning.

- **`stats/core.py:150`, negate.** `max(float(settled_lag), 1.0)` -> `max(float(settled_lag), -1.0)`: settled_lag counts from 1 (`range(1, T)`), so both give float(settled_lag).
- **`oceanus/clean.py:160`, comparison 1.** `o <= 0` -> `o < 0` differs only at an open of exactly 0, and such a row is already dropped: if its low is above 0, by `o < lo`; if not, by `lo <= 0`.
- **`oceanus/clean.py:163`, comparison 1.** `c <= 0` -> `c < 0` differs only at a close of exactly 0, and such a row is already dropped: if its low is above 0, by `c < lo`; if not, by `lo <= 0`.
- **`oceanus/loaders/_common.py:83`, increment.** `load_stored(root, key).iloc[0:0]` -> `.iloc[1:0]`: both slices are empty, with the same columns and dtypes.
- **`oceanus/store.py:238`, return None.** `_versions` returning None instead of [] for a missing folder: every caller only tests the list for truth (`if not versions`, `versions and ...`) or calls it on a folder that exists, and None and [] are both false.
- **`mnemosyne/ontology.py:104`, return None.** `_insert` returning None instead of the row hash: its three callers (hypothesis, trial, trial event) call it as a statement and never read what it returns.
- **`fixtures/generator.py:173`, negate.** `max(1.0, x)` -> `max(-1.0, x)` with x = half_life_days x bars per day, which is above 0 for every half-life the function accepts. For x >= 1 both give x; for 0 < x < 1 the switch probability 1/x is above 1, and `rng.random(n) < p` is true on every bar for p = 1 and for p > 1 alike, so the regime path is the same.
- **`guards/checks.py:699` (now 702), increment.** `path.rsplit("/", 1)[-1]` -> `path.rsplit("/", 2)[-1]`: the last piece of a split from the right is the file name whatever the limit (1 or more).

## The Bitstamp rows: closed under the spec's one patching exception

`research/bitstamp_input.py`, lines 24, 25, 27 and 28 (the two checks on the downloaded Bitstamp files, and their refusals). `stage()` reads only `INBOX`, a fixed folder outside the repository (`/var/lib/chronos-codex/inbox/bitstamp-812b245`), and the pinned fingerprints, so the build first halted on them. The founder answered with option (c), and the spec (amended 30 Dec, #254, Deliver 5) now allows, in `test_g2_owed_research.py` only, patching four names of that module with `monkeypatch`: `INBOX`, `PINS`, `ROOT` and `load_bitstamp_minute`.

The four tests use exactly that. `INBOX` and `ROOT` are temporary folders; the inbox holds a five-minute Bitstamp-layout file for 2020; `PINS` holds only 2020. `stage()` is called as delivered.
- Line 24: the pin is the file's own fingerprint, and the **real** loader stores the five bars in the temporary store (the test crosses into the loader rather than stopping at the check).
- Line 25: the pin is wrong; `ValueError` "Bitstamp SHA-256 mismatch for 2020", and a stand-in loader records that it was never called.
- Line 27: a stand-in loader reports the pinned fingerprint; `stage()` finishes. Each of the line 24 and line 27 tests catches both of those rows on its own (checked one test at a time on a changed copy, 30 Dec).
- Line 28: a stand-in loader reports another fingerprint, as if the file changed between the check and the load; `ValueError` "Bitstamp file changed during load for 2020", and nothing printed.

## Two judgement calls the reviewer should look at

- **Relocated unchanged copies.** `costs/venue.py` and `research/bitstamp_results.py` read only folders found from their own file's location. Their tests import an unchanged copy of the module's source from a temporary folder, as a separate module, so it reads a temporary folder instead. The delivered module is not touched, and under the driver the copy is of the mutated source.
- **`oceanus/store.py:104`.** The refusal to overwrite a version is reachable only when a second writer stores between `store_bars` listing the folder and writing. The test stages that writer by wrapping `pathlib.Path.iterdir` (the standard library, not a module any build delivered) for that one test.

## Appendix: the product driver

`rows.py` (finds each row, re-makes the draw, carries the line) and `drive.py` (applies and judges), as run. They live here and not in `v2/tools/` (spec, Deliver 2).

### `rows.py`

```python
"""Parse the owed rows of G2-sabotage.md and match each to the current code.

Each row is first found in the audited tree (c04f7d6) by file, line, operator
and before-text, which fixes its column; its line is then carried to the
current file through a line diff, and the change is regenerated there by B22's
change-maker. Rows that name the same line, operator and text twice (two
different constants on one line) are paired with the columns in order.
"""

import difflib
import re
import subprocess
import sys
from pathlib import Path

REPO = Path("/home/runner/work/chronos/chronos")
V2 = REPO / "v2"
sys.path.insert(0, str(V2))
from tools.sabotage.mutate import mutations  # noqa: E402

AUDITED = "c04f7d6"
DOC = REPO / "docs/v2/build/gates/G2-sabotage.md"
PRODUCT = ["core", "costs", "stats", "slippage", "moirai", "oceanus", "mnemosyne", "fixtures", "research"]


def cell(text):
    text = text.strip()
    m = re.fullmatch(r"`(.*)`", text)
    return (m.group(1) if m else text).replace("\\|", "|")


def owed_rows():
    section = None
    rows = []
    for line in DOC.read_text().splitlines():
        if line.startswith("## "):
            m = re.match(r"## `([^`]+)`", line)
            section = m.group(1) if m else None
            continue
        if not line.startswith("| `") or "test owed" not in line:
            continue
        parts = re.split(r"(?<!\\)\|", line)[1:-1]
        loc, rule, change, answer = parts[0], parts[1], parts[2], parts[3]
        file, lineno = cell(loc).rsplit(":", 1)
        before, after = change.split(" → ", 1)
        rows.append({"section": section, "file": file, "line": int(lineno), "mutation": rule.strip(),
                     "before": cell(before), "after": cell(after), "answer": answer.strip()})
    return rows


def relpath(row):
    if row["section"] in PRODUCT:
        return f"v2/src/chronos2/{row['section']}/{row['file']}"
    return f"{row['section']}/{row['file']}"


class _Src:
    def __init__(self, data):
        self.data = data

    def read_bytes(self):
        return self.data


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def same_text(info_before, row_before):
    b, rb = norm(info_before), norm(row_before)
    return b == rb or (len(rb) >= 70 and b.startswith(rb[:70]))


_cache = {}


def _load(rel):
    if rel not in _cache:
        old = subprocess.run(["git", "show", f"{AUDITED}:{rel}"], cwd=REPO, capture_output=True,
                             check=True).stdout
        new = (REPO / rel).read_bytes()
        sm = difflib.SequenceMatcher(a=old.splitlines(), b=new.splitlines(), autojunk=False)
        linemap = {}
        for tag, i1, i2, j1, _j2 in sm.get_opcodes():
            if tag == "equal":
                for k in range(i2 - i1):
                    linemap[i1 + k + 1] = j1 + k + 1
        _cache[rel] = (list(mutations(_Src(old))), list(mutations(_Src(new))), linemap)
    return _cache[rel]


_draws = {}


def audited_draw(module, seed=2, budget=150):
    """B22's draw (tools/sabotage/run.py) re-made on the audited tree: every
    candidate in sorted file order, then ``random.Random(seed).sample``."""
    if module not in _draws:
        import random
        from pathlib import PurePosixPath

        names = subprocess.run(["git", "ls-tree", "-r", "--name-only", AUDITED,
                                f"v2/src/chronos2/{module}"], cwd=REPO, capture_output=True,
                               text=True, check=True).stdout.split()
        paths = sorted(PurePosixPath(n) for n in names if n.endswith(".py"))
        candidates = []
        for p in paths:
            data = subprocess.run(["git", "show", f"{AUDITED}:{p}"], cwd=REPO, capture_output=True,
                                  check=True).stdout
            rel = str(p.relative_to(f"v2/src/chronos2/{module}"))
            candidates += [dict(file=rel, **info) for info, _ in mutations(_Src(data))]
        if len(candidates) > budget:
            candidates = random.Random(seed).sample(candidates, budget)
        _draws[module] = candidates
    return _draws[module]


def resolve(rows):
    """Attach to each row the current (info, mutated bytes), or a reason it can't be."""
    used = set()
    for row in rows:
        rel = relpath(row)
        row["path"] = rel
        old, new, linemap = _load(rel)
        olds = [i for i, _ in old if i["line"] == row["line"] and i["mutation"] == row["mutation"]
                and same_text(i["before"], row["before"])]
        if row["section"] in PRODUCT:
            # the columns the auditor's draw actually picked on that line
            drawn = {(c["line"], c["column"]) for c in audited_draw(row["section"])
                     if c["file"] == row["file"] and c["mutation"] == row["mutation"]}
            olds = [i for i in olds if (i["line"], i["column"]) in drawn]
        olds = [i for i in olds if (rel, i["line"], i["column"], i["mutation"]) not in used]
        if not olds:
            row["error"] = "not found in the audited tree"
            continue
        o = olds[0]
        used.add((rel, o["line"], o["column"], o["mutation"]))
        row["audited_column"] = o["column"]
        nl = linemap.get(o["line"])
        if nl is None:
            row["error"] = "the audited line changed since"
            continue
        hits = [(i, c) for i, c in new if i["line"] == nl and i["column"] == o["column"]
                and i["mutation"] == o["mutation"] and i["before"] == o["before"]]
        if len(hits) != 1:
            row["error"] = f"{len(hits)} current matches"
            continue
        row["now"], row["code"] = hits[0]
    return rows


if __name__ == "__main__":
    rows = resolve(owed_rows())
    print(len(rows), "owed rows;", sum("error" in r for r in rows), "unresolved")
    for r in rows:
        moved = "" if r.get("now", {}).get("line") == r["line"] else f" -> now {r.get('now', {}).get('line')}"
        if "error" in r or moved:
            print(r["path"], r["line"], r["mutation"], r.get("error", ""), moved)
```

### `drive.py`

```python
"""B22B, Deliver 2: re-apply every owed product row and run the new tests on it.

From v2/: TZ=UTC uv run python -I <this file> [folder ...] [--jobs N]

Each row is regenerated by B22's change-maker (tools/sabotage/mutate.py) at the
row's file, line, column and operator (rows.py maps the audited line to the
current one), written into a temporary copy of v2/ outside the repository, and
judged by that folder's new test file alone. A row is closed when the new
tests fail on it; the unmodified copy must pass first.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rows import PRODUCT, V2, owed_rows, resolve  # noqa: E402

# Rows shown to be equivalent changes: run all the same, and expected to survive.
EQUIVALENT = {
    ("stats", "core.py", 150, "negate"):
        "`max(float(settled_lag), 1.0)` -> `max(float(settled_lag), -1.0)`: settled_lag counts "
        "from 1 (`range(1, T)`), so both give float(settled_lag)",
    ("oceanus", "clean.py", 160, "comparison 1"):
        "`o <= 0` -> `o < 0` differs only at an open of exactly 0, and such a row is already "
        "dropped: if its low is above 0, by `o < lo`; if not, by `lo <= 0`",
    ("oceanus", "clean.py", 163, "comparison 1"):
        "`c <= 0` -> `c < 0` differs only at a close of exactly 0, and such a row is already "
        "dropped: if its low is above 0, by `c < lo`; if not, by `lo <= 0`",
    ("oceanus", "loaders/_common.py", 83, "increment"):
        "`load_stored(root, key).iloc[0:0]` -> `.iloc[1:0]`: both slices are empty, with the "
        "same columns and dtypes",
    ("oceanus", "store.py", 238, "return None"):
        "`_versions` returning None instead of [] for a missing folder: every caller only tests "
        "the list for truth (`if not versions`, `versions and ...`) or calls it on a folder "
        "that exists, and None and [] are both false",
    ("mnemosyne", "ontology.py", 104, "return None"):
        "`_insert` returning None instead of the row hash: its three callers (hypothesis, "
        "trial, trial event) call it as a statement and never read what it returns",
    ("fixtures", "generator.py", 173, "negate"):
        "`max(1.0, x)` -> `max(-1.0, x)` with x = half_life_days x bars per day, which is above 0 "
        "for every half-life the function accepts. For x >= 1 both give x; for 0 < x < 1 the "
        "switch probability 1/x is above 1, and `rng.random(n) < p` is true on every bar for "
        "p = 1 and for p > 1 alike, so the regime path is the same",
}

IGNORE = shutil.ignore_patterns(".venv", "__pycache__", "*.pyc", ".pytest_cache", ".ruff_cache")


def _pytest(work, folder):
    env = dict(os.environ, PYTHONPATH=str(work / "src"), TZ="UTC")
    target = f"tests/{folder}/test_g2_owed_{folder}.py"
    done = subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-x", "-rfE", "-p",
                           "no:cacheprovider", target], cwd=work, env=env, capture_output=True,
                          text=True, timeout=600)
    out = done.stdout.strip().splitlines()
    first = next((ln.split(" ", 1)[1].split(" - ")[0] for ln in out
                  if ln.startswith(("FAILED ", "ERROR "))), "")
    return done.returncode, [(out[-1] if out else done.stderr[-200:]), first.split("::", 1)[-1]]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folders", nargs="*", default=PRODUCT)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--out", type=Path, default=Path("/tmp/b22b/drive.json"))
    args = parser.parse_args()
    rows = [r for r in resolve(owed_rows()) if r["section"] in args.folders]
    bad = [r for r in rows if "error" in r]
    if bad:
        raise SystemExit(f"unresolved rows: {[(r['path'], r['line'], r['error']) for r in bad]}")
    start = time.monotonic()
    tmp = Path(tempfile.mkdtemp(prefix="b22b-"))
    assert not tmp.resolve().is_relative_to(V2.parent)
    copies = []
    for k in range(args.jobs):
        work = tmp / f"w{k}" / "v2"
        shutil.copytree(V2, work, ignore=IGNORE)
        copies.append(work)
    for folder in args.folders:
        code, tail = _pytest(copies[0], folder)
        if code != 0:
            raise SystemExit(f"{folder}: the new tests fail on the unmodified copy: {tail}")
    chunks = [rows[k::args.jobs] for k in range(args.jobs)]

    def work_on(k):
        work, out = copies[k], []
        for r in chunks[k]:
            rel = r["path"].removeprefix("v2/")
            original = (work / rel).read_bytes()
            (work / rel).write_bytes(r["code"])
            try:
                code, tail = _pytest(work, r["section"])
            finally:
                (work / rel).write_bytes(original)
            outcome = "caught" if code in (1, 2) else ("SURVIVED" if code == 0 else "error")
            if (r["section"], r["file"], r["line"], r["mutation"]) in EQUIVALENT:
                outcome = "equivalent" if code == 0 else f"equivalent row {outcome}"
            out.append({"folder": r["section"], "file": r["file"], "audited_line": r["line"],
                        "line": r["now"]["line"], "column": r["now"]["column"],
                        "mutation": r["mutation"], "before": r["now"]["before"],
                        "after": r["now"]["after"], "exit": code, "outcome": outcome,
                        "summary": tail[0], "caught_by": tail[1]})
        return out

    with ThreadPoolExecutor(args.jobs) as pool:
        results = [x for part in pool.map(work_on, range(args.jobs)) for x in part]
    shutil.rmtree(tmp)
    order = {id(r): i for i, r in enumerate(rows)}
    del order
    results.sort(key=lambda x: (PRODUCT.index(x["folder"]), x["file"], x["line"], x["column"], x["mutation"]))
    args.out.write_text(json.dumps(results, indent=1) + "\n")
    caught = sum(x["outcome"] == "caught" for x in results)
    same = sum(x["outcome"] == "equivalent" for x in results)
    for x in results:
        if x["outcome"] not in ("caught", "equivalent"):
            print("NOT CAUGHT:", x)
    print(f"{len(results)} owed rows re-applied: {caught} caught, {same} equivalent (survive, as "
          f"expected), {len(results) - caught - same} other; {time.monotonic() - start:.0f} s")


if __name__ == "__main__":
    main()
```
