"""Checked consumption against independent coordinates, word weights and literals."""

import subprocess
import sys
from collections import Counter
from dataclasses import FrozenInstanceError
from typing import Any
from unittest.mock import Mock

import pytest

from git_crypto_migrate.primitives import cursor, reader
from git_crypto_migrate.types import dimensions
from git_crypto_migrate.types.arithmetic import ArithmeticFailure
from git_crypto_migrate.types.cursor import Cursor, CursorFailure, Split, Taken
from git_crypto_migrate.types.dimensions import ByteLength, ByteOffset
from git_crypto_migrate.types.encoding import DecodeFailure
from git_crypto_migrate.types.reader import ReadU64
from git_crypto_migrate.types.u64 import U64

from ..qualification.cursor_signatures import Case
from ..qualification.cursors import State
from ..qualification.dimensional_roles import ROLES
from ..qualification.encoding_vectors import WORDS
from ..qualification.math_vectors import M
from ..qualification.reader import answer, reconcile, states
from ..qualification.reader_signatures import CALLS, required
from .mypy_control import ROOT


def offset(n: int) -> ByteOffset:
    return ByteOffset(magnitude=U64(value=n))


def length(n: int) -> ByteLength:
    return ByteLength(magnitude=U64(value=n))


def bounded(data: bytes, state: State) -> Cursor:
    _, lo, pos, hi = state
    return Cursor(backing=data, lower=offset(lo), position=offset(pos), upper=offset(hi))


def verify(c: Cursor, data: bytes, state: State):
    size, lo, pos, hi = state
    assert type(c) is Cursor and c.backing is data and len(data) == size
    assert (c.lower, c.position, c.upper) == (offset(lo), offset(pos), offset(hi))
    assert cursor.remaining(cursor=c) == length(hi - pos)


def check(c: Cursor, data: bytes, state: State) -> ReadU64 | None:
    expected = answer(data, state)
    verify(c, data, state)
    result = reader.read_u64(cursor=c)
    verify(c, data, state)
    if expected is None:
        assert result is CursorFailure.INSUFFICIENT_INPUT
        return None
    magnitude, target = expected
    assert type(result) is ReadU64
    assert type(result.value) is U64 and result.value.value == magnitude
    verify(result.advanced, data, target)
    return result


def test_exhaustive():
    observed: Counter[tuple[State, str]] = Counter()
    for state in states():
        size, _, pos, _ = state
        data = bytes((197 + 37 * i) % 256 for i in range(size))
        result = check(bounded(data, state), data, state)
        if result is None:
            label = "physical" if pos + 8 > size else "bounded"
        else:
            label = "end" if result.advanced.position == result.advanced.upper else "tail"
        observed[state, label] += 1
    reconcile(observed)


def contextual(data: bytes, n: int):
    state = (16, 2, 4, 14)
    got = check(bounded(data, state), data, state)
    assert got is not None and got.value.value == n


