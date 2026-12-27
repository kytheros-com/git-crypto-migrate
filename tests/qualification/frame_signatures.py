"""Frame call generation and separately grouped substitution requirements."""

from collections import Counter

from .cursor_signatures import Case

CALLS = {
    "encode_frame": {"payload": "bytes", "limit": "ByteLength"},
    "read_frame": {"cursor": "Cursor"},
    "decode_frame": {"data": "bytes"},
    "ReadFrame": {"payload": "Cursor", "advanced": "Cursor"},
}


def required() -> Counter[Case]:
    supply = set(
        (
            "ByteOffset ByteLength BytesPerObject ObjectCount EdgeCount OccurrenceIndex "
            "RecordOrdinal int bool str bytes memoryview bytearray U64 Cursor Taken Split "
            "ReadU64 CursorFailure DecodeFailure ArithmeticFailure ReadFrame FrameFailure"
        ).split()
    )
    expected: Counter[Case] = Counter()
    for role, targets in (
        ("Cursor", (("ReadFrame", "advanced"), ("ReadFrame", "payload"), ("read_frame", "cursor"))),
        ("bytes", (("encode_frame", "payload"), ("decode_frame", "data"))),
        ("ByteLength", (("encode_frame", "limit"),)),
    ):
        for other in supply - {role}:
            for fn, key in targets:
                expected[fn, key, role, other] += 1
    assert len(expected) == expected.total() == 132
    return expected
