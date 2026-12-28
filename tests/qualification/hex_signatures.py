"""AF-003 calls and separately grouped domain requirements."""

from collections import Counter

from .hash_signatures import Case

CALLS = {
    "SourceObjectId": {"format": "ObjectFormat", "raw": "bytes"},
    "DestinationObjectId": {"format": "ObjectFormat", "raw": "bytes"},
    "GitHash": {"format": "ObjectFormat", "raw": "bytes"},
    "Digest": {"algorithm": "DigestAlgorithm", "raw": "bytes"},
    "encode_source_id": {"value": "SourceObjectId"},
    "encode_destination_id": {"value": "DestinationObjectId"},
    "encode_digest": {"value": "Digest"},
    "decode_source_id": {"text": "str", "format": "ObjectFormat"},
    "decode_destination_id": {"text": "str", "format": "ObjectFormat"},
    "decode_digest": {"text": "str", "algorithm": "DigestAlgorithm"},
}


def required() -> Counter[Case]:
    supplies = set(
        (
            "None int bool str bytes bytearray memoryview U64 ObjectFormat DigestAlgorithm "
            "GitHash Digest SourceObjectId DestinationObjectId HexFailure HashFailure Timestamp ByteLength"
        ).split()
    )
    expected: Counter[Case] = Counter()
    for role, fields in (
        (
            "ObjectFormat",
            "SourceObjectId.format DestinationObjectId.format GitHash.format decode_source_id.format decode_destination_id.format",
        ),
        ("DigestAlgorithm", "Digest.algorithm decode_digest.algorithm"),
        ("bytes", "SourceObjectId.raw DestinationObjectId.raw GitHash.raw Digest.raw"),
        ("str", "decode_source_id.text decode_destination_id.text decode_digest.text"),
        ("SourceObjectId", "encode_source_id.value"),
        ("DestinationObjectId", "encode_destination_id.value"),
        ("Digest", "encode_digest.value"),
    ):
        for field in fields.split():
            fn, key = field.split(".")
            for other in supplies - {role}:
                expected[fn, key, other] += 1
    assert len(expected) == expected.total() == 289
    return expected
