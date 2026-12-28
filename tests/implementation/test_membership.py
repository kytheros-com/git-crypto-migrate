"""Membership and successor evidence from Phase 1B.1 and unbounded integers."""

from collections import Counter
from itertools import product
from math import comb

import pytest
from hypothesis import given
from hypothesis import strategies as st

from git_crypto_migrate.primitives import arithmetic, membership
from git_crypto_migrate.types import dimensions
from git_crypto_migrate.types.arithmetic import ArithmeticFailure
from git_crypto_migrate.types.u64 import U64

from ..qualification import math_vectors as v
from ..qualification.math_oracles import arithmetic as answer

M = 2**64 - 1
BOUNDARIES = (0, 1, 2, 2**63 - 1, 2**63, 2**63 + 1, M - 2, M - 1, M)
FAMILIES = {
    "OccurrenceCount": ("OccurrenceIndex", "index", "contains_occurrence", v.NEXT_INDEX),
    "RecordCount": ("RecordOrdinal", "ordinal", "contains_record", v.NEXT_RECORD),
}


def evaluate(role: str, n: int, i: int) -> bool:
    position, key, name, op = FAMILIES[role]
    count = getattr(dimensions, role)(magnitude=U64(value=n))
    cls = getattr(dimensions, position)
    pos = cls(magnitude=U64(value=i))
    predicate = getattr(membership, name)
    actual = predicate(count=count, **{key: pos})
    assert actual is (i in range(n))
    if actual:
        successor = getattr(arithmetic, op.name)
        result = successor(**{key: pos}, limit=cls(magnitude=U64(value=M)))
        expected = answer(op, (i,), M)
        assert type(result) is cls
        assert result.magnitude.value == expected == i + 1 <= n
        assert predicate(count=count, **{key: result}) is (i + 1 < n)
        assert successor(**{key: pos}, limit=pos) is ArithmeticFailure.LIMIT_EXCEEDED
    return actual


@pytest.mark.parametrize("role", FAMILIES)
def test_fixtures(role: str):
    position, key, name, op = FAMILIES[role]
    assert v.Operation("contains", (position, role), "bool") in v.MEMBERSHIP
    for good, bad in v.POSITIONS:
        assert evaluate(role, *reversed(good)) is True
        assert evaluate(role, *reversed(bad)) is False
    cls = getattr(dimensions, position)
    maximum = cls(magnitude=U64(value=M))
    assert (
        getattr(arithmetic, op.name)(**{key: maximum}, limit=maximum) is ArithmeticFailure.OVERFLOW
    )
    assert getattr(dimensions, role)(magnitude=U64(value=M)).magnitude.value == M
    with pytest.raises(ValueError):
        U64(value=M + 1)


@pytest.mark.parametrize("role", FAMILIES)
def test_square(role: str):
    seen: Counter[tuple[int, int]] = Counter()
    totals: Counter[bool] = Counter()
    equal = 0
    for n, i in product(range(256), repeat=2):
        totals[evaluate(role, n, i)] += 1
        seen[n, i] += 1
        equal += n == i
    assert seen == Counter(divmod(k, 256) for k in range(65536))
    assert len(seen) == seen.total() == 65536
    assert equal == 256
    # Each unordered unequal pair gives exactly one member and one nonmember.
    assert totals[True] == comb(256, 2) == 32640
    assert totals[False] == comb(256, 2) + equal == 32896


@pytest.mark.parametrize("role", FAMILIES)
def test_boundaries(role: str):
    for n in BOUNDARIES:
        for i in sorted({*BOUNDARIES, n - 1, n + 1}):
            if 0 <= i <= M:
                evaluate(role, n, i)


whole = st.integers(0, M)


@pytest.mark.parametrize("role", FAMILIES)
@given(n=whole, i=whole, other=whole)
def test_full_width(role: str, n: int, i: int, other: int):
    assert evaluate(role, 0, i) is False
    assert evaluate(role, n, M) is False
    assert evaluate(role, n, n) is False
    if n:
        assert evaluate(role, n, n - 1) is True
        member = min(i, n - 1)
        assert evaluate(role, n, member)
        assert evaluate(role, max(n, other), member)
        assert evaluate(role, n, min(member, other))
    assert evaluate(role, n, i) is (i < n)
