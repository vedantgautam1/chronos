```yaml
id: B46
title: Sealed-look ledger — one look at the unseen data per lineage, refused by the database
size: M
model: opus
who: loop
needs: [G2]
ticks: 3
touches:
  - v2/migrations/0005_sealed_looks.sql
  - v2/src/chronos2/mnemosyne/looks.py
  - v2/src/chronos2/mnemosyne/result.py                 # the stored footprint gains look_id
  - v2/src/chronos2/mnemosyne/store.py                  # stores and loads it; audit_seal knows a look's bound reader
  - v2/src/chronos2/oceanus/door.py
  - v2/src/chronos2/oceanus/series_join.py
  - v2/tests/mnemosyne/test_looks.py
  - v2/tests/oceanus/test_sealed_look_door.py
  - v2/tests/oceanus/test_series_join.py
  - docs/v2/BUILD_NOTES.md
may_modify_tests: []
```

# B46 — Sealed-look ledger

*Amended 30 Dec 2026: the loop's script answered B46's halt of 30 Dec 2026 at 87f9528 (all 4 ticks used, 2 open Codex P0/P1 findings) with **option (a)**: "Spec change: give this build one more tick (extra_ticks: 1 on its ladder row)." The ladder row's `extra_ticks` goes from 1 to 2. Nothing else changes.*

*Amended 30 Dec 2026: the founder's answer to B46's second halt, **option (a)**: "Spec change: accept the sealed read as built."*
- *The door's `sealed_look` read is a second function, `get_sealed_bars(key, start, end, *, look_id, trial_id, conn, root)`. `get_bars` keeps B14's signature and keeps refusing `purpose="sealed_look"`, so B14's tests (`test_the_door_has_no_look_back_parameter` included) stay exactly as they are. Every refusal rule is the same. The door paragraph and Deliver 3 say so.*
- *One more tick: `extra_ticks: 1` on the ladder row, so one more review round can be fixed.*

