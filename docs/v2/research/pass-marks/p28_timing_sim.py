"""P-28 rerun: options A, B and C with planted TIMING edges and a random-entry null.

Fake data only; no prices are read. Plan and criteria: timing-rerun-plan.md.
Run from the repository root (numba is not a project dependency, so it is fetched aside):

  uv run --isolated --no-project --python 3.14 --with numba==0.68.1 --with numpy==2.5.5 \
      --with scipy==1.18.1 python docs/v2/research/pass-marks/p28_timing_sim.py MODE

MODE: prove   the null's known answers (thresholds in PROOF, committed before the first run)
      check   the shortcut against the full method (limits in CHECK, likewise)
      speed   timings only; prints no pass, junk or edge figure
      run     the full comparison (only after the plan is approved); `run planted 1000` does one cell

The null follows B45's sparse method: same trade count, holding times resampled with
replacement, the candidate's sides in random order, the same cost per trade, longest trade
first, start uniform among the bars where it fits, no overlap. p = (1 + G + E/2) / (1 + B).
"""
from __future__ import annotations

import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from numba import njit
from scipy.special import ndtr, ndtri

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "v2" / "src"))
from chronos2.stats.ranks import p_upper  # noqa: E402  (B07: the project's only p-value counter)

# ---- the world (hourly bars) ----
YEAR = 365 * 24
T = 3011 * 24                       # research bars, 8.25 years
S = YEAR                            # sealed bars, one year
NT, NS = 2475, 300                  # trades per variant: research, sealed (300 a year)
HOLDS = np.array([12, 8, 4, 2])     # holding times in bars, longest first, equally likely
V = 20                              # variants per idea
KEEP = math.sqrt(0.7)               # share of the base rule's trades each other variant keeps
THEME = 0.5                         # share of an idea's trades taken from the shared schedule
DRIFT = 1.0 / math.sqrt(YEAR)       # the market's own trend: always-long yearly Sharpe 1.0
COST = 0.015                        # per round trip, in units of one bar's volatility
DF = 4                              # Student-t degrees of freedom (fat tails)
SHARPES = (1.0, 1.5)                # planted timing advantage over random entries, yearly
# ---- the rules ----
ALPHA = 0.05
HITS = 10
BASE_DRAWS = 1000
SURE_FAIL = 50                      # 50 hits: p > 0.05 at 1,000 draws whatever follows, so every rule fails
IS_DRAWS = 1000                     # weighted draws behind the shortcut's tail probability
_raw = np.array([math.log(max(i, 2)) / (i * math.exp(math.sqrt(math.log(i)))) for i in range(1, 300_001)])
GAMMA = _raw / math.fsum(_raw)
HARM = np.cumsum(1.0 / np.arange(1, 300_001))
EULER = 0.5772156649015329
RULES = ("base", "A", "B", "C", "Bbar")   # Bbar: B's bar alone, without the DSR bar
WORKERS = int(os.environ.get("WORKERS", "8"))   # changes the time taken, never a result

# ---- thresholds fixed before the first run ----
PROOF = {"uniform_mean": (0.466, 0.539), "uniform_ks": 0.067, "uniform_005": (0.022, 0.078),  # B45 (b)
         "trend_max": 0.10, "trend_mean_test_min": 0.95,                                       # B45 (d2)
         "edge_min": 0.95, "edge10_min": 0.80}                                                 # B45 (c)
CHECK = {"z_max": 4.0, "pooled_ratio": (0.90, 1.10)}


# ---------------------------------------------------------------- compiled parts
@njit(cache=False)
def draw_uniform(rng, n):
    return min(int(rng.random() * n), n - 1)


