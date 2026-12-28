"""Phase 1B.1 reconciliation and independent unbounded integer checks."""

import copy
import operator
import subprocess
import sys
from collections import Counter
from dataclasses import FrozenInstanceError, replace
from itertools import product
from typing import Any
from unittest.mock import patch

import pytest
from hypothesis import given
from hypothesis import strategies as st

from git_crypto_migrate.primitives.ranges import checked_range, contained, endpoint
from git_crypto_migrate.types.arithmetic import ArithmeticFailure
from git_crypto_migrate.types.byte_range import ByteRange
from git_crypto_migrate.types.dimensions import ByteLength, ByteOffset
from git_crypto_migrate.types.u64 import U64

from ..qualification import math_vectors as v
from ..qualification.math_oracles import range_failures
from .mypy_control import ROOT

M = 2**64 - 1


def off(x: int) -> ByteOffset:
    return ByteOffset(magnitude=U64(value=x))


def size(x: int) -> ByteLength:
    return ByteLength(magnitude=U64(value=x))


def span(offset: int, length: int) -> ByteRange:
    return ByteRange(offset=off(offset), length=size(length))


def verify(offset: int, length: int, n: int) -> bool | None:
    e = offset + length
    result = checked_range(offset=off(offset), length=size(length))
    if e > M:
        assert result is ArithmeticFailure.OVERFLOW
        with pytest.raises(ValueError):
            span(offset, length)
        return None
    assert type(result) is ByteRange
    assert result == span(offset, length)
    assert (result.offset, result.length) == (off(offset), size(length))
    end = endpoint(span=result)
    assert type(end) is ByteOffset
    assert end == off(e)
    assert end.magnitude.value - offset == length
    if length == 0:
        assert end == result.offset
    ok = contained(span=result, extent=size(n))
    assert ok is (e <= n)
    return ok


def test_vectors():
    reasons: Counter[str] = Counter()
    for good, end, bad, reason in v.RANGES:
        assert not range_failures(good)
        assert good.offset + good.length == end
        assert (
            verify(good.offset, good.length, good.extent if good.extent is not None else M) is True
        )
        assert range_failures(bad) == {reason}
        assert (
            verify(bad.offset, bad.length, bad.extent if bad.extent is not None else M)
            is {"extent": False, "empty": True, "overflow": None}[reason]
        )
        reasons[reason] += 1
    assert reasons == {"overflow": 1, "extent": 4, "empty": 2}


def test_cube():
    seen: Counter[tuple[int, int, int, bool]] = Counter()
    domain = range(16)
    for offset, length, n in product(domain, repeat=3):
        ok = verify(offset, length, n)
        assert ok is not None
        seen[offset, length, n, ok] += 1
    expected = Counter(
        (i, j, k, i <= k and j <= k - i) for k in domain for j in domain for i in domain
    )
    assert seen == expected
    assert seen.total() == len(seen) == 4096
    assert sum(count for (*_, yes), count in seen.items() if yes) == 816


def test_boundaries():
    for offset, length in product((0, 1, 2, 2**63 - 1, 2**63, 2**63 + 1, M - 1, M), repeat=2):
        e = offset + length
        for n in sorted({0, M, offset - 1, offset, e - 1, e, e + 1}):
            if 0 <= n <= M:
                verify(offset, length, n)


whole = st.integers(0, M)


@given(whole, whole, whole, whole, whole)
def test_properties(offset: int, length: int, n: int, a: int, b: int):
    verify(offset, length, n)
    short, long = sorted((min(length, M - offset), min(a, M - offset)))
    low, high = sorted((n, b))
    small = verify(offset, short, low)
    larger_extent = verify(offset, short, high)
    longer = verify(offset, long, low)
    assert not small or larger_extent
    assert small or not longer


def test_value():
    compare: Any = operator.lt
    wrong: Any = off(0)
    a, b, c = span(0, 0), span(1, 0), span(0, 1)
    assert len({a, b, c, span(1, 0)}) == 3
    assert {a: 1, b: 2, c: 3}[span(0, 0)] == 1
    assert not hasattr(a, "__dict__")
    for key in ("offset", "length"):
        with pytest.raises(FrozenInstanceError):
            setattr(a, key, None)
        with pytest.raises(FrozenInstanceError):
            delattr(a, key)
    with pytest.raises(TypeError):
        compare(a, b)
    assert replace(a, offset=off(1)) == b
    with pytest.raises(ValueError):
        replace(c, offset=off(M))
    with pytest.raises(ValueError):
        replace(b, length=size(M))
    with pytest.raises(ValueError):
        copy.replace(c, offset=off(M))
    with pytest.raises(TypeError):
        replace(a, length=wrong)


def test_faults():
    a = span(1, 1)
    for exc in (MemoryError, OSError, ValueError):
        with (
            patch("git_crypto_migrate.primitives.ranges.ByteRange", side_effect=exc),
            pytest.raises(exc),
        ):
            checked_range(offset=a.offset, length=a.length)
    with (
        patch("git_crypto_migrate.primitives.ranges.advance_offset", side_effect=MemoryError),
        pytest.raises(MemoryError),
    ):
        endpoint(span=a)
    for wrong in (*ArithmeticFailure, size(2), off(1)):
        with (
            patch("git_crypto_migrate.primitives.ranges.advance_offset", return_value=wrong),
            pytest.raises(RuntimeError),
        ):
            endpoint(span=a)


def test_optimized():
    subprocess.run(
        [
            sys.executable,
            "-IOB",
            "-c",
            f"""
import sys
sys.path.insert(0,{str(ROOT / "src")!r})
from git_crypto_migrate.primitives.ranges import checked_range,contained,endpoint
from git_crypto_migrate.types.byte_range import ByteRange
from git_crypto_migrate.types.arithmetic import ArithmeticFailure
from git_crypto_migrate.types.dimensions import ByteLength,ByteOffset
from git_crypto_migrate.types.u64 import U64
offset=ByteOffset(magnitude=U64(value=2**64-1))
z=ByteLength(magnitude=U64(value=0))
length=ByteLength(magnitude=U64(value=1))
r=ByteRange(offset=offset,length=z)
if endpoint(span=r)!=offset or contained(span=r,extent=z): raise SystemExit(1)
if checked_range(offset=offset,length=length) is not ArithmeticFailure.OVERFLOW: raise SystemExit(2)
for error,call in [(ValueError,lambda: ByteRange(offset=offset,length=length)),(TypeError,lambda: checked_range(offset=z,length=z)),(TypeError,lambda: contained(span=r,extent=offset)),(TypeError,lambda: endpoint(span=offset))]:
 try: call()
 except error: continue
 raise SystemExit(3)
""",
        ],
        check=True,
        timeout=10,
    )


@pytest.mark.parametrize(
    ("offset", "length", "extent", "expected"),
    [
        (M, 1, M, None),
        (M - 1, 1, M, True),
        (0, 0, 0, True),
        (8, 0, 7, False),
        (8, 1, 7, False),
        (1, 6, 7, True),
        (1, 7, 7, False),
        (2**63, 1, M, True),
    ],
)
def test_threshold(offset: int, length: int, extent: int, expected: bool | None):
    assert verify(offset, length, extent) is expected
