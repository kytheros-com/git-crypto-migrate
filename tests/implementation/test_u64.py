"""Phase 1A §§2 and 4. Only this side of the fixture boundary imports U64."""

import copy
import operator
import subprocess
import sys
from dataclasses import FrozenInstanceError, replace
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given
from hypothesis import strategies as st

from git_crypto_migrate.types.u64 import U64

from ..qualification.dimensional_roles import ROLES
from ..qualification.math_vectors import INVALID, POWERS, M


def accepted(n: int) -> U64:
    result = U64(value=n)
    assert type(result) is U64
    assert type(result.value) is int and result.value == n
    return result


def rejected(value: Any, error: type[Exception]):
    with pytest.raises(error) as caught:
        U64(value=value)
    assert type(caught.value) is error


def test_boundaries():
    for n in (0, 1, M - 1, M, *POWERS):
        if n <= M:
            accepted(n)
        else:
            rejected(n, ValueError)


@pytest.mark.parametrize("good,bad,reason", INVALID)
def test_constituents(good: int, bad: object, reason: str):
    accepted(good)
    rejected(bad, {"domain": ValueError, "type": TypeError}[reason])


@given(st.integers(0, M))
def test_valid(n: int):
    a, b = accepted(n), accepted(n)
    assert a == b and hash(a) == hash(b)
    assert a != n and n != a
    assert {a: "first", b: "second", n: "integer"} == {a: "second", n: "integer"}
    assert len({a, b, n, accepted(M - n)}) == 3


@given(st.integers(max_value=-1) | st.integers(min_value=M + 1))
def test_invalid_integer(n: int):
    rejected(n, ValueError)


def test_no_callbacks():
    calls = []

    def trap(*args: object):
        calls.append("called")
        raise RuntimeError("unexpected constituent callback")

    class Hostile:
        __int__ = __index__ = __float__ = __bool__ = trap
        __lt__ = __le__ = __gt__ = __ge__ = __eq__ = __ne__ = trap
        __repr__ = __str__ = __format__ = __hash__ = trap

    class HostileInt(Hostile, int):
        pass

    accepted(1)
    for bad in (Hostile(), HostileInt(1)):
        rejected(bad, TypeError)
    assert not calls


def test_frozen():
    a = accepted(1)
    assert not hasattr(a, "__dict__")
    with pytest.raises(FrozenInstanceError):
        setattr(a, "value", 2)
    with pytest.raises(FrozenInstanceError):
        delattr(a, "value")
    assert a == accepted(1)


def test_construction():
    a = accepted(1)
    constructor: Any = U64  # Exercise calls deliberately rejected by static typing.
    with pytest.raises(TypeError):
        constructor(1)
    with pytest.raises(TypeError):
        constructor()
    assert U64.__match_args__ == ()
    match a:
        case U64(value=n):
            assert n == 1
        case _:
            pytest.fail("keyword pattern did not match")
    assert replace(a, value=0) == accepted(0)
    assert copy.replace(a, value=M) == accepted(M)
    with pytest.raises(ValueError):
        replace(a, value=-1)
    with pytest.raises(TypeError):
        copy.replace(a, value=True)
    assert copy.deepcopy(a) == a


def test_nominal_boundary():
    Derived = type("Derived", (U64,), {})

    a = accepted(1)
    derived = Derived(value=1)
    assert isinstance(derived, U64) and type(derived) is not U64
    assert a != derived and len({a, derived}) == 2
    assert a != object()
    for wrong in (a, derived):
        rejected(wrong, TypeError)
    for convert in (int, operator.index):
        with pytest.raises(TypeError):
            convert(a)
    for compare in (operator.lt, operator.le, operator.gt, operator.ge):
        with pytest.raises(TypeError):
            compare(a, accepted(2))


def test_optimized(tmp_path: Path):
    source = Path(__file__).resolve().parents[2] / "src"
    result = subprocess.run(
        [sys.executable, "-IBO", "-c", OPTIMIZED, str(source), *ROLES],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout == "validated\n"


OPTIMIZED = """
import sys
sys.path.insert(0, sys.argv[1])
from git_crypto_migrate.types import dimensions
from git_crypto_migrate.types.u64 import U64

if __debug__ or U64(value=0).value != 0:
    raise SystemExit("invalid positive control")
for value, error in ((True, TypeError), (-1, ValueError), (2**64, ValueError)):
    try:
        U64(value=value)
    except error as exc:
        if type(exc) is not error:
            raise
    else:
        raise SystemExit("accepted invalid value")
derived = type("Derived", (U64,), {})
for name in sys.argv[2:]:
    cls = getattr(dimensions, name)
    zero = U64(value=0)
    if cls(magnitude=zero).magnitude is not zero:
        raise SystemExit(name + " failed construction")
    for bad in (0, derived(value=0)):
        try:
            cls(magnitude=bad)
        except TypeError as exc:
            if type(exc) is not TypeError:
                raise
        else:
            raise SystemExit(name + " accepted invalid magnitude")
print("validated")
"""
