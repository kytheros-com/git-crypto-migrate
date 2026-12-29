"""Closed algorithm domains and elementary results without contextual authority."""

from dataclasses import dataclass
from enum import Enum, auto, unique
from typing import assert_never, final


@unique
class ObjectFormat(Enum):
    SHA1 = "sha1"
    SHA256 = "sha256"


@unique
class DigestAlgorithm(Enum):
    SHA256 = "sha256"
    SHA512 = "sha512"


class HashFailure(Enum):
    ALGORITHM_LIMIT = auto()
    LIMIT_EXCEEDED = auto()
    LENGTH_MISMATCH = auto()
    UNAVAILABLE = auto()


def _object_width(format: ObjectFormat) -> int:
    if format is ObjectFormat.SHA1:
        return 20
    if format is ObjectFormat.SHA256:
        return 32
    assert_never(format)


def _digest_width(algorithm: DigestAlgorithm) -> int:
    if algorithm is DigestAlgorithm.SHA256:
        return 32
    if algorithm is DigestAlgorithm.SHA512:
        return 64
    assert_never(algorithm)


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
        _check(self.raw, _object_width(self.format))


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class Digest:
    algorithm: DigestAlgorithm
    raw: bytes

    def __post_init__(self) -> None:
        if type(self.algorithm) is not DigestAlgorithm:
            raise TypeError("expected exact DigestAlgorithm")
        _check(self.raw, _digest_width(self.algorithm))
