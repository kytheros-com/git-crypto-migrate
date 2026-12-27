"""Confinement, composition and failure checks against the Phase 1B integer model."""

import inspect
import subprocess
import sys
from collections import Counter
from dataclasses import FrozenInstanceError, fields
from typing import Any
from unittest.mock import Mock

import pytest

from git_crypto_migrate.primitives import cursor as api
from git_crypto_migrate.types import cursor as cursor_types
from git_crypto_migrate.types import dimensions
from git_crypto_migrate.types.cursor import Cursor, CursorFailure, Split, Taken
from git_crypto_migrate.types.dimensions import ByteLength, ByteOffset
from git_crypto_migrate.types.u64 import U64

from ..qualification import cursors as v
from ..qualification.cursor_signatures import CALLS, TYPES, Case, required_cases
from ..qualification.dimensional_roles import ROLES
from .mypy_control import ROOT


def offset(n: int) -> ByteOffset:
    return ByteOffset(magnitude=U64(value=n))


def length(n: int) -> ByteLength:
    return ByteLength(magnitude=U64(value=n))


def bounded(data: bytes, lo: int, pos: int, hi: int) -> Cursor:
    return Cursor(backing=data, lower=offset(lo), position=offset(pos), upper=offset(hi))


def verify(c: Cursor, data: bytes, state: v.State):
    size, lo, pos, hi = state
    assert type(c) is Cursor and c.backing is data and len(data) == size
    assert (c.lower, c.position, c.upper) == (offset(lo), offset(pos), offset(hi))
    left = api.remaining(cursor=c)
    assert type(left) is ByteLength and left == length(hi - pos)
    assert api.at_end(cursor=c) is (left.magnitude.value == 0)


def test_exhaustive():
    seen: Counter[v.State] = Counter()
    exercised: Counter[v.Request] = Counter()
    for size in range(9):
        data = v.backing(size)
        verify(api.complete(backing=data), data, (size, 0, 0, size))
    for state in v.states():
        size, lo, pos, hi = state
        data = v.backing(size)
        c = bounded(data, lo, pos, hi)
        verify(c, data, state)
        seen[state] += 1
        for n in v.requests(size):
            request = length(n)
            answer = v.outcome(state, n)
            advanced = api.advance(cursor=c, length=request)
            verify(c, data, state)
            taken = api.take(cursor=c, length=request)
            verify(c, data, state)
            split = api.subcursor(cursor=c, length=request)
            verify(c, data, state)
            if answer is None:
                assert advanced is taken is split is CursorFailure.INSUFFICIENT_INPUT
            else:
                target, payload, child = answer
                assert type(advanced) is Cursor and type(taken) is Taken and type(split) is Split
                for result in (advanced, taken.advanced, split.parent):
                    verify(result, data, target)
                    assert api.remaining(cursor=result) == length((hi - pos) - n)
                assert type(taken.payload) is bytes and taken.payload == payload
                assert len(taken.payload) == n
                verify(split.child, data, child)
                assert api.remaining(cursor=split.child) == request
                for a in range(n + 1):
                    first = api.advance(cursor=c, length=length(a))
                    assert type(first) is Cursor
                    both = api.advance(cursor=first, length=length(n - a))
                    assert type(both) is Cursor
                    verify(first, data, (size, lo, pos + a, hi))
                    verify(both, data, target)
            exercised[(*state, n)] += 1
    v.reconcile(seen, exercised)


def test_invalid():
    for good, bad in v.INVALID[1:4]:
        size, lo, pos, hi = good
        data = v.backing(size)
        verify(bounded(data, lo, pos, hi), data, good)
        with pytest.raises(ValueError, match="invalid cursor bounds"):
            bounded(data, *bad[1:])
    # Negative and oversized offsets fail at the nominal boundary.
    for good_n, bad_n in ((0, -1), (v.M, v.M + 1)):
        assert offset(good_n).magnitude.value == good_n
        with pytest.raises(ValueError):
            offset(bad_n)


def test_symbolic_backing_size(monkeypatch: pytest.MonkeyPatch):
    # Substitute only the size observation. Never read from a symbolic extent.
    size = Mock(return_value=v.M)
    monkeypatch.setattr(cursor_types, "len", size, raising=False)
    monkeypatch.setattr(api, "len", size, raising=False)
    for construct in (api.complete, lambda *, backing: bounded(backing, 0, 0, 0)):
        size.return_value = v.M
        assert construct(backing=b"").position == offset(0)
        size.return_value = v.M + 1
        with pytest.raises(ValueError):
            construct(backing=b"")


def test_nested():
    data = b"0123456789"
    root = bounded(data, 1, 2, 9)
    outer = api.subcursor(cursor=root, length=length(6))
    assert type(outer) is Split
    middle = api.subcursor(cursor=outer.child, length=length(4))
    assert type(middle) is Split
    step = api.advance(cursor=middle.child, length=length(1))
    assert type(step) is Cursor
    inner = api.subcursor(cursor=step, length=length(2))
    assert type(inner) is Split
    for _ in range(2):
        got = api.take(cursor=inner.child, length=length(2))
        assert type(got) is Taken and got.payload == b"34"
        verify(got.advanced, data, (10, 3, 5, 5))
        assert api.take(cursor=inner.child, length=length(3)) is CursorFailure.INSUFFICIENT_INPUT
        verify(inner.child, data, (10, 3, 3, 5))
        verify(inner.parent, data, (10, 2, 5, 6))
        verify(middle.parent, data, (10, 2, 6, 8))
        verify(outer.parent, data, (10, 1, 8, 9))
        verify(root, data, (10, 1, 2, 9))


