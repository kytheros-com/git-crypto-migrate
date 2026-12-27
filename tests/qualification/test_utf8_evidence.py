"""Check exhaustive UTF-8 evidence without using the host codec."""

from collections import Counter

from . import utf8_cases as v
from .encoding_vectors import UTF8


def test_points():
    seen = bytearray(1114112)
    counts: Counter[int] = Counter()
    for n, wire, invalid in v.points():
        assert invalid == (55296 <= n < 57344)
        width = len(wire)
        if width == 1:
            assert wire == bytes([n])
        else:
            assert wire == v.spelling(n, width)
        counts[0 if invalid else width] += 1
        assert seen[n] == 0
        seen[n] = 1 if invalid else width + 1
    v.verify_points(seen, counts)


def test_short():
    seen: Counter[bytes] = Counter()
    counts: Counter[str] = Counter()
    for data in v.short():
        result = v.short_answer(data)
        if isinstance(result, tuple):
            assert b"".join(v.scalar_bytes(n) for n in result) == data
        seen[data] += 1
        counts[v.category(result)] += 1
    v.reconcile_short(seen, counts)


def test_literals():
    for text, wire in UTF8:
        assert b"".join(v.scalar_bytes(ord(c)) for c in text) == wire
