"""Observe actual substitutions independently at runtime and in strict mypy inputs."""

import ast
import subprocess
import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from git_crypto_migrate.primitives import arithmetic, cursor, membership, ranges, utf8
from git_crypto_migrate.types import cursor as ct
from git_crypto_migrate.types import dimensions
from git_crypto_migrate.types.byte_range import ByteRange
from git_crypto_migrate.types.u64 import U64
from git_crypto_migrate.types.utf8 import ScalarCount

from ..qualification import math_vectors as v
from ..qualification.cursor_signatures import Case
from ..qualification.dimensional_roles import COUNTS, CURRENT
from ..qualification.population_signatures import CALLS, NEW, SUPPLY, required
from .mypy_control import ROOT, check


def alternatives(fn: str, role: str):
    return [s for s in SUPPLY if s != role] if fn in NEW else COUNTS


def values(n: int) -> dict[str, Any]:
    u = U64(value=n)
    vals = {r: getattr(dimensions, r)(magnitude=u) for r in CURRENT}
    vals.update(
        ScalarCount=ScalarCount(magnitude=u),
        U64=u,
        int=n,
        bool=bool(n),
        float=float(n),
        str="a" * n,
        bytes=bytes(n),
        ByteRange=ByteRange(offset=vals["ByteOffset"], length=vals["ByteLength"]),
        Cursor=cursor.complete(backing=bytes(n)),
    )
    return vals


class Hostile:
    def __getattr__(self, name: str):
        raise AssertionError

    def __int__(self):
        raise AssertionError

    __bool__ = __index__ = __int__


@pytest.mark.parametrize("n", [0, 1])
def test_runtime(n: int):
    vals = values(n)
    seen: Counter[Case] = Counter()
    for fn, params in CALLS.items():
        call = next(
            getattr(module, fn)
            for module in (dimensions, ct, arithmetic, membership, cursor, ranges, utf8)
            if hasattr(module, fn)
        )
        args = {k: vals[r] for k, r in params.items()}
        call(**args)
        if fn in NEW:
            with pytest.raises(TypeError):
                call(*args.values())
        for key, role in params.items():
            for other in alternatives(fn, role):
                call(**args)
                obj = vals[other]
                with pytest.raises(TypeError):
                    call(**(args | {key: obj}))
                seen[fn, key, type(args[key]).__name__, type(obj).__name__] += 1
            if fn in NEW:
                child = type("Child", (type(args[key]),), {})
                subclass = child(value=n) if role == "U64" else child(magnitude=vals["U64"])
                for bad in (subclass, Hostile(), None):
                    call(**args)
                    with pytest.raises(TypeError):
                        call(**(args | {key: bad}))
    assert seen == required()
    for role in COUNTS:
        assert replace(vals[role], magnitude=vals["U64"]) == vals[role]
        with pytest.raises(TypeError):
            replace(vals[role], magnitude=vals[role])


def test_phase_1b_substitutions():
    observed: Counter[tuple[str, tuple[int, ...], int, str]] = Counter()
    for op, args, changed in v.substitutions():
        if op not in v.MEMBERSHIP:
            continue
        i, n = args
        pos, count = op.inputs
        call, key = (
            (membership.contains_occurrence, "index")
            if pos == "OccurrenceIndex"
            else (membership.contains_record, "ordinal")
        )
        left, right = values(i), values(n)
        assert call(count=right[count], **{key: left[pos]}) is (i in range(n))
        with pytest.raises(TypeError):
            call(count=right[changed[1]], **{key: left[changed[0]]})
        slot = int(changed[1] != count)
        observed[count, args, slot, changed[slot]] += 1
    expected = Counter(
        (op.inputs[1], pair, k, r)
        for op in v.MEMBERSHIP
        for pair in ((0, 1), (1, 2), (0, 0))
        for k in (0, 1)
        for r in (*CURRENT, "U64")
        if r != op.inputs[k]
    )
    assert observed == expected and len(observed) == 108


def inventory(source: str):
    seen: Counter[Case] = Counter()
    for stmt in ast.parse(source).body:
        if (
            not isinstance(stmt, ast.Expr)
            or not isinstance(stmt.value, ast.Call)
            or not stmt.value.keywords
        ):
            continue
        call = stmt.value
        assert isinstance(call.func, ast.Name) and not call.args
        fn = call.func.id
        params = CALLS[fn]
        assert Counter(k.arg for k in call.keywords) == Counter(params.keys())
        changed = []
        for kw in call.keywords:
            assert kw.arg and isinstance(kw.value, ast.Name)
            other = kw.value.id[1:]
            if params[kw.arg] != other:
                changed.append((fn, kw.arg, params[kw.arg], other))
        assert len(changed) == 1
        seen.update(changed)
    assert seen == required(), "population"