@njit
def place(rng, occ, durs, starts):
    """Sequential placement, longest first (durs sorted descending). occ is marked in place.
    Returns False on a dead end. An earlier trade is never shorter when occ starts empty, so
    checking both ends would do; every bar is checked because occ may hold other trades."""
    n_bars = occ.size
    for i in range(durs.size):
        d = durs[i]
        m = n_bars - d
        tries = 0
        while True:
            s = draw_uniform(rng, m)
            ok = True
            for t in range(s, s + d):
                if occ[t]:
                    ok = False
                    break
            if ok:
                break
            tries += 1
            if tries >= 200:                      # crowded: list what fits, choose among it
                fit = np.empty(m, np.int64)
                k = 0
                run = 0
                for t in range(m + d - 1, -1, -1):
                    run = 0 if occ[t] else run + 1
                    if run >= d and t < m:
                        fit[k] = t
                        k += 1
                if k == 0:
                    return False
                s = fit[draw_uniform(rng, k)]
                break
        starts[i] = s
        occ[s:s + d] = True
    return True


@njit
def null_draws(rng, price, durs, n_long, cost, obs, n_draws, stop_hits, out):
    """Plain draws. Returns (hits, draws made); stops after stop_hits hits if that is > 0."""
    n = durs.size
    n_bars = price.size
    occ = np.zeros(n_bars, np.bool_)
    maxd = durs.max()
    cnt = np.zeros(maxd + 1, np.int64)
    d_sorted = np.empty(n, np.int64)
    starts = np.empty(n, np.int64)
    hits = 0.0
    for b in range(n_draws):
        while True:
            cnt[:] = 0
            tot = 0
            for _ in range(n):
                d = durs[draw_uniform(rng, n)]
                cnt[d] += 1
                tot += d
            if tot > n_bars - 1:
                continue
            k = 0
            for d in range(maxd, 0, -1):
                for _ in range(cnt[d]):
                    d_sorted[k] = d
                    k += 1
            occ[:] = False
            if place(rng, occ, d_sorted, starts):
                break
        left = n_long
        x = 0.0
        for i in range(n):
            move = price[starts[i] + d_sorted[i]] - price[starts[i]]
            if rng.random() * (n - i) < left:
                x += move
                left -= 1
            else:
                x -= move
        x -= n * cost
        if b < out.size:
            out[b] = x
        if x > obs:
            hits += 1.0
        elif x == obs:
            hits += 0.5
        if stop_hits > 0 and hits >= stop_hits:
            return hits, b + 1
    return hits, n_draws


@njit
def tail_weighted(rng, price, durs, holds, n_long, cost, obs, theta, n_draws):
    """The chance that one plain draw beats obs, by weighted (importance) sampling.

    Each trade starts at s with chance proportional to exp(theta * its P&L) among the bars where
    it fits, not uniformly; each draw then carries the exact ratio of the two chances as its
    weight. Same durations, sides, order and no-overlap rule as null_draws, so the estimate is
    unbiased for any theta. Returns (estimate, its standard error)."""
    n = durs.size
    n_bars = price.size
    h = holds.size
    w = np.zeros((h, 2, n_bars))
    w_max = np.zeros((h, 2))
    z0 = np.zeros((h, 2))
    for c in range(h):
        for s in range(n_bars - holds[c]):
            g = theta * (price[s + holds[c]] - price[s])
            w[c, 0, s] = math.exp(g)
            w[c, 1, s] = math.exp(-g)
        for k in range(2):
            w_max[c, k] = w[c, k].max()
            z0[c, k] = w[c, k].sum()
    which = np.empty(n, np.int64)
    for i in range(n):
        for c in range(h):
            if holds[c] == durs[i]:
                which[i] = c
    blocked = np.zeros((h, n_bars), np.bool_)
    s1 = 0.0
    s2 = 0.0
    for _ in range(n_draws):
        blocked[:] = False
        z = z0.copy()
        free = np.empty(h, np.int64)
        cnt = np.zeros(h, np.int64)
        for c in range(h):
            free[c] = n_bars - holds[c]
        for _i in range(n):
            cnt[which[draw_uniform(rng, n)]] += 1
        left = n_long
        remaining = n
        x = 0.0
        logw = 0.0
        for c in range(h):
            d = holds[c]
            m = n_bars - d
            for _i in range(cnt[c]):
                if rng.random() * remaining < left:
                    k = 0
                    left -= 1
                else:
                    k = 1
                remaining -= 1
                while True:
                    s = draw_uniform(rng, m)
                    if not blocked[c, s] and rng.random() * w_max[c, k] < w[c, k, s]:
                        break
                logw += math.log(z[c, k] / free[c])
                move = price[s + d] - price[s]
                x += move if k == 0 else -move
                for c2 in range(c, h):
                    d2 = holds[c2]
                    for q in range(max(0, s - d2 + 1), min(n_bars - d2, s + d)):
                        if not blocked[c2, q]:
                            blocked[c2, q] = True
                            free[c2] -= 1
                            z[c2, 0] -= w[c2, 0, q]
                            z[c2, 1] -= w[c2, 1, q]
        if x - n * cost > obs:
            v = math.exp(logw - theta * x)
            s1 += v
            s2 += v * v
    mean = s1 / n_draws
    return mean, math.sqrt(max(s2 / n_draws - mean * mean, 0.0) / n_draws)


