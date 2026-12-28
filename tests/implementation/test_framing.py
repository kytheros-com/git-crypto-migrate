"""Phase 1C.7 conformance, failure precedence, confinement and composition."""

import subprocess
import sys
from collections import Counter
from dataclasses import FrozenInstanceError
from typing import Any
from unittest.mock import MagicMock, Mock

import pytest
from hypothesis import given
from hypothesis import strategies as st

from git_crypto_migrate.primitives import cursor, reader
from git_crypto_migrate.primitives import framing as api
from git_crypto_migrate.types import dimensions
from git_crypto_migrate.types.arithmetic import ArithmeticFailure
from git_crypto_migrate.types.cursor import Cursor, CursorFailure, Split, Taken
from git_crypto_migrate.types.dimensions import ByteLength, ByteOffset
from git_crypto_migrate.types.encoding import DecodeFailure
from git_crypto_migrate.types.framing import FrameFailure as F
from git_crypto_migrate.types.framing import ReadFrame
from git_crypto_migrate.types.reader import ReadU64
from git_crypto_migrate.types.u64 import U64

from ..qualification import frames as v
from ..qualification.cursor_signatures import Case
from ..qualification.cursors import State
from ..qualification.dimensional_roles import ROLES
from ..qualification.encoding_oracles import word
from ..qualification.encoding_vectors import FRAMES, ONE, ZERO
from ..qualification.frame_signatures import CALLS, required
from ..qualification.math_vectors import H, M
from .mypy_control import ROOT


def length(n: int) -> ByteLength:
    return ByteLength(magnitude=U64(value=n))


def offset(n: int) -> ByteOffset:
    return ByteOffset(magnitude=U64(value=n))


def bounded(data: bytes, state: State) -> Cursor:
    _, lo, p, u = state
    return Cursor(backing=data, lower=offset(lo), position=offset(p), upper=offset(u))


def verify(c: Cursor, data: bytes, state: State):
    s, lo, p, u = state
    assert type(c) is Cursor and c.backing is data and len(data) == s
    assert (c.lower, c.position, c.upper) == (offset(lo), offset(p), offset(u))
    assert cursor.remaining(cursor=c) == length(u - p)


def verify_read(result: ReadFrame | F, data: bytes, state: State) -> str:
    expected = v.answer(data, state)
    if isinstance(expected, str):
        assert result is F[expected]
        return result.name
    assert type(result) is ReadFrame
    payload, advanced = expected
    verify(result.payload, data, payload)
    verify(result.advanced, data, advanced)
    return "success"


def read(data: bytes, state: State) -> str:
    c = bounded(data, state)
    result = api.read_frame(cursor=c)
    verify(c, data, state)
    return verify_read(result, data, state)


def exact(data: bytes) -> str:
    state = (len(data), 0, 0, len(data))
    expected = v.answer(data, state, exact=True)
    result = api.decode_frame(data=data)
    if isinstance(expected, str):
        assert result is F[expected]
        return result.name
    assert type(result) is Cursor
    verify(result, data, expected[0])
    return "success"


def test_domain():
    reads: Counter[v.Case] = Counter()
    whole: Counter[v.Case] = Counter()
    for state, n, data in v.cases():
        reads[state, n, read(data, state)] += 1
        if state == (len(data), 0, 0, len(data)):
            whole[state, n, exact(data)] += 1
    v.reconcile(reads, exact=False)
    v.reconcile(whole, exact=True)


def test_literals():
    for payload, wire, size, end in FRAMES:
        encoded = api.encode_frame(payload=payload, limit=length(size))
        assert type(encoded) is bytes and encoded == wire
        assert exact(wire) == "success"
        assert read(b"abc" + wire, (end, 1, 3, end)) == "success"
        assert api.encode_frame(payload=payload, limit=length(size - 1)) is F.LIMIT_EXCEEDED
        assert api.encode_frame(payload=payload, limit=length(size + 1)) == wire
        assert read(wire + b"!", (size + 1, 0, 0, size + 1)) == "success"
        assert exact(wire + b"!") == "TRAILING_DATA"


@given(st.binary(max_size=256))
def test_generated(payload: bytes):
    wire = word(len(payload)) + payload
    assert api.encode_frame(payload=payload, limit=length(M)) == wire
    assert exact(wire) == "success"


