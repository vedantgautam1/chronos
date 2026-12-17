```yaml
id: B05P
title: "A Claude review mode for Codex-built pull requests: findings posted as a review with severity tags, read by the chain; the review's model follows the build's size"
size: M
model: opus
who: founder          # run by hand: it changes .github/ and v2/tools/loop (16 Dec)
needs: [B05L]
ticks: 3
touches:
  - .github/workflows/v2-agent-build.yml
  - .github/workflows/v2-loop.yml
  - v2/tools/loop/chain.py
  - v2/tools/loop/review_post.py                     # new
  - v2/tests/tools/loop/test_claude_review.py        # new
  - v2/tests/tools/loop/test_two_builders.py        # the three tests below (amendment, 17 Dec)
may_modify_tests:
  - v2/tests/tools/loop/test_two_builders.py      # three tests that pin "until B05P" (amendment, 17 Dec)
adds_dependencies: []
```

# B05P — the Claude review mode

*Amended 17 Dec 2026, raised by the builder at step 1 (builder rule 9). Three of B05L's merged tests pin what a Codex-built pull request does **until B05P**: a green one only waits, and none is ever dispatched or labelled. Those are exactly the answers this build changes. `v2/tests/tools/loop/test_two_builders.py` is now frozen, so B05P may edit it, but only as "Editing B05L's three tests" below says.*

*Founder decision, 16 Dec 2026 (B05L approved). Codex-built pull requests are reviewed by Claude, Claude-built ones by Codex. The review's model tier follows the build's size: an S build is reviewed by Sonnet, an M build by Opus.*

## Why

- **The Codex review exists, the Claude one doesn't:** Codex reviews Claude's builds through `@codex review`. The chain reads its summary comment and its P0/P1 badges (B05G). Nothing reviews a build that Codex wrote.
- **The reviewer agent exists:** `.claude/agents/chronos-reviewer.md` defines it (B04), but nothing runs it on GitHub.

## Read first

- `docs/v2/build/specs/README.md`, in full (the reviewer's rules).
- `.claude/agents/chronos-reviewer.md`, `.github/workflows/v2-agent-build.yml`, `v2/tools/loop/chain.py` (`codex_state`, `blocking_threads`, B05L's routing).

## Deliver

1. **Mode `review` of v2-agent-build.**
   - **The gate:** the build must be in the ladder with `builder: codex`, and its pull request must be open with the status `needs_review`. Otherwise the run fails and nothing runs.
   - **The model:** `sonnet` for size S and `opus` for size M, read from the ladder. Anything else is `opus`, with a notice. The spec's own `model:` is the *builder's* model, not the reviewer's.
   - **No tick:** this mode never uses one, and never changes the status file.
2. **The reviewer** (claude-code-action, Act as `chronos-reviewer.md`, with no GitHub tool and no push):
   - It checks out the pull request's head and runs the tests, ruff and guards itself.
   - It reads the diff against the spec on v2-build.
   - It writes its findings to `$RUNNER_TEMP/review.json`, as `{"head": <sha>, "findings": [{"severity": "P0"|"P1"|"P2"|"P3", "path", "line", "title", "body"}]}`, and nothing else.
   - **What counts as blocking:** a finding is blocking only if it's P0 or P1, as for Codex.
3. **`review_post.py`, a plain step, not Claude.**
   - **Validates** the file: the head equals the pull request's head; every severity is one of the four; every path is in the pull request's diff.
   - **Posts one pull request review** (event `COMMENT`), with one inline comment per finding. Each comment's body starts `**[P1] <title>**`.
   - **Posts a summary comment** with the hidden marker `<!-- chronos-claude-review:v1 {"head": "<sha>", "blocking": <n>} -->`. Both use the workflow's own token, so both are authored by `github-actions[bot]`.
   - **An invalid file** posts nothing, and the run fails.
4. **`chain.py` reads it for Codex-built pull requests.**
   - **Review state:** `claude_review_state(comments, head)` is `none`, `completed` or `blocking=n`, from `github-actions[bot]` markers for the head only.
   - **Blocking findings:** counted as unresolved review threads whose first comment is by `github-actions[bot]` and starts `**[P0]` or `**[P1]`.
   - **What it does:**
     - green checks and no review of the head → `DISPATCH review`, once per head;
     - a completed review with blocking findings → `NONE` ("waits: B05Q's runner fixes Codex-built pull requests");
     - clean → LABEL or MERGE, as for any build (B05H's conditions, with "Codex completed a review of the head" read as "the other vendor completed a review of the head").
5. **v2-loop** dispatches `review` like any other mode.

## Editing B05L's three tests (amendment)

In `test_two_builders.py`, and nowhere else:

- **`test_a_green_codex_pull_is_not_sent_to_codex`:**
  - **now asserts:** `DISPATCH` with mode `review`;
  - **still asserts:** never `REQUEST_REVIEW`.
- **`test_the_reviewer_is_always_the_other_vendor`:**
  - **Codex-built:** never `REQUEST_REVIEW`; a `DISPATCH` only with mode `review`; `LABEL` or `MERGE` only when the Claude review of the head is completed with no blocking finding, never on Codex's review alone.
  - **Claude-built:** never mode `review`, as before.
  - **The walk:** gains the Claude review states.
- **`test_an_open_codex_pull_does_not_stop_the_claude_start`:** its Codex-built pull request is one already waiting, with its Claude review asked for. The assertion is unchanged: an open Codex-built pull request doesn't stop the Claude start.

**Kept:**
- **No weakening:** no other test there changes, and no assertion is removed or loosened beyond what's written here.
- **Nothing hidden:** nothing is skipped or xfailed.
- **Anything else is outside this amendment:** halt.

## Steps

1. The test file, committed red.
2. `review_post.py` (green).
3. `chain.py` (green).
4. The workflows, then the dry-runs.
5. Report, CHANGELOG and status. Then the full suite, ruff, actionlint and guards; status `needs_review`.

## Known answers and checks

1. **`review_post.py`,** with a canned `gh`:
   - **a valid file** with a P1 and a P3 → one review with two comments, `**[P1] …` and `**[P3] …`, and a marker with `"blocking": 1`;
   - **refused, with nothing posted,** in each of these cases:
     - a wrong head;
     - a `P5`;
     - a path outside the diff.
2. **The model:** the gate gives `sonnet` for an S build and `opus` for an M build. A `builder: claude` build is refused.
3. **`chain.decide` for a Codex-built pull request:**
   - no review → `DISPATCH review`, once;
   - blocking 1 → `NONE`;
   - clean → LABEL;
   - a marker from any author but `github-actions[bot]` is ignored, as is a marker for an older head.
4. **Spoofing:** a `**[P0]` thread opened by anyone but `github-actions[bot]` doesn't count.
5. **Dry-runs with a stub `gh`:** the review mode's gate, then `review_post.py`, then the chain's next step.
6. **actionlint:** no new finding. **Guards:** all seven pass. **Full suite and ruff:** green.

## Halt if

- claude-code-action can't be run with no GitHub-writing tool and still check out the pull request's head.