@njit
def trade_stats(ret, starts, durs, sides, cost, n_bars):
    """Total, and the per-bar mean, sd, skew and kurtosis of a rule's net returns (flat bars 0)."""
    a = b = c = e = 0.0
    for i in range(starts.size):
        for j in range(durs[i]):
            r = sides[i] * ret[starts[i] + j]
            if j == durs[i] - 1:
                r -= cost
            a += r
            b += r * r
            c += r * r * r
            e += r * r * r * r
    m = a / n_bars
    m2 = b / n_bars - m * m
    m3 = c / n_bars - 3 * m * b / n_bars + 2 * m ** 3
    m4 = e / n_bars - 4 * m * c / n_bars + 6 * m * m * b / n_bars - 3 * m ** 4
    sd = math.sqrt(m2)
    return a, m, sd, m3 / sd ** 3, m4 / sd ** 4


# ---------------------------------------------------------------- building ideas
def prices(ret):
    """Open prices: a trade from bar s to s + d earns ret[s] + ... + ret[s + d - 1]."""
    return np.concatenate([[0.0], np.cumsum(ret)[:-1]])


def add_trades(rng, n_bars, fixed_s, fixed_d, durs):
    """Random starts for durs that avoid the fixed trades."""
    durs = np.sort(durs)[::-1].astype(np.int64)
    while True:
        occ = np.zeros(n_bars, bool)
        for d in np.unique(fixed_d):
            s = fixed_s[fixed_d == d]
            for j in range(d):
                occ[s + j] = True
        out = np.empty(durs.size, np.int64)
        if place(rng, occ, durs, out):
            return out, durs


def schedule(rng, n_bars, n):
    none = np.empty(0, np.int64)
    s, d = add_trades(rng, n_bars, none, none, rng.choice(HOLDS, size=n))
    return s, d, rng.choice([-1.0, 1.0], size=n)


def base_rule(rng, n_bars, n, theme, sign, one_sided):
    """An idea's base rule: THEME of its trades from the shared schedule (its sides times the
    idea's sign), the rest its own. Returns starts, durations, sides, and which are its own."""
    k = int(round(THEME * n))
    pick = rng.permutation(n)[:k]
    s1, d1 = theme[0][pick], theme[1][pick]
    s2, d2 = add_trades(rng, n_bars, s1, d1, rng.choice(HOLDS, size=n - k))
    side = np.concatenate([sign * theme[2][pick], rng.choice([-1.0, 1.0], size=n - k)])
    if one_sided:
        side[:] = sign
    return np.concatenate([s1, s2]), np.concatenate([d1, d2]), side, np.arange(n) >= k


def variant(rng, n_bars, rule):
    """Another setting of the rule: KEEP of its trades, the others moved to random bars."""
    s, d, side, _ = rule
    n = s.size
    perm = rng.permutation(n)
    keep, move = perm[: int(round(KEEP * n))], perm[int(round(KEEP * n)):]
    s2, d2 = add_trades(rng, n_bars, s[keep], d[keep], d[move])
    return np.concatenate([s[keep], s2]), np.concatenate([d[keep], d2]), np.concatenate([side[keep], side[move]])


