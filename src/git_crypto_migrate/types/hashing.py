"""Closed algorithm domains and elementary results without contextual authority."""

from dataclasses import dataclass
from enum import Enum, auto
from typing import final


class ObjectFormat(Enum):
    SHA1 = "sha1"
    SHA256 = "sha256"


class DigestAlgorithm(Enum):
    SHA256 = "sha256"
    SHA512 = "sha512"


class HashFailure(Enum):
    ALGORITHM_LIMIT = auto()
    LIMIT_EXCEEDED = auto()
    LENGTH_MISMATCH = auto()
    UNAVAILABLE = auto()


def _check(raw: bytes, width: int) -> None:
    if type(raw) is not bytes:
        raise TypeError("expected exact bytes")
    if len(raw) != width:
        raise ValueError("incorrect hash width")


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GitHash:
    """Hash under an object format, without an object or repository role."""

    format: ObjectFormat
    raw: bytes

    def __post_init__(self) -> None:
        if type(self.format) is not ObjectFormat:
            raise TypeError("expected exact ObjectFormat")
        _check(self.raw, 20 if self.format is ObjectFormat.SHA1 else 32)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class Digest:
    algorithm: DigestAlgorithm
    raw: bytes

    def __post_init__(self) -> None:
        if type(self.algorithm) is not DigestAlgorithm:
            raise TypeError("expected exact DigestAlgorithm")
        _check(self.raw, 64 if self.algorithm is DigestAlgorithm.SHA512 else 32)
