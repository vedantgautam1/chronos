```yaml
id: B05Z
title: "chronos-test gives each suite run a throwaway Postgres of the tester's own, so a clean build is green on the VPS"
size: S
model: opus
who: founder          # run by hand: it changes v2/tools/loop/vps and the VPS setup (22 Dec)
needs: [B05Y]
ticks: 2
touches:
  - v2/tools/loop/vps/chronos-test.sh
  - docs/v2/build/HANDBOOK.md                          # §2A steps 1 and 3
  - v2/tests/tools/loop/test_codex_test_isolation.py   # the `tester` fixture gains fake Postgres tools
  - v2/tests/tools/loop/test_codex_tester_repo.py      # its script fixture gains fake Postgres tools
  - v2/tests/tools/loop/test_codex_tester_postgres.py  # new
may_modify_tests:
  - v2/tests/tools/loop/test_codex_test_isolation.py   # the `tester` fixture only
  - v2/tests/tools/loop/test_codex_tester_repo.py      # the script fixture only
adds_dependencies: []
```

# B05Z — a throwaway Postgres for the tester's suite runs

*B22's first working Codex round, 22 Dec 2026: Codex changed only the status file, and the tester's suite run still came back `1 failed, 1307 passed, 2 warnings, 57 errors`. Asked for by the founder on 22 Dec.*

## Why

- **The tester has no Postgres** [Certain — reproduced, 22 Dec]:
  - CI's `tests` job runs a `postgres:16` service and sets `CHRONOS2_TEST_DSN`. `chronos-test` runs the suite under `env -i` with no Postgres and no DSN.
  - With Postgres unreachable, the suite on v2-build gives exactly the VPS count: **1 failed** (`tests/test_environment.py::test_postgres_select_1`) and **57 errors**. The errors are every test that uses `tests/mnemosyne/conftest.py`'s `admin_conn`, which fails rather than skips, on purpose.
  - Nothing else differs. There is no git failure: B05X's one-commit repository holds.
- **What it costs today:**
  - The runner prints the tester's suite result and pushes anyway, so CI (which has Postgres) is still the gate and nothing wrong merges.
  - But every Codex round reports a red suite, so a real failure can't be told from this one.
  - B05Q meant the tester's run to be the VPS's own check, before CI.
- **Why a cluster of the tester's own, and not a shared Postgres:**
  - The tests need a **superuser** (`admin_conn` checks `rolsuper`). A Postgres superuser can run programs as the server's OS user (`COPY … TO PROGRAM`).
  - A shared server would hand the tests the `postgres` OS user's rights.
  - A cluster that `chronos-tester` creates and runs itself, in its throwaway folder, gives Codex's code nothing it doesn't already have: it runs as `chronos-tester` and is deleted with the folder.
- **Why TCP on `127.0.0.1`, with trust:**
  - `test_postgres_select_1` speaks the wire protocol itself, over TCP only, and accepts only trust auth.
  - The cluster listens on `127.0.0.1` only, on a random port, only for the run, and never on a public address.
  - **Who else on the VPS could connect during a run, and what it would give them:**
    - root and `ubuntu`, who already have everything;
    - `chronos-runner`, which may already run anything as `chronos-tester` through sudo;
    - `chronos-agent`'s Codex process, which runs no commands of its own outside the sandbox. Its sandboxed commands have their own network namespace and can't reach the host's `127.0.0.1` at all.

    So connecting gives no one more than they have.

## Read first

- `docs/v2/build/specs/README.md`, in full.
- `v2/tools/loop/vps/chronos-test.sh` (B05T, B05X).
- `v2/tests/mnemosyne/conftest.py` and `v2/tests/test_environment.py::test_postgres_select_1`: what the tests need from the DSN.
- `v2/tests/tools/loop/test_codex_test_isolation.py`: the `tester` fixture. `v2/tests/tools/loop/test_codex_tester_repo.py`: its script fixture.
- `docs/v2/build/HANDBOOK.md` §2A.

## Deliver

