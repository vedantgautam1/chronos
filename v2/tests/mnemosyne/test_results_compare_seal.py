"""B11 known answers: the comparison guard and the seal audit.

``compare`` refuses, with the reason, when either result is partial, or when
dataset hashes, windows, cost-config hashes, seeds or baselines differ, and
accepts two complete results that match on all five. ``audit_seal`` compares
each footprint's ``max_timestamp_read`` with the seal date of every asset it
names, from the protected file.
"""

from __future__ import annotations

import pytest
from result_cases import DAY, HOUR, SEAL, W800, new_trial, result

from chronos2.core.protected import load_validation
from chronos2.mnemosyne.store import NotComparable, audit_seal, compare, store_result

GAP = ((W800[0] + 3 * DAY, W800[0] + 4 * DAY),)


def _stored(app, fast: int, **changes) -> str:
    fp = {k: changes.pop(k) for k in ("partial", "gaps") if k in changes}
    tid = new_trial(app, fast=fast, **changes)
    store_result(app, result(tid, **fp))
    return tid


def test_compare_accepts_two_complete_results_that_match_on_all_five(app):
    a, b = _stored(app, 5), _stored(app, 10)
    left, right = compare(app, a, b, baseline_a="v-base", baseline_b="v-base")
    assert (left.trial_id, right.trial_id) == (a, b)


DIFFERENCES = {
    "dataset_hash": {"dataset_hash": "f" * 64},
    "window": {"window": (W800[0] + DAY, W800[1])},
    "cost_config_hash": {"cost_config_hash": "9" * 64},
    "seed": {"seed": 8},
}


@pytest.mark.parametrize("what", list(DIFFERENCES))
def test_compare_refuses_when_one_of_the_trial_inputs_differs(app, what):
    a, b = _stored(app, 5), _stored(app, 10, **DIFFERENCES[what])
    with pytest.raises(NotComparable) as refused:
        compare(app, a, b, baseline_a="v-base", baseline_b="v-base")
    assert len(refused.value.reasons) == 1, refused.value.reasons
    assert what in refused.value.reasons[0]
    assert what in str(refused.value)


def test_compare_refuses_when_baselines_differ(app):
    a, b = _stored(app, 5), _stored(app, 10)
    with pytest.raises(NotComparable) as refused:
        compare(app, a, b, baseline_a="v-base", baseline_b="v-other")
    assert len(refused.value.reasons) == 1 and "baseline" in refused.value.reasons[0]


def test_compare_refuses_when_either_result_is_partial(app):
    complete = _stored(app, 5)
    partial = _stored(app, 10, partial=True, gaps=GAP)
    for a, b in ((complete, partial), (partial, complete)):
        with pytest.raises(NotComparable) as refused:
            compare(app, a, b, baseline_a="v-base", baseline_b="v-base")
        assert len(refused.value.reasons) == 1 and "partial" in refused.value.reasons[0]


def test_audit_seal_against_the_protected_seal_dates(app):
    validation = load_validation()
    clean = [
        new_trial(app, fast=f) for f in (5, 10, 15)
    ]
    for tid in clean:
        store_result(app, result(tid, max_timestamp_read=SEAL - HOUR))  # 2026-03-31T23:00Z
    assert audit_seal(app, validation) == []

    late = new_trial(app, fast=20)
    store_result(app, result(late, max_timestamp_read=SEAL))  # 2026-04-01T00:00Z
    findings = audit_seal(app, validation)
    assert [f.trial_id for f in findings] == [late]
    assert (findings[0].asset, findings[0].seal_at) == ("BTC", SEAL)

    unsealed = new_trial(app, fast=25)
    store_result(app, result(unsealed, assets=("SOL",), max_timestamp_read=SEAL - 400 * DAY))
    findings = audit_seal(app, validation)
    assert [(f.trial_id, f.asset, f.problem) for f in findings] == [
        (late, "BTC", "sealed data read"),
        (unsealed, "SOL", "no seal defined"),
    ]


def test_audit_seal_checks_every_asset_of_a_footprint(app):
    validation = load_validation()
    tid = new_trial(app)
    store_result(app, result(tid, assets=("BTC", "ETH", "SOL"), max_timestamp_read=SEAL))
    findings = audit_seal(app, validation)
    assert [(f.asset, f.problem) for f in findings] == [
        ("BTC", "sealed data read"),
        ("ETH", "sealed data read"),
        ("SOL", "no seal defined"),
    ]
