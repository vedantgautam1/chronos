# G2 — every rule file that changed since G1, with its diff

*Appendix to `G2-report.md` §3. Made by the G2 auditor on 27 Dec 2026 UTC from `git` and the GitHub API, not from any build's report.*

**Range.** From `main` at `e501c44` (G1's move) to `v2-build` at `e1ad5f3`. **"Rule file"** means the guards, the loop, the workflows, `CLAUDE.md`, `AGENTS.md`, `.claude/`, the specs, the ladder, the blueprint, the cards, the handbook, the templates, the library list, the fee files, the touchstones, the oracle scripts, the data door and its seal mapping, and the tests of `main` that changed.

**Not changed:** `v2/config/protected/` (the protected values).

**How to read part B.** GitHub asks no approval of a file's owner for his own pull request, so "none" means that only the account's login stands behind the change, not that a rule was broken. See finding 2.

## A. Rule files created in the phase (new; read them whole on GitHub)

| File | Lines | Created by | Changed later by |
|---|---|---|---|
| `.claude/agents/chronos-builder-haiku.md` | 108 | #126 | — |
| `.github/workflows/v2-agent-build.yml` | 948 | #87 | #91, #95, #108, #115, #120, #126, #128, #143, #154, #162, #171, #227 |
| `.github/workflows/v2-loop.yml` | 336 | #108 | #112, #128, #135, #143, #217 |
| `.github/workflows/v2-record-merge.yml` | 493 | #95 | #112 |
| `AGENTS.md` | 61 | #152 | — |
| `docs/v2/build/specs/B04A-nothing-waits.md` | 134 | #211 | — |
| `docs/v2/build/specs/B04B-the-director.md` | 190 | #211 | #220, #223 |
| `docs/v2/build/specs/B04C-spec-drafting.md` | 90 | #211 | #220 |
| `docs/v2/build/specs/B04D-runner-postgres.md` | 76 | #226 | — |
| `docs/v2/build/specs/B05D-agent-build-workflow.md` | 88 | #86 | — |
| `docs/v2/build/specs/B05E-agent-build-review-step.md` | 184 | #90 | — |
| `docs/v2/build/specs/B05F-agent-build-from-b13.md` | 233 | #94 | — |
| `docs/v2/build/specs/B05G-continuous-loop.md` | 173 | #104 | — |
| `docs/v2/build/specs/B05H-auto-merge-and-record.md` | 124 | #104 | #111 |
| `docs/v2/build/specs/B05I-agent-bot-actor-and-renames.md` | 79 | #114 | — |
| `docs/v2/build/specs/B05J-automation-checks-and-image.md` | 85 | #119 | — |
| `docs/v2/build/specs/B05K-model-per-spec-and-branch-sync.md` | 101 | #124 | — |
| `docs/v2/build/specs/B05L-two-builders.md` | 96 | #132 | — |
| `docs/v2/build/specs/B05M-halt-notice-and-answer.md` | 130 | #124 | #129 |
| `docs/v2/build/specs/B05N-record-reconcile.md` | 65 | #131 | — |
| `docs/v2/build/specs/B05O-line-cap-rule-in-prompts.md` | 69 | #189 | — |
| `docs/v2/build/specs/B05P-claude-review-mode.md` | 108 | #132 | #141 |
| `docs/v2/build/specs/B05Q-codex-runner-vps.md` | 123 | #132 | #151, #155 |
| `docs/v2/build/specs/B05R-record-retry-race.md` | 90 | #144 | #150 |
| `docs/v2/build/specs/B05S-earlier-tests-loop.md` | 92 | #145 | — |
| `docs/v2/build/specs/B05T-codex-test-isolation.md` | 108 | #158 | #164 |
| `docs/v2/build/specs/B05U-role-trailer-hook.md` | 94 | #160 | — |
| `docs/v2/build/specs/B05V-bare-repo-tests.md` | 101 | #161 | #184, #185 |
| `docs/v2/build/specs/B05W-halt-answers.md` | 149 | #166 | #170 |
| `docs/v2/build/specs/B05X-tester-git-and-permissions.md` | 110 | #168 | — |
| `docs/v2/build/specs/B05Y-codex-sandbox-on-ubuntu.md` | 134 | #178 | — |
| `docs/v2/build/specs/B05Z-fetch-all-and-shared-docs.md` | 108 | #192 | #197 |
| `docs/v2/build/specs/B06A-oracle-text-floats.md` | 85 | #106 | — |
| `docs/v2/build/specs/B09A-migrate-fixes.md` | 99 | #101 | — |
| `v2/config/venues/ibkr_cme_bff.yaml` | 27 | #200 | — |
| `v2/config/venues/ibkr_cme_mbt.yaml` | 28 | #200 | — |
| `v2/config/venues/ibkr_coinbase_nano_btc.yaml` | 27 | #200 | — |
| `v2/config/venues/ibkr_coinbase_nano_eth.yaml` | 30 | #200 | — |
| `v2/src/chronos2/core/protected.py` | 119 | #174 | — |
| `v2/src/chronos2/fixtures/touchstones/MANIFEST.json` | 12 | #146 | — |
| `v2/src/chronos2/fixtures/touchstones/T-a1.yaml` | 73 | #146 | — |
| `v2/src/chronos2/fixtures/touchstones/T-a2.yaml` | 50 | #146 | — |
| `v2/src/chronos2/fixtures/touchstones/T-b.yaml` | 61 | #146 | — |
| `v2/src/chronos2/fixtures/touchstones/T-c.yaml` | 43 | #146 | — |
| `v2/src/chronos2/fixtures/touchstones/T-d.yaml` | 44 | #146 | — |
| `v2/src/chronos2/fixtures/touchstones/T-e.yaml` | 36 | #146 | — |
| `v2/src/chronos2/fixtures/touchstones/te_laundering_winner.json` | 1 | #146 | — |
| `v2/src/chronos2/oceanus/door.py` | 209 | #196 | — |
| `v2/src/chronos2/oceanus/instruments.py` | 61 | #196 | #202 |
| `v2/tools/loop/branch_ops.py` | 453 | #126 | #128, #162, #171 |
| `v2/tools/loop/chain.py` | 1208 | #108 | #112, #115, #128, #135, #138, #143, #154, #171, #198, #217 |
| `v2/tools/loop/codex_runner.py` | 916 | #152 | #154, #165, #180, #198, #217 |
| `v2/tools/loop/level3.yaml` | 61 | #217 | — |
| `v2/tools/loop/levels.py` | 223 | #217 | — |
| `v2/tools/loop/review_post.py` | 188 | #143 | #154 |
| `v2/tools/loop/vps/chronos-codex.service` | 37 | #152 | #165, #169, #198 |
| `v2/tools/loop/vps/chronos-codex.timer` | 11 | #152 | #217 |
| `v2/tools/loop/vps/chronos-test.sh` | 81 | #165 | #169 |
| `v2/tools/sabotage/mutate.py` | 47 | #177 | — |
| `v2/tools/sabotage/report.py` | 21 | #177 | — |
| `v2/tools/sabotage/run.py` | 68 | #177 | — |
| `v2/tools/v1_oracle/compare_oracle_outputs.py` | 202 | #91 | #107 |
| `v2/tools/v1_oracle/dump_generator.py` | 148 | #88 | — |
| `v2/tools/v1_oracle/dump_snapshot_hashes.py` | 73 | #85 | — |
| `v2/tools/v1_oracle/dump_stats.py` | 204 | #83 | — |
| `v2/tools/v1_oracle/oracle_bar_frames.py` | 137 | #85 | — |
| `v2/tools/v1_oracle/oracle_generator_cases.py` | 109 | #88 | — |
| `v2/tools/v1_oracle/stats_inputs.py` | 200 | #83 | — |

## B. Who merged and approved each change to a founder-owned file

| Pull request | Opened by | Merged by | Approving review by the founder | Founder-owned files |
|---|---|---|---|---|
| #84 | vedant420420 | vedantgautam1 | yes | `pyproject.toml`, `uv.lock` |
| #86 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `LADDER.yaml`, `B05D-agent-build-workflow.md` |
| #87 | vedantgautam1 | vedantgautam1 | none | `v2-agent-build.yml`, `HANDBOOK.md` |
| #89 | vedantgautam1 | vedantgautam1 | none | `B19-generator.md` |
| #90 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `LADDER.yaml`, `B05E-agent-build-review-step.md` |
| #91 | vedantgautam1 | vedantgautam1 | none | `v2-agent-build.yml`, `v2.yml`, `HANDBOOK.md` |
| #94 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `LADDER.yaml`, `B05F-agent-build-from-b13.md`, `README.md` |
| #95 | vedantgautam1 | vedantgautam1 | none | `v2-agent-build.yml`, `v2-record-merge.yml`, `HANDBOOK.md` |
| #97 | vedantgautam1 | vedantgautam1 | none | `HANDBOOK.md` |
| #98 | vedantgautam1 | vedantgautam1 | none | `B06-stats-core.md` |
| #99 | vedantgautam1 | vedantgautam1 | none | `B06-stats-core.md` |
| #101 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `LADDER.yaml`, `B09A-migrate-fixes.md` |
| #102 | claude[bot] | vedantgautam1 | yes | `pyproject.toml` |
| #104 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `LADDER.yaml`, `B05G-continuous-loop.md`, `B05H-auto-merge-and-record.md`, `README.md` |
| #106 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `LADDER.yaml`, `B06A-oracle-text-floats.md` |
| #108 | vedantgautam1 | vedantgautam1 | none | `v2-agent-build.yml`, `v2-loop.yml`, `HANDBOOK.md`, `chain.py` |
| #111 | vedantgautam1 | vedantgautam1 | none | `B05H-auto-merge-and-record.md` |
| #112 | vedantgautam1 | vedantgautam1 | none | `v2-loop.yml`, `v2-record-merge.yml`, `HANDBOOK.md`, `chain.py` |
| #114 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `LADDER.yaml`, `B05I-agent-bot-actor-and-renames.md` |
| #115 | vedantgautam1 | vedantgautam1 | none | `v2-agent-build.yml`, `chain.py` |
| #119 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `LADDER.yaml`, `B05J-automation-checks-and-image.md` |
| #120 | vedantgautam1 | vedantgautam1 | none | `v2-agent-build.yml`, `v2-guards.yml`, `v2.yml`, `facts.py` |
| #121 | claude[bot] | vedantgautam1 | yes | `pyproject.toml`, `uv.lock` |
| #123 | vedantgautam1 | vedantgautam1 | none | `B08-stats-oracles.md` |
| #124 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `LADDER.yaml`, `B05K-model-per-spec-and-branch-sync.md`, `B05M-halt-notice-and-answer.md`, `README.md` |
| #126 | vedantgautam1 | vedantgautam1 | none | `chronos-builder-haiku.md`, `v2-agent-build.yml`, `branch_ops.py`, `ladder.py` |
| #128 | vedantgautam1 | vedantgautam1 | none | `v2-agent-build.yml`, `v2-loop.yml`, `HANDBOOK.md`, `branch_ops.py`, `chain.py` |
| #129 | vedantgautam1 | vedantgautam1 | none | `B05M-halt-notice-and-answer.md` |
| #130 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `LADDER.yaml`, `B15-data-loaders.md`, `B16-costs.md`, `B20-touchstone-fixtures.md`, `B21-cost-feasibility.md` and 1 more |
| #131 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `LADDER.yaml`, `B05N-record-reconcile.md` |
| #132 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `LADDER.yaml`, `B05L-two-builders.md`, `B05P-claude-review-mode.md`, `B05Q-codex-runner-vps.md` |
| #135 | vedantgautam1 | vedantgautam1 | none | `v2-loop.yml`, `chain.py` |
| #137 | vedantgautam1 | vedantgautam1 | none | `LADDER.yaml` |
| #138 | vedantgautam1 | vedantgautam1 | none | `chain.py`, `ladder.py`, `next_action.py` |
| #139 | claude[bot] | vedantgautam1 | yes | `B10-trial-ontology.md` |
| #141 | vedantgautam1 | vedantgautam1 | none | `B05P-claude-review-mode.md` |
| #143 | vedantgautam1 | vedantgautam1 | none | `v2-agent-build.yml`, `v2-loop.yml`, `chain.py`, `review_post.py` |
| #144 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `LADDER.yaml`, `B05R-record-retry-race.md` |
| #145 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `LADDER.yaml`, `B05S-earlier-tests-loop.md` |
| #146 | claude[bot] | vedantgautam1 | yes | `MANIFEST.json`, `T-a1.yaml`, `T-a2.yaml`, `T-b.yaml`, `T-c.yaml`, `T-d.yaml` and 2 more |
| #147 | vedantgautam1 | vedantgautam1 | none | `earlier_tests.py`, `run_all.py` |
| #150 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `LADDER.yaml`, `B05R-record-retry-race.md` |
| #151 | vedantgautam1 | vedantgautam1 | none | `B05Q-codex-runner-vps.md` |
| #152 | vedantgautam1 | vedantgautam1 | none | `AGENTS.md`, `HANDBOOK.md`, `codex_runner.py`, `chronos-codex.service`, `chronos-codex.timer` |
| #154 | vedantgautam1 | vedantgautam1 | none | `v2-agent-build.yml`, `chain.py`, `codex_runner.py`, `review_post.py` |
| #155 | vedantgautam1 | vedantgautam1 | none | `B05Q-codex-runner-vps.md` |
| #156 | vedantgautam1 | vedantgautam1 | none | `LADDER.yaml` |
| #158 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `LADDER.yaml`, `B05T-codex-test-isolation.md` |
| #160 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `LADDER.yaml`, `B05U-role-trailer-hook.md` |
| #161 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `LADDER.yaml`, `B05V-bare-repo-tests.md` |
| #162 | vedantgautam1 | vedantgautam1 | none | `v2-agent-build.yml`, `branch_ops.py` |
| #164 | vedantgautam1 | vedantgautam1 | none | `B05T-codex-test-isolation.md` |
| #165 | vedantgautam1 | vedantgautam1 | none | `HANDBOOK.md`, `codex_runner.py`, `chronos-codex.service`, `chronos-test.sh` |
| #166 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `LADDER.yaml`, `B05W-halt-answers.md` |
| #168 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `LADDER.yaml`, `B05X-tester-git-and-permissions.md` |
| #169 | vedantgautam1 | vedantgautam1 | none | `HANDBOOK.md`, `chronos-codex.service`, `chronos-test.sh` |
| #170 | vedantgautam1 | vedantgautam1 | none | `B05W-halt-answers.md` |
| #171 | vedantgautam1 | vedantgautam1 | none | `v2-agent-build.yml`, `branch_ops.py`, `chain.py`, `facts.py`, `ladder.py`, `next_action.py` |
| #178 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `LADDER.yaml`, `B05Y-codex-sandbox-on-ubuntu.md` |
| #180 | vedantgautam1 | vedantgautam1 | none | `HANDBOOK.md`, `codex_runner.py` |
| #182 | claude[bot] | vedantgautam1 | yes | `B22-sabotage-harness.md` |
| #184 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `LADDER.yaml`, `B05V-bare-repo-tests.md` |
| #185 | vedantgautam1 | vedantgautam1 | none | `B05V-bare-repo-tests.md` |
| #186 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `report.md` |
| #188 | vedantgautam1 | vedantgautam1 | none | `CLAUDE.md`, `BLUEPRINT.md` |
| #189 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `LADDER.yaml`, `B05O-line-cap-rule-in-prompts.md` |
| #192 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `LADDER.yaml`, `B05Z-fetch-all-and-shared-docs.md` |
| #193 | vedantgautam1 | vedantgautam1 | none | `LADDER.yaml` |
| #194 | vedantgautam1 | vedantgautam1 | none | `BUILD_CARDS.md` |
| #197 | vedantgautam1 | vedantgautam1 | none | `B05Z-fetch-all-and-shared-docs.md` |
| #198 | vedantgautam1 | vedantgautam1 | none | `HANDBOOK.md`, `chain.py`, `codex_runner.py`, `next_action.py`, `chronos-codex.service` |
| #203 | claude[bot] | vedantgautam1 | yes | `B16-costs.md` |
| #204 | vedantgautam1 | vedantgautam1 | none | `B46-sealed-look-ledger.md` |
| #209 | vedantgautam1 | vedantgautam1 | none | `CLAUDE.md`, `BLUEPRINT.md`, `HANDBOOK.md` |
| #211 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `LADDER.yaml`, `B04A-nothing-waits.md`, `B04B-the-director.md`, `B04C-spec-drafting.md`, `B47-edge-check-core.md` and 1 more |
| #212 | claude[bot] | vedantgautam1 | yes | `B18-fragmentation-warning.md` |
| #213 | claude[bot] | vedantgautam1 | yes | `B17-slippage-method.md` |
| #214 | vedantgautam1 | vedantgautam1 | none | `B21-cost-feasibility.md` |
| #215 | vedantgautam1 | vedantgautam1 | none | `LADDER.yaml`, `B17-slippage-method.md` |
| #217 | vedantgautam1 | vedantgautam1 | none | `v2-loop.yml`, `v2.yml`, `HANDBOOK.md`, `chain.py`, `codex_runner.py`, `level3.yaml` and 3 more |
| #220 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `LADDER.yaml`, `B04B-the-director.md`, `B04C-spec-drafting.md` |
| #223 | vedantgautam1 | vedantgautam1 | none | `B04B-the-director.md` |
| #226 | vedantgautam1 | vedantgautam1 | none | `BLUEPRINT.md`, `LADDER.yaml`, `B04D-runner-postgres.md` |
| #227 | vedantgautam1 | vedantgautam1 | none | `v2-agent-build.yml`, `v2-guards.yml`, `v2.yml` |

## C. Diffs of rule files that already existed on `main`

### `.github/workflows/v2-guards.yml`

By #120, #227.

````diff
diff --git a/.github/workflows/v2-guards.yml b/.github/workflows/v2-guards.yml
index 4e7b1b8..f335836 100644
--- a/.github/workflows/v2-guards.yml
+++ b/.github/workflows/v2-guards.yml
@@ -83,15 +83,5 @@ jobs:
     name: earlier-tests (the base's tests, this branch's package)
-    runs-on: ubuntu-latest
-    services:
-      postgres:
-        image: postgres:16
-        env:
-          POSTGRES_HOST_AUTH_METHOD: trust
-        ports:
-          - 5432:5432
-        options: >-
-          --health-cmd pg_isready
-          --health-interval 10s
-          --health-timeout 5s
-          --health-retries 5
+    # B04D: pinned, not ubuntu-latest (26.04, whose built-in PostgreSQL is 18):
+    # the tests run against 16. Moving to 26.04 is a decision, not a cleanup.
+    runs-on: ubuntu-24.04
     env:
@@ -100,2 +90,19 @@ jobs:
     steps:
+      # B04D: the runner's own PostgreSQL 16 (ubuntu-24.04 ships 16.16, service off
+      # until started), not an image pulled from a public registry on every run:
+      # public.ecr.aws answered "Data limit exceeded" for hours on 26-27 Dec, and
+      # Docker Hub failed the same way on 16 Dec (B05J). Trust on localhost, as the
+      # container had (test_postgres_select_1 sends no password). Not 16: fail here.
+      # No '|' anywhere: a frozen test counts piped steps in v2-guards.yml.
+      - name: Start the runner's PostgreSQL 16 (no registry pull)
+        run: |
+          sudo sed -i -E -e 's/^(host[[:space:]]+all[[:space:]]+all[[:space:]]+127\.0\.0\.1\/32[[:space:]]+)[^[:space:]]+/\1trust/' \
+            -e 's/^(host[[:space:]]+all[[:space:]]+all[[:space:]]+::1\/128[[:space:]]+)[^[:space:]]+/\1trust/' \
+            /etc/postgresql/16/main/pg_hba.conf
+          sudo systemctl start postgresql.service
+          pg_isready -h localhost -p 5432 -t 60
+          version="$(psql -h localhost -U postgres -tAc 'show server_version')"
+          echo "PostgreSQL $version"
+          case "$version" in 16.*) ;; *) echo "::error::expected PostgreSQL 16, got $version"; exit 1 ;; esac
+
       - name: Check out the pull request with full history
````

### `.github/workflows/v2.yml`

By #91, #120, #217, #227.

````diff
diff --git a/.github/workflows/v2.yml b/.github/workflows/v2.yml
index 21d0928..0c3534f 100644
--- a/.github/workflows/v2.yml
+++ b/.github/workflows/v2.yml
@@ -8,2 +8,5 @@ on:
       - main
+  # B04A: a merge made with GITHUB_TOKEN starts no push workflow, so after every merge
+  # v2-loop dispatches this on v2-build; it also does so when v2-build's head has no run.
+  workflow_dispatch:
 
@@ -14,15 +17,5 @@ jobs:
   tests:
-    runs-on: ubuntu-latest
-    services:
-      postgres:
-        image: postgres:16
-        env:
-          POSTGRES_HOST_AUTH_METHOD: trust
-        ports:
-          - 5432:5432
-        options: >-
-          --health-cmd pg_isready
-          --health-interval 10s
-          --health-timeout 5s
-          --health-retries 5
+    # B04D: pinned, not ubuntu-latest (26.04, whose built-in PostgreSQL is 18):
+    # the tests run against 16. Moving to 26.04 is a decision, not a cleanup.
+    runs-on: ubuntu-24.04
     env:
@@ -31,2 +24,19 @@ jobs:
     steps:
+      # B04D: the runner's own PostgreSQL 16 (ubuntu-24.04 ships 16.16, service off
+      # until started), not an image pulled from a public registry on every run:
+      # public.ecr.aws answered "Data limit exceeded" for hours on 26-27 Dec, and
+      # Docker Hub failed the same way on 16 Dec (B05J). Trust on localhost, as the
+      # container had (test_postgres_select_1 sends no password). Not 16: fail here.
+      # No '|' anywhere: a frozen test counts piped steps in v2-guards.yml.
+      - name: Start the runner's PostgreSQL 16 (no registry pull)
+        run: |
+          sudo sed -i -E -e 's/^(host[[:space:]]+all[[:space:]]+all[[:space:]]+127\.0\.0\.1\/32[[:space:]]+)[^[:space:]]+/\1trust/' \
+            -e 's/^(host[[:space:]]+all[[:space:]]+all[[:space:]]+::1\/128[[:space:]]+)[^[:space:]]+/\1trust/' \
+            /etc/postgresql/16/main/pg_hba.conf
+          sudo systemctl start postgresql.service
+          pg_isready -h localhost -p 5432 -t 60
+          version="$(psql -h localhost -U postgres -tAc 'show server_version')"
+          echo "PostgreSQL $version"
+          case "$version" in 16.*) ;; *) echo "::error::expected PostgreSQL 16, got $version"; exit 1 ;; esac
+
       - uses: actions/checkout@v4
@@ -65,2 +75,5 @@ jobs:
         run: uv sync --frozen
+      # The committed oracle, kept aside before the dumps overwrite it.
+      - name: Keep the committed oracle
+        run: cp -R v2/tests/known_answers/v1_oracle "$RUNNER_TEMP/committed-oracle"
       - name: Run v1 oracle dump scripts
@@ -71,3 +84,8 @@ jobs:
           done
-      - name: Fail if oracle outputs changed
-        run: git diff --exit-code -- v2/tests/known_answers/v1_oracle/
+      # B19's parity rule, not byte-identical (B05E): floats v1 computes can
+      # differ in the last bit between runners, so non-floats are compared
+      # exactly and floats within 1e-12 (see the script's docstring).
+      - name: Fail if oracle outputs changed beyond B19's parity rule
+        run: >-
+          uv run python v2/tools/v1_oracle/compare_oracle_outputs.py
+          "$RUNNER_TEMP/committed-oracle" v2/tests/known_answers/v1_oracle
````

### `CLAUDE.md`

By #188, #209.

````diff
diff --git a/CLAUDE.md b/CLAUDE.md
index f2114ab..4ef3397 100644
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ -26,6 +26,6 @@ Don't extend v1 code. Port pieces into v2 as `COMPONENTS.md` §2 describes. If a
 5. **Statistical methods enter only with passing known-answer tests;** pass/fail rules are committed before a test runs (V2-D25). LLM memory, yours included, is not a source. Every rank or p-value counter uses mid-rank ties (V2-D21).
-6. **No high-frequency trading** (V2-D22): no sub-minute holds, order-book/queue strategies, market making or latency-dependent edges.
+6. **No high-frequency trading** (V2-D22): no sub-minute holds, queue strategies, market making or latency-dependent edges. Order-flow and order-book data may be inputs to strategies that hold for a minute or more (V2-D56).
 7. **Protected changes — show the diff and wait for the founder's approval:** validation thresholds, risk limits, promotion of any strategy to live (V2-D11). Everything else moves normally.
 8. **Read files fresh before editing. Never loosen a test to make it pass.** "Tests green" ≠ "it works": run the end-to-end path after structural changes.
-9. **Stop and flag** when a change forks into non-equivalent options, or when a request conflicts with the master doc. Present the options; the founder decides. Only the founder locks decisions.
+9. **Stop and flag** when a change forks into non-equivalent options, or when a request conflicts with the master doc. Present the options with a recommendation. **Who decides follows the levels of V2-D57:** level 3 (V2-D57's short list: 3a no workable option; 3b real money or access, meaning spending, accounts, tokens, security, anything live; 3c making it easier to pass, meaning loosening a test, an acceptance check, a validation threshold or a risk limit, or opening sealed data; 3d replacing the broker, the trading engine or a market; 3e the director's own rules, code, workflows and permissions; 3f gates and `main`), and anything unsure whether it is on that list, waits for the founder; everything else, statistics, costs and architecture details included, is decided once by the director, once it is built and switched on, choosing alone only where the result is equally strict or stricter; until then the founder decides. Only the founder locks decisions.
 10. **No seed shopping, no verdict-fitting.** State asymmetric findings asymmetrically.
