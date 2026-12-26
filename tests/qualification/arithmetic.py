"""Phase 1C.3 interface inventory and expectations, independent of production."""

from collections.abc import Iterator
from typing import NamedTuple

from .dimensional_roles import ROLES
from .math_oracles import arithmetic
from .math_vectors import M, Operation, substitutions


class Signature(NamedTuple):
    fixture: str
    function: str
    names: tuple[str, ...]
    inputs: tuple[str, ...]
    limit: str
    result: str


PAIR = ("left", "right")
SIGNATURES = (
    Signature("add", "add_u64", PAIR, ("U64", "U64"), "U64", "U64"),
    Signature("subtract", "subtract_u64", PAIR, ("U64", "U64"), "U64", "U64"),
    Signature("multiply", "multiply_u64", PAIR, ("U64", "U64"), "U64", "U64"),
    Signature(
        "advance",
        "advance_offset",
        ("offset", "length"),
        ("ByteOffset", "ByteLength"),
        "ByteOffset",
        "ByteOffset",
    ),
    Signature(
        "distance",
        "distance",
        ("start", "end"),
        ("ByteOffset", "ByteOffset"),
        "ByteLength",
        "ByteLength",
    ),
    Signature(
        "lengths", "add_lengths", PAIR, ("ByteLength", "ByteLength"), "ByteLength", "ByteLength"
    ),
    Signature(
        "objects", "add_objects", PAIR, ("ObjectCount", "ObjectCount"), "ObjectCount", "ObjectCount"
    ),
    Signature("edges", "add_edges", PAIR, ("EdgeCount", "EdgeCount"), "EdgeCount", "EdgeCount"),
    Signature(
        "next_index",
        "next_index",
        ("index",),
        ("OccurrenceIndex",),
        "OccurrenceIndex",
        "OccurrenceIndex",
    ),
    Signature(
        "next_record",
        "next_record",
        ("ordinal",),
        ("RecordOrdinal",),
        "RecordOrdinal",
        "RecordOrdinal",
    ),
    Signature(
        "storage",
        "storage_size",
        ("count", "rate"),
        ("ObjectCount", "BytesPerObject"),
        "ByteLength",
        "ByteLength",
    ),
)
TYPES = ("U64", *ROLES)


def classify(op: Operation, args: tuple[int, ...], bound: int) -> int | str:
    """Refine the original answer by testing the mathematical result against M."""
    answer = arithmetic(op, args, bound)
    if answer == "lower":
        return "UNDERFLOW"
    if answer == "upper":
        return "OVERFLOW" if arithmetic(op, args, M) == "upper" else "LIMIT_EXCEEDED"
    return answer


def wrong_roles() -> Iterator[tuple[str, int, str, int]]:
    """Adapt the established operand substitutions and add result-domain bounds."""
    for op, args, changed in substitutions():
        if op.name in {"contains", "range"} or not set(changed) <= set(TYPES):
            continue
        slot = next(i for i, role in enumerate(op.inputs) if changed[i] != role)
        yield op.name, slot, changed[slot], args[slot]
    for sig in SIGNATURES:
        for role in TYPES:
            if role != sig.limit:
                for n in (0, 1):
                    yield sig.fixture, len(sig.inputs), role, n
