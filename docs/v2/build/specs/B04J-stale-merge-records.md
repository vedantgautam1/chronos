```yaml
id: B04J
title: "A merge record that went stale is rebuilt on v2-build's tip and merged by its own run"
size: S
model: opus
who: founder          # built by hand: the loop's code and workflows are 3e (V2-D57)
needs: [B04B]
ticks: 2
touches:
  - v2/tools/loop/record_refresh.py                     # new: the record rebuilt on v2-build's tip
  - .github/workflows/v2-record-merge.yml               # the refresh loop around the check-and-merge step
  - docs/v2/build/HANDBOOK.md                           # "What reaches you"
  - v2/tests/tools/loop/test_record_refresh.py          # new
may_modify_tests: []
adds_dependencies: []
```

# B04J — A stale merge record repairs itself

*The founder's instruction of 30 Dec, "the loop stops needing the founder for routine things": item 4, moved out of B04I the same day to keep that build in size. It needs neither B04H nor B04I. Files touched: 4.*

## Why

**A merge record goes stale when another merge lands first** [Certain — #255, 30 Dec].
- B05O merged at 04:48:28 and B43 at 04:48:48. B05O's record was written on B05O's merge commit, without B43.
- `earlier-tests` and `guards` then failed at 04:50, and the workflow left the record for the founder.
- The loop's one re-run couldn't help: the branch already existed, and "a branch this run didn't create is never reused".
- A session merged v2-build in by hand at 05:14, and the founder merged at 05:27.

## Read first

- `v2-record-merge.yml`, all of it, and B05F's and B05H's specs (the founder's limits of 15 Dec).
- `chain.py`: `_record`, `merged_unrecorded`.

## Deliver

1. **A stale record is rebuilt by its own run.** In `v2-record-merge.yml`, after a failed check or a conflict:
   - If v2-build's tip is not in the record's branch, the run fetches the tip and writes the same record again on it with `record_refresh.py`. The new commit has two parents, the old record and the tip, so the push needs no force.
   - It closes and reopens the pull request with the trigger token, because a push made with the workflow's own token starts no checks. This is that token's only new use. If the reopen fails, the record is left for the founder.
   - Then the same check-and-merge step runs again, comparing with the tip instead of the merge commit. Its rules don't change: the head is the commit this run pushed, the diff is exactly the record, and every required check passed.
   - At most three rebuilds. The job's time limit goes from 45 to 120 minutes, with 30 minutes for each wait as today.
   - If v2-build hasn't moved, a failed check is a real failure and is left for the founder at once, as today.
   - If the tip already holds the record, the run closes the pull request and ends green.
2. **HANDBOOK, "What reaches you":** a record reaches the founder only after three rebuilds, a real failure, or a reopen that failed.

## Steps

1. `test_record_refresh.py` (red), `record_refresh.py` → green.
2. The workflow, with its script run in the test, then HANDBOOK.
3. The whole of `v2/tests/tools/`, report, CHANGELOG, status `needs_review`.

## Known answers and checks

- **#255 replayed,** in a throwaway repository with a stand-in `gh`: the record written on the first merge, a second merge landing, the checks failing. One rebuild, a fast-forward push, the diff exactly the record against the tip, then the merge. With v2-build moving each time: three rebuilds, then left for the founder. With v2-build not moved: no rebuild. With someone else's commit on the branch: no rebuild and no merge.
- Two builds with neighbouring `LEDGER.md` rows, recorded at the same time, both end up recorded.
- The workflow runs through `actionlint` and `shellcheck`, as B05F did.

**Existing tests this breaks: none expected** [Likely — read]. The nearest are `test_chain_record.py` and `test_facts_automation_checks.py` (job names). The first step runs them before any code is written.

## Not in this build

A record for a build merged while its status still said `halted` (B43's own record failed on that, 30 Dec), and rebuilding spec fixes that went out of date (#262): see the open questions on the pull request.

## Halt if

- An existing test would have to change.
- Reopening the pull request with the trigger token doesn't start the required checks.
- A rebuild would need a force push.

## For the gate

Every rebuilt record since this build, with how many rebuilds it took.
