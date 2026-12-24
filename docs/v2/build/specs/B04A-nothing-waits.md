```yaml
id: B04A
title: "Nothing waits without a reason: every ready item handled on each wake-up, the loop woken by events, a merge by the loop wakes what the founder's merge would, the level script and level 1 (V2-D57)"
size: M
model: opus
who: founder          # built by hand: it changes the loop, two workflows and the VPS timer (V2-D57)
needs: [B05Z]
ticks: 3
touches:
  - v2/tools/loop/chain.py                              # plan(): every ready step; the three waits fixed; P2/P3 logged
  - v2/tools/loop/next_action.py                        # parked builds don't count as in flight; same-builder overlap
  - v2/tools/loop/levels.py                             # new: the level script and the decision log
  - v2/tools/loop/level3.yaml                           # new: the founder-owned level 3 list
  - v2/tools/loop/codex_runner.py                       # the idle check with no AI; Claude-built CHANGELOG sync
  - v2/tools/loop/vps/chronos-codex.timer               # 20 minutes -> 2 minutes
  - .github/workflows/v2-loop.yml                       # acts on every step; wakes what a founder merge wakes; level 1
  - .github/workflows/v2.yml                            # workflow_dispatch, so a loop merge runs v2-build's checks
  - docs/v2/build/HANDBOOK.md                           # §2A step 8 (2 minutes); every timer and wait, listed
  - v2/tests/tools/loop/test_chain_merge.py             # may_modify: a P3-only comment no longer blocks (3 cases)
  - v2/tests/tools/loop/test_claude_review.py           # may_modify: one assertion (a Claude P3 no longer blocks)
  - v2/tests/tools/loop/test_codex_runner.py            # may_modify: one assertion (the timer's interval)
  - v2/tests/tools/loop/test_nothing_waits.py           # new
  - v2/tests/tools/loop/test_levels.py                  # new
may_modify_tests:
  - v2/tests/tools/loop/test_chain_merge.py             # the {"codex_comments": 1} cases of test_each_condition_failing_on_its_own_is_named and test_a_failing_condition_labels_and_names_it_in_the_notice; test_a_p3_only_codex_comment_labels. A logged P2/P3 no longer blocks (V2-D57); a P0/P1 still does
  - v2/tests/tools/loop/test_claude_review.py           # test_auto_merge_reads_the_claude_review_for_codex_pulls: the "commented" case (a logged P3 now merges); its other two assertions stay
  - v2/tests/tools/loop/test_codex_runner.py            # test_the_units_say_what_the_spec_says: "OnUnitActiveSec=20min" becomes "OnUnitActiveSec=2min"; nothing else in it changes
adds_dependencies: []
```

# B04A — nothing waits without a reason; the level script; level 1

*V2-D57, the founder's instruction of 24 Dec: the first of exactly three builds the build-system freeze is lifted for. Files touched: 14, the M cap, the three frozen tests it must edit included; `AGENTS.md` moves to B04B for that reason. It is more than one idea (BLUEPRINT 2.7) because the founder named three builds, not more. Lines will very likely go over the M caps (V2-D54: recorded, not a halt).*

## Why

Reproduced from `chain.py`'s `decide()` on `v2-build` at 9af351f [Certain — read]:

- **(a) A halted build blocks every other Claude build.** B15 halted, its halt notice already sent (marker `halted:<head>` present), B18 runnable. `_halted` returns `None` (notice sent), `_for_pull` returns `(None, False)`, so B15 is neither acting nor waiting; then `decide` reaches "`any(p.builder == "claude" for p in facts.pulls)` → NONE: every open build pull request has been dealt with" and B18 never starts.
- **(b) The same with B15 only ready to merge.** `_ready` returns `None` once `ready-to-merge:<head>` was sent, and the same line returns NONE. Separately, `next_action` counts a `needs_review` build as in flight, so it would not name B18 either.
- **(c) A running Claude build blocks Codex's pull requests.** `decide` returns NONE ("a v2-agent-build run is in progress or queued") before it looks at any pull request, so a clean Codex-built pull request waits for the whole Claude round (up to 90 minutes).
- **One step per wake-up.** `decide` returns the first step; v2-loop does it and stops. Two ready pull requests take two wake-ups, and the second wake-up may be the 45-minute heartbeat.
- **A merge by the loop wakes less than the founder's merge.** A merge with `GITHUB_TOKEN` starts no `pull_request` or `push` workflow (GitHub's rule). B05H dispatches `v2-record-merge` after its own merge, but nothing runs `v2` on `v2-build` (it has no `workflow_dispatch`), so a red `v2-build` after a loop merge would go unseen, and `v2-loop`'s own `workflow_run` on `v2` never fires.
- **The Codex runner looks every 20 minutes,** and each look runs the full `chain.gather` (dozens of GitHub API calls) even when nothing changed.
- **Auto-merge refuses any inline comment,** P3 included (B05H), and nothing sorts findings by topic.

