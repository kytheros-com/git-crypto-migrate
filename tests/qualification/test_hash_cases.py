"""Check supplemental GnuPG records and independent partition inventories."""

import hashlib
from collections import Counter
from itertools import accumulate, product

from .hash_cases import TABLE, compositions, vectors


def test_supplement():
    assert (
        hashlib.sha256(TABLE.read_bytes()).hexdigest()
        == "a65c9df177559a8a11e66c046ebaf7c9b5ae262c73cf481cefba98469b6bcaf3"
    )
    sizes = {n + offset for n in (64, 128, 192, 256) for offset in (-1, 0, 1)}
    sizes.update((55, 56, 111, 112, 183, 184, 239, 240))
    messages = [bytes([b]) for b in range(256)] + [(bytes(range(256)) * 2)[:n] for n in sizes]
    seen: Counter[tuple[str, bytes]] = Counter()
    for a in vectors():
        if a.source == "supplement":
            assert len(a.digest) == {"sha1": 20, "sha256": 32, "sha512": 64}[a.algorithm]
            seen[a.algorithm, a.message] += 1
    assert seen == Counter(product(("sha1", "sha256", "sha512"), messages))
    assert seen.total() == 828


def test_compositions():
    for n in range(1, 9):
        seen: Counter[int] = Counter()
        for parts in compositions(bytes(range(n))):
            assert all(parts) and b"".join(parts) == bytes(range(n))
            seen[sum(1 << (end - 1) for end in accumulate(map(len, parts[:-1])))] += 1
        assert seen == Counter(range(2 ** (n - 1)))
