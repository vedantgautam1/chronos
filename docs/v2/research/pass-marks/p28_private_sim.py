"""P-28, one possible rerun with the fake market repaired. NOT APPROVED: `run` refuses until it is.

The last run (p28_timing_sim.py) planted every edge in the one price path all ideas share, so ideas
labelled junk picked up other ideas' edges (timing-rerun-results.md, section 4). Here a planted edge
is added only to that idea's own private copy of the path. Junk ideas see the path with no edge in it.
Everything else is imported from p28_timing_sim.py, or is its code line for line (`same` checks this).
Plan, criteria and seeds: private-edge-rerun-plan.md. Fake data only; no prices are read.

  uv run --isolated --no-project --python 3.14 --with numba==0.68.1 --with numpy==2.5.5 \
      --with scipy==1.18.1 python docs/v2/research/pass-marks/p28_private_sim.py MODE

MODE: same      the rules are the last run's, line for line; prints every line that differs elsewhere
      inherit   the proof: planted edge picked up by ideas, at 10, 100 and 1,000 ideas
      evidence  a smoke test of the changed code: finite evidence, no option judged; timings only
      run --founder-approved OUTDIR [noise|planted SIZE]   the scored comparison, once
"""
from __future__ import annotations

import difflib
import inspect
import json
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

import p28_timing_sim as last
from p28_timing_sim import (  # noqa: F401  (the rules' block below uses these names)
    ALPHA, BASE_DRAWS, COST, GAMMA, HARM, NS, NT, PLAN, RULES, S, SHARPES, T, V, WORKERS, YEAR,
    base_rule, bump, bump_size, emax, ndtr, noise, null_evidence, null_passes, prices, psr, schedule,
    trade_stats, variant,
)

RUN_SEED, PROOF_SEED, SMOKE_SEED = 29_000, 29_100, 29_200      # none used before
PROOF_STREAMS = 40
# Fixed before the first run of `inherit`. Sizes are in null standard deviations.
PROOF = {"inherited_max": 1e-6,      # any idea, any variant, research or sealed: no edge but its own
         "own_error_max": 1e-6,      # a planted base rule has exactly its planted edge
         "old_rms_min": 0.5}         # the measure must still see the old flaw, at 1,000 ideas


# ---------------------------------------------------------------- the repaired market
def build(args):
    """One stream's shared path, with no edge in it, and its ideas; `sizes` is 0 for a junk idea.
    The random draws are the last run's, in the same order."""
    seed, n, share = args
    rng = np.random.default_rng(seed)
    theme_r, theme_s = schedule(rng, T, NT), schedule(rng, S, NS)
    ret_r, ret_s = noise(rng, T), noise(rng, S)
    ret_r.setflags(write=False)                    # nothing can be planted in the shared path
    ret_s.setflags(write=False)
    has = rng.random(n) < share
    ideas, sizes = [], np.zeros(n)
    for i in range(n):
        sign, one_sided = rng.choice([-1.0, 1.0]), rng.random() < 0.5
        r = base_rule(rng, T, NT, theme_r, sign, one_sided)
        s = base_rule(rng, S, NS, theme_s, sign, one_sided)
        ideas.append((r, s))
        if has[i]:
            sizes[i] = bump_size(rng.choice(SHARPES), T, r)
    return rng, n, has, ideas, sizes, ret_r, ret_s


def own_path(ret, rule, size):
    """The path one idea is tested on: the shared path, plus its own planted edge if it has one."""
    return ret if size == 0 else ret + bump(ret.size, rule, size)


def gather(world):
    """Each idea's evidence, on its own path. No rule is applied here."""
    rng, n, has, ideas, sizes, shared_r, shared_s = world
    srs, best, dsr, sealed_1x, sealed_p, ev = [], [], [], [], [], []
    for (r, s), size in zip(ideas, sizes):
        ret_r, ret_s = own_path(shared_r, r, size), own_path(shared_s, s, size)
        price = prices(ret_r)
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
    return rng, n, has, srs, best, dsr, sealed_1x, sealed_p, ev


def judge(rng, n, has, srs, best, dsr, sealed_1x, sealed_p, ev):
    """The options. From the first comment to the end, the last run's code, line for line."""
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


HITS = last.HITS


def stream(args):
    return judge(*gather(build(args)))


# ---------------------------------------------------------------- the checks
def same(_pool):
    """Compares source text only; judges nothing."""
    mark = "    # the rules, in stream order"
    old = inspect.getsource(last.stream)
    new = inspect.getsource(judge)
    ok = old[old.index(mark):] == new[new.index(mark):]
    print("The rules, from the bars to the sealed look:", "identical to the last run's." if ok else "DIFFERENT. Stop.")
    before = old[: old.index(mark)].splitlines()
    after = (inspect.getsource(build) + inspect.getsource(gather)).splitlines()
    print("\nLines that differ before the rules (- last run, + this one):")
    print("\n".join(x for x in difflib.unified_diff(before, after, lineterm="", n=0) if x[:2] not in ("--", "++", "@@")))
    if not ok:
        sys.exit(1)


def edge_in(extra, rule):
    """The advantage over random entries that `extra` (returns added to the noise) gives a rule, in
    null standard deviations. A random entry gains extra's average, so that comes off."""
    c = np.concatenate([[0.0], np.cumsum(extra - extra.mean())])
    s, d, side = rule[:3]
    return float((side * (c[s + d] - c[s])).sum() / math.sqrt(d.sum()))


