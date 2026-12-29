"""B14: the instrument -> seal-asset mapping.

Each listed mapping must exist and an unknown instrument must be refused. The
tests don't assert that the list is complete: B15 adds a series, and this file
is frozen once merged (B14 spec, Deliver 2).
"""

from __future__ import annotations

import pytest

from chronos2.core.protected import load_validation
from chronos2.oceanus.instruments import SEAL_ASSETS, UnknownInstrumentError, seal_asset

# The spot pairs and futures of master doc §3: Kraken spot BTC/USD and ETH/USD
# (the signal history); Coinbase Derivatives nano BTC and nano ETH, monthly and
# perpetual-style; CME Micro Bitcoin and Bitcoin Friday.
LISTED = {
    "XBTUSD": "BTC",  # Kraken BTC/USD (the spec's own example)
    "ETHUSD": "ETH",  # Kraken ETH/USD
    "BIT": "BTC",  # Coinbase nano Bitcoin, monthly
    "BIP": "BTC",  # Coinbase nano Bitcoin, perpetual-style
    "ET": "ETH",  # Coinbase nano Ether, monthly
    "ETP": "ETH",  # Coinbase nano Ether, perpetual-style
    "MBT": "BTC",  # CME Micro Bitcoin
    "BFF": "BTC",  # CME Bitcoin Friday
}


@pytest.mark.parametrize(("instrument_id", "asset"), sorted(LISTED.items()))
def test_each_listed_instrument_maps_to_its_seal_asset(instrument_id, asset):
    assert seal_asset(instrument_id) == asset
    assert SEAL_ASSETS[instrument_id] == asset


@pytest.mark.parametrize("instrument_id", ["DOGEUSD", "SOLUSD", "xbtusd", "XBT/USD", ""])
def test_an_unknown_instrument_is_refused(instrument_id):
    with pytest.raises(UnknownInstrumentError, match="not in the instrument mapping"):
        seal_asset(instrument_id)


def test_unknown_instrument_error_is_a_lookup_error():
    assert issubclass(UnknownInstrumentError, LookupError)


def test_the_mapping_cannot_be_changed_at_run_time():
    with pytest.raises(TypeError):
        SEAL_ASSETS["DOGEUSD"] = "BTC"  # type: ignore[index]
    with pytest.raises(UnknownInstrumentError):
        seal_asset("DOGEUSD")


def test_every_listed_asset_has_a_seal_date_in_the_protected_file():
    """The join between this table and B11's reader: an asset named here that
    the protected file doesn't seal could never be read (fail closed), so a
    listed one with no seal would be a dead entry."""
    seal = load_validation().seal
    assert {LISTED[i] for i in LISTED} <= set(seal)
