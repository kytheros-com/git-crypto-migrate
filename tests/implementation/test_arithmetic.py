"""Compare public arithmetic to external signatures and direct mathematical results."""

import inspect
import subprocess
import sys
from collections import Counter
from itertools import product
from pathlib import Path
from typing import Any, get_type_hints

import pytest
from hypothesis import given
from hypothesis import strategies as st

from git_crypto_migrate.primitives import arithmetic as api
from git_crypto_migrate.types import dimensions
from git_crypto_migrate.types.arithmetic import ArithmeticFailure
from git_crypto_migrate.types.u64 import U64

from ..qualification import math_vectors as v
from ..qualification.arithmetic import SIGNATURES, TYPES, Signature, classify, wrong_roles
from ..qualification.math_oracles import arithmetic

OPS = {op.name: op for op in v.ARITHMETIC}
SPECS = {s.fixture: s for s in SIGNATURES}
CLASSES: dict[str, Any] = {name: getattr(dimensions, name) for name in TYPES if name != "U64"}
CLASSES["U64"] = U64


def test_inventory():
    assert len(OPS) == len(SPECS) == len(SIGNATURES) == 11
    assert set(OPS) == set(SPECS)
    public = [
        name for name, _ in inspect.getmembers(api, inspect.isfunction) if not name.startswith("_")
    ]
    assert Counter(public) == Counter(s.function for s in SIGNATURES)
    assert set(ArithmeticFailure.__members__) == {"UNDERFLOW", "OVERFLOW", "LIMIT_EXCEEDED"}
    assert len(ArithmeticFailure) == 3
    for s in SIGNATURES:
        op = OPS[s.fixture]
        assert op.inputs == s.inputs and op.output == s.result == s.limit
        fn = getattr(api, s.function)
        params = inspect.signature(fn).parameters
        assert tuple(params) == (*s.names, "limit")
        hints = get_type_hints(fn)
        for param, role in zip(params.values(), (*s.inputs, s.limit), strict=True):
            assert param.kind is inspect.Parameter.KEYWORD_ONLY
            assert param.default is inspect.Parameter.empty
            assert hints[param.name] is CLASSES[role]
        assert hints["return"] == CLASSES[s.result] | ArithmeticFailure


def nominal(role: str, n: int) -> Any:
    magnitude = U64(value=n)
    return magnitude if role == "U64" else CLASSES[role](magnitude=magnitude)


def arguments(s: Signature, args: tuple[int, ...], bound: int) -> dict[str, Any]:
    return {
        name: nominal(role, n)
        for name, role, n in zip(
            (*s.names, "limit"), (*s.inputs, s.limit), (*args, bound), strict=True
        )
    }


def number(value: Any) -> int:
    magnitude = value if type(value) is U64 else value.magnitude
    assert type(magnitude) is U64 and type(magnitude.value) is int
    return magnitude.value


def verify(op: v.Operation, args: tuple[int, ...], bound: int) -> dict[str, Any]:
    s = SPECS[op.name]
    inputs = arguments(s, args, bound)
    expected = classify(op, args, bound)
    result = getattr(api, s.function)(**inputs)
    assert tuple(map(number, inputs.values())) == (*args, bound)
    if isinstance(expected, str):
        assert result is ArithmeticFailure[expected], (op, args, bound)
    else:
        assert type(result) is CLASSES[s.result], (op, args, bound)
        assert number(result) == expected, (op, args, bound)
    return inputs


def test_literals():
    for pair in v.PAIRS:
        for case in pair:
            assert arithmetic(case.op, case.args, case.bound) == case.expected
            verify(case.op, case.args, case.bound)


def test_small():
    count = 0
    for op, args, bound in v.small_cases():
        verify(op, args, bound)
        count += 1
    assert count == 9 * 9 * 9 * 8 + 2 * 9 * 8


def test_extremes():
    points = (0, 1, 2, 6, 7, 8, v.M - 2, v.M - 1, v.M)
    for op in v.ARITHMETIC:
        for args in product(points, repeat=len(op.inputs)):
            for bound in (0, 7, v.M - 1, v.M):
                verify(op, args, bound)


def test_overflow_precedence():
    for op in v.ARITHMETIC:
        if op in (v.SUB, v.DISTANCE):
            continue
        if op in (v.MUL, v.STORAGE):
            args: tuple[int, ...] = (2, 2**63)
        else:
            args = (v.M, 1)[: len(op.inputs)]
        for bound in (0, v.M - 1, v.M):
            assert classify(op, args, bound) == "OVERFLOW"
            inputs = verify(op, args, bound)
            reject(SPECS[op.name], inputs, "limit", bound)


def test_products():
    for op in (v.MUL, v.STORAGE):
        for a, bound in product((2, 3, 7, 2**32 - 1, 2**63), (6, v.M - 1, v.M)):
            q = bound // a
            for b in (max(0, q - 1), q, q + 1):
                verify(op, (a, b), bound)
                verify(op, (b, a), bound)


u64 = st.integers(0, v.M)


@given(u64, u64, u64)
def test_generated(a: int, b: int, limit: int):
    for op in v.ARITHMETIC:
        verify(op, (a, b)[: len(op.inputs)], limit)


