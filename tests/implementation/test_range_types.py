"""Observe runtime operands and parse actual negative mypy inputs independently."""

import ast
from collections import Counter
from pathlib import Path
from typing import Any

import pytest

from git_crypto_migrate.primitives import cursor, ranges
from git_crypto_migrate.types import cursor as ct
from git_crypto_migrate.types import dimensions
from git_crypto_migrate.types.byte_range import ByteRange
from git_crypto_migrate.types.u64 import U64
from git_crypto_migrate.types.utf8 import ScalarCount

from ..qualification.cursor_signatures import Case
from ..qualification.dimensional_roles import ROLES
from ..qualification.range_signatures import CALLS, CURSOR_CALLS, SUPPLY, required
from .mypy_control import check


class Hostile:
    def __int__(self):
        raise AssertionError

    __index__ = __int__
    __bool__ = __int__

    def __getattr__(self, name: str):
        raise AssertionError


def alternatives(fn: str, role: str):
    return [r for r in SUPPLY if r != role and (fn not in CURSOR_CALLS or r == "ByteRange")]


@pytest.mark.parametrize("n", [0, 1])
def test_runtime(n: int):
    u = U64(value=n)
    values: dict[str, Any] = {r: getattr(dimensions, r)(magnitude=u) for r in ROLES}
    o = values["ByteOffset"]
    data = bytes(n)
    c = ct.Cursor(backing=data, lower=o, position=o, upper=o)
    values.update(
        U64=u,
        int=n,
        bool=bool(n),
        ScalarCount=ScalarCount(magnitude=u),
        bytes=data,
        bytearray=bytearray(data),
        memoryview=memoryview(data),
        str=str(n),
        Cursor=c,
        Split=ct.Split(child=c, parent=c),
        Taken=ct.Taken(payload=data, advanced=c),
        CursorFailure=ct.CursorFailure.INSUFFICIENT_INPUT,
        ByteRange=ByteRange(offset=o, length=values["ByteLength"]),
    )
    seen: Counter[Case] = Counter()
    for fn, (params, _) in CALLS.items():
        module = (
            ct if fn in ("Cursor", "Taken", "Split") else cursor if fn in CURSOR_CALLS else ranges
        )
        call = getattr(module, fn)
        args = {k: values[r] for k, r in params.items()}
        call(**args)
        with pytest.raises(TypeError):
            call(*args.values())
        for key, role in params.items():
            for r in alternatives(fn, role):
                call(**args)
                bad = values[r]
                with pytest.raises(TypeError):
                    call(**(args | {key: bad}))
                seen[fn, key, type(args[key]).__name__, type(bad).__name__] += 1
            if fn not in CURSOR_CALLS:
                cls = type("Child", (type(args[key]),), {})
                child = (
                    cls(offset=o, length=values["ByteLength"])
                    if role == "ByteRange"
                    else cls(magnitude=u)
                )
                for obj in (child, Hostile(), None):
                    call(**args)
                    with pytest.raises(TypeError):
                        call(**(args | {key: obj}))
    assert seen == required()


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
        assert isinstance(call.func, ast.Name)
        fn = call.func.id
        params = CALLS[fn][0]
        assert Counter(k.arg for k in call.keywords) == Counter(params.keys())
        for kw in call.keywords:
            assert kw.arg and isinstance(kw.value, ast.Name)
            other = kw.value.id[1:]
            if params[kw.arg] != other:
                seen[fn, kw.arg, params[kw.arg], other] += 1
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
    line("from git_crypto_migrate.types.dimensions import " + ", ".join(ROLES))
    line("from git_crypto_migrate.types.u64 import U64")
    line("from git_crypto_migrate.types.utf8 import ScalarCount")
    line("from git_crypto_migrate.types.arithmetic import ArithmeticFailure")
    line("from git_crypto_migrate.types.byte_range import ByteRange")
    line("from git_crypto_migrate.types.cursor import Cursor, Taken, Split, CursorFailure")
    line(
        "from git_crypto_migrate.primitives.cursor import complete, remaining, at_end, advance, take, subcursor"
    )
    line("from git_crypto_migrate.primitives.ranges import checked_range, contained, endpoint")
    for r in SUPPLY:
        line(f"v{r}: {r}" + ("[int]" if r == "memoryview" else ""))
    line("assert_type(vByteRange.offset, ByteOffset)")
    line("assert_type(vByteRange.length, ByteLength)")
    for fn, (params, result) in CALLS.items():
        args = [f"{k}=v{r}" for k, r in params.items()]
        control = f"assert_type({fn}({', '.join(args)}), {result})"
        if fn not in CURSOR_CALLS:
            notes = (
                []
                if fn == "ByteRange"
                else [f'note: "{fn}" defined in "git_crypto_migrate.primitives.ranges"']
            )
            line(
                control,
                f"{fn}({', '.join('v' + r for r in params.values())})",
                f'error: Too many positional arguments for "{fn}"  [call-arg]',
                *notes,
            )
        for i, (key, role) in enumerate(params.items()):
            for r in alternatives(fn, role):
                changed = args.copy()
                changed[i] = f"{key}=v{r}"
                actual = "memoryview[int]" if r == "memoryview" else r
                line(
                    control,
                    f"{fn}({', '.join(changed)})",
                    f'error: Argument "{key}" to "{fn}" has incompatible type "{actual}"; expected "{role}"  [arg-type]',
                )
    line(
        "class Child: pass",
        "class Child(ByteRange): pass",
        'error: Cannot inherit from final class "ByteRange"  [misc]',
    )
    line(
        "vByteRange == vByteRange",
        "vByteRange < vByteRange",
        'error: Unsupported left operand type for < ("ByteRange")  [operator]',
    )
    source = "\n".join(bad)
    target = "endpoint(span=vCursor)"
    for change in ("", target + "\n" + target, "endpoint(span=vTaken)"):
        inventory(source)
        with pytest.raises(AssertionError, match="population"):
            inventory(source.replace(target, change))
    assert not check(tmp_path / "good.py", "\n".join(good), 0)
    assert Counter(check(path, source, 1)) == Counter(expected)
