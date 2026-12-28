"""Complete AF-003 spellings. Each caller selects a role and binds the algorithm."""

import re

from ..types.hashing import Digest, DigestAlgorithm, ObjectFormat
from ..types.object_id import DestinationObjectId, HexFailure, SourceObjectId

_DIGITS = re.compile("[0-9a-f]+")
_hex = bytes.hex
_unhex = bytes.fromhex


def _encode(prefix: str, raw: bytes) -> str:
    body = _hex(raw)
    if (
        type(body) is not str
        or len(body) != 2 * len(raw)
        or not _DIGITS.fullmatch(body)
        or bytes.fromhex(body) != raw
    ):
        raise RuntimeError("inconsistent hexadecimal encoder output")
    return prefix + body


def _decode(text: str, prefix: str, width: int) -> bytes | HexFailure:
    if type(text) is not str:
        raise TypeError("expected exact str")
    if len(text) != len(prefix) + 2 * width:
        return HexFailure.WIDTH
    if not text.startswith(prefix):
        return HexFailure.PREFIX
    body = text[len(prefix) :]
    if not _DIGITS.fullmatch(body):
        return HexFailure.DIGIT
    try:
        raw = _unhex(body)
    except ValueError as exc:
        raise RuntimeError("decoder rejected canonical hexadecimal") from exc
    if type(raw) is not bytes or len(raw) != width or raw.hex() != body:
        raise RuntimeError("inconsistent hexadecimal decoder output")
    return raw


def _object_bytes(text: str, format: ObjectFormat) -> bytes | HexFailure:
    if type(format) is not ObjectFormat:
        raise TypeError("expected exact ObjectFormat")
    return _decode(text, format.value + ":", 20 if format is ObjectFormat.SHA1 else 32)


def encode_source_id(*, value: SourceObjectId) -> str:
    if type(value) is not SourceObjectId:
        raise TypeError("expected exact SourceObjectId")
    return _encode(value.format.value + ":", value.raw)


def decode_source_id(*, text: str, format: ObjectFormat) -> SourceObjectId | HexFailure:
    raw = _object_bytes(text, format)
    if isinstance(raw, HexFailure):
        return raw
    return SourceObjectId(format=format, raw=raw)


def encode_destination_id(*, value: DestinationObjectId) -> str:
    if type(value) is not DestinationObjectId:
        raise TypeError("expected exact DestinationObjectId")
    return _encode(value.format.value + ":", value.raw)


def decode_destination_id(*, text: str, format: ObjectFormat) -> DestinationObjectId | HexFailure:
    raw = _object_bytes(text, format)
    if isinstance(raw, HexFailure):
        return raw
    return DestinationObjectId(format=format, raw=raw)


def encode_digest(*, value: Digest) -> str:
    if type(value) is not Digest:
        raise TypeError("expected exact Digest")
    return _encode(value.algorithm.value + ":", value.raw)


def decode_digest(*, text: str, algorithm: DigestAlgorithm) -> Digest | HexFailure:
    if type(algorithm) is not DigestAlgorithm:
        raise TypeError("expected exact DigestAlgorithm")
    raw = _decode(text, algorithm.value + ":", 64 if algorithm is DigestAlgorithm.SHA512 else 32)
    if isinstance(raw, HexFailure):
        return raw
    return Digest(algorithm=algorithm, raw=raw)
