"""Canonical AF-003 civil time, independent of the source of the assertion."""

import re
from dataclasses import dataclass
from enum import Enum, auto
from typing import final

_FORM = re.compile(r"([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})Z")
_DAYS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)


class TimestampFailure(Enum):
    SYNTAX = auto()
    YEAR = auto()
    MONTH = auto()
    DAY = auto()
    HOUR = auto()
    MINUTE = auto()
    SECOND = auto()


class _InvalidTimestamp(ValueError):
    def __init__(self, reason: TimestampFailure) -> None:
        super().__init__(reason)
        self.reason = reason


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class Timestamp:
    """Preserve the exact checked UTC spelling."""

    text: str

    def __post_init__(self) -> None:
        if type(self.text) is not str:
            raise TypeError("Timestamp requires an exact str")
        if len(self.text) != 20:
            raise _InvalidTimestamp(TimestampFailure.SYNTAX)
        match = _FORM.fullmatch(self.text)
        if match is None:
            raise _InvalidTimestamp(TimestampFailure.SYNTAX)
        year, month, day, hour, minute, second = map(int, match.groups())
        if year == 0:
            raise _InvalidTimestamp(TimestampFailure.YEAR)
        if not 1 <= month <= 12:
            raise _InvalidTimestamp(TimestampFailure.MONTH)
        last = _DAYS[month - 1]
        if month == 2 and year % 4 == 0 and (year % 100 != 0 or year % 400 == 0):
            last += 1
        if not 1 <= day <= last:
            raise _InvalidTimestamp(TimestampFailure.DAY)
        if hour >= 24:
            raise _InvalidTimestamp(TimestampFailure.HOUR)
        if minute >= 60:
            raise _InvalidTimestamp(TimestampFailure.MINUTE)
        if second >= 60:
            raise _InvalidTimestamp(TimestampFailure.SECOND)
