```yaml
id: B05I
title: "v2-agent-build accepts the loop's own dispatch (allowed_bots: github-actions); the merge gate checks both paths of a rename"
size: S
model: opus
who: founder          # run by hand: it changes a founder-owned workflow (16 Dec)
needs: [B05H]
ticks: 2
touches:
  - .github/workflows/v2-agent-build.yml
  - v2/tools/loop/chain.py
  - v2/tests/tools/loop/test_chain_renames.py     # new
may_modify_tests: []
adds_dependencies: []
```

# B05I — the loop's own dispatch reaches the builder; renames in the merge gate

*Founder decision, 16 Dec 2026. Two fixes after B05H merged (#112). A new build, because B05H is merged.*

## Why

1. **The loop's dispatch is refused.** `v2-loop` dispatched `v2-agent-build` for B07 three times (runs #8, #9, #10, 16 Dec 01:39–01:59 UTC). Each failed in the claude-code-action step with "Workflow initiated by non-human actor: github-actions (type: Bot). Add bot to allowed_bots list or use '*' to allow all bots." [Certain — run logs, 16 Dec].
   - **The cause:** a dispatch made with `GITHUB_TOKEN` has `github-actions[bot]` as its actor, and the action's `allowed_bots` input defaults to empty, which allows no bots.
   - **How the action matches** [Certain — read, claude-code-action v1 `src/github/validation/actor.ts` and `permissions.ts`, 16 Dec]:
     - its human-actor check lowercases each `allowed_bots` entry and the actor, and strips a trailing `[bot]`, so `github-actions` matches `github-actions[bot]` and no other account;
     - its write-permission check passes any actor whose login ends in `[bot]` without an API call.
   - **Not `*`:** on a public repository, `*` lets any GitHub App start the builder with a prompt it controls (the action's own warning).
2. **Codex P2 on #112 (`chain.py:332`).** When a pull request renames a file, GitHub's files API reports the destination as `filename` and the source as `previous_filename`. `changed_files()` keeps only `filename`. So a PR that moves a founder-owned file into an unowned folder (for example `v2/tools/loop/chain.py` to `v2/src/chronos2/`) shows no owned path, and `merge_blocker()` could allow an automatic merge.

## Read first

- `docs/v2/build/specs/README.md`, in full.
- `.github/workflows/v2-agent-build.yml` (the claude-code-action step), `v2/tools/loop/chain.py` (`changed_files`, `merge_blocker`), `v2/tests/tools/loop/test_chain_merge.py`.

## Deliver

1. **`allowed_bots: "github-actions"`** in `v2-agent-build.yml`'s claude-code-action step `with:`. It is exactly that string: no other bot, never `*`. No other input of that step changes, and no other step gains `allowed_bots`. A comment above it says why, with the run numbers.
2. **Both paths of a rename.**
   - `changed_files()` returns every record's `filename`, plus its `previous_filename` when present.
   - The completeness check compares the **number of API file records** with the PR's `changed_files` count, not the number of paths. Any mismatch returns `None`, as now.
   - `merge_blocker()` then judges every returned path, so a rename from or to a founder-owned path blocks.

## Steps

1. The tests and the check, committed red.
2. Deliver 2 (green), then Deliver 1 (the check passes).
3. Report, CHANGELOG and status; full suite, ruff, actionlint and guards; status `needs_review`.

## Known answers and checks

1. **`test_chain_renames.py`,** with `chain._gh`/`chain._items` replaced by canned API answers:
   - a rename of `v2/tools/loop/chain.py` to `v2/src/chronos2/chain.py`: both paths returned; `merge_blocker` blocks, naming `v2/tools/loop/chain.py`;
   - a rename from `v2/src/chronos2/a.py` to `v2/src/chronos2/b.py`: no blocker;
   - a rename of an unowned file into `.github/`: blocks;
   - two records, one a rename (three paths), with `changed_files` 2: complete (three paths); with `changed_files` 3: `None`.
2. **The workflow check** (a script, run by hand, output pasted in the report):
   - exactly one claude-code-action step, with `with.allowed_bots == "github-actions"`;
   - no other step anywhere in `.github/workflows/` sets `allowed_bots`, and no file contains `allowed_bots: "*"`;
   - every other input of that step is unchanged from `v2-build`;
   - the action's matching rule, reimplemented from its source, accepts `github-actions[bot]` and `github-actions`, and refuses `dependabot[bot]`, `chatgpt-codex-connector[bot]`, `renovate[bot]` and `some-app[bot]`;
   - actionlint is clean.
   - Red first: on `v2-build` the step has no `allowed_bots`.
3. **Live, after the founder merges:** the next `v2-loop` dispatch of `v2-agent-build` gets past the actor check. The report says this is still to see.
4. Guards pass locally; the full suite passes.

## Not in this build

- Any other input of the claude-code-action step, its permissions, or its tools.
- `allowed_non_write_users`. Not needed: the permission check passes `[bot]` actors.

## Halt if

- The action still refuses `github-actions[bot]` with `allowed_bots: "github-actions"` in a live run.
- The fix needs any bot other than `github-actions` allowed.

## For the gate

The report names runs #8–#10 and answers whether any other step of the chain can be refused because a bot started it.
