"""Immutable absolute byte coordinates and named operation results.

A cursor retains its entire backing, even for an empty interval. Only the
producing operation establishes a result's correspondence to an input.
"""

from dataclasses import dataclass
from enum import Enum, auto
from typing import final

from .dimensions import ByteOffset


class CursorFailure(Enum):
    INSUFFICIENT_INPUT = auto()


@final
@dataclass(frozen=True, slots=True, kw_only=True, eq=False, repr=False)
class Cursor:
    backing: bytes
    lower: ByteOffset
    position: ByteOffset
    upper: ByteOffset

    def __post_init__(self) -> None:
        if type(self.backing) is not bytes:
            raise TypeError("expected exact bytes")
        for offset in (self.lower, self.position, self.upper):
            if type(offset) is not ByteOffset:
                raise TypeError("expected exact ByteOffset")
        if not (
            self.lower.magnitude.value
            <= self.position.magnitude.value
            <= self.upper.magnitude.value
            <= len(self.backing)
            <= 18446744073709551615
        ):
            raise ValueError("invalid cursor bounds")


@final
@dataclass(frozen=True, slots=True, kw_only=True, eq=False, repr=False)
class Taken:
    payload: bytes
    advanced: Cursor

    def __post_init__(self) -> None:
        if type(self.payload) is not bytes or type(self.advanced) is not Cursor:
            raise TypeError("expected exact bytes and Cursor")


@final
@dataclass(frozen=True, slots=True, kw_only=True, eq=False, repr=False)
class Split:
    child: Cursor
    parent: Cursor

    def __post_init__(self) -> None:
        if type(self.child) is not Cursor or type(self.parent) is not Cursor:
            raise TypeError("expected exact Cursor values")
