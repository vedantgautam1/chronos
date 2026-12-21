```yaml
id: B05Q
title: "Codex builds on the VPS: a plain runner does every git step, Codex (ChatGPT sign-in, no API key) only writes code, and never sees a GitHub credential"
size: M
model: opus
who: founder          # run by hand: it adds AGENTS.md and v2/tools/loop files, and needs the founder on the VPS (16 Dec)
needs: [B05P]
ticks: 3
touches:
  - v2/tools/loop/codex_runner.py                    # new
  - v2/tools/loop/vps/chronos-codex.service          # new
  - v2/tools/loop/vps/chronos-codex.timer            # new
  - AGENTS.md                                        # new
  - docs/v2/build/HANDBOOK.md
  - v2/tests/tools/loop/test_codex_runner.py         # new
  - v2/tests/tools/loop/test_two_builders.py         # its "all claude for now" (amendment #151)
may_modify_tests:
  - v2/tests/tools/loop/test_two_builders.py         # amendment #151: its "all claude for now" ends here
adds_dependencies: []
```

# B05Q — Codex builds on the VPS

*Founder decision, 16 Dec 2026 (B05L approved):*
- *Codex builds on the existing VPS, signed in with the founder's ChatGPT plan, with no API key;*
- *a plain wrapper does all git work;*
- *Codex never sees a GitHub credential;*
- *where the founder must act on the VPS, he gets exact commands, and is never asked for a token.*

## Why

- **Codex's GitHub Action is API-key only:** `openai/codex-action` takes `openai-api-key` and bills the OpenAI Platform account, so it's ruled out by the no-paid-credits rule [Certain — learn.chatgpt.com/docs/github-action, 16 Dec].
- **ChatGPT sign-in on CI runners is discouraged for public repositories:** "Do not use this workflow for public or open-source repositories" [Certain — learn.chatgpt.com/docs/non-interactive-mode]. This repository is public.
- **The VPS is not a GitHub runner,** and already runs the loop's heartbeat (memory `chronos-vps-heartbeat`).
- **Running the Codex CLI locally (`codex exec`)** uses the plan's allowance (learn.chatgpt.com/docs/pricing).

- **Amendment, 21 Dec (found at the claim): Codex can't commit.** Codex's `workspace-write` sandbox keeps `.git` read-only: `git commit` inside it fails with `.git/index.lock: Operation not permitted` [Certain — run, codex-cli 0.174.0 on macOS, 21 Dec; the same protection on Linux is Likely]. It must stay read-only. A writable `.git` would let Codex plant hooks or config, and those then run as `chronos-runner`, which holds the push token. So Codex writes files only, and the runner makes the commits from a list Codex writes.

## Read first

- `docs/v2/build/specs/README.md`, in full.
- `v2/tools/loop/branch_ops.py`, `lock.py`, `next_action.py` (`builder=`, B05L), `chain.py` (`claude_review_state`, B05P).
- The `systemd` units of the VPS heartbeat (HANDBOOK, B05I era) as the pattern.

## Deliver

