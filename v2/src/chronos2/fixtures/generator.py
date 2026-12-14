"""The synthetic world generator: made-up markets with a planted answer.

Ported from v1 ``chronos.moirai.calibration.generator`` (B19). Same
algorithm, same signatures, same random draws in the same order, so the same
seed gives the same frame as v1's, byte for byte -- the touchstones (B20) and
the acceptance test are built on that. ``GENERATOR_VERSION`` stays ``"v1"``
because the algorithm is v1's; only the imports changed.

What it makes: hourly (by default) price bars whose log returns have a known
annualised Sharpe ratio, or that switch between a bull and a bear regime.

Construction (v1 spec §7.2):
  - Geometric price path: log returns drawn i.i.d. Normal(mu, sigma_bar^2),
    close = base * exp(cumsum(log returns)). Volatility sigma = ``ann_vol``
    (default 0.60), per bar sigma_bar = sigma / sqrt(bars per year).
  - Drift mu set so the annualised Sharpe of log returns equals the target S:
    mu = sigma_bar * S / sqrt(bpy) = ann_vol * S / bpy.
  - OHLC by a seeded intra-bar bridge: open = previous close; high/low extend
    beyond max/min(open, close) by half-normal wicks scaled to sigma_bar, so
    low <= open, close <= high and every price is positive.
  - Volume: log-volume ~ Normal(m, s), with (m, s) measured by v1 from real
    BTC/USDT hourly bars (snapshot ``7c0b19aa``).

Quarantine: nothing here touches the disk. Every frame is returned in memory;
the module has no way to reach a data store.

Determinism: every draw comes from one seeded ``np.random.default_rng(seed)``.
Note on ``bars per year``: v1 uses 8,760 (hourly) for every timeframe, both
for the drift and in ``realized_annualized_sharpe``. Kept as v1 has it.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import numpy as np
import pandas as pd

from chronos2.oceanus.schema import BAR_COLUMNS, Timeframe

GENERATOR_VERSION = "v1"

HOURS_PER_YEAR = 8760.0
DEFAULT_ANN_VOL = 0.60  # v1's calib.ann_vol -- the measured project volatility figure

# Empirical BTC/USDT H1 volume ~ lognormal, measured by v1 on 2026-08-04 from
# 78,440 positive-volume bars (Oceanus snapshot 7c0b19aa...551c2). Constants,
# so the generator never reads data at run time.
_LOG_VOLUME_MEAN = 7.188979
_LOG_VOLUME_STD = 1.169015
# Short id of the v1 data snapshot the volume constants came from: a label in
# the provenance stamp, not a hash of this code.
_VOLUME_SNAPSHOT = "7c0b19aa"

_BASE_PRICE = 10_000.0  # arbitrary positive start; scale-invariant for returns/Sharpe
_DEFAULT_START = datetime(2020, 1, 1, tzinfo=UTC)


def provenance() -> str:
    """The stamp marking data as synthetic: generator version and the data
    snapshot the volume realism was measured from (``synthetic:v1@7c0b19aa``)."""
    return f"synthetic:{GENERATOR_VERSION}@{_VOLUME_SNAPSHOT}"


def generate_frame(
    *,
    target_sharpe: float,
    n_bars: int,
    seed: int,
    ann_vol: float = DEFAULT_ANN_VOL,
    start: datetime | None = None,
    timeframe: Timeframe = Timeframe.H1,
) -> pd.DataFrame:
    """A frame of ``n_bars`` bars whose log-return annualised Sharpe is
    ``target_sharpe`` in expectation, at volatility ``ann_vol``.
    Deterministic in ``seed``."""
    if n_bars < 2:
        raise ValueError(f"n_bars must be >= 2, got {n_bars}")
    if ann_vol <= 0:
        raise ValueError(f"ann_vol must be > 0, got {ann_vol}")
    start = start or _DEFAULT_START
    rng = np.random.default_rng(seed)

    bpy = HOURS_PER_YEAR  # H1 bars per year
    sigma_bar = ann_vol / np.sqrt(bpy)
    mu = ann_vol * target_sharpe / bpy  # = sigma_bar * S / sqrt(bpy) -> ann Sharpe == S

    log_ret = rng.normal(mu, sigma_bar, n_bars)
    return _assemble_frame(log_ret, rng, start=start, timeframe=timeframe, wick_scale=sigma_bar)


def _assemble_frame(log_ret, rng, *, start, timeframe, wick_scale) -> pd.DataFrame:
    """Turn per-bar log returns into a frame of bars: geometric close path,
    open = previous close, seeded half-normal wicks (scale ``wick_scale``),
    lognormal volume, tz-aware UTC times. Draw order (up wicks, down wicks,
    then volume) is fixed: it is what makes a seed give v1's frame."""
    n_bars = log_ret.size
    close = _BASE_PRICE * np.exp(np.cumsum(log_ret))
    close = np.concatenate(([_BASE_PRICE], close[:-1]))  # PLANTED (review round 1 evidence): prices one bar late; reverted two commits on
    open_ = np.empty(n_bars)
    open_[0] = _BASE_PRICE
    open_[1:] = close[:-1]

    top = np.maximum(open_, close)
    bot = np.minimum(open_, close)
    up_wick = np.abs(rng.normal(0.0, wick_scale, n_bars))
    dn_wick = np.abs(rng.normal(0.0, wick_scale, n_bars))
    high = top * (1.0 + up_wick)
    low = bot * (1.0 - dn_wick)  # dn_wick ~ sigma_bar << 1, so low stays strictly positive

    volume = rng.lognormal(_LOG_VOLUME_MEAN, _LOG_VOLUME_STD, n_bars)
    times = pd.date_range(start=start, periods=n_bars, freq=pd.Timedelta(timeframe.duration))

    return pd.DataFrame(
        {
            "open_time": times,
            "open": open_,
            "high": high,
            "low": low,
            "close": close,
            "volume": volume,
            "is_final": True,
        },
        columns=BAR_COLUMNS,
    )


