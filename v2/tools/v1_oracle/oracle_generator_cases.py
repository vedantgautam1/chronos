"""The argument sets B19's generator oracle runs, shared by v1 and v2.

Read by ``dump_generator.py`` (in the **v1** environment, against v1's
``chronos.moirai.calibration.generator``) and by
``v2/tests/fixtures/test_generator_parity.py`` (against v2's port), so both
sides generate from exactly the same arguments. Plain data only: it imports
neither ``chronos`` nor ``chronos2``.

Two groups, fixed before any frame was generated (B19 spec, Deliver 3):

- **touchstone**: the five frames v1's ``touchstones.py`` builds (T-a1, T-a2,
  T-b, T-c, T-d; T-e has no frame). Seeds, windows and Sharpe targets are
  v1's; ``dump_generator.py`` checks them against v1's own constants before
  it writes anything.
- **extra**: five small cases that reach what the touchstones do not: a
  non-default ``ann_vol``, ``start`` and timeframe, a negative target, the
  ``half_life_bars`` floor of 1, and the minimum of two bars.

``start`` is an ISO-8601 string with an explicit UTC offset and
``timeframe`` is the ``Timeframe`` value, so each side rebuilds them with its
own types.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

_H1 = timedelta(hours=1)
_MARGIN = timedelta(weeks=3)  # v1 touchstones: room for the +/-2-week shifts (4.7)


def _hours(start: datetime, end: datetime) -> int:
    # v1: n_bars = int((frame_end - frame_start) / Timeframe.H1.duration)
    return int((end - start) / _H1)


def _window(base_start: datetime, base_end: datetime) -> tuple[datetime, datetime]:
    return base_start - _MARGIN, base_end + _MARGIN


_2020 = datetime(2020, 1, 1, tzinfo=UTC)
_TA_START, _TA_END = _window(_2020, datetime(2023, 1, 1, tzinfo=UTC))  # T-a1, T-a2
_TBD_START, _TBD_END = _window(_2020, datetime(2022, 1, 1, tzinfo=UTC))  # T-b, T-d
_TC_START, _TC_END = _2020, datetime(2020, 2, 1, tzinfo=UTC)  # T-c, no margin


def _case(name: str, group: str, kind: str, **kwargs) -> dict:
    return {"name": name, "group": group, "kind": kind, "kwargs": kwargs}


CASES: list[dict] = [
    # ---------------------------------------------------------- touchstones
    _case(
        "T-a1", "touchstone", "regime",
        bull_sharpe=3.0, bear_sharpe=-3.0, half_life_days=45,
        n_bars=_hours(_TA_START, _TA_END), seed=314, start=_TA_START.isoformat(),
    ),
    _case(
        "T-a2", "touchstone", "regime",
        bull_sharpe=6.0, bear_sharpe=-6.0, half_life_days=12,
        n_bars=_hours(_TA_START, _TA_END), seed=271, start=_TA_START.isoformat(),
    ),
    _case(
        "T-b", "touchstone", "frame",
        target_sharpe=0.0, n_bars=_hours(_TBD_START, _TBD_END), seed=20260202,
        start=_TBD_START.isoformat(),
    ),
    _case(
        "T-c", "touchstone", "frame",
        target_sharpe=0.0, n_bars=_hours(_TC_START, _TC_END), seed=20260303,
        start=_TC_START.isoformat(),
    ),
    _case(
        "T-d", "touchstone", "frame",
        target_sharpe=0.0, n_bars=_hours(_TBD_START, _TBD_END), seed=20260404,
        start=_TBD_START.isoformat(),
    ),
    # --------------------------------------------------------------- extras
    _case("x1-v1-test-frame", "extra", "frame", target_sharpe=1.0, n_bars=2000, seed=7),
    _case("x2-v1-test-determinism", "extra", "frame", target_sharpe=1.5, n_bars=500, seed=42),
    _case(
        "x3-m15-low-vol-negative", "extra", "frame",
        target_sharpe=-0.5, n_bars=100, seed=1, ann_vol=0.3,
        start=datetime(2024, 3, 1, tzinfo=UTC).isoformat(), timeframe="15m",
    ),
    _case(
        "x4-h4-regime", "extra", "regime",
        bull_sharpe=2.0, bear_sharpe=-1.0, half_life_days=0.5, n_bars=300, seed=5,
        timeframe="4h",
    ),
    _case(
        "x5-d1-regime-two-bars", "extra", "regime",
        bull_sharpe=1.0, bear_sharpe=-2.0, half_life_days=0.5, n_bars=2, seed=0,
        timeframe="1d",
    ),
]

TOUCHSTONE_SEEDS = (314, 271, 20260202, 20260303, 20260404)


def build_kwargs(case: dict, timeframe_type) -> dict:
    """The case's keyword arguments with ``start`` and ``timeframe`` rebuilt
    as a ``datetime`` and the caller's own ``Timeframe`` type."""
    kwargs = dict(case["kwargs"])
    if "start" in kwargs:
        kwargs["start"] = datetime.fromisoformat(kwargs["start"])
    if "timeframe" in kwargs:
        kwargs["timeframe"] = timeframe_type(kwargs["timeframe"])
    return kwargs
