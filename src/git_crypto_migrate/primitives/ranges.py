"""Checked construction and numerical relationships for zero-origin byte extents."""

from ..types.arithmetic import ArithmeticFailure
from ..types.byte_range import ByteRange, EndpointOverflow
from ..types.dimensions import ByteLength, ByteOffset
from ..types.u64 import U64
from .arithmetic import advance_offset

_MAX_OFFSET = ByteOffset(magnitude=U64(value=18446744073709551615))


def checked_range(*, offset: ByteOffset, length: ByteLength) -> ByteRange | ArithmeticFailure:
    try:
        return ByteRange(offset=offset, length=length)
    except EndpointOverflow:
        return ArithmeticFailure.OVERFLOW


def endpoint(*, span: ByteRange) -> ByteOffset:
    if type(span) is not ByteRange:
        raise TypeError("expected exact ByteRange")
    end = advance_offset(offset=span.offset, length=span.length, limit=_MAX_OFFSET)
    if (
        type(end) is not ByteOffset
        or end.magnitude.value - span.offset.magnitude.value != span.length.magnitude.value
    ):
        raise RuntimeError("inconsistent endpoint for established range")
    return end


def contained(*, span: ByteRange, extent: ByteLength) -> bool:
    if type(span) is not ByteRange or type(extent) is not ByteLength:
        raise TypeError("expected exact ByteRange and ByteLength")
    start = span.offset.magnitude.value
    bound = extent.magnitude.value
    return start <= bound and span.length.magnitude.value <= bound - start
