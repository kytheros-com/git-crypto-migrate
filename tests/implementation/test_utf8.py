"""UTF-8 context, fault, resource and runtime contract controls."""

import subprocess
import sys
from collections import Counter
from dataclasses import FrozenInstanceError
from types import SimpleNamespace
from typing import Any
from unittest.mock import Mock

import pytest

from git_crypto_migrate.primitives import cursor
from git_crypto_migrate.primitives import utf8 as api
from git_crypto_migrate.types import dimensions
from git_crypto_migrate.types.arithmetic import ArithmeticFailure
from git_crypto_migrate.types.base64_codec import Base64Failure
from git_crypto_migrate.types.cursor import CursorFailure, Split, Taken
from git_crypto_migrate.types.dimensions import ByteLength
from git_crypto_migrate.types.encoding import DecodeFailure
from git_crypto_migrate.types.framing import FrameFailure, ReadFrame
from git_crypto_migrate.types.reader import ReadU64
from git_crypto_migrate.types.u64 import U64
from git_crypto_migrate.types.utf8 import ScalarCount
from git_crypto_migrate.types.utf8 import Utf8Failure as F

from ..qualification.cursor_signatures import Case
from ..qualification.dimensional_roles import ROLES
from ..qualification.encoding_oracles import scalar_bytes
from ..qualification.encoding_vectors import UTF8, UTF8_ERRORS
from ..qualification.math_vectors import M
from ..qualification.utf8_cases import spelling
from ..qualification.utf8_signatures import CALLS, required
from .mypy_control import ROOT


def length(n: int) -> ByteLength:
    return ByteLength(magnitude=U64(value=n))


def count(n: int) -> ScalarCount:
    return ScalarCount(magnitude=U64(value=n))


def wire(text: str) -> bytes:
    return b"".join(scalar_bytes(ord(c)) for c in text)


def pair(text: str, data: bytes):
    for delta in (0, 1):
        encoded = api.encode_utf8(text=text, limit=length(len(data) + delta))
        assert type(encoded) is bytes and encoded == data
        decoded = api.decode_utf8(data=data, limit=count(len(text) + delta))
        assert type(decoded) is str and decoded == text
    if text:
        assert api.encode_utf8(text=text, limit=length(len(data) - 1)) is F.LIMIT_EXCEEDED
        assert api.decode_utf8(data=data, limit=count(len(text) - 1)) is F.LIMIT_EXCEEDED


def test_literals():
    for text, data in UTF8:
        pair(text, data)


def test_context():
    mixed = "A\0\u0080\u07ff\u0800\ud7ff\ue000\uffff\U00010000\U0010ffff"
    for text in (
        mixed,
        mixed[::-1],
        mixed * 3,
        "\ufeffa\ufeffb\ufeff",
        "\ufeff\ufeff",
        "é/e\u0301",
        "\u0378\ufdd0\ufffe\U0001ffff",
        "\u0100a\U0001f42c",
    ):
        pair(text, wire(text))
    for invalid in ("\ud800", "\udfff", "\ud800\udc00", "\udfff\ud800", "\ud800X\udfff"):
        for prefix, suffix in ((mixed, ""), ("", mixed), (mixed, mixed)):
            pair(prefix + "A" + suffix, wire(prefix + "A" + suffix))
            assert (
                api.encode_utf8(text=prefix + invalid + suffix, limit=length(M))
                is F.NON_SCALAR_TEXT
            )


def reject(good: bytes, bad: bytes, reason: F):
    for left, right in ((b"", b""), (b"A\0", b""), (b"", b"Z")):
        assert type(api.decode_utf8(data=left + good + right, limit=count(M))) is str
        expected = F.INVALID_CONTINUATION if right and reason is F.TRUNCATED_SEQUENCE else reason
        assert api.decode_utf8(data=left + bad + right, limit=count(M)) is expected


