"""Check generated calls and strict diagnostics against separate inventories."""

import ast
from collections import Counter
from itertools import product
from pathlib import Path

import pytest

from ..qualification.dimensional_roles import ROLES
from .mypy_control import check

EXPECTED = Counter(
    product(
        ("Timestamp", "validate_timestamp"),
        (
            "None",
            "int",
            "bool",
            "bytes",
            "bytearray",
            "memoryview",
            "U64",
            "ScalarCount",
            "Timestamp",
            "TimestampFailure",
            "ByteLength",
            "ByteOffset",
            "BytesPerObject",
            "ObjectCount",
            "EdgeCount",
            "RecordOrdinal",
            "OccurrenceIndex",
        ),
    )
)


def inventory(source: str):
    seen: Counter[tuple[str, str]] = Counter()
    for stmt in ast.parse(source).body:
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call) and stmt.value.keywords:
            call = stmt.value
            assert isinstance(call.func, ast.Name) and not call.args
            (kw,) = call.keywords
            assert kw.arg == "text" and isinstance(kw.value, ast.Name)
            seen[call.func.id, kw.value.id.removeprefix("v")] += 1
    assert seen == EXPECTED and seen.total() == 34


def test_typing(tmp_path: Path):
    path = tmp_path / "negative.py"
    good = []
    bad = []
    expected: list[str] = []

    def line(ok: str, changed: str | None = None, *messages: str):
        good.append(ok)
        bad.append(ok if changed is None else changed)
        expected.extend(f"{path}:{len(good)}: {m}" for m in messages)

    line("from typing import assert_type")
    line("from git_crypto_migrate.types.timestamp import Timestamp, TimestampFailure")
    line("from git_crypto_migrate.primitives.timestamp import validate_timestamp")
    line("from git_crypto_migrate.types.dimensions import " + ", ".join(ROLES))
    line("from git_crypto_migrate.types.u64 import U64")
    line("from git_crypto_migrate.types.utf8 import ScalarCount")
    line('s = "2000-01-01T00:00:00Z"')
    values = {
        "None": "None",
        "int": "0",
        "bool": "False",
        "bytes": "bytes()",
        "memoryview": "memoryview(vbytes)",
        "bytearray": "bytearray()",
        "U64": "U64(value=0)",
        "Timestamp": "Timestamp(text=s)",
        "TimestampFailure": "TimestampFailure.DAY",
        **{r: f"{r}(magnitude=vU64)" for r in (*ROLES, "ScalarCount")},
    }
    for role, expr in values.items():
        line(f"v{role} = {expr}")
    for op in ("Timestamp", "validate_timestamp"):
        call = f"{op}(text=s)"
        notes = (
            []
            if op == "Timestamp"
            else ['note: "validate_timestamp" defined in "git_crypto_migrate.primitives.timestamp"']
        )
        line(
            call, f"{op}(s)", f'error: Too many positional arguments for "{op}"  [call-arg]', *notes
        )
        for role in values:
            actual = "memoryview[int]" if role == "memoryview" else role
            line(
                call,
                f"{op}(text=v{role})",
                f'error: Argument "text" to "{op}" has incompatible type "{actual}"; expected "str"  [arg-type]',
            )
    line("assert_type(vTimestamp.text, str)")
    line("result = validate_timestamp(text=s)")
    line("assert_type(result, Timestamp | TimestampFailure)")
    line("if isinstance(result, Timestamp):")
    line("    assert_type(result, Timestamp)")
    line("else:")
    line("    assert_type(result, TimestampFailure)")
    line(
        "    match result:",
        None,
        'error: Match statement has unhandled case for values of type "Literal[TimestampFailure.SECOND]"  [exhaustive-match]',
        "note: If match statement is intended to be non-exhaustive, add `case _: pass`",
    )
    for reason in "SYNTAX YEAR MONTH DAY HOUR MINUTE".split():
        line(f"        case TimestampFailure.{reason}: pass")
    line("        case TimestampFailure.SECOND: pass", "")
    assert check(tmp_path / "positive.py", "\n".join(good), 0) == []
    source = "\n".join(bad)
    original = "Timestamp(text=vU64)"
    for replacement in (
        "",
        "Timestamp(text=vint)",
        "Timestamp(text=vfloat)",
        "validate_timestamp(text=vU64)",
    ):
        inventory(source)
        with pytest.raises(AssertionError):
            inventory(source.replace(original, replacement))
    diagnostics = check(path, source, 1)
    assert Counter(diagnostics) == Counter(expected)
    assert Counter(diagnostics) != Counter(expected[:-1])
