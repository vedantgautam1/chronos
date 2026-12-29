"""Print B21 summary tables after running chronos2.research.bitstamp_input."""

from datetime import UTC, datetime
from decimal import Decimal

from chronos2.oceanus.door import get_bars
from chronos2.oceanus.loaders.bitstamp_minute import KEY

from .bitstamp_input import ROOT
from .cost_feasibility import (
    HORIZONS,
    SPREADS,
    YEARS,
    audit_check,
    costs,
    moves,
    rates,
    read_year,
    shortest,
)

VENUES = {"Nano BTC": "ibkr_coinbase_nano_btc", "MBT": "ibkr_cme_mbt"}


def summarize() -> None:
    hits = {(label, s): {} for label in VENUES for s in SPREADS}
    footprints, zeros = [], []
    for y in (*YEARS, 2026):
        start = datetime(y, 1, 1, tzinfo=UTC)
        end = start.replace(year=y + 1) if y in YEARS else start.replace(month=4)
        result = read_year(ROOT, y) if y in YEARS else get_bars(
            KEY, start, end, purpose="research", root=ROOT
        )
        frame, fp = result.frame, result.footprint
        if fp.partial or len(frame) != (end - start).days * 1440:
            raise ValueError(f"Incomplete Bitstamp clock grid in {y}")
        footprints.append(f"- {fp.max_timestamp_read.isoformat()} · `{fp.snapshot_hashes[0]}`")
        zeros.append(f"{y} {'Q1 ' if y == 2026 else ''}({(frame.volume == 0).sum():,})")
        if y not in YEARS:
            continue
        closes = frame.close.to_numpy()
        price = Decimal(str(frame.close.median()))
        stats = {h: moves(closes, h) for h in HORIZONS}
        if y == 2024:
            audit_check(*stats[60])
        for label, venue in VENUES.items():
            print(f"\n### {y} · {label} · median USD {price:,} · Bitstamp, not Kraken\n")
            print("Funding and basis excluded. Assumed round-trip spread and slippage in bps.\n")
            print("| Min | Median | Mean | Fees only | Assumed | Cost ×1 | Sym % | 3:1 % | Cost ×2 | Sym % | 3:1 % |")
            print("|---:" * 11 + "|")
            for h, (median, mean) in stats.items():
                for s in SPREADS:
                    fee, full, stress = costs(venue, price, s)
                    a, b = rates(mean, full)
                    c, d = rates(mean, stress)
                    hits[label, s][y, h] = c
                    print(f"| {h} | {median:.2f} | {mean:.2f} | {fee:.2f} | {s} | "
                          f"{full:.2f} | {a:.2f} | {b:.2f} | {stress:.2f} | {c:.2f} | {d:.2f} |")
    print('\n> Price data: "Zielak (mczielinski), Bitcoin Historical Data, Kaggle" (CC BY-SA 4.0), and "Bitstamp BTC/USD minute data, github.com/ff137/bitstamp-btcusd-minute-data" (CC BY 4.0), commit 812b245. Cut to 2020-01-01 to 2026-03-31 UTC; summary statistics only. Not affiliated with or endorsed by Bitstamp Ltd.')
    print("\nZero-volume minutes by year — " + ", ".join(zeros) + ".")
    print(f"\n## Oceanus footprint · Bitstamp, not Kraken\n\nAssets {fp.assets}, partial {fp.partial}, "
          f"gaps {fp.gaps}, series {fp.series}. Last minute open UTC and snapshot SHA-256 per read.\n")
    print(*footprints, sep="\n")
    for (label, s), values in hits.items():
        print(f"\n{label}, {s} bps — {shortest(values) or 'no qualifying horizon through 24 h'}.")


if __name__ == "__main__":
    summarize()
