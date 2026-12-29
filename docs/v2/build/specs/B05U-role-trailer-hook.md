```yaml
id: B05U
title: "A commit-msg hook in v2-agent-build keeps the session's Chronos-Role line in the commit's final trailer block, so a halt commit with a co-author line passes the roles guard"
size: S
model: opus
who: founder          # run by hand: it changes .github/ and v2/tools/loop (21 Dec)
needs: [B05K]
ticks: 2
touches:
  - v2/tools/loop/branch_ops.py
  - .github/workflows/v2-agent-build.yml
  - v2/tests/tools/loop/test_role_trailer_hook.py    # new
may_modify_tests: []
adds_dependencies: []
```

# B05U — the role trailer stays in the trailer block

*Found on #146 (B20), 21 Dec 2026. Asked for by the founder on 21 Dec: "fix the bug at its source".*

## Why

- **What happened** [Certain — read, commit 791b041 on `claude/b20`]: the agent session's halt commit in fix-checks mode ended like this, with a blank line between the two lines:

  ```
  B20: halted in fix-checks (earlier-tests fails in the guard's git-less copy, not B20's code)

  Chronos-Role: builder

  Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
  ```

  Git reads only the **last** paragraph as the trailer block. `git interpret-trailers --parse` gives only `Co-Authored-By`, and the roles guard (`gitrepo.trailer`, git's own `%(trailers)`) found no role: `791b0418 carries no Chronos-Role trailer`. So B20's guards went red on a commit whose code was fine. The founder had the message rewritten by hand.
- **Where it comes from** [Likely — read]: the prompt tells the session to end each commit "with the trailer Chronos-Role: builder". The session's harness separately asks it to end commits with a co-author line. B20's step commits carry only the role, so they pass. The halt commit carried both, as two paragraphs.
- **Why fix it in the workflow, not the guard:** the guard reads trailers the way git does, and should keep doing so. A prompt line alone can't be tested, and a session can drift from it. A `commit-msg` hook sees every commit the session makes, before it exists.
- **What the hook must never do:** add a role. The role is the session's own statement (the roles guard's docstring: "a label a session puts on its own commit"). The hook only moves a role line that the session already wrote.

## Read first

- `docs/v2/build/specs/README.md`, in full.
- `v2/tools/guards/gitrepo.py`: `trailer`. `v2/tools/guards/checks.py`: `roles`.
- `v2/tools/loop/branch_ops.py`: `TRAILER` and the `main` subcommands.
- `.github/workflows/v2-agent-build.yml`: "Bring the branch up to date" (how it copies `branch_ops.py` out of the checkout and runs it isolated), and "Build".

## Deliver

1. **`branch_ops.fix_role_trailer(message: str) -> str`:**
   - It splits the message into paragraphs at blank lines. A *trailer paragraph* is one whose every line matches `^[A-Za-z][A-Za-z0-9-]*: \S`. The first paragraph (the subject) is never one.
   - It finds the run of trailer paragraphs at the end of the message. If a `Chronos-Role:` line is in that run but not in its last paragraph, it joins the whole run into one paragraph, lines in their order, and returns the message with a single trailing newline.
   - In every other case it returns the message unchanged: role already in the last paragraph, no role line at all, a role line in the body above non-trailer text, or a subject-only message.
   - Lines starting with `#` are git's comments. They are left where they are, after the trailers, and are not counted as a paragraph.
2. **`branch_ops.py commit-msg <file>`:** a subcommand that rewrites the file in place through `fix_role_trailer`. It always exits 0: it never blocks a commit, and the guard still catches a missing role.
3. **The workflow:** a new plain step, "Install the role-trailer hook", right before "Build", with the same condition as Build. It:
   - copies `branch_ops.py` and `lock.py` from the checkout into a fresh `mktemp -d` under `$RUNNER_TEMP`, the way "Bring the branch up to date" does;
   - writes an executable `commit-msg` there that runs `python3 -I <that dir>/branch_ops.py commit-msg "$1"`;
   - runs `git config core.hooksPath <that dir>` in the checkout (local config only).
   The prompt's commit rule also gains one sentence: "Put Chronos-Role: builder in the last paragraph, with any other trailers and no blank line between them."

## Steps

1. Red: `test_role_trailer_hook.py`, the known answers below. Commit.
2. `fix_role_trailer` and the `commit-msg` subcommand. Commit.
3. The workflow step and the prompt sentence. Commit.
4. Report, CHANGELOG, status. Commit.

## Known answers and checks

1. **791b041's exact message:** the bytes above, ending in `\n\n` as git stored them, become
   `B20: halted in fix-checks (earlier-tests fails in the guard's git-less copy, not B20's code)\n\nChronos-Role: builder\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\n`.
   On that output, `git interpret-trailers --parse` gives both lines. Red first: `fix_role_trailer` doesn't exist.
2. **Through real git:** in a temporary repository whose `core.hooksPath` points at a hook written the way the workflow step writes it, `git commit -F <791b041's message>` makes a commit whose `%(trailers:key=Chronos-Role,valueonly)` is `builder`. Without the hook, the same commit's is empty. That second half is the red that proves the test sees the bug.
3. **The roles guard agrees:** run on a branch whose only commit is case 2's, `checks.roles` reports nothing. Without the hook it reports `carries no Chronos-Role trailer`.
4. **Left alone, byte for byte:** a role already in the last paragraph (with or without a co-author line), no role line, `Chronos-Role: reviewer` in the last paragraph, a role line inside body text that is followed by a prose paragraph, and a one-line subject.
5. **Never adds a role:** a message whose only trailer is `Co-Authored-By` comes back unchanged.
6. **Comments:** a message with git's `#` comment lines after the trailers is fixed, and the comment lines stay at the end.
7. **The workflow:** a test reads `v2-agent-build.yml`. The hook step comes before "Build", has Build's condition, copies `branch_ops.py` into `$RUNNER_TEMP`, sets `core.hooksPath`, and runs `branch_ops.py commit-msg`. The prompt contains the new sentence.
8. **`commit-msg` exits 0** on a file it changes, on a file it leaves alone and on an empty file.
9. **Guards:** all seven pass. **Full suite and ruff:** green. **actionlint:** clean.

## Not in this build

- Changing the roles guard or `gitrepo.trailer`. The guard keeps reading trailers as git does.
- The Codex runner. It writes its own commit messages (`commit_steps`), with the trailer last.
- Rewriting old commits. 791b041 was fixed by hand (21 Dec), and the other branches' commits pass.

## Halt if

- The claude-code-action session's commits don't run local `commit-msg` hooks, for example because it commits with `--no-verify` or overrides `core.hooksPath`. Then the fix has to be a different one, and the founder chooses.
- Making the hook work would need a change in `v2/tools/guards`.

## For the gate

- What this changes: the text of the agent's commit messages, only by joining trailer paragraphs that are already at the end. It never adds, removes or rewords a line.
- What still catches a missing role: the roles guard, unchanged.
