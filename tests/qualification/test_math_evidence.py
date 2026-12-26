"""Check fixture consistency independently of any implementation."""

from collections import Counter
from itertools import accumulate, product

import pytest
from hypothesis import given
from hypothesis import strategies as st

from . import math_vectors as v
from .math_oracles import arithmetic, constituent, conversion_failures, range_failures


def differences(left: tuple, right: tuple) -> int:
    return sum(a != b for a, b in zip(left, right, strict=True))


def test_constituents():
    assert v.M == 2**64 - 1
    assert {0, 1, v.M, v.M + 1} <= set(v.POWERS)
    for n in v.POWERS:
        assert constituent(n) == (None if n.bit_length() <= 64 else "domain")
    for good, bad, reason in v.INVALID:
        assert constituent(good) is None
        assert constituent(bad) == reason
        # For each zero product only the replaced constituent may fail.
        for position in (0, 1):
            args = [0, 0]
            args[position] = good
            assert arithmetic(v.MUL, tuple(args), 0) == 0
            replaced: list[object] = list(args)
            replaced[position] = bad
            assert [error for x in replaced if (error := constituent(x))] == [reason]


@pytest.mark.parametrize("good,bad", v.PAIRS)
def test_hand_answers(good: v.Case, bad: v.Case):
    assert good.op == bad.op and good.bound == bad.bound
    assert differences(good.args, bad.args) == 1
    assert type(good.expected) is int and isinstance(bad.expected, str)
    for case in (good, bad):
        assert arithmetic(case.op, case.args, case.bound) == case.expected


# Hand transcription of Phase 1A §§2–3. Keep these tuples independent of Operation.
type Signature = tuple[str, tuple[str, ...], str]

ARITHMETIC: tuple[Signature, ...] = (
    ("add", ("U64", "U64"), "U64"),
    ("subtract", ("U64", "U64"), "U64"),
    ("multiply", ("U64", "U64"), "U64"),
    ("advance", ("ByteOffset", "ByteLength"), "ByteOffset"),
    ("distance", ("ByteOffset", "ByteOffset"), "ByteLength"),
    ("lengths", ("ByteLength", "ByteLength"), "ByteLength"),
    ("objects", ("ObjectCount", "ObjectCount"), "ObjectCount"),
    ("edges", ("EdgeCount", "EdgeCount"), "EdgeCount"),
    ("next_index", ("OccurrenceIndex",), "OccurrenceIndex"),
    ("next_record", ("RecordOrdinal",), "RecordOrdinal"),
    ("storage", ("ObjectCount", "BytesPerObject"), "ByteLength"),
)
SPAN: Signature = ("range", ("ByteOffset", "ByteLength"), "ByteRange")
MEMBERSHIP: tuple[Signature, ...] = (
    ("contains", ("OccurrenceIndex", "OccurrenceCount"), "bool"),
    ("contains", ("RecordOrdinal", "RecordCount"), "bool"),
)
SIGNATURES = (*ARITHMETIC, SPAN, *MEMBERSHIP)
MEMBERSHIP_RESULTS = {(0, 1): True, (1, 2): True, (0, 0): False}


def test_signatures():
    assert len(set(SIGNATURES)) == len(SIGNATURES)
    assert Counter(v.ARITHMETIC) == Counter(ARITHMETIC)
    assert v.SPAN == SPAN
    assert Counter(v.MEMBERSHIP) == Counter(MEMBERSHIP)
    assert {good.op for good, _ in v.PAIRS} == set(v.ARITHMETIC)


def expected_substitutions():
    # Enumerate complete role tuples and filter, independently of slot replacement.
    roles = {role for _, inputs, _ in SIGNATURES for role in inputs}
    for signature in SIGNATURES:
        _, inputs, _ = signature
        controls: tuple[tuple[int, ...], ...]
        if signature in MEMBERSHIP:
            controls = tuple(MEMBERSHIP_RESULTS)
        elif len(inputs) == 1:
            controls = ((0,), (1,))
        else:
            controls = ((0, 0), (1, 1))
        for candidate in product(sorted(roles), repeat=len(inputs)):
            if differences(inputs, candidate) == 1:
                for args in controls:
                    yield signature, args, candidate


