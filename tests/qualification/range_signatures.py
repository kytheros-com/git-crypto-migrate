"""Phase 1C.13 positions including reverse exchanges with the cursor API."""

from collections import Counter

from .cursor_signatures import CALLS as CURSOR_CALLS
from .cursor_signatures import TYPES, Case, required_cases

SUPPLY = (*TYPES, "ScalarCount", "ByteRange")
CALLS = {
    "ByteRange": ({"offset": "ByteOffset", "length": "ByteLength"}, "ByteRange"),
    "checked_range": (
        {"offset": "ByteOffset", "length": "ByteLength"},
        "ByteRange | ArithmeticFailure",
    ),
    "endpoint": ({"span": "ByteRange"}, "ByteOffset"),
    "contained": ({"span": "ByteRange", "extent": "ByteLength"}, "bool"),
    **CURSOR_CALLS,
}


def required() -> Counter[Case]:
    positions = {
        "ByteOffset": "ByteRange.offset checked_range.offset",
        "ByteLength": "ByteRange.length checked_range.length contained.extent",
        "ByteRange": "endpoint.span contained.span",
    }
    roles = "ByteOffset ByteLength ObjectCount EdgeCount OccurrenceIndex RecordOrdinal BytesPerObject ScalarCount U64 int bool bytes bytearray memoryview str Cursor Taken Split CursorFailure ByteRange".split()
    cases: Counter[Case] = Counter()
    for role, slots in positions.items():
        for slot in slots.split():
            fn, key = slot.split(".")
            for other in roles:
                if role != other:
                    cases[fn, key, role, other] += 1
    for fn, key, role in {(f, k, r) for f, k, r, _ in required_cases()}:
        cases[fn, key, role, "ByteRange"] += 1
    assert cases.total() == len(cases) == 150
    return cases
