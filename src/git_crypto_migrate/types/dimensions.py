"""Distinct mathematical roles composed from trusted U64 magnitudes."""

from dataclasses import dataclass
from typing import final

from .u64 import U64


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ByteOffset:
    """Byte position relative to a caller-established origin."""

    magnitude: U64

    def __post_init__(self) -> None:
        if type(self.magnitude) is not U64:
            raise TypeError("ByteOffset requires a U64 magnitude")


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ByteLength:
    """Length measured in bytes."""

    magnitude: U64

    def __post_init__(self) -> None:
        if type(self.magnitude) is not U64:
            raise TypeError("ByteLength requires a U64 magnitude")


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ObjectCount:
    """Number of objects."""

    magnitude: U64

    def __post_init__(self) -> None:
        if type(self.magnitude) is not U64:
            raise TypeError("ObjectCount requires a U64 magnitude")


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeCount:
    """Number of edges."""

    magnitude: U64

    def __post_init__(self) -> None:
        if type(self.magnitude) is not U64:
            raise TypeError("EdgeCount requires a U64 magnitude")


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class OccurrenceIndex:
    """Zero-based occurrence index without a membership claim."""

    magnitude: U64

    def __post_init__(self) -> None:
        if type(self.magnitude) is not U64:
            raise TypeError("OccurrenceIndex requires a U64 magnitude")


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class RecordOrdinal:
    """Zero-based record position without a membership claim."""

    magnitude: U64

    def __post_init__(self) -> None:
        if type(self.magnitude) is not U64:
            raise TypeError("RecordOrdinal requires a U64 magnitude")


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class BytesPerObject:
    """Storage rate measured in bytes per object."""

    magnitude: U64

    def __post_init__(self) -> None:
        if type(self.magnitude) is not U64:
            raise TypeError("BytesPerObject requires a U64 magnitude")


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class OccurrenceCount:
    """Cardinality of an occurrence population, without establishing its identity."""

    magnitude: U64

    def __post_init__(self) -> None:
        if type(self.magnitude) is not U64:
            raise TypeError("OccurrenceCount requires a U64 magnitude")


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class RecordCount:
    """Cardinality of a record population, without establishing its identity."""

    magnitude: U64

    def __post_init__(self) -> None:
        if type(self.magnitude) is not U64:
            raise TypeError("RecordCount requires a U64 magnitude")
