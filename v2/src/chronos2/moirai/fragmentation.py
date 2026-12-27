"""The search-fragmentation warning (B18, V2-D31).

Before the edge check, look for sibling hypotheses (``mnemosyne.lineage``). If
there are any, the warning names them and reports DSR twice: at the
hypothesis's own N and at the lineage's combined N. It is a **warning, not a
gate**: deciding what counts as a sibling takes judgement, so nothing here
passes or fails a strategy.

A **chain** (A overlaps B, B overlaps G, A doesn't overlap G) is reported in
``chained`` -- siblings of siblings that aren't direct siblings -- and never
counted. Whether sealed looks should treat a chain as one lineage is the
founder's open question (O-14); this module decides nothing about it.

``build_warning`` is the pure arithmetic; ``fragmentation_warning`` gathers its
inputs from the store and calls it. DSR is B06's ``dsr``, unchanged. N = 0 has
no expected maximum, so a count of 0 is deflated at N = 1, as v1 floored it.
"""

from __future__ import annotations

from dataclasses import dataclass

import psycopg

from chronos2.mnemosyne.lineage import count_search_keys, siblings, window_days
from chronos2.mnemosyne.ontology import _hypothesis, search_n
from chronos2.stats.core import dsr

NO_SIBLINGS = "no siblings found"


@dataclass(frozen=True)
class FragmentationWarning:
    hypothesis_id: str
    sibling_ids: list[str]  # sorted
    shared_axes: list[str]  # sorted
    own_n: int
    union_n: int
    dsr_at_own_n: float
    dsr_at_union_n: float
    chained: list[str]  # sorted; reported, not counted


Warning = FragmentationWarning  # the spec's name for it (shadows the builtin here only)


def build_warning(
    hypothesis_id: str,
    sr_hat: float,
    T: int,
    V: float,
    skew: float = 0.0,
    kurt: float = 3.0,
    *,
    sibling_ids,
    shared_axes,
    chained,
    own_n: int,
    union_n: int,
) -> FragmentationWarning | None:
    """The warning, or ``None`` when there are no siblings."""
    if not sibling_ids:
        return None
    return FragmentationWarning(
        hypothesis_id=hypothesis_id,
        sibling_ids=sorted(sibling_ids),
        shared_axes=sorted(shared_axes),
        own_n=own_n,
        union_n=union_n,
        dsr_at_own_n=float(dsr(sr_hat, T, V, max(own_n, 1), skew, kurt)),
        dsr_at_union_n=float(dsr(sr_hat, T, V, max(union_n, 1), skew, kurt)),
        chained=sorted(chained),
    )


def fragmentation_warning(
    conn: psycopg.Connection,
    hypothesis_id: str,
    sr_hat: float,
    T: int,
    V: float,
    skew: float = 0.0,
    kurt: float = 3.0,
) -> FragmentationWarning | None:
    """The warning for a registered hypothesis, or ``None`` if it has no
    siblings. The window is the protected one, read once for the whole call."""
    days = window_days()
    direct = siblings(conn, hypothesis_id, days=days)
    if not direct:
        return None
    lineage = {hypothesis_id, *direct}
    second = {s for d in direct for s in siblings(conn, d, days=days)}
    return build_warning(
        hypothesis_id,
        sr_hat,
        T,
        V,
        skew,
        kurt,
        sibling_ids=direct,
        shared_axes=list(_hypothesis(conn, hypothesis_id).grid),
        chained=second - lineage,
        own_n=search_n(conn, hypothesis_id),
        union_n=count_search_keys(conn, lineage),
    )


def report_line(warning: FragmentationWarning | None) -> str:
    """One line for the edge-check report."""
    if warning is None:
        return NO_SIBLINGS
    line = (
        f"possible search fragmentation: siblings {', '.join(warning.sibling_ids)};"
        f" shared axes {', '.join(warning.shared_axes)};"
        f" union N {warning.union_n} (own N {warning.own_n});"
        f" DSR {warning.dsr_at_union_n:.4f} at union N, {warning.dsr_at_own_n:.4f} at own N"
    )
    if warning.chained:
        line += f"; chain (reported, not counted): {', '.join(warning.chained)}"
    return line
