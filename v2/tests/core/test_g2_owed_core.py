"""B22B: the `core` survivors G2's sabotage run marked "test owed".

Each test names the row it closes in ``docs/v2/build/gates/G2-sabotage.md``
(file, line at the audited commit c04f7d6, change). Where the line has moved
since, the current line is given too. Every test fails with that row's change
applied and passes on the real code (the row-by-row proof is in
``docs/v2/build/sabotage/G2-owed-closed.md``).
"""

from __future__ import annotations

import enum
from datetime import UTC, datetime, timedelta

import pytest

from chronos2.core.canonical import canonical_json
from chronos2.core.protected import (
    VALIDATION_FILE,
    ProtectedValuesError,
    load_validation,
)
from chronos2.core.timeutil import HalfOpen

T0 = datetime(2026, 1, 1, tzinfo=UTC)


# ---------------------------------------------------------------- canonical.py


class _Colour(enum.Enum):
    RED = "red"


def test_an_enum_is_written_as_its_value():
    """Closes `canonical.py:49`, return None: `return _canonical(obj.value)` -> `return None`."""
    assert canonical_json({"colour": _Colour.RED}) == '{"colour":"red"}'


def test_a_set_is_refused_with_its_own_reason():
    """Closes `canonical.py:59`, remove raise: `raise TypeError("sets have no canonical order")`."""
    with pytest.raises(TypeError, match="sets have no canonical order"):
        canonical_json({"s": {1, 2}})


# ---------------------------------------------------------------- protected.py


def _write(tmp_path, text):
    path = tmp_path / "validation.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def _real():
    return VALIDATION_FILE.read_text(encoding="utf-8")


def test_a_copy_of_the_real_file_loads(tmp_path):
    """The baseline every refusal below departs from: the real text, copied, loads."""
    assert load_validation(_write(tmp_path, _real())).seal == load_validation().seal


def test_an_unquoted_word_is_not_a_value_the_file_may_hold(tmp_path):
    """Closes `protected.py:66`, remove raise:
    `raise ProtectedValuesError(f"{where}: {raw!r} is not a value this file may hold")`."""
    text = _real().replace("stress_friction_multiplier: 2.0", "stress_friction_multiplier: two")
    with pytest.raises(ProtectedValuesError, match="'two' is not a value this file may hold"):
        load_validation(_write(tmp_path, text))


def test_a_line_the_reader_does_not_accept_is_refused(tmp_path):
    """Closes `protected.py:78`, remove raise:
    `raise ProtectedValuesError(f"{where}: not a line this reader accepts: {line!r}")`."""
    text = _real() + "- a list item\n"
    with pytest.raises(ProtectedValuesError, match="not a line this reader accepts: '- a list item'"):
        load_validation(_write(tmp_path, text))


def test_an_indented_line_under_a_scalar_is_refused(tmp_path):
    """Closes `protected.py:82`, And:
    `block is not None and indent in (None, depth) and raw is not None` -> `... or ... or ...`,
    and `protected.py:85`, remove raise:
    `raise ProtectedValuesError(f"{where}: unexpected indentation or nesting")`."""
    text = _real().replace(
        "stress_friction_multiplier: 2.0", "stress_friction_multiplier: 2.0\n  extra: 1"
    )
    with pytest.raises(ProtectedValuesError, match="unexpected indentation or nesting"):
        load_validation(_write(tmp_path, text))


def test_a_key_given_twice_is_refused(tmp_path):
    """Closes `protected.py:87`, remove raise:
    `raise ProtectedValuesError(f"{where}: {key!r} is given twice")`."""
    text = _real() + "fragmentation_window_days: 90\n"
    with pytest.raises(ProtectedValuesError, match="'fragmentation_window_days' is given twice"):
        load_validation(_write(tmp_path, text))


def test_an_empty_seal_is_refused(tmp_path):
    """Closes `protected.py:113` (now line 123), remove raise:
    `raise ProtectedValuesError(f"{path}: 'seal' is empty")`."""
    real = _real()
    start = real.index("seal:\n")
    end = real.index("\n\n", start)
    text = real[:start] + "seal: {}" + real[end:]
    with pytest.raises(ProtectedValuesError, match="'seal' is empty"):
        load_validation(_write(tmp_path, text))


# ----------------------------------------------------------------- timeutil.py


def test_an_empty_range_is_refused():
    """Closes `timeutil.py:47`, comparison 1: `start >= end` -> `start > end`."""
    with pytest.raises(ValueError, match="start must be < end"):
        HalfOpen(T0, T0)


def test_a_time_exactly_at_the_start_is_inside():
    """Closes `timeutil.py:55`, comparison 1: `self.start <= ts < self.end` -> `self.start < ts < self.end`."""
    window = HalfOpen(T0, T0 + timedelta(hours=1))
    assert window.contains(T0) is True
    assert window.contains(T0 + timedelta(hours=1)) is False
