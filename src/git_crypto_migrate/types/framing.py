"""Frame outcomes. Each operation admits only its reachable failures."""

from dataclasses import dataclass
from enum import Enum, auto
from typing import Literal, final

from .cursor import Cursor


class FrameFailure(Enum):
    TRUNCATED_HEADER = auto()
    FRAME_LENGTH_OVERFLOW = auto()
    FRAME_ENDPOINT_OVERFLOW = auto()
    TRUNCATED_PAYLOAD = auto()
    TRAILING_DATA = auto()
    HOST_SIZE_EXCEEDED = auto()
    LIMIT_EXCEEDED = auto()


type EncodeFailure = Literal[
    FrameFailure.FRAME_LENGTH_OVERFLOW, FrameFailure.HOST_SIZE_EXCEEDED, FrameFailure.LIMIT_EXCEEDED
]
type ReadFailure = Literal[
    FrameFailure.TRUNCATED_HEADER,
    FrameFailure.FRAME_LENGTH_OVERFLOW,
    FrameFailure.FRAME_ENDPOINT_OVERFLOW,
    FrameFailure.TRUNCATED_PAYLOAD,
]
type ExactFailure = Literal[
    FrameFailure.TRUNCATED_HEADER,
    FrameFailure.FRAME_LENGTH_OVERFLOW,
    FrameFailure.TRUNCATED_PAYLOAD,
    FrameFailure.TRAILING_DATA,
]


@final
@dataclass(frozen=True, slots=True, kw_only=True, eq=False, repr=False)
class ReadFrame:
    payload: Cursor
    advanced: Cursor

    def __post_init__(self) -> None:
        if type(self.payload) is not Cursor or type(self.advanced) is not Cursor:
            raise TypeError("expected exact Cursor values")
