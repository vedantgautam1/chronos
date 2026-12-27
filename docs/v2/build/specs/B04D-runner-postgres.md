```yaml
id: B04D
title: "CI uses the runner's own PostgreSQL 16 instead of pulling an image from a public registry on every run (the 26–27 Dec outage)"
size: S
model: opus
who: founder          # built by hand: it changes three workflows (V2-D57 3e)
needs: [B04A]
ticks: 2
touches:
  - .github/workflows/v2.yml                            # the tests job: ubuntu-24.04, the runner's PostgreSQL 16, no services block
  - .github/workflows/v2-guards.yml                     # the earlier-tests job: the same
  - .github/workflows/v2-agent-build.yml                # the build job: the same
may_modify_tests: []
adds_dependencies: []
```

# B04D — CI's PostgreSQL without a registry pull

*The founder's instruction of 27 Dec: fix the Postgres outage at its source, in the smallest pull request the guards allow, before anything else; no test skipped or weakened. Files touched: 3.*

## Why

Every job that needs a database (`v2` tests, `v2-guards` earlier-tests, every `v2-agent-build` run, the Claude review included) pulls `public.ecr.aws/docker/library/postgres:16` as a service container. On 26–27 Dec that registry answered "Data limit exceeded" for hours: B21 halted on it (its ticks used up by a check that never ran), B17's review re-run failed on it, and v2-build went red on it, which stopped the loop's merges (B04A). Docker Hub, the registry before it, failed the same way on 16 Dec (B05J).

GitHub's runner images already include PostgreSQL, with the service disabled until a job starts it [Certain — read, actions/runner-images readmes, 27 Dec]:
- `ubuntu-24.04`: **PostgreSQL 16.16**, user `postgres`.
- `ubuntu-26.04` (what `ubuntu-latest` now gives; our runs on 27 Dec ran on image `ubuntu-26.04` 20261214.36.1): PostgreSQL 18.7.

The tests were written against 16 (the service image, the cloud's `pg_ctlcluster 16`). So the three jobs move to `ubuntu-24.04` and start its PostgreSQL 16: nothing is downloaded, and the major version stays the same. Free.

## Read first

- The three workflows' `services:` blocks and their B05J comments.
- `v2/tests/test_environment.py::test_postgres_select_1` (it talks the wire protocol with no password, so the server must trust local TCP connections, as the container's `POSTGRES_HOST_AUTH_METHOD: trust` did) and `v2/tests/mnemosyne/conftest.py`.

## Deliver

1. In each of the three jobs: `runs-on: ubuntu-24.04` (pinned, not `ubuntu-latest`, so the PostgreSQL major version can't move under us; the comment says why and says that a move to 26.04 needs PostgreSQL 16 installed or the tests confirmed on 18 first, which is a decision, not a cleanup); the `services:` block removed; a first step after checkout, **"Start the runner's PostgreSQL 16 (no registry pull)"**:
   ```
   sudo sed -i -E -e 's/^(host[[:space:]]+all[[:space:]]+all[[:space:]]+127\.0\.0\.1\/32[[:space:]]+)[^[:space:]]+/\1trust/' \
     -e 's/^(host[[:space:]]+all[[:space:]]+all[[:space:]]+::1\/128[[:space:]]+)[^[:space:]]+/\1trust/' \
     /etc/postgresql/16/main/pg_hba.conf
   sudo systemctl start postgresql.service
   pg_isready -h localhost -p 5432 -t 60
   version="$(psql -h localhost -U postgres -tAc 'show server_version')"
   echo "PostgreSQL $version"
   case "$version" in 16.*) ;; *) echo "::error::expected PostgreSQL 16, got $version"; exit 1 ;; esac
   ```
   The `case` fails the job if the server isn't 16. No `|` anywhere in the step: the frozen `test_protected_and_workflow.py` counts the piped steps in `v2-guards.yml` (exactly two) and treats any `|` as a pipe. `TZ` and `CHRONOS2_TEST_DSN` stay exactly as they are (`postgresql://postgres@localhost:5432/postgres`).
2. Nothing else changes: the same steps, the same tests, the same required check names, the same permissions. The other jobs (lint, v1-oracle, guards) don't use a database and keep `ubuntu-latest`.
3. The two test messages that say "CI: the postgres:16 service" stay: their files are frozen and the hint is still right enough (a PostgreSQL 16 server in CI).

## Steps

1. The workflow edits; `actionlint` clean.
2. The proof is the pull request's own checks: `tests`, `earlier-tests` and the Claude review run of this pull request all go green with the full suite, and their logs show no `docker pull` and `server_version` 16.x. The report quotes the counts (the same number of tests passed as on `v2-build`'s last green run, 0 skipped that weren't skipped before).
3. The report, CHANGELOG, status `needs_review`, with the last change.

## Known answers and checks

- `test_postgres_select_1` passes in CI with no services block.
- The suite's pass count equals `v2-build`'s last green `tests` run; the skip count doesn't grow.
- No job log contains `public.ecr.aws` or `Docker pull`.
- A job whose server isn't 16 fails at the start step, not in a test.

## Not in this build

Moving to Ubuntu 26.04 or PostgreSQL 18; the VPS's own PostgreSQL (the Codex runner's, unaffected); any GitHub setting.

## Halt if

The runner image has no PostgreSQL 16 · any test would have to be skipped, changed or loosened to pass · the start step needs a password or a secret.

## For the gate

The before/after counts, and the date to revisit the pin (GitHub's support for `ubuntu-24.04`).
