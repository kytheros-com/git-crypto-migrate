"""AF-003 Base64 controls against independent bit and spelling relations."""

import binascii
import subprocess
import sys
from collections import Counter
from typing import Any
from unittest.mock import Mock

import pytest
from hypothesis import given
from hypothesis import strategies as st

from git_crypto_migrate.primitives import base64_codec as api
from git_crypto_migrate.primitives import cursor
from git_crypto_migrate.types import dimensions
from git_crypto_migrate.types.arithmetic import ArithmeticFailure
from git_crypto_migrate.types.base64_codec import Base64Failure as F
from git_crypto_migrate.types.cursor import CursorFailure, Split, Taken
from git_crypto_migrate.types.dimensions import ByteLength
from git_crypto_migrate.types.encoding import DecodeFailure
from git_crypto_migrate.types.framing import FrameFailure, ReadFrame
from git_crypto_migrate.types.reader import ReadU64
from git_crypto_migrate.types.u64 import U64

from ..qualification import base64_cases as v
from ..qualification.base64_signatures import CALLS, required
from ..qualification.cursor_signatures import Case
from ..qualification.dimensional_roles import ROLES
from ..qualification.encoding_oracles import ALPHABET, sextets
from ..qualification.encoding_vectors import BASE64, BASE64_ERRORS
from ..qualification.math_vectors import H, M
from .mypy_control import ROOT


def length(n: int) -> ByteLength:
    return ByteLength(magnitude=U64(value=n))


def pair(raw: bytes, text: str):
    n, m = len(raw), len(text)
    encoded = api.encode_base64(data=raw, limit=length(m))
    assert type(encoded) is str and len(encoded) == m and encoded == text
    decoded = api.decode_base64(text=text, limit=length(n))
    assert type(decoded) is bytes and len(decoded) == n and decoded == raw
    if raw:
        assert api.encode_base64(data=raw, limit=length(m - 1)) is F.LIMIT_EXCEEDED
        assert api.decode_base64(text=text, limit=length(n - 1)) is F.LIMIT_EXCEEDED


def test_short():
    seen: Counter[bytes] = Counter()
    aliases: Counter[int] = Counter()
    for raw, text, others in v.short_groups():
        pair(raw, text)
        seen[raw] += 1
        limit = length(len(raw))
        exercised = [text]
        for other in others:
            assert api.decode_base64(text=other, limit=limit) is F.NONZERO_PAD_BITS
            aliases[len(raw)] += 1
            exercised.append(other)
        v.reconcile_group(raw, tuple(exercised))
    v.reconcile_short(seen, aliases)


def test_literals():
    for raw, text in BASE64:
        pair(raw, text)
    for _, good, bad in BASE64_ERRORS:
        pair(v.unpack(good), good)
        reason = v.classify(bad)
        assert isinstance(reason, str)
        assert api.decode_base64(text=bad, limit=length(M)) is F[reason]


@given(st.binary(max_size=512))
def test_generated(raw: bytes):
    text = sextets(raw)
    pair(raw, text)
    assert api.encode_base64(data=raw, limit=length(len(text) + 1)) == text
    assert api.decode_base64(text=text, limit=length(len(raw) + 1)) == raw


