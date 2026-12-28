"""Independent supplemental answers and ordered nonempty partitions."""

import csv
from itertools import combinations, pairwise
from pathlib import Path

from .hash_vectors import Answer, answers

TABLE = Path(__file__).with_name("sha_supplement.csv")


def vectors():
    yield from answers()
    with TABLE.open(encoding="ascii", newline="") as stream:
        for row in csv.DictReader(stream):
            data = bytes.fromhex(row["message"])
            for alg in ("sha1", "sha256", "sha512"):
                yield Answer(alg, "supplement", None, len(data), data, bytes.fromhex(row[alg]))


def compositions(data: bytes):
    n = len(data)
    for count in range(n):
        for cuts in combinations(range(1, n), count):
            yield tuple(data[a:b] for a, b in pairwise((0, *cuts, n)))
