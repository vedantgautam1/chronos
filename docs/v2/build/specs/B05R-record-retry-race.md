```yaml
id: B05R
title: "The merge-record retry waits an hour after the merge and reads the live status, so it never duplicates a record that just landed; the Claude review's mutation evidence moves to its summary"
size: S
model: opus
who: founder          # run by hand: it changes v2/tools/loop (17 Dec)
needs: [B05N]
ticks: 2
touches:
  - v2/tools/loop/chain.py
  - v2/tests/tools/loop/test_chain_record_race.py    # new
  - v2/tools/loop/review_post.py                     # amendment, 21 Dec
  - .github/workflows/v2-agent-build.yml             # amendment, 21 Dec
  - v2/tests/tools/loop/test_review_mutation.py      # new; amendment, 21 Dec
  - v2/tests/tools/loop/test_claude_review.py        # its reviews gain the mutation field (amendment, 21 Dec)
  - v2/tools/loop/codex_runner.py                    # two fixes from Codex's review of #152 (amendment, 21 Dec)
  - v2/tests/tools/loop/test_codex_runner_fixes.py   # new; amendment, 21 Dec
may_modify_tests:
  - v2/tests/tools/loop/test_claude_review.py        # amendment, 21 Dec: its reviews gain the mutation field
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

- **Amendment, 21 Dec (Codex P2 on #143, approved by the founder):** B05P's reviewer must add a P3 finding saying what it broke on purpose. `review_post.py` posts every finding as a review comment. `_pull()` counts those comments in `claude_comments`, and `merge_blocker()` refuses auto-merge whenever that count is nonzero, whatever the severity. So with `AUTO_MERGE=on`, **no Codex-built pull request can ever auto-merge**, however clean [Certain — read: v2-agent-build.yml 655-656, review_post.py, chain.py `merge_blocker`]. The evidence belongs in the summary, not in the findings.

## Read first

- `docs/v2/build/specs/README.md`, in full.
- `v2/tools/loop/chain.py`: `merged_unrecorded`, `_record` and `gather` (B05N).

## Deliver

1. **An hour's grace:** `RECORD_GRACE_MINUTES = 60`. A merge younger than that is never `RECORD`ed or reported. v2-record-merge's own run is limited to 45 minutes.
   - **Where the time comes from:** `Facts` gains `now`, the time the facts were read. `decide` stays pure and compares `merged_at` with it.
2. **The live status:** `merged_unrecorded` reads each candidate's status from v2-build through the API at the moment of reading (`contents/docs/v2/build/status/<ID>.json?ref=v2-build`), not from the checkout. A read that fails raises `ChainError`; it's never guessed.
3. **The mutation evidence, in the summary (amendment):**
   - `.chronos-review.json` gains a required top-level `mutation` object: `{"broke": "<what was broken, where>", "caught_by": "<test id>" or null}`.
   - **`review_post.py`:**
     - checks it: missing, not an object, or an empty `broke` → `ReviewError`, and nothing is posted;
     - writes it into the summary comment, in one line: `Broke on purpose: <broke>. Caught by: <caught_by>.`;
     - when `caught_by` is null or empty, writes `Caught by: no test.`, counts it as one blocking finding in the marker's `blocking`, **and posts one file-level comment itself** on the first changed file: `**[P1] A mutation no test caught**`, with what was broken. The chain blocks on unresolved bot [P0]/[P1] threads, not on the marker (Codex P2 on #150). That thread is what blocks, and what the founder can resolve, as for any finding.
   - **v2-agent-build.yml, review mode:** the prompt asks for the `mutation` object and no longer asks for a P3 finding. If no test went red, it says to set `caught_by` to null; the poster then adds the P1 itself.
   - **Unchanged:** findings, severities, the review comments, `claude_comments` and `merge_blocker`.
4. **Two fixes to B05Q's runner (amendment; Codex's review of #152):**
   - **The repository path is resolved first.** `run_round` makes `repo` absolute before anything else. With the service's `--repo .`, step 1's test run used the relative `v2/.venv/bin/python` from inside a temporary checkout, where it doesn't exist, and the round crashed.
   - **A stale-lock resume obeys the tick limit.** A `building` pull request with a stale lock and no ticks left → the ticks halt, never another round.
5. **Unchanged:** nothing else in B05N, including its markers, notice and order.

## Steps

1. The test file, committed red.
2. `chain.py` (green; every existing test green).
3. The mutation evidence and the runner fixes (amendment): `test_review_mutation.py` red, then `review_post.py`, the workflow prompt and the `mutation` field in `test_claude_review.py`'s reviews (green).
4. Report, CHANGELOG and status. Then the full suite, ruff and guards; status `needs_review`.

## Known answers and checks

1. **The grace:**
   - an unrecorded merge 11 minutes old → no step;
   - one 61 minutes old → `RECORD`;
   - one exactly 60 minutes old → `RECORD`.
2. **The live status:**
   - the checkout says `needs_review` but the API says `merged` → not a candidate;
   - an API read that fails → `ChainError`.
3. **The mutation evidence (amendment):**
   - a review with no findings and `mutation: {"broke": "x", "caught_by": "tests/t.py::test_a"}` → no review comment; the summary says `Broke on purpose: x. Caught by: tests/t.py::test_a.`; the marker says `blocking: 0`. So `claude_comments` is 0 and `merge_blocker` passes on the Claude review.
   - the same with `caught_by: null` → the summary says `Caught by: no test.`; marker `blocking: 1`;
   - `mutation` missing, or `broke` empty → nothing posted (`ReviewError`);
   - the review-mode prompt in v2-agent-build.yml asks for `mutation` and no longer contains "Add one P3 finding";
   - `caught_by: null` also posts exactly one comment, file-level, starting `**[P1] A mutation no test caught**`. A Codex-built pull request with that thread unresolved is never labelled or merged (`decide` with `claude_blocking=1`, `claude_comments=1`);
   - `test_claude_review.py`'s cases are unchanged except that their reviews carry a `mutation` object.
4. **The runner fixes (amendment):**
   - `run_round` given a relative `repo` (`.`, from inside that folder) completes a build round, and step 1's message carries its test result;
   - a stale-lock `building` pull request with `ticks == ticks_allowed` → `HALT_TICKS`.
5. **B05N's tests** stay green unchanged. Their merges are older than an hour against their facts' `now`, or `now` defaults to a time that keeps them so.
6. **Guards:** all seven pass. **Full suite and ruff:** green.
