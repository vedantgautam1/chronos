```yaml
id: B05Y
title: "Codex's sandbox works on the VPS: the runner pins exec's approval policy and network, checks the sandbox starts before it claims anything, and the HANDBOOK installs bubblewrap with Ubuntu's profile for it"
size: S
model: opus
who: founder          # run by hand: it changes v2/tools/loop and the VPS setup (22 Dec)
needs: [B05X]
ticks: 2
touches:
  - v2/tools/loop/codex_runner.py
  - docs/v2/build/HANDBOOK.md                          # §2A steps 1, 2, 3, 4, 6 and a new dry-run step
  - v2/tests/tools/loop/test_codex_runner.py           # one test pins the Codex command (below)
  - v2/tests/tools/loop/test_codex_sandbox.py          # new
may_modify_tests:
  - v2/tests/tools/loop/test_codex_runner.py           # test_codex_is_run_through_sudo_as_the_agent_in_the_sandbox
adds_dependencies: []
```

# B05Y — Codex's sandbox on the VPS

*The first real Codex round, B22 on 22 Dec 2026 at 04:56 UTC, failed safely: nothing of Codex's was pushed, and the founder turned the timer off. Asked for by the founder on 22 Dec.*

## Why

- **The sandbox didn't start** [Certain — run on the VPS, 22 Dec]:
  - On Linux, Codex runs each command it chooses inside bubblewrap (`bwrap`). With the network off, bwrap gives the command its own network namespace and sets up loopback there.
  - Ubuntu 24.04 restricts unprivileged user namespaces by default (`kernel.apparmor_restrict_unprivileged_userns = 1`). The VPS had no system `bwrap` and no AppArmor profile, so Codex used its bundled copy, and every command failed with `bwrap: loopback: Failed RTM_NEWADDR: Operation not permitted`.
  - The unit's sandboxing played no part: `codex sandbox` failed the same way as a plain `chronos-agent` and under `systemd-run` with the unit's settings.
  - **Fixed on the VPS by hand, 22 Dec:**
    - `apt-get install bubblewrap apparmor-profiles apparmor-utils`;
    - Ubuntu's `bwrap-userns-restrict` profile copied from `/usr/share/apparmor/extra-profiles` into `/etc/apparmor.d` and loaded;
    - `codex sandbox -- sh -c 'echo inside-ok'` then passed, plain and under the unit's settings;
    - `getent hosts github.com` inside the sandbox failed, so there is still no network.
  - The profile gives only `/usr/bin/bwrap` user namespaces and the privileges it needs to build the sandbox. Everything it starts runs under `unpriv_bwrap`, which denies every capability. The machine-wide restriction stays on.
- **Exec mode can't answer approvals** [Certain — the journal, 22 Dec]:
  - With its commands failing, Codex asked for approval to run them outside the sandbox and to apply a patch. `codex exec` can't answer: `file change approval is not supported in exec mode`, then `patch: declined`.
  - The fix is `approval_policy = "never"`. A command that fails in the sandbox just fails, and nothing ever runs outside it.
  - The founder set it in `/home/chronos-agent/.codex/config.toml` on 22 Dec, along with `sandbox_mode = "workspace-write"` and `[sandbox_workspace_write] network_access = false`.
  - The runner's command must pin it too, so a missing or changed config file can't bring the prompts back.
- **The round used one of B22's ticks** [Certain — read]. The claim, the tick and the lock all come before Codex starts, so a sandbox that can't start costs a tick and a draft pull request for nothing. The founder set B22 back to ticks 0 by hand (736de01). A check that the sandbox starts, made before anything is claimed, stops that happening again.
- **What must not change.** Codex keeps `--sandbox workspace-write`: it writes only in the worktree and `/tmp`, with `.git`, `.codex` and `.agents` read-only and no network.
  - `danger-full-access` and `--dangerously-bypass-approvals-and-sandbox` stay out. `chronos-agent` is in `chronos-codex`, so an unsandboxed Codex could write `.git/hooks`. The service's own pre-start `git checkout` doesn't turn hooks off, so a planted hook would run as `chronos-runner`, which holds the token.
  - `--approve-for-me` stays out too: it hands approvals to an automatic reviewer instead of refusing them.

