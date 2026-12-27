"""Canonical materialized frames and bounded reads over immutable bytes."""

import sys
from typing import Literal

from ..types.arithmetic import ArithmeticFailure
from ..types.cursor import Cursor, CursorFailure
from ..types.dimensions import ByteLength
from ..types.framing import EncodeFailure, ExactFailure, FrameFailure, ReadFailure, ReadFrame
from ..types.u64 import U64
from .arithmetic import add_lengths, advance_offset
from .cursor import at_end, complete, subcursor
from .encoding import encode_binary
from .reader import read_u64

_HEADER = ByteLength(magnitude=U64(value=8))
_MAX = ByteLength(magnitude=U64(value=18446744073709551615))


def _size(payload: ByteLength) -> ByteLength | Literal[FrameFailure.FRAME_LENGTH_OVERFLOW]:
    size = add_lengths(left=_HEADER, right=payload, limit=_MAX)
    if size is ArithmeticFailure.OVERFLOW:
        return FrameFailure.FRAME_LENGTH_OVERFLOW
    if isinstance(size, ArithmeticFailure):
        raise RuntimeError("impossible full-domain frame length failure")
    return size


def encode_frame(*, payload: bytes, limit: ByteLength) -> bytes | EncodeFailure:
    """The inclusive allowance covers this entire output, including its header."""
    if type(payload) is not bytes or type(limit) is not ByteLength:
        raise TypeError("expected exact bytes and ByteLength")
    length = ByteLength(magnitude=U64(value=len(payload)))
    size = _size(length)
    if size is FrameFailure.FRAME_LENGTH_OVERFLOW:
        return size
    if size.magnitude.value > sys.maxsize:
        return FrameFailure.HOST_SIZE_EXCEEDED
    if size.magnitude.value > limit.magnitude.value:
        return FrameFailure.LIMIT_EXCEEDED
    return encode_binary(value=length.magnitude) + payload


def read_frame(*, cursor: Cursor) -> ReadFrame | ReadFailure:
    """Consume one frame, retaining the backing and any following bytes."""
    header = read_u64(cursor=cursor)
    if header is CursorFailure.INSUFFICIENT_INPUT:
        return FrameFailure.TRUNCATED_HEADER
    length = ByteLength(magnitude=header.value)
    if _size(length) is FrameFailure.FRAME_LENGTH_OVERFLOW:
        return FrameFailure.FRAME_LENGTH_OVERFLOW
    # Qualified advancement checks U64 overflow before the permitted extent.
    end = advance_offset(offset=header.advanced.position, length=length, limit=cursor.upper)
    if end is ArithmeticFailure.OVERFLOW:
        return FrameFailure.FRAME_ENDPOINT_OVERFLOW
    if end is ArithmeticFailure.LIMIT_EXCEEDED:
        return FrameFailure.TRUNCATED_PAYLOAD
    if isinstance(end, ArithmeticFailure):
        raise RuntimeError("impossible frame endpoint underflow")
    split = subcursor(cursor=header.advanced, length=length)
    if split is CursorFailure.INSUFFICIENT_INPUT:
        raise RuntimeError("checked frame extent rejected by subcursor")
    return ReadFrame(payload=split.child, advanced=split.parent)


def decode_frame(*, data: bytes) -> Cursor | ExactFailure:
    """Require exactly one complete frame at origin zero."""
    result = read_frame(cursor=complete(backing=data))
    if result is FrameFailure.FRAME_ENDPOINT_OVERFLOW:
        raise RuntimeError("endpoint overflow at origin zero after successful length check")
    if isinstance(result, FrameFailure):
        return result
    if not at_end(cursor=result.advanced):
        return FrameFailure.TRAILING_DATA
    return result.payload
