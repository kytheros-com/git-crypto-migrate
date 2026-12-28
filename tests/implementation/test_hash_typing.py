"""Reconcile strict hash call substitutions from the actual generated syntax."""

import ast
from collections import Counter
from pathlib import Path

import pytest

from ..qualification.dimensional_roles import ROLES
from ..qualification.hash_signatures import CALLS, Case, required
from .mypy_control import check


def inventory(source: str):
    seen: Counter[Case] = Counter()
    for stmt in ast.parse(source).body:
        if not isinstance(stmt, ast.Expr) or not isinstance(stmt.value, ast.Call):
            continue
        call = stmt.value
        if not call.keywords:
            continue
        assert isinstance(call.func, ast.Name) and not call.args
        fn = call.func.id
        assert Counter(k.arg for k in call.keywords) == Counter(CALLS[fn].keys())
        changed = []
        for kw in call.keywords:
            assert kw.arg and isinstance(kw.value, ast.Name) and kw.value.id.startswith("v")
            role = kw.value.id[1:]
            if role != CALLS[fn][kw.arg]:
                changed.append((fn, kw.arg, role))
        assert len(changed) == 1
        seen.update(changed)
    assert seen == required(), "population"


def test_typing(tmp_path: Path):
    path = tmp_path / "negative.py"
    good: list[str] = []
    bad: list[str] = []
    expected: list[str] = []

    def line(ok: str, negative: str | None = None, *messages: str):
        good.append(ok)
        bad.append(ok if negative is None else negative)
        expected.extend(f"{path}:{len(good)}: {m}" for m in messages)

    line("from typing import assert_type, Iterator")
    line("from git_crypto_migrate.types.dimensions import " + ", ".join(ROLES))
    line("from git_crypto_migrate.types.u64 import U64")
    line("from git_crypto_migrate.types.utf8 import ScalarCount")
    line(
        "from git_crypto_migrate.types.hashing import GitHash, Digest, ObjectFormat, DigestAlgorithm, HashFailure"
    )
    line(
        "from git_crypto_migrate.primitives.hashing import hash_git,hash_digest,hash_git_chunks,hash_digest_chunks"
    )
    values = {
        "None": "None",
        "int": "32",
        "bool": "True",
        "str": "'sha256'",
        "bytes": "bytes(32)",
        "bytearray": "bytearray(32)",
        "memoryview": "memoryview(vbytes)",
        "U64": "U64(value=32)",
        "ObjectFormat": "ObjectFormat.SHA256",
        "DigestAlgorithm": "DigestAlgorithm.SHA256",
        "HashFailure": "HashFailure.UNAVAILABLE",
        "GitHash": "GitHash(format=vObjectFormat,raw=vbytes)",
        "Digest": "Digest(algorithm=vDigestAlgorithm,raw=vbytes)",
        "Iterator": "iter((vbytes,))",
        **{r: f"{r}(magnitude=vU64)" for r in (*ROLES, "ScalarCount")},
    }
    for name, value in values.items():
        line(f"v{name} = {value}")
    names = {"Iterator": "Iterator[bytes]", "memoryview": "memoryview[int]"}
    for fn, params in CALLS.items():
        args = [f"{k}=v{v}" for k, v in params.items()]
        call = f"{fn}({', '.join(args)})"
        notes = []
        if fn.startswith("hash_"):
            success = "GitHash" if "git" in fn else "Digest"
            line(f"r_{fn} = {call}")
            line(f"assert_type(r_{fn}, {success} | HashFailure)")
            line(f"if isinstance(r_{fn},HashFailure):")
            line(f"    assert_type(r_{fn}, HashFailure)")
            line("else:")
            line(f"    assert_type(r_{fn}, {success})")
            notes = [f'note: "{fn}" defined in "git_crypto_migrate.primitives.hashing"']
        else:
            line(f"assert_type({call}, {fn})")
            line(f"assert_type(v{fn}.raw, bytes)")
        positional = f"{fn}({', '.join('v' + v for v in params.values())})"
        line(
            call, positional, f'error: Too many positional arguments for "{fn}"  [call-arg]', *notes
        )
        for i, (key, role) in enumerate(params.items()):
            for other in values:
                if role == other:
                    continue
                protocol = []
                if role == "Iterator" and other in ("str", "bytes", "bytearray", "memoryview"):
                    item = "str" if other == "str" else "int"
                    protocol = [
                        f'note: "{other}" is missing following "Iterator" protocol member:',
                        "note:     __next__",
                        f'note: Following member(s) of "{names.get(other, other)}" have conflicts:',
                        "note:     Expected:",
                        "note:         def __iter__(self) -> Iterator[bytes]",
                        "note:     Got:",
                        f"note:         def __iter__(self) -> Iterator[{item}]",
                    ]
                changed = args.copy()
                changed[i] = f"{key}=v{other}"
                line(
                    call,
                    f"{fn}({', '.join(changed)})",
                    f'error: Argument "{key}" to "{fn}" has incompatible type "{names.get(other, other)}"; expected "{names.get(role, role)}"  [arg-type]',
                    *protocol,
                )
    line("def handle(f: HashFailure) -> None:")
    line(
        "    match f:",
        None,
        'error: Match statement has unhandled case for values of type "Literal[HashFailure.UNAVAILABLE]"  [exhaustive-match]',
        "note: If match statement is intended to be non-exhaustive, add `case _: pass`",
    )
    for name in ("ALGORITHM_LIMIT", "LIMIT_EXCEEDED", "LENGTH_MISMATCH"):
        line(f"        case HashFailure.{name}: return")
    line("        case HashFailure.UNAVAILABLE: return", "")
    assert check(tmp_path / "positive.py", "\n".join(good), 0) == []
    source = "\n".join(bad)
    target = "GitHash(format=vDigestAlgorithm, raw=vbytes)"
    for replacement in (
        "",
        "GitHash(format=vint, raw=vbytes)",
        "GitHash(format=vfloat, raw=vbytes)",
        "GitHash(format=vObjectFormat, raw=vDigestAlgorithm)",
    ):
        inventory(source)
        with pytest.raises(AssertionError, match="population"):
            inventory(source.replace(target, replacement))
    actual = check(path, source, 1)
    assert Counter(actual) == Counter(expected), (
        list((Counter(actual) - Counter(expected)).items())[:3],
        list((Counter(expected) - Counter(actual)).items())[:3],
    )
    assert len(actual) == 446
