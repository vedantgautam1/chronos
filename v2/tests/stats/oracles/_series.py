"""The fixed inputs every B08 oracle test uses (spec "Known answers and checks").

Series A: 2,000 normals with mean 2e-4 and sd 1e-2, drawn as
``numpy.random.default_rng(101).normal(2e-4, 1e-2, 2000)``.

Series B: AR(1) with phi = 0.5 driven by the same shocks, i.e. A's values:
``B[0] = A[0]`` and ``B[t] = 0.5 * B[t-1] + A[t]``. Starting at the first
shock, rather than drawing a burn-in, keeps B a function of A and nothing else.
"""

import numpy as np

T = 2000
SEED_A = 101
PHI = 0.5


def series_a() -> np.ndarray:
    return np.random.default_rng(SEED_A).normal(2e-4, 1e-2, T)


def series_b() -> np.ndarray:
    a = series_a()
    b = np.empty_like(a)
    b[0] = a[0]
    for t in range(1, a.size):
        b[t] = PHI * b[t - 1] + a[t]
    return b
