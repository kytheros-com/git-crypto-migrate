"""Completion, provider, arithmetic and lifetime controls."""

import hashlib
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest

from git_crypto_migrate.primitives import hashing as api
from git_crypto_migrate.types.dimensions import ByteLength
from git_crypto_migrate.types.hashing import Digest, DigestAlgorithm, GitHash, ObjectFormat
from git_crypto_migrate.types.hashing import HashFailure as F
from git_crypto_migrate.types.u64 import U64

from ..qualification.hash_vectors import FIPS, answers
from .mypy_control import ROOT

ABC = next(a.digest for a in answers() if a.algorithm == "sha256" and a.source == "TEST1")
ALG = DigestAlgorithm.SHA256
FMT = ObjectFormat.SHA256
PARTS = (b"a", b"b", b"c")


def length(n: int):
    return ByteLength(magnitude=U64(value=n))


def consume(parts=PARTS, n=3, cap=3):
    return api.hash_digest_chunks(
        algorithm=ALG, chunks=iter(parts), expected=length(n), limit=length(cap)
    )


def control():
    result = consume()
    assert type(result) is Digest and result.raw == ABC and result.algorithm is ALG


def test_order():
    control()
    assert consume((b"", b"a", b"", b"b", b"c", b"")) == Digest(algorithm=ALG, raw=ABC)
    empty = next(a.digest for a in answers() if a.algorithm == "sha256" and not a.size)
    assert consume((), 0, 0) == Digest(algorithm=ALG, raw=empty)
    assert consume((b"",), 0, 0) == Digest(algorithm=ALG, raw=empty)
    git = api.hash_git(format=FMT, data=b"abc", limit=length(3))
    assert type(git) is GitHash and git.raw == ABC and git.format is FMT
    assert git != consume()


def provider(patch: pytest.MonkeyPatch):
    state = Mock(digest_size=32)
    state.name = "sha256"
    state.digest.return_value = ABC
    state.update.return_value = None
    factory = Mock(return_value=state)
    factory.__module__ = "_hashlib"
    patch.setattr(api, "hashlib", SimpleNamespace(sha256=factory))
    control()
    factory.assert_called_once_with(usedforsecurity=True)
    assert state.method_calls == [
        call.update(b"a"),
        call.update(b"b"),
        call.update(b"c"),
        call.digest(),
    ]
    factory.reset_mock()
    return factory, state


def test_bounds(monkeypatch: pytest.MonkeyPatch):
    factory, state = provider(monkeypatch)
    assert consume(cap=2) is F.LIMIT_EXCEEDED
    factory.assert_not_called()
    for selector in (ObjectFormat.SHA1, FMT, ALG, DigestAlgorithm.SHA512):
        bound = min(FIPS[selector.value], 2**64 - 1)

        def run(n, selector=selector):
            if type(selector) is ObjectFormat:
                return api.hash_git_chunks(
                    format=selector, chunks=iter(()), expected=length(n), limit=length(n)
                )
            return api.hash_digest_chunks(
                algorithm=selector, chunks=iter(()), expected=length(n), limit=length(n)
            )

        with monkeypatch.context() as patch:
            patch.setattr(api, "hashlib", hashlib)
            for n in (bound - 1, bound):
                assert run(n) is F.LENGTH_MISMATCH
            if bound < 2**64 - 1:
                assert run(bound + 1) is F.ALGORITHM_LIMIT
            else:
                with pytest.raises(ValueError):
                    length(bound + 1)
    for parts, updates in (((b"a",), 1), ((b"a", b"bcd"), 1), ((*PARTS, b"x"), 3)):
        control()
        state.reset_mock()
        assert consume(parts) is F.LENGTH_MISMATCH
        assert state.update.call_count == updates
        state.digest.assert_not_called()


