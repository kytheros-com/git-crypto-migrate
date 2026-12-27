"""Paired strict mypy controls for strict UTF-8 operations."""

import ast
from collections import Counter
from pathlib import Path

import pytest

from ..qualification.cursor_signatures import Case
from ..qualification.dimensional_roles import ROLES
from ..qualification.utf8_signatures import CALLS, required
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
    line("from git_crypto_migrate.types.framing import FrameFailure, ReadFrame")
    line("from git_crypto_migrate.types.base64_codec import Base64Failure")
    line("from git_crypto_migrate.types.utf8 import ScalarCount, Utf8Failure")
    line("from git_crypto_migrate.primitives.utf8 import encode_utf8, decode_utf8")
    values = {
        "int": "0",
        "bool": "False",
        "str": "''",
        "bytes": "bytes()",
        "bytearray": "bytearray()",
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
        ReadFrame="ReadFrame(payload=vCursor, advanced=vCursor)",
        FrameFailure="FrameFailure.TRUNCATED_HEADER",
        Base64Failure="Base64Failure.INVALID_LENGTH",
        ScalarCount="ScalarCount(magnitude=vU64)",
        Utf8Failure="Utf8Failure.INVALID_LEAD",
        ArithmeticFailure="ArithmeticFailure.OVERFLOW",
    )
    for role, expr in values.items():
        line(f"v{role} = {expr}")

    contracts = {
        "encode_utf8": (
            "bytes",
            ("NON_SCALAR_TEXT", "LENGTH_OVERFLOW", "HOST_SIZE_EXCEEDED", "LIMIT_EXCEEDED"),
        ),
        "decode_utf8": (
            "str",
            (
                "INVALID_LEAD",
                "INVALID_CONTINUATION",
                "TRUNCATED_SEQUENCE",
                "OVERLONG",
                "ENCODED_SURROGATE",
                "OUT_OF_RANGE",
                "HOST_SIZE_EXCEEDED",
                "LIMIT_EXCEEDED",
            ),
        ),
    }
    line("assert_type(vScalarCount, ScalarCount)")
    line("assert_type(vScalarCount.magnitude, U64)")
    for fn, params in CALLS.items():
        args = [f"{key}=v{role}" for key, role in params.items()]
        call = f"{fn}({', '.join(args)})"
        if fn in contracts:
            success, failures = contracts[fn]
            failure = "Literal[" + ", ".join("Utf8Failure." + name for name in failures) + "]"
            result = f"{success} | {failure}"
            line(f"r_{fn} = {call}")
            line(f"assert_type(r_{fn}, {result})")
            line(
                f"direct_{fn}: {result} = r_{fn}",
                f"direct_{fn}: {success} = r_{fn}",
                # mypy displays the expanded Literal alias first in assignment diagnostics.
                f'error: Incompatible types in assignment (expression has type "{failure} | {success}", variable has type "{success}")  [assignment]',
            )
            line(f"if isinstance(r_{fn}, Utf8Failure):")
            line(f"    assert_type(r_{fn}, {failure})")
            line("else:")
            line(f"    assert_type(r_{fn}, {success})")
            line(f"def handle_{fn}(value: {failure}) -> None:")
            line(
                "    match value:",
                None,
                f'error: Match statement has unhandled case for values of type "Literal[Utf8Failure.{failures[-1]}]"  [exhaustive-match]',
                "note: If match statement is intended to be non-exhaustive, add `case _: pass`",
            )
            for name in failures[:-1]:
                line(f"        case Utf8Failure.{name}: return")
            line(f"        case Utf8Failure.{failures[-1]}: return", "")
        notes = (
            []
            if fn == "ScalarCount"
            else [f'note: "{fn}" defined in "git_crypto_migrate.primitives.utf8"']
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
        "encode_utf8(text=vByteOffset, limit=vByteLength)",
        "encode_utf8(text=vfloat, limit=vByteLength)",
        "encode_utf8(text=vstr, limit=vU64)",
    ],
    ids=["missing", "duplicate", "unexpected", "retarget"],
)
def test_mutation(replacement: str):
    _, source, _ = batches(Path("negative.py"))
    reconcile(source)
    original = "encode_utf8(text=vU64, limit=vByteLength)"
    assert source.count(original) == 1
    with pytest.raises(AssertionError, match="population mismatch"):
        reconcile(source.replace(original, replacement))


def diagnostics(actual: list[str], expected: list[str]):
    assert Counter(actual) == Counter(expected)


def test_utf8_typing(tmp_path: Path):
    path = tmp_path / "negative.py"
    good, bad, expected = batches(path)
    assert check(tmp_path / "positive.py", good, 0) == []
    reconcile(bad)
    actual = check(path, bad, 1)
    assert len(expected) == 132 + 4
    diagnostics(actual, expected)
    assert expected[-1].endswith("[arg-type]")
    with pytest.raises(AssertionError):
        diagnostics(actual, expected[:-1])
