```yaml
id: B05G
title: "The continuous loop: each step dispatches the next, a 45-minute heartbeat, one build at a time, the founder notified"
size: M
model: opus
who: founder          # run by hand: it changes founder-owned workflows
needs: [B05F]
ticks: 3
touches:
  - .github/workflows/v2-loop.yml              # new
  - .github/workflows/v2-agent-build.yml
  - v2/tools/loop/chain.py                     # new
  - v2/tests/tools/loop/test_chain.py          # new
  - docs/v2/build/HANDBOOK.md
may_modify_tests: []
adds_dependencies: []
```

# B05G — the continuous loop

*Founder priority, 15 Dec 2026: the build loop runs continuously without the founder, except for merges and real halts. Approved on #104 with two changes: the Codex trigger fires on edited issue comments too, and B05G's code is pre-cleared up to 450 strict lines. The founder's nine requirements are split across two builds, because together they come to about 700 lines of code. BLUEPRINT 2.7 allows no L: such a build is split before it starts.*
- *This build, B05G, does requirements 1, 2a, 2b, 3, 4, 5, 7 and 9: the chain, the heartbeat, the halt and the notices.*
- *B05H does requirements 2c, 6 and 8: dispatching from `v2-record-merge`, the auto-merge switch, and the record-merge fixes.*

## Why

Today every step waits for the founder:
- A build ends at "ready, Codex asked".
- A red check waits until someone starts `fix-checks`.
- A Codex finding waits until someone starts `fix-review`.
- The next build waits until someone starts it.

`next_action.py` already decides what comes next from the repository alone [Certain — read, `v2/tools/loop/next_action.py`]. What's missing is something that runs it and acts on it, every time a step finishes and on a timer as a backstop.

**Facts this design rests on:**
- **Dispatches with `GITHUB_TOKEN` start runs.** "events triggered by the `GITHUB_TOKEN` will not create a new workflow run, with the following exceptions: `workflow_dispatch` and `repository_dispatch` events always create workflow runs" [Certain — read, docs.github.com, "GITHUB_TOKEN", 15 Dec].
- **Which workflow file each trigger runs.**
  - `workflow_run`, `issue_comment` and `schedule` run the **default branch's** copy of the workflow (`v2-build`) [Certain — read, docs.github.com, "Events that trigger workflows", 15 Dec].
  - `pull_request_review` and `pull_request_review_comment` run on the pull request's merge ref, so their workflow file can come from the build branch. **This build doesn't listen to them.**
  - The schedule can be delayed under load; its shortest interval is 5 minutes.
- **How Codex reports a review** [Certain — read, #83 and #84, 15 Dec]:
  - It posts one issue comment, its "Codex Review Summary", and edits it as the review progresses.
  - The comment carries a machine-readable `codex-review-state` with the reviewed `commit_sha`.
  - With findings, it also leaves inline review comments, each with a `P0`–`P3` badge. Without findings, it reacts 👍 and leaves no review.
- **Who can mark a PR ready.** `CODEX_TRIGGER_TOKEN` can't call `markPullRequestReadyForReview` ("Resource not accessible by personal access token", `v2-agent-build` run 4, B09A) [Certain — founder's report, 15 Dec].

## Read first

- `docs/v2/build/specs/README.md`, in full.
- `docs/v2/build/specs/B05D-agent-build-workflow.md`, `B05E-…`, `B05F-agent-build-from-b13.md`.
- `.github/workflows/v2-agent-build.yml`, `.github/workflows/v2-record-merge.yml`.
- `v2/tools/loop/next_action.py`, `facts.py`, `ladder.py`.

## Deliver

