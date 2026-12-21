"""The shape of a touchstone definition, and the rules a definition must obey (B20).

A touchstone is a test strategy whose right answer is known because we built
the world it trades in. Its definition is a YAML file under
``fixtures/touchstones/``; this module checks a loaded definition (a plain
``dict``) and rejects anything malformed. It reads no file and imports no YAML
library, so it can be used from ``src``.

The one rule that matters most: **no verdict without a reason.** A
``v2_expectation`` with an empty or missing ``rationale`` is rejected, so an
expectation cannot be written down without saying why.

Meaning of the expectation lists:

* ``must_pass`` -- every check named must pass.
* ``must_fail_at`` -- the checks named are where the candidate is expected to
  be stopped; at least one of them must stop it.

Timestamps are ISO-8601 strings with an explicit UTC offset; ranges are
half-open ``[start, end)``. Nothing here runs a strategy.
"""

from __future__ import annotations

from datetime import datetime, timedelta

TOUCHSTONE_IDS = ("T-a1", "T-a2", "T-b", "T-c", "T-d", "T-e")

GENERATORS = ("generate_frame", "generate_regime_frame")
VERDICTS = ("PASS", "FAIL", "CAUGHT_BEFORE_EDGE_CHECK", "REPORT_ONLY", "NUMBERS_REPRODUCED")

_TOP_REQUIRED = (
    "id",
    "world",
    "strategy",
    "run_window",
    "v1_outcome",
    "v2_expectation",
    "pinned_on",
    "source",
)
_TOP_OPTIONAL = ("search", "returns_file")
_EXPECTATION_OPTIONAL = ("must_pass", "must_fail_at", "expected_warnings", "expected_numbers")


class TouchstoneSchemaError(ValueError):
    """A touchstone definition that breaks the schema."""


def _fail(message: str) -> None:
    raise TouchstoneSchemaError(message)


def _check_keys(where: str, doc: dict, required: tuple, optional: tuple = ()) -> None:
    if not isinstance(doc, dict):
        _fail(f"{where}: expected a mapping, got {type(doc).__name__}")
    for key in required:
        if key not in doc:
            _fail(f"{where}: missing required field {key!r}")
    for key in doc:
        if key not in required and key not in optional:
            _fail(f"{where}: unknown field {key!r}")


def _text(where: str, value) -> str:
    if not isinstance(value, str) or not value.strip():
        _fail(f"{where}: must be a non-empty string")
    return value


def _names(where: str, value) -> list:
    if not isinstance(value, list) or not value:
        _fail(f"{where}: must be a non-empty list")
    for item in value:
        _text(f"{where}[]", item)
    return value


def _utc(where: str, value) -> datetime:
    """A timestamp string with an explicit UTC offset -- never a bare date."""
    if not isinstance(value, str):
        _fail(f"{where}: must be an ISO-8601 string with a UTC offset, got {value!r}")
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        _fail(f"{where}: not an ISO-8601 timestamp: {value!r}")
    if "T" not in value or parsed.tzinfo is None or parsed.utcoffset() != timedelta(0):
        _fail(f"{where}: needs a full timestamp with a UTC offset, got {value!r}")
    return parsed


def _window(where: str, window) -> tuple[datetime, datetime]:
    _check_keys(where, window, ("start", "end"))
    start, end = _utc(f"{where}.start", window["start"]), _utc(f"{where}.end", window["end"])
    if not start < end:
        _fail(f"{where}: half-open [start, end) needs start < end")
    return start, end


def _check_world(world: dict) -> tuple[datetime, datetime]:
    _check_keys("world", world, ("generator", "arguments", "seed", "frame_window"))
    if world["generator"] not in GENERATORS:
        _fail(f"world.generator: must be one of {GENERATORS}, got {world['generator']!r}")
    arguments = world["arguments"]
    if not isinstance(arguments, dict) or not arguments:
        _fail("world.arguments: must list every argument")
    if arguments.get("seed") != world["seed"] or not isinstance(world["seed"], int):
        _fail("world.seed: must be an integer equal to world.arguments.seed")
    frame_start, frame_end = _window("world.frame_window", world["frame_window"])
    n_bars = arguments.get("n_bars")
    if (
        not isinstance(n_bars, int)
        or _utc("world.arguments.start", arguments.get("start")) != frame_start
        or frame_start + timedelta(hours=n_bars) != frame_end
    ):
        _fail("world.frame_window: must be arguments.start plus arguments.n_bars hourly bars")
    return frame_start, frame_end


