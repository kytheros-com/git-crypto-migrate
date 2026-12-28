"""AF-003 full-string controls for each role and algorithm."""

from collections import Counter
from functools import partial
from itertools import product
from typing import Any
from unittest.mock import Mock

import pytest

from git_crypto_migrate.primitives import hexadecimal as api
from git_crypto_migrate.types.hashing import Digest, DigestAlgorithm, ObjectFormat
from git_crypto_migrate.types.object_id import DestinationObjectId, SourceObjectId
from git_crypto_migrate.types.object_id import HexFailure as F

from ..qualification.encoding_vectors import TAGS, hex_errors
from ..qualification.hex_cases import (
    DIGITS,
    nibbles,
    octets,
    patterns,
    spelling,
    substitutions,
    unpack,
)


def operations(role: str, tag: str):
    if role == "digest":
        alg = DigestAlgorithm(tag[:-1])
        return (
            Digest,
            partial(Digest, algorithm=alg),
            api.encode_digest,
            partial(api.decode_digest, algorithm=alg),
        )
    fmt = ObjectFormat(tag[:-1])
    if role == "source":
        return (
            SourceObjectId,
            partial(SourceObjectId, format=fmt),
            api.encode_source_id,
            partial(api.decode_source_id, format=fmt),
        )
    assert role == "destination"
    return (
        DestinationObjectId,
        partial(DestinationObjectId, format=fmt),
        api.encode_destination_id,
        partial(api.decode_destination_id, format=fmt),
    )


def pair(ops: Any, raw: bytes, text: str):
    cls, make, encode, decode = ops
    value = make(raw=raw)
    encoded = encode(value=value)
    assert type(encoded) is str and encoded == text
    decoded = decode(text=text)
    assert type(decoded) is cls and decoded == value
    assert type(decoded.raw) is bytes and decoded.raw == raw
    assert encode(value=decoded) == text and decode(text=encoded) == value


@pytest.mark.parametrize("role,tag,width", TAGS)
def test_patterns(role: str, tag: str, width: int):
    ops = operations(role, tag)
    for raw, body in patterns(width):
        pair(ops, raw, tag + body)


def test_places():
    counts: Counter[str] = Counter()
    for role, tag, width in TAGS:
        ops = operations(role, tag)
        for raw in octets(width):
            pair(ops, raw, tag + spelling(raw))
            counts["byte"] += 1
        for body in nibbles(width):
            pair(ops, unpack(body), tag + body)
            counts["digit"] += 1
    assert counts == {"byte": 51200, "digit": 6400}


def test_ascii():
    counts: Counter[str] = Counter()
    for role, tag, width in TAGS:
        ops: Any = operations(role, tag)
        decode = ops[-1]
        base = tag + "a5" * width
        raw = b"\xa5" * width
        seen: Counter[tuple[int, int]] = Counter()
        for i, n, text in substitutions(base):
            seen[i, n] += 1
            if text == base:
                pair(ops, raw, text)
                counts["same"] += 1
            elif i >= len(tag) and chr(n) in DIGITS:
                changed = unpack(text[len(tag) :])
                assert changed != raw
                pair(ops, changed, text)
                counts["changed"] += 1
            else:
                expected = F.PREFIX if i < len(tag) else F.DIGIT
                assert decode(text=base).raw == raw
                assert decode(text=text) is expected
                counts[expected.name] += 1
        assert seen == Counter(product(range(len(base)), range(128)))
    assert counts == {"same": 438, "changed": 6000, "PREFIX": 4826, "DIGIT": 44800}


@pytest.mark.parametrize("role,tag,width", TAGS)
def test_invalid(role: str, tag: str, width: int):
    ops: Any = operations(role, tag)
    decode = ops[-1]
    body = "f" * (width * 2)
    base = tag + body

    def reject(text: str, reason: F):
        assert decode(text=base).raw == b"\xff" * width
        assert decode(text=text) is reason, (text, reason)

    for key, bad in hex_errors(tag, body):
        if key in ("separator", "prefix-case") or (key == "unknown" and len(tag) == 7):
            reject(bad, F.PREFIX)
        elif key in ("upper", "mixed", "digit", "nul", "space"):
            reject(bad, F.DIGIT)
        else:
            reject(bad, F.WIDTH)
    for i in range(len(base)):
        reject(base[:i], F.WIDTH)
        for char in "９٢Ａｆ：\ud800\udfff\u00a0":
            reject(base[:i] + char + base[i + 1 :], F.PREFIX if i < len(tag) else F.DIGIT)
    for tail in (" ", "\n", "\r\n", "\x00", "0", "ff", tag, base):
        reject(base + tail, F.WIDTH)
        reject(tail + base, F.WIDTH)
    for other, size in (("sha1:", 20), ("sha256:", 32), ("sha512:", 64)):
        if tag != other:
            reject(other + "f" * (2 * size), F.WIDTH)
            reject(other + body, F.PREFIX if len(other) == len(tag) else F.WIDTH)
    reject(tag.upper() + "G" + body[1:], F.PREFIX)
    reject(tag + " " + body[1:], F.DIGIT)
    reject(tag + body[:2] + "  " + body[4:], F.DIGIT)
    reject(tag + body[:-1] + "\n", F.DIGIT)


def test_faults(monkeypatch: pytest.MonkeyPatch):
    ops: Any = operations("source", "sha1:")
    _, make, encode, decode = ops
    raw = bytes(20)
    text = "sha1:" + "00" * 20
    for stage in ("_hex", "_unhex"):

        def run(stage=stage):
            return encode(value=make(raw=raw)) if stage == "_hex" else decode(text=text)

        for error in (MemoryError(), OSError(), RuntimeError()):
            pair(ops, raw, text)
            with monkeypatch.context() as patch:
                patch.setattr(api, stage, Mock(side_effect=error))
                with pytest.raises(type(error)) as failure:
                    run()
                assert failure.value is error
        wrong = (
            (b"", "0", "A" * 40, "1" * 40) if stage == "_hex" else (bytearray(raw), b"", b"X" * 20)
        )
        for value in wrong:
            pair(ops, raw, text)
            with monkeypatch.context() as patch:
                patch.setattr(api, stage, Mock(return_value=value))
                with pytest.raises(RuntimeError, match="inconsistent"):
                    run()
    pair(ops, raw, text)
    error2 = ValueError("injected")
    mock = Mock(side_effect=error2)
    monkeypatch.setattr(api, "_unhex", mock)
    assert decode(text=text + "0" * 1000000) is F.WIDTH
    assert decode(text=text[:-1] + " ") is F.DIGIT
    mock.assert_not_called()
    with pytest.raises(RuntimeError, match="rejected") as defect:
        decode(text=text)
    assert defect.value.__cause__ is error2