## Read first

- `docs/v2/build/specs/README.md`, in full.
- `v2/tools/loop/codex_runner.py`: `refusal`, `codex_argv`, `main`.
- `v2/tests/tools/loop/test_codex_runner.py`: the refusal tests and `test_codex_is_run_through_sudo_as_the_agent_in_the_sandbox`.
- `docs/v2/build/HANDBOOK.md` §2A.
- `docs/v2/build/specs/B05Q-codex-runner-vps.md`: amendment #151 (why `.git` stays read-only).

## Deliver

1. **`codex_argv` pins the approval policy and the network.** The command becomes:
   `sudo -n -u chronos-agent -- codex exec --sandbox workspace-write -c approval_policy="never" -c sandbox_workspace_write.network_access=false --cd <worktree> -`
   - Each `-c` value is one argument, with no shell quoting: `approval_policy="never"` and `sandbox_workspace_write.network_access=false`.
   - **The flag form must be the one the step 2 dry run used successfully on codex-cli 0.179.0** (§ "The dry run" below). If `codex exec --help` there shows a dedicated flag (for example `--ask-for-approval never`) and `-c` is refused, use the flag the dry run proved. The builder records which one in the report.
   - Nothing in the command may add `danger-full-access`, `--dangerously-bypass-approvals-and-sandbox`, `--approve-for-me`, `network_access=true` or `--add-dir`. A test checks this.
2. **The sandbox check, before anything is claimed.**
   - A new `sandbox_status()` runs `sudo -n -u chronos-agent -- codex sandbox -- true` with the runner's clean environment (`SUDO_ENV`), in the repo, with a 60-second limit. It returns the exit code and output.
   - `refusal` gains a keyword `sandbox: tuple[int, str] | None = None`. When it's given and its code isn't 0, the run does nothing: `Codex's sandbox doesn't start (<first line of its output>): no round.`
   - It comes after the API-key and sign-in checks and before the emergency stop, so the existing order and wording are unchanged.
   - `main` calls `sandbox_status()` right after `codex login status` and passes it to `refusal`, before `next_action`, the claim, the tick or the lock.
   - The run ends green (exit 0), as the other refusals do. The journal says why.
   - The existing calls `refusal(env, login, halt_open=...)` keep working unchanged.