def test_alphabet():
    for index in range(4):
        for symbol in ALPHABET:
            text = "A" * index + symbol + "A" * (3 - index)
            pair(v.unpack(text), text)
    for bit in range(24):
        raw = bytearray(3)
        raw[2 - bit // 8] = 1 << (bit % 8)
        pair(bytes(raw), sextets(bytes(raw)))


def test_ascii():
    counts: Counter[str] = Counter()
    seen: Counter[tuple[str, int, int]] = Counter()
    for good, index, code, text in v.substitutions():
        pair(v.unpack(good), good)
        answer = v.classify(text)
        if isinstance(answer, bytes):
            pair(answer, text)
            counts["valid"] += 1
        else:
            assert api.decode_base64(text=text, limit=length(M)) is F[answer]
            counts[answer] += 1
        seen[good, index, code] += 1
    assert seen == Counter(
        (text, i, c) for text in ("Zg==", "/wA=", "+///") for i in range(4) for c in range(128)
    )
    assert counts == {
        "valid": 552,
        "INVALID_ALPHABET": 756,
        "INVALID_PADDING": 71,
        "NONZERO_PAD_BITS": 157,
    }


def test_precedence():
    cases = {
        F.INVALID_ALPHABET: (
            "Zg==\x00",
            "Zm9v\ud800",
            "\udfff",
            "Zg==\u00a0",
            "＋///",
            "=_!",
            "Zm9v\r\n",
            "Zg==!=== ",
        ),
        F.INVALID_LENGTH: ("A", "AA", "AAA", "Zg===", "Zg====", "Zg=====", "=AA"),
        F.INVALID_PADDING: (
            "====",
            "===A",
            "A===",
            "Zg==AAAA",
            "Zm9v====",
            "AA=A",
            "=AAA",
            "AA=AA=AA",
        ),
        F.NONZERO_PAD_BITS: ("Zh==", "Zm9=", "Zm9vZh==", "Zm9vZm9="),
    }
    for reason, items in cases.items():
        for bad in items:
            pair(b"foo", "Zm9v")
            assert v.classify(bad) == reason.name
            for bound in (0, M):
                assert api.decode_base64(text=bad, limit=length(bound)) is reason


def test_sizes():
    assert sys.maxsize == H
    assert sys.getsizeof("") == 41 and sys.getsizeof(b"") == 33
    for cap in (H, M, H - 41, H - 33, 16):
        for capacity in range(cap - 3, cap + 1):
            last = 3 * (capacity // 4)
            for n in range(last - 2, last + 4):
                expected = 4 * ((n + 2) // 3)
                assert (expected <= capacity) == (n <= last)
                actual = api._encoded_length(length(n))
                if expected > M:
                    assert actual is F.LENGTH_OVERFLOW
                else:
                    assert actual == length(expected)
    for m in (4, 8, 12, H - 35, H - 31, H - 3, M - 3):
        assert m % 4 == 0
        for p in range(3):
            answer = api._decoded_length(length(m), p)
            if m > H - 33:
                assert answer is F.HOST_SIZE_EXCEEDED
            else:
                assert answer == length(3 * (m // 4) - p)
    for n in (M - 1, M):
        assert api._encoded_length(length(n)) is F.LENGTH_OVERFLOW
    with pytest.raises(ValueError):
        length(M + 1)


def test_symbolic(monkeypatch: pytest.MonkeyPatch):
    # Only the observed size changes. Stop before any materialization.
    measured = Mock(return_value=1)
    monkeypatch.setattr(api, "len", measured, raising=False)
    encode = Mock(wraps=api.b64encode)
    monkeypatch.setattr(api, "b64encode", encode)
    host = 3 * ((H - 41) // 4)
    maximum = 3 * (M // 4)
    for n in (
        host - 1,
        host,
        host + 1,
        3 * (H // 4),
        maximum - 1,
        maximum,
        maximum + 1,
        H - 1,
        H,
        H + 1,
        M - 1,
        M,
    ):
        measured.side_effect = len
        assert api.encode_base64(data=b"f", limit=length(4)) == "Zg=="
        encode.reset_mock()
        measured.side_effect = None
        measured.return_value = n
        expected = (
            F.LENGTH_OVERFLOW
            if n > maximum
            else F.HOST_SIZE_EXCEEDED
            if n > host
            else F.LIMIT_EXCEEDED
        )
        assert api.encode_base64(data=b"x", limit=length(0)) is expected
        encode.assert_not_called()


def test_preflight(monkeypatch: pytest.MonkeyPatch):
    encode = Mock(wraps=api.b64encode)
    decode = Mock(wraps=api.b64decode)
    monkeypatch.setattr(api, "b64encode", encode)
    monkeypatch.setattr(api, "b64decode", decode)
    for text, reason in (
        ("Zg==", F.LIMIT_EXCEEDED),
        ("AAA", F.INVALID_LENGTH),
        ("A===", F.INVALID_PADDING),
        ("Zh==", F.NONZERO_PAD_BITS),
        ("!xxx", F.INVALID_ALPHABET),
    ):
        assert api.decode_base64(text="Zg==", limit=length(1)) == b"f"
        decode.assert_called_once_with(b"Zg==", validate=True)
        encode.assert_called_once_with(b"f")
        encode.reset_mock()
        decode.reset_mock()
        assert api.decode_base64(text=text, limit=length(0)) is reason
        decode.assert_not_called()
        encode.assert_not_called()
    assert api.decode_base64(text="Zg==", limit=length(1)) == b"f"
    decode.reset_mock()
    encode.reset_mock()
    monkeypatch.setattr(api, "_BYTES_MAX", 3)
    assert api.decode_base64(text="Zg==", limit=length(0)) is F.HOST_SIZE_EXCEEDED
    decode.assert_not_called()
    encode.assert_not_called()


@pytest.mark.parametrize(
    ("stage", "call"), [("b64encode", "encode"), ("b64decode", "decode"), ("b64encode", "decode")]
)
def test_exhaustion(monkeypatch: pytest.MonkeyPatch, stage: str, call: str):
    def run():
        if call == "encode":
            return api.encode_base64(data=b"f", limit=length(4))
        return api.decode_base64(text="Zg==", limit=length(1))

    assert run() == ("Zg==" if call == "encode" else b"f")
    error = MemoryError()
    monkeypatch.setattr(api, stage, Mock(side_effect=error))
    if stage == "b64decode":
        monkeypatch.setattr(api, "b64encode", Mock(side_effect=AssertionError("late re-encoding")))
    with pytest.raises(MemoryError) as raised:
        run()
    assert raised.value is error


@pytest.mark.parametrize(
    ("stage", "bad", "message"),
    [
        ("b64decode", b"", "decoder output"),
        ("b64decode", bytearray(b"f"), "decoder output"),
        ("b64decode", b"g", "re-encoding mismatch"),
        ("b64encode", b"Zg=", "encoder output"),
        ("b64encode", b"Zw==", "re-encoding mismatch"),
        ("b64encode", b"Zh==", "re-encoding mismatch"),
        ("subtract_u64", ArithmeticFailure.UNDERFLOW, "length arithmetic"),
    ],
)
def test_impossible(monkeypatch: pytest.MonkeyPatch, stage: str, bad: object, message: str):
    pair(b"f", "Zg==")
    monkeypatch.setattr(api, stage, Mock(return_value=bad))
    with pytest.raises(RuntimeError, match=message):
        api.decode_base64(text="Zg==", limit=length(1))


@pytest.mark.parametrize("stage", ["b64encode", "b64decode"])
def test_codec_rejection(monkeypatch: pytest.MonkeyPatch, stage: str):
    pair(b"f", "Zg==")
    rejection = binascii.Error("injected")
    monkeypatch.setattr(api, stage, Mock(side_effect=rejection))
    with pytest.raises(RuntimeError, match="rejected") as raised:
        api.decode_base64(text="Zg==", limit=length(1))
    assert raised.value.__cause__ is rejection


def test_encoder_defect(monkeypatch: pytest.MonkeyPatch):
    pair(b"f", "Zg==")
    monkeypatch.setattr(api, "b64encode", Mock(return_value=b"Zh=="))
    with pytest.raises(RuntimeError, match="noncanonical"):
        api.encode_base64(data=b"f", limit=length(4))


def trap(*args: object) -> Any:
    raise AssertionError("implicit coercion or subclass access")


class Hostile:
    __bytes__ = __index__ = __int__ = __len__ = trap
    magnitude = position = property(trap)


def test_types():
    zero = U64(value=0)
    c = cursor.complete(backing=bytes(8))
    values: dict[str, Any] = {
        "int": 0,
        "bool": False,
        "bytes": b"",
        "str": "",
        "bytearray": bytearray(),
        "memoryview": memoryview(b""),
        "U64": zero,
        "Cursor": c,
        "Taken": Taken(payload=b"", advanced=c),
        "Split": Split(child=c, parent=c),
        "ReadU64": ReadU64(value=zero, advanced=c),
        "ReadFrame": ReadFrame(payload=c, advanced=c),
        "CursorFailure": CursorFailure.INSUFFICIENT_INPUT,
        "FrameFailure": FrameFailure.TRUNCATED_HEADER,
        "Base64Failure": F.INVALID_LENGTH,
        "DecodeFailure": DecodeFailure.WIDTH,
        "ArithmeticFailure": ArithmeticFailure.OVERFLOW,
        **{role: getattr(dimensions, role)(magnitude=zero) for role in ROLES},
    }
    observed: Counter[Case] = Counter()
    for fn, params in CALLS.items():
        op = getattr(api, fn)
        good = {key: values[role] for key, role in params.items()}
        assert type(op(**good)) is (str if fn == "encode_base64" else bytes)
        with pytest.raises(TypeError):
            op(*good.values())
        for key, role in params.items():
            cls = type(values[role])
            derived = type(
                "Derived",
                (cls,),
                {"__len__": trap, "position": property(trap), "magnitude": property(trap)},
            )
            sub = derived(values[role]) if cls in (bytes, str) else object.__new__(derived)
            for name, bad in [
                *values.items(),
                ("derived", sub),
                ("hostile", Hostile()),
                ("none", None),
            ]:
                if role == name:
                    continue
                assert type(op(**good)) is (str if fn == "encode_base64" else bytes)
                with pytest.raises(TypeError, match="expected exact"):
                    op(**{**good, key: bad})
                if name in values:
                    observed[fn, key, role, name] += 1
    assert observed == required()


def test_allocation_control():
    # Isolate tracing from coverage and verify detection with an ASCII copy.
    program = """
import sys
import tracemalloc
sys.path.insert(0,sys.argv[1])
from git_crypto_migrate.primitives import base64_codec as api
from git_crypto_migrate.types.base64_codec import Base64Failure as F
from git_crypto_migrate.types.dimensions import ByteLength
from git_crypto_migrate.types.u64 import U64
n = 2**20
text = 'A'*n
data = bytes(n)
limit = ByteLength(magnitude=U64(value=0))
tracemalloc.start()
copy = text.encode('ascii')
if tracemalloc.get_traced_memory()[1] < n:
    raise SystemExit("allocation control")
del copy
for fn,kwargs in ((api.encode_base64,dict(data=data)),(api.decode_base64,dict(text=text))):
    tracemalloc.reset_peak()
    start=tracemalloc.get_traced_memory()[0]
    if fn(**kwargs,limit=limit) is not F.LIMIT_EXCEEDED:
        raise SystemExit("allowance")
    if tracemalloc.get_traced_memory()[1]-start >= n//2:
        raise SystemExit("premature representation")
"""
    subprocess.run(
        [sys.executable, "-IB", "-c", program, str(ROOT / "src")], check=True, timeout=10
    )


def test_optimized():
    program = """
import sys
sys.path.insert(0,sys.argv[1])
from git_crypto_migrate.primitives import base64_codec as api
from git_crypto_migrate.types.base64_codec import Base64Failure as F
from git_crypto_migrate.types.u64 import U64
from git_crypto_migrate.types.dimensions import ByteLength
def length(n):
    return ByteLength(magnitude=U64(value=n))
if __debug__ or api.encode_base64(data=b'f',limit=length(4))!='Zg==' or api.decode_base64(text='Zg==',limit=length(1))!=b'f':
    raise SystemExit("control")
for bad,reason in (("Zg=!",F.INVALID_ALPHABET),("Zg",F.INVALID_LENGTH),("=gAA",F.INVALID_PADDING),("Zh==",F.NONZERO_PAD_BITS)):
    if api.decode_base64(text=bad,limit=length(1)) is not reason:
        raise SystemExit("grammar")
if api.encode_base64(data=b'f',limit=length(3)) is not F.LIMIT_EXCEEDED or api.decode_base64(text='Zg==',limit=length(0)) is not F.LIMIT_EXCEEDED:
    raise SystemExit("limit")
try:
    api.encode_base64(data=bytearray(),limit=length(0))
except TypeError:
    pass
else:
    raise SystemExit("type")
api.b64encode=lambda data:b'Zw=='
try:
    api.decode_base64(text='Zg==',limit=length(1))
except RuntimeError:
    pass
else:
    raise SystemExit("canonicality")
"""
    subprocess.run(
        [sys.executable, "-IBO", "-c", program, str(ROOT / "src")], check=True, timeout=10
    )
