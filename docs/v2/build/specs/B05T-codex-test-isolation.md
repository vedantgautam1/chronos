```yaml
id: B05T
title: "The Codex runner runs Codex's code only as a third user with no token, no ChatGPT sign-in and no access to the repository: tests, ruff and dependency installs, in a throwaway copy"
size: M
model: opus
who: founder          # run by hand: it changes v2/tools/loop and the VPS setup (21 Dec)
needs: [B05Q]
ticks: 3
touches:
  - v2/tools/loop/codex_runner.py
  - v2/tools/loop/vps/chronos-test.sh                 # new; installed root-owned as /usr/local/bin/chronos-test
  - v2/tools/loop/vps/chronos-codex.service
  - docs/v2/build/HANDBOOK.md                         # §2A: the third user, its sudo rule, the script
  - v2/tests/tools/loop/test_codex_test_isolation.py  # new
  - v2/tests/tools/loop/test_codex_runner.py          # its fake sh sees the new command shapes
  - v2/tests/tools/loop/test_codex_runner_fixes.py    # B05R's relative-repo case; same (amendment, 21 Dec)
may_modify_tests:
  - v2/tests/tools/loop/test_codex_runner.py
  - v2/tests/tools/loop/test_codex_runner_fixes.py
adds_dependencies: []
```

# B05T — Codex's code never runs where the push token is

*Found by Codex's review of #152 (B05Q), P1 on `codex_runner.py:187`. Approved by the founder as described, 21 Dec 2026.*

## Why

