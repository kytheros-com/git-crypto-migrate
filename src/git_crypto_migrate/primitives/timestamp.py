"""Validate one complete AF-003 timestamp."""

from ..types.timestamp import Timestamp, TimestampFailure, _InvalidTimestamp


def validate_timestamp(*, text: str) -> Timestamp | TimestampFailure:
    try:
        return Timestamp(text=text)
    except _InvalidTimestamp as error:
        return error.reason
