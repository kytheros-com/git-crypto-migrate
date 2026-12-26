"""Byte-only SHA qualification data. See README for archive and record selection."""

import csv
from collections.abc import Iterator
from pathlib import Path
from typing import NamedTuple

from .math_vectors import H, M

TABLE = Path(__file__).with_name("sha.csv")
# AF-003 and Phase 1A §2. Role, algorithm family, algorithm and byte width.
BINDINGS = (
    ("source", "ObjectFormat", "sha1", 20),
    ("destination", "ObjectFormat", "sha1", 20),
    ("source", "ObjectFormat", "sha256", 32),
    ("destination", "ObjectFormat", "sha256", 32),
    ("digest", "DigestAlgorithm", "sha256", 32),
    ("digest", "DigestAlgorithm", "sha512", 64),
)
PROHIBITED = (("source", "sha512"), ("destination", "sha512"), ("digest", "sha1"))


class Answer(NamedTuple):
    algorithm: str
    source: str
    bits: int | None
    size: int
    message: bytes
    digest: bytes


def answers() -> Iterator[Answer]:
    with TABLE.open(encoding="ascii", newline="") as stream:
        for row in csv.DictReader(stream):
            bits = int(row["bits"]) if row["bits"] else None
            size = int(row["bytes"])
            msg = row["message"]
            raw = b"a" * 1_000_000 if msg == "repeat-61" else bytes.fromhex(msg)
            yield Answer(row["algorithm"], row["source"], bits, size, raw, bytes.fromhex(row["md"]))


def partitions(data: bytes) -> Iterator[tuple[str, tuple[bytes, ...]]]:
    yield "once", (data,)
    yield "empty", (b"", data, b"", b"")
    if len(data) <= 326:
        yield "octets", tuple(bytes([n]) for n in data)
        for cut in range(len(data) + 1):
            yield "split", (data[:cut], data[cut:])
    for step in (17, 73):
        # Fixed, reproducible cuts. Cap the number of updates on TEST3.
        stride = step if len(data) <= 326 else step * 1024
        yield f"stride-{step}", tuple(data[i : i + stride] for i in range(0, len(data), stride))


FIPS = {"sha1": 2**61 - 1, "sha256": 2**61 - 1, "sha512": 2**125 - 1}
TARGETS = {**FIPS, "u64": M, "host": H, "policy": 17}


class Length(NamedTuple):
    target: str
    kind: str
    updates: tuple[int, ...]
    total: int
    accepted: bool


def lengths() -> Iterator[Length]:
    """Each row isolates one ceiling. Prefixes count toward the same byte total."""
    for target, cap in TARGETS.items():
        yield Length(target, "below", (cap - 1,), cap - 1, True)
        yield Length(target, "exact", (cap,), cap, True)
        yield Length(target, "over", (cap + 1,), cap + 1, False)
        yield Length(target, "empty", (cap, 0), cap, True)
        yield Length(target, "late", (cap, 1), cap + 1, False)
        yield Length(target, "header", (8, cap - 8), cap, True)
        yield Length(target, "header-over", (8, cap - 7), cap + 1, False)


class Scenario(NamedTuple):
    stage: str
    fault: str
    expected: str
    requested: tuple[bytes, ...]
    consumed: int
    publish: bool = False


# Successful controls use the same requested bytes with the fault removed.
ABC = (b"a", b"bc")
SCENARIOS = (
    Scenario("select", "unsupported", "unsupported", ABC, 0),
    Scenario("open", "unavailable", "unavailable", ABC, 0),
    Scenario("init", "initialization", "provider", ABC, 0),
    Scenario("update", "first", "provider", ABC, 0),
    Scenario("update", "second", "provider", ABC, 1),
    Scenario("finish", "finalization", "provider", ABC, 3),
    Scenario("result", "width", "invalid-output", ABC, 3),
    Scenario("result", "type", "invalid-output", ABC, 3),
    Scenario("read", "interrupted", "incomplete", (), 0),
    Scenario("read", "early-end", "incomplete", ABC, 1),
    Scenario("update", "exhausted", "resource", ABC, 1),
    Scenario("finish", "none", "success", (), 0, True),
    Scenario("finish", "none", "success", ABC, 3, True),
)