def test_bits_and_edges():
    for bit in range(64):
        header = bytearray(8)
        header[7 - bit // 8] = 1 << (bit % 8)
        assert header == word(1 << bit)
        assert exact(ZERO) == "success"
        assert exact(bytes(header)) == "TRUNCATED_PAYLOAD"
    for p in range(1, 9):
        edge = M - (p + 8)
        for n, label in (
            (edge - 1, "TRUNCATED_PAYLOAD"),
            (edge, "TRUNCATED_PAYLOAD"),
            (edge + 1, "FRAME_ENDPOINT_OVERFLOW"),
            (M - 8, "FRAME_ENDPOINT_OVERFLOW"),
            (M - 7, "FRAME_LENGTH_OVERFLOW"),
            (M, "FRAME_LENGTH_OVERFLOW"),
        ):
            state = (p + 8, 1, p, p + 8)
            assert read(bytes(p) + ZERO, state) == "success"
            assert read(bytes(p) + word(n), state) == label


def test_context_and_swap():
    data = b"abcd" + word(3) + b"XYZefgh"
    state = (19, 2, 4, 17)
    twin = bytes(bytearray(data))
    assert twin == data and twin is not data
    for backing in (data, twin):
        assert read(backing, state) == "success"
    for i in (0, 1, 2, 3, 15, 16, 17, 18):
        changed = bytearray(data)
        changed[i] ^= 255
        assert read(bytes(changed), state) == "success"
    c = bounded(data, state)
    result = api.read_frame(cursor=c)
    assert type(result) is ReadFrame
    assert verify_read(result, data, state) == "success"
    swapped = ReadFrame(payload=result.advanced, advanced=result.payload)
    with pytest.raises(AssertionError):
        verify_read(swapped, data, state)
    assert read(data, (19, 2, 4, 14)) == "TRUNCATED_PAYLOAD"
    assert read(data, (19, 2, 4, 11)) == "TRUNCATED_HEADER"
    assert ReadFrame.__eq__ is object.__eq__ and ReadFrame.__hash__ is object.__hash__
    assert ReadFrame.__repr__ is object.__repr__ and "XYZ" not in repr(result)
    assert not hasattr(result, "__dict__")
    for name in ("payload", "advanced"):
        with pytest.raises(FrozenInstanceError):
            setattr(result, name, c)


def test_nested_and_consecutive():
    data = ZERO + word(9) + ONE + b"A" + ONE
    root = cursor.complete(backing=data)
    first = api.read_frame(cursor=root)
    assert type(first) is ReadFrame
    verify_read(first, data, (33, 0, 0, 33))
    outer = api.read_frame(cursor=first.advanced)
    assert type(outer) is ReadFrame
    verify_read(outer, data, (33, 0, 8, 33))
    nested = api.read_frame(cursor=outer.payload)
    verify_read(nested, data, (33, 16, 16, 25))
    assert api.read_frame(cursor=outer.advanced) is F.TRUNCATED_PAYLOAD
    assert exact(data) == "TRAILING_DATA"
    verify(root, data, (33, 0, 0, 33))


def test_no_payload_copy(monkeypatch: pytest.MonkeyPatch):
    data = word(4096) + bytes(4096)
    take = Mock(wraps=reader.take)
    restrict = Mock(wraps=api.subcursor)
    monkeypatch.setattr(reader, "take", take)
    monkeypatch.setattr(api, "subcursor", restrict)
    assert exact(data) == "success"
    take.assert_called_once()
    assert take.call_args.kwargs["length"] == length(8)
    restrict.assert_called_once()
    assert restrict.call_args.kwargs["length"] == length(4096)


def test_allocation_control():
    # Isolate tracing from coverage and pytest. A full payload slice is the
    # positive detection control, including for copies freed before return.
    program = """
import sys
import tracemalloc
sys.path.insert(0,sys.argv[1])
from git_crypto_migrate.primitives.framing import decode_frame
from git_crypto_migrate.types.cursor import Cursor
from git_crypto_migrate.types.framing import FrameFailure

n=2**20
data=bytes([0,0,0,0,0,16,0,0])+bytes(n)
short=data[:-1]
overflow=bytes([255])*8
tracemalloc.start()
copy=data[8:]
if tracemalloc.get_traced_memory()[1]<n:
    raise SystemExit("failed to detect payload slice")
del copy
for wire,expected in ((data,Cursor),(short,FrameFailure.TRUNCATED_PAYLOAD),
                      (overflow,FrameFailure.FRAME_LENGTH_OVERFLOW)):
    tracemalloc.reset_peak()
    before=tracemalloc.get_traced_memory()[0]
    result=decode_frame(data=wire)
    if tracemalloc.get_traced_memory()[1]-before>=n//2:
        raise SystemExit("payload-scale allocation")
    if expected is Cursor:
        if type(result) is not Cursor or result.backing is not data:
            raise SystemExit("confinement")
    elif result is not expected:
        raise SystemExit("classification")
"""
    subprocess.run(
        [sys.executable, "-IB", "-c", program, str(ROOT / "src")], check=True, timeout=10
    )


def test_stops(monkeypatch: pytest.MonkeyPatch):
    names = ("add_lengths", "advance_offset", "subcursor", "at_end")
    stages = [Mock(wraps=getattr(api, name)) for name in names]
    for name, spy in zip(names, stages, strict=True):
        monkeypatch.setattr(api, name, spy)
    for wire, reason, count in (
        (b"", F.TRUNCATED_HEADER, 0),
        (word(M), F.FRAME_LENGTH_OVERFLOW, 1),
        (ONE, F.TRUNCATED_PAYLOAD, 2),
        (word(M - 8), F.TRUNCATED_PAYLOAD, 2),
    ):
        for spy in stages:
            spy.reset_mock()
        assert type(api.decode_frame(data=ZERO)) is Cursor
        for spy in stages:
            spy.assert_called_once()
            spy.reset_mock()
        assert api.decode_frame(data=wire) is reason
        assert [spy.call_count for spy in stages] == [int(i < count) for i in range(4)]
    restrict = stages[2]
    assert read(b"x" + ZERO, (9, 0, 1, 9)) == "success"
    restrict.reset_mock()
    assert read(b"x" + word(M - 8), (9, 0, 1, 9)) == "FRAME_ENDPOINT_OVERFLOW"
    restrict.assert_not_called()


def test_symbolic_sizes(monkeypatch: pytest.MonkeyPatch):
    # Override only the payload measurement, never allocate a large object.
    size = Mock(return_value=0)
    encode = Mock(wraps=api.encode_binary)
    monkeypatch.setattr(api, "len", size, raising=False)
    monkeypatch.setattr(api, "encode_binary", encode)
    assert sys.maxsize == H
    for n, failure in (
        (H - 7, F.HOST_SIZE_EXCEEDED),
        (M - 8, F.HOST_SIZE_EXCEEDED),
        (M - 7, F.FRAME_LENGTH_OVERFLOW),
        (M, F.FRAME_LENGTH_OVERFLOW),
    ):
        size.return_value = 0
        assert api.encode_frame(payload=b"", limit=length(8)) == ZERO
        encode.reset_mock()
        size.return_value = n
        assert api.encode_frame(payload=b"", limit=length(0)) is failure
        encode.assert_not_called()
    for n in (H - 9, H - 8):
        size.return_value = n
        assert api.encode_frame(payload=b"", limit=length(0)) is F.LIMIT_EXCEEDED
        encode.assert_not_called()


@pytest.mark.parametrize(
    ("name", "outcome", "message"),
    [
        ("add_lengths", ArithmeticFailure.UNDERFLOW, "length"),
        ("add_lengths", ArithmeticFailure.LIMIT_EXCEEDED, "length"),
        ("advance_offset", ArithmeticFailure.UNDERFLOW, "underflow"),
        ("subcursor", CursorFailure.INSUFFICIENT_INPUT, "subcursor"),
        ("read_frame", F.FRAME_ENDPOINT_OVERFLOW, "origin zero"),
    ],
)
def test_defects(monkeypatch: pytest.MonkeyPatch, name: str, outcome: object, message: str):
    assert exact(ZERO) == "success"
    stop = Mock(side_effect=AssertionError("late exhaustion check"))
    monkeypatch.setattr(api, "at_end", stop)
    monkeypatch.setattr(api, name, Mock(return_value=outcome))
    with pytest.raises(RuntimeError, match=message):
        api.decode_frame(data=ZERO)
    stop.assert_not_called()


@pytest.mark.parametrize(
    "name",
    [
        "read_u64",
        "add_lengths",
        "advance_offset",
        "subcursor",
        "complete",
        "read_frame",
        "at_end",
        "encode_binary",
    ],
)
def test_exhaustion(monkeypatch: pytest.MonkeyPatch, name: str):
    c = cursor.complete(backing=ZERO)

    def run():
        if name == "encode_binary":
            return api.encode_frame(payload=b"", limit=length(8))
        if name in ("complete", "read_frame", "at_end"):
            return api.decode_frame(data=ZERO)
        return api.read_frame(cursor=c)

    assert type(run()) in (bytes, Cursor, ReadFrame)
    error = MemoryError()
    monkeypatch.setattr(api, name, Mock(side_effect=error))
    with pytest.raises(MemoryError) as raised:
        run()
    assert raised.value is error
    verify(c, ZERO, (8, 0, 0, 8))


def test_output_allocation_failure(monkeypatch: pytest.MonkeyPatch):
    # The header can succeed and the final concatenation still fail.
    payload = b"x"
    assert api.encode_frame(payload=payload, limit=length(9)) == word(1) + payload
    error = MemoryError()
    header = MagicMock(spec=bytes)
    header.__add__.side_effect = error
    encode = Mock(return_value=header)
    monkeypatch.setattr(api, "encode_binary", encode)
    assert api.encode_frame(payload=payload, limit=length(8)) is F.LIMIT_EXCEEDED
    encode.assert_not_called()
    with pytest.raises(MemoryError) as raised:
        api.encode_frame(payload=payload, limit=length(9))
    assert raised.value is error
    encode.assert_called_once_with(value=U64(value=1))
    header.__add__.assert_called_once_with(payload)


def trap(*args: object) -> Any:
    raise AssertionError("implicit coercion or subclass access")


class Hostile:
    __bytes__ = __index__ = __int__ = __len__ = trap
    magnitude = position = property(trap)


def test_types():
    zero = U64(value=0)
    c = cursor.complete(backing=ZERO)
    values: dict[str, Any] = {
        "int": 0,
        "bool": False,
        "bytes": ZERO,
        "str": "",
        "bytearray": bytearray(8),
        "memoryview": memoryview(ZERO),
        "U64": zero,
        "Cursor": c,
        "Taken": Taken(payload=b"", advanced=c),
        "Split": Split(child=c, parent=c),
        "ReadU64": ReadU64(value=zero, advanced=c),
        "ReadFrame": ReadFrame(payload=c, advanced=c),
        "CursorFailure": CursorFailure.INSUFFICIENT_INPUT,
        "FrameFailure": F.TRUNCATED_HEADER,
        "DecodeFailure": DecodeFailure.WIDTH,
        "ArithmeticFailure": ArithmeticFailure.OVERFLOW,
        **{role: getattr(dimensions, role)(magnitude=zero) for role in ROLES},
    }
    observed: Counter[Case] = Counter()
    for fn, params in CALLS.items():
        op = getattr(api, fn)
        good = {key: values[role] for key, role in params.items()}
        if fn == "encode_frame":
            good.update(payload=b"", limit=length(8))
        assert type(op(**good)) in (Cursor, ReadFrame, bytes)
        with pytest.raises(TypeError):
            op(*good.values())
        for key, role in params.items():
            cls = type(values[role])
            derived = type(
                "Derived",
                (cls,),
                {"__len__": trap, "position": property(trap), "magnitude": property(trap)},
            )
            sub = derived(ZERO) if cls is bytes else object.__new__(derived)
            for name, bad in [
                *values.items(),
                ("derived", sub),
                ("hostile", Hostile()),
                ("none", None),
            ]:
                if role == name:
                    continue
                assert type(op(**good)) in (Cursor, ReadFrame, bytes)
                with pytest.raises(TypeError, match="expected exact"):
                    op(**{**good, key: bad})
                if name in values:
                    observed[fn, key, role, name] += 1
    assert observed == required()


def test_optimized():
    program = """
import sys
sys.path.insert(0,sys.argv[1])
from git_crypto_migrate.primitives import framing as f
from git_crypto_migrate.types.framing import FrameFailure as F
from git_crypto_migrate.types.dimensions import ByteLength
from git_crypto_migrate.types.u64 import U64
from git_crypto_migrate.types.cursor import CursorFailure, Cursor
def limit(n):
    return ByteLength(magnitude=U64(value=n))
if __debug__ or f.encode_frame(payload=b"",limit=limit(8))!=bytes(8) or type(f.decode_frame(data=bytes(8))) is not Cursor:
    raise SystemExit("control")
if f.encode_frame(payload=b"",limit=limit(7)) is not F.LIMIT_EXCEEDED:
    raise SystemExit("limit")
for data,reason in ((b"",F.TRUNCATED_HEADER),(b"\\xff"*8,F.FRAME_LENGTH_OVERFLOW),
                    (bytes(7)+b"\\1",F.TRUNCATED_PAYLOAD),(bytes(9),F.TRAILING_DATA)):
    if f.decode_frame(data=data) is not reason:
        raise SystemExit("classification")
f.subcursor=lambda **kw: CursorFailure.INSUFFICIENT_INPUT
try:
    f.decode_frame(data=bytes(8))
except RuntimeError:
    pass
else:
    raise SystemExit("defect")
"""
    subprocess.run(
        [sys.executable, "-IBO", "-c", program, str(ROOT / "src")], check=True, timeout=10
    )