def test_roles():
    actual = Counter(v.substitutions())
    expected = Counter(expected_substitutions())
    assert actual == expected
    for (op, args, changed), count in actual.items():
        assert count == 1
        assert all(constituent(n) is None for n in args)
        if op in MEMBERSHIP:
            assert (args[0] < args[1]) is MEMBERSHIP_RESULTS[args]
        elif op == SPAN:
            assert not range_failures(v.Range(*args))
        else:
            assert type(arithmetic(op, args, v.M)) is int
        assert differences(op.inputs, changed) == 1
        assert all(inputs != changed for name, inputs, _ in SIGNATURES if name == op.name)


def test_intermediate_storage_then_advance():
    size = arithmetic(v.STORAGE, (2, 3), v.M)
    assert isinstance(size, int) and size == 6
    assert v.STORAGE.output == v.ADVANCE.inputs[1] == "ByteLength"
    assert arithmetic(v.ADVANCE, (1, size), 7) == 7
    assert v.ADVANCE.output == "ByteOffset"
    # Equal intermediate magnitude from a different computation cannot replace size.
    assert arithmetic(v.OBJECTS, (3, 3), v.M) == size
    assert v.OBJECTS.output != v.ADVANCE.inputs[1]


def test_prefixes():
    for terms, bound, totals, failure in v.PREFIXES:
        prefixes = list(accumulate(terms))
        assert tuple(x for x in prefixes if x <= bound) == totals
        assert len(prefixes) == len(totals) + int(failure is not None)
        if failure:
            assert arithmetic(v.ADD, (totals[-1], terms[-1]), bound) == failure


@pytest.mark.parametrize("good,end,bad,reason", v.RANGES)
def test_ranges(good: v.Range, end: int, bad: v.Range, reason: str):
    assert differences(good, bad) == 1
    for span in (good, bad):
        assert constituent(span.offset) is None and constituent(span.length) is None
        assert span.extent is None or constituent(span.extent) is None
    assert not range_failures(good)
    assert arithmetic(v.ADVANCE, good[:2], v.M) == end
    assert range_failures(bad) == {reason}


@pytest.mark.parametrize("good,bad,reason", v.CONVERSIONS)
def test_conversions(good: v.Conversion, bad: v.Conversion, reason: str):
    assert differences(good, bad) == 1
    assert not conversion_failures(good)
    assert conversion_failures(bad) == {reason}


def check_domain(op: v.Operation, args: tuple[int, ...], bound: int):
    # Cross-check via distance/subtraction duality, repeated units and commutativity.
    result = arithmetic(op, args, bound)
    if op in (v.SUB, v.DISTANCE):
        a, b = args if op == v.SUB else args[::-1]
        if a < b:
            assert result == "lower"
        elif a > b + bound:
            assert result == "upper"
        else:
            assert isinstance(result, int) and result + b == a
    else:
        a, b = (args[0], 1) if len(args) == 1 else args
        if op in (v.MUL, v.STORAGE):
            expected = sum([a] * b) if b <= 8 else b * a
        else:
            expected = b + a
        assert result == (expected if expected in range(bound + 1) else "upper")


def test_small_domains():
    for op, args, bound in v.small_cases():
        check_domain(op, args, bound)


u64 = st.integers(0, v.M)


@given(u64, u64, u64)
def test_full_domains(a: int, b: int, bound: int):
    for op in v.ARITHMETIC:
        check_domain(op, (a, b)[: len(op.inputs)], bound)
    assert ("overflow" in range_failures(v.Range(a, b))) == ((a + b).bit_length() > 64)


@pytest.mark.parametrize("op", v.MEMBERSHIP)
def test_population_boundaries(op: v.Operation):
    assert op.inputs in (("OccurrenceIndex", "OccurrenceCount"), ("RecordOrdinal", "RecordCount"))
    assert op.output == "bool"
    for (i, count), (j, smaller) in v.POSITIONS:
        assert differences((i, count), (j, smaller)) == 1
        assert i in range(count)
        assert j not in range(smaller)


def test_extreme_operands():
    for op in v.ARITHMETIC:
        for bound in (0, 7, v.M):
            for a in (0, 1, v.M - 2, v.M - 1, v.M):
                for b in (0, 1, 2, v.M - 1, v.M):
                    check_domain(op, (a, b)[: len(op.inputs)], bound)
    for n in (v.H - 1, v.H, v.H + 1):
        assert conversion_failures(v.Conversion(n, v.H, v.M)) == ({"host"} if n > v.H else set())
