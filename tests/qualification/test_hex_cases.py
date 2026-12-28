"""Reconcile multiplicities by independent big-endian place values."""

from collections import Counter
from itertools import product

from .encoding_vectors import TAGS
from .hex_cases import nibbles, octets, patterns, spelling, substitutions, unpack


def test_populations():
    for width in (20, 32, 64):
        controls = list(patterns(width))
        assert len(controls) == len(set(controls)) == 7
        for raw, body in controls:
            assert len(raw) == width and spelling(raw) == body and unpack(body) == raw
        for bits, values in ((8, octets(width)), (4, map(unpack, nibbles(width)))):
            places = 8 * width // bits
            expected = Counter(
                n << shift for shift in range(0, 8 * width, bits) for n in range(1 << bits)
            )
            observed = Counter(int.from_bytes(raw, "big") for raw in values)
            assert observed == expected and observed[0] == places
            assert observed.total() == places * (1 << bits)


def test_substitutions():
    for _, tag, width in TAGS:
        text = tag + "a5" * width
        seen: Counter[tuple[int, int]] = Counter()
        for i, n, changed in substitutions(text):
            assert len(changed) == len(text) and ord(changed[i]) == n
            assert changed[:i] + changed[i + 1 :] == text[:i] + text[i + 1 :]
            seen[i, n] += 1
        assert seen == Counter(product(range(len(text)), range(128)))