1. **`codex_runner.py`, run by `chronos-codex.timer`** every 20 minutes, one run at a time (`Type=oneshot`). The user is `chronos-runner`, and the working copy is a clone of v2-build, fetched fresh each run. The runner's code is read from that v2-build checkout.
   - **First checks,** each of which ends the run green, doing nothing:
     - **No API key:** if `OPENAI_API_KEY` is set anywhere in its environment, or `codex login status` (as `chronos-agent`) doesn't report a ChatGPT sign-in, it says so and stops;
     - **The emergency stop:** an open `chronos-halt` issue.
   - **The work, first match wins** (for `builder: codex` builds only):
     1. an open Codex-built pull request with `needs_review` and a failed required check → fix-checks;
     2. one whose Claude review of the head has P0/P1 findings → fix-review;
     3. one with `building` and a stale lock → resume;
     4. otherwise, `next_action.decide(..., builder="codex")`'s START_BUILD or RESUME_BUILD → build.

     A fix round with no ticks left writes the ticks halt (`branch_ops.halt_ticks`) instead.
   - **The round,** all done by the runner, not Codex:
     1. take the lock (session `codex-vps-<UTC stamp>`);
     2. **For a new build:** the branch, `status/<id>.json` `building` with ticks 1, the push, and a draft pull request. **Otherwise:** `branch_ops.sync`;
     3. `uv sync --frozen --all-groups`;
     4. write the prompt file;
     5. run Codex;
     6. **make the commits (amendment):** read `.codex-steps.json` at the worktree root, `{"steps": [{"subject": "B05X step 1: …", "paths": ["…"]}]}`, in order.
        - **Refused, nothing pushed, and the round ends red:** a missing or invalid file; a changed path in no step or in two; a listed path that didn't change; a change under `.git` or `.github`.
        - **Otherwise:** one commit per step, in order, with `Chronos-Role: builder`. The file itself is deleted and never committed.
        - **The tests-first evidence:** for a `build` round, after step 1's commit the runner runs step 1's test files in a clean checkout of that commit, and appends `Step-1 tests: <n> failed, <m> passed` to step 1's message before step 2 is committed. It's recorded, not enforced;
     7. run ruff and the full suite and record both results, then push under the lock with the push token;
     8. release the lock.
   - **How Codex runs:**
     - **The command:** `sudo -n -u chronos-agent -- codex exec --sandbox workspace-write --cd <worktree> -`, with the prompt on standard input and a 60-minute limit.
     - **Its environment:** reset (`sudo`'s `env_reset`), so it contains no token.
     - **Its network:** none, the sandbox's default for `workspace-write`.
     - **Its writes:** files in the worktree only. It never runs git; `.git` is read-only to it (amendment).
     - **The prompt:** the build's spec, the mode, the findings or failing checks (as data), and "Act under AGENTS.md".
2. **`AGENTS.md`,** which Codex reads by itself: the builder rules of `specs/README.md` in short, with pointers to the full text.
   - **Commits (amendment):** never run git. List the steps, tests first, in `.codex-steps.json`; the runner commits them.
   - **Paths:** stay inside `touches`; never edit frozen tests.
   - **Halting:** halt by writing the status file in the plain format of rule 9.
   - **Fix rounds:** they fix only what is listed.
3. **The units:** `v2/tools/loop/vps/chronos-codex.service` and `.timer`, in the heartbeat's style.
   - **The service:** `User=chronos-runner`, `EnvironmentFile=/etc/chronos-codex.env` (root, mode 600, `GH_TOKEN=` only), `ProtectSystem=strict` with the working directory writable.
   - **The timer:** `OnUnitActiveSec=20min`.
4. **HANDBOOK, "Codex on the VPS":** the exact commands, in order, for:
   - installing the Codex CLI;
   - creating the two users and the sudo rule (`chronos-runner` may run only `codex` as `chronos-agent`);
   - signing in as `chronos-agent` with `codex login --device-auth`;
   - creating `/etc/chronos-codex.env` with `GH_TOKEN=REPLACE_ME` and opening it in nano;
   - the fine-grained token's exact permissions (this repository only: Contents read/write, Pull requests read/write, Issues read, Metadata read);
   - enabling the timer, and a test run.

   The founder pastes the token himself. Nothing ever asks for it, prints it or reads the file back.

## Steps

1. The test file, committed red.
2. `codex_runner.py`'s decision and checks (green).
3. The round, against a fake `codex` (green).
4. AGENTS.md, the units, HANDBOOK.
5. Report, CHANGELOG and status. Then the full suite, ruff and guards; status `needs_review`. **Then the founder's VPS steps**, and one supervised trial run on a spec the founder names. The trial isn't part of this build's ticks.

## Known answers and checks

1. **The decision (`work_for`, pure),** in the stated order:
   - fix-checks before fix-review before resume before start;
   - a Claude-built pull request is never picked;
   - halted → nothing;
   - a fix round with no ticks left → the ticks halt.
2. **No API key:** `OPENAI_API_KEY` set → no round, and a message. `codex login status` saying an API key → no round.
3. **A round, against a fake `codex`** (a script that commits one file), a bare origin and a stub `gh`:
   - the claim, then the sync, then the push under the lock, then the lock released;
   - Codex's environment contains no `GH_TOKEN` (the fake records its environment);
   - a fake that writes two steps → two commits in order, each with the trailer, the steps file absent from them, and step 1's message carrying its test result;
   - a changed path in no step, or a missing steps file → nothing pushed, and a red round.
4. **"All Claude for now" ends here (amendment):** `test_two_builders.py::test_the_real_ladder_is_all_claude_for_now` keeps its name, so the earlier-tests job still collects it. Its body becomes: every build's builder is `claude` or `codex`, and every `codex` build is `who: loop` (the founder's builds stay Claude's). Nothing else in that file changes. Without this, the spec pull request that assigns the first Codex builds can't pass the tests.
5. **The units:** `systemd-analyze verify` runs cleanly on both (in the dry-run).
6. **Guards:** all seven pass. **Full suite and ruff:** green.

## Halt if

- `codex exec` can't run without network for a build's tests (its dependencies are installed before it runs, so it shouldn't need any).
- `codex login status` gives no way to tell a ChatGPT sign-in from an API key. (It says `Logged in using ChatGPT` [Certain — run, 21 Dec].)
- The VPS's Codex can write `.git` after all: then stop, because the runner's commits would not be the only ones.
