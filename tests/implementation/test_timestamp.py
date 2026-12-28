"""AF-003 lexical, calendar, runtime and failure controls."""

import subprocess
import sys
from collections import Counter
from dataclasses import FrozenInstanceError, replace
from itertools import product
from typing import Any
from unittest.mock import Mock

import pytest

from git_crypto_migrate.primitives.timestamp import validate_timestamp
from git_crypto_migrate.types import dimensions
from git_crypto_migrate.types import timestamp as model
from git_crypto_migrate.types.timestamp import Timestamp
from git_crypto_migrate.types.timestamp import TimestampFailure as F
from git_crypto_migrate.types.u64 import U64
from git_crypto_migrate.types.utf8 import ScalarCount

from ..qualification.dimensional_roles import ROLES
from ..qualification.encoding_oracles import timestamp_errors
from ..qualification.encoding_vectors import MIDNIGHT, TIME_ERRORS, TIMES
from ..qualification.test_timestamp_evidence import substitutions
from .mypy_control import ROOT


def good(text: str):
    result = validate_timestamp(text=text)
    assert type(result) is Timestamp and result.text is text
    assert result == Timestamp(text=text)


def reject(control: str, text: str, reason: F):
    good(control)
    assert validate_timestamp(text=text) is reason
    with pytest.raises(ValueError) as error:
        Timestamp(text=text)
    assert error.value.args == (reason,)


def test_vectors():
    for text in TIMES:
        good(text)
    reject(MIDNIGHT, MIDNIGHT + "extra", F.SYNTAX)
    for _, control, bad in TIME_ERRORS:
        (reason,) = timestamp_errors(bad)
        reject(control, bad, F[reason.upper()])
    for tail in ("\x00", "\r\n", " ", "\n", "Z" * 10000):
        reject(MIDNIGHT, MIDNIGHT + tail, F.SYNTAX)
    for i in range(20):
        reject(MIDNIGHT, MIDNIGHT[:i] + MIDNIGHT[i + 1 :], F.SYNTAX)


def test_calendar():
    for year, valid in (
        (1, False),
        (4, True),
        (100, False),
        (400, True),
        (1600, True),
        (1900, False),
        (2000, True),
        (2023, False),
        (2024, True),
        (2100, False),
        (9996, True),
        (9999, False),
    ):
        for clock in ("00:00:00", "12:34:56", "23:59:59"):
            end = f"{year:04}-02-29T{clock}Z"
            if valid:
                good(end)
            else:
                reject(end.replace("-29T", "-28T"), end, F.DAY)
    reject(MIDNIGHT, "2000-04-31T00:00:00Z", F.DAY)
    reject(MIDNIGHT, "2000-01-00T00:00:00Z", F.DAY)
    reject(MIDNIGHT, "0000-00-00T24:60:60Z", F.YEAR)


def test_clock():
    seen: Counter[tuple[int, int]] = Counter()
    for i, bound, reason in ((11, 24, F.HOUR), (14, 60, F.MINUTE), (17, 60, F.SECOND)):
        for n in range(bound, 100):
            reject(MIDNIGHT, MIDNIGHT[:i] + str(n) + MIDNIGHT[i + 2 :], reason)
            seen[i, n] += 1
    assert seen == Counter(
        (i, n) for i, n in product((11, 14, 17), range(100)) if n > (23 if i == 11 else 59)
    )


def test_lexical():
    seen: Counter[tuple[int, int]] = Counter()
    for i, code, text in substitutions(MIDNIGHT):
        assert (
            text[:i] == MIDNIGHT[:i] and text[i + 1 :] == MIDNIGHT[i + 1 :] and ord(text[i]) == code
        )
        errors = timestamp_errors(text)
        if errors:
            (reason,) = errors
            reject(MIDNIGHT, text, F[reason.upper()])
        else:
            good(text)
        seen[i, code] += 1
    assert seen == Counter(product(range(20), range(128)))
    for i, char in product(range(20), "٢９०−：ＴＺ\ud800\udfff\u00a0\u200b"):
        reject(MIDNIGHT, MIDNIGHT[:i] + char + MIDNIGHT[i + 1 :], F.SYNTAX)


class Derived(str):
    def __len__(self) -> int:
        raise AssertionError("subclass access")


class Coercible:
    def __str__(self) -> str:
        raise AssertionError("coercion")


