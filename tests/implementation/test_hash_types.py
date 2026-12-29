"""Equal-width and equal-magnitude substitutions in both SHA-256 domains."""

from collections import Counter
from dataclasses import FrozenInstanceError
from typing import Any

import pytest

from git_crypto_migrate.primitives import hashing as api
from git_crypto_migrate.types import dimensions
from git_crypto_migrate.types.hashing import (
    Digest,
    DigestAlgorithm,
    GitHash,
    HashFailure,
    ObjectFormat,
)
from git_crypto_migrate.types.u64 import U64
from git_crypto_migrate.types.utf8 import ScalarCount

from ..qualification.dimensional_roles import ROLES
from ..qualification.hash_signatures import CALLS, Case, required


class Hostile:
    def __bytes__(self) -> bytes:
        raise AssertionError("coercion")

    def __iter__(self):
        raise AssertionError("iteration")

    def __index__(self):
        raise AssertionError("conversion")


def values() -> dict[str, Any]:
    n = U64(value=32)
    return {
        "None": None,
        "int": 32,
        "bool": True,
        "str": "sha256",
        "bytes": bytes(32),
        "bytearray": bytearray(32),
        "memoryview": memoryview(bytes(32)),
        "U64": n,
        "ScalarCount": ScalarCount(magnitude=n),
        "Iterator": iter((bytes(32),)),
        "ObjectFormat": ObjectFormat.SHA256,
        "DigestAlgorithm": DigestAlgorithm.SHA256,
        "HashFailure": HashFailure.UNAVAILABLE,
        "GitHash": GitHash(format=ObjectFormat.SHA256, raw=bytes(32)),
        "Digest": Digest(algorithm=DigestAlgorithm.SHA256, raw=bytes(32)),
        **{r: getattr(dimensions, r)(magnitude=n) for r in ROLES},
    }


def test_runtime():
    seen: Counter[Case] = Counter()
    data = values()
    assert data["Digest"] != data["GitHash"]
    for name, params in CALLS.items():
        op = getattr(api, name)
        result = GitHash if "git" in name.lower() else Digest

        def args(params=params):
            v = values()
            return {k: v[r] for k, r in params.items()}

        assert type(op(**args())) is result
        with pytest.raises(TypeError):
            op(*args().values())
        for key, role in params.items():
            bads = {**data, "hostile": Hostile()}
            if role in ("bytes", "ByteLength"):
                cls = type("Derived", (type(data[role]),), {})
                bads["subclass"] = cls(32) if role == "bytes" else cls(magnitude=data["U64"])
            for other, bad in bads.items():
                if role == other:
                    continue
                assert type(op(**args())) is result
                with pytest.raises(TypeError):
                    op(**{**args(), key: bad})
                if other in data:
                    seen[name, key, other] += 1
    assert seen == required()


def test_constructors():
    for op, key, alg, width in (
        (GitHash, "format", ObjectFormat.SHA1, 20),
        (GitHash, "format", ObjectFormat.SHA256, 32),
        (Digest, "algorithm", DigestAlgorithm.SHA256, 32),
        (Digest, "algorithm", DigestAlgorithm.SHA512, 64),
    ):
        kwargs: dict[str, Any] = {key: alg}
        for n in (0, width - 1, width + 1):
            value = op(**kwargs, raw=bytes(width))
            assert value.raw == bytes(width) and not hasattr(value, "__dict__")
            with pytest.raises(ValueError, match="width"):
                op(**kwargs, raw=bytes(n))
        with pytest.raises(FrozenInstanceError):
            setattr(value, "raw", b"")


def test_chunk_types():
    for bad in (
        None,
        Hostile(),
        bytearray(32),
        memoryview(bytes(32)),
        type("Derived", (bytes,), {})(32),
    ):
        op: Any = api.hash_git_chunks
        n = dimensions.ByteLength(magnitude=U64(value=32))
        assert (
            type(op(format=ObjectFormat.SHA256, chunks=iter([bytes(32)]), expected=n, limit=n))
            is GitHash
        )
        with pytest.raises(TypeError, match="exact bytes"):
            op(format=ObjectFormat.SHA256, chunks=iter([bad]), expected=n, limit=n)


def test_algorithm_inventories():
    for domain, expected in (
        (ObjectFormat, {"SHA1": "sha1", "SHA256": "sha256"}),
        (DigestAlgorithm, {"SHA256": "sha256", "SHA512": "sha512"}),
    ):
        assert len(domain) == len(domain.__members__) == 2
        assert {name: member.value for name, member in domain.__members__.items()} == expected
        for member in domain:
            assert type(member.value) is str and member != member.value
    roles = (ObjectFormat.SHA256, DigestAlgorithm.SHA256, "sha256")
    assert len(set(roles)) == 3
    mapping = dict(zip(roles, range(3), strict=True))
    assert [mapping[key] for key in roles] == [0, 1, 2]
