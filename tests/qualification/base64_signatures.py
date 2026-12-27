"""ByteString call controls and separate domain-based substitution inventory."""

from collections import Counter

from .cursor_signatures import Case

CALLS = {
    "encode_base64": {"data": "bytes", "limit": "ByteLength"},
    "decode_base64": {"text": "str", "limit": "ByteLength"},
}


def required() -> Counter[Case]:
    supply = set(
        (
            "ByteOffset ByteLength BytesPerObject ObjectCount EdgeCount OccurrenceIndex "
            "RecordOrdinal int bool str bytes memoryview bytearray U64 Cursor Taken Split "
            "ReadU64 CursorFailure DecodeFailure ArithmeticFailure ReadFrame FrameFailure Base64Failure"
        ).split()
    )
    expected: Counter[Case] = Counter()
    for role, targets in (
        ("str", (("decode_base64", "text"),)),
        ("bytes", (("encode_base64", "data"),)),
        ("ByteLength", (("encode_base64", "limit"), ("decode_base64", "limit"))),
    ):
        for other in supply - {role}:
            for fn, key in targets:
                expected[fn, key, role, other] += 1
    assert len(expected) == expected.total() == 92
    return expected
