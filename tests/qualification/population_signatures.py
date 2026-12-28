"""Phase 1C.14 call matrix and independent obligations grouped by operand role."""

from collections import Counter

from .arithmetic import SIGNATURES
from .cursor_signatures import Case
from .dimensional_roles import COUNTS, CURRENT
from .range_signatures import CALLS as RANGE_CALLS

SUPPLY = (*CURRENT, "ScalarCount", "U64", "int", "bool", "float", "str", "bytes", "ByteRange")
NEW = {
    "OccurrenceCount": {"magnitude": "U64"},
    "RecordCount": {"magnitude": "U64"},
    "contains_occurrence": {"count": "OccurrenceCount", "index": "OccurrenceIndex"},
    "contains_record": {"count": "RecordCount", "ordinal": "RecordOrdinal"},
}
CALLS = {
    **NEW,
    **{
        s.function: dict(zip((*s.names, "limit"), (*s.inputs, s.limit), strict=True))
        for s in SIGNATURES
    },
    **{f: p for f, (p, _) in RANGE_CALLS.items()},
    "encode_utf8": {"text": "str", "limit": "ByteLength"},
    "decode_utf8": {"data": "bytes", "limit": "ScalarCount"},
}


def required() -> Counter[Case]:
    slots = {
        "U64": "OccurrenceCount.magnitude RecordCount.magnitude",
        "OccurrenceCount": "contains_occurrence.count",
        "OccurrenceIndex": "contains_occurrence.index",
        "RecordCount": "contains_record.count",
        "RecordOrdinal": "contains_record.ordinal",
    }
    roles = "OccurrenceCount OccurrenceIndex RecordCount RecordOrdinal ObjectCount EdgeCount ByteOffset ByteLength BytesPerObject ScalarCount U64 int bool float str bytes ByteRange".split()
    result: Counter[Case] = Counter()
    for expected, names in slots.items():
        for slot in names.split():
            fn, key = slot.split(".")
            for other in roles:
                if other != expected:
                    result[fn, key, expected, other] += 1
    assert result.total() == 96
    reverse = {
        "U64": "add_u64 subtract_u64 multiply_u64",
        "ByteLength": "add_lengths",
        "ObjectCount": "add_objects",
        "EdgeCount": "add_edges",
    }
    for role, functions in reverse.items():
        for fn in functions.split():
            for key in ("left", "right", "limit"):
                for other in COUNTS:
                    result[fn, key, role, other] += 1
    remaining = {
        "ByteOffset": "advance_offset.offset advance_offset.limit distance.start distance.end ByteRange.offset checked_range.offset Cursor.lower Cursor.position Cursor.upper",
        "ByteLength": "advance_offset.length distance.limit storage_size.limit ByteRange.length checked_range.length contained.extent advance.length take.length subcursor.length encode_utf8.limit",
        "ObjectCount": "storage_size.count",
        "BytesPerObject": "storage_size.rate",
        "OccurrenceIndex": "next_index.index next_index.limit",
        "RecordOrdinal": "next_record.ordinal next_record.limit",
        "ByteRange": "endpoint.span contained.span",
        "bytes": "Cursor.backing Taken.payload complete.backing decode_utf8.data",
        "Cursor": "remaining.cursor at_end.cursor advance.cursor take.cursor subcursor.cursor Taken.advanced Split.child Split.parent",
        "str": "encode_utf8.text",
        "ScalarCount": "decode_utf8.limit",
    }
    for role, names in remaining.items():
        for slot in names.split():
            fn, key = slot.split(".")
            for other in COUNTS:
                result[fn, key, role, other] += 1
    assert len(result) == result.total() == 214
    return result
