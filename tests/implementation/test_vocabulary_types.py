"""Reconcile AF-003 runtime operands and generated strict mypy calls."""

import ast
from collections import Counter
from pathlib import Path
from typing import Any

import pytest

from git_crypto_migrate.primitives import vocabulary as api
from git_crypto_migrate.types.arithmetic import ArithmeticFailure
from git_crypto_migrate.types.dimensions import ByteLength
from git_crypto_migrate.types.hashing import (
    Digest,
    DigestAlgorithm,
    GitHash,
    HashFailure,
    ObjectFormat,
)
from git_crypto_migrate.types.object_id import DestinationObjectId, HexFailure, SourceObjectId
from git_crypto_migrate.types.timestamp import Timestamp
from git_crypto_migrate.types.u64 import U64
from git_crypto_migrate.types.vocabulary import FieldSelector, ObjectType, TokenFailure

from ..qualification.vocabulary_cases import CALLS, Case, required
from .mypy_control import check


def trap(*args: object):
    raise AssertionError("unexpected coercion or inspection")


class Hostile:
    __str__ = __repr__ = __hash__ = __eq__ = __getattr__ = __bool__ = trap


class Child(str):
    __len__ = __str__ = __repr__ = __hash__ = __eq__ = trap


def test_runtime():
    fmt = ObjectFormat.SHA256
    alg = DigestAlgorithm.SHA256
    raw = bytes(32)
    objects = (
        ObjectType.COMMIT,
        FieldSelector.MESSAGE,
        TokenFailure.INVALID_TOKEN,
        fmt,
        alg,
        HashFailure.UNAVAILABLE,
        HexFailure.WIDTH,
        ArithmeticFailure.OVERFLOW,
        U64(value=0),
        ByteLength(magnitude=U64(value=0)),
        SourceObjectId(format=fmt, raw=raw),
        DestinationObjectId(format=fmt, raw=raw),
        Digest(algorithm=alg, raw=raw),
        GitHash(format=fmt, raw=raw),
        Timestamp(text="2000-01-01T00:00:00Z"),
        "commit",
        b"tag",
        bytearray(b"blob"),
        0,
        True,
        None,
    )
    seen: Counter[Case] = Counter()
    for fn, (key, role, _) in CALLS.items():
        call = getattr(api, fn)
        member: Any = ObjectType.COMMIT if fn.endswith("object_type") else FieldSelector.MESSAGE
        good = member.value if key == "text" else member
        call(**{key: good})
        with pytest.raises(TypeError):
            call(good)
        for obj in objects:
            if type(obj) is type(good):
                continue
            call(**{key: good})
            with pytest.raises(TypeError):
                call(**{key: obj})
            seen[fn, key, "None" if obj is None else type(obj).__name__] += 1
        for bad in (Child(member.value), Hostile()):
            call(**{key: good})
            with pytest.raises(TypeError) as exc:
                call(**{key: bad})
            assert str(exc.value) == f"expected exact {role}"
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
        assert isinstance(call.func, ast.Name) and not call.args
        (kw,) = call.keywords
        assert kw.arg and isinstance(kw.value, ast.Name)
        seen[call.func.id, kw.arg, kw.value.id[1:]] += 1
    assert seen == required(), "population"


def test_typing(tmp_path: Path):
    path = tmp_path / "negative.py"
    good: list[str] = []
    bad: list[str] = []
    expected: list[str] = []

    def line(control: str, negative: str | None = None, *errors: str):
        good.append(control)
        bad.append(control if negative is None else negative)
        expected.extend(f"{path}:{len(good)}: {e}" for e in errors)

    line("from typing import assert_type")
    line("from git_crypto_migrate.types.vocabulary import ObjectType, FieldSelector, TokenFailure")
    line(
        "from git_crypto_migrate.types.hashing import ObjectFormat, DigestAlgorithm, HashFailure, GitHash, Digest"
    )
    line(
        "from git_crypto_migrate.types.object_id import SourceObjectId, DestinationObjectId, HexFailure"
    )
    line("from git_crypto_migrate.types.arithmetic import ArithmeticFailure")
    line("from git_crypto_migrate.types.u64 import U64")
    line("from git_crypto_migrate.types.dimensions import ByteLength")
    line("from git_crypto_migrate.types.timestamp import Timestamp")
    line("from git_crypto_migrate.primitives.vocabulary import " + ", ".join(CALLS))
    roles = "ObjectType FieldSelector TokenFailure ObjectFormat DigestAlgorithm HashFailure HexFailure ArithmeticFailure GitHash Digest SourceObjectId DestinationObjectId Timestamp U64 ByteLength None str bytes bytearray int bool".split()
    for r in roles:
        line(f"v{r}: {r}")
    for fn, (key, role, result) in CALLS.items():
        control = f"assert_type({fn}({key}=v{role}), {result})"
        line(
            control,
            f"{fn}(v{role})",
            f'error: Too many positional arguments for "{fn}"  [call-arg]',
            f'note: "{fn}" defined in "git_crypto_migrate.primitives.vocabulary"',
        )
        for other in roles:
            if other != role:
                line(
                    control,
                    f"{fn}({key}=v{other})",
                    f'error: Argument "{key}" to "{fn}" has incompatible type "{other}"; expected "{role}"  [arg-type]',
                )
    for role in ("ObjectType", "FieldSelector"):
        line(
            f"v{role} == v{role}",
            f"v{role} < v{role}",
            f'error: Unsupported left operand type for < ("{role}")  [operator]',
        )
        line(f"def handle_{role}(result: {role} | TokenFailure) -> None:")
        line(
            "    match result:",
            None,
            'error: Match statement has unhandled case for values of type "TokenFailure"  [exhaustive-match]',
            "note: If match statement is intended to be non-exhaustive, add `case _: pass`",
        )
        line(f"        case {role}(): return")
        line("        case TokenFailure.INVALID_TOKEN: return", "")
    source = "\n".join(bad)
    target = "encode_object_type(value=vFieldSelector)"
    for change in ("", target + "\n" + target, "encode_object_type(value=vObjectFormat)"):
        inventory(source)
        with pytest.raises(AssertionError, match="population"):
            inventory(source.replace(target, change))
    assert not check(tmp_path / "positive.py", "\n".join(good), 0)
    assert Counter(check(path, source, 1)) == Counter(expected)
