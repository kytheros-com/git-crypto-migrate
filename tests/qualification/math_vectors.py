"""Phase 1A §§2–3. Labels describe observations, never production types."""

from itertools import product
from typing import NamedTuple

M = 18446744073709551615
POWERS = tuple((1 << k) + delta for k in range(65) for delta in (-1, 0, 1))


class Integer(int):
    pass


class Convertible:
    def __int__(self) -> int:
        return 1


class Indexable:
    def __index__(self) -> int:
        return 1


# Passing magnitude followed by a single replacement and its failure category.
INVALID: tuple[tuple[int, object, str], ...] = (
    (0, -1, "domain"),
    (M, M + 1, "domain"),
    (M, M + 2, "domain"),
    (0, False, "type"),
    (1, True, "type"),
    (1, Integer(1), "type"),
    (1, 1.0, "type"),
    (1, 1.5, "type"),
    (1, Convertible(), "type"),
    (1, Indexable(), "type"),
    (1, "1", "type"),
    (1, b"1", "type"),
    (0, None, "type"),
    (0, [], "type"),
)


class Operation(NamedTuple):
    name: str
    inputs: tuple[str, ...]
    output: str


ADD = Operation("add", ("U64", "U64"), "U64")
SUB = Operation("subtract", ("U64", "U64"), "U64")
MUL = Operation("multiply", ("U64", "U64"), "U64")
ADVANCE = Operation("advance", ("ByteOffset", "ByteLength"), "ByteOffset")
DISTANCE = Operation("distance", ("ByteOffset", "ByteOffset"), "ByteLength")
LENGTHS = Operation("lengths", ("ByteLength", "ByteLength"), "ByteLength")
OBJECTS = Operation("objects", ("ObjectCount", "ObjectCount"), "ObjectCount")
EDGES = Operation("edges", ("EdgeCount", "EdgeCount"), "EdgeCount")
NEXT_INDEX = Operation("next_index", ("OccurrenceIndex",), "OccurrenceIndex")
NEXT_RECORD = Operation("next_record", ("RecordOrdinal",), "RecordOrdinal")
STORAGE = Operation("storage", ("ObjectCount", "BytesPerObject"), "ByteLength")
ARITHMETIC = (
    ADD,
    SUB,
    MUL,
    ADVANCE,
    DISTANCE,
    LENGTHS,
    OBJECTS,
    EDGES,
    NEXT_INDEX,
    NEXT_RECORD,
    STORAGE,
)

# Originally fixture-only. Phase 1C.14 retains this position-first fixture order.
MEMBERSHIP = (
    Operation("contains", ("OccurrenceIndex", "OccurrenceCount"), "bool"),
    Operation("contains", ("RecordOrdinal", "RecordCount"), "bool"),
)
SPAN = Operation("range", ("ByteOffset", "ByteLength"), "ByteRange")


class Case(NamedTuple):
    op: Operation
    args: tuple[int, ...]
    bound: int
    expected: int | str  # magnitude or rejection reason


# Hand answers, including (2**32 - 1)(2**32 + 1) = 2**64 - 1.
PAIRS = (
    (Case(ADD, (M - 1, 1), M, M), Case(ADD, (M, 1), M, "upper")),
    (Case(SUB, (M, M), M, 0), Case(SUB, (M - 1, M), M, "lower")),
    (Case(SUB, (9, 2), 7, 7), Case(SUB, (10, 2), 7, "upper")),
    (Case(MUL, (4294967295, 4294967297), M, M), Case(MUL, (4294967296, 4294967297), M, "upper")),
    (Case(MUL, (1, 2**63), M, 2**63), Case(MUL, (2, 2**63), M, "upper")),
    (Case(MUL, (M, 1), M, M), Case(MUL, (M, M), M, "upper")),
    (Case(ADVANCE, (1, 6), 7, 7), Case(ADVANCE, (1, 7), 7, "upper")),
    (Case(DISTANCE, (7, 7), M, 0), Case(DISTANCE, (7, 6), M, "lower")),
    (Case(LENGTHS, (M, 0), M, M), Case(LENGTHS, (M, 1), M, "upper")),
    (Case(OBJECTS, (3, 4), 7, 7), Case(OBJECTS, (3, 5), 7, "upper")),
    (Case(EDGES, (4, 3), 7, 7), Case(EDGES, (5, 3), 7, "upper")),
    (Case(NEXT_INDEX, (M - 1,), M, M), Case(NEXT_INDEX, (M,), M, "upper")),
    (Case(NEXT_RECORD, (M - 1,), M, M), Case(NEXT_RECORD, (M,), M, "upper")),
    (Case(STORAGE, (2, 3), 6, 6), Case(STORAGE, (2, 4), 6, "upper")),
)


