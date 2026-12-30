"""The protected validation values, read at run time (B11), and the protected
risk limits (B50: ``load_risk``, ``v2/config/protected/risk.yaml``).

``v2/config/protected/validation.yaml`` is founder-owned and holds only values
the master doc has locked (B02). The seal dates live there, not in the
database: one protected file, hashed into every audit. ``load_validation``
reads it into a frozen ``Validation`` whose ``sha256`` is the file's own
SHA-256, so an audit can name exactly the file it judged against.

The reader is strict and deliberately small. It reads the subset of YAML the
file uses -- comments, ``key: value`` at the top level, one level of indented
mapping, double-quoted strings, integers, decimals and ``{}`` -- and refuses
everything else, including a key given twice (which a YAML library would let
the second one win). PyYAML is a dev-only dependency, so it isn't used here;
the tests cross-check this reader against it on the real file.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from types import MappingProxyType

VALIDATION_FILE = Path(__file__).resolve().parents[3] / "config" / "protected" / "validation.yaml"

# key -> the type its value must have (decision ids are in the file itself)
SCHEMA = {
    "seal": dict,
    "stress_friction_multiplier": float,
    "adverse_funding_percentile": int,
    "adverse_funding_hourly_rate": dict,
    "fragmentation_window_days": int,
    "sealed_confirm_min_trades": int,
}
_LINE = re.compile(r'(?P<indent> *)(?P<key>\w+):(?: +(?P<value>"[^"\\]*"|[^\s"#]+))?(?: +#.*)?')
_INSTANT = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")


class ProtectedValuesError(ValueError):
    """The protected file is not the shape the master doc locked."""


@dataclass(frozen=True)
class Validation:
    seal: Mapping[str, datetime]  # asset -> the instant its sealed block starts
    stress_friction_multiplier: float
    adverse_funding_percentile: int
    adverse_funding_hourly_rate: Mapping[str, object]
    fragmentation_window_days: int
    sealed_confirm_min_trades: int
    sha256: str  # of the file's bytes


def _scalar(raw: str, where: str, allow_null: bool = False):
    if allow_null and raw == "null":  # B50: only the risk file may hold an unset value
        return None
    if raw.startswith('"'):
        return raw[1:-1]
    if raw == "{}":
        return {}
    if re.fullmatch(r"-?\d+", raw):
        return int(raw)
    if re.fullmatch(r"-?\d+\.\d+", raw):
        return float(raw)
    raise ProtectedValuesError(f"{where}: {raw!r} is not a value this file may hold")


def _parse(text: str, path: Path, allow_null: bool = False) -> dict:
    top: dict = {}
    block: dict | None = None  # the mapping that indented lines go into
    indent = None
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        where, found = f"{path}:{number}", _LINE.fullmatch(line)
        if found is None:
            raise ProtectedValuesError(f"{where}: not a line this reader accepts: {line!r}")
        depth, key, raw = len(found["indent"]), found["key"], found["value"]
        if depth == 0:
            target, block = top, None
        elif block is not None and indent in (None, depth) and raw is not None:
            target, indent = block, depth
        else:
            raise ProtectedValuesError(f"{where}: unexpected indentation or nesting")
        if key in target:
            raise ProtectedValuesError(f"{where}: {key!r} is given twice")
        if raw is None:
            target[key] = block = {}
            indent = None
        else:
            target[key] = _scalar(raw, where, allow_null)
    return top


def _require_file(path: Path) -> None:
    if not path.exists():
        # B22A: no environment variable or second copy to fall back on, since
        # either would let a run point at a weaker file.
        raise ProtectedValuesError(
            f"{path}: the protected values file does not exist. Protected values are "
            f"read only from a repository checkout (v2/config/protected/{path.name}); "
            "run from a checkout of the repository, with the package installed from its "
            "v2/ folder (`uv run` there), not from a copy installed elsewhere."
        )


def load_validation(path: Path | str = VALIDATION_FILE) -> Validation:
    """The protected validation values; raises ``ProtectedValuesError`` on a
    missing file (B22A: e.g. a copy installed outside the repository), an
    unknown key, a missing key, a value of the wrong type or a seal date that
    isn't a full UTC instant."""
    path = Path(path)
    _require_file(path)
    data = path.read_bytes()
    raw = _parse(data.decode("utf-8"), path)
    for key in sorted(set(raw) ^ set(SCHEMA)):
        state = "unknown" if key in raw else "missing"
        raise ProtectedValuesError(f"{path}: {state} key {key!r}; a change here is the founder's")
    for key, kind in SCHEMA.items():
        if type(raw[key]) is not kind:
            raise ProtectedValuesError(f"{path}: {key!r} must be {kind.__name__}")
    for asset, instant in raw["seal"].items():
        if not (isinstance(instant, str) and _INSTANT.fullmatch(instant)):
            raise ProtectedValuesError(f"{path}: seal[{asset!r}] must be a full UTC instant")
    if not raw["seal"]:
        raise ProtectedValuesError(f"{path}: 'seal' is empty")
    seal = {asset: datetime.fromisoformat(instant) for asset, instant in raw["seal"].items()}
    frozen = {
        "seal": MappingProxyType(seal),
        "adverse_funding_hourly_rate": MappingProxyType(raw["adverse_funding_hourly_rate"]),
    }
    return Validation(**{**raw, **frozen}, sha256=hashlib.sha256(data).hexdigest())