def _check_strategy(strategy: dict) -> None:
    _check_keys("strategy", strategy, ("class", "parameters"), ("deliberate_same_bar_fill_leak",))
    _text("strategy.class", strategy["class"])
    if not isinstance(strategy["parameters"], dict):
        _fail("strategy.parameters: must be a mapping")


def _check_search(search: dict, strategy: dict) -> None:
    _check_keys("search", search, ("grid", "cells", "honest_n", "pinned_winner"))
    grid = search["grid"]
    _check_keys("search.grid", grid, ("fast", "slow"))
    cells = [(c.get("fast"), c.get("slow")) for c in search["cells"]]
    if sorted(cells) != sorted((f, s) for f in grid["fast"] for s in grid["slow"]):
        _fail("search.cells: must be exactly the grid's fast x slow cells")
    if search["honest_n"] != len(cells):
        _fail("search.honest_n: must equal the number of grid cells")
    winner = search["pinned_winner"]
    _check_keys("search.pinned_winner", winner, ("fast", "slow"))
    if (winner["fast"], winner["slow"]) not in cells:
        _fail("search.pinned_winner: must be one of the grid cells")
    params = strategy["parameters"]
    if (params.get("fast"), params.get("slow")) != (winner["fast"], winner["slow"]):
        _fail("search.pinned_winner: must be the strategy's own parameters")


def _check_expectation(expectation: dict, touchstone_id: str) -> None:
    _check_keys("v2_expectation", expectation, ("verdict", "rationale"), _EXPECTATION_OPTIONAL)
    verdict = expectation["verdict"]
    if verdict not in VERDICTS:
        _fail(f"v2_expectation.verdict: must be one of {VERDICTS}, got {verdict!r}")
    _text("v2_expectation.rationale", expectation["rationale"])
    if verdict == "PASS":
        _names("v2_expectation.must_pass", expectation.get("must_pass"))
    if verdict in ("FAIL", "CAUGHT_BEFORE_EDGE_CHECK"):
        _names("v2_expectation.must_fail_at", expectation.get("must_fail_at"))
    if verdict == "NUMBERS_REPRODUCED":
        if touchstone_id != "T-e":
            _fail("v2_expectation.verdict: NUMBERS_REPRODUCED belongs to T-e only")
        if not isinstance(expectation.get("expected_numbers"), dict):
            _fail("v2_expectation.expected_numbers: T-e must list its numbers")
    if expectation.get("expected_warnings") is not None:
        _names("v2_expectation.expected_warnings", expectation["expected_warnings"])


def validate_touchstone(doc: dict) -> dict:
    """Check one loaded touchstone definition; return it unchanged or raise."""
    _check_keys("touchstone", doc, _TOP_REQUIRED, _TOP_OPTIONAL)
    touchstone_id = doc["id"]
    if touchstone_id not in TOUCHSTONE_IDS:
        _fail(f"id: must be one of {TOUCHSTONE_IDS}, got {touchstone_id!r}")
    for field in ("v1_outcome", "pinned_on", "source"):
        _text(field, doc[field])

    if touchstone_id == "T-e":
        for field in ("world", "strategy", "run_window", "search"):
            if doc.get(field) is not None:
                _fail(f"{field}: T-e has no world, strategy or window; must be empty")
        returns_file = doc.get("returns_file")
        _check_keys("returns_file", returns_file, ("name", "sha256"))
        _text("returns_file.name", returns_file["name"])
        digest = returns_file["sha256"]
        if not (isinstance(digest, str) and len(digest) == 64 and set(digest) <= set("0123456789abcdef")):
            _fail("returns_file.sha256: must be 64 lowercase hex characters")
    else:
        if doc.get("returns_file") is not None:
            _fail("returns_file: only T-e has a committed returns file")
        frame_start, frame_end = _check_world(doc["world"])
        _check_strategy(doc["strategy"])
        run_start, run_end = _window("run_window", doc["run_window"])
        if not (frame_start <= run_start and run_end <= frame_end):
            _fail("run_window: must lie inside world.frame_window")
        if doc.get("search") is not None:
            if touchstone_id != "T-b":
                _fail("search: only T-b searches a grid")
            _check_search(doc["search"], doc["strategy"])
        elif touchstone_id == "T-b":
            _fail("search: T-b must record its grid and pinned winner")

    _check_expectation(doc["v2_expectation"], touchstone_id)
    return doc