def bump(n_bars, rule, size):
    """The planted timing edge: size per bar, in the rule's direction, only in the periods of the
    rule's own trades, less its average over all bars, so it adds no trend at all."""
    s, d, side, own = rule
    e = np.zeros(n_bars)
    for si, di, sd in zip(s[own], d[own], side[own]):
        e[si:si + di] = size * sd
    return e - e.mean()


def bump_size(sharpe, n_bars, rule):
    """The size at which the rule beats random entries by `sharpe` a year (before costs)."""
    unit = bump(n_bars, rule, 1.0)
    cum = np.concatenate([[0.0], np.cumsum(unit)])
    gain = float((rule[2] * (cum[rule[0] + rule[1]] - cum[rule[0]])).sum())
    return sharpe * math.sqrt(n_bars / YEAR) * math.sqrt(rule[1].sum()) / gain


def noise(rng, n):
    return DRIFT + rng.standard_t(DF, size=n) / math.sqrt(DF / (DF - 2))


# ---------------------------------------------------------------- one idea's evidence
def emax(n):
    return 0.0 if n <= 1 else (1 - EULER) * ndtri(1 - 1 / n) + EULER * ndtri(1 - 1 / (n * math.e))


def psr(sr, sr0, skew, kurt, n):
    return ndtr((sr - sr0) * math.sqrt(n - 1) / math.sqrt(max(1 - skew * sr + (kurt - 1) / 4 * sr * sr, 1e-12)))


def null_evidence(rng, price, durs, sides, obs, tail_draws=IS_DRAWS):
    """(hits in the first 1,000 draws, chance q that a further draw is a hit, its standard error).
    The draws stop at SURE_FAIL hits, when every rule's answer is already no.
    q is only needed, and only worked out, when fewer than HITS of the 1,000 draws were hits."""
    vals = np.empty(BASE_DRAWS)
    n_long = int((sides > 0).sum())
    hits, _ = null_draws(rng, price, durs, n_long, COST, obs, BASE_DRAWS, SURE_FAIL, vals)
    if hits >= HITS:
        return hits, np.nan, np.nan
    theta = (obs - vals.mean()) / vals.var()
    q, se = tail_weighted(rng, price, durs, HOLDS, n_long, COST, obs, theta, tail_draws)
    return hits, min(q, 1.0), se


def draw_cap(bar):
    return max(BASE_DRAWS, math.ceil(HITS * V / bar))


def null_passes(rng, hits, q, bar):
    """The sequential null at this bar: does the run reach its cap with p x variants <= bar?
    The draws after the first 1,000 are counted by one binomial draw with chance q each."""
    if hits >= HITS:
        return False
    cap = draw_cap(bar)
    total = hits + rng.binomial(cap - BASE_DRAWS, q)
    return bool(total < HITS and min(1.0, V * (1 + total) / (1 + cap)) <= bar)


