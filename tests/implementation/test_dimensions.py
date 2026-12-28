"""Nominal separation and construction controls for Phase 1A §2."""

import ast
import operator
from collections import Counter
from dataclasses import FrozenInstanceError, fields
from itertools import permutations
from pathlib import Path
from typing import Any, get_type_hints

import pytest
from hypothesis import given
from hypothesis import strategies as st

from git_crypto_migrate.types import dimensions
from git_crypto_migrate.types.u64 import U64
from git_crypto_migrate.types.utf8 import ScalarCount

from ..qualification.dimensional_roles import (
    CROSS_ROLE,
    CURRENT,
    CURRENT_PAIRS,
    ROLES,
    SCALAR_PAIRS,
)
from ..qualification.math_vectors import ARITHMETIC, INVALID, MEMBERSHIP, POWERS, SPAN, M


def test_inventory():
    inputs = {name for op in (*ARITHMETIC, SPAN, *MEMBERSHIP) for name in op.inputs}
    assert inputs == {*ROLES, "U64", "OccurrenceCount", "RecordCount"}
    assert len(ROLES) == len(set(ROLES)) == 7
    assert len(CROSS_ROLE) == 42
    assert inputs == {*CURRENT, "U64"}
    assert len(CURRENT_PAIRS) == 72 and CROSS_ROLE < CURRENT_PAIRS
    assert len(SCALAR_PAIRS) == 18
    tree = ast.parse(Path(dimensions.__file__).read_bytes())
    declared = [node.name for node in tree.body if isinstance(node, ast.ClassDef)]
    assert Counter(declared) == Counter(CURRENT)
    classes = {
        name: cls
        for name, cls in vars(dimensions).items()
        if isinstance(cls, type) and cls.__module__ == dimensions.__name__
    }
    assert set(classes) == set(CURRENT)
    assert len(set(classes.values())) == 9
    for name, cls in classes.items():
        assert cls.__name__ == name and cls.__bases__ == (object,)
        assert [field.name for field in fields(cls)] == ["magnitude"]
        assert get_type_hints(cls) == {"magnitude": U64}
        assert vars(cls)["__slots__"] == ("magnitude",)


def values(n: int):
    shared = U64(value=n)
    keys: list[object] = [n, shared]
    for role in CURRENT:
        cls = getattr(dimensions, role)
        a = cls(magnitude=shared)
        b = cls(magnitude=U64(value=n))
        assert type(a) is cls and type(b) is cls
        assert type(a.magnitude) is U64 and a.magnitude is shared
        assert a.magnitude.value == n
        assert a == b and hash(a) == hash(b)
        assert a != cls(magnitude=U64(value=M - n))
        assert {a: role}[b] == role
        assert a != shared and a != n
        keys.append(a)
    assert len(set(keys)) == 11
    lookup = {key: i for i, key in enumerate(keys)}
    assert len(lookup) == 11 and [lookup[key] for key in keys] == list(range(11))


def test_literal_values():
    for n in (0, 1, M, *POWERS):
        if n <= M:
            values(n)


@given(st.integers(0, M))
def test_generated_values(n: int):
    values(n)


@pytest.mark.parametrize("role", CURRENT)
def test_interface(role: str):
    cls = getattr(dimensions, role)
    n = U64(value=1)
    a = cls(magnitude=n)
    assert not hasattr(a, "__dict__")
    with pytest.raises(TypeError):
        cls(n)
    with pytest.raises(TypeError):
        cls()
    with pytest.raises(FrozenInstanceError):
        a.magnitude = U64(value=2)
    with pytest.raises(FrozenInstanceError):
        del a.magnitude
    assert a.magnitude is n
    for convert in (int, operator.index):
        with pytest.raises(TypeError):
            convert(a)
    for compare in (operator.lt, operator.le, operator.gt, operator.ge):
        with pytest.raises(TypeError):
            compare(a, cls(magnitude=U64(value=2)))


def reject(cls: Any, wrong: object):
    with pytest.raises(TypeError) as failure:
        cls(magnitude=wrong)
    assert type(failure.value) is TypeError


@pytest.mark.parametrize("role", CURRENT)
def test_constituents(role: str):
    cls = getattr(dimensions, role)
    derived = type("Derived", (U64,), {})
    for n in (0, 1, M):
        assert cls(magnitude=U64(value=n)).magnitude.value == n
        reject(cls, n)
        reject(cls, derived(value=n))
    for good, bad, _ in INVALID:
        assert cls(magnitude=U64(value=good)).magnitude.value == good
        reject(cls, bad)

    calls = []

    def trap(*args: object):
        calls.append("callback")
        raise RuntimeError("unexpected callback")

    class Hostile:
        __int__ = __index__ = __float__ = __bool__ = trap
        __lt__ = __le__ = __gt__ = __ge__ = __eq__ = __ne__ = trap
        __repr__ = __str__ = __format__ = __hash__ = trap
        value = property(trap)

    reject(cls, Hostile())
    assert not calls


@pytest.mark.parametrize("n", (0, 1, M))
def test_separation(n: int):
    magnitude = U64(value=n)
    controls = {name: getattr(dimensions, name)(magnitude=magnitude) for name in CURRENT}
    controls["ScalarCount"] = ScalarCount(magnitude=magnitude)
    assert len(set(controls.values())) == 10
    for value in controls.values():
        assert value.magnitude is magnitude
        reject(type(value), value)
    seen = []
    for target, source in permutations(controls, 2):
        left, right = controls[target], controls[source]
        assert left != right
        reject(type(left), right)
        seen.append((target, source))
    assert Counter(seen) == Counter(CURRENT_PAIRS | SCALAR_PAIRS)
