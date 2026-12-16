"""B07: v1's math probe (``chronos_math_probe.py``, Part 1) as ordinary tests.

The probe's 28 ``check(name, got, want, tol)`` calls, with the same names, the
same expected values, the same tolerances and the same pass rule
(``abs(got - want) <= tol``), now run against v2's ``chronos2.stats.core`` on
every change instead of when someone remembers to run the script.

The stochastic checks share generators in a fixed order (R4 draws everything
from one ``default_rng(11)``, R5 from one ``default_rng(2024)``), so they are
computed once, in the probe's own order, by a module-scoped fixture; each
check is then its own parametrised test. The probe's Part 2 (calibration) is
not a pass/fail check and is not ported.
"""

import numpy as np
import pytest

from chronos2.stats.core import (
    circ_autocov,
    dsr,
    lo_eta,
    lo_se_sharpe,
    newey_west,
    nw_weights,
    pr_lemma1_variance,
    sr_star,
    stationary_bootstrap_indices,
)

# R3a  Lo (2002) Eq 9 vs Table 1: (sr, T, want), tol 5e-4.
R3A = [(0.50, 12, 0.306), (0.50, 60, 0.137), (0.50, 500, 0.047),
       (1.00, 60, 0.158), (1.50, 60, 0.188), (3.00, 60, 0.303),
       (2.00, 250, 0.110), (3.00, 500, 0.105)]

# R3b  Lo (2002) Eq 22 vs Table 2: (rho, q, want), tol 5e-3.
R3B = [(0.00, 12, 3.46), (0.20, 12, 2.88), (-0.20, 12, 4.17),
       (0.00, 250, 15.81), (0.50, 24, 2.91), (-0.50, 24, 8.26),
       (0.90, 250, 3.70), (-0.90, 2, 4.47)]


def _probe():
    """Every check as (name, got, want, tol), in the probe's own order."""
    out = []

    for sr, T, want in R3A:
        out.append((f"SE(SR={sr:.2f}, T={T})", lo_se_sharpe(sr, T), want, 5e-4))

    for rho, q, want in R3B:
        out.append((f"eta(q={q}, rho={rho:+.2f})", lo_eta(q, rho), want, 5e-3))

    # R4  Newey & West (1987): structural properties.
    w = nw_weights(3)
    out.append(("w(1,3) exact", w[0], 0.75, 1e-12))
    out.append(("w(2,3) exact", w[1], 0.50, 1e-12))
    out.append(("w(3,3) exact", w[2], 0.25, 1e-12))

    rng = np.random.default_rng(11)
    z = rng.normal(size=5000)
    out.append(("m=0 reduces to Omega_0", newey_west(z, 0), np.var(z), 1e-12))
    neg = sum(1 for _ in range(200) if newey_west(rng.normal(size=300), 8) < 0)
    out.append(("Theorem 1: PSD on 200 random series (0 negatives)", neg, 0, 0))
    z = rng.normal(size=200_000)
    out.append(("iid: HAC/OLS ratio ~ 1", newey_west(z, 12) / np.var(z), 1.0, 0.05))
    rho = 0.5
    e = rng.normal(size=400_000)
    x = np.zeros_like(e)
    for i in range(1, len(e)):
        x[i] = rho * x[i - 1] + e[i]
    out.append(("AR(1) 0.5: HAC/OLS -> (1+r)/(1-r) = 3",
                newey_west(x, 60) / np.var(x), 3.0, 0.15))

    # R5  Politis & Romano (1994): resampler against Lemma 1.
    rng = np.random.default_rng(2024)
    N, p, B = 200, 0.10, 40_000
    e = rng.normal(size=N + 50)
    x = np.array([e[i + 4] + 0.7 * e[i + 3] + 0.4 * e[i + 2] for i in range(N)])  # MA(2)
    want = pr_lemma1_variance(x, p)
    means = np.empty(B)
    for b in range(B):
        means[b] = x[stationary_bootstrap_indices(N, p, rng)].mean()
    got = N * np.mean((means - x.mean()) ** 2)
    out.append((f"MA(2), p={p}: bootstrap var vs Lemma 1", got, want, 0.06 * want))
    out.append(("p=1 reduces to iid bootstrap (C_N(0))",
                pr_lemma1_variance(x, 1.0), circ_autocov(x)[0], 1e-12))

    # R1  PSR / DSR.
    vals = [dsr(0.05, 50_000, V=1e-4, N=n) for n in [1, 10, 100, 1000, 10_000]]
    mono = all(vals[i] >= vals[i + 1] for i in range(len(vals) - 1))
    out.append(("DSR monotonically decreasing in N", float(mono), 1.0, 0))
    out.append(("SR* scales as sqrt(V)  [4x V -> 2x SR*]",
                sr_star(4e-4, 280) / sr_star(1e-4, 280), 2.0, 1e-10))
    out.append(("floored DSR at N=1, zero edge, ~ 0.50",
                dsr(0.0, 50_000, V=1e-4, N=1.0001), 0.50, 0.01))
    return out


# The 28 names, written out so a missing or renamed check is a failure here
# rather than a silently shorter parametrisation.
NAMES = (
    [f"SE(SR={sr:.2f}, T={T})" for sr, T, _ in R3A]
    + [f"eta(q={q}, rho={rho:+.2f})" for rho, q, _ in R3B]
    + [
        "w(1,3) exact",
        "w(2,3) exact",
        "w(3,3) exact",
        "m=0 reduces to Omega_0",
        "Theorem 1: PSD on 200 random series (0 negatives)",
        "iid: HAC/OLS ratio ~ 1",
        "AR(1) 0.5: HAC/OLS -> (1+r)/(1-r) = 3",
        "MA(2), p=0.1: bootstrap var vs Lemma 1",
        "p=1 reduces to iid bootstrap (C_N(0))",
        "DSR monotonically decreasing in N",
        "SR* scales as sqrt(V)  [4x V -> 2x SR*]",
        "floored DSR at N=1, zero edge, ~ 0.50",
    ]
)


@pytest.fixture(scope="module")
def probe():
    return {name: (got, want, tol) for name, got, want, tol in _probe()}


def test_the_probe_has_exactly_28_checks(probe):
    assert len(NAMES) == 28
    assert len(set(NAMES)) == 28
    assert list(probe) == NAMES


@pytest.mark.parametrize("name", NAMES)
def test_probe_check(probe, name):
    got, want, tol = probe[name]
    assert abs(got - want) <= tol, f"{name}: got={got: .6f}  want={want: .6f}  tol={tol}"
