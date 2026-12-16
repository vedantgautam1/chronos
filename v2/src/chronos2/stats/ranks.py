"""The one place Chronos v2 counts ranks and p-values against a null (B07).

"How many random results beat ours" is counted here and nowhere else, with
ties split down the middle (**mid-rank**, V2-D21). A strict ``<`` or ``>``
count reads floating-point rounding noise as signal: on pure noise it put the
observed value at the 37.6th percentile where the 50th is correct, in a
published reproducer. ``tests/test_no_naive_rank.py`` fails on naive counts
anywhere else under ``v2/src/``.

The definitions are fixed in the B07 spec, before the code (V2-D25 rule 2).
With ``B`` null values and ``G`` / ``L`` / ``E`` the number strictly greater
than / strictly less than / exactly equal to the observed value:

* upper-tail p-value ``(1 + G + 0.5*E) / (1 + B)`` -- never 0;
* lower-tail p-value ``(1 + L + 0.5*E) / (1 + B)``;
* percentile rank ``100 * (L + 0.5*E) / B``.

A tie is **exact** float64 equality. There is no tolerance: a tolerance would
be a tunable threshold, and exact mid-rank already removes the bias because
rounding noise is symmetric. NaN anywhere raises, and an empty null raises.
"""

from __future__ import annotations

import numpy as np

__all__ = ["p_lower", "p_upper", "percentile_rank", "strict_percentile_rank"]


def _counts(null, obs) -> tuple[int, int, int, int]:
    """(G, L, E, B) for ``obs`` against ``null``, after the input checks."""
    values = np.asarray(null, dtype=np.float64)
    if values.ndim != 1:
        raise ValueError(f"null must be one-dimensional, got shape {values.shape}")
    b = int(values.size)
    if b == 0:
        raise ValueError("null is empty (B == 0): there is nothing to rank against")
    if np.isnan(values).any():
        raise ValueError("null contains NaN")
    x = float(obs)
    if np.isnan(x):
        raise ValueError("obs is NaN")
    greater = int(np.count_nonzero(values > x))
    less = int(np.count_nonzero(values < x))
    equal = b - greater - less
    return greater, less, equal, b


def p_upper(null, obs) -> float:
    """Upper-tail p-value with mid-rank ties: ``(1 + G + 0.5*E) / (1 + B)``."""
    greater, _, equal, b = _counts(null, obs)
    return (1 + greater + 0.5 * equal) / (1 + b)


def p_lower(null, obs) -> float:
    """Lower-tail p-value with mid-rank ties: ``(1 + L + 0.5*E) / (1 + B)``."""
    _, less, equal, b = _counts(null, obs)
    return (1 + less + 0.5 * equal) / (1 + b)


def percentile_rank(null, obs) -> float:
    """Percentile rank of ``obs`` in ``null`` with mid-rank ties:
    ``100 * (L + 0.5*E) / B``."""
    _, less, equal, b = _counts(null, obs)
    return 100.0 * (less + 0.5 * equal) / b


def strict_percentile_rank(null, obs) -> float:
    """``100 * L / B``: the naive count, ties all counted against ``obs``.

    **Never use this for a decision.** It exists only so the floating-point
    tie case (``tests/stats/test_fp_tie_case.py``) can show the artefact it
    produces; anything that decides must use :func:`percentile_rank`,
    :func:`p_upper` or :func:`p_lower`.
    """
    _, less, _, b = _counts(null, obs)
    return 100.0 * less / b
