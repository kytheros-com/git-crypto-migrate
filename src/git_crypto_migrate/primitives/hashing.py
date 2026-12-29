"""One private provider state per call. No framing, acquisition or object interpretation."""

import hashlib
from collections.abc import Callable, Iterator
from typing import assert_never

from ..types.dimensions import ByteLength
from ..types.hashing import (
    Digest,
    DigestAlgorithm,
    GitHash,
    HashFailure,
    ObjectFormat,
    _digest_width,
    _object_width,
)
from ..types.u64 import U64


def _message_limit(selection: ObjectFormat | DigestAlgorithm) -> int:
    if (
        selection is ObjectFormat.SHA1
        or selection is ObjectFormat.SHA256
        or selection is DigestAlgorithm.SHA256
    ):
        return (1 << 61) - 1
    if selection is DigestAlgorithm.SHA512:
        return (1 << 125) - 1
    assert_never(selection)


def _consume(
    selection: ObjectFormat | DigestAlgorithm,
    chunks: Iterator[bytes],
    expected: ByteLength,
    limit: ByteLength,
) -> bytes | HashFailure:
    if type(expected) is not ByteLength or type(limit) is not ByteLength:
        raise TypeError("expected exact ByteLength")
    if not isinstance(chunks, Iterator):
        raise TypeError("expected a chunk iterator")
    remaining = expected
    if remaining.magnitude.value > _message_limit(selection):
        return HashFailure.ALGORITHM_LIMIT
    if remaining.magnitude.value > limit.magnitude.value:
        return HashFailure.LIMIT_EXCEEDED

    try:
        if selection is ObjectFormat.SHA1:
            constructor = hashlib.sha1
        elif selection is ObjectFormat.SHA256 or selection is DigestAlgorithm.SHA256:
            constructor = hashlib.sha256
        elif selection is DigestAlgorithm.SHA512:
            constructor = hashlib.sha512
        else:
            assert_never(selection)
    except AttributeError:
        return HashFailure.UNAVAILABLE
    # Refuse a different backend, including hashlib's built-in fallback.
    if constructor.__module__ != "_hashlib":
        return HashFailure.UNAVAILABLE
    try:
        state = constructor(usedforsecurity=True)
    except ValueError:
        return HashFailure.UNAVAILABLE
    width = (
        _object_width(selection)
        if isinstance(selection, ObjectFormat)
        else _digest_width(selection)
    )
    if state.name != selection.name.lower() or state.digest_size != width:
        raise RuntimeError("inconsistent hash provider")

    update: Callable[[bytes], object] = state.update
    for chunk in chunks:
        size = _size(chunk)
        if size.magnitude.value > remaining.magnitude.value:
            return HashFailure.LENGTH_MISMATCH
        if update(chunk) is not None:
            raise RuntimeError("invalid hash update")
        remaining = ByteLength(
            magnitude=U64(value=remaining.magnitude.value - size.magnitude.value)
        )
        del chunk
    if remaining.magnitude.value:
        return HashFailure.LENGTH_MISMATCH
    raw = state.digest()
    if type(raw) is not bytes or len(raw) != width:
        raise RuntimeError("invalid hash result")
    return raw


def hash_git_chunks(
    *, format: ObjectFormat, chunks: Iterator[bytes], expected: ByteLength, limit: ByteLength
) -> GitHash | HashFailure:
    if type(format) is not ObjectFormat:
        raise TypeError("expected exact ObjectFormat")
    result = _consume(format, chunks, expected, limit)
    if isinstance(result, HashFailure):
        return result
    return GitHash(format=format, raw=result)


def hash_digest_chunks(
    *, algorithm: DigestAlgorithm, chunks: Iterator[bytes], expected: ByteLength, limit: ByteLength
) -> Digest | HashFailure:
    if type(algorithm) is not DigestAlgorithm:
        raise TypeError("expected exact DigestAlgorithm")
    result = _consume(algorithm, chunks, expected, limit)
    if isinstance(result, HashFailure):
        return result
    return Digest(algorithm=algorithm, raw=result)


def _size(data: bytes) -> ByteLength:
    if type(data) is not bytes:
        raise TypeError("expected exact bytes")
    return ByteLength(magnitude=U64(value=len(data)))


def hash_git(*, format: ObjectFormat, data: bytes, limit: ByteLength) -> GitHash | HashFailure:
    return hash_git_chunks(format=format, chunks=iter((data,)), expected=_size(data), limit=limit)


def hash_digest(
    *, algorithm: DigestAlgorithm, data: bytes, limit: ByteLength
) -> Digest | HashFailure:
    return hash_digest_chunks(
        algorithm=algorithm, chunks=iter((data,)), expected=_size(data), limit=limit
    )
