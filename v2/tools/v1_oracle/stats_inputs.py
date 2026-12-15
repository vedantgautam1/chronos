"""The inputs of the statistics oracle, drawn the same way on both sides.

``dump_stats.py`` calls this in the **v1** environment to build the arguments
it hands v1's functions, and ``v2/tests/stats/test_v1_parity.py`` calls it in
the **v2** environment to rebuild exactly the same arguments for v2's port.
One drawing routine, two callers: the arguments are never written out twice,
so they cannot drift apart.

They also cannot drift silently. The oracle file records every scalar
argument by ``repr`` and every array argument by its shape and a SHA-256 of
its bytes, and the parity test checks its rebuilt arguments against those
before it compares a single output. If numpy ever draws differently in the
two environments, that check fails and says so, rather than the outputs
disagreeing for no visible reason.

The ranges are not here: they are written at the top of ``dump_stats.py``
(build B06's spec, Deliver 3) and recorded in the oracle file's header, and
both callers pass them in.

numpy only. No v1 import, no v2 import, no I/O.
"""

import hashlib

import numpy as np

# The 17 functions, in the order the oracle file lists them.
FUNCTIONS = (
    "lo_se_sharpe",
    "lo_eta",
    "newey_west",
    "nw_weights",
    "circ_autocov",
    "pr_lemma1_variance",
    "stationary_bootstrap_indices",
    "block_p_from_returns",
    "sr_star",
    "psr",
    "dsr",
    "per_bar_sharpe",
    "sample_skewness",
    "sample_kurtosis",
    "mean_pairwise_correlation",
    "effective_trials",
    "years_to_significance",
)

# The bootstrap's generator is an argument too; it is recorded by this marker,
# because what matters is its state, and its state is fixed by the seed and by
# the draws made before it.
RNG_MARK = "the seed's generator, after the arguments before it"


# ---------------------------------------------------------------- drawing


def _uniform(rng, bounds):
    lo, hi = bounds
    return float(rng.uniform(lo, hi))


def _integer(rng, bounds):
    """Inclusive at both ends."""
    lo, hi = bounds
    return int(rng.integers(lo, hi + 1))


def _pick(rng, options):
    return options[int(rng.integers(0, len(options)))]


def _returns(rng, ranges):
    """One return series: AR(1) around the mean, normal innovations.

    x[0] = mean + e[0];  x[t] = mean + phi * (x[t-1] - mean) + e[t].
    With phi = 0 this is plain normal returns with the stated mean and sd.
    The recursion runs on Python floats, so it is the same on every machine.
    """
    n = _integer(rng, ranges["returns_length"])
    phi = float(_pick(rng, ranges["ar1_phi"]))
    mean = float(ranges["returns_mean"])
    e = rng.normal(0.0, float(ranges["returns_sd"]), n).tolist()
    out = [mean + e[0]]
    for shock in e[1:]:
        out.append(mean + phi * (out[-1] - mean) + shock)
    return np.array(out, dtype=np.float64)


def _trial_matrix(rng, ranges):
    """Rows of correlated trial returns: a shared series times a loading, plus
    each trial's own normal returns, so the mean correlation is not near 0."""
    m = _integer(rng, ranges["trials"])
    n = _integer(rng, ranges["returns_length"])
    loading = _uniform(rng, ranges["common_loading"])
    mean = float(ranges["returns_mean"])
    sd = float(ranges["returns_sd"])
    common = rng.normal(0.0, sd, n)
    own = rng.normal(mean, sd, (m, n))
    return own + loading * common


