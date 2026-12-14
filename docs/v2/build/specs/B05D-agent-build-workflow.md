```yaml
id: B05D
title: "A build started from the Actions tab: one workflow runs the Opus builder on GitHub and asks Codex to review"
size: S
model: opus
who: founder          # run by hand: both files it changes are founder-owned
needs: [G1]
ticks: 2
touches:
  - .github/workflows/v2-agent-build.yml
  - docs/v2/build/HANDBOOK.md
may_modify_tests: []
adds_dependencies: []
```

# B05D — the agent build workflow

## Why

Today a build runs only from a session the founder starts by hand or from the cloud loop. The founder wants a third route: start one named build from GitHub's Actions tab, have the Opus builder do it on GitHub's machines under the same rules as any build, open its pull request into `v2-build`, and ask Codex to review it. Nothing merges without the founder.

The founder chose this route and its requirements on 14 Dec, and accepted writing the spec and building it in the same session for this build-setup item. The credential already exists: `/install-github-app` saved the repository secret `CLAUDE_CODE_OAUTH_TOKEN` [Certain — founder's statement]. The repository's default branch is `v2-build` and it is public [Certain — run: `gh repo view`, 14 Dec]. An open-issue label `chronos-halt` already exists [Certain — run: `gh label list`, 14 Dec].

**Identity, settled by the founder on 14 Dec (PR #86):** the action signs in as the **Claude GitHub App**, its default. Per `code.claude.com/docs/en/github-actions`, that default needs `id-token: write`, and commits made with the workflow's own `GITHUB_TOKEN` don't trigger workflows, so a pull request pushed that way would never start the required `v2-guards` check [Certain — founder's reading of the documentation, 14 Dec]. The workflow therefore grants `id-token: write` and does **not** pass `github_token` to the action.

## Read first

- `docs/v2/build/specs/README.md`, in full.
- `.claude/agents/chronos-builder-opus.md` (the builder the workflow runs).
- `.github/workflows/v2-guards.yml`, its header: why it uses the ordinary `pull_request` event, and why the founder's review of `.github/` is the wall.
- `docs/v2/build/HANDBOOK.md` §2 (starting, stopping, taking over).
- `anthropics/claude-code-action` v1's own documentation, **read fresh at build time** for the exact input names (the token input, the prompt, the allowed-tools setting) and the permissions it needs. Do not write them from memory; `v2-guards.yml` records what happened when a workflow was designed from memory.

## Deliver

1. **`.github/workflows/v2-agent-build.yml`**, on `v2-build` (the default branch, which is where GitHub reads a manually started or scheduled workflow from):
   - **Triggers:** `workflow_dispatch` with one input, `build`, default `B19`. A daily `schedule` trigger is present in the file **but commented out**.
   - **`concurrency`:** one run at a time across the repository, `cancel-in-progress: false`.
   - **`timeout-minutes: 90`** on the job.
   - **`permissions`:** `contents: write`, `pull-requests: write`, `issues: read`, `id-token: write`, `actions: read`. Nothing else at workflow level.
   - **Identity:** the action authenticates as the Claude GitHub App. No `github_token` input is passed to it. The checkout sets `persist-credentials: false`, so the workflow's own `GITHUB_TOKEN` is not left behind as git's credential for the builder's pushes.
   - **Step 1, the halt check:** check out `v2-build`. If any **open** issue carries the label `chronos-halt`, the job ends successfully at this step and runs nothing after it. If the check itself cannot run (the issue query fails), the job stops and runs nothing after it: a check that cannot run is never a pass.
   - **Step 2, the build:** `anthropics/claude-code-action@v1`, authenticated with `claude_code_oauth_token: ${{ secrets.CLAUDE_CODE_OAUTH_TOKEN }}`. Its prompt tells it to:
     - act as the Chronos builder defined in `.claude/agents/chronos-builder-opus.md`;
     - build the requested build from `docs/v2/build/specs/<build>-*.md`, following `CLAUDE.md` and `docs/v2/build/specs/README.md`;
     - commit on `claude/<build in lower case>` and push, with the usual draft-then-ready flow: open a **draft** pull request into `v2-build` when the build is claimed (builder rule 1), and mark it ready with `gh pr ready` when it finishes (builder rule 7);
     - then comment exactly `@codex review` on that pull request;
     - never merge; never touch `main`, the specs, the ladder, the guards, the workflows or protected values.
   - **Tools limited to what a build needs:** git, `gh pr create`, `gh pr ready`, `gh pr comment`, uv, pytest, ruff, and file edits (read, write, edit, search). No other shell commands and no web access.
   - The `build` input reaches every shell command through an environment variable, never pasted into a `run:` line, and the job refuses a value that is not a build id (`B` followed by digits and an optional capital letter) or that matches no spec file.
2. **`docs/v2/build/HANDBOOK.md`:** one short section: how to start a build from the Actions tab (where to click, what to type in `build`), what happens next (a pull request into `v2-build` and a `@codex review` comment; nothing merges without you), and how to stop it: open an issue labelled `chronos-halt` (any running job finishes its current run; no new run does anything while the issue is open), close the issue to allow runs again, and cancel a running job from the Actions tab.
3. As for every build: `status/B05D.json`, `reports/B05D.md`, one CHANGELOG section.

## Steps

1. **The checks first** (builder rule 2, adapted: this build has no test file in `touches`, so its checks are run by hand and pasted into the report). Write down the commands for checks 1–6 below; run them against `v2-build` as it is; they fail because the workflow does not exist.
2. **The workflow.** Deliver 1. Checks 1–5 pass.
3. **The handbook section.** Deliver 2.
4. **Finish** (builder rule 7): check 6 passes; report, CHANGELOG and status in the last code commit.

## Known answers and checks

Written before the code; these are the pass/fail rules.

1. **The YAML parses:** `python -c "import yaml,sys; yaml.safe_load(open(sys.argv[1]))" .github/workflows/v2-agent-build.yml` exits 0, and the parsed file has exactly the triggers, concurrency, timeout and permissions Deliver 1 states. The schedule is not an active trigger.
2. **actionlint is clean:** `actionlint .github/workflows/v2-agent-build.yml` reports nothing (or an equivalent workflow linter, named in the report with its version, if actionlint cannot be installed).
3. **The halt check exits early with a labelled issue open (dry run):** the step's shell script, run outside GitHub with a stub `gh` on `PATH` that reports one open `chronos-halt` issue, ends successfully and signals that the build step must not run. With a stub reporting none, it signals the build step may run. With a stub that fails, it exits non-zero. Paste all three runs.
4. **The input is refused when it is not a build id:** the same dry-run method, with `build` set to `B19; echo x` and to `B999`: the job refuses both before the build step.
5. **The prompt, the tool list and the identity say what Deliver 1 says,** quoted into the report: the `@codex review` comment is exact; the draft-then-ready flow and the never-list are present; `gh pr ready` is allowed and no tool outside the list is; the action has no `github_token` input; the checkout has `persist-credentials: false`.
6. **Guards pass locally** from `v2/`: `TZ=UTC uv run pytest -q`, `uv run ruff check .`, `uv run python tools/guards/run_all.py` against `v2-build`, as for every build.

**For the reviewer's break:** change the halt check to look at closed issues, or drop the failure exit; check 3 goes red.

## Not in this build

Turning the schedule on. Running a real build through the workflow (that is the founder's first use, after the merge). Any change to the guards, the loop, the rulesets, `v2-guards.yml`, the builder agent file or `CLAUDE.md`. Any merge step.

## Halt if

Builder rule 9, and in particular:
- the action's current documentation needs a permission or input that Deliver 1 does not list; halt with what it needs and why, rather than adding it;
- the documentation shows that, without `github_token`, the builder's pushes or its pull request would still be made with the workflow's own token (so `v2-guards` would not start); halt and say what would make them go out as the Claude GitHub App;
- the tool list cannot be expressed in the action's allowed-tools setting without allowing more than Deliver 1 lists;
- any path outside `touches` has to change.

## For the gate

The report states checks 1–5's output, pasted, and which identity the workflow pushes and comments as. The founder's first real run (default `B19`) is the live proof; its pull request and the `@codex review` comment are linked from the next gate report.