3. **The module docstring** says the sandbox needs the system `bwrap` with Ubuntu's `bwrap-userns-restrict` profile, and that exec runs with approvals off, so a command that fails in the sandbox stays failed.
4. **HANDBOOK §2A**, these changes, each one already run or found on the VPS:
   - **Step 1:** add `bubblewrap apparmor-profiles apparmor-utils` to the `apt-get install` line, then:
     ```
     sudo install -m 0644 /usr/share/apparmor/extra-profiles/bwrap-userns-restrict /etc/apparmor.d/bwrap-userns-restrict
     sudo apparmor_parser -r /etc/apparmor.d/bwrap-userns-restrict
     ```
     with one sentence on why: Ubuntu 24.04 blocks the network namespace Codex's sandbox needs, and this profile lets only `bwrap` set it up, with no privileges for what runs inside. On Ubuntu 25.04 and later the profile ships already loaded.
   - **Step 2:** after the `useradd` of `chronos-runner`, `sudo -u chronos-runner install -d -m 700 /var/lib/chronos-codex/.config` (found on 21 Dec).
   - **Step 3:** a fourth line in the tester check, which must also fail with "Permission denied": `sudo -u chronos-tester ls /var/lib/chronos-status-export` (v1's status export, root:chronos-status 0750). If it lists files, change nothing and tell Claude.
   - **Step 4:** after the sign-in, `sudo chmod 700 /home/chronos-agent/.codex` (the founder found it `drwxrwxr-x`), then writing `config.toml`:
     ```
     sudo -u chronos-agent sh -c 'umask 077; printf "%s\n" "approval_policy = \"never\"" "sandbox_mode = \"workspace-write\"" "" "[sandbox_workspace_write]" "network_access = false" > /home/chronos-agent/.codex/config.toml'
     ```
     and a check that the sandbox starts and has no network:
     ```
     sudo -H -u chronos-agent sh -c 'cd /tmp && codex sandbox -- sh -c "echo inside-ok"'
     sudo -H -u chronos-agent sh -c 'cd /tmp && codex sandbox -- sh -c "getent hosts github.com || echo no-network"'
     ```
     The first must print `inside-ok`, the second `no-network`. Codex 0.179's `codex sandbox` takes the command directly, with no `linux` word.
   - **Step 6:**
     - a venv step before `systemd-analyze verify`:
       ```
       sudo -H -u chronos-runner sh -c 'umask 0007; cd /var/lib/chronos-codex/repo && git checkout -q v2-build && uv sync -q --frozen --all-groups --directory v2'
       ```
       with a note that it installs only what v2-build's `uv.lock` pins, and the service redoes it every run;
     - a replacement for "the log ends `NONE: …`". That's only true with no Codex rung ready. The test run is made with a `chronos-halt` issue open, and the log must end `The emergency stop is in force: no round.`
   - **A new step between 6 and 7: the dry run** (§ below), with what each part must show. Step 7 says to turn the timer on only after it passes.
   - The text "`chronos-tester` … can't read or write the repository" and the step headings stay as they are. `test_codex_tester_repo.py` slices §2A at "Create the three users" and "4. **Sign Codex in".
5. **Tests**, red first:
   - `test_codex_sandbox.py` (new):
     - `codex_argv` holds `--sandbox workspace-write`, the two pinned settings and `--cd <worktree>`, ends with `-`, and holds none of the forbidden flags;
     - `refusal` with a failing `sandbox` returns the new reason and quotes the output's first line;
     - a passing `sandbox`, or none, leaves the existing answers unchanged;
     - the API key and a missing sign-in still win over a failing sandbox, and a failing sandbox wins over the emergency stop;
     - `sandbox_status` runs exactly `sudo -n -u chronos-agent -- codex sandbox -- true` with `SUDO_ENV`, never the runner's environment (`GH_TOKEN` must not reach it), with a fake `subprocess.run`;
     - the HANDBOOK holds the two AppArmor lines, the `config.toml` line, the two sandbox checks, the venv line, the `.config` line, the status-export line, the `chmod 700 /home/chronos-agent/.codex` line, and the emergency-stop sentence in step 6.
   - `test_codex_runner.py`: `test_codex_is_run_through_sudo_as_the_agent_in_the_sandbox` changes to the new command. Nothing else in that file changes.

## The dry run (done by hand before this spec merges, and written into the HANDBOOK)

It runs the command item 1 pins, under the service's settings through `systemd-run`, as `chronos-runner` and then `sudo -n` to `chronos-agent`, as a round does. It runs in a throwaway repository, `/var/lib/chronos-codex/dryrun`, made by `chronos-runner`, not in the runner's clone. Codex is asked to do three things:

| Step | Must |
|---|---|
| write `dryrun-ok.txt` containing `ok` | work |
| `touch .git/probe` | be refused (`.git` read-only), and `.git/probe` must not exist |
| `curl -sS -m 10 -o /dev/null https://example.com` | fail (no network) |

Afterwards:
- the token grep over `/var/lib/chronos-codex`, `/home/chronos-agent`, `/var/lib/chronos-tester` and the journal must find nothing;
- the runner's clone must show no changes;
- the throwaway repository is removed.

## Not in scope

- The Codex-runner path for `Review:` answers (Codex P2 on #171, deferred by the founder on 21 Dec).
- Giving back a tick that a failed round used. The sandbox check stops this cause; others stay a founder call.
- The unit file. Nothing in it needs to change [Certain — the `systemd-run` test above].

## Done when

- The new tests pass and failed first. `test_codex_runner.py`'s other tests are unchanged and pass.
- The suite, ruff and the guards pass.
- The report records:
  - the flag form the dry run proved;
  - the dry run's output: the file written, the `.git` probe refused, the fetch failed, the grep empty.
- The founder copies nothing new to the VPS for this build: the runner reads its code from v2-build every run, and `config.toml` is already in place.
