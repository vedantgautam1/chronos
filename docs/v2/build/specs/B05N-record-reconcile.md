```yaml
id: B05N
title: "The loop re-dispatches a merge record that never happened (Codex P2 on #95)"
size: S
model: opus
who: founder          # run by hand: it changes .github/ and v2/tools/loop (16 Dec)
needs: [B05M]
ticks: 2
touches:
  - v2/tools/loop/chain.py
  - .github/workflows/v2-loop.yml
  - v2/tests/tools/loop/test_chain_record.py         # new
may_modify_tests: []
adds_dependencies: []
```

# B05N — a merge record that never happened is retried

*Founder's plan, 16 Dec 2026, step 4: "the record-merge concurrency fix (Codex's open P2 from #95) as a small build".*

## Why

- **The finding:** Codex's P2 on #95 says that when merges arrive while a record run is pending, GitHub cancels the pending run, even with `cancel-in-progress: false` (its concurrency documentation says so). The cancelled build is then never recorded: "this workflow has no reconciliation or retry trigger" [Certain — the #95 review comment].
- **What B05H already fixed:** the cancellation **between builds**. The record job's group is `v2-record-merge-<build>`, so records of different builds never cancel each other [Certain — `v2-record-merge.yml` at `7c9bce4`].
- **What's still open:** any record run that is cancelled, times out or fails for any other reason leaves the build unrecorded, and nothing notices. Its status on v2-build stays `needs_review`, and the loop's `next_action` reads it as still waiting.

## Read first

- `docs/v2/build/specs/README.md`, in full.
- `v2/tools/loop/chain.py` and `.github/workflows/v2-loop.yml` (as B05M left them), and `.github/workflows/v2-record-merge.yml` (its `resolve` job and the dispatch input `pr`).

## Deliver

1. **`chain.py` finds unrecorded merges.** A merge is *unrecorded* when all of these hold:
   - a pull request from `claude/<id>` in this repository was merged into v2-build within the last 7 days;
   - `status/<id>.json` on v2-build's checkout still says `needs_review`;
   - no pull request from `doc/<id lower>-merged` is open;
   - no v2-record-merge run is queued or in progress.
2. **A new step, `RECORD`.** For the oldest unrecorded merge, `decide` prints `RECORD` with the pull request's number and its merge commit as the head, before anything else except the emergency stop. It's printed once per merge commit, marked `record-asked:<merge sha>` on that pull request.
   - **Already asked, and still unrecorded:** a notice once, `record-failed`: "The merge record for <id> (#<n>) didn't happen after a retry. Record it by hand (rule 6)."
3. **v2-loop runs it:** for `RECORD`, the Act step dispatches `v2-record-merge.yml` with `-f pr=<n>`. It then comments on that pull request: one line, carrying the hidden marker.

## Steps

1. The test file, committed red.
2. `chain.py` (green).
3. `v2-loop.yml`, then the dry-runs.
4. Report, CHANGELOG and status. Then the full suite, ruff, actionlint and guards; status `needs_review`.

## Known answers and checks

1. **`test_chain_record.py`,** through `decide` on canned facts:
   - **a merged build whose status says `needs_review`,** with no record pull request and no record run → `RECORD` with its number and merge sha;
   - **the same with `record-asked:<sha>` already sent** → a `record-failed` notice, once, then nothing;
   - **a record pull request open, or a record run active** → no `RECORD`;
   - **a status that says `merged`** → nothing;
   - **two unrecorded merges** → the older first;
   - **with the emergency stop in force** → `NONE`;
   - **with a build pull request needing a step** → `RECORD` still comes first.
2. **A gather test with a canned `gh`:** only `claude/*` pull requests merged into v2-build within 7 days are read. A pull request from another repository, or one closed unmerged, is never a candidate.
3. **Dry-runs with a stub `gh`:**
   - `RECORD` dispatches v2-record-merge with the right `pr` and posts the marker;
   - a second run after the marker posts `record-failed`.
4. **On the real repository, read-only:** `chain.py` lists no unrecorded merge apart from any whose record pull request is open at the time.
5. **actionlint:** no new finding. **Guards:** all seven pass. **Full suite and ruff:** green.