1. **`v2/tools/loop/chain.py`, new: what the chain does next, decided by a pure function.** It follows `next_action.py`'s design: `decide(facts) -> Step` does no I/O, and a test imports it with `subprocess` and `socket` patched to raise. `gather()` reads the facts with `gh`. `main()` prints the step as JSON.
   - **Facts:**
     - an open `chronos-halt` issue;
     - whether a `v2-agent-build` run is queued or in progress;
     - `next_action.py`'s answer;
     - for the open `claude/*` pull request into `v2-build`, if there is one:
       - its head sha, draft state and labels;
       - `status/<id>.json` at the head (state, ticks), and the ladder's `ticks` for the build;
       - the required checks on the head: each of the five the ruleset names, pending, pass or fail;
       - Codex's state for the head: none, requested, running or completed, read from the summary comment's `commit_sha`;
       - Codex's unresolved review threads with a `P0` or `P1` badge;
       - the chain's earlier notices on this head (see Deliver 4).
   - **Steps, first match wins:**
     1. **halt open** → `NONE` ("halted").
     2. **an agent-build run queued or running** → `NONE` ("a run is in progress").
     3. **an open `claude/*` pull request:**
        - status `halted` → `NOTIFY halted` (once per head);
        - any required check pending → `NONE`;
        - any required check failed → `DISPATCH fix-checks` if ticks used < ticks allowed, else `NOTIFY ticks-exhausted` (once per head);
        - all green, Codex completed on the head, an unresolved P0/P1 → `DISPATCH fix-review`, under the same ticks rule;
        - all green, Codex completed on the head, no unresolved P0/P1 → `LABEL ready-to-merge` and `NOTIFY ready-to-merge` (once per head);
        - all green, Codex not completed on the head → `REQUEST_REVIEW` if no `@codex review` was posted after the head commit, else `NONE` (waiting for Codex).
     4. **no open `claude/*` pull request:** `next_action.py` says `START_BUILD` or `RESUME_BUILD` → `DISPATCH build <id>`. Anything else → `NONE`, with next_action's reason.
   - **Tests** in `v2/tests/tools/loop/test_chain.py`: every branch above, the "first match wins" order, the once-per-head rule, and the no-I/O test.
