"""Paired strict mypy controls for word consumption and its named result."""

import ast
from collections import Counter
from pathlib import Path

import pytest

from ..qualification.cursor_signatures import Case
from ..qualification.dimensional_roles import ROLES
from ..qualification.reader_signatures import CALLS, required
from .mypy_control import check


def batches(path: Path) -> tuple[str, str, list[str]]:
    good: list[str] = []
    bad: list[str] = []
    expected: list[str] = []

    def line(control: str, changed: str | None = None, *messages: str):
        good.append(control)
        bad.append(control if changed is None else changed)
        expected.extend(f"{path}:{len(good)}: {message}" for message in messages)

    line("from typing import Literal, assert_type")
    line("from git_crypto_migrate.types.u64 import U64")
    line("from git_crypto_migrate.types.dimensions import " + ", ".join(ROLES))
    line("from git_crypto_migrate.types.cursor import Cursor, Taken, Split, CursorFailure")
    line("from git_crypto_migrate.types.arithmetic import ArithmeticFailure")
    line("from git_crypto_migrate.types.encoding import DecodeFailure")
    line("from git_crypto_migrate.types.reader import ReadU64")
    line("from git_crypto_migrate.primitives.cursor import complete")
    line("from git_crypto_migrate.primitives.reader import read_u64")
    values = {
        "int": "0",
        "bool": "False",
        "str": "'0'",
        "bytes": "bytes(8)",
        "bytearray": "bytearray(8)",
        "memoryview": "memoryview(vbytes)",
        "U64": "U64(value=0)",
    }
    values.update({role: f"{role}(magnitude=vU64)" for role in ROLES})
    values.update(
        Cursor="complete(backing=vbytes)",
        Taken="Taken(payload=vbytes, advanced=vCursor)",
        Split="Split(child=vCursor, parent=vCursor)",
        ReadU64="ReadU64(value=vU64, advanced=vCursor)",
        CursorFailure="CursorFailure.INSUFFICIENT_INPUT",
        DecodeFailure="DecodeFailure.WIDTH",
        ArithmeticFailure="ArithmeticFailure.OVERFLOW",
    )
    for role, expr in values.items():
        line(f"v{role} = {expr}")

    failure = "Literal[CursorFailure.INSUFFICIENT_INPUT]"
    result = f"ReadU64 | {failure}"
    line("answer = read_u64(cursor=vCursor)")
    line(f"assert_type(answer, {result})")
    line("if answer is CursorFailure.INSUFFICIENT_INPUT:")
    line(f"    assert_type(answer, {failure})")
    line("else:")
    line("    assert_type(answer, ReadU64)")
    line("    assert_type(answer.value, U64)")
    line("    assert_type(answer.advanced, Cursor)")
    line(
        "    magnitude: U64 = answer.value",
        "    magnitude: ByteLength = answer.value",
        'error: Incompatible types in assignment (expression has type "U64", variable has type "ByteLength")  [assignment]',
    )
    line(
        f"direct: {result} = answer",
        "direct: ReadU64 = answer",
        f'error: Incompatible types in assignment (expression has type "{result}", variable has type "ReadU64")  [assignment]',
    )
    line(f"def handle(value: {result}) -> None:")
    line(
        "    match value:",
        None,
        f'error: Match statement has unhandled case for values of type "{failure}"  [exhaustive-match]',
        "note: If match statement is intended to be non-exhaustive, add `case _: pass`",
    )
    line("        case ReadU64(): return")
    line("        case CursorFailure.INSUFFICIENT_INPUT: return", "")
    for fn, params in CALLS.items():
        args = [f"{key}=v{role}" for key, role in params.items()]
        call = f"{fn}({', '.join(args)})"
        notes = (
            ['note: "read_u64" defined in "git_crypto_migrate.primitives.reader"']
            if fn == "read_u64"
            else []
        )
        positional = f"{fn}({', '.join('v' + role for role in params.values())})"
        line(
            call, positional, f'error: Too many positional arguments for "{fn}"  [call-arg]', *notes
        )
        for i, (key, role) in enumerate(params.items()):
            for other in values:
                if role == other:
                    continue
                changed = args.copy()
                changed[i] = f"{key}=v{other}"
                actual = "memoryview[int]" if other == "memoryview" else other
                line(
                    call,
                    f"{fn}({', '.join(changed)})",
                    f'error: Argument "{key}" to "{fn}" has incompatible type "{actual}"; expected "{role}"  [arg-type]',
                )
    return "\n".join(good) + "\n", "\n".join(bad) + "\n", expected


def reconcile(source: str):
    expected = required()
    positions = {(fn, key): role for fn, key, role, _ in expected}
    observed: Counter[Case] = Counter()
    for stmt in ast.parse(source).body:
        if not isinstance(stmt, ast.Expr):
            continue
        call = stmt.value
        assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
        if not call.keywords:
            continue
        fn = call.func.id
        assert not call.args
        assert Counter(kw.arg for kw in call.keywords) == Counter(
            key for name, key in positions if name == fn
        )
        changes = []
        for kw in call.keywords:
            assert kw.arg and isinstance(kw.value, ast.Name) and kw.value.id.startswith("v")
            supplied = kw.value.id[1:]
            role = positions[fn, kw.arg]
            if supplied != role:
                changes.append((fn, kw.arg, role, supplied))
        assert len(changes) == 1
        observed.update(changes)
    assert observed == expected, (
        f"population mismatch: missing {expected - observed}, extra {observed - expected}"
    )


@pytest.mark.parametrize(
    "replacement",
    [
        "",
        "ReadU64(value=vByteOffset, advanced=vCursor)",
        "ReadU64(value=vfloat, advanced=vCursor)",
        "ReadU64(value=vU64, advanced=vByteLength)",
    ],
    ids=["missing", "duplicate", "unexpected", "retarget"],
)
def test_mutation(replacement: str):
    _, source, _ = batches(Path("negative.py"))
    reconcile(source)
    original = "ReadU64(value=vByteLength, advanced=vCursor)"
    assert source.count(original) == 1
    with pytest.raises(AssertionError, match="population mismatch"):
        reconcile(source.replace(original, replacement))


def diagnostics(actual: list[str], expected: list[str]):
    assert Counter(actual) == Counter(expected)


def test_reader_typing(tmp_path: Path):
    path = tmp_path / "negative.py"
    good, bad, expected = batches(path)
    assert check(tmp_path / "positive.py", good, 0) == []
    reconcile(bad)
    actual = check(path, bad, 1)
    assert len(expected) == 65 + 2
    diagnostics(actual, expected)
    assert expected[-1].endswith("[arg-type]")
    with pytest.raises(AssertionError):
        diagnostics(actual, expected[:-1])