- **What happens now** [Certain — read, `codex_runner.py` on v2-build after #152]:
  - `run_round` runs `uv run ruff check .` and `uv run pytest` in the repository, and `_step_one_result` runs step 1's tests in a worktree. All of these run through `_sh` as `chronos-runner`, with `os.environ`, which holds `GH_TOKEN` from `/etc/chronos-codex.env`.
  - Those commands execute code Codex wrote: tests, `conftest.py`, the package. Ruff only reads code, but `pytest` imports it.
  - On a resume or fix round, `uv sync --frozen --all-groups` runs on the build branch, before Codex. That branch's `uv.lock` and `pyproject.toml` may be Codex's from an earlier round. A source dependency's build script runs during the install, as `chronos-runner`.
- **Why scrubbing the environment is not enough** [Certain — Linux]: a process can read `/proc/<pid>/environ` of any process running under the same uid. Code running as `chronos-runner` reads the runner's token there, even if its own environment was cleaned. It can also write the repository's `.git`. Isolation has to be a different user.
- **The cost if left:** Codex's sandbox keeps Codex itself from the token, but the runner hands Codex's output the token one step later. B05Q's promise ("Codex never sees a GitHub credential") does not hold for Codex's code. The Codex timer (HANDBOOK §2A step 7) stays off until this merges.

## Read first

- `docs/v2/build/specs/README.md`, in full.
- `v2/tools/loop/codex_runner.py`: the module docstring, `_git`, `_sh`, `_step_one_result`, `run_round`.
- `v2/tools/loop/vps/chronos-codex.service`.
- `docs/v2/build/HANDBOOK.md` §2A.
- `v2/tests/tools/loop/test_codex_runner.py`: the `world` fixture and its fake `sh`.

## Deliver

1. **A third user, `chronos-tester`** (HANDBOOK §2A, added to step 2):
   - a system user with home `/var/lib/chronos-tester` (mode 700) and a login shell of `/usr/sbin/nologin`;
   - not in `chronos-codex`, so it can neither read nor write `/var/lib/chronos-codex`;
   - no token and no ChatGPT sign-in; nothing in its home but its uv cache and its throwaway copies.
2. **`v2/tools/loop/vps/chronos-test.sh`**, installed as `/usr/local/bin/chronos-test`, owned by root, mode 755. It is installed from v2-build by the founder, so a Codex branch can't change the installed copy. It:
   - reads a tar archive on standard input and unpacks it into a fresh `mktemp -d` under its own home;
   - in `v2/` of that copy, runs `uv sync --frozen --all-groups`, then one of three things, chosen by its first argument: `ruff` (`uv run ruff check .`), `suite` (`uv run pytest -q -p no:cacheprovider`) or `tests <path>…` (`uv run pytest -q -p no:cacheprovider <path>…`);
   - accepts only `ruff`, `suite` or `tests` followed by paths under `tests/` that contain no `..`. Anything else → it prints why and exits 2;
   - prints the command's output and exits with its code. It always deletes the copy, through `trap … EXIT`;
   - runs with `TZ=UTC`, and with `HOME` and `UV_CACHE_DIR` set inside its own home. It never reads any environment it was given.
3. **The sudo rule** (HANDBOOK §2A step 3, one more line in the same file): `chronos-runner ALL=(chronos-tester) NOPASSWD: /usr/local/bin/chronos-test`. The existing `Defaults:chronos-runner env_reset` covers it. `visudo -cf` still passes.
4. **The runner** (`codex_runner.py`):
   - **`run_tester(repo, rev, argv, sh)`** pipes `git archive <rev>` into `sudo -n -u chronos-tester -- /usr/local/bin/chronos-test <argv…>` and returns `(code, output)`. The archive holds only tracked files at `rev`: no `.git`, no `.venv`, nothing untracked.
   - **Step 1's tests** use `run_tester(repo, <step 1's commit>, ["tests", …])`. The temporary worktree and the interpreter path go.
   - **Ruff and the suite** use `run_tester(repo, "HEAD", ["ruff"])` and `["suite"]`.
   - **No `uv sync` on a build branch.** The `uv sync` before Codex goes. The service's `ExecStartPre` already syncs the runner's own `.venv` from v2-build, and a Codex branch's dependencies are installed only in the tester's copy.
   - **Git hooks off:** `_git` passes `-c core.hooksPath=/dev/null` on every call, `commit_steps` included.
   - **Nothing of Codex's runs as `chronos-runner`:** after B05T, the runner's `_sh` is used only for `sudo` (Codex and the tester) and for `git archive`.
5. **The service** (`chronos-codex.service`): `ReadWritePaths` adds `/var/lib/chronos-tester`, because the tester inherits the unit's `ProtectSystem=strict`.
6. **The docstring and HANDBOOK §2A's opening paragraph** say it plainly: Codex's code runs only as `chronos-tester`, which holds nothing worth stealing.

## Steps

1. Red: `test_codex_test_isolation.py`, the known answers below. Commit.
2. `chronos-test.sh` and its tests: argument checks, the copy deleted on success and on failure. Commit.
3. The runner: `run_tester`, step 1, ruff and the suite, no branch `uv sync`, hooks off. `test_codex_runner.py`'s fake `sh` learns the new command shapes; its cases keep their meaning. Commit.
4. The service and HANDBOOK §2A. Commit.
5. Report, CHANGELOG, status. Commit.

## Known answers and checks

1. **Who runs what** (a recording fake `sh`, one build round and one fix round):
   - every command that runs code from the branch is `sudo -n -u chronos-tester -- /usr/local/bin/chronos-test …`;
   - no recorded command is `uv sync`, `uv run`, `pytest`, `ruff` or a `.venv/bin/python` outside that wrapper;
   - step 1's message still carries `Step-1 tests: n failed, m passed`, from the tester's output.
2. **The archive:** the bytes on the tester's standard input are `git archive` of the named commit. Unpacked, they have no `.git`, no `.venv` and no `.codex-steps.json`. An untracked file planted in the repository is not in them.
3. **The environment:** with `GH_TOKEN=secret` in the runner's environment, no recorded command's `env` contains `GH_TOKEN`, and the tester command's argv doesn't either.
4. **Hooks:** a repository whose `.git/hooks/pre-commit` exits 1 (or writes a file) → `commit_steps` still commits, and the hook never ran.
5. **`chronos-test.sh`** (run with bash under a temporary `HOME`, a fake `uv` first on `PATH`):
   - `ruff`, `suite` and `tests tests/test_x.py` each run the right `uv` command in the copy's `v2/`, with `TZ=UTC`;
   - `tests ../x`, `tests /etc/passwd`, `tests` with no path and `bogus` → exit 2, no `uv` call;
   - the copy is gone afterwards, both when `uv` exits 0 and when it exits 1;
   - `GH_TOKEN` set in the caller's environment is not visible to `uv`.
6. **B05Q's and B05R's tests** stay green. `test_codex_runner.py` and `test_codex_runner_fixes.py` change only where their fake `sh` matches command shapes. B05R's relative-repo case keeps its meaning: from inside the clone, `run_round(Path("."), …)` completes a build round, step 1's message carries its result, and the tester gets an archive of step 1's commit. Its check that the interpreter path is absolute becomes a check that no interpreter path is passed at all (amendment, 21 Dec: B05T removes that path, and the case's fake `sh` takes no standard input).
7. **The shipped files:** `systemd-analyze verify` can't run in CI. A test reads the service file and checks that `ReadWritePaths` names `/var/lib/chronos-tester`. HANDBOOK §2A contains the `useradd` for `chronos-tester`, the second sudo line and the `install -o root -g root -m 755` of the script.
8. **Guards:** all seven pass. **Full suite and ruff:** green.

## Not in this build

- Limiting the tester's network. It holds nothing to send, and `uv sync` needs the network.
- Codex's own sandbox. It is unchanged; `codex exec --sandbox workspace-write` already keeps `.git` read-only.
- The GitHub Actions side. The Claude review and the checks run Codex's code on GitHub's runners, with no push token in their environment.

## Halt if

- `git archive` of a Codex step cannot reproduce what the step's tests need. For example, a test needs a file the step left untracked.
- Running as another user cannot work under the unit's sandboxing (`ProtectSystem=strict`, `PrivateTmp`) without loosening something beyond `ReadWritePaths`.
- B05R (#154) is not merged when this build starts. Both change `codex_runner.py`, and B05T builds on B05R's resolved repository path.

## For the gate

- What this narrows: after B05T, the only process holding the push token is the runner itself. The runner executes nothing from a Codex branch; it only reads Codex's files as data (the step list and `git diff`) and runs `git`, with hooks off.
- What still trusts Codex's output: the review (Claude, B05P) and the checks, as for any pull request.
