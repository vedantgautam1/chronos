```yaml
id: B05K
title: "v2-agent-build runs the model the spec names; a plain step brings the build branch up to date with v2-build before every round"
size: M
model: opus
who: founder          # run by hand: it changes .github/ and v2/tools/loop (16 Dec)
needs: [B05J]
ticks: 3
touches:
  - .github/workflows/v2-agent-build.yml
  - .claude/agents/chronos-builder-haiku.md          # new
  - v2/tools/loop/ladder.py
  - v2/tools/loop/branch_ops.py                      # new
  - v2/tests/tools/loop/test_branch_ops.py           # new
  - v2/tests/tools/loop/test_agent_build_model.py    # new
may_modify_tests: []
adds_dependencies: []
```

# B05K — the spec's model, and build branches kept current

*Founder priority, 16 Dec 2026: "the loop must work the way I expect". Items 1 and 4 of the founder's B05K request. Items 2 and 3 (the plain halt notice, answering by reply) are B05M: the four together came to about 500 lines of code, over M's 400.*

*Amended 16 Dec (founder's plan, step 1): `model:` accepts `haiku`, `sonnet` or `opus`. Which to choose is the tier rule in BLUEPRINT 2.8, amended in the same pull request.*

## Why

1. **Every round runs on Opus, whatever the spec says.** v2-agent-build passes `--model opus` and names `chronos-builder-opus.md` for every build and fix round. A spec's `model:` field (BLUEPRINT 2.8) is read by nothing [Certain — read `v2-agent-build.yml` at `715d94a`]. All 67 model fields on the ladder say `opus` today, so nothing has run on the wrong model yet; the first `sonnet` spec would.
2. **A build branch that falls behind fails its own guards.** B08's branch was cut before B05J merged. Its `frozen_files` guard reads B05J's new test file as "deleted", because the branch never took it in, and merging v2-build into it conflicts only in `docs/v2/CHANGELOG.md` [Certain — run, `claude/b08` at `ad33950`, 16 Dec]. The builder is not told to merge v2-build, and a red guard check costs a fix-checks tick.

## Read first

- `docs/v2/build/specs/README.md`, in full.
- `.github/workflows/v2-agent-build.yml`, in full.
- `v2/tools/loop/lock.py` (`Lock`, `GitPushRefs`, the release marker).
- The front matter of two specs: this one and `B08-stats-oracles.md`.

## Deliver

1. **The model comes from the spec.**
   - **Where it's read:** the gate step reads `model:` from the spec's front matter, the YAML block at the top of the spec file, from v2-build. A trailing `# comment` and surrounding quotes are ignored.
   - **Allowed values:** exactly `haiku`, `sonnet` or `opus`. Anything else, or no `model:` line, gives `opus` and a `::notice::` naming the spec and the value it found.
   - **The ladder accepts the same three:** `ladder.MODELS` becomes `("opus", "sonnet", "haiku")`.
   - **A Haiku agent file:** `.claude/agents/chronos-builder-haiku.md` is added, with the same body as the Opus and Sonnet builder files and `model: haiku`. Its description names Haiku.
   - **What it controls:** one gate output, `model`, feeds both the action's `--model` and the agent file named in the prompt (`.claude/agents/chronos-builder-<model>.md`). This applies in every mode.
   - **Nothing else chooses:** after this build, the only `--model` in `.github/` is that one, and it takes the gate's output.
2. **A plain step brings the branch up to date, before every round.** "Bring the branch up to date" runs after the gate and the find-the-work steps, and before the Build step. It runs whenever the Build step would, in every mode. It runs `branch_ops.py sync`, copied from the v2-build checkout before anything changes the working tree, and run isolated (`python3 -I`). It is not Claude, and it never changes `ticks`.
   - **No `claude/<id>` on origin** (a new build): nothing to do; `state=new`.
   - **The branch already contains v2-build's head:** nothing to do; `state=current`. The branch is checked out locally for the builder.
   - **Behind, merging with no conflict:** one merge commit of `origin/v2-build` into the local `claude/<id>`, with two parents, the message `Merge v2-build (<sha7>) into claude/<id> before the <mode> round` and the trailer `Chronos-Role: builder`; `state=merged`.
   - **Behind, with conflicts only in `docs/v2/CHANGELOG.md`:** each conflict block is resolved by keeping both sides, v2-build's lines first and the branch's after, with no markers left. Then the same merge commit; `state=merged`.
   - **Any other conflict:** the merge is aborted.
     - **The halt:** `status/<id>.json` on the branch gets `state: halted`, with a reason in plain words (no file path) and one option:
       - the reason: "This build's branch can't take in the latest v2-build: both changed the same lines in N file(s) besides the changelog. How should it go on?";
       - the option: "I resolve the conflict on the branch myself; the next round brings it up to date again and the build carries on."
     - **The commit:** it carries the builder trailer, and is pushed under the lock with the workflow's own token. The step takes the lock under the session `agent-build-<run_id>-<attempt>-sync` (acquire, or take over a stale lock), checks it before the push, and releases it after.
     - **What follows:** `state=halted`. The Build and Review request steps don't run, and the run ends green. v2-loop notifies the founder of the halt as for any halt.
   - **The lock is held by another live session:** nothing is changed or pushed, and the run fails ("the lock is held: nothing runs").
3. **The merge commit is made locally and goes out with the builder's first push**, under the builder's own lock. It is not pushed by this step. Pushes made with the workflow's token start no workflow, so pushing the merge commit here would leave a head that no check ever runs on. If the builder then stopped without pushing, the chain would wait on that head's checks forever.
   - **The prompt says so:** the branch is already checked out at the merge commit, and the builder carries on from it and never resets it to origin.
   - **Only the conflict halt is pushed by this step:** a halted status needs no checks.

## Steps

1. The two test files, committed red.
2. `branch_ops.py` (green).
3. The workflow: the gate's model, the sync step, the prompt. Then the dry-runs.
4. Report, CHANGELOG and status. Then the full suite, ruff, actionlint and guards; status `needs_review`.

## Known answers and checks

1. **`test_agent_build_model.py`** runs the gate step's script, taken from the workflow file, against stub specs and a stub `gh`:
   - `model: sonnet` → `model=sonnet`;
   - `model: opus  # a comment` → `opus`;
   - `model: "sonnet"` → `sonnet`;
   - no `model:` line → `opus`, plus a `::notice::`;
   - `model: fable` → `opus`, plus a `::notice::`;
   - `model: haiku` → `haiku`;
   - `model: Sonnet` → `opus`, plus a `::notice::` (exact values only).
   - Also: `ladder.load` accepts `model: haiku` and still refuses `model: fable`; the Haiku agent file's body equals the Opus file's, its `model` is `haiku`, and its description says Haiku.
   - Also: the workflow has exactly one `--model`, fed by `steps.gate.outputs.model`, and the prompt names `chronos-builder-${{ steps.gate.outputs.model }}.md`.
2. **`test_branch_ops.py`,** against a real temporary git repository with a bare origin:
   - no branch → `new`, no commit;
   - up to date → `current`, no commit;
   - behind, clean → `merged`: two parents, the trailer, the message, nothing pushed (origin's branch unchanged);
   - CHANGELOG-only conflict → `merged`: v2-build's block first, then the branch's, no `<<<<<<<`/`=======`/`>>>>>>>` left;
   - a conflict in another file (with or without the CHANGELOG) → `halted`:
     - no merge commit;
     - origin's branch has one new commit, with the trailer, setting `halted`, the plain reason with the right N, the one option, and `ticks` unchanged;
     - the lock is released afterwards;
   - lock held by a live session → nothing pushed, a non-zero exit;
   - `ticks` unchanged in every case.
3. **Dry-runs, with a stub `gh` and a local bare origin**, through the workflow's own step scripts: a resume that merges, a CHANGELOG-only conflict, a non-CHANGELOG conflict that halts (the Build step's condition is false afterwards), and a new build.
4. **actionlint:** no new finding in `v2-agent-build.yml`.
5. **Guards:** all seven pass.
6. **Full suite and ruff:** green.

## Halt if

- The action ignores `--model sonnet`, or can't run the Sonnet agent file on GitHub.
- The builder can't be made to keep the local merge commit (it resets to origin) without a change outside `touches`.
