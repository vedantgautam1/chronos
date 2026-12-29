"""Load the public Bitstamp BTC/USD minute set (B15; CC BY-SA 4.0 and CC BY 4.0 for the data; a stand-in only).

The set is ``ff137/bitstamp-btcusd-minute-data``. Layout this loader takes: a
header row ``timestamp,open,high,low,close,volume``, then one row per minute,
``timestamp`` in whole seconds (UTC, the bar's open) [Guessing -- the layout
is not checked against the real set; the pre-build audit read it as feather].
A file in another layout is refused, not guessed at. It is stored as the
``bitstamp`` series ``BTCUSD`` and read through the door like any other.
"""

from __future__ import annotations

from pathlib import Path

from chronos2.oceanus.loaders._common import LoadResult, load_candles
from chronos2.oceanus.schema import SeriesKey, Timeframe

# True only once the layout has been checked against the real set, with
# tests/oceanus/loaders/evidence/bitstamp_minute.json to show it.
VERIFIED_AGAINST_REAL_FILE = False

NAMES = ["timestamp", "open", "high", "low", "close", "volume"]
KEY = SeriesKey(instrument_id="BTCUSD", source="bitstamp", asset_class="crypto", timeframe=Timeframe.M1)


def load_bitstamp_minute(path: Path, *, root: Path) -> LoadResult:
    """Validate the file and store its bars as the ``bitstamp`` series ``BTCUSD`` (1m)."""
    return load_candles(path, key=KEY, loader="bitstamp_minute", names=NAMES, header=True, root=root)