2. **`.github/workflows/v2-loop.yml`, new: runs `chain.py` and does what it says.**
   - **Triggers:**
     - `schedule: "*/45 * * * *"` (requirement 3, the heartbeat; cron can't express exactly 45 minutes across the hour, so it runs at :00 and :45; state this in the header);
     - `workflow_dispatch`;
     - `workflow_run` (`completed`) of `v2-agent-build`, `v2` and `v2-guards`, on branches `claude/**` (requirement 2a);
     - `issue_comment` (`created`, `edited`), with the job's `if:` keeping only comments by `chatgpt-codex-connector[bot]` on pull requests (requirement 2b). **`edited` is required (founder, #104):** Codex posts its summary comment when a review starts and edits it to "Completed" when it finishes, so the finished review arrives only as an edit.
   - **Every run checks the halt first** (requirement 9). If the halt query fails, it does nothing and shows red.
   - **Concurrency:** group `v2-loop`, `cancel-in-progress: false`. A dropped pending run loses nothing, because each run decides from the repository's state, not from its event.
   - **Actions, all with `GITHUB_TOKEN`, except where stated:**
     - `DISPATCH`: `gh workflow run v2-agent-build.yml --ref v2-build -f build=<id> -f mode=<mode>`;
     - `LABEL`: `gh pr edit --add-label ready-to-merge`;
     - `NOTIFY`: Deliver 4;
     - `REQUEST_REVIEW`: posts `@codex review` with `CODEX_TRIGGER_TOKEN`, in a step whose only call is that comment.
   - **Permissions:** `actions: write` (dispatch), `contents: read`, `pull-requests: write`, `issues: write`, `checks: read`.
   - **A failed run notifies** ("chain step failed", with the run's link), unless the failure was the halt check.
3. **`.github/workflows/v2-agent-build.yml`:**
   - **a. The `build` input becomes optional** (requirement 1). If it's empty, the gate runs `chain.py`:
     - `DISPATCH build <id>` → it builds that id;
     - anything else → it exits green, saying why.
     - `mode` then defaults to `build`.
   - **b. Mark ready with `GITHUB_TOKEN`** (requirement 5). `gh pr ready` and `gh pr ready --undo` both use the workflow's own token. `CODEX_TRIGGER_TOKEN` is used only for the `@codex review` comment.
   - **c. One run at a time** (requirement 4). The concurrency group stays `v2-agent-build` (one run in progress at a time). The lock (B05F) still refuses a second session on the same build. `chain.py`'s rule 2 means the chain never dispatches while a run is queued or running.
   - **d. On a halt the builder writes** (status `halted`): the run ends green and `v2-loop`'s next run sends the notice.
4. **Notices** (requirement 7).
   - **Form:** a comment with `GITHUB_TOKEN` (author `github-actions[bot]`, never the founder's account) that @-mentions `vedantgautam1`. It says what happened, the build, the head sha, and the run's link.
   - **Where:** on the build's pull request if there is one. Otherwise on one open issue labelled `chronos-loop`, created by the first notice that needs it.
   - **Kinds:** `ready-to-merge`, `halted`, `ticks-exhausted`, `chain-step-failed`.
   - **Once per head:** each notice carries a hidden marker `<!-- chronos-chain:<kind>:<head sha> -->`, and `chain.py` doesn't repeat a kind for the same head.
5. **`docs/v2/build/HANDBOOK.md`, §2:**
   - how the loop now runs by itself;
   - what wakes it;
   - the 45-minute heartbeat;
   - how to stop it (`chronos-halt`);
   - what the notices mean;
   - that merging is still the founder's (until B05H's switch).

## Steps

1. **The checks first** (the B05F method: the workflow parts have no test file, so a script run by hand checks them and its output goes in the report). Also write `test_chain.py`. Run both against `v2-build` as it is: they fail.
2. **`chain.py`**, until `test_chain.py` passes.
3. **`v2-loop.yml`.** Checks 2–4 pass.
4. **`v2-agent-build.yml`** (Deliver 3). Checks 5 and 6 pass.
5. **The handbook.**
6. **Finish:** all checks pass. Report, CHANGELOG and status go in the last commit.

## Known answers and checks

1. **actionlint is clean** on `v2-loop.yml` and `v2-agent-build.yml`, and shellcheck is clean on their `run:` blocks.
2. **`v2-loop.yml`, dry-run with a stub `gh`, once per branch of Deliver 1.** For each, the stub's call log is pasted, showing exactly the expected calls:
   - halt open;
   - halt query fails (red, no call after it);
   - agent-build running;
   - PR halted;
   - checks pending;
   - checks failed with ticks left (one `workflow run … -f mode=fix-checks`);
   - checks failed with ticks used up (one notice, no dispatch);
   - P0/P1 open (fix-review);
   - Codex clean (label plus notice);
   - Codex not asked (one `@codex review` with the trigger token);
   - Codex asked, not finished;
   - no PR and next_action `START_BUILD` (one `workflow run … -f build=<id> -f mode=build`);
   - no PR and next_action `WAIT_FOUNDER`;
   - a second run on the same head sends no second notice.
3. **Token use, read from the file:** `CODEX_TRIGGER_TOKEN` appears in exactly one step's `env` in `v2-loop.yml`, the `REQUEST_REVIEW` step, and that step's only `gh` call is `gh pr comment … --body "@codex review"`.
4. **The triggers:**
   - `workflow_run` lists `v2-agent-build`, `v2`, `v2-guards` and branches `claude/**`;
   - `issue_comment` lists both `created` and `edited`, and its job `if:` requires `chatgpt-codex-connector[bot]` and a pull request. A dry-run with an `edited` event payload, a Codex summary for the head marked completed and no findings, ends in `LABEL` and `NOTIFY ready-to-merge`;
   - no `pull_request_review` or `pull_request_review_comment` trigger;
   - a `schedule` exists.
5. **`v2-agent-build` with an empty `build`,** dry-run with a stub `gh` and a stub `chain.py` answer:
   - `DISPATCH build B10` → the gate outputs `build=B10`, `mode=build`;
   - `NONE` → the run ends green at the gate.
6. **`gh pr ready` and `--undo` use `GITHUB_TOKEN`:** in `v2-agent-build.yml`, `CODEX_TRIGGER_TOKEN` is used only for the `@codex review` comment (read from the file and dry-run).
7. **Guards pass locally,** and the full suite passes, as for every build.
8. **Live, after the founder merges B05G** (in the report as a follow-up, not a condition of the merge):
   - one heartbeat run;
   - one `workflow_run`-woken run.
   - Whether `workflow_run` fires after a run that `GITHUB_TOKEN` dispatched, and whether GitHub stops the chain after three `workflow_run` hops, is confirmed then. The heartbeat is the backstop either way.

## Not in this build

- Merging anything automatically, and any change to `v2-record-merge.yml` (B05H).
- Any change to `next_action.py`'s decisions, the ladder, the guards or the rules for builders and reviewers.
- Running the reviewer session of README's loop. In this chain Codex reviews, as in B05D–B05F.

## Halt if

- Any step needs the founder's token for anything but the `@codex review` comment.
- The chain would need to listen to `pull_request_review` or `pull_request_review_comment`, whose workflow file comes from the build branch.
- Code goes over **450 strict lines**. The founder pre-cleared B05G up to 450, above the M cap of 400 (#104, 15 Dec). The estimate is 380–450: `chain.py` about 250, `v2-loop.yml` about 150, `v2-agent-build.yml` about +40. Raise it as soon as it's clear that it will pass 450 (builder rule 9).

## For the gate

`HANDBOOK.md` §2: the continuous loop. The report lists every dispatch path, with the check that covers it.
