"""File loaders: candle files into the store, each recording the file it read (B15).

``kraken_ohlcvt`` reads a Kraken OHLCVT candle file; ``bitstamp_minute`` reads
the public Bitstamp minute set (a stand-in until a Kraken file is supplied).
Both check the file, store it through B12's store and write a record of the
file's SHA-256 beside the stored version; ``read_provenance`` reads it back.
Nothing here downloads anything, and the seal is the door's, not the loader's:
the store keeps every bar the file holds.
"""

from chronos2.oceanus.loaders._common import LoaderError, LoadResult, read_provenance

__all__ = ["LoadResult", "LoaderError", "read_provenance"]