def test_stream_crosses_sequence_ceiling(monkeypatch: pytest.MonkeyPatch):
    # Qualify the remaining-byte ledger only. Two symbolic chunks each fit
    # the signed size domain, while their sum is one past its maximum.
    total = 2**63
    factory, state = provider(monkeypatch)
    state.name = "sha512"
    state.digest_size = 64
    state.digest.return_value = bytes(64)
    monkeypatch.setattr(api, "hashlib", SimpleNamespace(sha512=factory))
    monkeypatch.setattr(api, "_size", Mock(return_value=length(total // 2)))

    def run(expected: int, limit: int):
        state.reset_mock()
        return api.hash_digest_chunks(
            algorithm=DigestAlgorithm.SHA512,
            chunks=iter((b"a", b"b")),
            expected=length(expected),
            limit=length(limit),
        )

    def complete():
        assert run(total, total) == Digest(algorithm=DigestAlgorithm.SHA512, raw=bytes(64))
        assert state.method_calls == [call.update(b"a"), call.update(b"b"), call.digest()]
        factory.reset_mock()

    complete()
    assert run(total - 1, total) is F.LENGTH_MISMATCH
    assert state.method_calls == [call.update(b"a")]
    complete()
    assert run(total, total - 1) is F.LIMIT_EXCEEDED
    factory.assert_not_called()
    assert not state.method_calls


def test_acquisition(monkeypatch: pytest.MonkeyPatch):
    _, state = provider(monkeypatch)
    for prefix in ((), (b"a",), PARTS):
        control()
        state.reset_mock()
        failure = OSError("read")

        def broken(prefix=prefix, failure=failure):
            yield from prefix
            raise failure

        with pytest.raises(OSError) as caught:
            consume(broken())
        assert caught.value is failure and state.update.call_count == len(prefix)
        state.digest.assert_not_called()
    control()
    state.reset_mock()
    with pytest.raises(TypeError, match="exact bytes"):
        consume((b"a", bytearray(b"bc")))
    state.digest.assert_not_called()


def test_lifetime():
    # A generator resumes only after update. No consumer reference may survive.
    events: list[int | str] = []

    def source():
        for n in range(3):
            chunk = bytes([n]) * 4096
            before = sys.getrefcount(chunk)
            events.append(n)
            yield chunk
            assert sys.getrefcount(chunk) == before
        events.append("end")

    assert type(consume(source(), 12288, 12288)) is Digest
    assert events == [0, 1, 2, "end"]


def test_unavailable(monkeypatch: pytest.MonkeyPatch):
    factory, state = provider(monkeypatch)
    with monkeypatch.context() as patch:
        patch.delattr(api.hashlib, "sha256")
        assert consume() is F.UNAVAILABLE
    control()
    factory.reset_mock()
    factory.__module__ = "other"
    assert consume() is F.UNAVAILABLE
    factory.assert_not_called()
    factory.__module__ = "_hashlib"
    control()
    state.reset_mock()
    factory.side_effect = ValueError("restricted")
    assert consume() is F.UNAVAILABLE
    assert not state.method_calls
    factory.side_effect = None
    control()
    factory.side_effect = ValueError()
    assert api.hash_git(format=FMT, data=b"abc", limit=length(3)) is F.UNAVAILABLE


@pytest.mark.parametrize("stage", ["open", "first", "middle", "last", "finish", "result"])
@pytest.mark.parametrize("kind", [MemoryError, RuntimeError])
def test_fault(monkeypatch: pytest.MonkeyPatch, stage: str, kind: type[Exception]):
    factory, state = provider(monkeypatch)
    error = kind()
    if stage == "open":
        factory.side_effect = error
    elif stage == "finish":
        state.digest.side_effect = error
    elif stage == "result":
        monkeypatch.setattr(api, "Digest", Mock(side_effect=error))
    else:
        index = ["first", "middle", "last"].index(stage)
        state.update.side_effect = [None] * index + [error]
    with pytest.raises(kind) as caught:
        consume()
    assert caught.value is error
    if stage not in ("finish", "result"):
        state.digest.assert_not_called()
    if stage in ("first", "middle", "last"):
        assert state.update.call_count == index + 1


def test_provider_defects(monkeypatch: pytest.MonkeyPatch):
    _, state = provider(monkeypatch)
    for attr, bad in (("name", "sha1"), ("digest_size", 20)):
        control()
        with monkeypatch.context() as patch:
            patch.setattr(state, attr, bad)
            with pytest.raises(RuntimeError, match="inconsistent"):
                consume()
    for raw in (ABC[:-1], ABC + b"x", bytearray(ABC), memoryview(ABC), None):
        control()
        with monkeypatch.context() as patch:
            patch.setattr(state.digest, "return_value", raw)
            with pytest.raises(RuntimeError, match="invalid hash result"):
                consume()
    control()
    with monkeypatch.context() as patch:
        patch.setattr(state.update, "return_value", False)
        with pytest.raises(RuntimeError, match="invalid hash update"):
            consume()
    control()
    state.update.side_effect = ValueError("unexpected")
    with pytest.raises(ValueError, match="unexpected"):
        consume()


def test_optimized():
    code = """
import sys
sys.path.insert(0,sys.argv[1])
from git_crypto_migrate.primitives.hashing import hash_git_chunks
from git_crypto_migrate.types.hashing import GitHash,HashFailure as F,ObjectFormat,DigestAlgorithm
from git_crypto_migrate.types.dimensions import ByteLength
from git_crypto_migrate.types.u64 import U64
def run(parts,fmt=ObjectFormat.SHA256,cap=3):
    return hash_git_chunks(format=fmt,chunks=iter(parts),expected=ByteLength(magnitude=U64(value=3)),limit=ByteLength(magnitude=U64(value=cap)))
if __debug__ or run([b"a",b"bc"])!=GitHash(format=ObjectFormat.SHA256,raw=bytes.fromhex(sys.argv[2])): raise SystemExit("answer")
if run([b"a"]) is not F.LENGTH_MISMATCH or run([b"abc"],cap=2) is not F.LIMIT_EXCEEDED: raise SystemExit("bounds")
for args in (([b"abc"],DigestAlgorithm.SHA256),([bytearray(b"abc")],)):
    try: run(*args)
    except TypeError: pass
    else: raise SystemExit("type")
try: GitHash(format=ObjectFormat.SHA256,raw=b"")
except ValueError: pass
else: raise SystemExit("width")
"""
    subprocess.run(
        [sys.executable, "-IBO", "-c", code, str(ROOT / "src"), ABC.hex()], check=True, timeout=10
    )


def test_single_pass():
    class Source:
        def __init__(self):
            self.opens = self.reads = 0

        def __iter__(self):
            self.opens += 1
            return self

        def __next__(self):
            self.reads += 1
            if self.reads > 3:
                raise StopIteration
            return PARTS[self.reads - 1]

    stream = Source()
    assert api.hash_digest_chunks(
        algorithm=ALG, chunks=stream, expected=length(3), limit=length(4)
    ) == Digest(algorithm=ALG, raw=ABC)
    assert (stream.opens, stream.reads) == (1, 4)


@pytest.mark.parametrize("selector", [ObjectFormat.SHA1, FMT, ALG, DigestAlgorithm.SHA512])
@pytest.mark.parametrize("prefix", [(), (b"", b"")])
def test_empty_acquisition(monkeypatch, selector, prefix):
    raw = next(a.digest for a in answers() if a.algorithm == selector.value and not a.size)
    state = Mock(digest_size=len(raw))
    state.name = selector.value
    state.digest.return_value = raw
    state.update.return_value = None
    factory = Mock(return_value=state)
    factory.__module__ = "_hashlib"
    monkeypatch.setattr(api, "hashlib", SimpleNamespace(**{selector.value: factory}))

    def run(chunks):
        zero = length(0)
        if type(selector) is ObjectFormat:
            return api.hash_git_chunks(format=selector, chunks=chunks, expected=zero, limit=zero)
        return api.hash_digest_chunks(algorithm=selector, chunks=chunks, expected=zero, limit=zero)

    expected = (
        GitHash(format=selector, raw=raw)
        if type(selector) is ObjectFormat
        else Digest(algorithm=selector, raw=raw)
    )
    exhausted = Mock()

    def complete():
        yield from ()
        exhausted()

    assert run(complete()) == expected
    exhausted.assert_called_once_with()
    assert state.method_calls == [call.digest()]
    state.reset_mock()
    failure = OSError("read")

    def broken():
        yield from prefix
        raise failure

    with pytest.raises(OSError) as caught:
        run(broken())
    assert caught.value is failure
    assert state.method_calls == [call.update(chunk) for chunk in prefix]
    state.digest.assert_not_called()
