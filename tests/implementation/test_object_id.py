"""Full-width nominal controls, including identical SHA-256 constituents."""

import subprocess
import sys
from collections import Counter
from dataclasses import FrozenInstanceError
from typing import Any

import pytest

from git_crypto_migrate.primitives import hexadecimal as api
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

from ..qualification.hash_signatures import Case
from ..qualification.hex_signatures import CALLS, required
from .mypy_control import ROOT

FMT = ObjectFormat.SHA256
ALG = DigestAlgorithm.SHA256
RAW = bytes(range(32))
TEXT = "sha256:000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f"


def test_identity():
    source = SourceObjectId(format=FMT, raw=RAW)
    dest = DestinationObjectId(format=FMT, raw=RAW)
    digest = Digest(algorithm=ALG, raw=RAW)
    git = GitHash(format=FMT, raw=RAW)
    assert (
        api.encode_source_id(value=source)
        == api.encode_destination_id(value=dest)
        == api.encode_digest(value=digest)
        == TEXT
    )
    roles = (source, dest, git, digest)
    assert len(set(roles)) == 4
    mapping = {value: i for i, value in enumerate(roles)}
    assert len(mapping) == 4
    assert mapping[SourceObjectId(format=FMT, raw=RAW)] == 0
    assert mapping[DestinationObjectId(format=FMT, raw=RAW)] == 1
    assert mapping[git] == 2 and mapping[digest] == 3
    for cls in (SourceObjectId, DestinationObjectId):
        first = cls(format=FMT, raw=RAW)
        same = cls(format=FMT, raw=RAW)
        other = cls(format=FMT, raw=RAW[::-1])
        assert first == same and hash(first) == hash(same) and first != other
        assert not hasattr(first, "__dict__")
        for field in ("raw", "format"):
            with pytest.raises(FrozenInstanceError):
                setattr(first, field, None)
        with pytest.raises(TypeError):
            unordered: list[Any] = [first, other]
            sorted(unordered)


def test_width():
    for cls in (SourceObjectId, DestinationObjectId):
        for fmt, width in ((ObjectFormat.SHA1, 20), (FMT, 32)):
            for n in (0, width - 1, width + 1, 52 - width, 64):
                value = cls(format=fmt, raw=bytes(width))
                assert value.format is fmt and value.raw == bytes(width)
                with pytest.raises(ValueError, match="width"):
                    cls(format=fmt, raw=bytes(n))


def trap(*args: object) -> Any:
    raise AssertionError("unexpected coercion or attribute access")


class Hostile:
    __bytes__ = __str__ = __index__ = __len__ = trap
    format = raw = algorithm = value = property(trap)


def test_types():
    n = U64(value=32)
    values: dict[str, Any] = {
        "None": None,
        "int": 32,
        "bool": True,
        "str": TEXT,
        "bytes": RAW,
        "bytearray": bytearray(RAW),
        "memoryview": memoryview(RAW),
        "U64": n,
        "ByteLength": ByteLength(magnitude=n),
        "ObjectFormat": FMT,
        "DigestAlgorithm": ALG,
        "GitHash": GitHash(format=FMT, raw=RAW),
        "Digest": Digest(algorithm=ALG, raw=RAW),
        "SourceObjectId": SourceObjectId(format=FMT, raw=RAW),
        "DestinationObjectId": DestinationObjectId(format=FMT, raw=RAW),
        "HexFailure": HexFailure.WIDTH,
        "HashFailure": HashFailure.UNAVAILABLE,
        "Timestamp": Timestamp(text="2000-01-01T00:00:00Z"),
    }
    results = {
        "decode_source_id": SourceObjectId,
        "decode_destination_id": DestinationObjectId,
        "decode_digest": Digest,
    }
    seen: Counter[Case] = Counter()
    for name, params in CALLS.items():
        op = getattr(api, name) if "_" in name else type(values[name])
        args = {k: values[v] for k, v in params.items()}
        result = results.get(name, str if name.startswith("encode") else op)
        assert type(op(**args)) is result
        with pytest.raises(TypeError):
            op(*args.values())
        for key, role in params.items():
            bads = {**values, "hostile": Hostile()}
            if role not in ("DigestAlgorithm", "ObjectFormat"):
                cls = type(values[role])
                derived = type(
                    "Derived",
                    (cls,),
                    {
                        "__len__": trap,
                        "raw": property(trap),
                        "format": property(trap),
                        "algorithm": property(trap),
                    },
                )
                bads["derived"] = (
                    derived(values[role]) if cls in (bytes, str) else object.__new__(derived)
                )
            for other, bad in bads.items():
                if other == role:
                    continue
                assert type(op(**args)) is result
                with pytest.raises(TypeError, match="expected exact"):
                    op(**{**args, key: bad})
                if other in values:
                    seen[name, key, other] += 1
    assert seen == required()


def test_optimized():
    code = """
import sys
sys.path.insert(0,sys.argv[1])
from git_crypto_migrate.primitives.hexadecimal import encode_source_id,decode_source_id
from git_crypto_migrate.types.object_id import SourceObjectId,DestinationObjectId,HexFailure as F
from git_crypto_migrate.types.hashing import ObjectFormat,DigestAlgorithm
fmt=ObjectFormat.SHA256
raw=bytes(range(32))
text=sys.argv[2]
s=SourceObjectId(format=fmt,raw=raw)
if __debug__ or encode_source_id(value=s)!=text or decode_source_id(text=text,format=fmt)!=s: raise SystemExit("control")
for bad,why in [(text+"0",F.WIDTH),("S"+text[1:],F.PREFIX),(text[:-1]+"F",F.DIGIT)]:
    if decode_source_id(text=bad,format=fmt) is not why: raise SystemExit("grammar")
for fn,args,err in [(SourceObjectId,dict(format=fmt,raw=raw[:-1]),ValueError),
    (SourceObjectId,dict(format=fmt,raw=bytearray(raw)),TypeError),
    (decode_source_id,dict(text=text,format=DigestAlgorithm.SHA256),TypeError),
    (encode_source_id,dict(value=DestinationObjectId(format=fmt,raw=raw)),TypeError)]:
    try: fn(**args)
    except err: pass
    else: raise SystemExit("invariant")
"""
    subprocess.run(
        [sys.executable, "-IBO", "-c", code, str(ROOT / "src"), TEXT], check=True, timeout=10
    )
