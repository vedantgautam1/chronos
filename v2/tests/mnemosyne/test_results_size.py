"""B11 known answer: 5,000 trials x 800 daily returns occupy less than 60 MB in
``trial_returns``, measured with ``pg_total_relation_size`` (BUILD_NOTES
estimates ~32 MB). Every row goes in through ``store_result``.
"""

from __future__ import annotations

from chronos2.mnemosyne.store import store_result
from ontology_cases import HYPOTHESIS, trial_inputs
from result_cases import W800, result

from chronos2.mnemosyne.ontology import register_hypothesis, start_trial

TRIALS = 5_000
LIMIT = 60 * 1000 * 1000  # 60 MB, decimal megabytes (the stricter reading)


def test_5000_trials_of_800_returns_occupy_less_than_60_mb(app, superuser):
    h = register_hypothesis(app, **HYPOTHESIS)
    for i in range(TRIALS):
        inputs = trial_inputs(params={"fast": 5, "slow": 60, "i": i}, window=W800)
        tid = start_trial(app, hypothesis_id=h.hypothesis_id, **inputs).trial_id
        store_result(app, result(tid, trades=0))

    (rows,) = superuser.execute("SELECT count(*) FROM mnemosyne.trial_returns").fetchone()
    (size,) = superuser.execute(
        "SELECT pg_total_relation_size('mnemosyne.trial_returns')"
    ).fetchone()
    print(f"trial_returns: {rows} rows, {size} bytes ({size / 1e6:.1f} MB)")
    assert rows == TRIALS
    assert size < LIMIT
