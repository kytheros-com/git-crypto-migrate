"""Operation-specific AF-003 ByteString failures."""

from enum import Enum, auto
from typing import Literal


class Base64Failure(Enum):
    INVALID_ALPHABET = auto()
    INVALID_LENGTH = auto()
    INVALID_PADDING = auto()
    NONZERO_PAD_BITS = auto()
    LENGTH_OVERFLOW = auto()
    HOST_SIZE_EXCEEDED = auto()
    LIMIT_EXCEEDED = auto()


type EncodeFailure = Literal[
    Base64Failure.LENGTH_OVERFLOW, Base64Failure.HOST_SIZE_EXCEEDED, Base64Failure.LIMIT_EXCEEDED
]
type SyntaxFailure = Literal[
    Base64Failure.INVALID_ALPHABET,
    Base64Failure.INVALID_LENGTH,
    Base64Failure.INVALID_PADDING,
    Base64Failure.NONZERO_PAD_BITS,
]
type DecodeFailure = (
    SyntaxFailure | Literal[Base64Failure.HOST_SIZE_EXCEEDED, Base64Failure.LIMIT_EXCEEDED]
)
