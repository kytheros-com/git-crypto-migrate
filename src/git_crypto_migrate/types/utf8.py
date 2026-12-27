"""UTF-8 output dimensions and operation-specific failures."""

from dataclasses import dataclass
from enum import Enum, auto
from typing import Literal, final

from .u64 import U64


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ScalarCount:
    """Number of Unicode scalar values, independent of storage and grapheme boundaries."""

    magnitude: U64

    def __post_init__(self) -> None:
        if type(self.magnitude) is not U64:
            raise TypeError("expected exact U64")


class Utf8Failure(Enum):
    NON_SCALAR_TEXT = auto()
    LENGTH_OVERFLOW = auto()
    INVALID_LEAD = auto()
    INVALID_CONTINUATION = auto()
    TRUNCATED_SEQUENCE = auto()
    OVERLONG = auto()
    ENCODED_SURROGATE = auto()
    OUT_OF_RANGE = auto()
    HOST_SIZE_EXCEEDED = auto()
    LIMIT_EXCEEDED = auto()


type EncodeFailure = Literal[
    Utf8Failure.NON_SCALAR_TEXT,
    Utf8Failure.LENGTH_OVERFLOW,
    Utf8Failure.HOST_SIZE_EXCEEDED,
    Utf8Failure.LIMIT_EXCEEDED,
]
type DecodeFailure = Literal[
    Utf8Failure.INVALID_LEAD,
    Utf8Failure.INVALID_CONTINUATION,
    Utf8Failure.TRUNCATED_SEQUENCE,
    Utf8Failure.OVERLONG,
    Utf8Failure.ENCODED_SURROGATE,
    Utf8Failure.OUT_OF_RANGE,
    Utf8Failure.HOST_SIZE_EXCEEDED,
    Utf8Failure.LIMIT_EXCEEDED,
]
