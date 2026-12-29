"""Oceanus, the data layer: what a price bar is, and where bars are kept.

``schema`` defines a bar, a table of bars and the identity of a series;
``store`` keeps each series in its own folder of Parquet versions and gives
every table of bars a fingerprint that is the same on every machine. Ported
from v1's ``chronos.oceanus`` (``model.py``, ``store.py``) in build B12.
Oceanus imports nothing from Mnemosyne and fetches nothing from an exchange.
"""