def test_invalid():
    reasons = {
        "over2": F.INVALID_LEAD,
        "over3": F.OVERLONG,
        "over4": F.OVERLONG,
        "continuation": F.INVALID_LEAD,
        "lead": F.INVALID_LEAD,
        "broken": F.INVALID_CONTINUATION,
        "high": F.ENCODED_SURROGATE,
        "low": F.ENCODED_SURROGATE,
        "above": F.OUT_OF_RANGE,
    }
    for key, good, bad in UTF8_ERRORS:
        reject(good, bad, reasons[key])
    for lead in (*range(128, 194), *range(245, 256)):
        reject(b"A", bytes([lead]), F.INVALID_LEAD)
    for width, ceiling in ((3, 2048), (4, 65536)):
        for n in (0, 1, 127, 128, ceiling // 2, ceiling - 2, ceiling - 1):
            reject(scalar_bytes(n), spelling(n, width), F.OVERLONG)
    for n in (0x110000, 0x110001, 0x120000, 0x13FFFF):
        reject(scalar_bytes(0x10FFFF), spelling(n, 4), F.OUT_OF_RANGE)
    for n in (128, 1024, 2047, 2048, 0x5555, 0xD7FF, 0xE000, 0xFFFF, 65536, 0x80000, 0x10FFFF):
        good = scalar_bytes(n)
        for i in range(1, len(good)):
            reject(good, good[:i], F.TRUNCATED_SEQUENCE)
            for wrong in (0, 65, 127, 192, 224, 255):
                reject(good, good[:i] + bytes([wrong]) + good[i + 1 :], F.INVALID_CONTINUATION)


def test_preflight(monkeypatch: pytest.MonkeyPatch):
    enc = Mock(wraps=api.utf_8_encode)
    dec = Mock(wraps=api.utf_8_decode)
    monkeypatch.setattr(api, "utf_8_encode", enc)
    monkeypatch.setattr(api, "utf_8_decode", dec)
    text = "\ufeff" * 128
    data = wire(text)
    for suffix, reason in (("", F.LIMIT_EXCEEDED), ("\ud800", F.NON_SCALAR_TEXT)):
        assert api.encode_utf8(text=text, limit=length(len(data))) == data
        enc.assert_called_once_with(text, "strict")
        enc.reset_mock()
        assert api.encode_utf8(text=text + suffix, limit=length(0)) is reason
        enc.assert_not_called()
    for tail, reason in (
        (b"", F.LIMIT_EXCEEDED),
        (b"\xff", F.INVALID_LEAD),
        (b"\xe0", F.TRUNCATED_SEQUENCE),
    ):
        assert api.decode_utf8(data=data, limit=count(128)) == text
        dec.assert_called_once_with(data, None, True)
        dec.reset_mock()
        assert api.decode_utf8(data=data + tail, limit=count(0)) is reason
        dec.assert_not_called()


def test_encoder_capacity(monkeypatch: pytest.MonkeyPatch):
    # Use small host ceilings to isolate logical output from uncached writer size.
    for text, capacity in (("A", 1), ("aé", 4), ("a\u0100", 6), ("a\u0800", 6), ("a\U00010000", 8)):
        data = wire(text)
        monkeypatch.setattr(api, "_BYTES_MAX", capacity)
        assert api.encode_utf8(text=text, limit=length(len(data))) == data
        monkeypatch.setattr(api, "_BYTES_MAX", capacity - 1)
        assert api.encode_utf8(text=text, limit=length(0)) is F.HOST_SIZE_EXCEEDED


def test_decoder_capacity(monkeypatch: pytest.MonkeyPatch):
    # Independent compact object sizes for the accepted CPython GIL build.
    assert sys.getsizeof("") == 41 and sys.getsizeof(b"") == 33
    for text, unit in (("AA", 1), ("aé", 1), ("a\u0100", 2), ("a\U00010000", 4)):
        data = wire(text)
        storage = (40 if text.isascii() else 56) + unit * (len(text) + 1)
        capacity = max(56 + len(data), storage)
        monkeypatch.setattr(api, "sys", SimpleNamespace(maxsize=capacity))
        assert api.decode_utf8(data=data, limit=count(2)) == text
        monkeypatch.setattr(api, "sys", SimpleNamespace(maxsize=capacity - 1))
        assert api.decode_utf8(data=data, limit=count(0)) is F.HOST_SIZE_EXCEEDED


def test_overflow(monkeypatch: pytest.MonkeyPatch):
    # Seed only the accumulated prefix to exercise real checked arithmetic.
    widths = api._WIDTHS
    for n in (0, 128, 2048, 65536):
        text = chr(n)
        width = len(scalar_bytes(n))
        monkeypatch.setattr(api, "_WIDTHS", widths)
        assert api.encode_utf8(text=text, limit=length(width)) == scalar_bytes(n)
        for delta in (-1, 0, 1):
            monkeypatch.setattr(api, "_WIDTHS", (length(M - width + delta), *widths[1:]))
            expected = F.LENGTH_OVERFLOW if delta > 0 else F.HOST_SIZE_EXCEEDED
            assert api.encode_utf8(text=text, limit=length(M)) is expected
    monkeypatch.setattr(api, "_WIDTHS", widths)
    assert api.encode_utf8(text="A", limit=length(1)) == b"A"
    monkeypatch.setattr(api, "add_lengths", Mock(return_value=ArithmeticFailure.UNDERFLOW))
    with pytest.raises(RuntimeError, match="length failure"):
        api.encode_utf8(text="A", limit=length(1))


@pytest.mark.parametrize("encoding", [True, False])
def test_faults(monkeypatch: pytest.MonkeyPatch, encoding: bool):
    stage = "utf_8_encode" if encoding else "utf_8_decode"

    def run():
        if encoding:
            return api.encode_utf8(text="A", limit=length(1))
        return api.decode_utf8(data=b"A", limit=count(1))

    expected = b"A" if encoding else "A"
    mock = Mock(wraps=getattr(api, stage))
    monkeypatch.setattr(api, stage, mock)
    for bad in ((expected, 0), (expected, True), (expected * 2, 1), (None, 1)):
        assert run() == expected
        with monkeypatch.context() as patch:
            patch.setattr(api, stage, Mock(return_value=bad))
            with pytest.raises(RuntimeError, match="inconsistent"):
                run()
    assert run() == expected
    error = MemoryError()
    mock.side_effect = error
    with pytest.raises(MemoryError) as failure:
        run()
    assert failure.value is error
    mock.side_effect = None
    assert run() == expected
    rejection = (
        UnicodeEncodeError("utf-8", "A", 0, 1, "injected")
        if encoding
        else UnicodeDecodeError("utf-8", b"A", 0, 1, "injected")
    )
    mock.side_effect = rejection
    with pytest.raises(RuntimeError, match="rejected") as defect:
        run()
    assert defect.value.__cause__ is rejection


def test_dimension():
    n = count(M)
    assert type(n) is ScalarCount and n.magnitude.value == M
    assert not hasattr(n, "__dict__") and n != length(M)
    with pytest.raises(FrozenInstanceError):
        setattr(n, "magnitude", U64(value=0))
    with pytest.raises(ValueError):
        count(M + 1)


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
        "Base64Failure": Base64Failure.INVALID_LENGTH,
        "ScalarCount": count(0),
        "Utf8Failure": F.INVALID_LEAD,
        "DecodeFailure": DecodeFailure.WIDTH,
        "ArithmeticFailure": ArithmeticFailure.OVERFLOW,
        **{role: getattr(dimensions, role)(magnitude=zero) for role in ROLES},
    }
    observed: Counter[Case] = Counter()
    for fn, params in CALLS.items():
        op = getattr(api, fn)
        good = {key: values[role] for key, role in params.items()}
        result_type = {"encode_utf8": bytes, "decode_utf8": str, "ScalarCount": ScalarCount}[fn]
        assert type(op(**good)) is result_type
        with pytest.raises(TypeError):
            op(*good.values())
        for key, role in params.items():
            cls = type(values[role])
            derived = type(
                "Derived",
                (cls,),
                {"__len__": trap, "value": property(trap), "magnitude": property(trap)},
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
                assert type(op(**good)) is result_type
                with pytest.raises(TypeError, match="expected exact"):
                    op(**{**good, key: bad})
                if name in values:
                    observed[fn, key, role, name] += 1
    assert observed == required()


def test_optimized():
    program = r"""
import sys
sys.path.insert(0,sys.argv[1])
from git_crypto_migrate.primitives import utf8 as api
from git_crypto_migrate.types.utf8 import ScalarCount,Utf8Failure as F
from git_crypto_migrate.types.u64 import U64
from git_crypto_migrate.types.dimensions import ByteLength
one=ScalarCount(magnitude=U64(value=1))
three=ByteLength(magnitude=U64(value=3))
bom=b"\xef\xbb\xbf"
if __debug__ or api.encode_utf8(text="\ufeff",limit=three)!=bom or api.decode_utf8(data=bom,limit=one)!="\ufeff":
    raise SystemExit("control")
if api.encode_utf8(text="\ud800",limit=three) is not F.NON_SCALAR_TEXT:
    raise SystemExit("surrogate")
if api.decode_utf8(data=b"\xe0\x80\x80",limit=one) is not F.OVERLONG:
    raise SystemExit("overlong")
if api.decode_utf8(data=b"ab",limit=one) is not F.LIMIT_EXCEEDED:
    raise SystemExit("allowance")
try:
    api.decode_utf8(data=bom,limit=three)
except TypeError:
    pass
else:
    raise SystemExit("dimension")
api.utf_8_decode=lambda *args: ("",3)
try:
    api.decode_utf8(data=bom,limit=one)
except RuntimeError:
    pass
else:
    raise SystemExit("consistency")
"""
    subprocess.run(
        [sys.executable, "-IBO", "-c", program, str(ROOT / "src")], check=True, timeout=10
    )
