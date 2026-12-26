"""Closed failure vocabulary for checked arithmetic."""

from enum import Enum, auto


class ArithmeticFailure(Enum):
    UNDERFLOW = auto()
    OVERFLOW = auto()
    LIMIT_EXCEEDED = auto()
