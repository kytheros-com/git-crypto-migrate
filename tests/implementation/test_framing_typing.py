"""Paired strict mypy controls for frame operations and its named result."""

import ast
from collections import Counter
from pathlib import Path

import pytest

from ..qualification.cursor_signatures import Case
from ..qualification.dimensional_roles import ROLES
from ..qualification.frame_signatures import CALLS, required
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
    line("from git_crypto_migrate.primitives.framing import encode_frame, read_frame, decode_frame")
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
        ReadFrame="ReadFrame(payload=vCursor, advanced=vCursor)",
        FrameFailure="FrameFailure.TRUNCATED_HEADER",
        ArithmeticFailure="ArithmeticFailure.OVERFLOW",
    )
    for role, expr in values.items():
        line(f"v{role} = {expr}")

    contracts = {
        "encode_frame": (
            "bytes",
            ("FRAME_LENGTH_OVERFLOW", "HOST_SIZE_EXCEEDED", "LIMIT_EXCEEDED"),
        ),
        "read_frame": (
            "ReadFrame",
            (
                "TRUNCATED_HEADER",
                "FRAME_LENGTH_OVERFLOW",
                "FRAME_ENDPOINT_OVERFLOW",
                "TRUNCATED_PAYLOAD",
            ),
        ),
        "decode_frame": (
            "Cursor",
            ("TRUNCATED_HEADER", "FRAME_LENGTH_OVERFLOW", "TRUNCATED_PAYLOAD", "TRAILING_DATA"),
        ),
    }
    line("assert_type(vReadFrame.payload, Cursor)")
    line("assert_type(vReadFrame.advanced, Cursor)")
    for fn, params in CALLS.items():
        args = [f"{key}=v{role}" for key, role in params.items()]
        call = f"{fn}({', '.join(args)})"
        if fn in contracts:
            success, failures = contracts[fn]
            failure = "Literal[" + ", ".join("FrameFailure." + name for name in failures) + "]"
            result = f"{success} | {failure}"
            line(f"r_{fn} = {call}")
            line(f"assert_type(r_{fn}, {result})")
            line(
                f"direct_{fn}: {result} = r_{fn}",
                f"direct_{fn}: {success} = r_{fn}",
                # mypy displays the expanded Literal alias first in assignment diagnostics.
                f'error: Incompatible types in assignment (expression has type "{failure} | {success}", variable has type "{success}")  [assignment]',
            )
            line(f"if isinstance(r_{fn}, FrameFailure):")
            line(f"    assert_type(r_{fn}, {failure})")
            line("else:")
            line(f"    assert_type(r_{fn}, {success})")
            if fn == "decode_frame":
                line(
                    f"exact_failure: {failure} = FrameFailure.TRUNCATED_HEADER",
                    f"exact_failure: {failure} = FrameFailure.FRAME_ENDPOINT_OVERFLOW",
                    f'error: Incompatible types in assignment (expression has type "Literal[FrameFailure.FRAME_ENDPOINT_OVERFLOW]", variable has type "{failure}")  [assignment]',
                )
            line(f"def handle_{fn}(value: {failure}) -> None:")
            line(
                "    match value:",
                None,
                f'error: Match statement has unhandled case for values of type "Literal[FrameFailure.{failures[-1]}]"  [exhaustive-match]',
                "note: If match statement is intended to be non-exhaustive, add `case _: pass`",
            )
            for name in failures[:-1]:
                line(f"        case FrameFailure.{name}: return")
            line(f"        case FrameFailure.{failures[-1]}: return", "")
        notes = (
            []
            if fn == "ReadFrame"
            else [f'note: "{fn}" defined in "git_crypto_migrate.primitives.framing"']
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
        "ReadFrame(payload=vByteOffset, advanced=vCursor)",
        "ReadFrame(payload=vfloat, advanced=vCursor)",
        "ReadFrame(payload=vCursor, advanced=vByteLength)",
    ],
    ids=["missing", "duplicate", "unexpected", "retarget"],
)
def test_mutation(replacement: str):
    _, source, _ = batches(Path("negative.py"))
    reconcile(source)
    original = "ReadFrame(payload=vByteLength, advanced=vCursor)"
    assert source.count(original) == 1
    with pytest.raises(AssertionError, match="population mismatch"):
        reconcile(source.replace(original, replacement))


def diagnostics(actual: list[str], expected: list[str]):
    assert Counter(actual) == Counter(expected)


def test_frame_typing(tmp_path: Path):
    path = tmp_path / "negative.py"
    good, bad, expected = batches(path)
    assert check(tmp_path / "positive.py", good, 0) == []
    reconcile(bad)
    actual = check(path, bad, 1)
    assert len(expected) == 143 + 6
    diagnostics(actual, expected)
    assert expected[-1].endswith("[arg-type]")
    with pytest.raises(AssertionError):
        diagnostics(actual, expected[:-1])
