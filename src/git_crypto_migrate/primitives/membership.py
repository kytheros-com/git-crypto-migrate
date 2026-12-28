"""Numerical membership only. Callers establish the population and its provenance."""

from ..types.dimensions import OccurrenceCount, OccurrenceIndex, RecordCount, RecordOrdinal


def contains_occurrence(*, count: OccurrenceCount, index: OccurrenceIndex) -> bool:
    if type(count) is not OccurrenceCount or type(index) is not OccurrenceIndex:
        raise TypeError("expected exact OccurrenceCount and OccurrenceIndex")
    return index.magnitude.value < count.magnitude.value


def contains_record(*, count: RecordCount, ordinal: RecordOrdinal) -> bool:
    if type(count) is not RecordCount or type(ordinal) is not RecordOrdinal:
        raise TypeError("expected exact RecordCount and RecordOrdinal")
    return ordinal.magnitude.value < count.magnitude.value