def test_words():
    for n, word in (*WORDS, (M - 1, b"\xff" * 7 + b"\xfe")):
        contextual(b"abcd" + word + b"efgh", n)
    for bit in range(64):
        data = bytearray(8)
        data[7 - bit // 8] = 1 << (bit % 8)
        contextual(b"abcd" + bytes(data) + b"efgh", 1 << bit)


def test_context():
    n, word = WORDS[3]
    base = b"abcd" + word + b"efgh"
    for i in (0, 1, 2, 3, 12, 13, 14, 15):
        contextual(base, n)
        changed = bytearray(base)
        changed[i] ^= 255
        contextual(bytes(changed), n)
    twin = bytes(bytearray(base))
    assert twin == base and twin is not base
    contextual(twin, n)


def test_successive_and_nested():
    data = b"ab" + WORDS[3][1] + WORDS[4][1] + b"xyz"
    root = bounded(data, (21, 1, 2, 20))
    outer = cursor.subcursor(cursor=root, length=length(18))
    assert type(outer) is Split
    inner = cursor.subcursor(cursor=outer.child, length=length(17))
    assert type(inner) is Split
    for _ in range(2):
        first = check(inner.child, data, (21, 2, 2, 19))
        assert first is not None
        second = check(first.advanced, data, (21, 2, 10, 19))
        assert second is not None
        assert check(second.advanced, data, (21, 2, 18, 19)) is None
        verify(inner.parent, data, (21, 2, 19, 20))
        verify(root, data, (21, 1, 2, 20))


def test_composition(monkeypatch: pytest.MonkeyPatch):
    data = b"xx" + WORDS[3][1] + b"tail"
    calls: list[Taken] = []

    def observe(*, cursor: Cursor, length: ByteLength):
        result = original(cursor=cursor, length=length)
        if type(result) is Taken:
            calls.append(result)
        return result

    original = cursor.take
    take = Mock(side_effect=observe)
    decode = Mock(wraps=reader.decode_binary)
    monkeypatch.setattr(reader, "take", take)
    monkeypatch.setattr(reader, "decode_binary", decode)
    for available in range(8):
        state = (14, 1, 2, 10)
        c = bounded(data, state)
        got = check(c, data, state)
        take.assert_called_once_with(cursor=c, length=length(8))
        decode.assert_called_once_with(data=WORDS[3][1])
        assert decode.call_args.kwargs["data"] is calls[-1].payload
        assert got is not None and got.advanced is calls[-1].advanced
        take.reset_mock()
        decode.reset_mock()
        short = (14, 1, 2, 2 + available)
        restricted = bounded(data, short)
        assert check(restricted, data, short) is None
        take.assert_called_once_with(cursor=restricted, length=length(8))
        decode.assert_not_called()
        take.reset_mock()

        # Also isolate physical truncation with the upper bound at backing end.
        full = WORDS[3][1]
        assert check(cursor.complete(backing=full), full, (8, 0, 0, 8)) is not None
        decode.reset_mock()
        truncated = full[:available]
        assert (
            check(cursor.complete(backing=truncated), truncated, (available, 0, 0, available))
            is None
        )
        decode.assert_not_called()
        take.reset_mock()


@pytest.mark.parametrize("fault", ["take", "decode_binary", "width"])
def test_faults(monkeypatch: pytest.MonkeyPatch, fault: str):
    data = b"xx" + WORDS[3][1]
    state = (10, 1, 2, 10)
    c = bounded(data, state)
    assert check(c, data, state) is not None
    if fault == "width":
        mock = Mock(return_value=DecodeFailure.WIDTH)
        monkeypatch.setattr(reader, "decode_binary", mock)
        with pytest.raises(RuntimeError, match="width"):
            reader.read_u64(cursor=c)
    else:
        error = MemoryError()
        mock = Mock(side_effect=error)
        monkeypatch.setattr(reader, fault, mock)
        with pytest.raises(MemoryError) as raised:
            reader.read_u64(cursor=c)
        assert raised.value is error
    mock.assert_called_once()
    verify(c, data, state)


def trap(*args: object) -> Any:
    raise AssertionError("unexpected coercion or field access")


class Hostile:
    __int__ = __index__ = __bytes__ = __len__ = trap
    value = position = property(trap)


def test_types():
    zero = U64(value=0)
    c = cursor.complete(backing=bytes(8))
    values: dict[str, Any] = {
        "Cursor": c,
        "U64": zero,
        "int": 0,
        "bool": False,
        "bytes": bytes(8),
        "bytearray": bytearray(8),
        "memoryview": memoryview(bytes(8)),
        "str": "0",
        "Taken": Taken(payload=b"", advanced=c),
        "Split": Split(child=c, parent=c),
        "ReadU64": ReadU64(value=zero, advanced=c),
        "CursorFailure": CursorFailure.INSUFFICIENT_INPUT,
        "DecodeFailure": DecodeFailure.WIDTH,
        "ArithmeticFailure": ArithmeticFailure.OVERFLOW,
        **{role: getattr(dimensions, role)(magnitude=zero) for role in ROLES},
    }
    observed: Counter[Case] = Counter()
    for fn, params in CALLS.items():
        operation = getattr(reader, fn)
        good = {key: values[role] for key, role in params.items()}
        assert type(operation(**good)) is ReadU64
        with pytest.raises(TypeError):
            operation(*good.values())
        for key, role in params.items():
            derived = type(
                "Derived",
                (type(values[role]),),
                {"position": property(trap), "value": property(trap)},
            )
            for name, bad in [
                *values.items(),
                ("hostile", Hostile()),
                ("derived", object.__new__(derived)),
                ("none", None),
            ]:
                if role == name:
                    continue
                assert type(operation(**good)) is ReadU64
                with pytest.raises(TypeError, match="expected exact"):
                    operation(**{**good, key: bad})
                if name in values:
                    observed[fn, key, role, name] += 1
    assert observed == required()


def test_result():
    c = cursor.complete(backing=b"private!")
    got = reader.read_u64(cursor=c)
    assert type(got) is ReadU64
    assert ReadU64.__eq__ is object.__eq__ and ReadU64.__hash__ is object.__hash__
    assert ReadU64.__repr__ is object.__repr__ and "private" not in repr(got)
    assert not hasattr(got, "__dict__")
    for field in ("value", "advanced"):
        with pytest.raises(FrozenInstanceError):
            setattr(got, field, None)


def test_optimized():
    program = """
import sys
sys.path.insert(0, sys.argv[1])
from git_crypto_migrate.primitives import reader as r
from git_crypto_migrate.primitives.cursor import complete
from git_crypto_migrate.types.cursor import CursorFailure
from git_crypto_migrate.types.encoding import DecodeFailure
c=complete(backing=b'12345678')
result=r.read_u64(cursor=c)
if __debug__ or result.value.value != 0x3132333435363738:
    raise SystemExit("control")
if r.read_u64(cursor=result.advanced) is not CursorFailure.INSUFFICIENT_INPUT:
    raise SystemExit("overrun")
try:
    r.read_u64(cursor=b'12345678')
except TypeError:
    pass
else:
    raise SystemExit("type")
r.decode_binary=lambda **kw: DecodeFailure.WIDTH
try:
    r.read_u64(cursor=c)
except RuntimeError:
    pass
else:
    raise SystemExit("invariant")
if c.position.magnitude.value != 0:
    raise SystemExit("mutation")
"""
    subprocess.run(
        [sys.executable, "-IBO", "-c", program, str(ROOT / "src")], check=True, timeout=10
    )