## Read first

- `docs/v2/build/specs/README.md`, in full; master doc §10 V2-D57.
- `v2/tools/loop/chain.py` (all of it); `v2/tools/loop/next_action.py`: `decide`, `_shared`, `RECORD_FILES`.
- `.github/workflows/v2-loop.yml`; `.github/workflows/v2-record-merge.yml` (its `workflow_dispatch`); `.github/workflows/v2.yml`.
- `v2/tools/loop/codex_runner.py`: `main`, `work_for`, `sync_round`; `v2/tools/loop/vps/chronos-codex.timer`.
- `v2/tests/tools/loop/test_chain.py`, `test_chain_merge.py`, `test_chain_answer.py`, `test_two_builders.py` (what must keep passing).

## Deliver

1. **`chain.plan(facts) -> tuple[Step, ...]`: every step that is ready now, in the order they should run.** `decide(facts)` stays, returns `plan(facts)[0]`, or NONE whose reason lists **every** item that waits, each with its reason (below). Every frozen test of `decide` keeps passing.
   - The emergency stop still returns only NONE.
   - **A pull request waiting only on a person is parked, not in flight:** halted with its notice sent and no answer yet; or `ready-to-merge` sent and not merged. A parked pull request never stops another build starting.
   - **A running `v2-agent-build` blocks only what needs `v2-agent-build` or a Claude-built branch:** DISPATCH and CLEAR for Claude-built pull requests. Notices, labels, merges, records and every Codex-built step still run (`test_chain_answer`'s `test_no_dispatch_while_an_agent_run_is_active` and `test_chain`'s `test_a_running_agent_build_stops_everything_but_the_halt` keep passing: their only step is a Claude dispatch).
   - At most one DISPATCH to `v2-agent-build` per plan (its concurrency group runs one at a time); at most one MERGE per plan (the next merge waits for the dispatched `v2` run on `v2-build`, item 4).
   - **The fallback start** runs when no Claude-built pull request is in flight (parked ones don't count) and `next_action` names a Claude build.
   - **"Nothing waits without a reason":** every open pull request and every runnable ladder entry the plan does not act on appears in the NONE reason with one plain reason ("checks pending", "Codex reviewing <head7>", "parked: waiting on the founder's answer", "waiting on v2-agent-build run <id>", "shares <path> with B18 in flight"). A test walks a fixture of every state and fails if any item has no reason.
2. **`next_action.decide(..., parked=frozenset())`.** A parked build counts as not in flight for "one build in flight per builder", and stays not done for `needs`. The same-builder `touches` overlap rule of B05L now applies between a new build and a parked one of the same builder too (RECORD_FILES aside). Default empty: every existing caller and frozen test unchanged.
3. **The three reproductions are the first tests**, red on today's code (step 1):
   - (a) B15 `halted`, `halted:<head>` sent, `next_kind=START_BUILD`, `next_id=B18` → `decide` gives `DISPATCH B18 build`.
   - (b) B15 `needs_review`, checks green, Codex clean, `ready-to-merge:<head>` sent, same next → `DISPATCH B18 build`.
   - (c) `agent_build_active=True`, one Claude-built pull request `building`, one Codex-built pull request clean with a Claude review → `LABEL` (or `MERGE` with the switch on) for the Codex one.
4. **A merge by the loop wakes everything the founder's merge would.** After every MERGE, v2-loop dispatches: `v2-record-merge` (as now), **`v2` on `v2-build`** (new `workflow_dispatch:` trigger in `v2.yml`, no inputs, permissions unchanged), and `v2-loop` itself. **If `v2` on `v2-build` is red, or not finished, no further MERGE happens** (`Facts.base_green`: the latest `v2` run on `v2-build`'s head, any event; pending counts as not green) and the founder is notified once per `v2-build` head ("v2-build is red at <head7>; merging stopped").
5. **The loop wakes on events.** List each event the founder named and the trigger that carries it, in the HANDBOOK; add a trigger where one is missing:
   - checks finished: `workflow_run` of `v2` and `v2-guards` (exists);
   - review finished: Codex's comment edit (exists); the Claude review: `workflow_run` of `v2-agent-build` (exists);
   - pull request merged: by the founder, `workflow_run` of `v2` on `v2-build` (exists); by the loop, item 4's dispatch;
   - halt written: by the loop, its own dispatch (exists); by the VPS runner, the push's `v2` run (exists);
   - answer given: `issue_comment` `/answer` (exists).
   - **The 45-minute heartbeat stays,** as the backup for lost events only. The plan is the same whatever woke it.