def test_static(tmp_path: Path):
    path = tmp_path / "bad.py"
    good: list[str] = []
    bad: list[str] = []
    expected: list[str] = []

    def line(control: str, negative: str | None = None, *errors: str):
        good.append(control)
        bad.append(control if negative is None else negative)
        expected.extend(f"{path}:{len(good)}: {e}" for e in errors)

    line("from typing import assert_type")
    line("from git_crypto_migrate.types.dimensions import " + ", ".join(CURRENT))
    line("from git_crypto_migrate.types.u64 import U64")
    line("from git_crypto_migrate.types.utf8 import ScalarCount")
    line("from git_crypto_migrate.types.byte_range import ByteRange")
    line("from git_crypto_migrate.types.cursor import Cursor, Taken, Split")
    line(
        "from git_crypto_migrate.primitives.arithmetic import add_u64, subtract_u64, multiply_u64, advance_offset, distance, add_lengths, add_objects, add_edges, next_index, next_record, storage_size"
    )
    line(
        "from git_crypto_migrate.primitives.cursor import complete, remaining, at_end, advance, take, subcursor"
    )
    line("from git_crypto_migrate.primitives.ranges import checked_range, contained, endpoint")
    line("from git_crypto_migrate.primitives.utf8 import encode_utf8, decode_utf8")
    line(
        "from git_crypto_migrate.primitives.membership import contains_occurrence, contains_record"
    )
    for r in (*SUPPLY, "Cursor"):
        line(f"v{r}: {r}")
    for fn, params in CALLS.items():
        args = [f"{k}=v{r}" for k, r in params.items()]
        control = f"{fn}({', '.join(args)})"
        if fn in NEW:
            result = fn if fn in COUNTS else "bool"
            control = f"assert_type({control}, {result})"
            if fn not in COUNTS:
                line(
                    control,
                    f"{fn}({', '.join('v' + r for r in params.values())})",
                    f'error: Too many positional arguments for "{fn}"  [call-arg]',
                    f'note: "{fn}" defined in "git_crypto_migrate.primitives.membership"',
                )
        for i, (key, role) in enumerate(params.items()):
            for r in alternatives(fn, role):
                changed = args.copy()
                changed[i] = f"{key}=v{r}"
                line(
                    control,
                    f"{fn}({', '.join(changed)})",
                    f'error: Argument "{key}" to "{fn}" has incompatible type "{r}"; expected "{role}"  [arg-type]',
                )
    source = "\n".join(bad)
    target = "contains_record(count=vOccurrenceCount, ordinal=vRecordOrdinal)"
    for change in ("", target + "\n" + target, target.replace("vOccurrenceCount", "vObjectCount")):
        inventory(source)
        with pytest.raises(AssertionError, match="population"):
            inventory(source.replace(target, change))
    assert not check(tmp_path / "good.py", "\n".join(good), 0)
    assert Counter(check(path, source, 1)) == Counter(expected)


def test_optimized():
    subprocess.run(
        [
            sys.executable,
            "-IOB",
            "-c",
            f"""
import sys
sys.path.insert(0,{str(ROOT / "src")!r})
from git_crypto_migrate.primitives.membership import contains_occurrence, contains_record
from git_crypto_migrate.types.dimensions import OccurrenceCount,OccurrenceIndex,RecordCount,RecordOrdinal
from git_crypto_migrate.types.u64 import U64
m=U64(value=2**64-1)
for C,P,fn,key in [(OccurrenceCount,OccurrenceIndex,contains_occurrence,"index"),(RecordCount,RecordOrdinal,contains_record,"ordinal")]:
 c,p=C(magnitude=m),P(magnitude=m)
 if fn(count=c,**{{key:p}}) is not False: raise SystemExit(1)
 if fn(count=c,**{{key:P(magnitude=U64(value=m.value-1))}}) is not True: raise SystemExit(2)
 for call in [lambda:C(magnitude=m.value),lambda:fn(count=p,**{{key:p}}),lambda:fn(count=c,**{{key:c}})]:
  try: call()
  except TypeError: continue
  raise SystemExit(3)
""",
        ],
        check=True,
        timeout=10,
    )
