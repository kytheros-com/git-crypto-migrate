"""AF-003 tokens only. All external strings are compared against literal fixtures."""

import operator
import subprocess
import sys
from collections import Counter
from itertools import product
from typing import Any
from unittest.mock import PropertyMock, patch

import pytest

from git_crypto_migrate.primitives import vocabulary as api
from git_crypto_migrate.types.vocabulary import FieldSelector, ObjectType, TokenFailure

from ..qualification.vocabulary_cases import FIELDS, OBJECTS, TOKENS
from .mypy_control import ROOT

DOMAINS = (
    (OBJECTS, ObjectType, api.encode_object_type, api.decode_object_type),
    (FIELDS, FieldSelector, api.encode_field_selector, api.decode_field_selector),
)
INVALID = TokenFailure.INVALID_TOKEN


@pytest.mark.parametrize(("expected", "enum", "encode", "decode"), DOMAINS)
def test_vocabulary(expected: dict[str, str], enum: Any, encode: Any, decode: Any):
    assert set(enum.__members__) == set(expected)
    assert len(enum) == len(expected)
    for name, token in expected.items():
        member = enum[name]
        assert type(member) is enum and member.name == name
        assert type(member.value) is str and member.value == token
        assert member != token and token != member
        text = encode(value=member)
        assert type(text) is str and text == token
        result = decode(text=token)
        assert type(result) is enum and result is member
        assert decode(text=text) is member
        assert encode(value=result) == token
        for compare in (operator.lt, operator.le, operator.gt, operator.ge):
            with pytest.raises(TypeError):
                compare(member, member)
    for other in set(TOKENS.values()) - set(expected.values()):
        assert decode(text=other) is INVALID


def test_coexistence():
    assert len(OBJECTS) == 4 and len(FIELDS) == 2 and len(set(TOKENS.values())) == 6
    assert list(TokenFailure.__members__) == ["INVALID_TOKEN"]
    keys: dict[object, str] = {}
    for expected, enum, _, _ in DOMAINS:
        for name, token in expected.items():
            keys[enum[name]] = name
            keys[token] = token
    assert len(keys) == len(set(keys)) == 12
    for enum in (ObjectType, FieldSelector):
        for item in enum:
            assert keys[item] == item.name and keys[item.value] == item.value


def check(text: str) -> None:
    for expected, enum, _, decode in DOMAINS:
        wanted = next((enum[name] for name, token in expected.items() if token == text), INVALID)
        assert decode(text=text) is wanted


def test_ascii_edits():
    # Retain source and edit position even when repeated letters give identical outputs.
    substitution: Counter[tuple[str, int, int]] = Counter()
    insertion: Counter[tuple[str, int, int]] = Counter()
    deletion: Counter[tuple[str, int]] = Counter()
    valid: Counter[str] = Counter()
    for token in TOKENS.values():
        check(token)
        for i in range(len(token) + 1):
            before, after = token[:i], token[i:]
            if after:
                check(before + after[1:])
                deletion[token, i] += 1
            for code in range(128):
                char = chr(code)
                check(before + char + after)
                insertion[token, i, code] += 1
                if after:
                    spelling = before + char + after[1:]
                    check(spelling)
                    substitution[token, i, code] += 1
                    if spelling in TOKENS.values():
                        valid[spelling] += 1
    # Derive positions separately from literal AF-003 widths and enumerate character first.
    widths = {"tag": 3, "blob": 4, "tree": 4, "commit": 6, "content": 7, "message": 7}
    assert deletion == Counter((s, i) for s, width in widths.items() for i in range(width))
    assert substitution == Counter(
        (s, i, k) for k, s in product(range(128), widths) for i in range(widths[s])
    )
    assert insertion == Counter(
        (s, i, k) for k, s in product(range(128), widths) for i in range(widths[s] + 1)
    )
    assert deletion.total() == 31
    assert insertion.total() == 4736
    assert substitution.total() == 3968
    assert valid == Counter(widths)


def test_other_spellings():
    check("")
    for token in TOKENS.values():
        check(token)
        for i in range(len(token)):
            check(token[:i])
            check(token[i + 1 :])
            for (
                ch
            ) in "\u00a0\u2003\u200b\ufeff\ud800\udfff\ufffd\u043e\u0430\u0435\uff54\U0001f600":
                check(token[:i] + ch + token[i + 1 :])
        for changed in (
            token.upper(),
            token.title(),
            " " + token + " ",
            token + "\0ignored",
            token * 2,
            "\u2003" + token,
            token + "\u00a0",
        ):
            check(changed)
    for unknown in ("other", "missing", "object", "null", "git", "tagged", "contents", "treeish"):
        check(unknown)


@pytest.mark.parametrize(("expected", "enum", "encode", "decode"), DOMAINS)
def test_bounds_and_faults(expected: dict[str, str], enum: Any, encode: Any, decode: Any):
    token = next(iter(expected.values()))
    assert decode(text=token) is enum(token)
    widths = set(map(len, expected.values()))
    with patch.object(api, enum.__name__) as lookup:
        lookup.__iter__.side_effect = AssertionError("unexpected vocabulary access")
        for width in (*range(10), 2**22):
            if width not in widths:
                assert decode(text="x" * width) is INVALID
        lookup.__iter__.assert_not_called()
        with pytest.raises(AssertionError, match="unexpected vocabulary access"):
            decode(text=token)
    for exc in (MemoryError, OSError, ValueError, RuntimeError):
        member = enum(token)
        assert encode(value=member) == token
        with (
            patch.object(enum, "value", create=True, new_callable=PropertyMock, side_effect=exc),
            pytest.raises(exc),
        ):
            encode(value=member)
        assert decode(text=token) is member
        with patch.object(api, enum.__name__) as lookup:
            lookup.__iter__.side_effect = exc
            with pytest.raises(exc):
                decode(text=token)


def test_optimized():
    subprocess.run(
        [
            sys.executable,
            "-IOB",
            "-c",
            f"""
import sys
sys.path.insert(0,{str(ROOT / "src")!r})
from git_crypto_migrate.primitives.vocabulary import encode_object_type,decode_object_type,encode_field_selector,decode_field_selector
from git_crypto_migrate.types.vocabulary import ObjectType,FieldSelector,TokenFailure
class Child(str): pass
for enc,dec,value,other,token in [(encode_object_type,decode_object_type,ObjectType.BLOB,FieldSelector.CONTENT,'blob'),(encode_field_selector,decode_field_selector,FieldSelector.MESSAGE,ObjectType.TAG,'message')]:
 if enc(value=value)!=token or dec(text=token) is not value: raise SystemExit(1)
 if dec(text=token.upper()) is not TokenFailure.INVALID_TOKEN: raise SystemExit(2)
 for call in (lambda:enc(value=other),lambda:dec(text=Child(token))):
  try: call()
  except TypeError: continue
  raise SystemExit(3)
""",
        ],
        check=True,
        timeout=10,
    )
