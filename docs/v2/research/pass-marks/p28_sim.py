"""P-28 simulation: options A, B and C on fake data only (see simulation-plan.md).

Run: uv run --directory v2 python ../docs/v2/research/pass-marks/p28_sim.py
No real prices are read. Fixed seeds; the output is the results table.
"""
from __future__ import annotations

import math
import sys

import numpy as np
from scipy.special import ndtr, ndtri

T, S = 3011, 365            # research days (8.25 years), sealed days (one year)
V = 20                      # variants per idea
ALPHA = 0.05
B2 = 0.25                   # market loading squared (b = +-0.5)
C2 = 0.525                  # idea factor share; the variants of one idea correlate at B2 + C2
D2 = 1.0 - B2 - C2          # each variant's own noise
EULER = 0.5772156649015329
DF = 4                      # Student-t degrees of freedom (fat tails)

_raw = np.array([math.log(max(i, 2)) / (i * math.exp(math.sqrt(math.log(i)))) for i in range(1, 300_001)])
GAMMA = _raw / _raw.sum()
HARM = np.cumsum(1.0 / np.arange(1, 300_001))


def tdraw(rng, shape):
    return (rng.standard_t(DF, size=shape) / math.sqrt(DF / (DF - 2))).astype(np.float32)


def emax(n):
    if n <= 1:
        return 0.0
    return (1 - EULER) * ndtri(1 - 1 / n) + EULER * ndtri(1 - 1 / (n * math.e))


def psr(sr, sr0, skew, kurt, n):
    den = np.sqrt(np.maximum(1 - skew * sr + (kurt - 1) / 4 * sr * sr, 1e-12))
    return ndtr((sr - sr0) * math.sqrt(n - 1) / den)


def moments(x):
    m = x.mean(axis=-1)
    c = x - m[..., None]
    sd = np.sqrt((c * c).mean(axis=-1))
    skew = (c ** 3).mean(axis=-1) / sd ** 3
    kurt = (c ** 4).mean(axis=-1) / sd ** 4
    return m, sd, skew, kurt


def stream(rng, n, edge_share):
    """One stream of n ideas: per-idea pass/fail for each rule, and which ideas had an edge."""
    market = tdraw(rng, T + S)
    edge_ann = np.zeros(n)
    k = rng.random(n) < edge_share
    edge_ann[k] = rng.choice([1.0, 1.5], size=k.sum())
    out = {r: np.zeros(n, bool) for r in ("base", "A", "B", "C")}
    sealed_t = np.zeros(n)
    best_sr = np.zeros(n); best_sk = np.zeros(n); best_ku = np.zeros(n)
    dsr_in = np.zeros(n); p_idea = np.zeros(n); p_raw = np.zeros(n)
    all_sr = []
    for lo in range(0, n, 50):
        hi = min(n, lo + 50); m = hi - lo
        sign = rng.choice([-1.0, 1.0], size=(m, 1, 1)).astype(np.float32)
        x = (sign * math.sqrt(B2) * market[None, None, :]
             + math.sqrt(C2) * tdraw(rng, (m, 1, T + S))
             + math.sqrt(D2) * tdraw(rng, (m, V, T + S)))
        x += (edge_ann[lo:hi] / math.sqrt(365.0)).astype(np.float32)[:, None, None]
        mu, sd, sk, ku = moments(x[:, :, :T].astype(np.float64))
        sr = mu / sd                                   # per-day Sharpe of each variant
        all_sr.append(sr)
        j = sr.argmax(axis=1); r = np.arange(m)
        best_sr[lo:hi] = sr[r, j]; best_sk[lo:hi] = sk[r, j]; best_ku[lo:hi] = ku[r, j]
        sr0 = np.sqrt(sr.var(axis=1, ddof=1)) * emax(V)
        dsr_in[lo:hi] = psr(sr[r, j], sr0, sk[r, j], ku[r, j], T)
        p_raw[lo:hi] = 1 - ndtr(sr[r, j] * math.sqrt(T))
        p_idea[lo:hi] = np.minimum(1.0, V * p_raw[lo:hi])
        smu, ssd, _, _ = moments(x[r, j, T:].astype(np.float64))
        sealed_t[lo:hi] = smu / ssd * math.sqrt(S)
    all_sr = np.concatenate(all_sr)                    # (n, V), in test order
    flat = all_sr.reshape(-1)
    c1 = np.cumsum(flat); c2 = np.cumsum(flat * flat)
    base_ok = dsr_in >= 0.95
    out["base"] = base_ok & (p_raw <= 0.05)
    passes_b = 0
    for t in range(1, n + 1):
        i = t - 1
        cnt = V * t
        var_all = (c2[cnt - 1] - c1[cnt - 1] ** 2 / cnt) / (cnt - 1)
        sr0 = math.sqrt(max(var_all, 0.0)) * emax(cnt)
        out["A"][i] = base_ok[i] and psr(best_sr[i], sr0, best_sk[i], best_ku[i], T) >= 0.95
        bar_b = ALPHA * GAMMA[i] * max(passes_b, 1) / HARM[i]      # fixed before the result
        out["B"][i] = base_ok[i] and p_idea[i] <= bar_b
        passes_b += out["B"][i]
        out["C"][i] = base_ok[i] and p_idea[i] <= ALPHA * 6 / (math.pi ** 2 * t * t)
    sealed = {}
    for rname, ok in out.items():
        s = np.zeros(n, bool); looks = 0
        for i in np.flatnonzero(ok):
            looks += 1
            p = 1 - ndtr(sealed_t[i])
            s[i] = sealed_t[i] > 0 if rname == "base" else p <= 0.5 / HARM[looks - 1]
        sealed[rname] = s
    return out, sealed, edge_ann > 0


def main():
    plan = {10: 400, 100: 200, 1000: 40}
    rules = ("base", "A", "B", "C")
    print("| World | Ideas | Rule | Junk share among passes (research / +sealed) "
          "| Real edges found (research / +sealed) | Runs with any pass (noise) |")
    print("|---|---|---|---|---|---|")
    for world, share in (("noise", 0.0), ("planted", 0.10)):
        for n, runs in plan.items():
            rng = np.random.default_rng(28_000 + n + (7 if share else 0))
            tot = {r: [0, 0, 0, 0, 0, 0] for r in rules}   # junk, all, junk_s, all_s, any, any_s
            edges = 0; found = {r: [0, 0] for r in rules}
            for _ in range(runs):
                out, sealed, has = stream(rng, n, share)
                edges += has.sum()
                for r in rules:
                    o, s = out[r], sealed[r]
                    tot[r][0] += (o & ~has).sum(); tot[r][1] += o.sum()
                    tot[r][2] += (s & ~has).sum(); tot[r][3] += s.sum()
                    tot[r][4] += o.any(); tot[r][5] += s.any()
                    found[r][0] += (o & has).sum(); found[r][1] += (s & has).sum()
            for r in rules:
                j, a, js, as_, an, ans = tot[r]
                fdr = f"{j / a:.1%}" if a else "no passes"
                fdrs = f"{js / as_:.1%}" if as_ else "no passes"
                pw = f"{found[r][0] / edges:.1%} / {found[r][1] / edges:.1%}" if edges else "n/a"
                anyp = f"{an / runs:.1%} / {ans / runs:.1%}" if share == 0 else ""
                print(f"| {world} | {n} | {r} | {fdr} / {fdrs} | {pw} | {anyp} |")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