def substitutions():
    """Yield a valid call and one changed role, retaining all magnitudes."""
    operations = (*ARITHMETIC, SPAN, *MEMBERSHIP)
    roles = sorted({role for op in operations for role in op.inputs})
    for op in operations:
        controls = [(n,) * len(op.inputs) for n in (0, 1)]
        if op in MEMBERSHIP:
            controls = [(0, 1), (1, 2), (0, 0)]
        for args in controls:
            for i, role in enumerate(op.inputs):
                for wrong in roles:
                    if wrong != role:
                        yield op, args, op.inputs[:i] + (wrong,) + op.inputs[i + 1 :]


def small_cases():
    for op in ARITHMETIC:
        for bound in range(8):
            for args in product(range(9), repeat=len(op.inputs)):
                yield op, args, bound


# Terms, inclusive ceiling, successive accepted totals, first failure if any.
PREFIXES = (
    ((2, 3, 2), 7, (2, 5, 7), None),
    ((2, 3, 3), 7, (2, 5), "upper"),
    ((M, 0), M, (M, M), None),
    ((M, 1), M, (M,), "upper"),
)


class Range(NamedTuple):
    offset: int
    length: int
    extent: int | None = None
    occurrence: bool = False


# Each result is the exclusive end or the sole failed condition.
RANGES = (
    (Range(M, 0), M, Range(M, 1), "overflow"),
    (Range(M - 1, 1, M, True), M, Range(M - 1, 0, M, True), "empty"),
    (Range(M, 0, M), M, Range(M, 0, M, True), "empty"),
    (Range(1, 6, 7), 7, Range(1, 7, 7), "extent"),
    (Range(0, 0, 0), 0, Range(0, 1, 0), "extent"),
    (Range(0, 0, 0), 0, Range(1, 0, 0), "extent"),
    (Range(0, 1, 1, True), 1, Range(0, 2, 1, True), "extent"),
)


class Conversion(NamedTuple):
    value: int
    host: int
    limit: int
    extent: int | None = None
    is_index: bool = False


H = 9223372036854775807
CONVERSIONS = (
    (Conversion(M, M + 1, M + 1), Conversion(M + 1, M + 1, M + 1), "representation"),
    (Conversion(H, H, M), Conversion(H + 1, H, M), "host"),
    (Conversion(M, M, M), Conversion(M, H, M), "host"),
    (Conversion(7, H, 7), Conversion(8, H, 7), "limit"),
    (Conversion(7, H, M, 7), Conversion(8, H, M, 7), "extent"),
    (Conversion(7, H, M, 7), Conversion(7, H, M, 7, True), "index"),
    (Conversion(0, H, M, 0), Conversion(0, H, M, 0, True), "index"),
    (Conversion(6, H, M, 7, True), Conversion(7, H, M, 7, True), "index"),
)

# (member, population), then a single mutation losing membership.
POSITIONS = (
    ((0, 1), (0, 0)),
    ((6, 7), (7, 7)),
    ((M - 1, M), (M, M)),
)