def stream(args):
    """One stream of n ideas on one shared price path. Returns counts per rule."""
    seed, n, share = args
    rng = np.random.default_rng(seed)
    theme_r, theme_s = schedule(rng, T, NT), schedule(rng, S, NS)
    ret_r, ret_s = noise(rng, T), noise(rng, S)
    has = rng.random(n) < share
    ideas = []
    for i in range(n):
        sign, one_sided = rng.choice([-1.0, 1.0]), rng.random() < 0.5
        r = base_rule(rng, T, NT, theme_r, sign, one_sided)
        s = base_rule(rng, S, NS, theme_s, sign, one_sided)
        ideas.append((r, s))
        if has[i]:
            size = bump_size(rng.choice(SHARPES), T, r)
            ret_r += bump(T, r, size)
            ret_s += bump(S, s, size)
    price = prices(ret_r)
    srs, best, dsr, sealed_1x, sealed_p, ev = [], [], [], [], [], []
    for r, s in ideas:
        rules = [r[:3]] + [variant(rng, T, r) for _ in range(V - 1)]
        st = np.array([trade_stats(ret_r, *u, COST, T) for u in rules])
        sr = st[:, 1] / st[:, 2]
        j = int(sr.argmax())
        srs.append(sr)
        best.append((sr[j], st[j, 3], st[j, 4]))
        dsr.append(psr(sr[j], sr.std(ddof=1) * emax(V), st[j, 3], st[j, 4], T))
        chosen = s[:3] if j == 0 else variant(rng, S, s)
        sealed_1x.append(trade_stats(ret_s, *chosen, COST, S)[0])
        a = trade_stats(ret_s, *chosen, 2 * COST, S)
        sealed_p.append(1 - ndtr(a[1] / a[2] * math.sqrt(S)) if a[0] > 0 else 1.0)
        ev.append(null_evidence(rng, price, rules[j][1], rules[j][2], st[j, 0]))
    # the rules, in stream order; every bar is fixed from the passes before the idea
    flat = np.concatenate(srs)
    c1, c2 = np.cumsum(flat), np.cumsum(flat * flat)
    ok = {r: np.zeros(n, bool) for r in RULES}
    passed = {"B": 0, "Bbar": 0}
    for i in range(n):
        t, cnt = i + 1, V * (i + 1)
        hits, q, _ = ev[i]
        base_null = (1 + hits) / (1 + BASE_DRAWS) <= 0.05
        base = dsr[i] >= 0.95 and base_null
        ok["base"][i] = base
        sr0 = math.sqrt(max((c2[cnt - 1] - c1[cnt - 1] ** 2 / cnt) / (cnt - 1), 0.0)) * emax(cnt)
        ok["A"][i] = base and psr(best[i][0], sr0, best[i][1], best[i][2], T) >= 0.95
        for r in ("B", "Bbar"):
            bar = ALPHA * GAMMA[i] * max(passed[r], 1) / HARM[i]
            ok[r][i] = (r == "Bbar" or base) and null_passes(rng, hits, q, bar)
            passed[r] += int(ok[r][i])
        ok["C"][i] = base and null_passes(rng, hits, q, ALPHA * 6 / (math.pi * t) ** 2)
    out = {}
    for r in RULES:
        s, looks = np.zeros(n, bool), 0
        for i in np.flatnonzero(ok[r]):
            looks += 1
            s[i] = sealed_1x[i] > 0 if r == "base" else sealed_p[i] <= 0.5 / HARM[looks - 1]
        o = ok[r]
        out[r] = np.array([(o & ~has).sum(), o.sum(), (s & ~has).sum(), s.sum(), o.any(), s.any(),
                           (o & has).sum(), (s & has).sum()])
    return out, int(has.sum()), sum(1 for e in ev if e[0] < HITS)


# ---------------------------------------------------------------- modes
def prove_small(kind, worlds):
    """B45's own known answers (b), (c) and (d2), on its own worlds and seeds, 199 draws."""
    seed, n_bars = {"b": (45001, 1500), "c": (45003, 1500), "d2": (45004, 1500)}[kind]
    rng = np.random.default_rng(seed)
    ps, mean_test = [], 0
    for _ in range(worlds):
        if kind == "d2":
            s, d, side = np.arange(18) * 83 + 10, np.full(18, 50), np.ones(18)
        else:
            d = np.sort(rng.choice([5, 10, 20], size=20) if kind == "b" else np.full(20, 10))[::-1].astype(np.int64)
            s = np.empty(20, np.int64)
            while not place(rng, np.zeros(n_bars, bool), d, s):
                pass
            side = rng.choice([-1.0, 1.0], size=20) if kind == "b" else np.ones(20)
        ret = rng.standard_normal(n_bars) + (0.5 if kind == "d2" else 0.0)
        if kind == "c":
            for si in s:
                ret[si:si + 10] += 1.5 / math.sqrt(10)
        price = prices(ret)
        pnl = side * (price[s + d] - price[s])
        vals = np.empty(199)
        hits, _ = null_draws(rng, price, d, int((side > 0).sum()), 0.0, pnl.sum(), 199, 0, vals)
        p = p_upper(vals, pnl.sum())
        assert p == (1 + hits) / 200
        ps.append(p)
        mean_test += pnl.mean() / pnl.std(ddof=1) * math.sqrt(pnl.size) > 1.7396   # t(17), 5% one-sided
    return np.array(ps), mean_test / worlds


