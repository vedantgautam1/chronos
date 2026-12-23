```yaml
id: B05Z
title: "The Codex service fetches every branch before each run, so it never acts on a stale copy of a build or lock branch; COMPONENTS.md and BUILD_NOTES.md no longer stop Claude's and Codex's builds running side by side"
size: S
model: opus
who: founder          # run by hand: it changes v2/tools/loop and the VPS setup (23 Dec)
needs: [B05Y]
ticks: 2
touches:
  - v2/tools/loop/vps/chronos-codex.service           # the first ExecStartPre line
  - docs/v2/build/HANDBOOK.md                         # §2A: what the fetch is for; replacing the 23 Dec drop-in
  - v2/tools/loop/next_action.py                      # RECORD_FILES gains two paths
  - v2/tests/tools/loop/test_fetch_and_shared_docs.py # new
may_modify_tests: []
adds_dependencies: []
```

# B05Z — fetch every branch; two shared documents

*Asked for by the founder on 23 Dec. The id was reserved for the tester Postgres spec (#183, closed and deferred on 22 Dec); that spec gets a new id if it is ever revived. The founder's rule from 23 Dec: after B05Z, no more build-system builds unless one blocks a Chronos build.*

## Why

- **B22 sat for a day on a halt that was already cleared** [Certain — read, 23 Dec]:
  - `chronos-codex.service` fetches only `v2-build` before each run.
  - `facts.py` reads each build's status file (`_build`) and each lock's tip (`_locks`) from the runner's local `refs/remotes/origin/<branch>`. Only `ls-remote` (which branches exist) is live.
  - The runner's copy of `claude/b22` was last updated by its own halt push (31329fc, 22 Dec 15:33). The loop cleared the halt on GitHub (5ed6452, 16:22), which the runner never fetched. So every run printed `NONE: B22 is halted and waiting for you to clear it`.
  - The same goes for lock branches, and for any build branch the GitHub side changes after the runner's last push to it (review files, clears).
  - **Fixed on the VPS by hand, 23 Dec:** a drop-in, `/etc/systemd/system/chronos-codex.service.d/fetch-all.conf`, adds `ExecStartPre=/usr/bin/git fetch -q --prune origin +refs/heads/*:refs/remotes/origin/*`. B22 resumed on the next run (tick 2, 9f4ad92). This build puts the line in the repo's unit, so a fresh install has it and the drop-in can go.
- **The two builders mostly take turns** [Certain — read]:
  - `next_action._shared` keeps a Claude build and a Codex build from being in flight together when their specs' `touches` share a path. Only `RECORD_FILES` don't count: the CHANGELOG, LEDGER, status files and reports.
  - Nearly every spec also lists `docs/v2/COMPONENTS.md`, and many list `docs/v2/BUILD_NOTES.md`. So B14 can't start while B22 is in flight (both list BUILD_NOTES.md), and while B16 or B17 is in flight every Claude build but B21 waits on COMPONENTS.md.
  - Builds only add their own section to these two documents, so a clash is a merge of two added sections, like the CHANGELOG's.

## Read first

- `docs/v2/build/specs/README.md`, in full.
- `v2/tools/loop/vps/chronos-codex.service`; `docs/v2/build/HANDBOOK.md` §2A steps 6 and 8.
- `v2/tools/loop/facts.py`: `gather`, `_locks`, `_build`.
- `v2/tools/loop/next_action.py`: `RECORD_FILES`, `_shared`, `_shares_paths`.
- `v2/tests/tools/loop/test_two_builders.py`: `test_shared_paths_wait`, `test_the_record_files_do_not_count`.

## Deliver

1. **The unit fetches every branch.** The first `ExecStartPre` line becomes:
   `ExecStartPre=/usr/bin/git fetch -q --prune origin +refs/heads/*:refs/remotes/origin/*`
   - It replaces the `v2-build`-only fetch, which it covers. The checkout, clean and `uv sync` lines after it don't change.
   - `--prune` drops copies of branches deleted on GitHub, so a deleted lock can't read as held.
   - The comment above it says why: the loop reads build and lock branches from `origin/*`.
2. **HANDBOOK §2A:**
   - one sentence at step 6 saying the unit fetches every branch, and why;
   - a short "Replacing the 23 Dec drop-in" note: after this build merges, copy the unit again, delete `/etc/systemd/system/chronos-codex.service.d/fetch-all.conf`, `daemon-reload`, and check with `systemctl cat chronos-codex.service | grep -c "git fetch"`, which must print 1.
3. **`RECORD_FILES` gains `docs/v2/COMPONENTS.md` and `docs/v2/BUILD_NOTES.md`.** The name stays, so no caller changes. Its comment says these two are shared documents that builds only add sections to. Nothing else in `next_action.py` changes.
4. **A new test file, `test_fetch_and_shared_docs.py`** (red first):
   - the unit's first `ExecStartPre` is exactly the line in Deliver 1, and no line fetches only `v2-build`;
   - a Claude build and a Codex build whose touches share only `docs/v2/COMPONENTS.md` and `docs/v2/BUILD_NOTES.md` both start;
   - two builds that share those two files **and** one source path still wait (the exemption is for those two files, nothing wider);
   - the HANDBOOK names the drop-in's path and the `grep -c` check.

## Tests this change breaks

None [Certain — run, 23 Dec]: with Deliver 1 and 3 applied to v2-build at 2dadc5c, the 801 tests in `v2/tests/tools` pass. No test pins the fetch line. `test_the_record_files_do_not_count` checks four paths still don't count, and they still don't. `test_shared_paths_wait` uses source paths only. So `may_modify_tests` is empty.

## Not in scope

- The tester's missing Postgres (the deferred spec).
- Fetching inside `facts.gather` itself. The GitHub workflows check out every branch already; only the VPS unit didn't.
- Who builds what (a separate spec moves B18 and B21 to Codex).

## Done when

- The new tests failed first and pass; the rest of the suite, ruff and the guards pass.
- The report quotes the old and new fetch line and `RECORD_FILES`.
- The founder copies the unit to the VPS and removes the drop-in (HANDBOOK note). Until then the drop-in's extra fetch is harmless: it fetches the same refs twice.