def test_identity_and_display():
    data = b"private payload"
    other = bytes(bytearray(data))
    assert other == data and other is not data
    c = api.complete(backing=data)
    for backing in (data, other):
        peer = api.complete(backing=backing)
        assert peer != c and peer.backing is backing
        result = api.take(cursor=peer, length=length(len(data)))
        split = api.subcursor(cursor=peer, length=length(len(data)))
        assert type(result) is Taken and type(split) is Split
        assert result.advanced.backing is split.parent.backing is split.child.backing is backing
        for item in (peer, result, split):
            cls = type(item)
            assert cls.__eq__ is object.__eq__ and cls.__hash__ is object.__hash__
            assert cls.__repr__ is object.__repr__ and "private payload" not in repr(item)
            assert not hasattr(item, "__dict__")
            for field in fields(item):
                with pytest.raises(FrozenInstanceError):
                    setattr(item, field.name, None)


def trap(*args: object) -> Any:
    raise AssertionError("unexpected coercion or field access")


class Hostile:
    __len__ = __int__ = __index__ = __bytes__ = trap
    magnitude = position = property(trap)


def test_substitutions():
    zero = U64(value=0)
    c = api.complete(backing=b"")
    values: dict[str, Any] = {
        "int": 0,
        "bool": False,
        "U64": zero,
        "bytes": b"",
        "str": "",
        "memoryview": memoryview(b""),
        "bytearray": bytearray(),
        "Cursor": c,
        "Taken": Taken(payload=b"", advanced=c),
        "Split": Split(child=c, parent=c),
        "CursorFailure": CursorFailure.INSUFFICIENT_INPUT,
        **{name: getattr(dimensions, name)(magnitude=zero) for name in ROLES},
    }
    assert Counter(values.keys()) == Counter(TYPES)
    observed: Counter[Case] = Counter()
    for fn, (params, _) in CALLS.items():
        operation = getattr(api, fn)
        signature = inspect.signature(operation)
        assert list(signature.parameters) == list(params)
        assert all(
            p.kind is inspect.Parameter.KEYWORD_ONLY and p.default is inspect.Parameter.empty
            for p in signature.parameters.values()
        )
        good = {key: values[role] for key, role in params.items()}
        for key, role in params.items():
            cls = type(values[role])
            subclass = type(
                "Derived",
                (cls,),
                {"__len__": trap, "magnitude": property(trap), "position": property(trap)},
            )
            derived = subclass() if cls is bytes else object.__new__(subclass)
            for name, bad in [
                *values.items(),
                ("hostile", Hostile()),
                ("derived", derived),
                ("none", None),
            ]:
                if name == role:
                    continue
                assert not isinstance(operation(**good), CursorFailure)
                with pytest.raises(TypeError, match="expected exact"):
                    operation(**{**good, key: bad})
                if name in TYPES:
                    observed[fn, key, role, name] += 1
    assert observed == required_cases()


@pytest.mark.parametrize(
    ("operation", "constructor"),
    [(api.take, "Taken"), (api.subcursor, "Split"), (api.advance, "ByteOffset")],
)
def test_exhaustion(monkeypatch: pytest.MonkeyPatch, operation: Any, constructor: str):
    data = b"xyz"
    c = bounded(data, 0, 1, 2)
    assert not isinstance(operation(cursor=c, length=length(1)), CursorFailure)
    fault = Mock(side_effect=MemoryError)
    monkeypatch.setattr(api, constructor, fault)
    assert operation(cursor=c, length=length(v.M)) is CursorFailure.INSUFFICIENT_INPUT
    fault.assert_not_called()
    with pytest.raises(MemoryError):
        operation(cursor=c, length=length(1))
    fault.assert_called_once()
    verify(c, data, (3, 0, 1, 2))


def test_optimized():
    program = """
import sys
sys.path.insert(0, sys.argv[1])
from git_crypto_migrate.primitives import cursor as api
from git_crypto_migrate.types.cursor import Cursor, CursorFailure, Taken, Split
from git_crypto_migrate.types.dimensions import ByteLength, ByteOffset
from git_crypto_migrate.types.u64 import U64
c = api.complete(backing=b"x")
one = ByteLength(magnitude=U64(value=1))
if __debug__ or api.remaining(cursor=c) != one:
    raise SystemExit("control")
for op, cls in ((api.advance,Cursor),(api.take,Taken),(api.subcursor,Split)):
    if type(op(cursor=c,length=one)) is not cls:
        raise SystemExit("exact exhaustion")
    if op(cursor=c,length=ByteLength(magnitude=U64(value=2))) is not CursorFailure.INSUFFICIENT_INPUT:
        raise SystemExit("overrun")
    try:
        op(cursor=c,length=c.upper)
    except TypeError:
        continue
    raise SystemExit("role")
try:
    Cursor(backing=b"",lower=c.lower,position=c.position,upper=c.upper)
except ValueError:
    pass
else:
    raise SystemExit("bounds")
try:
    api.complete(backing=bytearray())
except TypeError:
    pass
else:
    raise SystemExit("mutable")
"""
    subprocess.run(
        [sys.executable, "-IBO", "-c", program, str(ROOT / "src")], check=True, timeout=10
    )
