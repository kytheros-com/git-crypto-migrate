"""Reader argument contracts and separately enumerated incorrect substitutions."""

from collections import Counter

from .cursor_signatures import Case

CALLS = {
    "read_u64": {"cursor": "Cursor"},
    "ReadU64": {"value": "U64", "advanced": "Cursor"},
}


def required() -> Counter[Case]:
    supply = set(
        (
            "ByteOffset ByteLength BytesPerObject ObjectCount EdgeCount OccurrenceIndex "
            "RecordOrdinal int bool str bytes memoryview bytearray U64 Cursor Taken Split "
            "ReadU64 CursorFailure DecodeFailure ArithmeticFailure"
        ).split()
    )
    expected: Counter[Case] = Counter()
    for role, targets in (
        ("Cursor", (("ReadU64", "advanced"), ("read_u64", "cursor"))),
        ("U64", (("ReadU64", "value"),)),
    ):
        for other in supply - {role}:
            for fn, key in targets:
                expected[fn, key, role, other] += 1
    assert len(expected) == expected.total() == 60
    return expected
