# G2 statistics sabotage run

On 23 Dec 2026 UTC the statistics tests caught **137 of 150 changes (91.33%)**.
**13 survived** and none timed out. The run took 11 minutes 31 seconds.
Seed 2 selected 150 of 291 candidates before testing. Each copy ran only
`tests/stats/` with a time limit of three times the unmodified run.

Run from `v2/` with the project environment and the statistics oracles installed.

```sh
TZ=UTC uv run --offline --frozen python -B -m tools.sabotage.run stats --seed 2 --budget 150 --jobs 5 --output /tmp/b22-g2
```

## All survivors in draw order

Locations are relative to `v2/src/chronos2/stats/`. Lines start at one and byte columns at zero.

| Draw | File, line, column | Function | Change | Before | After |
|---:|---|---|---|---|---|
| 1 | `core.py:103:10` | `stationary_bootstrap_indices` | comparison 1 | `rng.random(N) < p` | `rng.random(N) <= p` |
| 3 | `core.py:163:34` | `psr` | increment | `0.0` | `1.0` |
| 8 | `core.py:211:7` | `sample_kurtosis` | comparison 1 | `r.size < 2` | `r.size <= 2` |
| 26 | `core.py:140:14` | `block_p_from_returns` | increment | `1.0` | `2.0` |
| 74 | `core.py:211:16` | `sample_kurtosis` | increment | `2` | `3` |
| 78 | `core.py:150:77` | `block_p_from_returns` | negate | `1.0` | `-1.0` |
| 79 | `core.py:212:8` | `sample_kurtosis` | return None | `return 3.0` | `return None` |
| 80 | `core.py:132:11` | `block_p_from_returns` | negate | `3` | `-3` |
| 92 | `core.py:211:16` | `sample_kurtosis` | negate | `2` | `-2` |
| 101 | `core.py:199:7` | `sample_skewness` | Or | `r.size < 2 or r.std() == 0` | `r.size < 2 and r.std() == 0` |
| 107 | `core.py:50:7` | `lo_eta` | comparison 1 | `abs(rho) < 1e-15` | `abs(rho) <= 1e-15` |
| 117 | `ranks.py:34:8` | `_counts` | remove raise | `raise ValueError(f"null must be one-dimensional, got shape {values.shape}")` | `pass` |
| 131 | `core.py:163:44` | `psr` | increment | `3.0` | `4.0` |

At G2, answer each row with a test in a fix build or explain why the change
preserves behaviour. The founder sets any future threshold. This first run has no pass mark.
