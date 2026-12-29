```yaml
id: B05X
title: "chronos-test runs the archive as a one-commit git repository of its own, and the VPS setup gives other users no access to the runner's folder, checked as the tester"
size: S
model: opus
who: founder          # run by hand: it changes v2/tools/loop/vps and the VPS setup (21 Dec)
needs: [B05T]
ticks: 2
touches:
  - v2/tools/loop/vps/chronos-test.sh
  - v2/tools/loop/vps/chronos-codex.service           # UMask 0002 -> 0007
  - docs/v2/build/HANDBOOK.md                         # §2A steps 2, 3 and the access check
  - v2/tests/tools/loop/test_codex_tester_repo.py     # new
may_modify_tests: []
adds_dependencies: []
```

# B05X — the tester's git repository, and nobody else in the runner's folder

*Codex's review of #165 (B05T), two findings left open when it merged, 21 Dec 2026. Asked for by the founder on 21 Dec, before VPS step 2.*

## Why

- **P1, every Codex suite run red** [Certain — read]:
  - `chronos-test` unpacks a `git archive`, so its copy has no `.git`.
  - B10's `tests/mnemosyne/test_ontology_ids.py::test_code_coordinate_of_this_repository` runs `git status` and `git rev-parse HEAD` in its own checkout. With no repository there, git exits 128.
  - This is the same break B05S fixed for earlier-tests (#145), by making that job's tree a one-commit repository.
- **P2, the tester can read the runner's checkout** [Certain — read, HANDBOOK §2A step 2]:
  - `chmod 2775 /var/lib/chronos-codex` lets every user enter the folder.
  - The clone's files are world-readable under the default umask; `chmod -R g+rwX` adds the group's rights but removes no one else's.
  - The service's `UMask=0002` makes new files world-readable too.
  - So `chronos-tester`, which B05T meant to have no access to the repository, can read the checkout and its `.git`.
- **The push token and `.git/config`** [Certain — read]:
  - The runner's clone uses `credential.helper '!gh auth git-credential'`. `gh` answers from `GH_TOKEN` in the service's environment at push time, and nothing stores it.
  - None of `codex_runner.py`, `branch_ops.py` or `lock.py` adds a remote, changes a URL or writes a credential.
  - Only the GitHub workflows put a token in a URL (`loop-push`), on GitHub's runners, never on the VPS.
  - This build pins that with a test and adds a HANDBOOK check that reads it back on the VPS.

## Read first

- `docs/v2/build/specs/README.md`, in full.
- `v2/tools/loop/vps/chronos-test.sh` and `v2/tools/loop/vps/chronos-codex.service`.
- `v2/tools/guards/earlier_tests.py`: `_commit_tree` (B05S).
- `docs/v2/build/HANDBOOK.md` §2A.
- `v2/tests/tools/loop/test_codex_test_isolation.py`: the `tester` fixture.

## Deliver

1. **`chronos-test.sh` makes its copy a repository of its own**, right after unpacking and before `uv sync`:
   - it saves standard input to `archive.tar` in the work folder, reads the archive's commit with `git get-tar-commit-id` (empty if there is none), and unpacks;
   - in the copy it runs `git init -q`, `git add -A` and `git commit -q --no-verify`, with `-c user.name=chronos-tester -c user.email=chronos-tester@example.invalid -c commit.gpgsign=false -c core.hooksPath=/dev/null`, under the same `env -i`. The message is `chronos-test: archive of <commit>`, or `… of an unknown commit`;
   - `archive.tar` sits beside the copy, not inside it, so it isn't committed;
   - the repository is the tester's own, made from the archive's files. It has no remote and no link to the runner's repository, and the runner's `.git` never reaches it.
2. **HANDBOOK §2A step 2: no access for other users:**
   - `chmod 2770 /var/lib/chronos-codex`, not `2775`;
   - after the clone, `chmod -R o-rwx /var/lib/chronos-codex/repo`;
   - the group (`chronos-codex`: the runner and Codex) keeps what it had.
3. **The service:** `UMask=0007`, so files the runner and Codex make later aren't world-readable either.
4. **HANDBOOK §2A, a new check at the end of step 3**, which the founder runs. Each line must fail, with "Permission denied":
   ```
   sudo -u chronos-tester ls /var/lib/chronos-codex
   sudo -u chronos-tester cat /var/lib/chronos-codex/repo/.git/config
   sudo -u chronos-tester ls /home/chronos-agent/.codex
   ```
   And this must print nothing, so that no token is stored in the runner's git config:
   ```
   sudo grep -nE 'github_pat_|ghp_|x-access-token' /var/lib/chronos-codex/repo/.git/config
   ```

## Steps

1. Red: `test_codex_tester_repo.py`, the known answers below. Commit.
2. `chronos-test.sh`. Commit.
3. The service and HANDBOOK §2A. Commit.
4. Report, CHANGELOG, status. Commit.

## Known answers and checks

1. **The tester's repository** (the script with B05T's two fixed lines pointed at a temporary home and a fake `uv` that runs `git` and logs what it sees):
   - inside `uv`'s working folder, `git rev-parse HEAD` succeeds, and `git status --porcelain` is empty before `uv sync` makes anything;
   - the commit message names the archive's commit: `git archive` of a real commit → that commit's id;
   - a tar with no commit id → `an unknown commit`;
   - `archive.tar` is not in the repository;
   - the repository has no remote.

   Red first: today `git rev-parse` fails there.
2. **B10's test, for real:** an archive of a small repository holding a copy of the B10 test's git calls (`git status --porcelain --untracked-files=all -- v2/src` empty, `git rev-parse HEAD` succeeds) → green through the script with a fake `uv` that runs them.
3. **No hook runs:** a planted `.git/hooks`-style file can't exist in an archive, and the commit passes `--no-verify` and `core.hooksPath=/dev/null`. A test reads the script for both.
4. **The service:** `UMask=0007`.
5. **The HANDBOOK:**
   - step 2 has `chmod 2770 /var/lib/chronos-codex` and `chmod -R o-rwx /var/lib/chronos-codex/repo`, and no `2775`;
   - the check has the three `sudo -u chronos-tester` lines and the `grep` line, with what each must show.
6. **No token in git config, from the code:** a test reads `codex_runner.py`, `branch_ops.py` and `lock.py`. None of them contains `remote add`, `set-url`, `x-access-token`, `credential.helper` or `GH_TOKEN` inside a git argument.
7. **B05T's tests** stay green, unchanged.
8. **Guards:** all seven pass. **Full suite and ruff:** green. **shellcheck:** clean.

## Not in this build

- Codex's own home (`/home/chronos-agent`). The check reads it, and the distribution's default home mode (0700 or 0750) already keeps other users out. If the check shows otherwise, the founder runs `chmod 700 /home/chronos-agent` and says so.
- Giving the tester the real commit's history. One commit with the archive's id in its message is what B10's test and the earlier-tests job need.

## Halt if

- B10's test needs more than one commit, or the real commit id as `HEAD`.
- Removing other-user access breaks something in steps 4 to 6 that the group's access doesn't cover.

## For the gate

- What this narrows: after B05X, `chronos-tester` can read nothing of the runner's or Codex's, which the founder proves on the VPS with commands that must fail.
- What it adds: a git repository in the tester's throwaway copy, made from the archive's own files.