def prove_large(args):
    """One world at the simulation's own size, one rule (no best-of-20): its timing-null p at
    1,000 draws, and its mean-return test's p. Trend: always long, no timing, in a market whose
    trend alone gives the rule itself a yearly Sharpe of 1.5. Edge: a planted timing advantage."""
    kind, seed = args
    rng = np.random.default_rng([28_100, seed])
    rule = base_rule(rng, T, NT, schedule(rng, T, NT), 1.0, kind == "trend" or bool(rng.random() < 0.5))
    ret = noise(rng, T)
    if kind == "trend":
        ret += 1.5 / math.sqrt(YEAR) / math.sqrt(rule[1].sum() / T) - DRIFT
    else:
        ret += bump(T, rule, bump_size(float(kind), T, rule))
    price = prices(ret)
    total, m, sd, _, _ = trade_stats(ret, *rule[:3], COST, T)
    vals = np.empty(BASE_DRAWS)
    null_draws(rng, price, rule[1], int((rule[2] > 0).sum()), COST, total, BASE_DRAWS, 0, vals)
    return p_upper(vals, total), 1 - ndtr(m / sd * math.sqrt(T))


def prove(pool):
    good = True

    def line(name, value, passed):
        nonlocal good
        good &= bool(passed)
        print(f"| {name} | {value} | {'pass' if passed else 'FAIL'} |")

    print("| Known answer | Result | |\n|---|---|---|")
    p, _ = prove_small("b", 1000)
    x = np.sort(p)
    ks = max((np.arange(1, 1001) / 1000 - x).max(), (x - np.arange(1000) / 1000).max())
    lo, hi = PROOF["uniform_mean"]
    line(f"Random entries: mean p in [{lo}, {hi}]", f"{p.mean():.4f}", lo <= p.mean() <= hi)
    line(f"Random entries: KS distance < {PROOF['uniform_ks']}", f"{ks:.4f}", ks < PROOF["uniform_ks"])
    lo, hi = PROOF["uniform_005"]
    line(f"Random entries: share p <= 0.05 in [{lo}, {hi}]", f"{(p <= .05).mean():.3f}", lo <= (p <= .05).mean() <= hi)
    p, _ = prove_small("c", 200)
    line(f"B45 (c) timing edge: share passing >= {PROOF['edge_min']}", f"{(p <= .05).mean():.3f}", (p <= .05).mean() >= PROOF["edge_min"])
    p, mt = prove_small("d2", 300)
    line(f"B45 (d2) trend, no timing: share passing <= {PROOF['trend_max']}", f"{(p <= .05).mean():.3f}", (p <= .05).mean() <= PROOF["trend_max"])
    line(f"B45 (d2) the old mean test is fooled: >= {PROOF['trend_mean_test_min']}", f"{mt:.3f}", mt >= PROOF["trend_mean_test_min"])
    for kind, off in (("trend", 0), ("1.5", 1000), ("1.0", 2000)):
        r = np.array(list(pool.map(prove_large, [(kind, off + i) for i in range(400)], chunksize=5)))
        share, old = (r[:, 0] <= .05).mean(), (r[:, 1] <= .05).mean()
        if kind == "trend":
            line(f"Full size, trend, no timing: share passing <= {PROOF['trend_max']}", f"{share:.3f}", share <= PROOF["trend_max"])
            line(f"Full size, the old mean test is fooled: >= {PROOF['trend_mean_test_min']}", f"{old:.3f}", old >= PROOF["trend_mean_test_min"])
        else:
            k = "edge_min" if kind == "1.5" else "edge10_min"
            line(f"Full size, timing edge of Sharpe {kind}: share passing >= {PROOF[k]}", f"{share:.3f}", share >= PROOF[k])
    print("\nThe null is", "PROVEN by these answers." if good else "NOT proven. Stop.")


