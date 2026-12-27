"""Reconcile RFC and AF literals, sextet intervals and ASCII mutations."""

from collections import Counter

from .base64_cases import classify, reconcile_group, reconcile_short, short_groups, substitutions
from .encoding_oracles import canonical64, sextets
from .encoding_vectors import BASE64, BASE64_ERRORS


def test_literals():
    for raw, text in BASE64:
        assert classify(text) == raw and sextets(raw) == text
    for _, good, bad in BASE64_ERRORS:
        assert isinstance(classify(good), bytes)
        assert isinstance(classify(bad), str)


def test_groups():
    seen: Counter[bytes] = Counter()
    aliases: Counter[int] = Counter()
    for raw, text, others in short_groups():
        assert canonical64(text)
        assert all(not canonical64(alias) for alias in others)
        reconcile_group(raw, (text, *others))
        seen[raw] += 1
        if raw:
            aliases[len(raw)] += len(others)
    reconcile_short(seen, aliases)


def test_ascii():
    seen = []
    for control, index, code, text in substitutions():
        result = classify(text)
        assert isinstance(result, bytes) == canonical64(text)
        if isinstance(result, bytes):
            assert sextets(result) == text
        seen.append((control, index, code))
    assert len(seen) == len(set(seen)) == 1536
