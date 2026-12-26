"""Checked operations on established values. Callers establish contextual relationships."""

from ..types.arithmetic import ArithmeticFailure
from ..types.dimensions import (
    ByteLength,
    ByteOffset,
    BytesPerObject,
    EdgeCount,
    ObjectCount,
    OccurrenceIndex,
    RecordOrdinal,
)
from ..types.u64 import U64

_MAX = 18446744073709551615


def _require(value: object, role: type[object]) -> None:
    if type(value) is not role:
        raise TypeError(f"expected exact {role.__name__}")


def _add(left: U64, right: U64, limit: U64) -> U64 | ArithmeticFailure:
    a, b, bound = left.value, right.value, limit.value
    if b > _MAX - a:
        return ArithmeticFailure.OVERFLOW
    if a > bound or b > bound - a:
        return ArithmeticFailure.LIMIT_EXCEEDED
    return U64(value=a + b)


def _subtract(left: U64, right: U64, limit: U64) -> U64 | ArithmeticFailure:
    if right.value > left.value:
        return ArithmeticFailure.UNDERFLOW
    difference = left.value - right.value
    if difference > limit.value:
        return ArithmeticFailure.LIMIT_EXCEEDED
    return U64(value=difference)


def _multiply(left: U64, right: U64, limit: U64) -> U64 | ArithmeticFailure:
    a, b = left.value, right.value
    if a == 0 or b == 0:
        return U64(value=0)
    if b > _MAX // a:
        return ArithmeticFailure.OVERFLOW
    if b > limit.value // a:
        return ArithmeticFailure.LIMIT_EXCEEDED
    return U64(value=a * b)


def add_u64(*, left: U64, right: U64, limit: U64) -> U64 | ArithmeticFailure:
    _require(left, U64)
    _require(right, U64)
    _require(limit, U64)
    return _add(left, right, limit)


def subtract_u64(*, left: U64, right: U64, limit: U64) -> U64 | ArithmeticFailure:
    _require(left, U64)
    _require(right, U64)
    _require(limit, U64)
    return _subtract(left, right, limit)


def multiply_u64(*, left: U64, right: U64, limit: U64) -> U64 | ArithmeticFailure:
    _require(left, U64)
    _require(right, U64)
    _require(limit, U64)
    return _multiply(left, right, limit)


def advance_offset(
    *, offset: ByteOffset, length: ByteLength, limit: ByteOffset
) -> ByteOffset | ArithmeticFailure:
    _require(offset, ByteOffset)
    _require(length, ByteLength)
    _require(limit, ByteOffset)
    result = _add(offset.magnitude, length.magnitude, limit.magnitude)
    if isinstance(result, ArithmeticFailure):
        return result
    return ByteOffset(magnitude=result)


def distance(
    *, start: ByteOffset, end: ByteOffset, limit: ByteLength
) -> ByteLength | ArithmeticFailure:
    _require(start, ByteOffset)
    _require(end, ByteOffset)
    _require(limit, ByteLength)
    result = _subtract(end.magnitude, start.magnitude, limit.magnitude)
    if isinstance(result, ArithmeticFailure):
        return result
    return ByteLength(magnitude=result)


def add_lengths(
    *, left: ByteLength, right: ByteLength, limit: ByteLength
) -> ByteLength | ArithmeticFailure:
    _require(left, ByteLength)
    _require(right, ByteLength)
    _require(limit, ByteLength)
    result = _add(left.magnitude, right.magnitude, limit.magnitude)
    if isinstance(result, ArithmeticFailure):
        return result
    return ByteLength(magnitude=result)


def add_objects(
    *, left: ObjectCount, right: ObjectCount, limit: ObjectCount
) -> ObjectCount | ArithmeticFailure:
    _require(left, ObjectCount)
    _require(right, ObjectCount)
    _require(limit, ObjectCount)
    result = _add(left.magnitude, right.magnitude, limit.magnitude)
    if isinstance(result, ArithmeticFailure):
        return result
    return ObjectCount(magnitude=result)


def add_edges(
    *, left: EdgeCount, right: EdgeCount, limit: EdgeCount
) -> EdgeCount | ArithmeticFailure:
    _require(left, EdgeCount)
    _require(right, EdgeCount)
    _require(limit, EdgeCount)
    result = _add(left.magnitude, right.magnitude, limit.magnitude)
    if isinstance(result, ArithmeticFailure):
        return result
    return EdgeCount(magnitude=result)


def next_index(
    *, index: OccurrenceIndex, limit: OccurrenceIndex
) -> OccurrenceIndex | ArithmeticFailure:
    _require(index, OccurrenceIndex)
    _require(limit, OccurrenceIndex)
    result = _add(index.magnitude, U64(value=1), limit.magnitude)
    if isinstance(result, ArithmeticFailure):
        return result
    return OccurrenceIndex(magnitude=result)


def next_record(
    *, ordinal: RecordOrdinal, limit: RecordOrdinal
) -> RecordOrdinal | ArithmeticFailure:
    _require(ordinal, RecordOrdinal)
    _require(limit, RecordOrdinal)
    result = _add(ordinal.magnitude, U64(value=1), limit.magnitude)
    if isinstance(result, ArithmeticFailure):
        return result
    return RecordOrdinal(magnitude=result)


def storage_size(
    *, count: ObjectCount, rate: BytesPerObject, limit: ByteLength
) -> ByteLength | ArithmeticFailure:
    _require(count, ObjectCount)
    _require(rate, BytesPerObject)
    _require(limit, ByteLength)
    result = _multiply(count.magnitude, rate.magnitude, limit.magnitude)
    if isinstance(result, ArithmeticFailure):
        return result
    return ByteLength(magnitude=result)
