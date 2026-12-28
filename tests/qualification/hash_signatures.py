"""Call templates and independent domain-to-position inventory."""

from collections import Counter

CALLS = {
    "GitHash": {"format": "ObjectFormat", "raw": "bytes"},
    "Digest": {"algorithm": "DigestAlgorithm", "raw": "bytes"},
    "hash_git": {"format": "ObjectFormat", "data": "bytes", "limit": "ByteLength"},
    "hash_digest": {"algorithm": "DigestAlgorithm", "data": "bytes", "limit": "ByteLength"},
    "hash_git_chunks": {
        "format": "ObjectFormat",
        "chunks": "Iterator",
        "expected": "ByteLength",
        "limit": "ByteLength",
    },
    "hash_digest_chunks": {
        "algorithm": "DigestAlgorithm",
        "chunks": "Iterator",
        "expected": "ByteLength",
        "limit": "ByteLength",
    },
}

type Case = tuple[str, str, str]


def required() -> Counter[Case]:
    supplies = set(
        (
            "None int bool str bytes bytearray memoryview U64 ScalarCount GitHash Digest "
            "ObjectFormat DigestAlgorithm HashFailure Iterator ByteLength ByteOffset ObjectCount EdgeCount "
            "OccurrenceIndex RecordOrdinal BytesPerObject"
        ).split()
    )
    expected: Counter[Case] = Counter()
    for role, positions in (
        ("ObjectFormat", "GitHash.format hash_git.format hash_git_chunks.format"),
        ("DigestAlgorithm", "Digest.algorithm hash_digest.algorithm hash_digest_chunks.algorithm"),
        ("bytes", "GitHash.raw Digest.raw hash_git.data hash_digest.data"),
        ("Iterator", "hash_git_chunks.chunks hash_digest_chunks.chunks"),
        (
            "ByteLength",
            "hash_git.limit hash_digest.limit hash_git_chunks.limit hash_digest_chunks.limit hash_git_chunks.expected hash_digest_chunks.expected",
        ),
    ):
        for target in positions.split():
            fn, key = target.split(".")
            for other in supplies - {role}:
                expected[fn, key, other] += 1
    assert len(expected) == expected.total() == 378
    return expected
