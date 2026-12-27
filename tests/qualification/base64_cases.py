"""AF-003 answers independent of both production and the host codecs."""

import re
from collections import Counter
from itertools import product

from .encoding_oracles import ALPHABET, canonical64, pad_variants, positional, sextets


def unpack(text: str) -> bytes:
    """Project away unused low bits after positional interpretation, even for aliases."""
    digits = text.rstrip("=")
    count = len(digits) * 6 // 8
    value = positional((ALPHABET.index(c) for c in digits), 64)
    return bytes((value >> (6 * len(digits) - 8 * (i + 1))) & 255 for i in range(count))


def classify(text: str) -> bytes | str:
    if set(text) - set(ALPHABET + "="):
        return "INVALID_ALPHABET"
    if len(text) % 4:
        return "INVALID_LENGTH"
    if not re.fullmatch(r"[A-Za-z0-9+/]*={0,2}", text):
        return "INVALID_PADDING"
    if not canonical64(text):
        return "NONZERO_PAD_BITS"
    return unpack(text)


def substitutions():
    for control in ("+///", "/wA=", "Zg=="):
        for index, code in product(range(4), range(128)):
            yield control, index, code, control[:index] + chr(code) + control[index + 1 :]


def short_groups():
    for width in range(3):
        for digits in product(range(256), repeat=width):
            raw = bytes(digits)
            yield raw, sextets(raw), tuple(pad_variants(raw)) if raw else ()


def reconcile_group(raw: bytes, texts: tuple[str, ...]):
    # Independently enumerate the interval of sextet integers sharing the
    # same high payload bits. Each spelling, canonical included, occurs once.
    width = len(raw)
    radix = (1, 16, 4)[width]
    start = positional(raw, 256) * radix
    actual: Counter[int] = Counter()
    for text in texts:
        assert len(text) == (4 if width else 0)
        assert text.endswith("=" * (-width % 3)) and text.count("=") == -width % 3
        assert unpack(text) == raw
        actual[positional((ALPHABET.index(c) for c in text.rstrip("=")), 64)] += 1
    assert actual == Counter(range(start, start + radix))


def reconcile_short(seen: Counter[bytes], aliases: Counter[int]):
    expected = Counter([b""])
    expected.update(bytes([i]) for i in range(256))
    expected.update(bytes(divmod(i, 256)) for i in range(65536))
    assert seen == expected and seen.total() == 65793
    assert aliases == {1: 3840, 2: 196608}