*Amended 30 Dec 2026: the founder's answer to B46's halt, **option (a)**: "Spec change: add the results store's two files to the build, so stored records name the look and its one allowed read isn't flagged."*
- *`mnemosyne/result.py` and `mnemosyne/store.py` join `touches` (10 files, inside M's 14).*
- *Both footprints, the door's and the store's, gain `look_id`. It is stored in a side table in `0005`, in the same transaction as the result.*
- *`audit_seal` excuses one read only: a look's bound reader, whose footprint names that look, for that look's asset, inside that look's range. Every other sealed read is still reported, with a known answer for each way of failing ("The seal audit").*
- *Going over a line cap is recorded, not a halt (V2-D54). The file cap still halts.*

*Amended 27 Dec 2026 (V2-D63, the founder's answer to O-14). One shared sealed look per **chain** of linked ideas: if A overlaps B and B overlaps C, one look covers all three, even though A and C don't overlap. `members_for` returns the whole chain, not only direct siblings. This is the stricter choice the spec named as a one-function change. Rows 10 and 11 and the audit follow. (V2-D64's sealed-look bar, which tightens with the number of looks, is judged in B47 and B48; this build only stores the looks it counts.)*

## Why
Everything from 1 April 2026 onward is data nobody is allowed to look at while researching. It is the last honest test: a strategy gets **one** look at it, at the very end. In other people's code that "one look" was a promise kept in memory, and it broke two ways: asking twice gave two looks, and a data file one day longer counted as new data. Re-looking four times let a useless idea through 16% of the time instead of 5%. So here the promise is kept by the database: a second look for the same idea, or for its close relatives, is refused by a rule the code calling it can't switch off.

## Read first
- Master doc §6 "Sealed final block"; §10 V2-D34, V2-D38, V2-D46. `BUILD_NOTES.md` §2 "Sealed holdouts touched once".
- Specs B09 (append-only machinery, error codes), B14 (the door, `purpose`), B18 (`lineage`, siblings, chains).
- PostgreSQL docs, read fresh: exclusion constraints on range types; the `btree_gist` extension and who may create it.

## The rules (fixed here)

**A look** is a row: which asset (`BTC`, `ETH`), which date range, which hypothesis asked, when. Its range is always `[the seal date, the moment of the look)` (V2-D38), so any two looks at the same asset overlap.

**A look is spent for a whole chain at once (V2-D63).** When hypothesis H takes a look, one member row is written for H **and for every hypothesis linked to it through any path of siblings** (B18's chains: the connected group of the sibling graph, registered before the look), in the same transaction. The database refuses two member rows for the same asset and hypothesis whose ranges overlap. So:
- H asking again is refused (its own row is there);
- a sibling of H asking is refused (it was covered by H's look);
- a hypothesis with a sibling that was covered is refused too, because its own look would have to write a row for that sibling.

*(O-14, answered 27 Dec, V2-D63: a long chain A–B–C–D–E shares **one** look. A hypothesis that joins a chain after its look can't look either: its own look would have to write a row for a member that already has one.)*

**What the database enforces, and what it can't.**
- Wall: no second overlapping look for a hypothesis that has a member row. A look's range must start at the anchor stored for that asset. The requester must be among the members. Rows can't be changed or deleted.
- Not a wall: that the member list given is the complete chain. It is computed in Python (B18). `audit_looks()` recomputes every look's chain from registration times and reports any look that left out a hypothesis linked to it before the look. The gate audit runs it.

**The anchor.** The first look at an asset stores the seal date for it in `mnemosyne.seal_anchor` (one row per asset and series, never changed), read from `validation.yaml` (`seal`, B02). For a series look the anchor is that series' X from `series_window`, which is not in a protected file but can't change once registered. Every later look must start at its anchor. `audit_looks()` compares the asset anchors with the protected file, and scans every stored footprint: one that carries a look id but isn't that look's bound reader is reported.

**A look belongs to one edge check.** `take_look` takes the frozen edge-check config's hash, not a hypothesis: the hypothesis, the asset and `look_end` are read from that config. The column is `NOT NULL`. (B47's migration adds the foreign key to `edge_config` and a trigger that refuses a look unless that config has a `pre_look` verdict of `PENDING_SEALED_LOOK`. Until B47 lands, no look can be taken for real, because no config exists to name.)

**Reading sealed data: one reader per look.** After the look, exactly one VERIFICATION trial is bound to it (`bind_reader(look_id, trial_id)`; a unique constraint allows one binding per look). The trial must have the same strategy class and parameters as the config's candidate. The door (B14) gains the `sealed_look` read as a second function, `get_sealed_bars(key, start, end, *, look_id, trial_id, conn, root)`, which needs both `look_id` and `trial_id`: the read is allowed only if that trial is the look's bound reader, the asset matches, and the requested range lies inside the look's range. A missing `look_id` or `trial_id` raises B14's existing `SealedDataError`. `get_bars` keeps B14's signature and keeps refusing `purpose="sealed_look"` with `SealedDataError`, so B14's tests stay as they are (amended 30 Dec, second halt, option (a)). The footprint carries the look id (next paragraph). `purpose="research"` is unchanged: it never reads past the seal. *(Red team, finding F5: in the first draft any code holding a look id could read the sealed block any number of times.)*

**The look id on the footprint (amended 30 Dec, option (a)).**
- **Both footprints gain the same last field,** `look_id`, default `None`: `oceanus.door.Footprint` and `mnemosyne.result.Footprint`. So B14's test that the two match field for field (less `code_coordinate`) passes unchanged. The door fills it for a `sealed_look` read; a `research` read leaves it `None`.
- **It is stored in a side table,** `mnemosyne.trial_footprint_look` (one row per trial: `trial_id`, `look_id`), append-only, hashed and journaled like the others. `trial_footprint` gains no column: B09's `audit()` re-hashes every column, so a new one would make every stored footprint a hash mismatch.
- **`store_result` writes that row in the same transaction as the result:** all of it or nothing. A footprint with `look_id = None` writes no row. One that names a look that doesn't exist is refused (`ResultRefused`, naming the look, not `UnknownTrial`), and nothing is stored. `load_result` gives `look_id` back.
- **`store_result` doesn't judge the binding.** It stores what was read; the audits report what wasn't allowed.

**What `audit_seal` excuses (amended 30 Dec, option (a)).** Today it reports every footprint that read at or after its asset's seal date. It now leaves out a footprint's read of an asset only if **all** of these hold:
1. the footprint names a look (`trial_footprint_look`);
2. its trial is that look's bound reader (`sealed_look_reader`);
3. the asset is that look's asset;
4. `max_timestamp_read` lies inside that look's range (half-open: a bar opening exactly at the look's end is outside).

Everything else is reported exactly as before. It is judged asset by asset, so a footprint that names BTC and ETH under a BTC look is still reported for ETH. An asset with no seal date is always reported, look or no look. The function's signature and its findings' fields don't change.

**Data series that begin after the seal** (recorded trades, news; V2-D46). Before any research on such a series, its window is registered: `series_key`, the asset, `research_start`, and `X`, the date its own sealed block starts. Once registered it can't be changed. Inside `[seal date, X)`, prices of that asset may be read **only** through `join_prices_to_series`. It takes **event ids**, not times: the event times are read from the series' own registered event source (a `SeriesEvents` interface; collectors provide it in phase 3, tests use an in-memory one registered with the window). It refuses unknown ids, horizons above `max_horizon_bars` (24), and a request whose event windows together cover more than 25% of the bars in its range. *(Red team F7: with caller-chosen times, one "event" per bar rebuilt the sealed price path. The 25% is a starting value set here; it is a guard rail against reconstruction, not a research rule.)* Its footprint is tagged with the series. Sealed looks at the series' own block `[X, …)` use the same ledger with `series_key` set.

## Deliver
1. `0005_sealed_looks.sql`: extension `btree_gist`; tables `mnemosyne.seal_anchor`, `mnemosyne.sealed_look`, `mnemosyne.trial_footprint_look` (a footprint's look id), `mnemosyne.sealed_look_member` with `EXCLUDE USING gist (asset WITH =, series_key WITH =, hypothesis_id WITH =, look_range WITH &&)`, and `mnemosyne.series_window`; triggers for the anchor and requester rules; all append-only, hashed, journaled (B09).
2. `mnemosyne/looks.py`: `take_look(edge_config_hash, config) -> Look` (hypothesis, asset, `look_end`, `series_key` from the config; one transaction; raises `LookRefused` carrying the database's reason), `bind_reader(look_id, trial_id)`, `members_for(hypothesis_id)`, `looks_for(...)`, `register_series_window(...)`, `audit_looks(validation) -> list`. A `sealed_look_reader` table holds the bindings.
3. `oceanus/door.py`: the `sealed_look` read, `get_sealed_bars(key, start, end, *, look_id, trial_id, conn, root)` (`get_bars` keeps B14's signature and refuses `purpose="sealed_look"`), and `look_id` on its footprint. `oceanus/series_join.py`: `SeriesEvents`, `register_event_source(series_key, source)`, `join_prices_to_series(series_key, event_ids, horizon_bars) -> frame of returns from each event's next bar open over the horizon`.
4. `mnemosyne/result.py`: `look_id` on `Footprint`. `mnemosyne/store.py`: `store_result` and `load_result` carry it through the side table, and `audit_seal` excuses only a look's bound reader (amended 30 Dec).
5. Tests, the store's and the seal audit's included, in `test_looks.py`: no existing test file changes.

## Steps
1. Tests (red). 2. Migration. 3. `looks.py`. 4. The footprint's look id, the side table and `audit_seal`. 5. The door. 6. Series windows and the join. 7. Report.

## Known answers and checks
Seal date for `BTC` and `ETH`: `2026-04-01T00:00:00Z`. Hypotheses H1 and H2 are siblings; H3 is unrelated. Error codes: `23P01` exclusion violation, `P0001` raised by our trigger, `42501` permission denied.

Tests in this build create `edge_config` hashes as plain strings (the table and its trigger arrive with B47); B47 re-runs rows 1–4 through real configs. "H1 takes a look" means: a look under a config whose candidate belongs to H1.

| # | Action | Result |
|---|---|---|
| 0 | A look with no config hash | refused, `23502` (not null) |
| 1 | H1 takes a look at BTC, ending `2026-11-01T00:00:00Z` | stored; two member rows (H1, H2) |
| 2 | H1 again, ending `2026-12-01` | refused, `23P01` |
| 3 | H1 again, ending `2026-11-02` (one day more: the S13 trap) | refused, `23P01` |
| 4 | H2 (the sibling) asks | refused, `23P01` |
| 5 | H3 asks | stored |
| 6 | H1 asks for ETH | stored (another asset) |
| 7 | A look whose range starts `2026-07-01` | refused, `P0001` (must start at the anchor) |
| 8 | Member rows written without the requester among them | refused, `P0001` |
| 9 | After any refusal | no row of the refused look exists (all or nothing) |
| 10 | Chain: A–B siblings, B–C siblings, A–C not. A looks; then C asks | A stored, with **three** member rows (A, B, C); C refused, `23P01` |
| 11 | Same chain extended C–D, D–E, registered after A's look. D asks | refused, `23P01`: D's chain is A–E, and A, B, C already have rows (V2-D63) |
| 11b | A fresh chain P–Q, Q–R, R–S, all registered before anything looks. S looks | stored, four member rows (P, Q, R, S); then P asks → refused, `23P01` |
| 12 | The 8 attacks of B09 on each of the four tables, and on `sealed_look_reader` and `trial_footprint_look` | refused with B09's codes |
| 13 | Two sessions take the same look at once (20 trials) | exactly one succeeds each time |

**Door.**
- `sealed_look` without a `look_id` → `SealedDataError`. With look #1 and its bound reader: bars in `[2026-04-01, 2026-11-01)` are returned and the footprint names the look. Asking to `2026-11-01T01:00Z` → refused. Asking for ETH with a BTC look → refused.
- **One reader:** with look #1 but no bound trial → refused. Binding a second trial to look #1 → refused (`23505`). A trial whose parameters differ from the config's candidate → refused at binding. The bound trial reading twice (a resumed run) is allowed; any other trial is refused.
- `audit_looks` reports a stored footprint that carries look #1's id but belongs to another trial (inserted directly, as an attack).
- `research` for `[2026-03-01, 2026-04-01T00:00Z)` still works; one bar later is still refused, with or without a look.

**Audit.** A look stored with members {H1} although H2 was registered as its sibling before the look → `audit_looks` returns it. A look by A stored with members {A, B} although C was linked to B before the look → returned (the chain was cut short). A sibling registered **after** the look is not reported. An anchor that differs from the protected file is reported.

**The look id, stored (amended 30 Dec).**
- A result whose footprint names look #1 → `load_result` gives back an equal result, `look_id` included; one side-table row, one journal line, and B09's `audit()` finds nothing.
- A result with `look_id = None` → no side-table row, and its `trial_footprint` row and hash are the same as before this build.
- A footprint naming a look that doesn't exist → `ResultRefused`; no returns, trades, footprint or side-table row exists.
- B14's parity test (`test_the_doors_footprint_is_b11s_footprint_less_the_code_coordinate`) passes unchanged.

**The seal audit (amended 30 Dec).** Look #1: BTC, `[2026-04-01, 2026-11-01)`, bound reader trial R. Look #2: BTC, an unrelated hypothesis, the same range, bound reader trial Q. Each row is stored on its own, and "reported" means exactly one finding, `sealed data read`, for the asset named.

| # | The stored footprint | `audit_seal` |
|---|---|---|
| S1 | R's, names look #1, BTC, last bar read opens `2026-10-31T23:00Z` | nothing: the one excused read |
| S2 | R's, names **no look**, otherwise as S1 | reported, BTC |
| S3 | **Another trial's**, names look #1, otherwise as S1 | reported, BTC |
| S4 | R's, names **look #2** (R isn't its reader), otherwise as S1 | reported, BTC |
| S5 | Names look #1 **before any reader is bound** to it | reported, BTC |
| S6 | R's, names look #1, but the asset is **ETH** | reported, ETH |
| S7 | R's, names look #1, assets **BTC and ETH** | reported for ETH only |
| S8 | R's, names look #1, last bar opens **exactly at the look's end**, `2026-11-01T00:00Z` | reported, BTC |
| S9 | The bound reader of a look at `kraken-trades`' own block (`X = 2027-01-01`), names that look, last bar opens `2026-12-31T23:00Z`: past the seal, **before the look's range starts** | reported, BTC |
| S10 | R's, names look #1, and an asset with **no seal date** | reported, `no seal defined`, for that asset |
| S11 | An ordinary research trial's, no look, last bar opens at the seal | reported, BTC, as before this build |

**Series windows.**
- Register `kraken-trades` on BTC, research from `2026-06-01`, X `= 2027-01-01`. Registering it again with another X → refused.
- `join_prices_to_series` for 10 registered events inside `[2026-06-01, 2027-01-01)`, horizon 4 → 10 rows and a footprint tagged `kraken-trades`. An unknown event id → refused. An event outside the window → refused. Horizon 25 → refused. A source registering one event per hourly bar for a week, joined with horizon 1 → refused (coverage above 25%). The function has no parameter that takes times (signature inspected).
- `research` reads of BTC bars after the seal are still refused, series or no series.
- A look by H3 at the `kraken-trades` block and a look by H3 at plain BTC don't block each other: both are stored (different `series_key`).

## Known item, recorded here from B15 (the founder, 23 Dec)

- **The footprint should name its source directly.** B15's spec asked for the Bitstamp footprint to name `source = "bitstamp"`, but B14's `Footprint` has no `source` field, and `door.py` was outside B15's `touches`.
  - Today a footprint reaches its source only through its snapshot hash, which the loader's record (`v000N.source.json`) ties to `source`. Two series holding identical bars can't be told apart that way (Codex, P1 on #202).
  - The founder cleared this as a B15 deviation on 23 Dec and asked for it to be done by a later build that touches `door.py`. This is the next spec that lists `door.py`, and it already adds a field to the footprint (the look id).
  - **It isn't in Deliver yet.** Whether B46 takes it (a `source` field on `Footprint`, filled from the series key, with a test that two sources with identical bars give different footprints) is the founder's decision when this spec is next reviewed.

## Not in this build
Deciding when to look (B47's verdict state) · running the candidate on the sealed block (B48) · recording which sealed dates other families' research has read on a confirm record (B48 reads the footprints) · the sealed-look bar of V2-D64 (B47, B48).

## Halt if
- `btree_gist` can't be created by the database owner in CI or on the Mac's Postgres.
- An exclusion constraint can't be made append-only-safe with B09's triggers.
- The build would touch more files than M's cap (14): move series windows and the join to their own build, and say so. **Going over a line cap is not a halt** (V2-D54; amended 30 Dec): finish, and record the overrun in the report, with the figure and the multiple.

## For the gate
`BUILD_NOTES.md` §2 (this build edits it): "V2-D34 is enforced by an exclusion constraint on member rows (B46); the member list is audited, not walled". V2-D63's chain rule, with rows 10, 11 and 11b as its examples.
