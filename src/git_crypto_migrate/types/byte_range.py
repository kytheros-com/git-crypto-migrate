"""Half-open byte coordinates without a backing or origin."""

from dataclasses import dataclass
from typing import final

from .dimensions import ByteLength, ByteOffset


class EndpointOverflow(ValueError):
    """The exclusive endpoint cannot be represented as a ByteOffset."""


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ByteRange:
    offset: ByteOffset
    length: ByteLength

    def __post_init__(self) -> None:
        if type(self.offset) is not ByteOffset or type(self.length) is not ByteLength:
            raise TypeError("expected exact ByteOffset and ByteLength")
        if self.length.magnitude.value > 18446744073709551615 - self.offset.magnitude.value:
            raise EndpointOverflow("byte range endpoint exceeds U64")
