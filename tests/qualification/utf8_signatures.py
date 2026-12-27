"""UTF-8 call controls and separate domain-based substitution inventory."""

from collections import Counter

from .cursor_signatures import Case

CALLS = {
    "encode_utf8": {"text": "str", "limit": "ByteLength"},
    "decode_utf8": {"data": "bytes", "limit": "ScalarCount"},
    "ScalarCount": {"magnitude": "U64"},
}


def required() -> Counter[Case]:
    supply = set(
        (
            "ByteOffset ByteLength BytesPerObject ObjectCount EdgeCount OccurrenceIndex "
            "RecordOrdinal int bool str bytes memoryview bytearray U64 Cursor Taken Split "
            "ReadU64 CursorFailure DecodeFailure ArithmeticFailure ReadFrame FrameFailure Base64Failure ScalarCount Utf8Failure"
        ).split()
    )
    expected: Counter[Case] = Counter()
    for role, targets in (
        ("str", (("encode_utf8", "text"),)),
        ("bytes", (("decode_utf8", "data"),)),
        ("ByteLength", (("encode_utf8", "limit"),)),
        ("ScalarCount", (("decode_utf8", "limit"),)),
        ("U64", (("ScalarCount", "magnitude"),)),
    ):
        for other in supply - {role}:
            for fn, key in targets:
                expected[fn, key, role, other] += 1
    assert len(expected) == expected.total() == 125
    return expected
