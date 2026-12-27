"""Checked operations on one immutable backing. Zero-length success need not progress."""

from ..types.cursor import Cursor, CursorFailure, Split, Taken
from ..types.dimensions import ByteLength, ByteOffset
from ..types.u64 import U64


def complete(*, backing: bytes) -> Cursor:
    if type(backing) is not bytes:
        raise TypeError("expected exact bytes")
    zero = ByteOffset(magnitude=U64(value=0))
    end = ByteOffset(magnitude=U64(value=len(backing)))
    return Cursor(backing=backing, lower=zero, position=zero, upper=end)


def _require(cursor: Cursor) -> None:
    if type(cursor) is not Cursor:
        raise TypeError("expected exact Cursor")


def remaining(*, cursor: Cursor) -> ByteLength:
    _require(cursor)
    return ByteLength(
        magnitude=U64(value=cursor.upper.magnitude.value - cursor.position.magnitude.value)
    )


def at_end(*, cursor: Cursor) -> bool:
    _require(cursor)
    return cursor.position == cursor.upper


def advance(*, cursor: Cursor, length: ByteLength) -> Cursor | CursorFailure:
    available = remaining(cursor=cursor)
    if type(length) is not ByteLength:
        raise TypeError("expected exact ByteLength")
    if length.magnitude.value > available.magnitude.value:
        return CursorFailure.INSUFFICIENT_INPUT
    end = ByteOffset(magnitude=U64(value=cursor.position.magnitude.value + length.magnitude.value))
    return Cursor(backing=cursor.backing, lower=cursor.lower, position=end, upper=cursor.upper)


def take(*, cursor: Cursor, length: ByteLength) -> Taken | CursorFailure:
    advanced = advance(cursor=cursor, length=length)
    if isinstance(advanced, CursorFailure):
        return advanced
    payload = cursor.backing[cursor.position.magnitude.value : advanced.position.magnitude.value]
    return Taken(payload=payload, advanced=advanced)


def subcursor(*, cursor: Cursor, length: ByteLength) -> Split | CursorFailure:
    parent = advance(cursor=cursor, length=length)
    if isinstance(parent, CursorFailure):
        return parent
    child = Cursor(
        backing=cursor.backing,
        lower=cursor.position,
        position=cursor.position,
        upper=parent.position,
    )
    return Split(child=child, parent=parent)
