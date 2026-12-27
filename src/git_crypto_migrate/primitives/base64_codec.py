"""Canonical AF-003 Base64 with prospective output and host checks."""

import sys
from base64 import b64decode, b64encode
from binascii import Error
from typing import Literal

from ..types.arithmetic import ArithmeticFailure
from ..types.base64_codec import Base64Failure as F
from ..types.base64_codec import DecodeFailure, EncodeFailure, SyntaxFailure
from ..types.dimensions import ByteLength
from ..types.u64 import U64
from .arithmetic import add_u64, multiply_u64, subtract_u64

_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
_MAX = U64(value=18446744073709551615)
# CPython compact ASCII and bytes include a trailing NUL in the fixed cost.
_BYTES_MAX = sys.maxsize - sys.getsizeof(b"")
_ASCII_MAX = sys.maxsize - sys.getsizeof("")


def _checked(result: U64 | ArithmeticFailure) -> U64:
    if isinstance(result, ArithmeticFailure):
        raise RuntimeError("inconsistent Base64 length arithmetic")
    return result


def _encoded_length(size: ByteLength) -> ByteLength | Literal[F.LENGTH_OVERFLOW]:
    groups, tail = divmod(size.magnitude.value, 3)
    count = U64(value=groups)
    if tail:
        count = _checked(add_u64(left=count, right=U64(value=1), limit=_MAX))
    expanded = multiply_u64(left=count, right=U64(value=4), limit=_MAX)
    if expanded is ArithmeticFailure.OVERFLOW:
        return F.LENGTH_OVERFLOW
    return ByteLength(magnitude=_checked(expanded))


def _decoded_length(size: ByteLength, padding: int) -> ByteLength | Literal[F.HOST_SIZE_EXCEEDED]:
    # The decoder reserves three bytes per quartet before removing padding.
    groups = U64(value=size.magnitude.value // 4)
    reserved = ByteLength(
        magnitude=_checked(multiply_u64(left=groups, right=U64(value=3), limit=_MAX))
    )
    if size.magnitude.value > _BYTES_MAX or reserved.magnitude.value > _BYTES_MAX:
        return F.HOST_SIZE_EXCEEDED
    return ByteLength(
        magnitude=_checked(
            subtract_u64(left=reserved.magnitude, right=U64(value=padding), limit=_MAX)
        )
    )


def _padding(text: str) -> int | SyntaxFailure:
    if any(c != "=" and c not in _ALPHABET for c in text):
        return F.INVALID_ALPHABET
    if len(text) % 4:
        return F.INVALID_LENGTH
    first = text.find("=")
    if first < 0:
        return 0
    if first == len(text) - 1:
        padding, mask = 1, 3
    elif first == len(text) - 2 and text.endswith("=="):
        padding, mask = 2, 15
    else:
        return F.INVALID_PADDING
    if _ALPHABET.index(text[first - 1]) & mask:
        return F.NONZERO_PAD_BITS
    return padding


def _encode(data: bytes, expected: ByteLength) -> bytes:
    try:
        encoded = b64encode(data)
    except Error as exc:
        raise RuntimeError("encoder rejected checked Base64 size") from exc
    if (
        type(encoded) is not bytes
        or len(encoded) != expected.magnitude.value
        or not encoded.isascii()
    ):
        raise RuntimeError("inconsistent Base64 encoder output")
    return encoded


def encode_base64(*, data: bytes, limit: ByteLength) -> str | EncodeFailure:
    """Limit applies to the complete padded ASCII output in octets."""
    if type(data) is not bytes or type(limit) is not ByteLength:
        raise TypeError("expected exact bytes and ByteLength")
    size = _encoded_length(ByteLength(magnitude=U64(value=len(data))))
    if size is F.LENGTH_OVERFLOW:
        return size
    if size.magnitude.value > min(_BYTES_MAX, _ASCII_MAX):
        return F.HOST_SIZE_EXCEEDED
    if size.magnitude.value > limit.magnitude.value:
        return F.LIMIT_EXCEEDED
    text = _encode(data, size).decode("ascii")
    if _padding(text) != -len(data) % 3:
        raise RuntimeError("noncanonical Base64 encoder output")
    return text


def decode_base64(*, text: str, limit: ByteLength) -> bytes | DecodeFailure:
    """Validate complete spelling and capacity before materializing ASCII or output."""
    if type(text) is not str or type(limit) is not ByteLength:
        raise TypeError("expected exact str and ByteLength")
    padding = _padding(text)
    if isinstance(padding, F):
        return padding
    size = ByteLength(magnitude=U64(value=len(text)))
    decoded = _decoded_length(size, padding)
    if decoded is F.HOST_SIZE_EXCEEDED:
        return decoded
    if decoded.magnitude.value > limit.magnitude.value:
        return F.LIMIT_EXCEEDED
    ascii_data = text.encode("ascii")
    try:
        raw = b64decode(ascii_data, validate=True)
    except Error as exc:
        raise RuntimeError("strict decoder rejected validated Base64") from exc
    if type(raw) is not bytes or len(raw) != decoded.magnitude.value:
        raise RuntimeError("inconsistent Base64 decoder output")
    if _encode(raw, size) != ascii_data:
        raise RuntimeError("Base64 canonical re-encoding mismatch")
    return raw