1. **`chronos-test.sh`**, for `suite` and `tests` only (`ruff` is unchanged):
   - **A new fixed line** `PG_BIN=/usr/lib/postgresql/16/bin`, next to `BASE` and `SAFE_PATH`, so tests can point it at fakes as they do those two.
   - **After `uv sync`, before pytest**, it starts a cluster in the work folder:
     - `initdb -D "$work/pg" -U postgres -A trust -E UTF8 --no-instructions`;
     - `pg_ctl -D "$work/pg" -w -t 30 -l "$work/pg.log" -o "<options>" start`, with these options: `-c listen_addresses=127.0.0.1`, `-p <port>`, `-c unix_socket_directories=$work`, `-c fsync=off`, `-c full_page_writes=off`, `-c synchronous_commit=off`;
     - each under `clean`, so as `chronos-tester` with the fixed environment.
   - **The port:** a random one in 20000–59999, retried with a new port up to 5 times if the start fails.
   - **If it never starts:** print `chronos-test: Postgres didn't start` and the last 20 lines of `pg.log` to stderr, run no tests, and exit 3.
   - **pytest gets `CHRONOS2_TEST_DSN=postgresql://postgres@127.0.0.1:<port>/postgres`**, added to that one `clean` call. No other command sees it.
   - **The `EXIT` trap** stops the cluster (`pg_ctl -D "$work/pg" -m immediate stop`, errors ignored) before it deletes the folder. This holds for a red run, a refused start and an interrupted one alike. Nothing outlives the run.
   - It never writes outside `$work`. The socket goes in `$work`, not `/run/postgresql`, which the service's `ProtectSystem=strict` keeps read-only.
2. **HANDBOOK §2A step 1:** install the Postgres 16 server binaries with **no cluster of their own**, after the existing installs. A cluster nobody uses would otherwise start at boot as `postgres`:
   ```
   sudo apt-get install -y postgresql-common
   sudo sed -i 's/^#\?\s*create_main_cluster.*/create_main_cluster = false/' /etc/postgresql-common/createcluster.conf
   sudo apt-get install -y postgresql-16
   ```
   with one sentence on why: the tester's suite runs start their own throwaway cluster (B05Z). If the VPS already has clusters, these lines change none of them.
3. **HANDBOOK §2A step 3:**
   - the existing reminder "If a later build changes `chronos-test.sh`, run the `install` line again" stays;
   - a new check, after the tester check: the suite on v2-build, as the tester, under the service's settings, must end with no failures and no errors:
     ```
     sudo -u chronos-runner git -C /var/lib/chronos-codex/repo archive --format=tar origin/v2-build | sudo systemd-run --quiet --wait --pipe --collect -p User=chronos-runner -p Group=chronos-codex -p UMask=0007 -p ProtectSystem=strict -p ProtectHome=read-only -p PrivateTmp=yes -p "ReadWritePaths=/var/lib/chronos-codex /home/chronos-agent/.codex /var/lib/chronos-tester" -- sudo -n -u chronos-tester -- /usr/local/bin/chronos-test suite | tail -n 3
     ```
4. **Tests**, red first:
   - **`test_codex_tester_postgres.py` (new).** It uses fake `initdb` and `pg_ctl` that log their arguments, plus a fake `uv` that logs `CHRONOS2_TEST_DSN`. It checks:
     - **`suite` and `tests` start one cluster** in the work folder, with:
       - `-U postgres -A trust`;
       - `listen_addresses=127.0.0.1` and no other address;
       - the socket directory in the work folder;
       - a port in 20000–59999.

       pytest gets the matching DSN.
     - **`ruff`** starts no cluster and gets no DSN.
     - **`uv sync` never gets the DSN.**
     - **The cluster is stopped and the work folder removed**, after a green run and after a red one (the code still passed on).
     - **A start that keeps failing:** 5 tries, exit 3, the message, no pytest, the folder removed.
     - **`PG_BIN` appears once,** as a fixed line.
   - **`test_codex_test_isolation.py`:** only the `tester` fixture changes. It also replaces the `PG_BIN` line with a folder of fake `initdb` and `pg_ctl` that succeed. Every test in the file keeps its assertions.
   - **`test_codex_tester_repo.py`:** the same change to its script fixture, nothing else.

## Not in scope

- **Postgres inside Codex's own sandbox.** Codex's sandboxed test runs still can't reach any Postgres, because the sandbox has no network, the host's loopback included. Codex already halts or notes when a test it can't run matters. The tester's run, then CI, are the checks.
- **CI's `tests` job.** Unchanged.
- **The runner's handling of a red suite.** Unchanged: it reports and pushes, and CI gates.

## Done when

- The new tests pass and failed first. The two existing files' other tests are unchanged and pass.
- The suite, ruff, shellcheck on `chronos-test.sh`, and the guards pass.
- On the VPS, the founder reinstalls `chronos-test` (step 3's `install` line), and the step 3 suite check ends with no failures and no errors. The report records that output.