def inherited(args):
    """One stream's inherited edges, taken from the path each idea is really tested on. The noise is
    drawn a second time from the seed, so an edge that leaked into the shared path would show."""
    n, k = args
    seed = [PROOF_SEED, n, k]
    rng, _, has, ideas, sizes, shared_r, shared_s = build((seed, n, 0.10))
    again = np.random.default_rng(seed)
    schedule(again, T, NT), schedule(again, S, NS)
    clean_r, clean_s = noise(again, T), noise(again, S)
    pooled = np.zeros(T)                                       # what the last run's shared path held
    for (r, _), size in zip(ideas, sizes):
        if size:
            pooled += bump(T, r, size)
    worst, own_error, old = 0.0, 0.0, []
    for i, ((r, s), size) in enumerate(zip(ideas, sizes)):
        extra_r, extra_s = own_path(shared_r, r, size) - clean_r, own_path(shared_s, s, size) - clean_s
        if has[i]:
            total = edge_in(extra_r, r) / math.sqrt(T / YEAR)   # as a yearly Sharpe
            own_error = max(own_error, min(abs(total - x) for x in SHARPES))
            extra_r, extra_s = extra_r - bump(T, r, size), extra_s - bump(S, s, size)
        else:
            old.append(edge_in(pooled, r))
        for u in [r] + [variant(rng, T, r) for _ in range(V - 1)]:
            worst = max(worst, abs(edge_in(extra_r, u)))
        worst = max(worst, abs(edge_in(extra_s, s)))
    return worst, own_error, old, int(has.sum())


def inherit(pool):
    good = True
    print("| Ideas | Streams | Junk ideas | Planted ideas | Largest edge picked up from another idea (all 20 variants, research and sealed) "
          "| Planted edge, largest error (yearly Sharpe) | The same measure on the last run's shared path: typical / largest | |")
    print("|---|---|---|---|---|---|---|---|")
    for n in PLAN:
        res = list(pool.map(inherited, [(n, k) for k in range(PROOF_STREAMS)]))
        worst, own = max(r[0] for r in res), max(r[1] for r in res)
        old = np.concatenate([r[2] for r in res])
        rms = math.sqrt((old ** 2).mean())
        ok = worst <= PROOF["inherited_max"] and own <= PROOF["own_error_max"] and (n < 1000 or rms >= PROOF["old_rms_min"])
        good &= ok
        print(f"| {n:,} | {PROOF_STREAMS} | {old.size:,} | {sum(r[3] for r in res):,} | {worst:.1e} | {own:.1e} "
              f"| {rms:.2f} / {np.abs(old).max():.2f} | {'pass' if ok else 'FAIL'} |", flush=True)
    print("\nThe repair is", "PROVEN by this measure." if good else "NOT proven. Stop.")


def smoke(k):
    t0 = time.time()
    _, n, _, srs, best, dsr, one, p, ev = gather(build(([SMOKE_SEED, k], 10, 0.5)))
    fine = all(np.isfinite(x).all() for x in (np.array(srs), np.array(best), dsr, one, p)) and len(ev) == n
    return fine, time.time() - t0


def evidence(pool):
    res = list(pool.map(smoke, range(WORKERS)))
    print("Changed code runs, all evidence finite:", all(r[0] for r in res), f"| slowest stream of 10: {max(r[1] for r in res):.0f} s, compiling included")


# ---------------------------------------------------------------- the scored comparison
def run(pool, args):
    """Once only: a finished cell's file is never overwritten, so a second run stops at once."""
    if args[:1] != ["--founder-approved"] or len(args) not in (2, 4):
        sys.exit("Refused. The founder has not approved this run (private-edge-rerun-plan.md).")
    folder, only = Path(args[1]), args[2:]
    folder.mkdir(parents=True, exist_ok=True)
    print("| World | Ideas | Rule | Junk share among passes (research / +sealed) "
          "| Real edges found (research / +sealed) | Runs with any pass (noise) |\n|---|---|---|---|---|---|")
    for w, share in enumerate((0.0, 0.10)):
        for n, runs in PLAN.items():
            name = "planted" if share else "noise"
            if only and only != [name, str(n)]:
                continue
            path = folder / f"{name}-{n}.json"
            if path.exists():
                sys.exit(f"Refused: {path} exists. This comparison is run once.")
            res = list(pool.map(stream, [([RUN_SEED, w, n, k], n, share) for k in range(runs)]))
            path.write_text(json.dumps([{"edges": r[1], **{x: r[0][x].tolist() for x in RULES}} for r in res]))
            edges = sum(r[1] for r in res)
            for rule in RULES:
                j, a, js, as_, an, ans, f, fs = sum(r[0][rule] for r in res)
                fdr = f"{j / a:.1%} ({j}/{a})" if a else "no passes"
                fdrs = f"{js / as_:.1%} ({js}/{as_})" if as_ else "no passes"
                pw = f"{f / edges:.1%} / {fs / edges:.1%}" if edges else "n/a"
                anyp = f"{an / runs:.1%} / {ans / runs:.1%}" if share == 0 else ""
                print(f"| {name} | {n} | {rule} | {fdr} / {fdrs} | {pw} | {anyp} |", flush=True)


if __name__ == "__main__":
    with ProcessPoolExecutor(WORKERS) as ex:
        if sys.argv[1] == "run":
            run(ex, sys.argv[2:])
        else:
            {"same": same, "inherit": inherit, "evidence": evidence}[sys.argv[1]](ex)
