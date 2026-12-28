"""Full-width Git identifiers with explicit source and destination roles."""

from dataclasses import dataclass
from enum import Enum, auto
from typing import final

from .hashing import ObjectFormat, _check


class HexFailure(Enum):
    WIDTH = auto()
    PREFIX = auto()
    DIGIT = auto()


def _check_id(format: ObjectFormat, raw: bytes) -> None:
    if type(format) is not ObjectFormat:
        raise TypeError("expected exact ObjectFormat")
    _check(raw, 20 if format is ObjectFormat.SHA1 else 32)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class SourceObjectId:
    format: ObjectFormat
    raw: bytes

    def __post_init__(self) -> None:
        _check_id(self.format, self.raw)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class DestinationObjectId:
    format: ObjectFormat
    raw: bytes

    def __post_init__(self) -> None:
        _check_id(self.format, self.raw)
