"""Strict, line-paired mypy checks generated from the reviewed arithmetic inventory."""

import tomllib
from collections import Counter
from pathlib import Path

from ..qualification.arithmetic import SIGNATURES, TYPES
from ..qualification.dimensional_roles import ROLES
from .mypy_control import ROOT, check


def test_arithmetic_typing(tmp_path: Path):
    messages = tomllib.loads((ROOT / "tests/fixtures/arithmetic.toml").read_text())
    path = tmp_path / "negative.py"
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

    assert check(tmp_path / "positive.py", "\n".join(passing) + "\n", 0) == []
    actual = check(path, "\n".join(negative) + "\n", 1)
    assert len(expected) == 282 + 12
    assert Counter(actual) == Counter(expected)
