"""Exercise each external answer in every permitted elementary algorithm domain."""

from collections import Counter
from itertools import accumulate

from git_crypto_migrate.primitives import hashing as api
from git_crypto_migrate.types.dimensions import ByteLength
from git_crypto_migrate.types.hashing import Digest, DigestAlgorithm, GitHash, ObjectFormat
from git_crypto_migrate.types.u64 import U64

from ..qualification.hash_cases import compositions, vectors
from ..qualification.hash_vectors import Answer, partitions


def verify(a: Answer, git: bool, parts: tuple[bytes, ...] | None):
    n = ByteLength(magnitude=U64(value=a.size))
    if git:
        fmt = ObjectFormat(a.algorithm)
        value = (
            api.hash_git(format=fmt, data=a.message, limit=n)
            if parts is None
            else api.hash_git_chunks(format=fmt, chunks=iter(parts), expected=n, limit=n)
        )
        assert type(value) is GitHash and value.format is fmt
        assert type(value.raw) is bytes and value.raw == a.digest
    else:
        alg = DigestAlgorithm(a.algorithm)
        result = (
            api.hash_digest(algorithm=alg, data=a.message, limit=n)
            if parts is None
            else api.hash_digest_chunks(algorithm=alg, chunks=iter(parts), expected=n, limit=n)
        )
        assert type(result) is Digest and result.algorithm is alg
        assert type(result.raw) is bytes and result.raw == a.digest


def test_answers():
    counts: Counter[str] = Counter()
    for a in vectors():
        for git in [True, False] if a.algorithm == "sha256" else [a.algorithm == "sha1"]:
            verify(a, git, None)
            counts["whole"] += 1
            schedules: Counter[str] = Counter()
            splits: Counter[int] = Counter()
            for label, parts in partitions(a.message):
                assert b"".join(parts) == a.message
                verify(a, git, parts)
                schedules[label] += 1
                if label == "split":
                    assert len(parts) == 2
                    splits[len(parts[0])] += 1
            expected = {"once": 1, "empty": 1, "stride-17": 1, "stride-73": 1}
            if a.source != "TEST3":
                assert splits == Counter(range(a.size + 1))
                expected.update(split=a.size + 1, octets=1)
            assert schedules == expected
            counts.update(schedules)
    # Phase 1B.3 has 77, 77 and 141 rows. Add 276 messages per algorithm.
    assert counts == {
        "whole": 1476,
        "split": 35868,
        "once": 1476,
        "empty": 1476,
        "octets": 1472,
        "stride-17": 1476,
        "stride-73": 1476,
    }


def test_short_partitions():
    seen: Counter[tuple[str, bool, int, int, int]] = Counter()
    for a in vectors():
        if a.source != "ShortMsg" or not 1 <= a.size <= 8:
            continue
        for git in (False, True):
            if (git and a.algorithm == "sha512") or (not git and a.algorithm == "sha1"):
                continue
            for parts in compositions(a.message):
                mask = sum(1 << (end - 1) for end in accumulate(map(len, parts[:-1])))
                for gap in range(-1, len(parts) + 1):
                    chunks = parts if gap < 0 else (*parts[:gap], b"", *parts[gap:])
                    verify(a, git, chunks)
                    seen[a.algorithm, git, a.size, mask, gap] += 1
    expected = Counter(
        (alg, git, n, mask, gap)
        for alg, git in (("sha1", True), ("sha256", True), ("sha256", False), ("sha512", False))
        for n in range(1, 9)
        for mask in range(2 ** (n - 1))
        for gap in range(-1, mask.bit_count() + 2)
    )
    assert seen == expected and seen.total() == 6136
