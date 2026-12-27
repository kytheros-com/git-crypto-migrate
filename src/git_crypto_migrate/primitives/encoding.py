"""Exact U64 scalars. Wrong argument types violate the API and raise TypeError."""

from typing import Literal

from ..types.encoding import DecodeFailure
from ..types.u64 import U64


def encode_decimal(*, value: U64) -> str:
    if type(value) is not U64:
        raise TypeError("expected exact U64")
    return str(value.value)


def decode_decimal(*, text: str) -> U64 | DecodeFailure:
    """Check width first, then whole-value ASCII grammar, then the U64 ceiling."""
    if type(text) is not str:
        raise TypeError("expected exact str")
    if len(text) > 20:
        return DecodeFailure.WIDTH
    if not text.isascii() or not text.isdecimal() or (len(text) > 1 and text[0] == "0"):
        return DecodeFailure.MALFORMED
    if len(text) == 20 and text > "18446744073709551615":
        return DecodeFailure.OVERFLOW
    return U64(value=int(text))


def encode_binary(*, value: U64) -> bytes:
    if type(value) is not U64:
        raise TypeError("expected exact U64")
    return value.value.to_bytes(8, "big", signed=False)


def decode_binary(*, data: bytes) -> U64 | Literal[DecodeFailure.WIDTH]:
    """Every eight-byte word represents exactly one unsigned value."""
    if type(data) is not bytes:
        raise TypeError("expected exact bytes")
    if len(data) != 8:
        return DecodeFailure.WIDTH
    return U64(value=int.from_bytes(data, "big", signed=False))
