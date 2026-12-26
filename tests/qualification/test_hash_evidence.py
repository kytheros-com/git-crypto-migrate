"""Compare complete library runs with external answers. No production subject."""

import hashlib
from collections import Counter
from itertools import accumulate, permutations, product

from . import hash_vectors as v

WIDTHS = {"sha1": 20, "sha256": 32, "sha512": 64}
SMALL = {0, 1, 54, 55, 56, 57, 63, 64, 65, 118, 119, 120, 121, 127, 128, 129}
LARGE = {0, 1, 110, 111, 112, 113, 127, 128, 129, 238, 239, 240, 241, 255, 256, 257}


def test_bindings():
    expected = {
        (role, "ObjectFormat", alg, WIDTHS[alg])
        for role, alg in product(("source", "destination"), ("sha1", "sha256"))
    }
    expected.update(
        {("digest", "DigestAlgorithm", "sha256", 32), ("digest", "DigestAlgorithm", "sha512", 64)}
    )
    assert len(v.BINDINGS) == len(expected) and set(v.BINDINGS) == expected
    admitted = {(role, alg) for role, _, alg, _ in expected}
    prohibited = set(product(("source", "destination", "digest"), WIDTHS)) - admitted
    assert len(v.PROHIBITED) == len(prohibited) and set(v.PROHIBITED) == prohibited
    abc = next(a for a in v.answers() if a.algorithm == "sha256" and a.source == "TEST1")
    typed = [(r, family, abc.digest) for r, family, alg, _ in v.BINDINGS if alg == "sha256"]
    assert len(typed) == 3
    for required, substitute in permutations(typed, 2):
        assert required[2] == substitute[2] and required[0] != substitute[0]
        assert (required[1] == substitute[1]) == ("digest" not in (required[0], substitute[0]))


def test_inventory():
    required: set[tuple[str, str, int]] = set()
    for alg in WIDTHS:
        block = 128 if alg == "sha512" else 64
        boundaries = LARGE if alg == "sha512" else SMALL
        required.update((alg, "ShortMsg", n) for n in range(block + 1))
        required.update((alg, "LongMsg", n) for n in (block + 99, block + 198))
        required.update((alg, "pattern", n) for n in boundaries if n > block)
        required.update(((alg, "TEST1", 3), (alg, "TEST3", 1_000_000)))
    rows = list(v.answers())
    assert Counter((a.algorithm, a.source, a.size) for a in rows) == Counter(required)
    assert len({(a.algorithm, a.message) for a in rows}) == len(rows)
    for a in rows:
        assert len(a.digest) == WIDTHS[a.algorithm]
        assert a.size == len(a.message)
        if a.source in ("ShortMsg", "LongMsg"):
            assert a.bits is not None and divmod(a.bits, 8) == (a.size, 0)
        else:
            assert a.bits is None
            if a.source == "pattern":
                assert a.message == bytes((131 * i) % 256 for i in range(a.size))
                assert 0 in a.message and max(a.message) >= 128
            elif a.source == "TEST1":
                assert a.message == b"abc"
            else:
                assert a.message == b"a" * 1_000_000


def test_table_identity():
    # Drift check only. The provenance of the expected answers is external.
    assert hashlib.sha256(v.TABLE.read_bytes()).hexdigest() == (
        "d153bbd7960a13c46830c0bf08f5640fde66beb0113315d57994f6efb54f00cd"
    )