def check_world(seed, target):
    """A single rule whose planted edge puts it about `target` null standard deviations out."""
    rng = np.random.default_rng([28_200, seed])
    rule = base_rule(rng, T, NT, schedule(rng, T, NT), rng.choice([-1.0, 1.0]), bool(rng.random() < 0.5))
    ret = noise(rng, T)
    price, vals = prices(ret), np.empty(BASE_DRAWS)
    n_long = int((rule[2] > 0).sum())
    null_draws(rng, price, rule[1], n_long, COST, 0.0, BASE_DRAWS, 0, vals)
    return rng, price, rule, n_long, vals.mean() + target * vals.std(), vals


def check_brute(args):
    seed, target, chunk, draws = args
    _, price, rule, n_long, obs, _ = check_world(seed, target)
    rng = np.random.default_rng([28_300, seed, chunk])
    return seed, null_draws(rng, price, rule[1], n_long, COST, obs, draws, 0, np.empty(0))[0]


def check_short(args):
    seed, target, tilt = args
    rng, price, rule, n_long, obs, vals = check_world(seed, target)
    theta = tilt * (obs - vals.mean()) / vals.var()
    return tail_weighted(rng, price, rule[1], HOLDS, n_long, COST, obs, theta, IS_DRAWS)


# (null sds out, worlds, full draws per world)
CHECK_PLAN = ((3.1, 8, 100_000), (3.7, 8, 500_000), (4.3, 6, 2_000_000))
CHUNK = 100_000