def test_runtime():
    zero = U64(value=0)
    stamp = Timestamp(text=MIDNIGHT)
    assert not hasattr(stamp, "__dict__") and stamp != MIDNIGHT
    with pytest.raises(FrozenInstanceError):
        setattr(stamp, "text", "")
    with pytest.raises(ValueError):
        replace(stamp, text="")
    values: list[Any] = [
        None,
        0,
        False,
        b"",
        bytearray(),
        memoryview(b""),
        zero,
        ScalarCount(magnitude=zero),
        stamp,
        F.DAY,
        *(getattr(dimensions, r)(magnitude=zero) for r in ROLES),
        Derived(MIDNIGHT),
        Coercible(),
    ]
    assert len(values) == 19
    op: Any
    for op in (Timestamp, validate_timestamp):
        good(MIDNIGHT)
        with pytest.raises(TypeError):
            op(MIDNIGHT)
        for bad in values:
            good(MIDNIGHT)
            with pytest.raises(TypeError, match="exact str"):
                op(text=bad)


def test_faults(monkeypatch: pytest.MonkeyPatch):
    for exc in (MemoryError(), ValueError("internal"), RuntimeError()):
        good(MIDNIGHT)
        with monkeypatch.context() as patch:
            matcher = Mock()
            matcher.fullmatch.side_effect = exc
            patch.setattr(model, "_FORM", matcher)
            reject_length = validate_timestamp(text="0" * 1000000)
            assert reject_length is F.SYNTAX
            matcher.fullmatch.assert_not_called()
            with pytest.raises(type(exc)) as caught:
                validate_timestamp(text=MIDNIGHT)
            assert caught.value is exc


def test_optimized():
    program = """
import sys
sys.path.insert(0,sys.argv[1])
from git_crypto_migrate.primitives.timestamp import validate_timestamp as check
from git_crypto_migrate.types.timestamp import Timestamp,TimestampFailure as F
s="2000-02-29T23:59:59Z"
if __debug__ or check(text=s)!=Timestamp(text=s): raise SystemExit("control")
if check(text="1900"+s[4:]) is not F.DAY: raise SystemExit("calendar")
if check(text=s+" ") is not F.SYNTAX: raise SystemExit("suffix")
try: Timestamp(text="")
except ValueError: pass
else: raise SystemExit("constructor")
try: check(text=b"")
except TypeError: pass
else: raise SystemExit("type")
"""
    subprocess.run(
        [sys.executable, "-IBO", "-c", program, str(ROOT / "src")], check=True, timeout=10
    )


def test_failure_precedence():
    fields = (
        ("2000", "0000"),
        ("02", "13"),
        ("28", "32"),
        ("23", "24"),
        ("59", "60"),
        ("59", "60"),
        ("Z", "z"),
    )
    # Bit positions follow the template. Priority follows Phase 1A independently.
    priority = (
        (64, F.SYNTAX),
        (1, F.YEAR),
        (2, F.MONTH),
        (4, F.DAY),
        (8, F.HOUR),
        (16, F.MINUTE),
        (32, F.SECOND),
    )
    masks: Counter[int] = Counter()
    outcomes: Counter[str] = Counter()
    candidates: Counter[str] = Counter()
    for y, m, d, h, minute, s, z in product(*fields):
        text = f"{y}-{m}-{d}T{h}:{minute}:{s}{z}"
        flags = (y == "0000", m == "13", d == "32", h == "24", minute == "60", s == "60", z == "z")
        mask = sum(1 << i for i, flag in enumerate(flags) if flag)
        expected = next((reason for bit, reason in priority if mask & bit), None)
        good("2000-02-28T23:59:59Z")
        result = validate_timestamp(text=text)
        if expected is None:
            assert type(result) is Timestamp and result.text is text
            assert Timestamp(text=text).text is text
            outcomes["SUCCESS"] += 1
        else:
            assert result is expected, text
            with pytest.raises(ValueError) as caught:
                Timestamp(text=text)
            assert type(caught.value) is model._InvalidTimestamp
            assert caught.value.args == (expected,)
            outcomes[expected.name] += 1
        masks[mask] += 1
        candidates[text] += 1
    assert masks == Counter(range(128))
    assert len(candidates) == candidates.total() == 128
    assert outcomes == {
        "SYNTAX": 64,
        "YEAR": 32,
        "MONTH": 16,
        "DAY": 8,
        "HOUR": 4,
        "MINUTE": 2,
        "SECOND": 1,
        "SUCCESS": 1,
    }
