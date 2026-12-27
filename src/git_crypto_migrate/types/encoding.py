"""Closed alternatives for invalid U64 representations."""

from enum import Enum, auto


class DecodeFailure(Enum):
    WIDTH = auto()
    MALFORMED = auto()
    OVERFLOW = auto()