@pytest.mark.parametrize("op", (v.ADD, v.LENGTHS, v.OBJECTS, v.EDGES))
def test_accumulation(op: v.Operation):
    add = getattr(api, SPECS[op.name].function)
    for terms, bound, totals, failure in v.PREFIXES:
        limit = nominal(op.output, bound)
        total = nominal(op.output, 0)
        accepted = []
        failed = False
        for term in terms:
            prior = number(total)
            update = add(left=total, right=nominal(op.output, term), limit=limit)
            assert number(total) == prior
            if isinstance(update, ArithmeticFailure):
                expected = classify(op, (prior, term), bound)
                assert isinstance(expected, str) and update is ArithmeticFailure[expected]
                failed = True
                break
            assert type(update) is CLASSES[op.output]
            total = update
            accepted.append(number(total))
        assert tuple(accepted) == totals
        assert number(total) == totals[-1]
        assert failed == (failure == "upper")


def test_intermediate():
    size = api.storage_size(
        count=dimensions.ObjectCount(magnitude=U64(value=2)),
        rate=dimensions.BytesPerObject(magnitude=U64(value=3)),
        limit=dimensions.ByteLength(magnitude=U64(value=6)),
    )
    assert type(size) is dimensions.ByteLength
    end = api.advance_offset(
        offset=dimensions.ByteOffset(magnitude=U64(value=1)),
        length=size,
        limit=dimensions.ByteOffset(magnitude=U64(value=7)),
    )
    assert end == dimensions.ByteOffset(magnitude=U64(value=7))


def reject(s: Signature, inputs: dict[str, Any], key: str, wrong: object):
    with pytest.raises(TypeError) as caught:
        getattr(api, s.function)(**{**inputs, key: wrong})
    assert type(caught.value) is TypeError


def test_substitutions():
    expected = {
        (s.fixture, i, wrong, n)
        for s in SIGNATURES
        for i, role in enumerate((*s.inputs, s.limit))
        for wrong in TYPES
        if wrong != role
        for n in (0, 1)
    }
    cases = list(wrong_roles())
    assert len(expected) == 434
    assert Counter(cases) == Counter(expected)
    controls = {}
    for fixture, i, wrong, n in cases:
        s = SPECS[fixture]
        args = (n,) * len(s.inputs) if i < len(s.inputs) else (0,) * len(s.inputs)
        bound = v.M if i < len(s.inputs) else n
        key = fixture, args, bound
        if key not in controls:
            controls[key] = verify(OPS[fixture], args, bound)
        reject(s, controls[key], (*s.names, "limit")[i], nominal(wrong, n))


def test_invalid_types():
    calls = []

    def trap(*args: object):
        calls.append("called")
        raise RuntimeError("unexpected argument callback")

    class Hostile:
        __int__ = __index__ = __bool__ = __repr__ = __str__ = __hash__ = trap
        __lt__ = __le__ = __gt__ = __ge__ = __eq__ = __ne__ = trap
        value = magnitude = property(trap)

    for s in SIGNATURES:
        args = (0,) * len(s.inputs)
        controls = verify(OPS[s.fixture], args, 1)
        for key, good in controls.items():
            derived = type("Derived", (type(good),), {})
            n = number(good)
            subclass = derived(value=n) if type(good) is U64 else derived(magnitude=good.magnitude)
            for bad in (n, bool(n), None, Hostile(), subclass):
                reject(s, controls, key, bad)
    assert not calls


def test_optimized(tmp_path: Path):
    source = Path(__file__).resolve().parents[2] / "src"
    run = subprocess.run(
        [sys.executable, "-IBO", "-c", OPTIMIZED, str(source)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert run.returncode == 0, run.stderr
    assert run.stdout == "validated\n"


OPTIMIZED = """
import sys
sys.path.insert(0, sys.argv[1])
from git_crypto_migrate.primitives.arithmetic import add_u64, subtract_u64, storage_size
from git_crypto_migrate.types.arithmetic import ArithmeticFailure as F
from git_crypto_migrate.types.dimensions import ObjectCount, BytesPerObject, ByteLength
from git_crypto_migrate.types.u64 import U64
z, one, m = (U64(value=n) for n in (0, 1, 2**64 - 1))
count = ObjectCount(magnitude=z)
rate = BytesPerObject(magnitude=m)
limit = ByteLength(magnitude=z)
if __debug__ or storage_size(count=count, rate=rate, limit=limit) != limit:
    raise SystemExit("zero product")
if add_u64(left=m, right=one, limit=z) is not F.OVERFLOW:
    raise SystemExit("overflow")
if add_u64(left=z, right=one, limit=z) is not F.LIMIT_EXCEEDED:
    raise SystemExit("limit")
if subtract_u64(left=z, right=one, limit=z) is not F.UNDERFLOW:
    raise SystemExit("underflow")
for bad_rate, bad_limit in ((count, limit), (rate, count), (z, limit), (rate, z)):
    try:
        storage_size(count=count, rate=bad_rate, limit=bad_limit)
    except TypeError:
        continue
    raise SystemExit("invalid role")
print("validated")
"""
