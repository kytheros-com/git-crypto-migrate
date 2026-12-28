"""Independent transcription of AF-003. Names follow Phase 1A enum conventions."""

from collections import Counter

OBJECTS = {"BLOB": "blob", "TREE": "tree", "COMMIT": "commit", "TAG": "tag"}
FIELDS = {"CONTENT": "content", "MESSAGE": "message"}
TOKENS = {**OBJECTS, **FIELDS}

CALLS = {
    "encode_object_type": ("value", "ObjectType", "str"),
    "decode_object_type": ("text", "str", "ObjectType | TokenFailure"),
    "encode_field_selector": ("value", "FieldSelector", "str"),
    "decode_field_selector": ("text", "str", "FieldSelector | TokenFailure"),
}
type Case = tuple[str, str, str]


def required() -> Counter[Case]:
    roles = set(
        "ObjectType FieldSelector TokenFailure ObjectFormat DigestAlgorithm HashFailure HexFailure ArithmeticFailure U64 ByteLength SourceObjectId DestinationObjectId Digest GitHash Timestamp str bytes bytearray int bool None".split()
    )
    expected: Counter[Case] = Counter()
    for fn in ("decode_object_type", "decode_field_selector"):
        for wrong in roles - {"str"}:
            expected[fn, "text", wrong] += 1
    for fn, role in (
        ("encode_object_type", "ObjectType"),
        ("encode_field_selector", "FieldSelector"),
    ):
        for wrong in roles - {role}:
            expected[fn, "value", wrong] += 1
    assert len(expected) == expected.total() == 80
    return expected
