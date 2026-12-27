"""Paired strict mypy batches for Phase 1C.4. Generated source is never executed."""

import ast
from collections import Counter
from pathlib import Path

import pytest

from ..qualification.dimensional_roles import ROLES
from .mypy_control import check

# Function, keyword, input and complete return type.
SIGNATURES = (
    ("encode_decimal", "value", "U64", "str"),
    ("encode_binary", "value", "U64", "bytes"),
    ("decode_decimal", "text", "str", "U64 | DecodeFailure"),
    ("decode_binary", "data", "bytes", "U64 | Literal[DecodeFailure.WIDTH]"),
)


def batches(path: Path) -> tuple[str, str, list[str]]:
    passing: list[str] = []
    negative: list[str] = []
    expected: list[str] = []

    def line(good: str, bad: str | None = None, *messages: str):
        passing.append(good)
        negative.append(good if bad is None else bad)
        expected.extend(f"{path}:{len(passing)}: {msg}" for msg in messages)

    line("from typing import Literal, assert_type")
    line("from git_crypto_migrate.types.u64 import U64")
    line("from git_crypto_migrate.types.encoding import DecodeFailure")
    line("from git_crypto_migrate.types.dimensions import " + ", ".join(ROLES))
    line(
        "from git_crypto_migrate.primitives.encoding import " + ", ".join(s[0] for s in SIGNATURES)
    )
    values = {
        "int": "0",
        "bool": "False",
        "float": "0.0",
        "memoryview": "memoryview(bytes(8))",
        "str": "'0'",
        "bytes": "bytes(8)",
        "bytearray": "bytearray(8)",
        "U64": "U64(value=0)",
    }
    values.update({role: f"{role}(magnitude=vU64)" for role in ROLES})
    for role, expression in values.items():
        line(f"v{role} = {expression}")

    line("def handle(failure: DecodeFailure) -> None:")
    line(
        "    match failure:",
        None,
        'error: Match statement has unhandled case for values of type "Literal[DecodeFailure.OVERFLOW]"  [exhaustive-match]',
        "note: If match statement is intended to be non-exhaustive, add `case _: pass`",
    )
    line("        case DecodeFailure.WIDTH: return")
    line("        case DecodeFailure.MALFORMED: return")
    line("        case DecodeFailure.OVERFLOW: return", "")
    for fn, key, role, result in SIGNATURES:
        call = f"{fn}({key}=v{role})"
        line(f"r_{fn} = {call}")
        line(f"assert_type(r_{fn}, {result})")
        if fn.startswith("decode"):
            line(f"if isinstance(r_{fn}, U64):")
            line(f"    assert_type(r_{fn}, U64)")
            line("else:")
            line(f"    assert_type(r_{fn}, {result.removeprefix('U64 | ')})")
            line(f"    handle(r_{fn})")
            line(
                f"direct_{fn}: {result} = {call}",
                f"direct_{fn}: U64 = {call}",
                f'error: Incompatible types in assignment (expression has type "{result}", variable has type "U64")  [assignment]',
            )
        line(
            call,
            f"{fn}(v{role})",
            f'error: Too many positional arguments for "{fn}"  [call-arg]',
            f'note: "{fn}" defined in "git_crypto_migrate.primitives.encoding"',
        )
        for other in values:
            if role != other:
                actual = "memoryview[int]" if other == "memoryview" else other
                line(
                    call,
                    f"{fn}({key}=v{other})",
                    f'error: Argument "{key}" to "{fn}" has incompatible type "{actual}"; expected "{role}"  [arg-type]',
                )
    return "\n".join(passing) + "\n", "\n".join(negative) + "\n", expected


def reconcile(source: str):
    # Enumerate by input domain independently of SIGNATURES and batch values.
    domains = {
        "U64": (("encode_decimal", "value"), ("encode_binary", "value")),
        "str": (("decode_decimal", "text"),),
        "bytes": (("decode_binary", "data"),),
    }
    supply = set(
        "U64 str bytes int bool float memoryview bytearray ByteLength ByteOffset ObjectCount EdgeCount OccurrenceIndex RecordOrdinal BytesPerObject".split()
    )
    expected = Counter(
        (fn, key, required, other)
        for required, targets in domains.items()
        for fn, key in targets
        for other in supply - {required}
    )
    assert len(expected) == 56
    observed: Counter[tuple[str, str, str, str]] = Counter()
    for node in ast.parse(source).body:
        if not isinstance(node, ast.Expr):
            continue
        call = node.value
        assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
        if not call.keywords:
            continue
        assert not call.args
        (kw,) = call.keywords
        assert kw.arg and isinstance(kw.value, ast.Name) and kw.value.id.startswith("v")
        required = {"value": "U64", "text": "str", "data": "bytes"}[kw.arg]
        observed[call.func.id, kw.arg, required, kw.value.id[1:]] += 1
    assert observed == expected, (
        f"population mismatch: missing {expected - observed}, extra {observed - expected}"
    )


@pytest.mark.parametrize(
    "replacement",
    [
        "",
        "encode_decimal(value=vByteLength)",
        "encode_decimal(value=vcomplex)",
        "encode_binary(value=vByteOffset)",
    ],
    ids=["missing", "duplicate", "unexpected", "retarget"],
)
def test_mutation(replacement: str):
    _, source, _ = batches(Path("negative.py"))
    reconcile(source)
    original = "encode_decimal(value=vByteOffset)"
    assert source.count(original) == 1
    with pytest.raises(AssertionError, match="population mismatch"):
        reconcile(source.replace(original, replacement))


def diagnostics(actual: list[str], expected: list[str]):
    assert Counter(actual) == Counter(expected)


def test_encoding_typing(tmp_path: Path):
    path = tmp_path / "negative.py"
    passing, negative, expected = batches(path)
    assert check(tmp_path / "positive.py", passing, 0) == []
    reconcile(negative)
    actual = check(path, negative, 1)
    assert len(expected) == 63 + 5
    diagnostics(actual, expected)
    assert expected[-1].endswith("[arg-type]")
    with pytest.raises(AssertionError):
        diagnostics(actual, expected[:-1])