6. **The level script, `v2/tools/loop/levels.py`, with its list in `v2/tools/loop/level3.yaml`.**
   - `level_of(item) -> Level(n, reasons)` for an item of kind `pull`, `halt`, `finding` or `spec`. Pure, no I/O but the list file. Level 3 if **any** of: a changed path matches a level 3 path; the topic text (title, halt reason and options, finding text, spec title and Deliver) has a level 3 word; the item modifies or deletes an existing test file, or a spec's `may_modify_tests` is non-empty (a weaker test can't be told from a stronger one by a script); the kind or path is unknown. Level 1 if the item is of a level 1 kind (item 7) and nothing makes it 3. Otherwise 2.
   - **A halt's level comes from the decision, not the build:** its reason, its options, and the paths of what an option would change (a spec change: that spec's `touches` and known answers; a clear or a `Review:`: none). So a size halt on a statistics build is level 2 to answer, and the build's merge is still judged by its own paths.
   - `level3.yaml`: `paths` (at least `v2/src/chronos2/stats/**`, `costs/**`, `mnemosyne/**`, `oceanus/door.py`, `oceanus/instruments.py`, `v2/config/**`, `v2/src/chronos2/fixtures/touchstones/**`, `v2/migrations/**`, `v2/tools/loop/**`, `v2/tools/guards/**`, `.github/**`, `.claude/**`, `CLAUDE.md`, `AGENTS.md`, `CODEOWNERS`, `v2/pyproject.toml`, `v2/uv.lock`, `docs/v2/CHRONOS_V2.md`, `docs/v2/build/gates/**`, `docs/v2/build/specs/README.md`, `docs/v2/build/BLUEPRINT.md`), `words` (at least: money, cost, fee, commission, funding, slippage, spread, basis, price, capital, statistic, p-value, sharpe, dsr, bootstrap, tolerance, threshold, seed, validation, verdict, acceptance, trial, risk, limit, sizing, kelly, drawdown, seal, sealed, footprint, look-ahead, token, secret, credential, key, security, permission, spend, budget, credit, paid, billing, architecture, dependency, library, gate, main, live, paper, order, broker, ibkr, loosen, skip, xfail, deselect, weaken, director), and `kinds_level1`. Words match whole words, case ignored.
   - **It is founder-owned twice:** `v2/tools/loop/**` is in the guards' FOUNDER_OWNED and has an owner in CODEOWNERS. The director (B04B) can't edit it; a test asserts both.
   - The director may later raise or lower a level with a logged reason (B04B), but `effective_level(script_level, director_level)` never returns less than 3 when the script said 3, and never less than the script's level when the director's reason is missing. Tested here.
   - **The decision log.** `levels.log(entry)` appends one JSON line to `log/<YYYY-MM>.jsonl` on the branch `chronos-log` (created on first use, pushed with the loop's token, never merged anywhere): time, actor (`script` or `director`), item, level, reasons, action, the commit or comment it produced, and how to revert it. Every step v2-loop carries out is logged. A test reads back what it wrote.
7. **Level 1, carried out by v2-loop with its own token, no AI:**
   - **clean build pull requests:** MERGE with the switch on (B05H's conditions), now only if the pull request is level 1 or 2 by item 6; a level 3 one is labelled for the founder as now;
   - **P2/P3 findings don't block; P0/P1 do.** An unresolved P2/P3 thread no longer stops MERGE: each is written to the log (vendor, severity, file, line, first line) before the merge, and named in the merge notice. **A P2/P3 whose text or file is level 3 makes the pull request level 3** and becomes a plain question to the founder in the ready notice, even if its thread is resolved;
   - **record pull requests:** as B05F/B05H (unchanged);
   - **threads already fixed or accepted:** resolved with the loop's token (GraphQL `resolveReviewThread`) only when (i) the thread is outdated and the same vendor's review of the current head reports no P0/P1, or (ii) the founder's own reply in the thread starts with "accepted". Logged;
   - **flaky checks:** a failed required check whose log matches a known transient line (`Data limit exceeded`, `toomanyrequests`, `TLS handshake timeout`, `Could not resolve host`) is re-run once per head (`gh run rerun --failed`) before any fix round. Logged;
   - **CHANGELOG-only conflicts:** Codex-built, as B05Z. **Claude-built: the VPS runner syncs them too** (`sync_round` extended to Claude-built `needs_review` pull requests), because a push with the loop's token starts no check. **This widens the runner token's use from Codex branches to Claude branches: tokens are level 3, so the founder's merge of this spec is the approval;** if the founder declines, this sub-item is dropped and Claude-built conflicts keep B05Z's notice;
   - **extra ticks:** a ticks-exhausted halt whose only options are B05W's one or two more ticks is answered "one more tick" once per build by the script, then goes to the founder (level 2 once B04B is on).
8. **The VPS runner looks every 2 minutes, and an idle look uses no AI and almost no API.** The timer's `OnUnitActiveSec` becomes `2min`. Before the full gather, `codex_runner.idle()` compares `git ls-remote origin` (refs and their SHAs; git's protocol, not the REST API) and one conditional `GET /repos/{repo}/events` with the last `ETag` (a `304` costs no rate limit) against the previous run's fingerprint in the runner's state folder. Nothing changed and no lock due to go stale → exit 0 at once, without `codex login status`, the sandbox check or `gather`. The report measures the API calls of an idle and of a busy run and shows the hourly total stays under 20% of the token's 5,000 an hour; if it doesn't, the builder sets the interval to the smallest that does and says so.
9. **Every other timer and wait in the loop is listed in the HANDBOOK** with "removed" or why it stays. The builder starts from this list [Certain — read] and adds any it finds:
   - `v2-loop` cron `*/45`: stays, the backup for lost events.
   - `chronos-codex.timer` 20 min: becomes 2 min (item 8).
   - `v2-agent-build` waits up to 20 minutes for checks after a round: stays (it marks the pull request ready and asks for review inside the same run); the loop no longer depends on it, because item 5 acts on the checks' own events.
   - `v2-record-merge` waits up to 30 minutes for the record's checks: stays, bounded; B05N retries.
   - `RECORD_GRACE_MINUTES = 60` (B05R): stays: it is what stops a duplicate record.
   - `claim_hours: 3`: stays: a lock older than that is treated as abandoned.
   - `RECORD_DAYS = 7`, `CODEX_LIMIT_SECONDS`, the sandbox's 60 seconds and the jobs' `timeout-minutes`: bounds, not waits; stay.
   - "one build in flight per builder" and the `touches`-overlap wait: stay, with item 1's parked rule.
   - notices "once per head": stay.

## Steps

1. The tests, red: the three reproductions (Deliver 3), the parked and the agent-run rules, the plan's every-item-has-a-reason walk, the merge wake-ups and the red-`v2-build` stop, the level script and its list (a case per level 3 path and word family, the halt-from-the-decision rule, `effective_level`), the log round-trip, the idle check (unchanged fingerprint → no gather; changed → gather), the threads rule, the flaky re-run. Run; paste the failing summary.
2. `chain.py` and `next_action.py` (Deliver 1–3); then `levels.py` and `level3.yaml` (6).
3. `v2-loop.yml`, `v2.yml` (4, 5, 7); the frozen-test edits listed in `may_modify_tests`, nothing more.
4. `codex_runner.py`, the timer (7's Claude-built sync, 8); the HANDBOOK (8, 9; the VPS commands to reinstall the timer).
5. Dry runs of v2-loop's act step against stub `gh` for: two ready pull requests in one run; a merge followed by the three dispatches; `v2-build` red. The report, the CHANGELOG section, status `needs_review`, in the commit with the last code.

## Known answers and checks

- (a), (b), (c) of Deliver 3 give exactly the steps stated, and fail on 9af351f.
- Two clean Codex-built pull requests and one runnable Claude build → `plan` returns LABEL, LABEL, DISPATCH (in pull-request number order, the dispatch last); with the switch on, MERGE, LABEL, DISPATCH (one MERGE per plan).
- With `base_green=False`, no MERGE in any plan, and the notice `base-red:<v2-build head>` once.
- `level_of` on: a pull request changing only `v2/src/chronos2/stats/x.py` → 3; only `docs/v2/build/reports/B18.md` → not 3; a halt "the build wrote 470 lines against the 400 cap; record it and carry on?" with options "Review: record the overrun" and "Spec change: split it" → 2; a P3 "typo in the fee table's comment" on `v2/config/venues/x.yaml` → 3; an unknown kind → 3; a spec with `may_modify_tests: [x]` → 3.
- `effective_level(3, 1) == 3`; `effective_level(2, 1, reason="")` == 2; `effective_level(2, 1, reason="record only") == 1`; `effective_level(1, 3, reason="x") == 3`.
- An idle runner run with an unchanged fingerprint makes 0 calls to `chain.gather` and 0 `codex` calls (stubbed and counted).
- `test_chain.py`, `test_chain_answer.py`, `test_chain_record*.py`, `test_two_builders.py`, `test_decision_table.py` pass unmodified.

## Not in this build

The director and its alerts (B04B); spec drafting (B04C); any change to who may merge into `main`; any change to GitHub settings (the report lists the ones that matter; the founder changes them).

## Halt if

A frozen test outside `may_modify_tests` would have to change · an idle check can't be made without AI or within the API budget · the CHANGELOG sync for Claude-built pull requests would need a token other than the runner's existing one · anything would let the loop merge a level 3 pull request.

## For the gate

The new waits list; measured API calls per idle and busy runner run; any GitHub setting the founder must change.