# ---------------------------------------------------------------- risk (B50)

RISK_FILE = VALIDATION_FILE.with_name("risk.yaml")

# key -> (the type its value must have once set, the check it must pass)
RISK_SCHEMA = {
    "accepted_ruin_probability": (float, lambda v: 0 < v < 1, "in (0, 1)"),
    "cushion": (float, lambda v: 0 < v < 1, "in (0, 1)"),
    "horizon_trades": (int, lambda v: v >= 1, "a whole number, at least 1"),
    "annual_vol_target": (float, lambda v: v > 0, "above 0"),
}


class RiskLimitNotSet(RuntimeError):
    """A risk limit is still null: only the founder sets them, and real sizing
    refuses until the founder has (CLAUDE.md hard rule 7)."""


@dataclass(frozen=True)
class RiskLimits:
    accepted_ruin_probability: float | None
    cushion: float | None
    horizon_trades: int | None
    annual_vol_target: float | None
    sha256: str  # of the file's bytes

    def require(self) -> RiskLimits:
        """These limits, or ``RiskLimitNotSet`` naming every one still null."""
        unset = [key for key in RISK_SCHEMA if getattr(self, key) is None]
        if unset:
            raise RiskLimitNotSet(
                f"risk limit(s) not set: {', '.join(unset)}. Only the founder sets them "
                "(v2/config/protected/risk.yaml); sizing refuses until then."
            )
        return self


def load_risk(path: Path | str = RISK_FILE) -> RiskLimits:
    """The protected risk limits. Each is null (unset) or a value of its type
    that passes its check; anything else raises ``ProtectedValuesError``."""
    path = Path(path)
    _require_file(path)
    data = path.read_bytes()
    raw = _parse(data.decode("utf-8"), path, allow_null=True)
    for key in sorted(set(raw) ^ set(RISK_SCHEMA)):
        state = "unknown" if key in raw else "missing"
        raise ProtectedValuesError(f"{path}: {state} key {key!r}; a change here is the founder's")
    for key, (kind, ok, rule) in RISK_SCHEMA.items():
        value = raw[key]
        if value is not None and not (type(value) is kind and ok(value)):
            raise ProtectedValuesError(f"{path}: {key!r} must be null or {kind.__name__} {rule}")
    return RiskLimits(**raw, sha256=hashlib.sha256(data).hexdigest())
