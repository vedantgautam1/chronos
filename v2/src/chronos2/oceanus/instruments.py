"""Which seal asset each instrument's data belongs to (B14).

The protected file seals by asset (``BTC``, ``ETH``: V2-D38), while the store
names a series by its ``instrument_id``. This table joins the two, so the door
knows which seal date guards a read: Kraken's ``XBTUSD`` and a nano Bitcoin
future both read BTC's price history and both stop at BTC's seal.

An instrument that is not in the table is refused, never guessed at: a read
the door can't tie to a seal date doesn't happen (fail closed). Later builds
add rows (B15 adds the Bitstamp series).

The rows are the spot pairs and futures of master doc §3. The Kraken
``XBTUSD`` id is the spec's own example. **The futures codes are not checked
against IBKR's contract list yet** [Likely -- the builder's knowledge, not a
source read in this build]: ``MBT`` and ``BFF`` are as the master doc writes
them; the Coinbase Derivatives nano codes (``BIT``/``BIP`` for Bitcoin,
``ET``/``ETP`` for Ether, monthly and perpetual-style) are not named in the
repository. A wrong code can only make a read fail closed: no row maps an
instrument to an asset other than the one it trades. Instrument ids are root
symbols: a contract-month id such as ``MBTZ6`` is not in the table and is
refused until a build adds the convention for it.
"""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType

SEAL_ASSETS: Mapping[str, str] = MappingProxyType(
    {
        # Kraken spot (the signal history, V2-D26)
        "XBTUSD": "BTC",
        "ETHUSD": "ETH",
        # Bitstamp spot minute set (B15): a stand-in until a Kraken file is loaded
        "BTCUSD": "BTC",
        # Coinbase Derivatives nano futures through IBKR (V2-D27, primary)
        "BIT": "BTC",  # nano Bitcoin, monthly (0.01 BTC)
        "BIP": "BTC",  # nano Bitcoin, perpetual-style
        "ET": "ETH",  # nano Ether, monthly (0.1 ETH)
        "ETP": "ETH",  # nano Ether, perpetual-style
        # CME through IBKR (V2-D27, secondary)
        "MBT": "BTC",  # Micro Bitcoin (0.1 BTC)
        "BFF": "BTC",  # Bitcoin Friday (1/50 BTC, weekly)
    }
)


class UnknownInstrumentError(LookupError):
    """The instrument is not in the mapping, so no seal date guards it."""


def seal_asset(instrument_id: str) -> str:
    """The seal asset of ``instrument_id``; raises ``UnknownInstrumentError``
    for anything not in the table (exact match: no case folding, no aliases)."""
    try:
        return SEAL_ASSETS[instrument_id]
    except (KeyError, TypeError):
        raise UnknownInstrumentError(
            f"{instrument_id!r} is not in the instrument mapping "
            "(chronos2.oceanus.instruments), so no seal date guards it; it is refused."
        ) from None