def test_partitions():
    for answer in v.answers():
        data = answer.message
        # Select prescribed byte strides by fixture identity, independently of the generator.
        strides = {"stride-17": 17, "stride-73": 73}
        if answer.source == "TEST3":
            strides = {"stride-17": 17408, "stride-73": 74752}
        cuts = []
        counts: Counter[str] = Counter()
        for label, chunks in v.partitions(data):
            counts[label] += 1
            assert b"".join(chunks) == data, (answer.algorithm, answer.size, label)
            if label == "split":
                assert len(chunks) == 2
                cuts.append(len(chunks[0]))
            elif label == "octets":
                assert all(len(chunk) == 1 for chunk in chunks)
            elif label == "empty":
                assert chunks == (b"", data, b"", b"")
            elif label == "once":
                assert chunks == (data,)
            else:
                stride = strides[label]
                full, remainder = divmod(len(data), stride)
                lengths = (stride,) * full + ((remainder,) if remainder else ())
                assert tuple(map(len, chunks)) == lengths, (answer.algorithm, answer.size, label)
            state = hashlib.new(answer.algorithm)
            for chunk in chunks:
                state.update(chunk)
            assert state.digest() == answer.digest, (answer.algorithm, answer.size, label)
        expected = {"once": 1, "empty": 1, "stride-17": 1, "stride-73": 1}
        if answer.source != "TEST3":
            assert sorted(cuts) == list(range(answer.size + 1))
            expected.update(octets=1, split=answer.size + 1)
        assert counts == expected


def test_lengths():
    limits = {alg: ((1 << (128 if alg == "sha512" else 64)) - 1) // 8 for alg in WIDTHS}
    limits.update(u64=18446744073709551615, host=9223372036854775807, policy=17)
    assert v.TARGETS == limits
    rows = list(v.lengths())
    kinds = "below exact over empty late header header-over".split()
    assert Counter((r.target, r.kind) for r in rows) == Counter(product(limits, kinds))
    for row in rows:
        cap = limits[row.target]
        totals = list(accumulate(row.updates))
        assert all(type(n) is int and n >= 0 for n in row.updates)
        assert totals[-1] == row.total
        assert all(n <= cap for n in totals[:-1])
        assert row.accepted == (row.total <= cap)
        offsets = {"below": -1, "over": 1, "late": 1, "header-over": 1}
        assert row.total - cap == offsets.get(row.kind, 0)
        if row.kind.startswith("header"):
            assert totals[:-1] == [8]
        elif row.kind in ("empty", "late"):
            assert totals[:-1] == [cap]
        else:
            assert len(totals) == 1
    assert min(limits["sha512"], limits["u64"]) == limits["u64"]
    assert min(limits["sha256"], limits["u64"]) == limits["sha256"]


def test_completion():
    expected = {
        "unsupported": ("select", "unsupported", 0),
        "unavailable": ("open", "unavailable", 0),
        "initialization": ("init", "provider", 0),
        "first": ("update", "provider", 0),
        "second": ("update", "provider", 1),
        "finalization": ("finish", "provider", 3),
        "width": ("result", "invalid-output", 3),
        "type": ("result", "invalid-output", 3),
        "interrupted": ("read", "incomplete", 0),
        "early-end": ("read", "incomplete", 1),
        "exhausted": ("update", "resource", 1),
    }
    controls = [row for row in v.SCENARIOS if row.fault == "none"]
    assert len(controls) == 2 and {c.requested for c in controls} == {(), (b"a", b"bc")}
    for control in controls:
        assert control.publish and control.expected == "success" and control.stage == "finish"
        assert control.consumed == len(b"".join(control.requested))
    failures = [row for row in v.SCENARIOS if row.fault != "none"]
    assert Counter(row.fault for row in failures) == Counter(expected.keys())
    for row in failures:
        assert not row.publish
        assert (row.stage, row.expected, row.consumed) == expected[row.fault]
        assert row.requested == (() if row.fault == "interrupted" else (b"a", b"bc"))
        assert any(c.requested == row.requested for c in controls)
    # A valid elementary answer for the prefix does not establish end of input.
    incomplete = next(row for row in failures if row.fault == "early-end")
    for alg, width in WIDTHS.items():
        prefix = b"".join(incomplete.requested)[: incomplete.consumed]
        assert prefix == b"a" and not incomplete.publish
        good = next(a.digest for a in v.answers() if a.algorithm == alg and a.source == "TEST1")
        assert type(good) is bytes and len(good) == width
        for wrong in (good[:-1], good + b"\0"):
            assert type(wrong) is bytes and len(wrong) != width
        mutable = bytearray(good)
        assert type(mutable) is not bytes and mutable == good