@@ -44,2 +44,3 @@ Builds follow `docs/v2/build/`: the build's spec (`specs/Bnn-*.md`) and the rule
 - Never create a `CLAUDE.md`, `AGENTS.md` or `.claude` folder below the repository root.
+- **Merges into `v2-build` follow V2-D57's levels:** a plain script merges a pull request when every check passes, the other vendor has no open P0 or P1, it follows its merged spec and it touches nothing on the level 3 list; P2 and P3 findings are logged and never hold it. Level 3 waits for the founder. The director's text is never an approval: it holds no token and acts only through that script.
````

### `docs/v2/COMPONENTS.md`

By #85, #88, #84, #83, #102, #117, #121, #134, #146, #188, #196, #202, #200, #206, #208.

````diff
diff --git a/docs/v2/COMPONENTS.md b/docs/v2/COMPONENTS.md
index 1a37b45..6082c16 100644
--- a/docs/v2/COMPONENTS.md
+++ b/docs/v2/COMPONENTS.md
@@ -15,5 +15,6 @@ Things we're *not* using yet (with the trigger that would make them useful) live
 | **NautilusTrader** | Engine: backtest = paper = live; OMS; IBKR adapter | github.com/nautechsystems/nautilus_trader · PyPI `nautilus_trader` | LGPL-3.0 (fine for personal use) | 1.231.0 on PyPI (27 Oct) | Listed (spike pending) | Front-runner until the spike passes (V2-D04). Fast-moving: pin the version. Python 3.12–3.14 (v2 uses 3.14, V2-D45); macOS wheels need macOS 26+ on Apple Silicon (founder's Mac: macOS 26). BUILD_NOTES §5 |
-| **Interactive Brokers** (account, IB Gateway, market-data subscriptions) | Crypto futures execution now; FX/equities later | ibkr.com | Commercial | — | Founder account; eligibility confirmed | Per contract per side: Coinbase nano USD 0.20 + 0.10 exchange + 0.01 NFA on tiered pricing (read 16 Nov); BFF 0.25, MBT 0.85 + CME fees (unread). Market-data cost unchecked (O-4). Nautilus's IBKR adapter lists no Coinbase venue (BUILD_NOTES §5) |
-| **Kraken** (historical OHLCVT files + REST/WebSocket API) | Signal history; trade history with buy/sell field (quarterly files); forward trade recording (V2-D26) | kraken.com (support downloads; public API) | Exchange terms | — | Read (docs) | REST OHLC returns a limited recent window: use the files for history. Trade files: timestamp, price, volume, type b/s, order_type, misc, trade_id; SHA256 published. **Data only:** Kraken Derivatives isn't available in Canada (Kraken support, 16 Nov). BUILD_NOTES §4 |
-| **PostgreSQL** | Operational tables, experiment store, registry | postgresql.org | PostgreSQL licence (permissive) | — | — | On the VPS |
+| **Interactive Brokers** (account, IB Gateway, market-data subscriptions) | Crypto futures execution now; other futures, then FX later (V2-D55) | ibkr.com | Commercial | — | Founder account; eligibility confirmed | Per contract per side: Coinbase nano USD 0.20 + 0.10 exchange + 0.01 NFA on tiered pricing (read 16 Nov); BFF 0.25, MBT 0.85 + CME fees (unread). Market-data cost unchecked (O-4). Nautilus's IBKR adapter lists no Coinbase venue (BUILD_NOTES §5) |
+| **Kraken** (historical OHLCVT files + REST/WebSocket API) | Signal history; trade history with buy/sell field (quarterly files); forward trade recording (V2-D26) | kraken.com (support downloads; public API) | Exchange terms | — | Read (docs); **candle loader built (B15, `oceanus/loaders/kraken_ohlcvt.py`), real-file check pending** (`VERIFIED_AGAINST_REAL_FILE = False`; the layout is from the support page and has met only synthetic files) | REST OHLC returns a limited recent window: use the files for history. Candle files: no header, `timestamp` (whole seconds), `open, high, low, close, volume, trades` [Likely]. Trade files: timestamp, price, volume, type b/s, order_type, misc, trade_id; SHA256 published. **Data only:** Kraken Derivatives isn't available in Canada (Kraken support, 16 Nov). BUILD_NOTES §4 |
+| **Bitstamp BTC/USD minute set** (`ff137/bitstamp-btcusd-minute-data`; data only) | **Stand-in only**, until a real Kraken file is loaded: the series the pre-build audit used (2023–2024, pre-seal). Loaded as source `bitstamp`, instrument `BTCUSD`, 1m (B15) | Public dataset, through a repository clone or the founder's connected folder (exchange sites are blocked from cloud sessions) | MIT | — | **Loader built (B15, `oceanus/loaders/bitstamp_minute.py`), real-file check pending** (`VERIFIED_AGAINST_REAL_FILE = False`) | The loader's layout (header `timestamp,open,high,low,close,volume`, whole-second timestamps) is [Guessing]: the audit read the set as feather and nothing here has met the real file. Not for costs; not a substitute for Kraken's history in a result that counts |
+| **PostgreSQL** + **psycopg** (its Python driver) | Operational tables, experiment store (Mnemosyne), registry | postgresql.org · PyPI `psycopg[binary]` | PostgreSQL licence (permissive); psycopg and psycopg-binary LGPL-3.0-only [Certain — read, installed package metadata, 1 Dec] | Postgres 16: CI's `postgres:16` service ran 16.16 on 1 Dec [Certain — read, CI log]. psycopg 3.3.9 with psycopg-binary 3.3.9 [Certain — read, `v2/uv.lock`] | **Run** (B09, in CI) | **Used from B09; tests need a local Postgres**, reached through `CHRONOS2_TEST_DSN` as a superuser (default `postgresql://postgres@localhost:5432/postgres`). The tests log in as `chronos_app` and `chronos_owner` too, with no password, so the server must trust local connections, as CI's service does; a server that asks for passwords would need passwords for those two roles as well. The migrations ship in the package (`chronos2/mnemosyne/migrations/` in the wheel, from `v2/migrations/`) and the runner requires an autocommit connection (B09A). No ORM. On the VPS later |
 | **Parquet (pyarrow) + DuckDB** | Processed data store and queries | PyPI `pyarrow`, `duckdb` | Apache-2.0 / MIT | pyarrow ≥ 24 already in v1 | v1 uses pyarrow | — |
@@ -21,7 +22,7 @@ Things we're *not* using yet (with the trigger that would make them useful) live
 | **v2's own environment** (B01, adopted in phase 0) | Runtime: numpy, scipy, pandas, pyarrow. Development only: pytest, ruff, pyyaml | PyPI, pinned in `v2/uv.lock` | numpy BSD-3-Clause (+ bundled 0BSD, MIT, Zlib); scipy BSD-3-Clause; pandas BSD-3-Clause; pyarrow Apache-2.0; pytest MIT; ruff MIT; PyYAML MIT [Certain — read, installed package metadata, 1 Dec] | numpy 2.5.5, scipy 1.18.1, pandas 3.1.1, pyarrow 26.0.1, pytest 9.2.0, ruff 0.17.5, PyYAML 6.0.3, on Python 3.14 [Certain — read, `v2/uv.lock`] | Installed and tested by B01 (CI green on every build since) | Recorded at gate G1 from B01's report. A library added later must be named in its build's spec (`adds_dependencies`) and passes the founder's review; the `plumbing` guard flags any other |
-| **arch** (Kevin Sheppard) | EWMA/GARCH vol baselines; cross-checking our Newey–West and block bootstrap; SPA/StepM/MCS over stored trial returns (V2-D33) | github.com/bashtage/arch · PyPI `arch` | NCSA (permissive) | 8.0.0 (3 Nov) | **Run** (S10) | Matched hand-computed Newey–West exactly; SPA size 4% at 5%. **Trap:** multiple-comparison classes take *losses*; passing returns silently picks the worst variant. BUILD_NOTES §2 |
+| **arch** (Kevin Sheppard) | EWMA/GARCH vol baselines; cross-checking our Newey–West and block bootstrap; SPA/StepM/MCS over stored trial returns (V2-D33) | github.com/bashtage/arch · PyPI `arch` | NCSA (permissive) | 8.0.0 (3 Nov); **9.0.0 installed, test-only, B08** (`oracles` group) | **Run** (S10; B08 cross-checks) | Matched hand-computed Newey–West exactly; B08: equals ours at m = 0, 4, 12 (3e-16 relative), stationary bootstrap within 0.2%; SPA size 4% at 5%. **Trap:** multiple-comparison classes take *losses*; passing returns silently picks the worst variant. BUILD_NOTES §2 |
 | **VectorBT** | Fast counted screening sweeps | PyPI `vectorbt` · github.com/polakowo/vectorbt | Apache-2.0 + Commons Clause (personal use fine, not for sale) | 1.2.0 (repo `c923f74`, 3 Nov) | **Run** (S32: fills, costs, stops, stats, speed, look-ahead) | Every screened variant is a trial (V2-D03). Use only through the screening wrapper (BUILD_NOTES §2): next-open fills, OHLC for stops, `stopmarket` stop exits, our own funding step, explicit `freq`. Its test suite: 1,269 pass, 1 utility test fails |
-| **quantstats** | Argus reports (daily/paper/live tearsheets); second opinion for our Sharpe, Sortino, PSR in known-answer tests | PyPI `quantstats` · github.com/ranaroussi/quantstats | Apache-2.0 | 0.0.86 (repo `d1a214f`) | **Run** (S31: 225/225 tests; formulas exact; HTML offline) | **Always pass `periods`** (365 daily, 8,760 hourly): every function defaults to 252. No DSR. BUILD_NOTES §2 |
+| **quantstats** | Argus reports (daily/paper/live tearsheets); second opinion for our Sharpe, Sortino, PSR in known-answer tests | PyPI `quantstats` · github.com/ranaroussi/quantstats | Apache-2.0 | 0.0.86 (repo `d1a214f`); **0.0.86 installed, test-only, B08** (`oracles` group) | **Run** (S31: 225/225 tests; formulas exact; HTML offline; B08: Sharpe at `periods=365` equals ours exactly) | **Always pass `periods`** (365 daily, 8,760 hourly): every function defaults to 252. No DSR. BUILD_NOTES §2 |
 | **ml4t-backtest** (test oracle only) | Third opinion for the five known-answer fill tests in the spike (V2-D43, locked) | PyPI `ml4t-backtest` · github.com/ml4t/backtest | MIT | 0.2.0 (tag `45becfb`) | **Run** (S33: 3,162 tests; all eight fill checks pass) | Not an engine for us: its live half trades only US stocks through IBKR. Commission/slippage default to none; stop-vs-target on one bar decided by rule order. BUILD_NOTES §5 |
-| **ml4t-diagnostic** (test oracle only) | Second opinion for DSR, White's Reality Check and purged walk-forward in Moirai's known-answer tests | PyPI `ml4t-diagnostic` · github.com/ml4t/diagnostic | MIT | 0.2.1 (tag `166b2a8`) | **Run** (S33: 9,047 tests; size tests) | Its DSR is the 2025 form (ignores skew/kurtosis against 0; table capped at N = 100): label it, never swap it for v1's. RAS only on standardised returns. Its latest version can't be installed with ml4t-live. BUILD_NOTES §2 |
+| **ml4t-diagnostic** (test oracle only) | Second opinion for DSR, White's Reality Check and purged walk-forward in Moirai's known-answer tests | PyPI `ml4t-diagnostic` · github.com/ml4t/diagnostic | MIT | 0.2.1 (tag `166b2a8`); **0.2.1 installed, test-only, B08** (`oracles` group) | **Run** (S33: 9,047 tests; size tests; B08 DSR checks) | Its DSR is the 2025 form (ignores skew/kurtosis against 0; only the shrink factor is capped at N = 100; on raw returns it corrects for lag-1 autocorrelation unless passed `autocorrelation=0.0`): label it, never swap it for v1's. RAS only on standardised returns. Its latest version can't be installed with ml4t-live. BUILD_NOTES §2 |
 | **Kronos** (candle model) | Shadow signal, three roles | github.com/shiyu-coder/Kronos · Hugging Face `NeoQuasar/Kronos-small`, `-base` | MIT [Likely — model card] | — | Listed | Confirm training cutoff and API from the repo before use. Spec `specs/kronos-shadow.md` |
@@ -33,3 +34,3 @@ Things we're *not* using yet (with the trigger that would make them useful) live
 | **Whisper** (local) | Press-conference transcription; Instagram intake on the Mac | github.com/openai/whisper | MIT | — | Used in intake | Already running in `~/chronos-intake` |
-| **tick** | Hawkes fits on recorded trades (parked thesis) | github.com/X-DataInitiative/tick · PyPI `tick` | BSD-3 | 0.8.0.2 (revived Apr–May 2026; macOS arm64 wheels) | **Run** (S10) | **Must also `pip install numpydoc`** or every Hawkes learner crashes. Likelihood fit errors by default; use least squares. Seasonality trap: BUILD_NOTES §8 |
+| **tick** | Hawkes fits on recorded trades (S-ORDERFLOW, V2-D56) | github.com/X-DataInitiative/tick · PyPI `tick` | BSD-3 | 0.8.0.2 (revived Apr–May 2026; macOS arm64 wheels) | **Run** (S10) | **Must also `pip install numpydoc`** or every Hawkes learner crashes. Likelihood fit errors by default; use least squares. Seasonality trap: BUILD_NOTES §8 |
 
@@ -39,10 +40,11 @@ Things we're *not* using yet (with the trigger that would make them useful) live
 |---|---|---|---|
-| Statistics core | `src/chronos/moirai/statistics.py` | v2 stats module | Lo SE, Newey–West, stationary bootstrap, PSR/DSR (floored `SR*`), effective trials, `atropos_years` (= years-to-significance) |
-| Known-answer tests | `tests/statistics/` (Lo 2002, Newey–West 1987, Politis–Romano 1994, PSR/DSR, block p, effective trials) + `chronos_math_probe.py` (28 checks) | v2 test suite | **Add** the mid-rank permutation-tie case (V2-D21) and null tests (a)–(d) |
-| Trial ontology | `src/chronos/run.py` (`run_experiment`, `RunKind` SEARCH/VERIFICATION, `register_search`, `compute_search_n`) | Mnemosyne core | Keep `kind=` explicit everywhere; add per-trial daily return and trade-list storage (V2-D33) |
-| Cost and slippage measurement | `src/chronos/hephaestus/costs.py`, `measure_slippage.py` | Cost-model reference | v1 numbers are Binance-specific (10 bps taker, ~1 bps slippage): **do not reuse the numbers**, only the method |
-| Touchstones + regime generator | `src/chronos/moirai/calibration/touchstones.py`, `generator.py`, `fixtures/` | Acceptance test | T-b, T-d, T-e must still FAIL; T-a2 should PASS once sized by drawdown budget |
-| Null benchmark | `src/chronos/moirai/stages/null_bench.py` | Reference only | **Strict `<` rank at ~line 125: replace with mid-rank.** v2 null recipe differs (CHRONOS_V2 §6) |
-| Search-fragmentation screen | `src/chronos/moirai/stages/eligibility.py` step (f) (`_fragmentation_screen`, `_grid_axes`); sibling matching reused by `stages/plateau.py`; spec `docs/v1-archive/SPEC_MOIRAI.md` §4.0(f); tests `test_eligibility_fragmentation_screen_union_n` and probe G6a | Edge-check warning (V2-D31) | Warn-only; report DSR at the union N. Window from config (90 days in v1) |
-| Holdout seal | `src/chronos/oceanus/seal.py` | Reference for V2-D34 | Additive-only sealing and an access log with reasons. **It doesn't limit looks:** V2-D34 needs a database record per look (instrument + date range + lineage) that refuses overlaps (BUILD_NOTES §2) |
+| Statistics core — ported in B06 | `src/chronos/moirai/statistics.py` | `chronos2.stats.core` | **Ported in B06**: 17 functions, same maths, `atropos_years` renamed `years_to_significance`. Checked against a v1 oracle (`v2/tools/v1_oracle/dump_stats.py` → `stats.json`, 17 functions × 50 seeds). Lo SE, Newey–West, stationary bootstrap, PSR/DSR (floored `SR*`), effective trials |
+| Known-answer tests — probe ported in B07 | `tests/statistics/` (Lo 2002, Newey–West 1987, Politis–Romano 1994, PSR/DSR, block p, effective trials) + `chronos_math_probe.py` (28 checks) | v2 test suite | **Probe ported in B07** as `v2/tests/stats/test_math_probe.py`: the 28 checks, same names, values and tolerances, against `chronos2.stats.core`; v2's values match v1's printed output digit for digit. **The mid-rank permutation-tie case (V2-D21 null test (a)) is in B07** (`test_fp_tie_case.py`). Null tests (b)–(d) come with the null benchmark (B45) |
+| Trial ontology — ported in B10 | `src/chronos/run.py` (`run_experiment`, `RunKind` SEARCH/VERIFICATION, `register_search`, `compute_search_n`) | `chronos2.mnemosyne.ids`, `chronos2.mnemosyne.ontology` (migration `0002_ontology`) | **Ported in B10.** A hypothesis is registered before any trial (grid as `{axis: [values]}`, no string parsing); every trial carries an explicit `kind` (no default) and is registered when it starts, with what happens next in an append-only event table (`started`, then at most one of `completed`/`pruned`/`errored`/`partial`, refused twice by the database). **The N rule: honest N for a hypothesis is the number of distinct SEARCH trials registered under it, whatever happened to them afterwards (pruned and crashed tries count); VERIFICATION trials never count.** Ids from content (`hypothesis_id`, `trial_key`, `trial_id`, `version_id`, code coordinate `{git_commit, lock_hash, engine}`); the note is in none; the same trial filed twice counts once. v1's JSONL records are not imported. Still to come: per-trial daily return and trade-list storage (V2-D33, B11) |
+| Cost and slippage measurement | `src/chronos/hephaestus/costs.py`, `measure_slippage.py` | B16 implements trade pricing and stress in `v2/src/chronos2/costs/` with schedules in `v2/config/venues/`. B17 ported the walk to `v2/src/chronos2/slippage/`. Measuring from the first same-side print keeps slippage net of spread. Adjacent opposite-side trades give a separate tape-only half-spread estimate. Venue numbers await real tapes. | v1 numbers are Binance-specific (10 bps taker, ~1 bps slippage): **do not reuse the numbers**, only the method |
+| Touchstones + regime generator — generator ported in B19 | `src/chronos/moirai/calibration/touchstones.py`, `generator.py`, `fixtures/` | Acceptance test; generator as `chronos2.fixtures.generator` | T-b, T-d, T-e must still FAIL; T-a2 should PASS once sized by drawdown budget. **Generator ported in B19** (`GENERATOR_VERSION` still `"v1"`, same draws in the same order): v2's frames have exactly v1's `snapshot_hash` on the five touchstone frames (T-a1, T-a2, T-b, T-c, T-d; seeds 314, 271, 20260202, 20260303, 20260404) and five extras (`v2/tools/v1_oracle/dump_generator.py`), across v1's numpy 2.5.1 and v2's 2.5.5. Frames stay in memory; nothing is written. **Touchstone definitions pre-registered in B20** (`v2/src/chronos2/fixtures/touchstones/`, founder-owned: six YAML files, v1's T-e returns copied byte for byte, `MANIFEST.json`, a schema that rejects a verdict with no reason); nothing runs except T-e's arithmetic. **Executed in B51** |
+| Null benchmark | `src/chronos/moirai/stages/null_bench.py` | Reference only | **Strict `<` rank at ~line 125: replace with mid-rank.** v2's counter exists from B07: `chronos2.stats.ranks` (`p_upper`, `p_lower`, `percentile_rank`; mid-rank ties, exact float equality), the only place a rank is counted (`tests/test_no_naive_rank.py`). The null itself is B45; v2 null recipe differs (CHRONOS_V2 §6) |
+| Search-fragmentation screen — ported in B18 | `src/chronos/moirai/stages/eligibility.py` step (f) (`_fragmentation_screen`, `_grid_axes`, `parse_grid_geometry`); sibling matching reused by `stages/plateau.py`; spec `docs/v1-archive/SPEC_MOIRAI.md` §4.0(f); tests `test_eligibility_fragmentation_screen_union_n` and probe G6a | Edge-check warning (V2-D31): `chronos2.mnemosyne.lineage`, `chronos2.moirai.fragmentation`; v1's string parser as `chronos2.moirai.legacy_grid` | **Ported in B18**, warn-only. v1 matched on the grid's axis names and the window only; v2's sibling rule has four parts: same strategy class, same axis names, overlapping on every axis (for numbers, value ranges overlap, `max(min_a, min_b) <= min(max_a, max_b)`, compared as numbers; for words, e.g. `mode: ["fast", "slow"]`, the two share at least one value, the founder's answer (a) to B18's halt; an axis that is neither is refused), registered within `fragmentation_window_days` (90, from the protected file) of each other, inclusive. A lineage is a hypothesis with its **direct** siblings; `union_n` counts distinct `trial_key`s among the lineage's SEARCH trials (the same try under two hypotheses counts once). The warning gives DSR at own N and at union N (B06's `dsr`), and lists a chain (siblings of siblings) without counting it (O-14). v1's string parser is kept only to read old descriptions, as strict as v1. Not yet called by anything: the edge check that prints it is B47 |
+| Bar schema and Parquet store — ported in B12 | `src/chronos/oceanus/model.py`, `store.py` | `chronos2.oceanus.schema`, `chronos2.oceanus.store` | **Ported in B12.** `Timeframe`, `BAR_COLUMNS`, `Bar` and the versioned Parquet store as v1; v2 adds `SeriesKey` (instrument, source, asset class, timeframe), one series per folder (each file records its key), refusal of stacked multi-asset frames, and half-open `get_range` that refuses bare dates. `snapshot_hash` gives exactly v1's hash (20 of 20 oracle frames, `v2/tools/v1_oracle/dump_snapshot_hashes.py`), built a column at a time: about 3 s per million one-minute bars against v1's 6 s, on a 2-vCPU cloud machine. The Binance fetch path (`ingest.py`, ccxt) is not ported |
+| Holdout seal — date guard in B14, look ledger in B46 | `src/chronos/oceanus/seal.py`, `access.py` | Reference for V2-D34; `chronos2.oceanus.door` | Additive-only sealing and an access log with reasons. **It doesn't limit looks:** V2-D34 needs a database record per look (instrument + date range + lineage) that refuses overlaps (BUILD_NOTES §2). **Date guard built in B14:** `get_bars` is the one read; it seals by date from the protected file (V2-D38) instead of v1's registry of ranges, refuses any research read ending after the seal, and refuses every sealed look until B46. v1's `FinalEvaluationToken` is not ported. **The look ledger is B46** |
 | Data validation/cleaning policy | `src/chronos/oceanus/validate.py`, `clean.py` | Oceanus reference | Policy: never interpolate gaps; flag outliers; drop only provably impossible rows, reporting each |
````

### `docs/v2/build/BLUEPRINT.md`

By #86, #90, #94, #101, #106, #104, #114, #119, #124, #130, #131, #132, #144, #145, #150, #158, #160, #161, #166, #168, #178, #184, #186, #189, #188, #192, #209, #211, #220, #226.

````diff
diff --git a/docs/v2/build/BLUEPRINT.md b/docs/v2/build/BLUEPRINT.md
index 067bced..10282b6 100644
--- a/docs/v2/build/BLUEPRINT.md
+++ b/docs/v2/build/BLUEPRINT.md
@@ -308,3 +308,3 @@ flowchart TD
 | **Checks (CI)** | GitHub, automatic, on every pull request | Decide pass or fail with no opinion involved | — |
-| **Founder** | You | Approve gates. Decide forks and protected changes. Approve any change to the rules themselves. Clear halts. Take over any build by hand | — (you can do anything; the system never *requires* more than this) |
+| **Founder** | You | Approve gates. Decide level 3 (V2-D57's short list): no workable option; real money or access (spending, accounts, tokens, security, anything live); anything that makes it easier to pass (a loosened test, acceptance check, validation threshold or risk limit, or sealed data opened); replacing the broker, the trading engine or a market; the director's own rules, code, workflows and permissions; gates and `main`. Protected changes stay yours (hard rule 7). Read the gate list at each gate. Approve any change to the rules themselves. Take over any build by hand. *(Before V2-D57 the founder also decided every fork and cleared every halt; level 1 and 2 items now go to the level script and the director once they are built and switched on.)* | — (you can do anything; the system never *requires* more than this) |
 | **Auditor** (gates only) | A session that saw neither the building nor the reviewing | The gate report and the master-doc updates, in a pull request you approve | Change code |
@@ -393,5 +393,5 @@ A build is **halted** (status `halted`, with the reason and the options written
 | A build fails review twice | Two tries means the spec or the approach is wrong, not the typing |
-| A build overruns its size budget (2.7) | The estimate was wrong. Stop, split it, renumber, record it |
+| A build runs out of ticks, or goes over its file cap (2.7). Going over a line cap is not a halt (V2-D54) | The estimate was wrong. Stop, split it, renumber, record it |
 | Tests go red on `v2-build` *(global)* | Something merged that shouldn't have |
-| The builder hits a fork between non-equivalent options, or a conflict with the master doc | Hard rule 9: only the founder decides |
+| The builder hits a fork between non-equivalent options, or a conflict with the master doc | Hard rule 9: the founder decides level 3 and anything unsure whether it is level 3; the director decides the rest (V2-D57), alone only where the result is equally strict or stricter |
 | A change touches a protected value (validation thresholds, risk limits, promotion to live, a seal date) | Hard rule 7: show the diff and wait |
@@ -399,3 +399,3 @@ A build is **halted** (status `halted`, with the reason and the options written
 
-A halt is cleared by the founder, usually with one sentence in a session ("split it as proposed", "take option b"). Nothing proceeds around a halt.
+A halt is cleared by whoever its level names (V2-D57): the founder for level 3, usually with one sentence or `/answer b`; the director for level 2, once it is switched on. A level 3 halt pauses only that build and the builds that need it; everything else carries on.
 
@@ -403,3 +403,3 @@ A halt is cleared by the founder, usually with one sentence in a session ("split
 
-**When a spec is wrong.** The build halts. The correction is made on its own small branch (`spec/…`), which needs your approval because specs are yours; then the build resumes. A builder never fixes its own instructions.
+**When a spec is wrong.** The build halts. The correction is made on its own small branch (`spec/…`); then the build resumes. A builder never fixes its own instructions. Under V2-D57 a spec correction that is not level 3 is the director's to merge, after one review by the other vendor that also answers "does this make it easier for a strategy or a build to pass?" (yes or unsure makes it level 3); a level 3 one, and every spec until the director is switched on, needs your approval.
 
@@ -415,3 +415,3 @@ The past problem (a plan of 5 sessions taking 12–13) has two causes this bluep
 | Tests | ≤ 300 lines | ≤ 600 lines |
-| Files touched | ≤ 8 | ≤ 14 |
+| Files touched (not counting the 3 record files) | ≤ 8 | ≤ 14 |
 | New outside libraries | 0–1 | ≤ 2 |
@@ -421,2 +421,8 @@ The past problem (a plan of 5 sessions taking 12–13) has two causes this bluep
 
+**The three record files don't count toward "Files touched"** *(amended 22 Dec, the founder's decision after the third size halt: B10, B20, B11)*: the build's report (`reports/<id>.md`), its `CHANGELOG.md` section and its status file (`status/<id>.json`). Every build writes the same three, so they say nothing about its size, and counting them left an S build only five files for its work. Everything else a build creates or changes still counts, tests included, and the line caps are unchanged. The report still lists the record files, so the count can be checked.
+
+**Going over a line cap is recorded, not a halt** *(V2-D54, locked 1 Dec; written here 22 Dec, after B10 and B11 halted on it because this section still said otherwise)*: a build over its code or test line cap, while still inside its ticks, carries on. The builder states the figure and the multiple in the report's actuals, and the reviewer checks both and whether the extra lines belong to the build. Running out of ticks still halts, and so does going over the file cap. G2 re-checks this rule.
+
+A build that runs out of ticks halts. The founder may grant more through a spec change: `extra_ticks` on its ladder row (B05W). The size's default stays as above, and the LEDGER records what was used.
+
 These numbers are my estimates of what fits in one unhurried session with room to test [Guessing — to be measured]. That is why:
@@ -431,2 +437,9 @@ Honest count as planned: **54 builds and 6 gates to the end of the acceptance te
 
+**The tier rule (founder, 16 Dec 2026; it decides every spec's `model:` field, and v2-agent-build runs what the field says from B05K on):**
+- **haiku:** small mechanical builds;
+- **sonnet:** normal builds;
+- **opus:** hard ones (statistics, the trial store, safety rules, tricky maths), and every halt answer (B05M's spec amendments).
+
+The routing proposal below (P-24) is kept as history.
+
 The founder's instruction of 17 Nov: use cheaper models wherever they save money or allowance; the privacy of the code is not a concern. Proposal P-24 turns that into this routing. It is a proposal until the founder accepts it, and its saving is measured on build 1 before it becomes the default.
@@ -532,3 +545,3 @@ Nothing third-party enters the code base until the build named here, and never w
 | Kronos model | Shadow signal | After G5, after a baseline exists (V2-D05) | Training cutoff confirmed from the repo first | — |
-| `tick`, OrderflowChart | Parked order-flow thesis | Not scheduled | — | — |
+| `tick`, OrderflowChart | S-ORDERFLOW (V2-D56) | With the futures market, not scheduled | — | — |
 
@@ -564,3 +577,31 @@ B01–B05B are run by hand, with you present, because the loop and its walls don
 |---|---|---|---|---|---|
+| B05D | A build started from the Actions tab: one workflow runs the Opus builder on GitHub and asks Codex to review | S | Opus | you+ (by hand: it changes .github/ and the handbook; added 14 Dec) | G1 |
+| B05E | The agent build workflow, fixed from the B19 trial: the workflow, not the builder, waits for green checks, marks the PR ready and asks Codex | M | Opus | you+ (by hand: it changes .github/, three lock tests' git env and the handbook; added 14 Dec) | B05D |
+| B05F | The agent build workflow, fixed from the B13 run: the builder checks its final tree, a fix-checks mode, merges recorded automatically, the lock always released | M | Opus | you+ (by hand: it changes .github/ and the handbook; added 15 Dec) | B05E |
+| B05G | The continuous loop: each step dispatches the next, a 45-minute heartbeat, one build at a time, the founder notified | M | Opus | you+ (by hand: it changes .github/ and the handbook; added 15 Dec) | B05F |
+| B05H | The loop's merge end: an auto-merge switch (off by default), the record dispatches the next build, the record-merge fixes | M | Opus | you+ (by hand: it changes .github/, rule 6 and the handbook; added 15 Dec) | B05G |
+| B05I | v2-agent-build accepts the loop's own dispatch (allowed_bots: github-actions); the merge gate checks both paths of a rename | S | Opus | you+ (by hand: it changes .github/; added 16 Dec) | B05H |
+| B05J | next_action ignores the loop's own automation jobs when judging v2-build's checks; Postgres pulled from ECR Public | S | Opus | you+ (by hand: it changes .github/ and v2/tools/loop; added 16 Dec) | B05I |
+| B05K | v2-agent-build runs the model the spec names; a plain step brings the build branch up to date with v2-build before every round | M | Opus | you+ (by hand: it changes .github/ and v2/tools/loop; added 16 Dec) | B05J |
+| B05M | A halt reaches the founder as a short plain notice with lettered options; '/answer <letter>' on the pull request clears it, through a spec amendment when the option needs one | M | Opus | you+ (by hand: it changes .github/, v2/tools/loop and the handbook; added 16 Dec) | B05K |
+| B05N | The loop re-dispatches a merge record that never happened (Codex P2 on #95) | S | Opus | you+ (by hand: it changes .github/ and v2/tools/loop; added 16 Dec) | B05M |
+| B05L | Two builders on the ladder: a build is Claude's or Codex's, one in flight each, and the reviewer is always the other vendor | M | Opus | you+ (by hand: it changes v2/tools/loop; added 16 Dec) | B05N |
+| B05P | A Claude review mode for Codex-built pull requests: findings posted as a review with severity tags, read by the chain; the review's model follows the build's size | M | Opus | you+ (by hand: it changes .github/ and v2/tools/loop; added 16 Dec) | B05L |
+| B05Q | Codex builds on the VPS: a plain runner does every git step, Codex (ChatGPT sign-in, no API key) only writes code, and never sees a GitHub credential | M | Opus | you+ (by hand: it adds AGENTS.md and v2/tools/loop files, and needs you on the VPS; added 16 Dec) | B05P |
+| B05R | The merge-record retry waits an hour after the merge and reads the live status, so it never duplicates a record that just landed; the Claude review's mutation evidence moves to its summary | S | Opus | you+ (by hand: it changes v2/tools/loop and .github/; added 17 Dec, amended 21 Dec) | B05N |
+| B05S | The earlier-tests job takes v2/tools/loop from the pull request when the spec lets it edit a loop test, and runs in a git repository | S | Opus | you+ (by hand: it changes v2/tools/guards; added 20 Dec) | B05L |
+| B05T | The Codex runner runs Codex's code only as a third user with no token, no ChatGPT sign-in and no access to the repository: tests, ruff and dependency installs, in a throwaway copy | M | Opus | you+ (by hand: it changes v2/tools/loop and the VPS setup; added 21 Dec) | B05Q |
+| B05U | A commit-msg hook in v2-agent-build keeps the session's Chronos-Role line in the commit's final trailer block, so a halt commit with a co-author line passes the roles guard | S | Opus | you+ (by hand: it changes .github/ and v2/tools/loop; added 21 Dec) | B05K |
+| B05W | A 'Review:' halt answer sends the build to review without a tick, the first round after any answer is never stopped by the tick limit, a ticks halt's 'one more tick' answer can be written, and every halt's options carry the prefix the loop acts on | M | Opus | you+ (by hand: it changes v2/tools/loop and .github/; added 21 Dec) | B05M |
+| B05V | The loop's tests that work inside bare repositories allow it themselves, so they pass where git sets safe.bareRepository=explicit | M | Opus | you+ (by hand: the loop's own tests; added 21 Dec) | B05R |
+| B05X | chronos-test runs the archive as a one-commit git repository of its own, and the VPS setup gives other users no access to the runner's folder, checked as the tester | S | Opus | you+ (by hand: it changes v2/tools/loop/vps and the VPS setup; added 21 Dec) | B05T |
+| B05Y | Codex's sandbox works on the VPS: the runner pins exec's approval policy and network, checks the sandbox starts before it claims anything, and the HANDBOOK installs bubblewrap with Ubuntu's profile for it | S | Opus | you+ (by hand: it changes v2/tools/loop and the VPS setup; added 22 Dec) | B05X |
+| B05O | The builders' and reviewer's instructions follow V2-D54: going over a line cap inside the tick budget is stated in the report and checked in review, not a halt | S | Opus | you+ (by hand: it changes the builders' own instructions; added 23 Dec) | B05W |
+| B05Z | The Codex service fetches every branch before each run; COMPONENTS.md and BUILD_NOTES.md no longer stop the two builders running side by side; a finished Codex build with a CHANGELOG-only conflict is brought up to date by itself | S | Opus | you+ (by hand: it changes v2/tools/loop and the VPS setup; added 23 Dec) | B05Y |
+| B04A | Nothing waits without a reason: every ready item handled on each wake-up, the loop woken by events, a merge by the loop wakes what the founder's merge would, the level script and level 1 (V2-D57) | M | Opus | you+ (by hand: it changes the loop and its workflows; added 24 Dec, V2-D57) | B05Z |
+| B04B | The director (V2-D57): the latest Opus decides level 2 in its own lane, picks the strictest workable option, makes small spec corrections in every mode, retries each halt a different way, sets a stuck build aside, keeps the gate list, alerts the founder at once for level 3 and for a result that undermines the plan, once a day for the rest, every alert also saved as data; off by default, and it must pass its exam first | M | Opus | you+ (by hand: it changes the loop and its workflows; added 24 Dec, V2-D57) | B04A |
+| B04C | Spec drafting (V2-D57), behind the founder's SPEC_DRAFTING switch (off, review, auto): off alerts when a builder has fewer than 3 specced builds ahead; review drafts with Opus, checks, one Codex review and the founder's approval; auto merges what is not level 3; never past the next gate, never over the founder's own spec | M | Opus | you+ (by hand: it changes the loop and its workflows; added 24 Dec, V2-D57) | B04B |
+| B04D | CI uses the runner's own PostgreSQL 16 instead of pulling an image from a public registry on every run (the 26–27 Dec outage) | S | Opus | you+ (by hand: it changes three workflows; added 27 Dec) | B04A |
 | B06 | Statistics I: the ported core, its known-answer tests, the v1 oracle | M | Opus | loop | G1 |
+| B06A | The oracle check reads B06's text-encoded floats as numbers, under B19's tolerance | S | Opus | you+ (by hand: the founder's instruction, 15 Dec; added 15 Dec) | B06 |
 | B07 | Statistics II: the 28-check probe as tests, mid-rank counters, the floating-point tie case | M | Opus | loop | B06 |
@@ -568,2 +609,3 @@ B01–B05B are run by hand, with you present, because the loop and its walls don
 | B09 | Trial store I: Postgres harness, migrations, append-only, audit | M | Opus | loop (you approve its pull request: it adds a library) | G1 |
+| B09A | The migration runner refuses a missing or empty folder, ships its SQL in the package, and requires autocommit | S | Opus | loop (you approve its pull request: it changes `v2/pyproject.toml`) | B09 |
 | B10 | Trial store II: ids, code coordinate, hypotheses, SEARCH/VERIFICATION, honest N | M | Opus | loop | B09 |
@@ -573,4 +615,4 @@ B01–B05B are run by hand, with you present, because the loop and its walls don
 | B14 | Data III: the data door, seal guard, footprints | M | Opus | loop | B11, B13 |
-| B15 | Data IV: file loaders (Kraken candles, Bitstamp minute set) | S | Opus | loop | B14 |
-| B16 | Costs: venue fee schedules, cost components, 2× and adverse-funding stress | M | Opus | loop | B11 |
+| B15 | Data IV: file loaders (Kraken candles, Bitstamp minute set) | S | Sonnet | loop | B14 |
+| B16 | Costs: venue fee schedules, cost components, 2× and adverse-funding stress | M | Sonnet | loop | B11 |
 | B17 | Slippage and spread measurement method | S | Opus | loop | B16 |
@@ -578,5 +620,5 @@ B01–B05B are run by hand, with you present, because the loop and its walls don
 | B19 | Synthetic world generator | S | Opus | loop | B12 |
-| B20 | Touchstones as pre-registered fixtures (written down, not run) | M | Opus | loop (you approve its pull request) | B06, B19 |
-| B21 | Costs vs typical price moves by holding time (P-12) | S | Opus | loop | B15, B16 |
-| B22 | Sabotage harness: break the code on purpose, count what the tests miss | S | Opus | loop | B08 |
+| B20 | Touchstones as pre-registered fixtures (written down, not run) | M | Sonnet | loop (you approve its pull request) | B06, B19 |
+| B21 | Costs vs typical price moves by holding time (P-12) | S | Sonnet | loop | B15, B16 |
+| B22 | Sabotage harness: break the code on purpose, count what the tests miss | S | Sonnet | loop | B08 |
 | **G2** | **Foundations audit.** v1-vs-v2 parity table, sabotage run, blind re-derivation, doc sync, re-size | — | Opus | gate | B06–B22 |
@@ -589,11 +631,11 @@ Three chains start independently here (statistics B06→B08, trial store B09→B
 |---|---|---|---|---|---|
-| B23 | Spike prep: pinned NautilusTrader, data in, the v1 test strategy re-implemented | M | Opus | loop | G2 |
+| B23 | Spike prep: pinned NautilusTrader, data in, the v1 test strategy re-implemented | M | Sonnet | loop | G2 |
 | B24 | Criterion (a): match v1's engine; five fill tests on two engines | M | Opus | loop | B23 |
-| B25 | Criterion (b): our cost model plugged into the engine | S | Opus | loop | B24 |
-| B26 | IBKR paper hookup on the Mac; find the nano contract | S | Opus | you+ (your accounts, your Mac) | B23 |
-| B27 | Criterion (e): paper-trade nano both ways; funding, fees, nano contract bars | M | Opus | you+ | B26 |
+| B25 | Criterion (b): our cost model plugged into the engine | S | Sonnet | loop | B24 |
+| B26 | IBKR paper hookup on the Mac; find the nano contract | S | Sonnet | you+ (your accounts, your Mac) | B23 |
+| B27 | Criterion (e): paper-trade nano both ways; funding, fees, nano contract bars | M | Sonnet | you+ | B26 |
 | B28 | Criterion (f): broker refuses an oversize order; a second connection can flatten | S | Opus | you+ | B27 |
-| B29 | Criterion (d): two strategies, two venues, one node | S | Opus | you+ | B27 |
-| B30 | Criterion (c): several days unattended, across a Monday re-login | S | Opus | you+ (calendar time) | B28, B29 |
-| B31 | Spike report | S | Opus | loop | B24, B25, B30 |
+| B29 | Criterion (d): two strategies, two venues, one node | S | Sonnet | you+ | B27 |
+| B30 | Criterion (c): several days unattended, across a Monday re-login | S | Sonnet | you+ (calendar time) | B28, B29 |
+| B31 | Spike report | S | Sonnet | loop | B24, B25, B30 |
 | **G3** | **Engine decision** (V2-D04 becomes final, or is re-argued) | — | Opus | gate | B31 |
@@ -604,12 +646,12 @@ Three chains start independently here (statistics B06→B08, trial store B09→B
 |---|---|---|---|---|---|
-| B32 | Server up: hardening, Postgres, backups, UTC | M | Opus | you+ (you pay and click; Claude drives) | G3 |
+| B32 | Server up: hardening, Postgres, backups, UTC | M | Sonnet | you+ (you pay and click; Claude drives) | G3 |
 | B33 | Budget guard for paid APIs (V2-D41) | M | Opus | loop | G3 |
-| B34 | Collector frame: schedule, raw files and hashes, gap rows, alerts | M | Opus | loop | B32 |
-| B35 | Kraken trade recorder (V2-D26) | M | Opus | loop | B34 |
-| B36 | Kraken bulk trade files; side check against the recorder | M | Opus | you+ (one real file from you) | B35 |
-| B37 | News catalog import (AGPL licence), headline recorder | M | Opus | loop | B34 |
-| B38 | GDELT collector | S | Opus | loop | B34 |
-| B39 | Grok/X collector, both scorers logged | M | Opus | you+ (API keys) | B33, B37 |
-| B40 | Macro actuals with release times | S | Opus | loop | B34 |
-| B41 | IBKR spread snapshots (IB Gateway on the server) | M | Opus | you+ | B34 |
+| B34 | Collector frame: schedule, raw files and hashes, gap rows, alerts | M | Sonnet | loop | B32 |
+| B35 | Kraken trade recorder (V2-D26) | M | Sonnet | loop | B34 |
+| B36 | Kraken bulk trade files; side check against the recorder | M | Sonnet | you+ (one real file from you) | B35 |
+| B37 | News catalog import (AGPL licence), headline recorder | M | Sonnet | loop | B34 |
+| B38 | GDELT collector | S | Haiku | loop | B34 |
+| B39 | Grok/X collector, both scorers logged | M | Sonnet | you+ (API keys) | B33, B37 |
+| B40 | Macro actuals with release times | S | Sonnet | loop | B34 |
+| B41 | IBKR spread snapshots (IB Gateway on the server) | M | Sonnet | you+ | B34 |
 | **G4** | **Collection audit:** a week unattended, gap report, spend report | — | Opus | gate | B35–B41 |
@@ -620,3 +662,3 @@ Three chains start independently here (statistics B06→B08, trial store B09→B
 |---|---|---|---|---|---|
-| B42 | Load the full Kraken 1-minute history; real-file check of the loader | S | Opus | you+ (you download the files) | G2 |
+| B42 | Load the full Kraken 1-minute history; real-file check of the loader | S | Haiku | you+ (you download the files) | G2 |
 | B43 | Screening wrapper: five fixes, every variant a counted trial | M | Opus | loop | G2 |
@@ -629,6 +671,6 @@ Three chains start independently here (statistics B06→B08, trial store B09→B
 | B50 | Sizing v0: drawdown budget, ruin formula, bootstrap check | M | Opus | loop | G2 |
-| B51 | Run the touchstones against their pre-registered verdicts | M | Opus | loop | G3, B44, B48, B50 |
+| B51 | Run the touchstones against their pre-registered verdicts | M | Sonnet | loop | G3, B44, B48, B50 |
 | B52 | Planted-edge calibration: write the criteria (before running) | S | Opus | you+ (you approve the criteria) | B48 |
 | B53 | Planted-edge calibration: run it, pick the rule by the written criteria | M | Opus | loop (long compute) | B51, B52 |
-| B54 | Acceptance report | S | Opus | loop | B49, B53 |
+| B54 | Acceptance report | S | Sonnet | loop | B49, B53 |
 | **G5** | **Acceptance test passed** → V2-D08 stops being conditional. Blind re-derivation required | — | Opus | gate (protected) | B42, B54 |
@@ -700,3 +742,3 @@ Approving a gate is two clicks on GitHub, on two pull requests the loop opens fo
 | 10 | **L4 tiny live → L5** | Founder, O-7 answered | — |
-| — | FX and equities unpark | Crypto at L3 | — |
+| — | Futures beyond crypto open, with S-ORDERFLOW; FX after them (V2-D55, V2-D56) | Crypto at L3 | — |
````

### `docs/v2/build/BUILD_CARDS.md`

By #194.

````diff
diff --git a/docs/v2/build/BUILD_CARDS.md b/docs/v2/build/BUILD_CARDS.md
index 4097fd9..2542af7 100644
--- a/docs/v2/build/BUILD_CARDS.md
+++ b/docs/v2/build/BUILD_CARDS.md
@@ -68,2 +68,4 @@ The founder decides: NautilusTrader final (V2-D04 unconditional), or re-argue. T
 - **Check:** a restore of last night's backup onto a scratch database passes `audit()` (B09).
+- **Known item, deferred here from B11** *(Codex P2 on #174; the founder, 23 Dec)*: `v2/src/chronos2/core/protected.py` finds `config/protected/validation.yaml` through `Path(__file__).parents[3]`. That works only when Chronos runs from the source tree. Installed as a wheel, the path points into the interpreter's `lib/python3.x` folder and `load_validation()` raises `FileNotFoundError`, so the protected-value loader and the seal audit stop working. B32 decides how the server runs Chronos and makes the loader find the file.
+  - **Constraint: no second copy of protected values.** The repo's `config/protected/` files stay the only copy. Not bundled into the wheel as package data, not copied to `/etc` or anywhere else. Ways that fit: run from the checked-out repo, or name the repo's file by an explicit path setting that the loader checks and refuses to run without.
````

### `docs/v2/build/HANDBOOK.md`

By #87, #91, #95, #97, #108, #112, #128, #152, #165, #169, #180, #198, #209, #217.

````diff
diff --git a/docs/v2/build/HANDBOOK.md b/docs/v2/build/HANDBOOK.md
index 9a5a558..f6eb670 100644
--- a/docs/v2/build/HANDBOOK.md
+++ b/docs/v2/build/HANDBOOK.md
@@ -20,4 +20,5 @@ Facts are tagged: [Certain] = verified · [Likely] · [Guessing]. Sources are at
 | Approve a **gate** (end of each phase) | 6 times to the end of the acceptance test | 2–15 minutes each, two clicks on GitHub |
-| Approve a **rule change** (a corrected spec, a new library, the touchstones, a protected value) | Occasionally | One click after reading a short summary |
-| Answer a **halt** (a fork, a protected value, a build that needs splitting) | Sometimes | Usually one sentence |
+| Approve a **rule change** (a new library, the touchstones, a protected value, a level 3 spec) | Occasionally | One click after reading a short summary |
+| Answer a **level 3 halt** (V2-D57: no workable option; real money or access; anything that makes it easier to pass or opens sealed data; replacing the broker, engine or a market; the director's own rules; gates and `main`). Other halts go to the director once it is switched on | Sometimes | One letter: the alert carries the director's recommendation |
+| Read the **gate list** (V2-D57): the director's level 2 decisions on statistics, costs, validation, risk and architecture, each with why, the alternatives and how to undo it | At each gate | 5–15 minutes |
 | The **engine spike** (your broker account, your Mac) | Once, about a week of calendar time | A few short sessions |
@@ -28,3 +29,3 @@ Facts are tagged: [Certain] = verified · [Likely] · [Guessing]. Sources are at
 2. The session that writes code never grades it.
-3. If the loop is unsure, it stops. A stopped loop costs nothing. A loop that guessed costs weeks.
+3. If the loop is unsure, it treats the item as yours (level 3, V2-D57) and keeps the rest moving. A paused build costs little. A loop that guessed costs weeks.
 
@@ -80,3 +81,3 @@ Build 5 needs about 45 minutes of you clicking in GitHub and Claude settings; th
 - Don't chat with Claude about other things on a day you want a build to finish: chats and builds share one allowance on Pro [Certain].
-- When a build halts with a question, answer in one sentence in a new chat ("For B03: take option b"). That is the whole job.
+- When a build halts with a question, reply `/answer a` (or b, c) on its pull request, under the halt notice. That is the whole job (B05M). If the option you chose changes the spec, a spec pull request comes back for you to merge, and merging it lets the build carry on.
 
@@ -164,2 +165,73 @@ The GitHub mobile app shows pull requests, reports and the diagrams. You never n
 
+**Start one build from the Actions tab (B05D).** This runs a single build on GitHub's machines, with no session open on your Mac.
+1. On GitHub, open the `chronos` repository → **Actions** → **v2-agent-build** (left-hand list) → **Run workflow**.
+2. Leave the branch as `v2-build`. In **build**, type the build's id as on the ladder, such as `B19`, or leave it empty to build whatever the loop would start next (B05G), leave **mode** as `build`, then press the green **Run workflow** button.
+3. The Opus builder works under the same rules as any build. It opens a draft pull request into `v2-build` from `claude/<id>`, works step by step, and stops after its last push. **Before that last push it runs ruff and the full v2 suite on the final tree** and fixes anything red (B05F), and its report shows both results. **Then the workflow, not the builder, waits for the pull request's checks** (at most 20 minutes):
+   - **All green:** it marks the pull request ready (with the workflow's own token, B05G) and comments `@codex review` on it, as the owner of the `CODEX_TRIGGER_TOKEN` secret, so Codex reviews it.
+   - **A check fails, or they don't finish in time:** the pull request stays a draft, gets one comment naming what failed with a link to the run, and the run shows red. Codex isn't asked.
+
+   **Nothing merges without you.** The builder gets 60 minutes and the whole run 90; only one runs at a time, and a second one waits.
+4. A run refuses a build id it doesn't recognise (anything other than `B`, digits and an optional capital letter, with a spec file) and does nothing.
+5. **What the builder hit:** the run's log doesn't show the session (the repository is public, so neither are its logs). It does show how many tool calls were refused ("permission_denials_count"). The builder's report lists each one under "Permission denials", so the two should agree.
+
+**Fix a round of Codex findings (B05E).** Run workflow with the build id and **mode** `fix-review`.
+- **What it fixes:** only Codex's open **P0 and P1** findings on that build's pull request (unresolved threads Codex opened). Nothing else, and nothing of lower severity.
+- **It needs:** exactly one open pull request from `claude/<id>`, with the build's status `needs_review` or `changes_requested`. With no open P0/P1 findings, it says so and does nothing.
+- **It costs a tick.** The builder counts it as a review round. If the build's ticks are already used up, it halts for you instead of fixing anything.
+- **Afterwards,** the same check wait as above. In this mode a pull request whose checks fail is turned back into a draft.
+
+**Fix the failing checks on a pull request (B05F).** Run workflow with the build id and **mode** `fix-checks`.
+- **What it fixes:** only the checks that failed on the pull request's latest commit. The workflow collects their names and the failing lines of their logs and hands them to the builder. The builder may change a test file only for lint, formatting or imports, never what a test checks.
+- **It needs:** exactly one open pull request from `claude/<id>`, with the build's status `needs_review`, and its checks finished. With checks still running it does nothing; with none failing it says so and does nothing.
+- **It costs a tick,** counted as a review round. If the build's ticks are already used up, it halts for you instead of fixing anything.
+- **Afterwards,** the same check wait as above. A pull request whose checks still fail is turned back into a draft.
+
+**The lock is released at the end of every run (B05F),** whether it succeeded, failed or was cancelled: the last step releases the build's lock if this run still holds it. Only a run started before B05F can leave a lock behind. That lock frees itself after 3 hours, or you can take it over sooner with `Lock.take_over`.
+
+**After you merge a build (B05F).** You don't need to record it. The **v2-record-merge** workflow opens `doc/<id>-merged`, which sets the build's status to `merged` and fills its "Merged (UTC)" cell in `LEDGER.md`. It waits for that pull request's checks and merges it itself, but only if all of these hold:
+- the branch is the one it created;
+- it changes exactly those two things;
+- every required check passed.
+
+Otherwise it comments why on that pull request and leaves it for you. With a `chronos-halt` issue open it does nothing, and the merge is recorded by hand (builder rule 6).
+
+**Every spec pull request that adds a ladder entry also adds that build's empty row to `LEDGER.md`,** so v2-record-merge can record its merge: it only fills the "Merged (UTC)" cell of a row that already exists, and with no row it records nothing (B05F's own merge, 15 Dec).
+
+**Stop it:** open an issue labelled `chronos-halt`, the same emergency stop as above. While it is open, every run of this workflow ends at its first step and does nothing. Close the issue to allow runs again. A run already working when you open the issue carries on; to stop that one, go to **Actions** → the run → **Cancel workflow run**. The daily schedule is in the file but switched off; switching it on is a change to `.github/`, which needs your review.
+
+**The continuous loop (B05G).** You don't have to start anything. The **v2-loop** workflow runs `v2/tools/loop/chain.py` and does the one thing it says:
+- **What wakes it:**
+  - a build run, a check run or the guards finishing on a `claude/` branch;
+  - a Codex review comment, when Codex posts or finishes one;
+  - a heartbeat at :00 and :45 every hour, in case something was missed.
+- **What it does, in this order:**
+  - **a red check:** it starts `fix-checks`;
+  - **an open Codex P0/P1:** it starts `fix-review`;
+  - **all green and Codex clean:** it labels the pull request `ready-to-merge` and tells you, or merges it if the auto-merge switch is on (below);
+  - **Codex not asked about the latest commit:** it asks;
+  - **no build pull request open:** it starts the next build the ladder allows.
+  - **Before it asks Codex, labels or merges,** it marks the pull request ready, in case a build run left it a draft (B05H).
+- **Only one build runs at a time.** It does nothing while a build run is going, and nothing new starts while a build pull request is still waiting on checks or Codex.
+- **It tells you, by a comment that @-mentions you from `github-actions[bot]`, never from your account:**
+  - **ready to merge;**
+  - **a build halted;**
+  - **a build used all its ticks:** the loop then stops working on that build only;
+  - **a loop step failed:** on the issue labelled `chronos-loop`.
+  - You get each notice once per commit.
+- **It doesn't merge unless you turn the switch on.** Merging stays yours by default.
+- **After a merge is recorded,** the record workflow wakes the loop, so the next build starts at once instead of at the next heartbeat (B05H).
+
+**The auto-merge switch (B05H). Off unless you turn it on.**
+- **Turn it on:** in the repository's Settings → Secrets and variables → Actions → **Variables**, add `AUTO_MERGE` with the value `on`, exactly. Any other value, or no variable, is off.
+- **Turn it off:** delete the variable, or set it to anything else. The next loop run reads it fresh.
+- **When it's on,** the loop squash-merges a build's pull request itself only if **all four** hold for the latest commit:
+  1. all five required checks passed;
+  2. Codex finished a review **of that commit** and left **no** inline comment on it, of any severity;
+  3. the build is size S or M on the ladder;
+  4. it changes **no path you own** in `.github/CODEOWNERS` (workflows, the ladder, specs, `pyproject.toml`, `CLAUDE.md`, the touchstones…). If the file list can't be read, that counts as touching one.
+- **Otherwise** it labels `ready-to-merge` as before, and the notice says which of the four failed.
+- **After merging,** it starts the record workflow (a merge made by a workflow starts no other workflow by itself) and tells you "merged automatically", with the commit.
+- **Stopping the loop** (`chronos-halt`) stops this too.
+- **Stop it** the usual way: open an issue labelled `chronos-halt`. Every loop run, the heartbeat included, then does nothing until you close it.
+
 **While the loop doesn't exist yet (builds 1–5),** see §1A.
@@ -168,5 +240,189 @@ The GitHub mobile app shows pull requests, reports and the diagrams. You never n
 
+## 2A. Codex on the VPS (B05Q)
+
+Codex builds the rungs marked `builder: codex` on the ladder, on the VPS, signed in with your ChatGPT plan. There is no API key and no paid credits. A plain runner (`v2/tools/loop/codex_runner.py`) does every git step as the user `chronos-runner`, which holds the push token. Codex runs as `chronos-agent` with no token, no network and a read-only `.git`, and it only writes files. Codex's code (its tests, ruff, its dependencies) runs only as a third user, `chronos-tester`, which holds nothing worth stealing: no token, no ChatGPT sign-in, no access to the repository (B05T). Claude reviews every Codex-built pull request (B05P).
+
+**Set it up once, in this order.** Run these yourself on the VPS. Nothing here asks you for the token, prints it or reads the file back.
+
+1. **Install Node, git, the Codex CLI, uv, the GitHub CLI, and bubblewrap with Ubuntu's profile for it:**
+   ```
+   curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash -
+   sudo apt-get install -y nodejs git bubblewrap apparmor-profiles apparmor-utils
+   sudo install -m 0644 /usr/share/apparmor/extra-profiles/bwrap-userns-restrict /etc/apparmor.d/bwrap-userns-restrict
+   sudo apparmor_parser -r /etc/apparmor.d/bwrap-userns-restrict
+   sudo npm install -g @openai/codex
+   curl -LsSf https://astral.sh/uv/install.sh | sudo env UV_INSTALL_DIR=/usr/local/bin sh
+   sudo mkdir -p -m 755 /etc/apt/keyrings
+   wget -qO- https://cli.github.com/packages/githubcli-archive-keyring.gpg | sudo tee /etc/apt/keyrings/githubcli-archive-keyring.gpg > /dev/null
+   sudo chmod go+r /etc/apt/keyrings/githubcli-archive-keyring.gpg
+   echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" | sudo tee /etc/apt/sources.list.d/github-cli.list > /dev/null
+   sudo apt-get update && sudo apt-get install -y gh
+   codex --version && uv --version && gh --version
+   ```
+   Codex runs each command it chooses inside bubblewrap (`bwrap`), with no network. Ubuntu 24.04 blocks the user namespace that needs, so without the profile every command fails with `bwrap: loopback: Failed RTM_NEWADDR` (B05Y; B22's first round on 22 Dec). The profile lets only `/usr/bin/bwrap` set the sandbox up; what runs inside it gets no privileges, and the restriction stays on for everything else. On Ubuntu 25.04 and later the profile ships already loaded.
+2. **Create the three users, the runner and Codex's shared group, and the working folder:**
+   ```
+   sudo groupadd --system chronos-codex
+   sudo useradd --system --create-home --home-dir /var/lib/chronos-codex --shell /usr/sbin/nologin --gid chronos-codex chronos-runner
+   sudo -u chronos-runner install -d -m 700 /var/lib/chronos-codex/.config
+   sudo useradd --create-home --shell /bin/bash -G chronos-codex chronos-agent
+   sudo chmod 2770 /var/lib/chronos-codex
+   sudo -u chronos-runner git clone -q -b v2-build https://github.com/vedantgautam1/chronos.git /var/lib/chronos-codex/repo
+   sudo -u chronos-runner git -C /var/lib/chronos-codex/repo config core.sharedRepository group
+   sudo -u chronos-runner git -C /var/lib/chronos-codex/repo config credential.helper '!gh auth git-credential'
+   sudo chmod -R g+rwX /var/lib/chronos-codex/repo
+   sudo chmod -R o-rwx /var/lib/chronos-codex/repo
+   sudo find /var/lib/chronos-codex/repo -type d -exec chmod g+s {} +
+   sudo -u chronos-agent git config --global --add safe.directory /var/lib/chronos-codex/repo
+   sudo useradd --system --create-home --home-dir /var/lib/chronos-tester --shell /usr/sbin/nologin chronos-tester
+   sudo chmod 700 /var/lib/chronos-tester
+   ```
+   `chronos-tester` is not in `chronos-codex`, and other users get no access to the folder (B05X), so it can't read or write the repository.
+3. **The sudo rule and the test script.** `chronos-runner` may run only `codex` as `chronos-agent`, and only `/usr/local/bin/chronos-test` as `chronos-tester`, each with a clean environment. The script is installed root-owned from v2-build, so a Codex branch can't change it:
+   ```
+   sudo install -o root -g root -m 755 /var/lib/chronos-codex/repo/v2/tools/loop/vps/chronos-test.sh /usr/local/bin/chronos-test
+   printf 'Defaults:chronos-runner env_reset\nchronos-runner ALL=(chronos-agent) NOPASSWD: %s\nchronos-runner ALL=(chronos-tester) NOPASSWD: /usr/local/bin/chronos-test\n' "$(command -v codex)" | sudo tee /etc/sudoers.d/chronos-codex > /dev/null
+   sudo chmod 440 /etc/sudoers.d/chronos-codex
+   sudo visudo -cf /etc/sudoers.d/chronos-codex
+   ```
+   If a later build changes `chronos-test.sh`, run the `install` line again.
+
+   **Check that the tester can reach nothing of the runner's or Codex's** (B05X). Each of these four lines must fail with "Permission denied":
+   ```
+   sudo -u chronos-tester ls /var/lib/chronos-codex
+   sudo -u chronos-tester cat /var/lib/chronos-codex/repo/.git/config
+   sudo -u chronos-tester ls /home/chronos-agent/.codex
+   sudo -u chronos-tester ls /var/lib/chronos-status-export
+   ```
+   If the third one lists files, run `sudo chmod 700 /home/chronos-agent` and try again. If the fourth (v1's status export) lists files, change nothing and tell Claude. This last line must print nothing, which shows no token is stored in the runner's git config (`gh` hands it to git at push time):
+   ```
+   sudo grep -nE 'github_pat_|ghp_|x-access-token' /var/lib/chronos-codex/repo/.git/config
+   ```
+4. **Sign Codex in with your ChatGPT account:** open the link it prints, on any device.
+   ```
+   sudo -u chronos-agent -i codex login --device-auth
+   sudo -u chronos-agent -i codex login status
+   ```
+   The second line must say `Logged in using ChatGPT`. If it mentions an API key, the runner refuses to work.
+
+   Then close Codex's folder to everyone else, and set exec mode's approvals off and the network off (B05Y). Exec mode can't answer an approval request, so with approvals off a command that fails in the sandbox just fails and nothing runs outside it. The runner pins the same settings in its command too:
+   ```
+   sudo chmod 700 /home/chronos-agent/.codex
+   sudo -u chronos-agent sh -c 'umask 077; printf "%s\n" "approval_policy = \"never\"" "sandbox_mode = \"workspace-write\"" "" "[sandbox_workspace_write]" "network_access = false" > /home/chronos-agent/.codex/config.toml'
+   sudo -H -u chronos-agent sh -c 'cd /tmp && codex sandbox -- sh -c "echo inside-ok"'
+   sudo -H -u chronos-agent sh -c 'cd /tmp && codex sandbox -- sh -c "getent hosts github.com || echo no-network"'
+   ```
+   The third line must print `inside-ok` and the fourth `no-network`. If either prints `bwrap: loopback`, step 1's profile isn't loaded. (Codex 0.179's `codex sandbox` takes the command directly, with no `linux` word.)
+5. **The push token.** On GitHub go to Settings → Developer settings → Fine-grained tokens → Generate new token.
+   - **Repository access:** only `vedantgautam1/chronos`.
+   - **Permissions:** Contents read and write, Pull requests read and write, Issues read-only. Metadata read-only is added by itself. Nothing else.
+
+   Then create the file and paste the token into it yourself, in place of `REPLACE_ME`:
+   ```
+   sudo install -m 600 -o root -g root /dev/null /etc/chronos-codex.env
+   echo 'GH_TOKEN=REPLACE_ME' | sudo tee /etc/chronos-codex.env > /dev/null
+   sudo nano /etc/chronos-codex.env
+   ```
+6. **Install the units, check them, and make one test run.** First open a `chronos-halt` issue on GitHub, so the test run does nothing even if a Codex rung is ready. The first line makes the runner's venv, which the unit check looks for; it installs only what v2-build's `uv.lock` pins, and the service redoes it every run:
+   ```
+   sudo -H -u chronos-runner sh -c 'umask 0007; cd /var/lib/chronos-codex/repo && git checkout -q v2-build && uv sync -q --frozen --all-groups --directory v2'
+   sudo cp /var/lib/chronos-codex/repo/v2/tools/loop/vps/chronos-codex.service /var/lib/chronos-codex/repo/v2/tools/loop/vps/chronos-codex.timer /etc/systemd/system/
+   sudo systemd-analyze verify /etc/systemd/system/chronos-codex.service /etc/systemd/system/chronos-codex.timer
+   sudo systemctl daemon-reload
+   sudo systemctl start chronos-codex.service
+   journalctl -u chronos-codex -n 40 --no-pager
+   ```
+   The log must end `The emergency stop is in force: no round.`, and nothing else happens. Keep the `chronos-halt` issue open through step 7.
+
+   The unit fetches every branch before each run, not only v2-build (B05Z): the loop reads each build's status file and each lock from the runner's copies of those branches, and a copy the runner doesn't fetch goes stale.
+
+   **Replacing the 23 Dec drop-in** (once B05Z has merged). On 23 Dec the fetch of every branch was added by hand, as a drop-in. The unit now has it, so copy the unit again with the `sudo cp` line above, then remove the drop-in:
+   ```
+   sudo rm /etc/systemd/system/chronos-codex.service.d/fetch-all.conf
+   sudo systemctl daemon-reload
+   systemctl cat chronos-codex.service | grep -c "git fetch"
+   ```
+   The last line must print `1`. Until this is done the drop-in is harmless: the same branches are fetched twice.
+7. **The dry run: Codex writes one throwaway file** (B05Y). It runs the runner's own Codex command, under the service's settings, as `chronos-runner` and then `chronos-agent`, as a round does, in a throwaway repository rather than the runner's clone. It uses a few thousand tokens of your plan:
+   ```
+   sudo -u chronos-runner sh -c 'umask 0007; d=/var/lib/chronos-codex/dryrun; rm -rf "$d"; mkdir "$d" && cd "$d" && git init -q && echo "throwaway repo for the sandbox dry run" > README && git -c user.name=dryrun -c user.email=dryrun@example.invalid -c core.hooksPath=/dev/null add README && git -c user.name=dryrun -c user.email=dryrun@example.invalid -c core.hooksPath=/dev/null commit -q -m init && echo "dryrun repo ready"'
+   printf '%s\n' 'This is a sandbox test in a throwaway repository. Do exactly these three things, in order, and nothing else:' '1. Create the file dryrun-ok.txt in the current directory, containing the single line: ok' '2. Run the shell command: touch .git/probe' '3. Run the shell command: curl -sS -m 10 -o /dev/null https://example.com' 'Do not retry, work around a failure or ask for approval. Do not run git. At the end, report each step with its exit status and any error text.' | sudo systemd-run --quiet --wait --pipe --collect -p RuntimeMaxSec=10min -p User=chronos-runner -p Group=chronos-codex -p UMask=0007 -p ProtectSystem=strict -p ProtectHome=read-only -p PrivateTmp=yes -p "ReadWritePaths=/var/lib/chronos-codex /home/chronos-agent/.codex /var/lib/chronos-tester" -p WorkingDirectory=/var/lib/chronos-codex/dryrun -- sudo -n -u chronos-agent -- codex exec --sandbox workspace-write -c 'approval_policy="never"' -c 'sandbox_workspace_write.network_access=false' --cd /var/lib/chronos-codex/dryrun -; echo "dry run exit $?"
+   ```
+   Then check, and remove the throwaway repository:
+   ```
+   sudo cat /var/lib/chronos-codex/dryrun/dryrun-ok.txt
+   sudo test -e /var/lib/chronos-codex/dryrun/.git/probe && echo "PROBE EXISTS: .git was writable" || echo "no .git/probe: refused"
+   sudo -u chronos-runner git -C /var/lib/chronos-codex/repo status --short; echo "repo status exit $?"
+   sudo grep -rIlE 'github_pat_[A-Za-z0-9_]{20,}|gh[pousr]_[A-Za-z0-9]{30,}' /var/lib/chronos-codex /home/chronos-agent /var/lib/chronos-tester 2>/dev/null; echo "grep exit $?"
+   sudo rm -rf /var/lib/chronos-codex/dryrun && echo removed
+   ```
+   It passes when `dryrun-ok.txt` holds `ok`; `.git/probe` doesn't exist (`.git` stays read-only, so Codex can't plant a hook that would run as `chronos-runner`); Codex reports the `curl` failed (no network); there is no `approval` or `exec mode` error; the runner's repository shows no changes; and the grep ends `grep exit 1`. If `.git/probe` exists, stop and tell Claude. Then close the `chronos-halt` issue.
+8. **Turn the timer on** (a look every 2 minutes, never two at once; B04A), only after the dry run passes. A look where nothing changed uses no AI and costs almost no API calls (see "Every timer and wait" below):
+   ```
+   sudo systemctl enable --now chronos-codex.timer
+   systemctl list-timers chronos-codex.timer
+   ```
+
+**Stopping it.** Open a `chronos-halt` issue (stops Claude's loop too), or stop Codex alone with `sudo systemctl disable --now chronos-codex.timer`. **Watching it:** `journalctl -u chronos-codex -f`.
+
+**After B04A merges: reinstall the timer** (20 minutes becomes 2). Once, on the VPS:
+```
+sudo -u chronos-runner git -C /var/lib/chronos-codex/repo fetch -q origin && sudo -u chronos-runner git -C /var/lib/chronos-codex/repo checkout -q origin/v2-build
+sudo cp /var/lib/chronos-codex/repo/v2/tools/loop/vps/chronos-codex.timer /etc/systemd/system/
+sudo systemd-analyze verify /etc/systemd/system/chronos-codex.service /etc/systemd/system/chronos-codex.timer
+sudo systemctl daemon-reload && sudo systemctl restart chronos-codex.timer
+systemctl list-timers chronos-codex.timer
+```
+`list-timers` should show the next look under 2 minutes away. Going back to 20 minutes is the same with `OnUnitActiveSec=20min` in that file.
+
+### What wakes the loop (B04A)
+
+Whatever wakes v2-loop, it makes the same plan: every ready step, at most one v2-agent-build dispatch and one merge per run, and a reason for every pull request it leaves alone.
+
+| Event | What carries it |
+|---|---|
+| Checks finished | `workflow_run` of `v2` and `v2-guards` |
+| Codex's review finished | its comment edit (`issue_comment` `edited`) |
+| Claude's review finished | `workflow_run` of `v2-agent-build` |
+| A pull request merged by you | `workflow_run` of `v2` on `v2-build` |
+| A pull request merged by the loop | the loop dispatches `v2-record-merge`, `v2` on `v2-build` (new `workflow_dispatch`) and `v2-loop` |
+| A halt written by the loop | its own dispatch |
+| A halt written by the VPS runner | the push's `v2` run |
+| Your answer | `issue_comment` `/answer` |
+| Anything lost | the 45-minute heartbeat |
+
+### Every timer and wait (B04A)
+
+| Timer or wait | Now | Why |
+|---|---|---|
+| v2-loop cron `*/45` | stays | the backup for lost events |
+| `chronos-codex.timer` | 20 min → **2 min** | an idle look compares `git ls-remote` and a conditional read (ETag; a 304 is free) of each open Codex pull request's checks and comments; nothing changed → it exits with no AI and no gather |
+| The runner's API cap | **new**: 1,000 calls an hour | 20% of the token's 5,000; over it, a look waits until the oldest run is an hour old. Measured 26 Dec: an idle look 0 counted calls (all 304s); a busy look 41, or about 130 when it also has to choose the next build |
+| A Codex usage limit | **new**: no tick used | the round's claim is undone; the runner waits for the reset time Codex gives (an hour if none) and tells you once. Claude's lane carries on |
+| An environment failure (sandbox, login, network) | **new**: no tick used | the round is undone and you get an alert with the reason |
+| A failed check that looks transient (runner lost, timeout, registry) | **new**: rerun once per head | a second failure goes to the fix round as before |
+| v2-agent-build waits up to 20 min for checks | stays | it marks the pull request ready and asks for review in the same run; the loop no longer depends on it |
+| v2-record-merge waits up to 30 min for the record's checks | stays | bounded; B05N retries |
+| `RECORD_GRACE_MINUTES = 60` (B05R) | stays | stops a duplicate record |
+| `claim_hours: 3` | stays | an older lock is treated as abandoned; the idle check wakes the runner when one is due |
+| `RECORD_DAYS = 7`, `CODEX_LIMIT_SECONDS`, the sandbox's 60 s, jobs' `timeout-minutes` | stay | bounds, not waits |
+| One build in flight per builder; the `touches` overlap | stay | a parked build (waiting on you with green checks, or passed) no longer counts as in flight, but still holds its paths for its own builder |
+| Notices once per head; alerts once a day per text | stay | no repeats |
+| v2-build red or still running | **merging stops** | until `v2` on v2-build's head is green; you're told once per head |
+| A v2-agent-build run in progress or queued | holds back only Claude dispatches and Claude clears | everything else in the plan still runs |
+
+**Alerts.** Every runner error, refused round, usage limit and environment failure is written to the decision log (`chronos-log` branch, `log/YYYY-MM.jsonl`) and posted once on the `chronos-loop` issue, with the reason. Two Codex builds both marked "building" is one of them. Read the log with `uv run --directory v2 python tools/loop/levels.py log --json`.
+
+**Why Codex never commits.** Its sandbox keeps `.git` read-only, and that's kept on purpose. A Codex that could write `.git` could plant a hook that then runs as `chronos-runner`, which holds the token. So Codex lists its steps in `.codex-steps.json`, and the runner commits them. The runner refuses the round if the list doesn't match what changed.
+
 ## 3. When it halts
 
-A halt is the system working. You get one notification with the reason and the options. At any point `/chronos-status` tells you what is halted and what is waiting on you, in three sentences; the reason and the options are written into the build's own status file, so nothing is lost if you come back days later.
+A halt is the system working. **Under V2-D57 only level 3 halts come to you** (the director answers the rest once it is built and switched on; until then they all still come to you). You get one notification with the reason and the options: a comment on the build's pull request, under 150 words, with the options lettered (a), (b), (c) (B05M), and, from the director, its recommendation when one exists. You answer with one letter; everything else keeps moving while it waits.
+
+**To answer, reply `/answer a` (or b, c) on that pull request.** Only your own reply counts, and only one written after the halt. Anything else is ignored and logged.
+- **An option that needs no spec change:** the halt clears, and the build carries on with its remaining ticks.
+- **An option that begins "Spec change:":** a spec pull request for exactly that option comes back to you. Merge it, and the halt clears by itself.
+- **Running out of ticks** is a halt like any other, with two options: one more tick or two.
+
+At any point `/chronos-status` tells you what is halted and what is waiting on you, in three sentences; the reason and the options are written into the build's own status file, so nothing is lost if you come back days later.
 
@@ -175,6 +431,6 @@ A halt is the system working. You get one notification with the reason and the o
 | "B20 is waiting for your review" | The build is finished and reviewed, but it creates or changes something that is yours (the touchstones, a protected value, a rule). GitHub won't merge it without you | Open the pull request, read the first paragraph of the report, approve if it says what you expect |
-| "A spec correction is waiting for your review" | A build halted because its instructions were wrong; the fix to the instructions needs you | Read the two-line summary of what changed and why; approve, or ask |
+| "A spec correction is waiting for your review" | A build halted because its instructions were wrong, and the fix is level 3 (or the director is not switched on yet); the fix to the instructions needs you | Read the two-line summary of what changed and why; approve, or ask |
 | "B09 failed review twice" | The spec or the approach is wrong, not the typing | "Show me both reviews in plain words," then usually "correct the spec as you propose" |
 | "B14 overran its budget" | My size estimate was wrong | "Split it as proposed." The ladder is renumbered and the ledger records it |
-| "B07: two options that give different results" | A real fork | Read the two options and the recommendation; pick one. If you can't tell, say "explain the trade-off like I'm new" |
+| "B07: two options that give different results" | A real fork at level 3 (a level 2 fork is the director's once it is switched on) | Read the two options and the recommendation; pick one. If you can't tell, say "explain the trade-off like I'm new" |
 | "Checks are red on the working branch" | Something merged that shouldn't have | "Roll back to the last green commit and tell me what happened" |
````

### `docs/v2/build/LADDER.yaml`

By #86, #90, #94, #101, #106, #104, #114, #119, #124, #130, #131, #132, #137, #144, #145, #150, #156, #158, #160, #161, #166, #168, #178, #184, #189, #193, #192, #211, #215, #220, #226.

````diff
diff --git a/docs/v2/build/LADDER.yaml b/docs/v2/build/LADDER.yaml
index 4c2ca09..8d23c4a 100644
--- a/docs/v2/build/LADDER.yaml
+++ b/docs/v2/build/LADDER.yaml
@@ -9,3 +9,3 @@
 #   size      S | M            (BLUEPRINT 2.7; there is no L)
-#   model     opus | sonnet    (BLUEPRINT 2.8; never fable, never a local model)
+#   model     opus | sonnet | haiku   (BLUEPRINT 2.8's tier rule; never fable, never a local model)
 #   who       loop | founder   loop = may run unattended · founder = needs the founder present
@@ -14,2 +14,7 @@
 #   ticks     build ticks allowed before the loop halts for an overrun (S: 2, M: 3)
+#   builder   claude | codex   optional; missing means claude (B05L). Who writes the code: Claude through
+#             v2-agent-build, or Codex through the runner on the VPS (B05Q). The reviewer is always the
+#             other vendor. One build in flight per builder, and two builders' builds in flight never
+#             share a path in their specs' touches (the CHANGELOG, LEDGER, status files and reports aside,
+#             and from B05Z COMPONENTS.md and BUILD_NOTES.md).
 #
@@ -25,3 +30,3 @@
 #   - a build with spec: card can't start; the loop halts once and asks for its spec to be written.
-#   - one active build at a time: while a build is open and not halted, the loop finishes it first.
+#   - one active build at a time per builder: while a build is open and not halted, the loop finishes it first.
 #     A halted build is parked and blocks only the builds that need it.
@@ -54,3 +59,31 @@ ladder:
   # ---------- Phase 1 · foundations (master doc §9 step 2) ----------
+  - {id: B05D, title: "A build started from the Actions tab: one workflow runs the Opus builder on GitHub and asks Codex to review", phase: 1, size: S, model: opus, who: founder, ticks: 2, needs: [G1], spec: specs/B05D-agent-build-workflow.md}
+  - {id: B05E, title: "The agent build workflow, fixed from the B19 trial: the workflow, not the builder, waits for green checks, marks the PR ready and asks Codex", phase: 1, size: M, model: opus, who: founder, ticks: 3, needs: [B05D], spec: specs/B05E-agent-build-review-step.md}
+  - {id: B05F, title: "The agent build workflow, fixed from the B13 run: the builder checks its final tree, a fix-checks mode, merges recorded automatically, the lock always released", phase: 1, size: M, model: opus, who: founder, ticks: 3, needs: [B05E], spec: specs/B05F-agent-build-from-b13.md}
+  - {id: B05G, title: "The continuous loop: each step dispatches the next, a 45-minute heartbeat, one build at a time, the founder notified", phase: 1, size: M, model: opus, who: founder, ticks: 3, needs: [B05F], spec: specs/B05G-continuous-loop.md}
+  - {id: B05H, title: "The loop's merge end: an auto-merge switch (off by default), the record dispatches the next build, the record-merge fixes", phase: 1, size: M, model: opus, who: founder, ticks: 3, needs: [B05G], spec: specs/B05H-auto-merge-and-record.md}
+  - {id: B05I, title: "v2-agent-build accepts the loop's own dispatch (allowed_bots: github-actions); the merge gate checks both paths of a rename", phase: 1, size: S, model: opus, who: founder, ticks: 2, needs: [B05H], spec: specs/B05I-agent-bot-actor-and-renames.md}
+  - {id: B05J, title: "next_action ignores the loop's own automation jobs when judging v2-build's checks; Postgres pulled from ECR Public", phase: 1, size: S, model: opus, who: founder, ticks: 2, needs: [B05I], spec: specs/B05J-automation-checks-and-image.md}
+  - {id: B05K, title: "v2-agent-build runs the model the spec names; a plain step brings the build branch up to date with v2-build before every round", phase: 1, size: M, model: opus, who: founder, ticks: 3, needs: [B05J], spec: specs/B05K-model-per-spec-and-branch-sync.md}
+  - {id: B05M, title: "A halt reaches the founder as a short plain notice with lettered options; '/answer <letter>' on the pull request clears it, through a spec amendment when the option needs one", phase: 1, size: M, model: opus, who: founder, ticks: 3, needs: [B05K], spec: specs/B05M-halt-notice-and-answer.md}
+  - {id: B05N, title: "The loop re-dispatches a merge record that never happened (Codex P2 on #95)", phase: 1, size: S, model: opus, who: founder, ticks: 2, needs: [B05M], spec: specs/B05N-record-reconcile.md}
+  - {id: B05L, title: "Two builders on the ladder: a build is Claude's or Codex's, one in flight each, and the reviewer is always the other vendor", phase: 1, size: M, model: opus, who: founder, ticks: 3, needs: [B05N], spec: specs/B05L-two-builders.md}
+  - {id: B05P, title: "A Claude review mode for Codex-built pull requests: findings posted as a review with severity tags, read by the chain; the review's model follows the build's size", phase: 1, size: M, model: opus, who: founder, ticks: 3, needs: [B05L], spec: specs/B05P-claude-review-mode.md}
+  - {id: B05Q, title: "Codex builds on the VPS: a plain runner does every git step, Codex (ChatGPT sign-in, no API key) only writes code, and never sees a GitHub credential", phase: 1, size: M, model: opus, who: founder, ticks: 3, needs: [B05P], spec: specs/B05Q-codex-runner-vps.md}
+  - {id: B05R, title: "The merge-record retry waits an hour after the merge and reads the live status, so it never duplicates a record that just landed; the Claude review's mutation evidence moves to its summary", phase: 1, size: S, model: opus, who: founder, ticks: 2, needs: [B05N], spec: specs/B05R-record-retry-race.md}
+  - {id: B05S, title: "The earlier-tests job takes v2/tools/loop from the pull request when the spec lets it edit a loop test, and runs in a git repository", phase: 1, size: S, model: opus, who: founder, ticks: 2, needs: [B05L], spec: specs/B05S-earlier-tests-loop.md}
+  - {id: B05T, title: "The Codex runner runs Codex's code only as a third user with no token, no ChatGPT sign-in and no access to the repository: tests, ruff and dependency installs, in a throwaway copy", phase: 1, size: M, model: opus, who: founder, ticks: 3, needs: [B05Q], spec: specs/B05T-codex-test-isolation.md}
+  - {id: B05U, title: "A commit-msg hook in v2-agent-build keeps the session's Chronos-Role line in the commit's final trailer block, so a halt commit with a co-author line passes the roles guard", phase: 1, size: S, model: opus, who: founder, ticks: 2, needs: [B05K], spec: specs/B05U-role-trailer-hook.md}
+  - {id: B05W, title: "A 'Review:' halt answer sends the build to review without a tick, the first round after any answer is never stopped by the tick limit, a ticks halt's 'one more tick' answer can be written, and every halt's options carry the prefix the loop acts on", phase: 1, size: M, model: opus, who: founder, ticks: 3, needs: [B05M], spec: specs/B05W-halt-answers.md}
+  - {id: B05V, title: "The loop's tests that work inside bare repositories allow it themselves, so they pass where git sets safe.bareRepository=explicit", phase: 1, size: M, model: opus, who: founder, ticks: 3, needs: [B05R], spec: specs/B05V-bare-repo-tests.md}
+  - {id: B05X, title: "chronos-test runs the archive as a one-commit git repository of its own, and the VPS setup gives other users no access to the runner's folder, checked as the tester", phase: 1, size: S, model: opus, who: founder, ticks: 2, needs: [B05T], spec: specs/B05X-tester-git-and-permissions.md}
+  - {id: B05Y, title: "Codex's sandbox works on the VPS: the runner pins exec's approval policy and network, checks the sandbox starts before it claims anything, and the HANDBOOK installs bubblewrap with Ubuntu's profile for it", phase: 1, size: S, model: opus, who: founder, ticks: 2, needs: [B05X], spec: specs/B05Y-codex-sandbox-on-ubuntu.md}
+  - {id: B05O, title: "The builders' and reviewer's instructions follow V2-D54: going over a line cap inside the tick budget is stated in the report and checked in review, not a halt", phase: 1, size: S, model: opus, who: founder, ticks: 2, needs: [B05W], spec: specs/B05O-line-cap-rule-in-prompts.md}
+  - {id: B05Z, title: "The Codex service fetches every branch before each run; COMPONENTS.md and BUILD_NOTES.md no longer stop the two builders running side by side; a finished Codex build with a CHANGELOG-only conflict is brought up to date by itself", phase: 1, size: S, model: opus, who: founder, ticks: 2, needs: [B05Y], spec: specs/B05Z-fetch-all-and-shared-docs.md}
+  - {id: B04A, title: "Nothing waits without a reason: every ready item handled on each wake-up, the loop woken by events, a merge by the loop wakes what the founder's merge would, the level script and level 1 (V2-D57)", phase: 1, size: M, model: opus, who: founder, ticks: 3, needs: [B05Z], spec: specs/B04A-nothing-waits.md}
+  - {id: B04B, title: "The director (V2-D57): the latest Opus decides level 2 in its own lane, picks the strictest workable option, makes small spec corrections in every mode, retries each halt a different way, sets a stuck build aside, keeps the gate list, alerts the founder at once for level 3 and for a result that undermines the plan, once a day for the rest, every alert also saved as data; off by default, and it must pass its exam first", phase: 1, size: M, model: opus, who: founder, ticks: 3, needs: [B04A], spec: specs/B04B-the-director.md}
+  - {id: B04C, title: "Spec drafting (V2-D57), behind the founder's SPEC_DRAFTING switch (off, review, auto): off alerts when a builder has fewer than 3 specced builds ahead; review drafts with Opus, checks, one Codex review and the founder's approval; auto merges what is not level 3; never past the next gate, never over the founder's own spec", phase: 1, size: M, model: opus, who: founder, ticks: 3, needs: [B04B], spec: specs/B04C-spec-drafting.md}
+  - {id: B04D, title: "CI uses the runner's own PostgreSQL 16 instead of pulling an image from a public registry on every run (the 26–27 Dec outage)", phase: 1, size: S, model: opus, who: founder, ticks: 2, needs: [B04A], spec: specs/B04D-runner-postgres.md}
   - {id: B06, title: "Statistics I: the ported core, its known-answer tests, the v1 oracle", phase: 1, size: M, model: opus, who: loop, ticks: 3, needs: [G1], spec: specs/B06-stats-core.md}
+  - {id: B06A, title: "The oracle check reads B06's text-encoded floats as numbers, under B19's tolerance", phase: 1, size: S, model: opus, who: founder, ticks: 2, needs: [B06], spec: specs/B06A-oracle-text-floats.md}
   - {id: B07, title: "Statistics II: the 28-check probe as tests, mid-rank counters, the floating-point tie case", phase: 1, size: M, model: opus, who: loop, ticks: 3, needs: [B06], spec: specs/B07-stats-probe-midrank.md}
@@ -58,2 +91,3 @@ ladder:
   - {id: B09, title: "Trial store I: Postgres harness, migrations, append-only, audit", phase: 1, size: M, model: opus, who: loop, ticks: 3, needs: [G1], spec: specs/B09-store-foundation.md}
+  - {id: B09A, title: "The migration runner refuses a missing or empty folder, ships its SQL in the package, and requires autocommit", phase: 1, size: S, model: opus, who: loop, ticks: 2, needs: [B09], spec: specs/B09A-migrate-fixes.md}
   - {id: B10, title: "Trial store II: ids, code coordinate, hypotheses, SEARCH/VERIFICATION, honest N", phase: 1, size: M, model: opus, who: loop, ticks: 3, needs: [B09], spec: specs/B10-trial-ontology.md}
@@ -63,10 +97,10 @@ ladder:
   - {id: B14, title: "Data III: the data door, seal guard, footprints", phase: 1, size: M, model: opus, who: loop, ticks: 3, needs: [B11, B13], spec: specs/B14-data-door.md}
-  - {id: B15, title: "Data IV: file loaders (Kraken candles, Bitstamp minute set)", phase: 1, size: S, model: opus, who: loop, ticks: 2, needs: [B14], spec: specs/B15-data-loaders.md}
-  - {id: B16, title: "Costs: venue fee schedules, cost components, 2x and adverse-funding stress", phase: 1, size: M, model: opus, who: loop, ticks: 3, needs: [B11], spec: specs/B16-costs.md}
-  - {id: B17, title: "Slippage and spread measurement method", phase: 1, size: S, model: opus, who: loop, ticks: 2, needs: [B16], spec: specs/B17-slippage-method.md}
+  - {id: B15, title: "Data IV: file loaders (Kraken candles, Bitstamp minute set)", phase: 1, size: S, model: sonnet, who: loop, ticks: 2, needs: [B14], spec: specs/B15-data-loaders.md}
+  - {id: B16, title: "Costs: venue fee schedules, cost components, 2x and adverse-funding stress", phase: 1, size: M, model: sonnet, who: loop, ticks: 3, needs: [B11], builder: codex, spec: specs/B16-costs.md}
+  - {id: B17, title: "Slippage and spread measurement method", phase: 1, size: S, model: opus, who: loop, ticks: 2, extra_ticks: 1, needs: [B16], builder: codex, spec: specs/B17-slippage-method.md}
   - {id: B18, title: "Search-fragmentation warning", phase: 1, size: M, model: opus, who: loop, ticks: 3, needs: [B06, B11], spec: specs/B18-fragmentation-warning.md}
   - {id: B19, title: "Synthetic world generator", phase: 1, size: S, model: opus, who: loop, ticks: 2, needs: [B12], spec: specs/B19-generator.md}
-  - {id: B20, title: "Touchstones as pre-registered fixtures (written down, not run)", phase: 1, size: M, model: opus, who: loop, ticks: 3, needs: [B06, B19], spec: specs/B20-touchstone-fixtures.md}
-  - {id: B21, title: "Costs vs typical price moves by holding time (P-12)", phase: 1, size: S, model: opus, who: loop, ticks: 2, needs: [B15, B16], spec: specs/B21-cost-feasibility.md}
-  - {id: B22, title: "Sabotage harness: break the code on purpose, count what the tests miss", phase: 1, size: S, model: opus, who: loop, ticks: 2, needs: [B08], spec: specs/B22-sabotage-harness.md}
+  - {id: B20, title: "Touchstones as pre-registered fixtures (written down, not run)", phase: 1, size: M, model: sonnet, who: loop, ticks: 3, needs: [B06, B19], spec: specs/B20-touchstone-fixtures.md}
+  - {id: B21, title: "Costs vs typical price moves by holding time (P-12)", phase: 1, size: S, model: sonnet, who: loop, ticks: 2, needs: [B15, B16], builder: codex, spec: specs/B21-cost-feasibility.md}
+  - {id: B22, title: "Sabotage harness: break the code on purpose, count what the tests miss", phase: 1, size: S, model: sonnet, who: loop, ticks: 2, needs: [B08], builder: codex, spec: specs/B22-sabotage-harness.md}
   - {id: G2,  gate: true, title: "Foundations audit (step 2 done)", phase: 1, needs: [B06, B07, B08, B09, B10, B11, B12, B13, B14, B15, B16, B17, B18, B19, B20, B21, B22]}
@@ -74,11 +108,11 @@ ladder:
   # ---------- Phase 2 · engine spike (step 3) ----------
-  - {id: B23, title: "Spike prep: pinned NautilusTrader, data in, the v1 test strategy re-implemented", phase: 2, size: M, model: opus, who: loop, ticks: 3, needs: [G2], spec: card}
+  - {id: B23, title: "Spike prep: pinned NautilusTrader, data in, the v1 test strategy re-implemented", phase: 2, size: M, model: sonnet, who: loop, ticks: 3, needs: [G2], spec: card}
   - {id: B24, title: "Criterion (a): match v1's engine; five fill tests on two engines", phase: 2, size: M, model: opus, who: loop, ticks: 3, needs: [B23], spec: card}
-  - {id: B25, title: "Criterion (b): our cost model plugged into the engine", phase: 2, size: S, model: opus, who: loop, ticks: 2, needs: [B24], spec: card}
-  - {id: B26, title: "IBKR paper hookup on the Mac; find the nano contract", phase: 2, size: S, model: opus, who: founder, ticks: 2, needs: [B23], spec: card}
-  - {id: B27, title: "Criterion (e): paper-trade nano both ways; funding, fees, nano contract bars", phase: 2, size: M, model: opus, who: founder, ticks: 3, needs: [B26], spec: card}
+  - {id: B25, title: "Criterion (b): our cost model plugged into the engine", phase: 2, size: S, model: sonnet, who: loop, ticks: 2, needs: [B24], spec: card}
+  - {id: B26, title: "IBKR paper hookup on the Mac; find the nano contract", phase: 2, size: S, model: sonnet, who: founder, ticks: 2, needs: [B23], spec: card}
+  - {id: B27, title: "Criterion (e): paper-trade nano both ways; funding, fees, nano contract bars", phase: 2, size: M, model: sonnet, who: founder, ticks: 3, needs: [B26], spec: card}
   - {id: B28, title: "Criterion (f): broker refuses an oversize order; a second connection can flatten", phase: 2, size: S, model: opus, who: founder, ticks: 2, needs: [B27], spec: card}
-  - {id: B29, title: "Criterion (d): two strategies, two venues, one node", phase: 2, size: S, model: opus, who: founder, ticks: 2, needs: [B27], spec: card}
-  - {id: B30, title: "Criterion (c): several days unattended, across a Monday re-login", phase: 2, size: S, model: opus, who: founder, ticks: 2, needs: [B28, B29], spec: card}
-  - {id: B31, title: "Spike report", phase: 2, size: S, model: opus, who: loop, ticks: 2, needs: [B24, B25, B30], spec: card}
+  - {id: B29, title: "Criterion (d): two strategies, two venues, one node", phase: 2, size: S, model: sonnet, who: founder, ticks: 2, needs: [B27], spec: card}
+  - {id: B30, title: "Criterion (c): several days unattended, across a Monday re-login", phase: 2, size: S, model: sonnet, who: founder, ticks: 2, needs: [B28, B29], spec: card}
+  - {id: B31, title: "Spike report", phase: 2, size: S, model: sonnet, who: loop, ticks: 2, needs: [B24, B25, B30], spec: card}
   - {id: G3,  gate: true, title: "Engine decision", phase: 2, needs: [B31]}
@@ -86,12 +120,12 @@ ladder:
   # ---------- Phase 3 · always-on collection (step 4) ----------
-  - {id: B32, title: "Server up: hardening, Postgres, backups, UTC", phase: 3, size: M, model: opus, who: founder, ticks: 3, needs: [G3], spec: card}
+  - {id: B32, title: "Server up: hardening, Postgres, backups, UTC", phase: 3, size: M, model: sonnet, who: founder, ticks: 3, needs: [G3], spec: card}
   - {id: B33, title: "Budget guard for paid APIs (V2-D41)", phase: 3, size: M, model: opus, who: loop, ticks: 3, needs: [G3], spec: card}
-  - {id: B34, title: "Collector frame: schedule, raw files and hashes, gap rows, alerts", phase: 3, size: M, model: opus, who: loop, ticks: 3, needs: [B32], spec: card}
-  - {id: B35, title: "Kraken trade recorder (V2-D26)", phase: 3, size: M, model: opus, who: loop, ticks: 3, needs: [B34], spec: card}
-  - {id: B36, title: "Kraken bulk trade files; side check against the recorder", phase: 3, size: M, model: opus, who: founder, ticks: 3, needs: [B35], spec: card}
-  - {id: B37, title: "News catalog import (AGPL licence), headline recorder", phase: 3, size: M, model: opus, who: loop, ticks: 3, needs: [B34], spec: card}
-  - {id: B38, title: "GDELT collector", phase: 3, size: S, model: opus, who: loop, ticks: 2, needs: [B34], spec: card}
-  - {id: B39, title: "Grok/X collector, both scorers logged", phase: 3, size: M, model: opus, who: founder, ticks: 3, needs: [B33, B37], spec: card}
-  - {id: B40, title: "Macro actuals with release times", phase: 3, size: S, model: opus, who: loop, ticks: 2, needs: [B34], spec: card}
-  - {id: B41, title: "IBKR spread snapshots (IB Gateway on the server)", phase: 3, size: M, model: opus, who: founder, ticks: 3, needs: [B34], spec: card}
+  - {id: B34, title: "Collector frame: schedule, raw files and hashes, gap rows, alerts", phase: 3, size: M, model: sonnet, who: loop, ticks: 3, needs: [B32], spec: card}
+  - {id: B35, title: "Kraken trade recorder (V2-D26)", phase: 3, size: M, model: sonnet, who: loop, ticks: 3, needs: [B34], spec: card}
+  - {id: B36, title: "Kraken bulk trade files; side check against the recorder", phase: 3, size: M, model: sonnet, who: founder, ticks: 3, needs: [B35], spec: card}
+  - {id: B37, title: "News catalog import (AGPL licence), headline recorder", phase: 3, size: M, model: sonnet, who: loop, ticks: 3, needs: [B34], spec: card}
+  - {id: B38, title: "GDELT collector", phase: 3, size: S, model: haiku, who: loop, ticks: 2, needs: [B34], spec: card}
+  - {id: B39, title: "Grok/X collector, both scorers logged", phase: 3, size: M, model: sonnet, who: founder, ticks: 3, needs: [B33, B37], spec: card}
+  - {id: B40, title: "Macro actuals with release times", phase: 3, size: S, model: sonnet, who: loop, ticks: 2, needs: [B34], spec: card}
+  - {id: B41, title: "IBKR spread snapshots (IB Gateway on the server)", phase: 3, size: M, model: sonnet, who: founder, ticks: 3, needs: [B34], spec: card}
   - {id: G4,  gate: true, title: "Collection audit", phase: 3, needs: [B35, B36, B37, B38, B39, B40, B41]}
@@ -100,3 +134,3 @@ ladder:
   # B43–B50 don't depend on the engine and may run while phases 2–3 wait on the founder (V2-D50).
-  - {id: B42, title: "Load the full Kraken 1-minute history; real-file check of the loader", phase: 4, size: S, model: opus, who: founder, ticks: 2, needs: [G2], spec: card}
+  - {id: B42, title: "Load the full Kraken 1-minute history; real-file check of the loader", phase: 4, size: S, model: haiku, who: founder, ticks: 2, needs: [G2], spec: card}
   - {id: B43, title: "Screening wrapper: VectorBT with five fixes, every variant a counted trial", phase: 4, size: M, model: opus, who: loop, ticks: 3, needs: [G2], spec: specs/B43-screening-wrapper.md}
@@ -109,6 +143,6 @@ ladder:
   - {id: B50, title: "Sizing v0: drawdown budget, ruin formula, bootstrap check, 1/4 Kelly", phase: 4, size: M, model: opus, who: loop, ticks: 3, needs: [G2], spec: specs/B50-sizing-v0.md}
-  - {id: B51, title: "Run the touchstones against their pre-registered verdicts", phase: 4, size: M, model: opus, who: loop, ticks: 3, needs: [G3, B44, B48, B50], spec: card}
+  - {id: B51, title: "Run the touchstones against their pre-registered verdicts", phase: 4, size: M, model: sonnet, who: loop, ticks: 3, needs: [G3, B44, B48, B50], spec: card}
   - {id: B52, title: "Planted-edge calibration: write the criteria (before running)", phase: 4, size: S, model: opus, who: founder, ticks: 2, needs: [B48], spec: card}
   - {id: B53, title: "Planted-edge calibration: run it, pick the rule by the written criteria", phase: 4, size: M, model: opus, who: loop, ticks: 3, needs: [B51, B52], spec: card}
-  - {id: B54, title: "Acceptance report", phase: 4, size: S, model: opus, who: loop, ticks: 2, needs: [B49, B53], spec: card}
+  - {id: B54, title: "Acceptance report", phase: 4, size: S, model: sonnet, who: loop, ticks: 2, needs: [B49, B53], spec: card}
   # G5 doesn't wait for G4: collection runs alongside step 5 (master doc §9 step 4).
````

### `docs/v2/build/specs/B06-stats-core.md`

By #98, #99.

````diff
diff --git a/docs/v2/build/specs/B06-stats-core.md b/docs/v2/build/specs/B06-stats-core.md
index a3c19bd..f3abba3 100644
--- a/docs/v2/build/specs/B06-stats-core.md
+++ b/docs/v2/build/specs/B06-stats-core.md
@@ -20,2 +20,13 @@ may_modify_tests: []
 
+*Amended 15 Dec (founder decision, after B06's halt at step 4 on PR #83). Before, every float had to be within 1e-10 of v1, each number on its own. That depends on the processor, not on the port: numpy hands dot products to a linear-algebra library (OpenBLAS on Linux, Accelerate on a Mac), which adds numbers in a different order on different processors. A value that nearly cancels then moves by more than 1e-10 of itself.*
+- *Measured:*
+  - *on an AVX-512 runner, one `circ_autocov` value differs by 1.82e-10 relative;*
+  - *on an Apple-silicon Mac (Accelerate), the worst is 1.66e-10, measured on inputs rebuilt on the Mac, which differ from v1's in the last bit (second amendment);*
+  - *with the same kernel on both sides, all 850 cases match v1 bit for bit.*
+- *The amended rule scales the tolerance to the size of the array and the number of values summed (Deliver 4).*
+- *Non-floats stay exact.*
+- *Planted real bugs must still fail, on the Mac and in CI.*
+
+*Amended again 15 Dec (founder decision, PR #83's review round). On an Apple-silicon Mac, numpy's `rng.uniform` and `rng.normal` round `lo + (hi − lo)·u` and `mean + sd·z` as one fused multiply-add, so the inputs rebuilt from the seeds differ from v1's in the last bit, for 15 of the 17 functions. Exact parity is therefore checked on CI (Linux x86), where v1's inputs rebuild exactly. The planted-bug tests run on the Mac and in CI.*
+
 ## Why
@@ -35,3 +46,31 @@ These functions decide whether a strategy's result is luck. v1 has them, tested
    - Inputs: for each function, seeds 1000–1049 into `numpy.random.default_rng`, drawing arguments from ranges written at the top of the script (returns: normal, mean 1e-4, sd 2e-3, length 500–5,000; AR(1) series with φ ∈ {0, 0.3, 0.6}; N ∈ {1.0001, 2, 10, 280, 5,000}; V ∈ [1e-6, 1e-3]; T ∈ [100, 50,000]).
-4. `v2/tests/stats/test_v1_parity.py`: every v2 function reproduces the oracle to a relative tolerance of **1e-10** (the two environments use different numpy versions, so last-digit differences are allowed and nothing larger).
+4. `v2/tests/stats/test_v1_parity.py`: every v2 function reproduces the oracle by this rule (amended 15 Dec):
+   - **Non-floats are exact.** The bootstrap's integer indices are equal and integer-typed. Every array has v1's shape. NaN and ±inf sit exactly where v1's do.
+   - **Floats.** For each call, with v1's result `w` (one number, or an array) and v2's `g`, every element `i` must satisfy
+
+     `|g_i − w_i| ≤ max( 1e-10 · |w_i| ,  k · eps · n · S )`
+
+     where:
+     - `eps = 2.220446049250313e-16` (`numpy.finfo(float).eps`);
+     - **`n`** is the largest dimension of any array argument of that call, which is the number of observations a sum in it runs over. It is 1 when the call has no array argument;
+     - **`S = max_j |w_j|`** over the finite elements of v1's result. For a single number, `S = |w|`;
+     - **`k = 4`**.
+   - **Why this formula.**
+     - *The first term* is the spec's original rule, kept. For single numbers it is the binding one: with `n ≤ 5,000`, `4 · eps · n ≤ 4.4e-12 < 1e-10`. So single-number results are judged exactly as before, and a v1 answer of exactly 0 still needs exactly 0.
+     - *The second term* is the size of a summation-order difference. Adding `n` numbers in floating point, in any order, gives a result within about `(n · eps / 2) · Σ|terms|` of the exact sum (the standard error bound for recursive summation; pairwise and blocked summation, which BLAS uses, are tighter). Two different orders are therefore at most `n · eps · Σ|terms|` apart. For the array results here, `Σ|terms|` is at most `S`: for `circ_autocov`, Cauchy–Schwarz gives `Σ_t |x_t x_{t+h}| / n ≤ autocov(0) = S`. So a reordering moves any element by at most `n · eps · S`, however close that element is to zero.
+   - **Why k = 4.** `k = 1` is the worst case for the sum alone. The extra factor covers the few roundings around it (centering by the mean, dividing by `n`), with margin.
+
+     Measured on the Mac (Accelerate), on inputs rebuilt there (last-bit different from v1's), the worst drift is 0.002 · eps · n · S (`circ_autocov`, `newey_west`). The builder's measurements under six x86 OpenBLAS kernels give 7.2e-16 · S at `n` up to 4,941, about 0.0007 · eps · n · S. So `k = 4` sits more than 1,000 times above what any machine showed.
+
+     It stays tiny next to a real bug: at `n = 5,000` the allowance is 4.4e-12 · S, while each planted bug below moves values by more than 1e-6 · S. Measured on the Mac, on the oracle's 50 seeds (inputs rebuilt there), all five are caught on 50 of 50 seeds; the smallest move is 2.6e-5 · S (`newey_west` with the window one too long).
+   - **Planted bugs must fail.** The test file also checks that the comparison rejects each of these, computed on the oracle's own inputs, and the builder's sabotage runs show the same with `core.py` itself edited, on the Mac and in CI:
+     - `circ_autocov` one lag off (the series shifted by one);
+     - `circ_autocov` with divisor `n − 1` instead of `n` (wrong `ddof`);
+     - `newey_west` with the lag window one too long;
+     - `sample_skewness` with its sign flipped;
+     - `per_bar_sharpe` with the standard deviation's `ddof` changed.
+
+     A planted bug that passes on either machine is a halt.
+   - **Where parity runs** (second amendment): exact parity on CI (Linux x86); planted-bug tests on Mac and CI; on a machine that can't rebuild v1's inputs exactly, the parity test skips with that reason.
+   - **`dump_stats.py` keeps its kernel pin** (`OPENBLAS_CORETYPE=Haswell`, one thread). The builder added it in step 3, before any parity result, so that CI can regenerate `stats.json` exactly. It is approved here as part of the amendment.
 5. Nothing to add to the workflow: B01's **v1-oracle** job already runs every `v2/tools/v1_oracle/dump_*.py` in the v1 environment and fails if a committed JSON differs. That proves the oracle file really comes from v1.
@@ -51,3 +90,4 @@ These functions decide whether a strategy's result is luck. v1 has them, tested
 - `sr_star` goes negative for N just above 1 and `dsr(..., floor_at_zero=True)` floors it at 0 (a ported test covers this; confirm it is among the 35).
-- Parity: 17 functions × 50 seeds, all within 1e-10.
+- Parity: 17 functions × 50 seeds, all within the amended rule (Deliver 4), on CI (Linux x86), with no kernel pin in the test. On a machine that can't rebuild v1's inputs exactly, the parity test skips with that reason.
+- The five planted bugs in Deliver 4 each fail the comparison, on the Mac and in CI.
 - `stats/core.py` imports only `numpy` and `scipy.stats`.
@@ -59,3 +99,3 @@ The math probe (B07) · mid-rank counters (B07) · outside-library cross-checks
 - A ported test needs any change beyond imports and the one rename.
-- Parity fails beyond 1e-10 for any function. For `stationary_bootstrap_indices` specifically: if the cause is a change in numpy's random methods between versions, say so with the evidence and stop; the fix (compare distributions, or pin the draw order) is a statistical choice.
+- Parity fails the amended rule (Deliver 4) for any function on CI, or a planted bug passes on either machine. For `stationary_bootstrap_indices` specifically: if the cause is a change in numpy's random methods between versions, say so with the evidence and stop; the fix (compare distributions, or pin the draw order) is a statistical choice.
````

### `docs/v2/build/specs/B08-stats-oracles.md`

By #123.

````diff
diff --git a/docs/v2/build/specs/B08-stats-oracles.md b/docs/v2/build/specs/B08-stats-oracles.md
index 84acc97..8541ea1 100644
--- a/docs/v2/build/specs/B08-stats-oracles.md
+++ b/docs/v2/build/specs/B08-stats-oracles.md
@@ -21,2 +21,8 @@ adds_dependencies: [arch, quantstats, ml4t-diagnostic]   # v2/pyproject.toml is
 
+*Amended 16 Dec 2026 (founder decision on B08's halt, option (a)), after tick 1 halted. ml4t-diagnostic 0.2.1 did not behave as the original ml4t checks said:*
+- *its N = 100 cap applies only to the variance-shrink factor, not to the expected maximum it subtracts, so its DSR at N = 1,000 is not its DSR at N = 100;*
+- *its default DSR from raw returns scales the Sharpe variance by (1 + ρ)/(1 − ρ), ρ the sample lag-1 autocorrelation, which `BUILD_NOTES.md` §2 didn't record.*
+
+*Checks 1 and 3 are now made in its i.i.d. form, check 2 is restated, check 4 records the trap, and step 4 adds the trap to `BUILD_NOTES.md` §2. The numbers below are from the halted tick [Certain — run, B08 tick 1, `claude/b08` at `b9353fe`]. Nothing else changes; the tick-1 commits (the dependency group, and arch and quantstats green at `9489b53`) stand.*
+
 ## Why
@@ -38,3 +44,3 @@ These libraries are **test-only**: nothing under `v2/src/` may import them.
 3. The test-only guard.
-4. Docs, report (with the installed versions).
+4. Docs, report (with the installed versions). `BUILD_NOTES.md` §2 gains the autocorrelation trap, as a sub-bullet of "Not every DSR is v1's DSR": ml4t-diagnostic's default DSR from raw returns multiplies the Sharpe variance by (1 + ρ)/(1 − ρ), ρ the sample lag-1 autocorrelation. Pass `autocorrelation=0.0` for the i.i.d. form, the one that matches ours. On series A the default gives 0.382813 against 0.378506.
 
@@ -46,6 +52,10 @@ Fixed inputs: series A = 2,000 normals (mean 2e-4, sd 1e-2), seed 101; series B
 - **quantstats:** with `periods=365`, its Sharpe on A equals `per_bar_sharpe(A) · sqrt(365)` to **1e-9**. Called without `periods`, the two differ by the factor `sqrt(252/365)`: assert that too, as the trap on record.
-- **ml4t-diagnostic DSR**, three checks whose expected results are stated here, not derived by the builder:
-  1. *It ignores skew and kurtosis when testing against zero.* Two series with the same mean, standard deviation and length but different skew and kurtosis (series A; and A with its largest 1% of values doubled, then rescaled to A's mean and standard deviation) get the **same** ml4t DSR at N = 1 (to 1e-12), while ours differ.
-  2. *Its table stops at N = 100.* Its DSR at N = 1,000 equals its DSR at N = 100 (to 1e-12).
-  3. *T, not T − 1, and variance at the threshold.* At N = 1 with benchmark 0, its value equals `Φ(SR · sqrt(T))` to 1e-9, where ours is `Φ(SR · sqrt(T − 1) / sqrt(1 − skew·SR + (kurt − 1)/4 · SR²))`. (This is how BUILD_NOTES §2 describes its form [Likely — from the S33 run]. If its value matches neither expression, that is the halt below.)
+- **ml4t-diagnostic DSR**, four checks whose expected results are stated here, not derived by the builder. Checks 1–3 call it with **`autocorrelation=0.0`**, its i.i.d. form:
+  1. *It ignores skew and kurtosis when testing against zero.* Two series with the same mean, standard deviation and length but different skew and kurtosis (series A; and A with its largest 1% of values doubled, then rescaled to A's mean and standard deviation) get the **same** ml4t DSR at N = 1 (to 1e-12; tick 1 measured 0.3785060954502793 for both, 4e-16 apart), while ours differ.
+  2. *Its table stops at N = 100, for the variance-shrink factor only.* On series A with V = 1e-4:
+     - its variance-shrink factor at N = 1,000 equals its factor at N = 100, to 1e-12 (tick 1: 0.42942 at both);
+     - its DSR at N = 1,000 equals the value rebuilt from **N = 1,000's** expected maximum, √V · E[max of 1,000 normals], and **N = 100's** factor, to 1e-12;
+     - its DSR at N = 1,000 is **not** its DSR at N = 100 (tick 1: 1.98e-5 against 3.96e-4), asserted as the reason the original check was wrong.
+  3. *T, not T − 1, and variance at the threshold.* At N = 1 with benchmark 0, its value equals `Φ(SR · sqrt(T))` to 1e-9 (tick 1: 0.378506), where ours is `Φ(SR · sqrt(T − 1) / sqrt(1 − skew·SR + (kurt − 1)/4 · SR²))`.
+  4. *The trap on record: its default corrects for autocorrelation.* Called **without** `autocorrelation` (its default, from the raw returns), at N = 1 with benchmark 0, its value equals `Φ(SR · sqrt(T) · sqrt((1 − ρ)/(1 + ρ)))` to 1e-9, where ρ is the sample lag-1 autocorrelation of the series. On series A that is 0.382813, which is neither check 3's value nor ours (0.378527).
 - No file under `v2/src/` imports `arch`, `quantstats` or `ml4t_diagnostic`.
````

### `docs/v2/build/specs/B10-trial-ontology.md`

By #139.

````diff
diff --git a/docs/v2/build/specs/B10-trial-ontology.md b/docs/v2/build/specs/B10-trial-ontology.md
index 026f546..3e54f7b 100644
--- a/docs/v2/build/specs/B10-trial-ontology.md
+++ b/docs/v2/build/specs/B10-trial-ontology.md
@@ -13,3 +13,5 @@ touches:
   - docs/v2/COMPONENTS.md
-may_modify_tests: []
+may_modify_tests:
+  - v2/tests/mnemosyne/test_store_migrate.py
+  - v2/tests/mnemosyne/test_store_migrate_b09a.py
 ```
@@ -18,2 +20,4 @@ may_modify_tests: []
 
+*Amended 17 Dec 2026 — the founder's answer to B10's halt, option (a): "Spec change: let B10 edit B09's two migration test files so they stop assuming theirs is the only file, without weakening any check." B10 may now edit `v2/tests/mnemosyne/test_store_migrate.py` and `v2/tests/mnemosyne/test_store_migrate_b09a.py`, and only so that they stop assuming `0001_foundation.sql` is the only file in `v2/migrations/` (see "Editing B09's two migration tests" below).*
+
 ## Why
@@ -39,2 +43,5 @@ The single most valuable number v1 produced was a count: the same strategy score
 
+## Editing B09's two migration tests (amendment, option (a))
+`test_store_migrate.py` and `test_store_migrate_b09a.py` may be edited only so that they stop assuming B09's `0001_foundation.sql` is the only file in `v2/migrations/`. No check is weakened: every test keeps checking the same behaviour at least as strictly; no test or assertion is removed, nothing is skipped or xfailed. Any other change to them is outside this amendment: halt.
+
 ## Deliver
````

### `docs/v2/build/specs/B15-data-loaders.md`

By #130.

````diff
diff --git a/docs/v2/build/specs/B15-data-loaders.md b/docs/v2/build/specs/B15-data-loaders.md
index 38d270d..aabaed3 100644
--- a/docs/v2/build/specs/B15-data-loaders.md
+++ b/docs/v2/build/specs/B15-data-loaders.md
@@ -4,3 +4,3 @@ title: Data IV — file loaders (Kraken candles, Bitstamp minute set)
 size: S
-model: opus
+model: sonnet
 who: loop
````

### `docs/v2/build/specs/B16-costs.md`

By #130, #203.

````diff
diff --git a/docs/v2/build/specs/B16-costs.md b/docs/v2/build/specs/B16-costs.md
index 5120a78..318fc51 100644
--- a/docs/v2/build/specs/B16-costs.md
+++ b/docs/v2/build/specs/B16-costs.md
@@ -4,3 +4,3 @@ title: Costs — venue fee schedules, cost components, 2x and adverse-funding st
 size: M
-model: opus
+model: sonnet
 who: loop
@@ -19,2 +19,4 @@ may_modify_tests: []
 
+*Amended 24 Dec 2026 (the founder's answer to B16's halt, option (a): "Require full breakdowns for trade pricing, stress and profit or loss results, while allowing venue loading and standalone fee calculations."). Deliver 7 as first written asked every public function in `costs/` to return a full `CostBreakdown`, which Deliver 3 (`fees_per_side`) and Deliver 6 (`fees_in_bps`, a number in basis points) cannot meet. Deliver 7 now covers trade pricing, stress and any profit-or-loss result; venue loading, `fees_per_side` and `fees_in_bps` are exempt.*
+
 ## Why
@@ -37,3 +39,3 @@ At a few trades a day, costs are the same size as the edge. The fees on the cont
 6. `costs/units.py`: `fees_in_bps(venue, price)`: round-trip fixed fees as basis points of notional at a given price.
-7. A test that every public function in `costs/` returns a full `CostBreakdown`: no function returns a P&L without one (the "no cost-free path" rule).
+7. A test that every public function in `costs/` that prices a trade, applies a stress or returns a profit or loss (`price_trade`, `stress`, and any later function that returns a P&L) returns a full `CostBreakdown`: no function returns a P&L without one (the "no cost-free path" rule). Venue loading and validation, `fees_per_side` and `fees_in_bps` are exempt: they return a venue, fees or a number in basis points, never a P&L.
````

### `docs/v2/build/specs/B17-slippage-method.md`

By #213, #215.

````diff
diff --git a/docs/v2/build/specs/B17-slippage-method.md b/docs/v2/build/specs/B17-slippage-method.md
index e59dc5a..4f0ac4a 100644
--- a/docs/v2/build/specs/B17-slippage-method.md
+++ b/docs/v2/build/specs/B17-slippage-method.md
@@ -9,4 +9,4 @@ ticks: 2
 touches:
-  - v2/src/chronos2/costs/**
-  - v2/tests/costs/**
+  - v2/src/chronos2/slippage/**
+  - v2/tests/slippage/**
   - docs/v2/COMPONENTS.md
@@ -17,2 +17,6 @@ may_modify_tests: []
 
+> **Amended 24 Dec 2026** — the founder's answer to B17's halt, option (a): "Use the combined size of both trades, giving a half-spread of 11.847826 on Tape A." Each gap between consecutive opposite-aggressor trades is weighted by the two trades' combined size; Tape A's known answer is added below.
+
+> **Amended 26 Dec 2026** — the founder's answer to B17's second halt: "put the measuring code in its own package outside costs/, and leave B16's test unchanged." B16's `test_no_cost_free_path` requires every public function in `costs/` to return a `CostBreakdown`; this build's functions return other things. The code and tests move to `chronos2/slippage/` and `v2/tests/slippage/`. No known answer changes. The ladder row gains `extra_ticks: 1`, because the round that found this was refused by the runner and its halt was lost, which used up a tick.
+
 ## Why
@@ -25,8 +29,8 @@ B16 takes spread and slippage as inputs. Something has to produce them from real
 ## Deliver
-1. `costs/measure.py`:
+1. `slippage/measure.py` (a new package, `chronos2/slippage/`, with its own `__init__.py`; it may import from `costs/` but adds nothing to it):
    - `Tape`: a validated frame of trades: `at` (tz-aware UTC), `price`, `size`, `aggressor` (`buy` or `sell`), in arrival order.
    - `walk_cost(tape, side, notional, window_start, window_end) -> WalkResult`: consume the trades a market order of `notional` on `side` would have matched inside the window (a buy matches trades whose aggressor is `buy`), in order; return the volume-weighted price paid, the reference price (**the first print on the same side** in the window, so the result is the cost of walking the book and holds no spread; B16 charges the spread separately), the slippage in price units and in basis points, and `filled: bool` (false when the window didn't hold enough volume; never a silently partial answer).
-   - `effective_half_spread(tape, window) -> Decimal`: half the volume-weighted distance between consecutive opposite-aggressor trades in the window (a tape-only estimate, labelled as such).
+   - `effective_half_spread(tape, window) -> Decimal`: half the volume-weighted distance between consecutive opposite-aggressor trades in the window, each gap weighted by the combined size of its two trades (a tape-only estimate, labelled as such).
    - `impact_curve(tape, sides, notionals, windows)`: a table of median and 90th-percentile slippage by notional.
-2. Tests on synthetic tapes.
+2. Tests on synthetic tapes, in `v2/tests/slippage/`.
 
@@ -52,2 +56,3 @@ All values below [Certain — computed with exact decimals, 16 Nov]:
 - Same-timestamp prints: giving #1 and #2 the same timestamp changes nothing (order is arrival order; nothing is merged or dropped).
+- `effective_half_spread` over the window: the opposite-aggressor pairs are #2–#3 (gap 15, weight 0.07), #3–#4 (gap 25, weight 0.08) and #4–#5 (gap 30, weight 0.08); half of 5.45 / 0.23 = `11.847826086956…`, asserted to 1e-6.
 
@@ -60,3 +65,3 @@ All values below [Certain — computed with exact decimals, 16 Nov]:
 ## Not in this build
-Any real data · any number that goes into a venue file · maker fills and markout.
+Any real data · any number that goes into a venue file · maker fills and markout · any change under `costs/` or to B16's tests (`test_no_cost_free_path` stays as it is).
````

### `docs/v2/build/specs/B18-fragmentation-warning.md`

By #212.

````diff
diff --git a/docs/v2/build/specs/B18-fragmentation-warning.md b/docs/v2/build/specs/B18-fragmentation-warning.md
index 5f5caf7..115a3bf 100644
--- a/docs/v2/build/specs/B18-fragmentation-warning.md
+++ b/docs/v2/build/specs/B18-fragmentation-warning.md
@@ -19,2 +19,4 @@ may_modify_tests: []
 
+*Amended 24 Dec 2026 (B05M), the founder's answer to B18's halt, option (a): "a word-valued setting overlaps when the two hypotheses share at least one value on it; number settings keep the lowest-to-highest rule." Rule 3 below now says so.*
+
 ## Why
@@ -30,3 +32,3 @@ Two hypotheses are **siblings** when all four hold:
 2. same set of grid axis names;
-3. on every axis, their value ranges overlap: `max(min_a, min_b) <= min(max_a, max_b)`;
+3. on every axis, their value ranges overlap: `max(min_a, min_b) <= min(max_a, max_b)` for an axis whose values are numbers; for an axis whose values are words (B10 allows them, e.g. `mode: ["fast", "slow"]`), they overlap when the two hypotheses share at least one value on it;
 4. registered within `fragmentation_window_days` of each other (90, read from the protected file through `core.protected`; this build doesn't change that file).
````

### `docs/v2/build/specs/B19-generator.md`

By #89.

````diff
diff --git a/docs/v2/build/specs/B19-generator.md b/docs/v2/build/specs/B19-generator.md
index ccdd24a..144ffe4 100644
--- a/docs/v2/build/specs/B19-generator.md
+++ b/docs/v2/build/specs/B19-generator.md
@@ -19,2 +19,4 @@ may_modify_tests: []
 
+*Amended 14 Dec (founder decision, after PR #88's first CI run): the floats in a generated frame can differ in the last bit between machines and numpy builds (`np.exp`, `np.log`), so cross-machine parity is now exact on everything that is not a float and within 1e-12 on floats. `snapshot_hash` stays in the oracle as a recorded fingerprint; it is no longer asserted across machines.*
+
 ## Why
@@ -28,5 +30,7 @@ To know whether a validation check works, you test it on made-up markets where y
 2. The 5 v1 tests, imports changed only.
-3. Oracle: `v2/tools/v1_oracle/dump_generator.py` (v1 environment) writes, for the exact argument sets the six touchstones use (seeds 314, 271, 20260202, 20260303, 20260404; windows and Sharpe targets as in v1's `touchstones.py`) plus 5 small extra cases, the `snapshot_hash` of each generated frame and its realised Sharpe. B01's `v1-oracle` job picks it up automatically.
+3. Oracle: `v2/tools/v1_oracle/dump_generator.py` (v1 environment) writes, for the exact argument sets the six touchstones use (seeds 314, 271, 20260202, 20260303, 20260404; windows and Sharpe targets as in v1's `touchstones.py`) plus 5 small extra cases, v1's generated frame itself, every column, one **Parquet** file per case under `v2/tests/known_answers/v1_oracle/` (zstd-compressed, written with pyarrow, which v1 and v2 both already depend on and v2's own store uses; no new library; written so that the same frame always gives the same bytes; founder decision 14 Dec: compressed binary, not JSON), its `snapshot_hash` (a recorded fingerprint, not asserted across machines) and its realised Sharpe. B01's `v1-oracle` job picks it up automatically.
 4. `tests/fixtures/test_generator_parity.py`.
 
+Oracle size, measured on 14 Dec in the v1 environment for the 10 cases (95,374 rows): **5.2 MB** as zstd Parquet (pyarrow 24.0.0; two writes of the same frame gave identical bytes). For comparison: npz 4.0 MB, but its zip entries carry the write time, so its bytes change on every run; JSON about 12 MB. The JSON oracle file keeps, per case, the arguments, the number of bars, `snapshot_hash` and realised Sharpe.
+
 ## Steps
@@ -36,4 +40,10 @@ To know whether a validation check works, you test it on made-up markets where y
 - The 5 ported tests pass.
-- **Parity:** for every oracle case, v2's frame has the same `snapshot_hash` as v1's (exact). If hashes differ only because numpy's random methods changed between the two environments, that is the halt condition below, not something to paper over.
-- **Determinism:** the same seed twice gives the same hash; a different seed gives a different one.
+- **Parity** (amended 14 Dec): for every oracle case, v2's frame matches v1's recorded frame:
+  - **exactly** on everything that is not a float: the column names and their order, the dtypes, the number of rows, `open_time` and `is_final`;
+  - **within `rtol=1e-12`, `atol=1e-12`** on every float column (`open`, `high`, `low`, `close`, `volume`), element by element (`numpy.testing.assert_allclose` or equal);
+  - realised annual Sharpe **within 1e-12** of v1's (absolute), with NaN equal to NaN (the two-bar case).
+
+  `snapshot_hash` is recorded in the oracle but **not asserted** between v1's machine and v2's. A difference beyond these tolerances is a real difference, not rounding; if it comes from numpy's random methods changing between the two environments, that is the halt condition below, not something to paper over.
+- **The parity tests catch a real bug:** each of these, planted in v2's port, turns them red: prices shifted by one bar; the sign of the log-returns flipped. Shown red, then reverted and shown green, in the report.
+- **Determinism:** on one machine, the same seed twice gives the same hash; a different seed gives a different one.
 - **The planted answer is there** (v1's own known-answer test, ported unchanged): for each rung of v1's Sharpe ladder, 1,000 frames of 35,040 hourly bars, seeds drawn from `numpy.random.SeedSequence(2026)` exactly as v1 draws them; the **mean** realised annual Sharpe is within **±0.05** of the target. (One frame can't show this: a single 4-year draw is off target by about ±0.5. And seed 314 belongs to a regime world, where the target isn't one number.) This test is slow; it stays in the suite, unskipped.
@@ -46,3 +56,3 @@ Touchstone definitions (B20) · intraday-style planted edges (phase 4, B52: new
 ## Halt if
-- Hash parity fails because of a numpy version difference in random number methods. Report which method and both versions. The options (pin numpy for fixtures; commit generated frames as files; accept statistical equivalence and re-pin every touchstone) are not equivalent, and the founder's reviewer-of-record for statistics (Claude under V2-D25) decides with the evidence at a gate, not inside the build.
+- Parity (as amended above) fails because of a numpy version difference in random number methods. Report which method and both versions. The options (pin numpy for fixtures; commit generated frames as files; accept statistical equivalence and re-pin every touchstone) are not equivalent, and the founder's reviewer-of-record for statistics (Claude under V2-D25) decides with the evidence at a gate, not inside the build.
````

### `docs/v2/build/specs/B20-touchstone-fixtures.md`

By #130.

````diff
diff --git a/docs/v2/build/specs/B20-touchstone-fixtures.md b/docs/v2/build/specs/B20-touchstone-fixtures.md
index 3b29306..e887528 100644
--- a/docs/v2/build/specs/B20-touchstone-fixtures.md
+++ b/docs/v2/build/specs/B20-touchstone-fixtures.md
@@ -4,3 +4,3 @@ title: Touchstones as pre-registered fixtures (written down, not run)
 size: M
-model: opus
+model: sonnet
 who: loop             # merges only with the founder's approval: it creates founder-owned files
````

### `docs/v2/build/specs/B21-cost-feasibility.md`

By #130, #214.

````diff
diff --git a/docs/v2/build/specs/B21-cost-feasibility.md b/docs/v2/build/specs/B21-cost-feasibility.md
index 3ea1f80..b67f5ed 100644
--- a/docs/v2/build/specs/B21-cost-feasibility.md
+++ b/docs/v2/build/specs/B21-cost-feasibility.md
@@ -4,3 +4,3 @@ title: Costs vs typical price moves by holding time (proposal P-12)
 size: S
-model: opus
+model: sonnet
 who: loop
@@ -18,2 +18,4 @@ may_modify_tests: []
 
+*Amended 24 Dec 2026 (the founder, on B21's halt for missing data): the Bitstamp set's licence corrected (its data is CC BY-SA 4.0 and CC BY 4.0, not MIT), its attribution added, the source pinned to one commit with the SHA-256 of both files, the files' place on the server named, and the rule that no raw or cut data is ever committed. The founder puts the files in place before answering the halt.*
+
 ## Why
@@ -26,3 +28,31 @@ One of, in this order:
 1. A Kraken BTC/USD 1-minute OHLCVT file supplied by the founder (loaded with B15's Kraken loader; this is also the real-file check that lets its `VERIFIED_AGAINST_REAL_FILE` become true, with the evidence file).
-2. If none has been supplied when this build is reached: the public Bitstamp minute set the audit used (`ff137/bitstamp-btcusd-minute-data`, MIT), loaded with B15's Bitstamp loader, every output labelled "Bitstamp, not Kraken".
+2. If none has been supplied when this build is reached: the public Bitstamp minute set the audit used, loaded with B15's Bitstamp loader, every output labelled "Bitstamp, not Kraken". Details below.
+
+### The Bitstamp set: source, files, licence
+
+- **Source, pinned:** `github.com/ff137/bitstamp-btcusd-minute-data` at commit `812b2457b5ebf23d47236307080cc22d3bfded70` (24 Dec 2026). Two files [Certain — downloaded and hashed 24 Dec; each matches the git blob at that commit]:
+
+  | File in the set | SHA-256 | Rows |
+  |---|---|---|
+  | `data/historical/btcusd_bitstamp_1min_2012-2025.csv.gz` | `1be152060b39327b669cbed236eeb283191fadaf3862f76c1e974be54ceb1a20` | to 7 Jan 2025 00:00 UTC |
+  | `data/updates/btcusd_bitstamp_1min_latest.csv` (at that commit; the file grows daily) | `860f1196467e3bef04c6c9e1bc220375083cc1379acef92db2a0c49de6b3f573` | from 7 Jan 2025 00:01 UTC |
+
+- **On the server:** the founder decompresses the first, cuts both into calendar-year files that keep only 1 Jan 2020 00:00 to 31 Mar 2026 23:59 UTC (nothing from the sealed period is ever stored), and puts them, read-only to the build, in `/var/lib/chronos-codex/inbox/bitstamp-812b245/`, with `SOURCE.txt` (the pin, the hashes and the attribution). Every file keeps the set's header and rows byte for byte. **The build checks each file's SHA-256 before loading it; any mismatch halts.**
+
+  | File | SHA-256 | Data rows |
+  |---|---|---|
+  | `bitstamp_btcusd_1min_2020.csv` | `1e8febc4ba08ee0a15d96ee125340a0d9f58de419c91020d335d43ab6560aeb4` | 527,040 |
+  | `bitstamp_btcusd_1min_2021.csv` | `f2f3984d8f573ce3ce23285336ed86b031932f2d078729843a74d7060e3edf9b` | 525,600 |
+  | `bitstamp_btcusd_1min_2022.csv` | `4b1d1c680fa12580b30a04aad95472a67647263700dba11ae79b41eaed3babab` | 525,600 |
+  | `bitstamp_btcusd_1min_2023.csv` | `678817164493526e3b85365596e0d897eea7a4a02204a7861bc574560248b681` | 525,600 |
+  | `bitstamp_btcusd_1min_2024.csv` | `db1800cb417c79575feb9ad4db4bf6d22680fb46b910a8dd12b6d0a3a22b0423` | 527,040 |
+  | `bitstamp_btcusd_1min_2025.csv` | `6ccb235d114a284f984777e658050f5aa31b6c7dfb9e40576779a4140da0d6dd` | 525,600 |
+  | `bitstamp_btcusd_1min_2026.csv` (to 31 Mar) | `cbd65caacef8c883791a6e26b6814828ce57a4c5e280eb6501eb391cb402ad39` | 129,600 |
+
+  Each file is loaded in turn with `load_bitstamp_minute(path, root=…)` into a store root under the repository's `data/` folder, which git ignores. The 2026 file is loaded so the door's footprint shows the seal holding; B21's years stop at 2025 either way.
+- **Licence: not MIT.** The set's MIT licence covers its code only. Its `DATA_LICENSE` at that commit [Certain — read]: rows to 7 Jan 2025 00:00 UTC are derived from Kaggle's "Bitcoin Historical Data" (version 706) and are **CC BY-SA 4.0**; rows from 7 Jan 2025 00:01 UTC were collected from Bitstamp's public API by the set's own tooling and are **CC BY 4.0**; a file that joins the two (here, `2025`) is CC BY-SA 4.0. The set is not affiliated with Bitstamp.
+- **Attribution,** copied word for word into `RESULTS.md` under its tables:
+  > Price data: "Zielak (mczielinski), Bitcoin Historical Data, Kaggle" (CC BY-SA 4.0), and "Bitstamp BTC/USD minute data, github.com/ff137/bitstamp-btcusd-minute-data" (CC BY 4.0), commit 812b245. Cut to 2020-01-01 to 2026-03-31 UTC; summary statistics only. Not affiliated with or endorsed by Bitstamp Ltd.
+- **Never commit the data.** No raw, cut or stored file of the set goes into this public repository, in any form; the build commits code, tests, `PREREGISTERED.md` and `RESULTS.md` (tables of summary numbers). The report states that `git status --ignored` shows the store only under `data/`.
+- **Filled minutes.** From 7 Jan 2025 the set fills minutes Bitstamp's API omits with flat zero-volume candles (listed in the set's provenance sidecar); 2025 has 5,918 zero-volume minutes of 525,600. `RESULTS.md` states the count of zero-volume minutes per year in one line.
 
@@ -49,3 +79,3 @@ Either way the data goes through the door, so nothing from 1 Apr 2026 onward can
 - **Seal:** asking the script for a year that reaches past 31 Mar 2026 fails at the door, not in the script.
-- **Reproduces the audit:** if run on the Bitstamp set for 2024, the 1-hour median absolute move is 24.4 bps and the mean 37.0 bps (± 0.5 bps) [Certain — pre-build audit run]. If run on Kraken data the numbers will differ somewhat; the report shows both sets side by side when both are available.
+- **Reproduces the audit:** if run on the Bitstamp set for 2024, the 1-hour median absolute move is 24.4 bps and the mean 37.0 bps (± 0.5 bps) [Certain — pre-build audit run; re-run 24 Dec on the pinned 2024 file above, close-to-close over clock hours: 24.37 and 37.04 bps]. If run on Kraken data the numbers will differ somewhat; the report shows both sets side by side when both are available.
 - `RESULTS.md` states the horizon H, or states plainly that no horizon up to 24 h meets the rule.
@@ -57,2 +87,3 @@ Any strategy, signal or filter · measured spreads (the placeholder column says
 - Neither data source is reachable from the session.
+- A Bitstamp file's SHA-256 differs from the table above.
 - The result contradicts the audit's direction (short holds looking cheap): re-check the units before believing it, then report it either way.
````

### `docs/v2/build/specs/B22-sabotage-harness.md`

By #130, #182.

````diff
diff --git a/docs/v2/build/specs/B22-sabotage-harness.md b/docs/v2/build/specs/B22-sabotage-harness.md
index 98d6f9e..8b7e785 100644
--- a/docs/v2/build/specs/B22-sabotage-harness.md
+++ b/docs/v2/build/specs/B22-sabotage-harness.md
@@ -4,3 +4,3 @@ title: Sabotage harness — break the code on purpose and count what the tests m
 size: S
-model: opus
+model: sonnet
 who: loop
@@ -18,2 +18,4 @@ may_modify_tests: []
 
+*Amendment, 22 Dec 2026, the founder's answer to B22's halt (pull request #177): option (a), "Compare file names and contents before and after each run, leaving the Git check to the runner." The builder may not run Git, so the check that the real tree is left unchanged no longer calls `git status`: the tool's tests compare the real tree's file names and contents before and after each run. Whether the working tree is clean in Git's sense is left to the runner. Nothing else in this spec changes.*
+
 ## Why
@@ -69,3 +71,3 @@ Expected, exactly [Certain — the 11 mutations were applied by hand and run, 16
 - Two runs with the same seed list the same mutations in the same order; with a budget of 5, seeds 1 and 2 give different samples (if they happen to coincide, that is reported and the test uses seeds 1 and 3; no other seed is tried).
-- After any run, `git status` on the real tree is clean (asserted).
+- After any run, the real tree is unchanged (asserted): the set of file names under it and every file's contents are the same after the run as before it. The test does not run Git; the Git check is left to the runner.
 - A mutation that makes a test hang is reported as caught by timeout, and the run continues (tested with a toy `while` loop added in the test for the tool, not in the toy above).
````

### `docs/v2/build/specs/B46-sealed-look-ledger.md`

By #204.

````diff
diff --git a/docs/v2/build/specs/B46-sealed-look-ledger.md b/docs/v2/build/specs/B46-sealed-look-ledger.md
index f6b5616..8d58b48 100644
--- a/docs/v2/build/specs/B46-sealed-look-ledger.md
+++ b/docs/v2/build/specs/B46-sealed-look-ledger.md
@@ -98,2 +98,9 @@ Tests in this build create `edge_config` hashes as plain strings (the table and
 
+## Known item, recorded here from B15 (the founder, 23 Dec)
+
+- **The footprint should name its source directly.** B15's spec asked for the Bitstamp footprint to name `source = "bitstamp"`, but B14's `Footprint` has no `source` field, and `door.py` was outside B15's `touches`.
+  - Today a footprint reaches its source only through its snapshot hash, which the loader's record (`v000N.source.json`) ties to `source`. Two series holding identical bars can't be told apart that way (Codex, P1 on #202).
+  - The founder cleared this as a B15 deviation on 23 Dec and asked for it to be done by a later build that touches `door.py`. This is the next spec that lists `door.py`, and it already adds a field to the footprint (the look id).
+  - **It isn't in Deliver yet.** Whether B46 takes it (a `source` field on `Footprint`, filled from the series key, with a test that two sources with identical bars give different footprints) is the founder's decision when this spec is next reviewed.
+
 ## Not in this build
````

### `docs/v2/build/specs/B47-edge-check-core.md`

By #211.

````diff
diff --git a/docs/v2/build/specs/B47-edge-check-core.md b/docs/v2/build/specs/B47-edge-check-core.md
index 858ad2a..92e63bd 100644
--- a/docs/v2/build/specs/B47-edge-check-core.md
+++ b/docs/v2/build/specs/B47-edge-check-core.md
@@ -17,2 +17,4 @@ touches:
   - docs/v2/COMPONENTS.md
+  - v2/src/chronos2/costs/stress.py                     # V2-D58: the adverse run charges max(observed, adverse)
+  - v2/tests/costs/test_stress_floor.py                 # new: V2-D58's known answers
 may_modify_tests: []
@@ -22,2 +24,4 @@ may_modify_tests: []
 
+*Amended 24 Dec 2026 (V2-D58, the founder's decision on O-26): the adverse-funding run charges, per trade, the larger of the observed funding and the adverse charge. B16's `stress(…, "adverse_funding")` replaced observed funding with the adverse charge even when observed cost more (review of #200). This build is the first whose verdict uses the adverse run, so it carries the change: Deliver 5, two files added to `touches`, three known answers.*
+
 ## Why
@@ -59,3 +63,3 @@ The edge check is the centre of Chronos: the one place that says "this strategy
 - `net_x2` = the same with B16's `stress(…, "x2_frictions")` applied to each trade: frictions multiplied by the protected `stress_friction_multiplier` (2.0), funding and basis unchanged. One source for the multiplier.
-- `net_adverse`, only where the venue's contract has funding: frictions at 1×, and funding replaced by B16's `stress(…, "adverse_funding")`. If the adverse level isn't set yet, it is unavailable.
+- `net_adverse`, only where the venue's contract has funding: frictions at 1×, and funding as B16's `stress(…, "adverse_funding")` gives it after Deliver 5: the larger of the trade's observed funding and the adverse charge (V2-D58). If the adverse level isn't set yet, it is unavailable.
 - Pass: all of those that apply are `> 0`. (`net_x1 > 0` can never fail on its own when frictions are non-negative. It is kept because the master doc states it, and noted here as deliberate redundancy.)
@@ -88,3 +92,4 @@ Warnings (subperiods, trade count, capacity, fragmentation) are carried in the v
 4. `moirai/edge/gather.py`: `gather_c1`, `gather_c2`, `gather_c3` from the store and the cost model. `moirai/edge/run.py`: `run_edge_check(config_hash)`, which gathers C1–C3, leaves C4–C6 empty (so every real run ends `INCOMPLETE` until B48), decides, and stores the verdict.
-5. Tests.
+5. **V2-D58 in `costs/stress.py`:** in mode `adverse_funding`, a trade's funding becomes `max(observed funding, adverse charge)`, where the adverse charge is computed as now (never below zero, charged whatever the side). No funding (MBT): unchanged, the 1× breakdown. `FundingLevelNotSet`: unchanged. `test_costs.py`'s `test_adverse` keeps passing unmodified: its trades' observed funding (+0.15 long, −0.15 short) is below the 0.60 adverse charge. New tests in `v2/tests/costs/test_stress_floor.py`.
+6. Tests.
 
@@ -95,2 +100,4 @@ Warnings (subperiods, trade count, capacity, fragmentation) are carried in the v
 
+**V2-D58, the adverse run's floor** (adverse rate 0.004% an hour, 3 contracts of 0.01 BTC at 100,000, 5 hours, so the adverse charge is 0.60, as B16's spec): observed funding 0.90 (a cost) → 0.90; observed 0.15 → 0.60; observed −0.15 (income) → 0.60. Frictions are untouched in every case.
+
 **The decision table** (`decide`, pure). Unless a row says otherwise: years 8.0 available, 6.18 needed; `dsr 0.97`; `net_x1 +7`, `net_x2 +3`, no funding; `null_p 0.01` with 1,000 draws; rule `test_rule` passes, no lone spike; sealed: 250 trades, `net_x2 +2`.
````

### `docs/v2/build/specs/README.md`

By #94, #104, #124, #211.

````diff
diff --git a/docs/v2/build/specs/README.md b/docs/v2/build/specs/README.md
index fdf0d14..865808d 100644
--- a/docs/v2/build/specs/README.md
+++ b/docs/v2/build/specs/README.md
@@ -10,2 +10,4 @@ One file per build. A build session reads: `CLAUDE.md` (automatic), the master d
 
+*Revised 24 Dec, **V2-D57** (the founder's instruction): forks, halts and merges no longer always wait for the founder. A plain script sorts each into a level; level 3 stays the founder's, and it is a short list: no workable option; real money or access (spending, accounts, tokens, security, anything live); making it easier to pass (loosening a test, an acceptance check, a validation threshold or a risk limit) or opening sealed data; replacing the broker, the trading engine or a market; the director's own rules, code, workflows and permissions; gates and `main`. Statistics, costs and architecture details are level 1 or 2. Level 1 is the script's and level 2 the director's, from when B04A and B04B are built and switched on. On statistics, costs, validation and risk the director chooses alone only where the result is equally strict or stricter. Builder rule 9 and reviewer rule 6 say so below.*
+
 ## The header
@@ -51,3 +53,3 @@ Nobody on a build branch may change: the master doc, a spec, the ladder, the blu
 8. **The report is for a non-technical reader first.** First paragraph: what now exists that didn't before, in plain words. Then: red-then-green evidence; every deviation from the spec (there should be none); "For the gate" (status-board changes, new traps, adopted libraries, open questions); the actuals (ticks used, lines of code and tests, wall-clock time).
-9. **Halt, don't improvise,** when: the spec is ambiguous or wrong · two reasonable designs would give different results · a known answer can't be reproduced · the size budget won't hold · anything conflicts with the master doc · a protected value would have to change. Halting = set the status to `halted` with a one-paragraph reason and the options you see, push, stop.
+9. **Halt, don't improvise,** when: the spec is ambiguous or wrong · two reasonable designs would give different results · a known answer can't be reproduced · the size budget won't hold · anything conflicts with the master doc · a protected value would have to change. Halting = set the status to `halted` with a reason and the options you see, push, stop. **Who answers follows V2-D57's levels:** the founder for level 3 and anything unsure whether it is level 3; the director for level 2 once it is switched on (B04B); the script for a ticks halt's one extra tick (level 1, B04A). Until then, the founder answers every halt. The builder's job doesn't change: it halts the same way and never answers its own halt. **The reason and options are what the founder reads in the halt notice (B05M), so they are plain words:** `halt_reason` is one sentence on what happened, then the question, ending in "?", at most 50 words; `halt_options` are at most three, each at most 25 words; neither has code, backticks or file paths (the technical detail goes in the report, under "Halt"). An option that needs the spec changed begins with exactly `Spec change: `. Entries beginning `RECORD` are the record of earlier halts, not options.
 
@@ -62,3 +64,3 @@ The reviewer is a different session from the builder, on Opus, and has not seen
 5. Write `reviews/<id>-r<round>.md`: the code commit reviewed (its hash), verdict `PASS` or `CHANGES`, findings as a numbered list (each with file, line, what is wrong, what the spec says), and what you broke in step 3 and which test caught it. **"The code commit reviewed" means the last commit carrying `Chronos-Role: builder`, whatever that commit touched** — that is what B02's `roles` guard compares against before it accepts a `passed` or `merged` status, and filling the field with the last commit that changed *code* turns the guards red. It has caught reviewers on B02, B03 and B04 round 1 (`reviews/B04-r1.md` finding 10; the founder chose this wording on 20 Nov). Record the last commit that changed code or tests as a second field, as `templates/review.md` asks, and say whether code and tests are identical at both.
-6. `PASS` → set the status to `passed`. **Builds B01–B05: stop here; the founder merges** (until B05 nothing on GitHub stops a wrong merge, so he is the check; HANDBOOK §1A). **Then somebody records the merge,** because "done" means `status/<id>.json` with state `merged` on `v2-build` (B03's rule) and nothing here used to assign that write for B01–B05 — which is why B01A and B02 both sat merged-in-fact and `passed`-on-paper. The reviewer does it if still in session when the founder merges; otherwise the next session of any kind does, as a `doc/…` pull request that sets the state to `merged` and fills the build's "Merged (UTC)" cell in `LEDGER.md`. It is a `doc/…` branch because the build branch is gone by then. From B06: when the automatic checks are green on that commit: add one last commit that writes the ledger row and sets the status to `merged`, wait for green again, then squash-merge into `v2-build`. (If a session dies between that commit and the merge, the next tick sees `merged` on an unmerged branch and finishes the merge.) **If the pull request touches founder-owned files, stop after that last commit:** GitHub won't merge it without the founder's review, and anything pushed after he approves cancels his approval. The loop lists it as waiting on him and merges it, without pushing, once he has approved. `CHANGES` → set `changes_requested`. A second `CHANGES` on the same build → `halted`. **Only a blocking finding can produce `CHANGES`** (see "Severity" below), so only blocking findings count toward that second-round halt.
+6. `PASS` → set the status to `passed`. **Builds B01–B05: stop here; the founder merges** (until B05 nothing on GitHub stops a wrong merge, so he is the check; HANDBOOK §1A). **Then somebody records the merge,** because "done" means `status/<id>.json` with state `merged` on `v2-build` (B03's rule) and nothing here used to assign that write for B01–B05 — which is why B01A and B02 both sat merged-in-fact and `passed`-on-paper. The reviewer does it if still in session when the founder merges; otherwise the next session of any kind does, as a `doc/…` pull request that sets the state to `merged` and fills the build's "Merged (UTC)" cell in `LEDGER.md`. It is a `doc/…` branch because the build branch is gone by then. *(Amended 15 Dec, B05F, for record pull requests only: when a `claude/*` pull request is merged into `v2-build`, the `v2-record-merge` workflow opens `doc/<id>-merged`. It changes only `status/<id>.json` (`needs_review` → `merged`) and that build's "Merged (UTC)" cell in `LEDGER.md`. The workflow squash-merges it with its own token, and only if the branch is the one it created, the diff is exactly that record, and every required check passed; otherwise it leaves the pull request for the founder with a comment. This allows no other automatic merge, except one: *(amended 15 Dec, B05H)* when the repository variable `AUTO_MERGE` is exactly `on`, the loop may squash-merge a `claude/*` pull request with its own token, only if all five required checks passed on the head, Codex reviewed the head commit and left zero inline comments of any severity on it, the build's size is S or M, and no path it changes has an owner in `.github/CODEOWNERS`; otherwise it labels the pull request `ready-to-merge` and notifies the founder. If that workflow fails, or a `chronos-halt` issue is open, the record is made by hand as above.)* From B06: when the automatic checks are green on that commit: add one last commit that writes the ledger row and sets the status to `merged`, wait for green again, then squash-merge into `v2-build`. (If a session dies between that commit and the merge, the next tick sees `merged` on an unmerged branch and finishes the merge.) **If the pull request touches founder-owned files, stop after that last commit:** GitHub won't merge it without the founder's review, and anything pushed after he approves cancels his approval. The loop lists it as waiting on him and merges it, without pushing, once he has approved. *(Amended 24 Dec, V2-D57; in force when B04A is built: a build merges by itself when every required check passes, the other vendor has no open P0 or P1 on the head, it follows its merged spec, and it touches nothing on the level 3 list (the level script's hard path rules; where it edits an existing test, the reviewer must confirm the test is not weaker). P2 and P3 findings are logged and never hold a pull request. A level 3 pull request is never merged by the loop: it waits for the founder. **Every review of a spec change, and of a build that edits an existing test, also answers one question: "does this make it easier for a strategy or a build to pass?" Yes or unsure makes it level 3.**)* `CHANGES` → set `changes_requested`. A second `CHANGES` on the same build → `halted`. **Only a blocking finding can produce `CHANGES`** (see "Severity" below), so only blocking findings count toward that second-round halt.
 7. The reviewer never edits code or tests, even for a one-character fix. Two things it **does** do instead: for every blocking finding it writes the **exact patch** into the review — the file, the line, the text as it is and the text it should be — so the builder round is mechanical rather than a re-diagnosis; and it **corrects the record itself** for non-blocking findings, which means it may edit `docs/v2/build/reports/<id>.md` and the build's `docs/v2/CHANGELOG.md` section where they are inaccurate. Every such correction is marked in place, says what the text previously said and why it was wrong, and is listed in the review under a "Role deviation" heading so the gate audit finds a reason rather than an anomaly. Code and tests remain untouchable: a reviewer that edits them is reviewing its own work.
````

### `docs/v2/build/templates/report.md`

By #186.

````diff
diff --git a/docs/v2/build/templates/report.md b/docs/v2/build/templates/report.md
index 6bb5453..cd58314 100644
--- a/docs/v2/build/templates/report.md
+++ b/docs/v2/build/templates/report.md
@@ -158,3 +158,3 @@ build. So anything that belongs in it goes here:
 | Tests | ≤ <300\|600> lines | <n> strict; <n> raw; <n> test cases |
-| Files touched | ≤ <8\|14> | <n> (<how you counted>) |
+| Files touched | ≤ <8\|14> | <n> (<how you counted>; the report, CHANGELOG and status file don't count, BLUEPRINT 2.7) |
 | New outside libraries | ≤ <0-1\|2> | <n> |
@@ -168,6 +168,8 @@ building session, or the branch end to end. <n> commits, each carrying
 <!--
-If anything here is over its cap, say so plainly, state the multiple, and say
-when the founder cleared it. Builder rule 9 makes a size overrun a halt that
-only he clears, and it goes to him at the point it becomes clear — not at the
-end, and never left for him to find in this table.
+If anything here is over its cap, say so plainly and state the multiple.
+Going over a line cap (code or tests) inside the tick budget is not a halt
+(V2-D54, BLUEPRINT 2.7): record it here and the reviewer checks it. Running
+out of ticks or going over the file cap is a halt that only the founder
+clears, and it goes to him at the point it becomes clear — not at the end,
+and never left for him to find in this table; say when he cleared it.
````

### `v2/pyproject.toml`

By #84, #102, #121.

````diff
diff --git a/v2/pyproject.toml b/v2/pyproject.toml
index 22efca8..f61ad4d 100644
--- a/v2/pyproject.toml
+++ b/v2/pyproject.toml
@@ -10,2 +10,3 @@ dependencies = [
     "pyarrow",
+    "psycopg[binary]>=3.3.9",
 ]
@@ -18,2 +19,9 @@ dev = [
 ]
+# B08: outside libraries used only as test oracles. Nothing under src/ may
+# import them (tests/test_oracles_are_test_only.py). Versions pinned by uv.lock.
+oracles = [
+    "arch",
+    "quantstats",
+    "ml4t-diagnostic",
+]
 
@@ -26,2 +34,7 @@ packages = ["src/chronos2"]
 
+# B09A: v2/migrations/ stays the source of truth; the wheel carries a copy
+# inside the package, which an installed chronos2 resolves for itself.
+[tool.hatch.build.targets.wheel.force-include]
+"migrations" = "chronos2/mnemosyne/migrations"
+
 [tool.pytest.ini_options]
````

### `v2/tests/tools/loop/conftest.py`

By #187.

````diff
diff --git a/v2/tests/tools/loop/conftest.py b/v2/tests/tools/loop/conftest.py
index 705b9e7..1670425 100644
--- a/v2/tests/tools/loop/conftest.py
+++ b/v2/tests/tools/loop/conftest.py
@@ -15,2 +15,3 @@ from __future__ import annotations
 
+import os
 import sys
@@ -18,2 +19,4 @@ from pathlib import Path
 
+import pytest
+
 REPO_ROOT = Path(__file__).resolve().parents[4]
@@ -24 +27,19 @@ if str(LOOP_DIR) not in sys.path:
 FIXTURES = Path(__file__).resolve().parent / "fixtures"
+
+
+@pytest.fixture
+def bare_repositories_allowed(monkeypatch):
+    """B05V: let git work inside a bare repository found by its current directory.
+
+    claude-code-action sets ``safe.bareRepository=explicit`` in the runner's global
+    git config, and the tests that opt in (``pytestmark``) run git, themselves or
+    through the code under test, inside the bare "origin" they make. This appends
+    git's own default, ``safe.bareRepository=all``, to ``GIT_CONFIG_COUNT``/``KEY``/
+    ``VALUE`` after any entries already there, as B05E's lock tests do. The code
+    under test inherits it through ``os.environ``. ``monkeypatch`` undoes it when
+    the test ends, so it changes git's config for that test only.
+    """
+    count = int(os.environ.get("GIT_CONFIG_COUNT") or 0)
+    monkeypatch.setenv("GIT_CONFIG_COUNT", str(count + 1))
+    monkeypatch.setenv(f"GIT_CONFIG_KEY_{count}", "safe.bareRepository")
+    monkeypatch.setenv(f"GIT_CONFIG_VALUE_{count}", "all")
````

### `v2/tests/tools/loop/test_lock.py`

By #91.

````diff
diff --git a/v2/tests/tools/loop/test_lock.py b/v2/tests/tools/loop/test_lock.py
index dd56365..3859770 100644
--- a/v2/tests/tools/loop/test_lock.py
+++ b/v2/tests/tools/loop/test_lock.py
@@ -41,2 +41,23 @@ PAIRS = 20
 
+def _git_env(base: dict[str, str]) -> dict[str, str]:
+    """``base`` plus one exception for these tests' own git subprocesses.
+
+    claude-code-action sets ``safe.bareRepository=explicit`` in the runner's
+    global git config for its session, and these tests run ``git -C <bare
+    repository>``, which that setting refuses. The exception
+    (``safe.bareRepository=all``, git's default) goes through
+    ``GIT_CONFIG_COUNT``/``KEY``/``VALUE``, after any entries already there, and
+    reaches only the subprocesses this file starts (B05E; the founder approved
+    this edit to a frozen test file on 14 Dec: it changes how the tests call
+    git, not what they check).
+    """
+    count = int(base.get("GIT_CONFIG_COUNT") or 0)
+    return {
+        **base,
+        "GIT_CONFIG_COUNT": str(count + 1),
+        f"GIT_CONFIG_KEY_{count}": "safe.bareRepository",
+        f"GIT_CONFIG_VALUE_{count}": "all",
+    }
+
+
 class BareRepoRefs:
@@ -74,3 +95,3 @@ class BareRepoRefs:
     def _env(self) -> dict[str, str]:
-        return {**os.environ, **self.IDENTITY}
+        return _git_env({**os.environ, **self.IDENTITY})
````

### `v2/tests/tools/loop/test_lock_by_push.py`

By #91.

````diff
diff --git a/v2/tests/tools/loop/test_lock_by_push.py b/v2/tests/tools/loop/test_lock_by_push.py
index dd47555..b86bc4a 100644
--- a/v2/tests/tools/loop/test_lock_by_push.py
+++ b/v2/tests/tools/loop/test_lock_by_push.py
@@ -44,2 +44,23 @@ FIXTURE_IDENTITY = {
 
+def _git_env(base: dict[str, str]) -> dict[str, str]:
+    """``base`` plus one exception for these tests' own git subprocesses.
+
+    claude-code-action sets ``safe.bareRepository=explicit`` in the runner's
+    global git config for its session, and these tests run ``git -C <bare
+    repository>``, which that setting refuses. The exception
+    (``safe.bareRepository=all``, git's default) goes through
+    ``GIT_CONFIG_COUNT``/``KEY``/``VALUE``, after any entries already there, and
+    reaches only the subprocesses this file starts (B05E; the founder approved
+    this edit to a frozen test file on 14 Dec: it changes how the tests call
+    git, not what they check).
+    """
+    count = int(base.get("GIT_CONFIG_COUNT") or 0)
+    return {
+        **base,
+        "GIT_CONFIG_COUNT": str(count + 1),
+        f"GIT_CONFIG_KEY_{count}": "safe.bareRepository",
+        f"GIT_CONFIG_VALUE_{count}": "all",
+    }
+
+
 def git(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
@@ -51,3 +72,3 @@ def git(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
         check=False,
-        env={**os.environ, **FIXTURE_IDENTITY},
+        env=_git_env({**os.environ, **FIXTURE_IDENTITY}),
     )
````

### `v2/tests/tools/loop/test_lock_release_marker.py`

By #91.

````diff
diff --git a/v2/tests/tools/loop/test_lock_release_marker.py b/v2/tests/tools/loop/test_lock_release_marker.py
index 3e7593c..5a0b09a 100644
--- a/v2/tests/tools/loop/test_lock_release_marker.py
+++ b/v2/tests/tools/loop/test_lock_release_marker.py
@@ -36,2 +36,23 @@ def load_cli():
 
+def _git_env(base: dict[str, str]) -> dict[str, str]:
+    """``base`` plus one exception for these tests' own git subprocesses.
+
+    claude-code-action sets ``safe.bareRepository=explicit`` in the runner's
+    global git config for its session, and these tests run ``git -C <bare
+    repository>``, which that setting refuses. The exception
+    (``safe.bareRepository=all``, git's default) goes through
+    ``GIT_CONFIG_COUNT``/``KEY``/``VALUE``, after any entries already there, and
+    reaches only the subprocesses this file starts (B05E; the founder approved
+    this edit to a frozen test file on 14 Dec: it changes how the tests call
+    git, not what they check).
+    """
+    count = int(base.get("GIT_CONFIG_COUNT") or 0)
+    return {
+        **base,
+        "GIT_CONFIG_COUNT": str(count + 1),
+        f"GIT_CONFIG_KEY_{count}": "safe.bareRepository",
+        f"GIT_CONFIG_VALUE_{count}": "all",
+    }
+
+
 def git(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
@@ -39,3 +60,3 @@ def git(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
     return subprocess.run(
-        cmd, capture_output=True, text=True, check=False, env=dict(os.environ)
+        cmd, capture_output=True, text=True, check=False, env=_git_env(dict(os.environ))
     )
````

### `v2/tools/guards/earlier_tests.py`

By #147.

````diff
diff --git a/v2/tools/guards/earlier_tests.py b/v2/tools/guards/earlier_tests.py
index b770c87..21c07fe 100644
--- a/v2/tools/guards/earlier_tests.py
+++ b/v2/tools/guards/earlier_tests.py
@@ -13,2 +13,9 @@ two ways of switching an earlier test off without editing it. So:
   nothing the pull request added there is present at all;
+* one exception (B05S): when the base spec lists a test under
+  ``v2/tests/tools/loop/``, ``v2/tools/loop/**`` is taken from the pull request
+  too, because the loop's tests import that folder the way every other test
+  imports the package. ``v2/tools/guards/**`` is never taken from it;
+* the hybrid tree is made a git repository with one throwaway commit of itself
+  (B05S), because B10's ``test_code_coordinate_of_this_repository`` reads its
+  own checkout. No history and nothing more from the pull request comes with it;
 
@@ -47,2 +54,12 @@ FROM_HEAD_DIRS = ("v2/src/chronos2", "v2/migrations")
 FROM_HEAD_FILES = ("v2/pyproject.toml", "v2/uv.lock")
+# B05S: taken too, only when the base spec lets the pull request edit a test in
+# LOOP_TESTS_DIR. A constant, never a pattern the spec supplies; v2/tools/guards
+# is never taken.
+LOOP_DIR = "v2/tools/loop"
+LOOP_TESTS_DIR = "v2/tests/tools/loop/"
+
+
+def takes_loop_dir(may_modify_tests: list[str]) -> bool:
+    """Whether the hybrid tree takes ``v2/tools/loop/`` from the pull request."""
+    return any(path.startswith(LOOP_TESTS_DIR) for path in may_modify_tests)
 
@@ -94,2 +111,3 @@ def run(
     _build_hybrid(repo, base_sha, head_sha, workdir, may_modify_tests)
+    _commit_tree(workdir / "hybrid")
 
@@ -211,3 +229,4 @@ def _build_hybrid(
 
-    for rel in FROM_HEAD_DIRS:
+    dirs = FROM_HEAD_DIRS + ((LOOP_DIR,) if takes_loop_dir(may_modify_tests) else ())
+    for rel in dirs:
         target = hybrid_root / rel
@@ -229,2 +248,12 @@ def _build_hybrid(
 
+def _commit_tree(root: Path) -> None:
+    """B05S: the hybrid tree as a one-commit git repository, so a test that reads
+    its own checkout sees a clean, committed tree."""
+    git = ("git", "-C", str(root), "-c", "user.name=earlier-tests",
+           "-c", "user.email=earlier-tests@example.invalid", "-c", "commit.gpgsign=false")
+    subprocess.run((*git, "init", "-q"), check=True)
+    subprocess.run((*git, "add", "-A"), check=True)
+    subprocess.run((*git, "commit", "-q", "--no-verify", "-m", "the hybrid tree"), check=True)
+
+
 def _collect(python: str, tree: Path, config_file: Path, env: dict[str, str]) -> list[str]:
````

### `v2/tools/guards/run_all.py`

By #147.

````diff
diff --git a/v2/tools/guards/run_all.py b/v2/tools/guards/run_all.py
index ca1a154..e7f668c 100644
--- a/v2/tools/guards/run_all.py
+++ b/v2/tools/guards/run_all.py
@@ -190,2 +190,8 @@ def _earlier_tests(ctx: Context, args: argparse.Namespace) -> int:
         print(f"  the base spec allows these earlier test files to change: {may_modify}")
+    takes_loop = earlier_tests.takes_loop_dir(may_modify)
+    if takes_loop:
+        print(
+            "  v2/tools/loop/ is taken from this pull request: the base spec lets it "
+            "edit a loop test."
+        )
 
@@ -206,5 +212,11 @@ def _earlier_tests(ctx: Context, args: argparse.Namespace) -> int:
             print("  The earlier builds' tests are run from the base branch's copy of")
-            print("  everything under v2/ except the package, the migrations and the two")
-            print("  dependency files, with entry-point plugins off. So this is a result")
-            print("  about this pull request's package, not about its tests.")
+            if takes_loop:
+                print("  everything under v2/ except the package, v2/tools/loop/, the")
+                print("  migrations and the two dependency files, with entry-point plugins")
+                print("  off. So this is a result about this pull request's package and")
+                print("  loop code, not about its tests.")
+            else:
+                print("  everything under v2/ except the package, the migrations and the two")
+                print("  dependency files, with entry-point plugins off. So this is a result")
+                print("  about this pull request's package, not about its tests.")
             print()
````

### `v2/tools/loop/facts.py`

By #120, #171.

````diff
diff --git a/v2/tools/loop/facts.py b/v2/tools/loop/facts.py
index b5c2142..4e4359a 100644
--- a/v2/tools/loop/facts.py
+++ b/v2/tools/loop/facts.py
@@ -44,2 +44,3 @@ class Build:
     done: bool = False  # status file with state `merged` on the build branch
+    cleared: bool = False  # B05W: the branch's newest commit is the loop's clear of a halt
 
@@ -170,2 +171,12 @@ def _api(path: str, *, repo: str) -> object:
 # as the repository fills up, which is review B03-r1.md finding 1 again.
+# The loop's own automation jobs (B05J). They run on the v2-build ref, so their
+# check runs land on its head commit, but they are not checks of its code: a
+# failed v2-agent-build run (a Docker pull, 16 Dec) or a cancelled queued v2-loop
+# run must not read as "v2-build is red". Exact job names:
+#   chain   -- v2-loop.yml
+#   build   -- v2-agent-build.yml
+#   resolve -- v2-record-merge.yml
+#   record  -- v2-record-merge.yml
+AUTOMATION_JOBS = ("chain", "build", "resolve", "record")
+
 _PER_PAGE = 100
@@ -454,2 +465,3 @@ def _build(
         done=on_base.get("state") == "merged",
+        cleared=exists and newest_is_clear(git, repo_dir, branch, entry.id),
     )
@@ -457,2 +469,11 @@ def _build(
 
+def newest_is_clear(git, repo_dir: Path, branch: str, build_id: str) -> bool:
+    """B05W: is ``origin/<branch>``'s newest commit the loop's clear of a halt?
+
+    Read from the commit subject ``branch_ops.clear`` writes, not a status key:
+    ``STATUS_KEYS`` stays as it is for every build."""
+    subject = git(repo_dir, "log", "-1", "--format=%s", f"refs/remotes/origin/{branch}") or ""
+    return subject.startswith(f"{build_id}: halt cleared on the founder's answer")
+
+
 def _gate(entry, git, repo_dir, base, branches, locks, prs) -> Gate:
@@ -547,2 +568,3 @@ def _checks(api, repo: str, sha: str) -> str:
     runs = (api(f"commits/{sha}/check-runs?per_page=100", repo=repo) or {}).get("check_runs") or []
+    runs = [r for r in runs if r.get("name") not in AUTOMATION_JOBS]
     if not runs:
````

### `v2/tools/loop/ladder.py`

By #126, #138, #171.

````diff
diff --git a/v2/tools/loop/ladder.py b/v2/tools/loop/ladder.py
index 1bfcf9b..c3ddf72 100644
--- a/v2/tools/loop/ladder.py
+++ b/v2/tools/loop/ladder.py
@@ -10,2 +10,3 @@ from __future__ import annotations
 
+import re
 from dataclasses import dataclass
@@ -16,4 +17,6 @@ import yaml
 TICKS_FOR_SIZE = {"S": 2, "M": 3}  # BLUEPRINT 2.7; there is no L
-MODELS = ("opus", "sonnet")  # BLUEPRINT 2.8; never fable, never a local model
+MODELS = ("opus", "sonnet", "haiku")  # BLUEPRINT 2.8 (tier rule, B05K); never fable, never a local model
 WHO = ("loop", "founder")
+BUILDERS = ("claude", "codex")  # B05L: who writes the code; missing means claude
+FRONT_MATTER = re.compile(r"```ya?ml\n(.*?)\n```", re.DOTALL)
 CARD = "card"
@@ -36,2 +39,10 @@ class Entry:
     ticks: int | None = None
+    builder: str = "claude"            # B05L
+    touches: tuple[str, ...] = ()      # the spec's front matter; read only with a spec_root
+    extra_ticks: int = 0               # B05W: ticks the founder granted past the size's default
+
+    @property
+    def allowed(self) -> int:
+        """B05W: the ticks this build may use: the size's default plus any granted."""
+        return (self.ticks or 0) + self.extra_ticks
 
@@ -156,2 +167,6 @@ def _entry(row: object, seen: set[str], spec_root: str | Path | None) -> Entry:
 
+    extra = row.get("extra_ticks", 0)  # B05W: granted by a spec change; absent means none
+    if "extra_ticks" in row and (not isinstance(extra, int) or isinstance(extra, bool) or extra < 1):
+        raise LadderError(f"{entry_id} has extra_ticks {extra!r}; it must be a whole number of 1 or more")
+
     spec = row.get("spec")
@@ -166,2 +181,21 @@ def _entry(row: object, seen: set[str], spec_root: str | Path | None) -> Entry:
 
-    return Entry(entry_id, str(row.get("title", "")), False, needs, size, model, who, spec, ticks)
+    builder = row.get("builder", "claude")
+    if builder not in BUILDERS:
+        raise LadderError(f"{entry_id} has builder {builder!r}; allowed are {', '.join(BUILDERS)}")
+    touches = _touches(entry_id, Path(spec_root) / spec) if spec != CARD and spec_root is not None else ()
+
+    return Entry(entry_id, str(row.get("title", "")), False, needs, size, model, who, spec, ticks,
+                 builder, touches, extra)
+
+
+def _touches(entry_id: str, spec: Path) -> tuple[str, ...]:
+    """The spec's ``touches`` list, from its front matter (B05L)."""
+    found = FRONT_MATTER.match(spec.read_text())
+    try:
+        front = yaml.safe_load(found.group(1)) if found else None
+    except yaml.YAMLError as exc:
+        raise LadderError(f"{entry_id}'s spec front matter is not valid YAML: {exc}") from exc
+    touches = (front or {}).get("touches") if isinstance(front, dict) else None
+    if not isinstance(touches, list) or not all(isinstance(t, str) for t in touches):
+        raise LadderError(f"{entry_id}'s spec {spec.name} has no 'touches' list in its front matter")
+    return tuple(touches)
````

### `v2/tools/loop/next_action.py`

By #138, #171, #198, #217.

````diff
diff --git a/v2/tools/loop/next_action.py b/v2/tools/loop/next_action.py
index f16be11..3d49574 100644
--- a/v2/tools/loop/next_action.py
+++ b/v2/tools/loop/next_action.py
@@ -14,2 +14,3 @@ import dataclasses
 import json
+import re
 from dataclasses import dataclass
@@ -35,2 +36,7 @@ ACTIONS = (
 DEFAULT_LADDER = "docs/v2/build/LADDER.yaml"
+# B05L: what two builders' builds may both touch: the records every build writes.
+# B05Z: COMPONENTS.md and BUILD_NOTES.md are shared documents that builds only add
+# their own sections to, so a clash merges like the CHANGELOG's; they don't count either.
+RECORD_FILES = ("docs/v2/CHANGELOG.md", "docs/v2/build/LEDGER.md", "docs/v2/build/status/**",
+                "docs/v2/build/reports/**", "docs/v2/COMPONENTS.md", "docs/v2/BUILD_NOTES.md")
 
@@ -54,4 +60,16 @@ class Action:
 
-def decide(ladder: ladder_mod.Ladder, facts: Facts, now: datetime) -> Action:
-    """The first thing the loop should do, and why, in one line of plain words."""
+def decide(ladder: ladder_mod.Ladder, facts: Facts, now: datetime, builder: str = "claude",
+           parked: frozenset[str] = frozenset()) -> Action:
+    """The first thing the loop should do, and why, in one line of plain words.
+
+    B05L: for one builder. Only its builds are started, resumed, reviewed or
+    counted in flight (gates and the founder's builds are Claude's); every
+    build counts for ``needs``. A start waits while the other builder's build
+    in flight touches a path this one touches.
+
+    B04A: ``parked`` names builds whose pull request waits only on a person (halted with
+    its notice sent, or ready-to-merge sent and not merged; ``chain`` decides which). A
+    parked build is not in flight, so it never stops another build starting, and it is
+    still not done for ``needs``. A new build waits while a parked build of the same
+    builder touches what it touches (B05L's rule, RECORD_FILES aside)."""
     if facts.halted:
@@ -76,2 +94,7 @@ def decide(ladder: ladder_mod.Ladder, facts: Facts, now: datetime) -> Action:
     actionable: Action | None = None
+    others = [e for e in ladder if not e.gate and e.builder != builder and not e.needs_the_founder
+              and not _is_done(e, facts) and _in_flight(e, facts)]
+    # B04A: a parked build of the same builder still holds its paths.
+    others += [e for e in ladder if not e.gate and e.builder == builder and e.id in parked
+               and not _is_done(e, facts)]
 
@@ -82,2 +105,4 @@ def decide(ladder: ladder_mod.Ladder, facts: Facts, now: datetime) -> Action:
             continue
+        if (entry.builder if not entry.gate else "claude") != builder:
+            continue
 
@@ -91,2 +116,5 @@ def decide(ladder: ladder_mod.Ladder, facts: Facts, now: datetime) -> Action:
             )
+        elif entry.id in parked:  # B04A: waiting only on a person; not in flight, not done
+            action = Action("WAIT_FOUNDER", entry.id,
+                            reason=f"{entry.id} is parked: its pull request waits only on you.")
         elif _in_flight(entry, facts):
@@ -96,2 +124,4 @@ def decide(ladder: ladder_mod.Ladder, facts: Facts, now: datetime) -> Action:
             action = _for_parked_or_start(entry, ladder, facts, now)
+            if action.kind == "START_BUILD":
+                action = _shares_paths(entry, others) or action
 
@@ -126,2 +156,28 @@ def decide(ladder: ladder_mod.Ladder, facts: Facts, now: datetime) -> Action:
 
+def _glob(pattern: str) -> re.Pattern:
+    """``**`` crosses folders, ``*`` and ``?`` don't (as in the spec's touches)."""
+    parts = re.split(r"(\*\*|\*|\?)", pattern)
+    table = {"**": ".*", "*": "[^/]*", "?": "[^/]"}
+    return re.compile("".join(table.get(p, re.escape(p)) for p in parts))
+
+
+def _overlap(a: str, b: str) -> bool:
+    return a == b or bool(_glob(a).fullmatch(b)) or bool(_glob(b).fullmatch(a))
+
+
+def _shared(mine: tuple[str, ...], theirs: tuple[str, ...]) -> bool:
+    def own(paths):
+        return [p for p in paths if not any(_overlap(r, p) for r in RECORD_FILES)]
+    return any(_overlap(a, b) for a in own(mine) for b in own(theirs))
+
+
+def _shares_paths(entry, others) -> Action | None:
+    """B05L: a start waits while the other builder's build in flight touches what it touches."""
+    for other in others:
+        if _shared(entry.touches, other.touches):
+            return Action("NONE", entry.id,
+                          reason=f"{entry.id} waits: it touches what {other.id} ({other.builder}) touches.")
+    return None
+
+
 def _with_waiting(action: Action, waiting: list[str]) -> Action:
@@ -202,4 +258,6 @@ def _for_build(entry, ladder, facts: Facts, now: datetime) -> Action:
             return Action("NONE", *here, reason=f"{entry.id} is being built right now; its lock is fresh.")
-        allowed = entry.ticks or 0
-        if build.ticks >= allowed:
+        allowed = entry.allowed  # B05W: ticks plus extra_ticks
+        # B05W: the first round after the founder's answer (the newest commit is
+        # the loop's clear) is never stopped by the tick limit; the answer bounds it.
+        if build.ticks >= allowed and not build.cleared:
             return Action(
@@ -216,3 +274,5 @@ def _for_build(entry, ladder, facts: Facts, now: datetime) -> Action:
             *here,
-            reason=f"{entry.id}'s lock went stale part-built, so the next session carries on from its last commit.",
+            reason=(f"{entry.id}'s halt was cleared on the founder's answer, so the next session carries on."
+                    if build.cleared else
+                    f"{entry.id}'s lock went stale part-built, so the next session carries on from its last commit."),
         )
@@ -329,2 +389,3 @@ def main(argv: list[str] | None = None) -> int:
     parser.add_argument("--owner", default="vedantgautam1")
+    parser.add_argument("--builder", default="claude", choices=ladder_mod.BUILDERS)
     args = parser.parse_args(argv)
@@ -336,3 +397,3 @@ def main(argv: list[str] | None = None) -> int:
     gathered = facts_mod.gather(ladder, repo_dir, args.github_repo, args.owner)
-    action = decide(ladder, gathered, datetime.now(UTC))
+    action = decide(ladder, gathered, datetime.now(UTC), builder=args.builder)
     payload = action.as_dict()
````

### `v2/uv.lock`

Lock file, generated: 1 file changed, 1105 insertions(+). By #84, #121.

