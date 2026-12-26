"""Unsigned representation for dimensionless magnitudes."""

from dataclasses import dataclass
from typing import final


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class U64:
    """Require an exact int (TypeError) in the unsigned 64-bit domain (ValueError)."""

    value: int

    def __post_init__(self) -> None:
        if type(self.value) is not int:
            raise TypeError("U64 requires a built-in int")
        if self.value < 0:
            raise ValueError("U64 cannot be negative")
        if self.value > 18446744073709551615:
            raise ValueError("U64 exceeds the unsigned 64-bit maximum")
