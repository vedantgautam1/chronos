"""Venue schedules use the JSON subset of YAML so decimals stay exact."""

import json
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit

_DIR = Path(__file__).resolve().parents[3] / "config" / "venues"


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate venue key")
    return result


@dataclass(frozen=True)
class Venue:
    name: str
    multiplier: Decimal
    commission: Decimal
    exchange_fee: Decimal
    regulatory_fee: Decimal
    funding: str
    unverified: bool
    approximate: bool

    def fees_per_side(self, contracts: int) -> Decimal:
        _check_count(contracts)
        return contracts * (self.commission + self.exchange_fee + self.regulatory_fee)


def _check_count(contracts):
    if type(contracts) is not int or contracts <= 0:
        raise ValueError("contracts must be a positive integer")


def load_venue(name: str) -> Venue:
    if not re.fullmatch(r"[a-z0-9_]+", name):
        raise ValueError("invalid contract name")
    data = json.loads((_DIR / f"{name}.yaml").read_text(), object_pairs_hook=_unique)
    if not isinstance(data, dict) or data.keys() != {
        "multiplier",
        "commission",
        "exchange_fee",
        "regulatory_fee",
        "funding",
    }:
        raise ValueError("invalid venue fields")
    values = {}
    flags = {"unverified": False, "approximate": False}
    for key, item in data.items():
        required = {"value", "source", "read_on"}
        if (
            not isinstance(item, dict)
            or not required <= item.keys() <= required | flags.keys()
        ):
            raise ValueError(f"invalid {key} metadata")
        source = urlsplit(str(item["source"]))
        if source.scheme != "https" or not source.hostname:
            raise ValueError(f"invalid {key} source")
        date.fromisoformat(str(item["read_on"]))
        for flag in flags:
            if type(item.get(flag, False)) is not bool:
                raise ValueError(f"invalid {flag}")
            flags[flag] |= item.get(flag, False)
        value = item["value"]
        if key == "funding" and value in ("hourly", "none"):
            values[key] = value
        elif key != "funding" and re.fullmatch(r"\d+(\.\d+)?", str(value)):
            values[key] = Decimal(str(value))
        else:
            raise ValueError(f"{key} unknown or invalid for {name}")
    if values["multiplier"] <= 0:
        raise ValueError("multiplier must be positive")
    return Venue(name, **values, **flags)