def draw(name, seed, ranges):
    """The arguments for one call: ``(args, kwargs)``.

    Every call starts a fresh ``numpy.random.default_rng(seed)``, so the
    arguments for one function never depend on another function's draws.
    """
    rng = np.random.default_rng(seed)
    if name == "lo_se_sharpe":
        return [_uniform(rng, ranges["sr_annual"]), _integer(rng, ranges["T"])], {}
    if name == "lo_eta":
        q = _integer(rng, ranges["lo_q"])
        zero = rng.random() < float(ranges["lo_rho_zero_share"])
        rho = 0.0 if zero else _uniform(rng, ranges["lo_rho"])
        return [q, rho], {}
    if name == "newey_west":
        h = _returns(rng, ranges)
        return [h, _integer(rng, ranges["nw_lag"])], {}
    if name == "nw_weights":
        return [_integer(rng, ranges["nw_weights_m"])], {}
    if name == "circ_autocov":
        return [_returns(rng, ranges)], {}
    if name == "pr_lemma1_variance":
        x = _returns(rng, ranges)
        return [x, _uniform(rng, ranges["bootstrap_p"])], {}
    if name == "stationary_bootstrap_indices":
        n = _integer(rng, ranges["returns_length"])
        p = _uniform(rng, ranges["bootstrap_p"])
        return [n, p, rng], {}
    if name == "block_p_from_returns":
        return [_returns(rng, ranges)], {}
    if name == "sr_star":
        v = _uniform(rng, ranges["V"])
        return [v, _pick(rng, ranges["N"])], {}
    if name == "psr":
        sr_hat = _uniform(rng, ranges["sr_per_bar"])
        bench = _uniform(rng, ranges["sr_bench"])
        t = _integer(rng, ranges["T"])
        skew = _uniform(rng, ranges["skew"])
        kurt = _uniform(rng, ranges["kurt"])
        return [sr_hat, bench, t, skew, kurt], {}
    if name == "dsr":
        sr_hat = _uniform(rng, ranges["sr_per_bar"])
        t = _integer(rng, ranges["T"])
        v = _uniform(rng, ranges["V"])
        n = _pick(rng, ranges["N"])
        skew = _uniform(rng, ranges["skew"])
        kurt = _uniform(rng, ranges["kurt"])
        floor = bool(rng.integers(0, 2))
        return [sr_hat, t, v, n, skew, kurt], {"floor_at_zero": floor}
    if name in ("per_bar_sharpe", "sample_skewness", "sample_kurtosis"):
        return [_returns(rng, ranges)], {}
    if name == "mean_pairwise_correlation":
        return [_trial_matrix(rng, ranges)], {}
    if name == "effective_trials":
        rho_bar = _uniform(rng, ranges["rho_bar"])
        return [rho_bar, _integer(rng, ranges["M"])], {}
    if name == "years_to_significance":
        sr = _uniform(rng, ranges["sr_annual"])
        alpha = _uniform(rng, ranges["alpha"])
        power = _uniform(rng, ranges["power"])
        return [sr, alpha, power], {}
    raise KeyError(f"no inputs are defined for {name!r}")


# ---------------------------------------------------------------- recording


def encode_arg(value):
    """How an argument is written into the oracle file: exactly, but small."""
    if isinstance(value, np.random.Generator):
        return {"rng": RNG_MARK}
    if isinstance(value, np.ndarray):
        data = np.ascontiguousarray(value, dtype="<f8")
        return {
            "array": {
                "shape": list(data.shape),
                "sha256": hashlib.sha256(data.tobytes()).hexdigest(),
            }
        }
    if isinstance(value, bool):
        return {"bool": value}
    if isinstance(value, int):
        return {"int": value}
    if isinstance(value, float):
        return {"float": repr(value)}
    raise TypeError(f"cannot record an argument of type {type(value).__name__}")


def encode_out(value):
    """How a result is written: floats by ``repr``, integers as integers."""
    if isinstance(value, np.ndarray):
        if np.issubdtype(value.dtype, np.integer):
            return {"int[]": [int(v) for v in value.tolist()]}
        return {"float[]": [repr(float(v)) for v in value.tolist()]}
    if isinstance(value, (bool, np.bool_)):
        raise TypeError("no oracle function returns a bool")
    if isinstance(value, (float, np.floating)):
        return {"float": repr(float(value))}
    raise TypeError(f"cannot record a result of type {type(value).__name__}")
