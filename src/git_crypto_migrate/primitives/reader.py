"""Fixed-width unsigned word consumption within an established cursor."""

from typing import Literal

from ..types.cursor import Cursor, CursorFailure
from ..types.dimensions import ByteLength
from ..types.encoding import DecodeFailure
from ..types.reader import ReadU64
from ..types.u64 import U64
from .cursor import take
from .encoding import decode_binary

_WORD = ByteLength(magnitude=U64(value=8))


def read_u64(*, cursor: Cursor) -> ReadU64 | Literal[CursorFailure.INSUFFICIENT_INPUT]:
    taken = take(cursor=cursor, length=_WORD)
    if taken is CursorFailure.INSUFFICIENT_INPUT:
        return taken
    value = decode_binary(data=taken.payload)
    if value is DecodeFailure.WIDTH:
        raise RuntimeError("binary decoder rejected the width of a checked eight-byte read")
    return ReadU64(value=value, advanced=taken.advanced)
