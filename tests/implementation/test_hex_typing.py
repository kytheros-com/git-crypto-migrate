"""Reconcile strict AF-003 call substitutions from the actual generated syntax."""

import ast
from collections import Counter
from pathlib import Path

import pytest

from ..qualification.hash_signatures import Case
from ..qualification.hex_signatures import CALLS, required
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

    line("from typing import assert_type")
    line("from git_crypto_migrate.types.dimensions import ByteLength")
    line("from git_crypto_migrate.types.u64 import U64")
    line("from git_crypto_migrate.types.timestamp import Timestamp")
    line(
        "from git_crypto_migrate.types.hashing import GitHash, Digest, ObjectFormat, DigestAlgorithm, HashFailure"
    )
    line(
        "from git_crypto_migrate.types.object_id import SourceObjectId, DestinationObjectId, HexFailure"
    )
    line(
        "from git_crypto_migrate.primitives.hexadecimal import encode_source_id, encode_destination_id, encode_digest, decode_source_id, decode_destination_id, decode_digest"
    )
    values = {
        "None": "None",
        "int": "32",
        "bool": "True",
        "str": "'sha256:' + '00'*32",
        "bytes": "bytes(32)",
        "bytearray": "bytearray(32)",
        "memoryview": "memoryview(vbytes)",
        "U64": "U64(value=32)",
        "ByteLength": "ByteLength(magnitude=vU64)",
        "Timestamp": "Timestamp(text='2000-01-01T00:00:00Z')",
        "ObjectFormat": "ObjectFormat.SHA256",
        "DigestAlgorithm": "DigestAlgorithm.SHA256",
        "HashFailure": "HashFailure.UNAVAILABLE",
        "HexFailure": "HexFailure.WIDTH",
        "SourceObjectId": "SourceObjectId(format=vObjectFormat, raw=vbytes)",
        "DestinationObjectId": "DestinationObjectId(format=vObjectFormat, raw=vbytes)",
        "GitHash": "GitHash(format=vObjectFormat, raw=vbytes)",
        "Digest": "Digest(algorithm=vDigestAlgorithm, raw=vbytes)",
    }
    for role, expr in values.items():
        line(f"v{role} = {expr}")
    results = {
        "decode_source_id": "SourceObjectId",
        "decode_destination_id": "DestinationObjectId",
        "decode_digest": "Digest",
    }
    for fn, params in CALLS.items():
        args = [f"{key}=v{role}" for key, role in params.items()]
        call = f"{fn}({', '.join(args)})"
        if fn in results:
            success = results[fn]
            line(f"r_{fn} = {call}")
            line(f"assert_type(r_{fn}, {success} | HexFailure)")
            line(f"if isinstance(r_{fn},HexFailure):")
            line(f"    assert_type(r_{fn}, HexFailure)")
            line("else:")
            line(f"    assert_type(r_{fn}, {success})")
        elif fn.startswith("encode"):
            line(f"assert_type({call}, str)")
        else:
            line(f"assert_type({call}, {fn})")
            for key, role in params.items():
                line(f"assert_type(v{fn}.{key}, {role})")
        notes = (
            []
            if fn in values
            else [f'note: "{fn}" defined in "git_crypto_migrate.primitives.hexadecimal"']
        )
        positional = f"{fn}({', '.join('v' + v for v in params.values())})"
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
    for cls in ("SourceObjectId", "DestinationObjectId"):
        line(
            f"v{cls} == v{cls}",
            f"v{cls} < v{cls}",
            f'error: Unsupported left operand type for < ("{cls}")  [operator]',
        )
        line(
            f"class Child{cls}: pass",
            f"class Child{cls}({cls}): pass",
            f'error: Cannot inherit from final class "{cls}"  [misc]',
        )
    line("def handle(f: HexFailure) -> None:")
    line(
        "    match f:",
        None,
        'error: Match statement has unhandled case for values of type "Literal[HexFailure.DIGIT]"  [exhaustive-match]',
        "note: If match statement is intended to be non-exhaustive, add `case _: pass`",
    )
    line("        case HexFailure.WIDTH: return")
    line("        case HexFailure.PREFIX: return")
    line("        case HexFailure.DIGIT: return", "")
    assert check(tmp_path / "positive.py", "\n".join(good), 0) == []
    source = "\n".join(bad)
    target = "encode_source_id(value=vDestinationObjectId)"
    for replacement in (
        "",
        "encode_source_id(value=vint)",
        "encode_source_id(value=vfloat)",
        "encode_digest(value=vDestinationObjectId)",
    ):
        inventory(source)
        with pytest.raises(AssertionError, match="population"):
            inventory(source.replace(target, replacement))
    diagnostics = check(path, source, 1)
    assert Counter(diagnostics) == Counter(expected)
    assert len(diagnostics) == 311
