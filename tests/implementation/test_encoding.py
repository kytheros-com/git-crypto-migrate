"""Phase 1A §3 exact scalars against Phase 1B.2 positional evidence."""

import subprocess
import sys
from typing import Any
from unittest.mock import Mock

import pytest
from hypothesis import given
from hypothesis import strategies as st

from git_crypto_migrate.primitives import encoding as codec
from git_crypto_migrate.types import dimensions
from git_crypto_migrate.types.encoding import DecodeFailure
from git_crypto_migrate.types.u64 import U64

from ..qualification import encoding_vectors as v
from ..qualification.dimensional_roles import ROLES
from ..qualification.encoding_oracles import decimal, positional, word
from ..qualification.math_vectors import POWERS, M
from .mypy_control import ROOT


def check_decimal(text: str, n: int):
    assert decimal(text) == n
    decoded = codec.decode_decimal(text=text)
    assert type(decoded) is U64 and decoded.value == n
    encoded = codec.encode_decimal(value=U64(value=n))
    assert type(encoded) is str and encoded == text


def check_binary(data: bytes, n: int):
    assert len(data) == 8 and positional(data, 256) == n
    decoded = codec.decode_binary(data=data)
    assert type(decoded) is U64 and decoded.value == n
    encoded = codec.encode_binary(value=U64(value=n))
    assert type(encoded) is bytes and encoded == data


def test_literals():
    for text, n in v.DECIMALS:
        check_decimal(text, n)
    for n, data in v.WORDS:
        check_binary(data, n)


def check_number(n: int):
    # Generate decimal digits by repeated division independently of str(int).
    digits = []
    remaining = n
    while True:
        remaining, digit = divmod(remaining, 10)
        digits.append(chr(48 + digit))
        if not remaining:
            break
    check_decimal("".join(reversed(digits)), n)
    check_binary(word(n), n)


def test_boundaries():
    numbers = {n for n in POWERS if 0 <= n <= M}
    numbers.update(10**k + d for k in range(20) for d in (-1, 0, 1))
    numbers.add(M - 1)
    assert len(numbers) == 247
    for n in sorted(numbers):
        check_number(n)
    for bit in range(64):
        data = bytearray(8)
        data[7 - bit // 8] = 1 << (bit % 8)
        check_binary(bytes(data), 1 << bit)


@given(st.integers(0, M))
def test_generated(n: int):
    check_number(n)


def test_small_decimals():
    # Phase 1B.2 pairs all first thousand spellings with a prepended zero.
    for n in range(1000):
        text = str(n)
        check_decimal(text, n)
        assert codec.decode_decimal(text="0" + text) is DecodeFailure.MALFORMED


def test_decimal_failures():
    failures = {
        "width": DecodeFailure.WIDTH,
        "lexical": DecodeFailure.MALFORMED,
        "overflow": DecodeFailure.OVERFLOW,
    }
    for _, good, bad in v.DECIMAL_ERRORS:
        n = decimal(good)
        assert type(n) is int
        check_decimal(good, n)
        reason = decimal(bad)
        assert isinstance(reason, str)
        assert codec.decode_decimal(text=bad) is failures[reason]
    for c in ("_", ",", "\r", "\u00a0", "２", "²", "\ud800"):
        check_decimal("12", 12)
        assert codec.decode_decimal(text="1" + c + "2") is DecodeFailure.MALFORMED
    check_decimal("18446744073709551615", M)
    assert codec.decode_decimal(text="9" * 20) is DecodeFailure.OVERFLOW


def test_width_before_conversion(monkeypatch: pytest.MonkeyPatch):
    convert = Mock(wraps=int)
    monkeypatch.setattr(codec, "int", convert, raising=False)
    check_decimal("10000000000000000000", 10**19)
    convert.assert_called_once()
    for text in ("1" * 21, "1" * 5000, "x" * 5000):
        convert.reset_mock()
        check_decimal("1", 1)
        convert.assert_called_once()
        convert.reset_mock()
        assert codec.decode_decimal(text=text) is DecodeFailure.WIDTH
        convert.assert_not_called()


def test_exhaustion(monkeypatch: pytest.MonkeyPatch):
    check_decimal("1", 1)
    monkeypatch.setattr(codec, "int", Mock(side_effect=MemoryError), raising=False)
    with pytest.raises(MemoryError):
        codec.decode_decimal(text="1")


def test_binary_width():
    for length in (*range(8), 9, 16):
        check_binary(v.ZERO, 0)
        assert codec.decode_binary(data=bytes(length)) is DecodeFailure.WIDTH


def trap(*args: object) -> Any:
    raise AssertionError("implicit conversion or subclass access")


class Impostor:
    __int__ = __index__ = __bytes__ = __str__ = __len__ = trap
    value = property(trap)


def test_types():
    zero = U64(value=0)
    derived = type("Derived", (U64,), {"value": property(trap)})
    wrong: list[Any] = [
        None,
        False,
        0,
        0.0,
        bytearray(8),
        memoryview(v.ZERO),
        Impostor(),
        type("Text", (str,), {"__len__": trap})("0"),
        type("Data", (bytes,), {"__len__": trap})(v.ZERO),
        object.__new__(derived),
        *(getattr(dimensions, name)(magnitude=zero) for name in ROLES),
    ]
    wrong.extend((zero, "0", v.ZERO))
    for bad in wrong:
        if type(bad) is not U64:
            check_decimal("0", 0)
            with pytest.raises(TypeError):
                codec.encode_decimal(value=bad)
            check_binary(v.ZERO, 0)
            with pytest.raises(TypeError):
                codec.encode_binary(value=bad)
        if type(bad) is not str:
            check_decimal("0", 0)
            with pytest.raises(TypeError):
                codec.decode_decimal(text=bad)
        if type(bad) is not bytes:
            check_binary(v.ZERO, 0)
            with pytest.raises(TypeError):
                codec.decode_binary(data=bad)


def test_optimized():
    program = """
import sys
sys.path.insert(0, sys.argv[1])
from git_crypto_migrate.primitives import encoding as c
from git_crypto_migrate.types.encoding import DecodeFailure as F
from git_crypto_migrate.types.u64 import U64
zero = U64(value=0)
if __debug__ or c.encode_decimal(value=zero) != "0" or c.encode_binary(value=zero) != bytes(8):
    raise SystemExit("encoding control")
if c.decode_decimal(text="0") != zero or c.decode_binary(data=bytes(8)) != zero:
    raise SystemExit("decoding control")
for text, reason in (("01", F.MALFORMED), ("9"*20, F.OVERFLOW), ("1"*5000, F.WIDTH)):
    if c.decode_decimal(text=text) is not reason:
        raise SystemExit("decimal rejection")
if c.decode_binary(data=bytes(9)) is not F.WIDTH:
    raise SystemExit("binary rejection")
for fn, key in ((c.encode_decimal,"value"), (c.encode_binary,"value"),
                (c.decode_decimal,"text"), (c.decode_binary,"data")):
    try:
        fn(**{key: 0})
    except TypeError:
        continue
    raise SystemExit("type rejection")
"""
    subprocess.run(
        [sys.executable, "-IBO", "-c", program, str(ROOT / "src")], check=True, timeout=10
    )
