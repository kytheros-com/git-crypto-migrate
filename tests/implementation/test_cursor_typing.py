"""Paired mypy batches and independent inspection of the resulting negative source."""

import ast
from collections import Counter
from pathlib import Path

import pytest

from ..qualification.cursor_signatures import CALLS, Case, required_cases
from ..qualification.dimensional_roles import ROLES
from .mypy_control import check


def batches(path: Path) -> tuple[str, str, list[str]]:
    good: list[str] = []
    bad: list[str] = []
    expected: list[str] = []

    def line(control: str, changed: str | None = None, *messages: str):
        good.append(control)
        bad.append(control if changed is None else changed)
        expected.extend(f"{path}:{len(good)}: {message}" for message in messages)

    line("from typing import assert_type")
    line("from git_crypto_migrate.types.u64 import U64")
    line("from git_crypto_migrate.types.dimensions import " + ", ".join(ROLES))
    line("from git_crypto_migrate.types.cursor import Cursor, Taken, Split, CursorFailure")
    line(
        "from git_crypto_migrate.primitives.cursor import complete, remaining, at_end, advance, take, subcursor"
    )
    values = {
        "int": "0",
        "bool": "False",
        "bytes": "b''",
        "str": "''",
        "bytearray": "bytearray()",
        "memoryview": "memoryview(b'')",
        "U64": "U64(value=0)",
    }
    values.update({role: f"{role}(magnitude=vU64)" for role in ROLES})
    values.update(
        Cursor="complete(backing=vbytes)",
        Taken="Taken(payload=vbytes, advanced=vCursor)",
        Split="Split(child=vCursor, parent=vCursor)",
        CursorFailure="CursorFailure.INSUFFICIENT_INPUT",
    )
    for role, expr in values.items():
        line(f"v{role} = {expr}")
    for fn, (params, result) in CALLS.items():
        args = [f"{key}=v{role}" for key, role in params.items()]
        call = f"{fn}({', '.join(args)})"
        line(f"r_{fn} = {call}")
        line(f"assert_type(r_{fn}, {result})")
        if " | " in result:
            success = result.split()[0]
            line(f"if isinstance(r_{fn}, CursorFailure):")
            line(f"    assert_type(r_{fn}, CursorFailure)")
            line("else:")
            line(f"    assert_type(r_{fn}, {success})")
            line(
                f"direct_{fn}: {result} = {call}",
                f"direct_{fn}: {success} = {call}",
                f'error: Incompatible types in assignment (expression has type "{result}", variable has type "{success}")  [assignment]',
            )
        positional = f"{fn}({', '.join('v' + role for role in params.values())})"
        notes = (
            []
            if fn[0].isupper()
            else [f'note: "{fn}" defined in "git_crypto_migrate.primitives.cursor"']
        )
        line(
            call, positional, f'error: Too many positional arguments for "{fn}"  [call-arg]', *notes
        )
        for i, (key, role) in enumerate(params.items()):
            for other in values:
                if other == role:
                    continue
                changed = args.copy()
                changed[i] = f"{key}=v{other}"
                actual = "memoryview[int]" if other == "memoryview" else other
                line(
                    call,
                    f"{fn}({', '.join(changed)})",
                    f'error: Argument "{key}" to "{fn}" has incompatible type "{actual}"; expected "{role}"  [arg-type]',
                )
    for var, field, role in (
        ("Cursor", "backing", "bytes"),
        ("Cursor", "lower", "ByteOffset"),
        ("Cursor", "position", "ByteOffset"),
        ("Cursor", "upper", "ByteOffset"),
        ("Taken", "payload", "bytes"),
        ("Taken", "advanced", "Cursor"),
        ("Split", "child", "Cursor"),
        ("Split", "parent", "Cursor"),
    ):
        line(f"assert_type(v{var}.{field}, {role})")
    line("def handle(result: Cursor | CursorFailure) -> None:")
    line(
        "    match result:",
        None,
        'error: Match statement has unhandled case for values of type "CursorFailure"  [exhaustive-match]',
        "note: If match statement is intended to be non-exhaustive, add `case _: pass`",
    )
    line("        case Cursor(): return")
    line("        case CursorFailure.INSUFFICIENT_INPUT: return", "")
    return "\n".join(good) + "\n", "\n".join(bad) + "\n", expected


def reconcile(source: str):
    expected = required_cases()
    positions = {(fn, key): role for fn, key, role, _ in expected}
    observed: Counter[Case] = Counter()
    for node in ast.parse(source).body:
        if not isinstance(node, ast.Expr):
            continue
        call = node.value
        assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
        if not call.keywords:
            continue
        fn = call.func.id
        assert not call.args
        assert Counter(k.arg for k in call.keywords) == Counter(
            key for name, key in positions if name == fn
        )
        changes = []
        for kw in call.keywords:
            assert kw.arg and isinstance(kw.value, ast.Name) and kw.value.id.startswith("v")
            supplied = kw.value.id[1:]
            required = positions[fn, kw.arg]
            if supplied != required:
                changes.append((fn, kw.arg, required, supplied))
        assert len(changes) == 1
        observed.update(changes)
    assert observed == expected, (
        f"population mismatch: missing {expected - observed}, extra {observed - expected}"
    )


@pytest.mark.parametrize(
    "replacement",
    [
        "",
        "advance(cursor=vCursor, length=vObjectCount)",
        "advance(cursor=vCursor, length=vfloat)",
        "advance(cursor=vByteOffset, length=vByteLength)",
    ],
    ids=["missing", "duplicate", "unexpected", "retarget"],
)
def test_mutation(replacement: str):
    _, source, _ = batches(Path("negative.py"))
    reconcile(source)
    original = "advance(cursor=vCursor, length=vByteOffset)"
    assert source.count(original) == 1
    with pytest.raises(AssertionError, match="population mismatch"):
        reconcile(source.replace(original, replacement))


def diagnostics(actual: list[str], expected: list[str]):
    assert Counter(actual) == Counter(expected)


def test_cursor_typing(tmp_path: Path):
    path = tmp_path / "negative.py"
    good, bad, expected = batches(path)
    assert check(tmp_path / "positive.py", good, 0) == []
    reconcile(bad)
    actual = check(path, bad, 1)
    assert len(expected) == 302 + 7
    diagnostics(actual, expected)
    with pytest.raises(AssertionError):
        diagnostics(actual, expected[1:])
