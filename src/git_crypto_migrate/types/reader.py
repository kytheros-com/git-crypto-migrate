"""Named result of reading an unsigned word without assigning a dimension."""

from dataclasses import dataclass
from typing import final

from .cursor import Cursor
from .u64 import U64


@final
@dataclass(frozen=True, slots=True, kw_only=True, eq=False, repr=False)
class ReadU64:
    value: U64
    advanced: Cursor

    def __post_init__(self) -> None:
        if type(self.value) is not U64 or type(self.advanced) is not Cursor:
            raise TypeError("expected exact U64 and Cursor")
