"""Strict, line-paired mypy checks generated from the reviewed arithmetic inventory."""

import ast
import tomllib
from collections import Counter
from pathlib import Path

import pytest

from ..qualification.arithmetic import SIGNATURES, TYPES
from ..qualification.dimensional_roles import ROLES
from .mypy_control import ROOT, check

# Transcribed by required type from Phase 1A's approved Phase 1C.3 table.
# Keep this independent of SIGNATURES and the generator's TYPES.
POSITIONS: dict[str, dict[str, tuple[str, ...]]] = {
    "U64": {
        "add_u64": ("left", "right", "limit"),
        "subtract_u64": ("left", "right", "limit"),
        "multiply_u64": ("left", "right", "limit"),
    },
    "ByteOffset": {"advance_offset": ("offset", "limit"), "distance": ("start", "end")},
    "ByteLength": {
        "advance_offset": ("length",),
        "distance": ("limit",),
        "add_lengths": ("left", "right", "limit"),
        "storage_size": ("limit",),
    },
    "ObjectCount": {"add_objects": ("left", "right", "limit"), "storage_size": ("count",)},
    "EdgeCount": {"add_edges": ("left", "right", "limit")},
    "OccurrenceIndex": {"next_index": ("index", "limit")},
    "RecordOrdinal": {"next_record": ("ordinal", "limit")},
    "BytesPerObject": {"storage_size": ("rate",)},
}


def reconcile_substitutions(source: str) -> None:
    required = {
        (fn, key): role
        for role, functions in POSITIONS.items()
        for fn, keys in functions.items()
        for key in keys
    }
    assert len(required) == 31
    expected = Counter(
        (fn, key, role, other)
        for (fn, key), role in required.items()
        for other in (*POSITIONS, "int")
        if other != role
    )
    assert len(expected) == 248

    observed: Counter[tuple[str, str, str, str]] = Counter()
    for statement in ast.parse(source).body:
        # Substitutions are standalone keyword calls. Assignment and
        # positional controls exercise separate contracts.
        if not isinstance(statement, ast.Expr):
            continue
        call = statement.value
        assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
        fn = call.func.id
        if fn == "assert_type" or not call.keywords:
            continue
        assert not call.args
        keys = [kw.arg for kw in call.keywords]
        assert Counter(keys) == Counter(key for name, key in required if name == fn)
        changes = []
        for kw in call.keywords:
            assert kw.arg is not None and isinstance(kw.value, ast.Name)
            assert kw.value.id.startswith("v")
            supplied = kw.value.id[1:]
            role = required[fn, kw.arg]
            if supplied != role:
                changes.append((fn, kw.arg, role, supplied))
        assert len(changes) == 1
        observed.update(changes)
    assert observed == expected, (
        f"population mismatch: missing {expected - observed}, extra {observed - expected}"
    )


def reconcile_diagnostics(actual: list[str], expected: list[str]) -> None:
    assert Counter(actual) == Counter(expected)


def batches(path: Path) -> tuple[str, str, list[str]]:
    messages = tomllib.loads((ROOT / "tests/fixtures/arithmetic.toml").read_text())
    passing: list[str] = []
    negative: list[str] = []
    expected: list[str] = []

    def line(good: str, bad: str | None = None, *diagnostics: str):
        passing.append(good)
        negative.append(good if bad is None else bad)
        expected.extend(f"{path}:{len(passing)}: {message}" for message in diagnostics)

    line("from typing import assert_type")
    line("from git_crypto_migrate.types.u64 import U64")
    line("from git_crypto_migrate.types.dimensions import " + ", ".join(ROLES))
    line("from git_crypto_migrate.types.arithmetic import ArithmeticFailure")
    line(
        "from git_crypto_migrate.primitives.arithmetic import "
        + ", ".join(s.function for s in SIGNATURES)
    )
    line("vint = 0")
    line("vU64 = U64(value=0)")
    for role in ROLES:
        line(f"v{role} = {role}(magnitude=vU64)")

    line("def handle(failure: ArithmeticFailure) -> None:")
    line("    match failure:", None, messages["incomplete"], messages["advice"])
    line("        case ArithmeticFailure.UNDERFLOW: return")
    line("        case ArithmeticFailure.OVERFLOW: return")
    line("        case ArithmeticFailure.LIMIT_EXCEEDED: return", "")

    for s in SIGNATURES:
        fn = s.function
        names = (*s.names, "limit")
        roles = (*s.inputs, s.limit)
        args = [f"{key}=v{role}" for key, role in zip(names, roles, strict=True)]
        call = f"{fn}({', '.join(args)})"
        union = f"{s.result} | ArithmeticFailure"
        line(f"result_{fn} = {call}")
        line(f"assert_type(result_{fn}, {union})")
        line(f"if isinstance(result_{fn}, ArithmeticFailure):")
        line(f"    handle(result_{fn})")
        line("else:")
        line(f"    assert_type(result_{fn}, {s.result})")
        wrong = "U64" if s.result != "U64" else "ByteLength"
        line(
            f"    narrowed_{fn}: {s.result} = result_{fn}",
            f"    narrowed_{fn}: {wrong} = result_{fn}",
            messages["assignment"].format(actual=s.result, required=wrong),
        )
        line(
            f"direct_{fn}: {union} = {call}",
            f"direct_{fn}: {s.result} = {call}",
            messages["assignment"].format(actual=union, required=s.result),
        )
        line(
            call,
            f"{fn}({', '.join('v' + role for role in roles)})",
            messages["positional"].format(function=fn),
            messages["definition"].format(function=fn),
        )
        for i, (key, role) in enumerate(zip(names, roles, strict=True)):
            for other in (*TYPES, "int"):
                if other == role:
                    continue
                changed = args.copy()
                changed[i] = f"{key}=v{other}"
                line(
                    call,
                    f"{fn}({', '.join(changed)})",
                    messages["argument"].format(key=key, function=fn, actual=other, required=role),
                )

    return "\n".join(passing) + "\n", "\n".join(negative) + "\n", expected


@pytest.mark.parametrize(
    "replacement",
    [
        "add_u64(left=vU64, right=vU64, limit=vByteLength)",
        "",
        "add_u64(left=vU64, right=vU64, limit=vFloat)",
        "add_u64(left=vByteOffset, right=vU64, limit=vU64)",
    ],
    ids=["duplicate", "omission", "unexpected", "retarget"],
)
def test_substitution_mutation(replacement: str):
    _, source, _ = batches(Path("negative.py"))
    reconcile_substitutions(source)
    original = "add_u64(left=vU64, right=vU64, limit=vByteOffset)"
    assert source.count(original) == 1
    with pytest.raises(AssertionError, match="population mismatch"):
        reconcile_substitutions(source.replace(original, replacement))


def test_arithmetic_typing(tmp_path: Path):
    path = tmp_path / "negative.py"
    passing, negative, expected = batches(path)
    assert check(tmp_path / "positive.py", passing, 0) == []
    reconcile_substitutions(negative)
    actual = check(path, negative, 1)
    assert len(expected) == 282 + 12
    reconcile_diagnostics(actual, expected)

    assert expected[-1].endswith("[arg-type]")
    with pytest.raises(AssertionError):
        reconcile_diagnostics(actual, expected[:-1])
