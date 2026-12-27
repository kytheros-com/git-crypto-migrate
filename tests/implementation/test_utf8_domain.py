"""Bounded-memory production qualification over the complete scalar and short-byte domains."""

from collections import Counter

from git_crypto_migrate.primitives.utf8 import decode_utf8, encode_utf8
from git_crypto_migrate.types.dimensions import ByteLength
from git_crypto_migrate.types.u64 import U64
from git_crypto_migrate.types.utf8 import ScalarCount, Utf8Failure

from ..qualification import utf8_cases as v


def test_points():
    limits = tuple(ByteLength(magnitude=U64(value=i)) for i in range(5))
    one = ScalarCount(magnitude=U64(value=1))
    seen = bytearray(1114112)
    counts: Counter[int] = Counter()
    for n, wire, invalid in v.points():
        text = chr(n)
        if invalid:
            assert encode_utf8(text="\ud7ff", limit=limits[3]) == b"\xed\x9f\xbf"
            assert decode_utf8(data=b"\xed\x9f\xbf", limit=one) == "\ud7ff"
        encoded = encode_utf8(text=text, limit=limits[len(wire)])
        decoded = decode_utf8(data=wire, limit=one)
        if invalid:
            assert encoded is Utf8Failure.NON_SCALAR_TEXT
            assert decoded is Utf8Failure.ENCODED_SURROGATE
            width = 0
        else:
            assert type(encoded) is bytes and encoded == wire
            assert type(decoded) is str and decoded == text
            width = len(encoded)
        assert seen[n] == 0
        seen[n] = width + 1
        counts[width] += 1
    v.verify_points(seen, counts)


def test_short():
    seen: Counter[bytes] = Counter()
    counts: Counter[str] = Counter()
    limit = ScalarCount(magnitude=U64(value=2))
    for data in v.short():
        expected = v.short_answer(data)
        result = decode_utf8(data=data, limit=limit)
        if isinstance(expected, str):
            assert result is Utf8Failure[expected]
        else:
            assert type(result) is str and tuple(map(ord, result)) == expected
        seen[data] += 1
        counts[v.category(expected)] += 1
    v.reconcile_short(seen, counts)