def regime_drift_schedule(n_bars, half_life_bars, bull_mu, bear_mu, rng) -> np.ndarray:
    """Per-bar drift for a two-state (bull/bear) Markov regime switch. Starts
    bull; each bar switches with probability 1/``half_life_bars`` (mean dwell
    ``half_life_bars`` bars). Bull bars carry ``bull_mu``, bear bars
    ``bear_mu``. Deterministic in ``rng``."""
    switches = rng.random(n_bars) < (1.0 / half_life_bars)
    drift = np.empty(n_bars)
    bull = True
    for i in range(n_bars):
        if i > 0 and switches[i]:
            bull = not bull
        drift[i] = bull_mu if bull else bear_mu
    return drift


def generate_regime_frame(
    *,
    bull_sharpe: float,
    bear_sharpe: float,
    half_life_days: float,
    n_bars: int,
    seed: int,
    ann_vol: float = DEFAULT_ANN_VOL,
    start: datetime | None = None,
    timeframe: Timeframe = Timeframe.H1,
) -> pd.DataFrame:
    """A frame whose drift switches between a bull regime (within-regime
    annualised Sharpe ``bull_sharpe``) and a bear regime (``bear_sharpe``),
    persisting about ``half_life_days``, at constant volatility ``ann_vol``.
    Unlike ``generate_frame`` this carries timing a strategy can exploit.
    Deterministic in ``seed``."""
    if n_bars < 2:
        raise ValueError(f"n_bars must be >= 2, got {n_bars}")
    if ann_vol <= 0:
        raise ValueError(f"ann_vol must be > 0, got {ann_vol}")
    if half_life_days <= 0:
        raise ValueError(f"half_life_days must be > 0, got {half_life_days}")
    start = start or _DEFAULT_START
    rng = np.random.default_rng(seed)

    bpy = HOURS_PER_YEAR
    sigma_bar = ann_vol / np.sqrt(bpy)
    bull_mu = ann_vol * bull_sharpe / bpy
    bear_mu = ann_vol * bear_sharpe / bpy
    # v1 wraps this in int(); round() of a float already returns an int.
    bars_per_day = round(timedelta(days=1) / timeframe.duration)
    half_life_bars = max(1.0, half_life_days * bars_per_day)

    drift = regime_drift_schedule(n_bars, half_life_bars, bull_mu, bear_mu, rng)
    log_ret = drift + rng.normal(0.0, sigma_bar, n_bars)
    return _assemble_frame(log_ret, rng, start=start, timeframe=timeframe, wick_scale=sigma_bar)


def realized_annualized_sharpe(frame: pd.DataFrame) -> float:
    """The annualised Sharpe of a frame's realised log returns -- the quantity
    the generator sets to ``target_sharpe``."""
    close = frame["close"].astype(float).to_numpy()
    log_ret = np.diff(np.log(close))
    sd = log_ret.std(ddof=1)
    if sd == 0:
        return 0.0
    return float(log_ret.mean() / sd * np.sqrt(HOURS_PER_YEAR))
