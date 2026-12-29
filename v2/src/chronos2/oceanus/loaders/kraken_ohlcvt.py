"""Load one Kraken OHLCVT candle file (B15).

Layout: no header row; seven comma-separated fields per row, ``timestamp``
(whole seconds, the bar's open time, UTC), ``open, high, low, close, volume,
trades`` [Likely -- from Kraken's support page, not yet checked against a real
file]. The ``trades`` count is checked to be a whole number and then dropped:
the bar schema (B12) has no such column. Every row is a completed bar.
Kraken leaves out intervals in which nothing traded, so gaps are normal and are
stored as they are; the door reports them in its footprint.
"""

from __future__ import annotations

from pathlib import Path

from chronos2.oceanus.loaders._common import LoadResult, load_candles
from chronos2.oceanus.schema import SeriesKey, Timeframe

# True only once the layout has been checked against a real Kraken file, with
# tests/oceanus/loaders/evidence/kraken_ohlcvt.json to show it.
VERIFIED_AGAINST_REAL_FILE = False

NAMES = ["timestamp", "open", "high", "low", "close", "volume", "trades"]


def load_kraken_ohlcvt(path: Path, *, instrument_id: str, timeframe: Timeframe, root: Path) -> LoadResult:
    """Validate the file and store its bars as the ``kraken`` series ``instrument_id``.

    Raises ``LoaderError`` (with the row number) for a malformed, duplicated or
    out-of-order row, or one that fails B13's checks; nothing is stored then.
    """
    key = SeriesKey(instrument_id=instrument_id, source="kraken", asset_class="crypto", timeframe=timeframe)
    return load_candles(path, key=key, loader="kraken_ohlcvt", names=NAMES, header=False, root=root)