def check(pool):
    """(1) The shortcut's tail chance against counting full draws. (2) Far past what full draws can
    reach, two different tilts must agree with each other."""
    jobs, meta, seed = [], [], 0
    for target, worlds, draws in CHECK_PLAN:
        for _ in range(worlds):
            meta.append((seed, target, draws))
            jobs += [(seed, target, c, CHUNK) for c in range(draws // CHUNK)]
            seed += 1
    t0 = time.time()
    hits = dict.fromkeys(range(seed), 0.0)
    for s, h in pool.map(check_brute, jobs):
        hits[s] += h
    print(f"Full draws: {len(jobs) * CHUNK:,} in {time.time() - t0:.0f} s\n")
    print("| World | Full draws | Hits | Full-method chance | Shortcut chance | Ratio | z |\n|---|---|---|---|---|---|---|")
    good, num, den = True, 0.0, 0.0
    for (s, _, draws), (q, se) in zip(meta, pool.map(check_short, [(s, t, 1.0) for s, t, _ in meta])):
        f = hits[s] / draws
        z = (q - f) / math.sqrt(se ** 2 + max(f, 1 / draws) / draws)
        w = 1.0 / ((se / q) ** 2 + 1 / max(hits[s], 1.0))
        num, den = num + w * q / max(f, 1 / draws), den + w
        good &= abs(z) <= CHECK["z_max"]
        print(f"| {s} | {draws:,} | {hits[s]:.0f} | {f:.2e} | {q:.2e} | {q / max(f, 1 / draws):.2f} | {z:+.1f} |")
    lo, hi = CHECK["pooled_ratio"]
    good &= lo <= num / den <= hi
    print(f"\nPooled ratio {num / den:.3f} (allowed {lo} to {hi})\n")
    print("| World | Tilt 1.0 | Tilt 0.9 | z |\n|---|---|---|---|")
    far = [(100 + i, t) for i, t in enumerate((5.0, 5.0, 5.5, 5.5, 6.0, 6.0))]
    a = list(pool.map(check_short, [(s, t, 1.0) for s, t in far]))
    b = list(pool.map(check_short, [(s, t, 0.9) for s, t in far]))
    for (s, _), (q1, e1), (q2, e2) in zip(far, a, b):
        z = (q1 - q2) / math.hypot(e1, e2)
        good &= abs(z) <= CHECK["z_max"]
        print(f"| {s} | {q1:.2e} | {q2:.2e} | {z:+.1f} |")
    print("\nThe shortcut", "AGREES with the full method." if good else "does NOT agree. Stop.")


def warm_up(k):
    """Compile everything in this worker before the clock starts."""
    stream((k, 1, 1.0))
    check_short((900 + k, 4.0, 1.0))
    time.sleep(2)                                  # so that no worker takes two of these


def speed(pool):
    """Timings only. The streams' results are thrown away unseen."""
    _, price, rule, n_long, _, vals = check_world(900, 4.0)
    rng, far = np.random.default_rng(1), vals.mean() + 5 * vals.std()
    null_draws(rng, price, rule[1], n_long, COST, far, 10, 0, vals)
    tail_weighted(rng, price, rule[1], HOLDS, n_long, COST, far, 0.03, 2)
    t0 = time.time(); null_draws(rng, price, rule[1], n_long, COST, far, 5000, 0, vals)
    plain = (time.time() - t0) / 5000
    t0 = time.time(); tail_weighted(rng, price, rule[1], HOLDS, n_long, COST, far, 0.03, 1000)
    print(f"One full draw: {plain * 1e6:.0f} us. One weighted draw: {(time.time() - t0) * 1e3:.0f} us.")
    for t in (1, 10, 100, 1000):
        cap = draw_cap(ALPHA * GAMMA[t - 1] / HARM[t - 1])
        print(f"Idea {t}: cap {cap:,} draws = {cap * plain / 3600:.2f} core-hours by the full method")
    list(pool.map(warm_up, range(WORKERS)))
    for share in (0.0, 0.1):
        t0 = time.time()
        res = list(pool.map(stream, [([28_900, k, int(share * 10)], 100, share) for k in range(WORKERS)]))
        wall = time.time() - t0
        print(f"{len(res)} streams of 100, planted share {share}: {wall:.0f} s on {WORKERS} processes, "
              f"{wall / len(res) * 10:.0f} ms of wall time per idea; {sum(r[2] for r in res) / len(res):.0f}% needed the shortcut")


PLAN = {10: 400, 100: 200, 1000: 40}


def run(pool, only=None):
    """All six cells, or one, such as `run planted 1000`. Seeds belong to the stream, so a cell's
    figures are the same however the work is split."""
    print("| World | Ideas | Rule | Junk share among passes (research / +sealed) "
          "| Real edges found (research / +sealed) | Runs with any pass (noise) |\n|---|---|---|---|---|---|")
    for w, share in enumerate((0.0, 0.10)):
        for n, runs in PLAN.items():
            if only and only != ["planted" if share else "noise", str(n)]:
                continue
            res = list(pool.map(stream, [([28_000, w, n, k], n, share) for k in range(runs)]))
            edges = sum(r[1] for r in res)
            for rule in RULES:
                j, a, js, as_, an, ans, f, fs = sum(r[0][rule] for r in res)
                fdr = f"{j / a:.1%} ({j}/{a})" if a else "no passes"
                fdrs = f"{js / as_:.1%} ({js}/{as_})" if as_ else "no passes"
                pw = f"{f / edges:.1%} / {fs / edges:.1%}" if edges else "n/a"
                anyp = f"{an / runs:.1%} / {ans / runs:.1%}" if share == 0 else ""
                print(f"| {'planted' if share else 'noise'} | {n} | {rule} | {fdr} / {fdrs} | {pw} | {anyp} |", flush=True)


if __name__ == "__main__":
    with ProcessPoolExecutor(WORKERS) as ex:
        if sys.argv[1] == "run":
            run(ex, sys.argv[2:])
        else:
            {"prove": prove, "check": check, "speed": speed}[sys.argv[1]](ex)
