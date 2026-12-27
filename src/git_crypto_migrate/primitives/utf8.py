"""Strict whole-value UTF-8. No field grammar, BOM handling or normalization."""

import sys
from codecs import utf_8_decode, utf_8_encode

from ..types.arithmetic import ArithmeticFailure
from ..types.dimensions import ByteLength
from ..types.u64 import U64
from ..types.utf8 import DecodeFailure, EncodeFailure, ScalarCount
from ..types.utf8 import Utf8Failure as F
from .arithmetic import add_lengths

_WIDTHS = tuple(ByteLength(magnitude=U64(value=n)) for n in range(5))
_MAX = ByteLength(magnitude=U64(value=18446744073709551615))
_BYTES_MAX = sys.maxsize - sys.getsizeof(b"")
# Reviewed CPython compact Unicode layouts, excluding the terminator.
_COMPACT_HEADER = sys.getsizeof(chr(0x10000)) - 8
_ASCII_HEADER = sys.getsizeof("") - 1


def encode_utf8(*, text: str, limit: ByteLength) -> bytes | EncodeFailure:
    """Bound the actual UTF-8 output and the potentially larger host writer."""
    if type(text) is not str or type(limit) is not ByteLength:
        raise TypeError("expected exact str and ByteLength")
    size = _WIDTHS[0]
    largest = 0
    for char in text:
        point = ord(char)
        if 0xD800 <= point <= 0xDFFF:
            return F.NON_SCALAR_TEXT
        width = 1 if point < 128 else 2 if point < 2048 else 3 if point < 65536 else 4
        total = add_lengths(left=size, right=_WIDTHS[width], limit=_MAX)
        if total is ArithmeticFailure.OVERFLOW:
            return F.LENGTH_OVERFLOW
        if isinstance(total, ArithmeticFailure):
            raise RuntimeError("impossible UTF-8 length failure")
        size = total
        largest = max(largest, point)
    # Even U+0100 can select a three-byte-per-character encoder buffer.
    reserve = 1 if largest < 128 else 2 if largest < 256 else 3 if largest < 65536 else 4
    if size.magnitude.value > _BYTES_MAX or len(text) > _BYTES_MAX // reserve:
        return F.HOST_SIZE_EXCEEDED
    if size.magnitude.value > limit.magnitude.value:
        return F.LIMIT_EXCEEDED
    try:
        output, consumed = utf_8_encode(text, "strict")
    except UnicodeEncodeError as exc:
        raise RuntimeError("encoder rejected scalar text") from exc
    if (
        type(output) is not bytes
        or type(consumed) is not int
        or consumed != len(text)
        or len(output) != size.magnitude.value
    ):
        raise RuntimeError("inconsistent UTF-8 encoder result")
    return output


def _measure(data: bytes) -> ScalarCount | DecodeFailure:
    """Validate prefix ranges and count complete sequences without decoding values."""
    count = 0
    pending = 0
    lead = 0
    widest = 0
    for octet in data:
        if pending:
            if not 0x80 <= octet <= 0xBF:
                return F.INVALID_CONTINUATION
            if (lead == 0xE0 and octet < 0xA0) or (lead == 0xF0 and octet < 0x90):
                return F.OVERLONG
            if lead == 0xED and octet >= 0xA0:
                return F.ENCODED_SURROGATE
            if lead == 0xF4 and octet >= 0x90:
                return F.OUT_OF_RANGE
            lead = 0  # Only the first continuation has lead-specific restrictions.
            pending -= 1
        elif octet >= 0x80:
            if not 0xC2 <= octet <= 0xF4:
                return F.INVALID_LEAD
            lead = octet
            widest = max(widest, lead)
            pending = 1 if lead < 0xE0 else 2 if lead < 0xF0 else 3
        if not pending:
            # At most one increment per input octet, bounded by len(data).
            count += 1
    if pending:
        return F.TRUNCATED_SEQUENCE

    # CPython checks the input extent even before its ASCII fast path.
    unit = 1 if widest < 0xC4 else 2 if widest < 0xF0 else 4
    header = _COMPACT_HEADER if widest else _ASCII_HEADER
    if len(data) > sys.maxsize - _COMPACT_HEADER or count > (sys.maxsize - header) // unit - 1:
        return F.HOST_SIZE_EXCEEDED
    return ScalarCount(magnitude=U64(value=count))


def decode_utf8(*, data: bytes, limit: ScalarCount) -> str | DecodeFailure:
    """Limit the number of output scalars, independently of wire and host size."""
    if type(data) is not bytes or type(limit) is not ScalarCount:
        raise TypeError("expected exact bytes and ScalarCount")
    count = _measure(data)
    if isinstance(count, F):
        return count
    if count.magnitude.value > limit.magnitude.value:
        return F.LIMIT_EXCEEDED
    try:
        # Default strict handler, final=True. No buffered incomplete suffix.
        output, consumed = utf_8_decode(data, None, True)
    except UnicodeDecodeError as exc:
        raise RuntimeError("decoder rejected validated UTF-8") from exc
    if (
        type(output) is not str
        or type(consumed) is not int
        or consumed != len(data)
        or len(output) != count.magnitude.value
    ):
        raise RuntimeError("inconsistent UTF-8 decoder result")
    return output
