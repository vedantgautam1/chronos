```yaml
id: B05R
title: "The merge-record retry waits an hour after the merge and reads the live status, so it never duplicates a record that just landed"
size: S
model: opus
who: founder          # run by hand: it changes v2/tools/loop (17 Dec)
needs: [B05N]
ticks: 2
touches:
  - v2/tools/loop/chain.py
  - v2/tests/tools/loop/test_chain_record_race.py    # new
may_modify_tests: []
adds_dependencies: []
```

# B05R — the merge-record retry, without the race

*Found by the builder on 17 Dec 2026 while building B05P. B05N's retry recorded B05L's merge a second time.*

## Why

- **What happened** [Certain — v2-loop run 50122279693, v2-record-merge run 50122481517, pull requests #140 and #142]:
  1. At 18:08:39 a v2-loop run checked out v2-build.
  2. At 18:08:44 B05L's record pull request, #140, merged.
  3. The run's facts took 40 seconds to gather. By the end the record run had finished and #140 was closed, but the checkout still said `needs_review`. So `chain.py` printed `RECORD`.
  4. v2-loop dispatched v2-record-merge again. It opened #142, which merged as an empty commit (`fee546f`).
- **The cost this time:** nothing, since the duplicate changed no file.
- **Why it needs fixing anyway:** the race can repeat on any merge, and a second record is never right.
- **The cause:** B05N reads the status from v2-loop's checkout, and it can act on a merge only seconds old.

## Read first

- `docs/v2/build/specs/README.md`, in full.
- `v2/tools/loop/chain.py`: `merged_unrecorded`, `_record` and `gather` (B05N).

## Deliver

1. **An hour's grace:** `RECORD_GRACE_MINUTES = 60`. A merge younger than that is never `RECORD`ed or reported. v2-record-merge's own run is limited to 45 minutes.
   - **Where the time comes from:** `Facts` gains `now`, the time the facts were read. `decide` stays pure and compares `merged_at` with it.
2. **The live status:** `merged_unrecorded` reads each candidate's status from v2-build through the API at the moment of reading (`contents/docs/v2/build/status/<ID>.json?ref=v2-build`), not from the checkout. A read that fails raises `ChainError`; it's never guessed.
3. **Unchanged:** nothing else in B05N, including its markers, notice and order.

## Steps

1. The test file, committed red.
2. `chain.py` (green; every existing test green).
3. Report, CHANGELOG and status. Then the full suite, ruff and guards; status `needs_review`.

## Known answers and checks

1. **The grace:**
   - an unrecorded merge 11 minutes old → no step;
   - one 61 minutes old → `RECORD`;
   - one exactly 60 minutes old → `RECORD`.
2. **The live status:**
   - the checkout says `needs_review` but the API says `merged` → not a candidate;
   - an API read that fails → `ChainError`.
3. **B05N's tests** stay green unchanged. Their merges are older than an hour against their facts' `now`, or `now` defaults to a time that keeps them so.
4. **Guards:** all seven pass. **Full suite and ruff:** green.
