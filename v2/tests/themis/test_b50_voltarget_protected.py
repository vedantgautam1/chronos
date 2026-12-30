"""B50: Carver's volatility targeting (the 16 trap asserted) and the protected
risk limits (all null, fail closed)."""

import hashlib
import math

import pytest
import yaml

from chronos2.core.protected import (
    RISK_FILE,
    ProtectedValuesError,
    RiskLimitNotSet,
    RiskLimits,
    load_risk,
    load_validation,
)
from chronos2.themis.voltarget import cash_vol_target, voltarget_contracts

# ------------------------------------------------------------------ vol targeting


def test_carver_daily_crypto_bars():
    target = cash_vol_target(100_000, 0.20, "daily")
    assert target == pytest.approx(1046.8478451804274, abs=1e-9)
    assert voltarget_contracts(10, target, 300) == pytest.approx(3.4894928172680912, abs=1e-9)


def test_carver_16_is_the_trap():
    wrong_target = 100_000 * 0.20 / 16
    assert wrong_target == 1250.0
    assert voltarget_contracts(10, wrong_target, 300) == pytest.approx(4.1667, abs=1e-4)
    right = cash_vol_target(100_000, 0.20, "daily")
    assert right != pytest.approx(wrong_target, abs=1.0)
    assert wrong_target / right - 1 == pytest.approx(0.19406082340892494, abs=1e-9)
    assert math.sqrt(365) / 16 - 1 == pytest.approx(0.19406082340892494, abs=1e-9)


def test_hourly_bars_use_root_8760():
    assert cash_vol_target(100_000, 0.20, "hourly") == pytest.approx(100_000 * 0.20 / math.sqrt(8760), abs=1e-9)


def test_unknown_bar_size_and_carvers_business_days_are_refused():
    for bars in ("business", "weekly", 256, 16):
        with pytest.raises(ValueError):
            cash_vol_target(100_000, 0.20, bars)


# ------------------------------------------------------------------ protected file


def test_real_risk_file_has_the_four_keys_all_null():
    limits = load_risk()
    assert limits.accepted_ruin_probability is None
    assert limits.cushion is None
    assert limits.horizon_trades is None
    assert limits.annual_vol_target is None
    assert limits.sha256 == hashlib.sha256(RISK_FILE.read_bytes()).hexdigest()
    with pytest.raises(RiskLimitNotSet):
        limits.require()
    assert yaml.safe_load(RISK_FILE.read_text()) == {
        "accepted_ruin_probability": None,
        "cushion": None,
        "horizon_trades": None,
        "annual_vol_target": None,
    }


def test_one_null_is_enough_to_refuse():
    with pytest.raises(RiskLimitNotSet, match="cushion"):
        RiskLimits(0.05, None, 2000, 0.2, "x").require()
    full = RiskLimits(0.05, 0.2, 2000, 0.2, "x")
    assert full.require() is full


def write(tmp_path, text):
    path = tmp_path / "risk.yaml"
    path.write_text(text)
    return path


def test_set_values_load(tmp_path):
    path = write(
        tmp_path,
        "accepted_ruin_probability: 0.05\ncushion: 0.20\nhorizon_trades: 2000\nannual_vol_target: 0.20\n",
    )
    limits = load_risk(path).require()
    assert (limits.accepted_ruin_probability, limits.cushion, limits.horizon_trades, limits.annual_vol_target) == (
        0.05,
        0.20,
        2000,
        0.20,
    )


@pytest.mark.parametrize(
    "text",
    [
        "accepted_ruin_probability: null\ncushion: null\nhorizon_trades: null\n",  # missing key
        "accepted_ruin_probability: null\ncushion: null\nhorizon_trades: null\nannual_vol_target: null\nx: null\n",
        "accepted_ruin_probability: null\ncushion: null\nhorizon_trades: 20.5\nannual_vol_target: null\n",
        "accepted_ruin_probability: 1.5\ncushion: null\nhorizon_trades: null\nannual_vol_target: null\n",
        "accepted_ruin_probability: 0.0\ncushion: null\nhorizon_trades: null\nannual_vol_target: null\n",
        "accepted_ruin_probability: null\ncushion: 0.0\nhorizon_trades: null\nannual_vol_target: null\n",
        "accepted_ruin_probability: null\ncushion: null\nhorizon_trades: 0\nannual_vol_target: null\n",
        "accepted_ruin_probability: null\ncushion: null\nhorizon_trades: null\nannual_vol_target: -0.1\n",
        "accepted_ruin_probability: null\ncushion: null\ncushion: null\nannual_vol_target: null\n",  # twice
    ],
)
def test_malformed_risk_file_is_refused(tmp_path, text):
    with pytest.raises(ProtectedValuesError):
        load_risk(write(tmp_path, text))


def test_missing_risk_file_is_refused(tmp_path):
    with pytest.raises(ProtectedValuesError):
        load_risk(tmp_path / "absent.yaml")


def test_validation_file_still_refuses_null(tmp_path):
    path = tmp_path / "validation.yaml"
    path.write_text(
        'seal:\n  BTC: "2026-04-01T00:00:00Z"\nstress_friction_multiplier: null\n'
        "adverse_funding_percentile: 99\nadverse_funding_hourly_rate: {}\n"
        "fragmentation_window_days: 90\nsealed_confirm_min_trades: 30\n"
    )
    with pytest.raises(ProtectedValuesError):
        load_validation(path)
