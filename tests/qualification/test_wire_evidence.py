"""Scalar, cursor and size evidence for Phase 1A §3."""

from functools import partial
from itertools import product

from hypothesis import given
from hypothesis import strategies as st

from . import encoding_vectors as v
from .encoding_oracles import decimal, endpoint, positional, word
from .math_vectors import H, M


def test_decimal():
    assert dict(v.DECIMALS) == {str(n): n for n in (0, 1, 10**19, M)}
    assert len(v.DECIMALS) == 4
    for text, n in v.DECIMALS:
        assert decimal(text) == n
    for n in range(1000):
        assert decimal(str(n)) == n
        assert decimal("0" + str(n)) == "lexical"
    for power, delta in product(range(20), (-1, 0, 1)):
        n = 10**power + delta
        assert decimal(str(n)) == n
    categories = "empty zero leading plus minus left middle right unicode nul suffix"
    categories += " fraction exponent overflow width excess"
    assert sorted(row[0] for row in v.DECIMAL_ERRORS) == sorted(categories.split())
    assert len({bad for _, _, bad in v.DECIMAL_ERRORS}) == len(v.DECIMAL_ERRORS)
    for key, good, bad in v.DECIMAL_ERRORS:
        if key == "excess":
            assert len(bad) > 4300
        if key in {"overflow", "width", "excess"}:
            assert bad.isascii() and bad.isdecimal() and bad[0] != "0"
        if key == "overflow":
            assert len(bad) == 20 and int(bad) == M + 1
        assert isinstance(decimal(good), int)
        reason = {"overflow": "overflow", "width": "width", "excess": "width"}.get(key, "lexical")
        assert decimal(bad) == reason
    # A consumer ceiling has no effect on validity of the spelling.
    for n in (6, 7, 8):
        value = decimal(str(n))
        assert isinstance(value, int) and (value <= 7) == (n != 8)


def test_words():
    assert len(set(v.WORDS)) == len(v.WORDS) == 5
    assert set(dict(v.WORDS)) == {0, 1, M, 81985529216486895, M - (2**56 - 2)}
    for n, data in v.WORDS:
        assert word(n) == data and positional(data, 256) == n
    for bit in range(64):
        expected = bytearray(8)
        expected[7 - bit // 8] = 1 << (bit % 8)
        assert word(1 << bit) == expected
        assert positional(expected, 256) == 1 << bit


def test_interval_controls():
    for framed, origin in product((False, True), (0, 3)):
        prefix = b"abc"[:origin]
        data = prefix + v.ZERO
        end = origin + 8
        for exact in (False, True):
            check = partial(endpoint, data, framed=framed, exact=exact)

            assert check(origin, end) == end
            for length in range(8):
                assert check(origin, origin + length) == "header"
                truncated = data[: origin + length]
                read = partial(endpoint, truncated, framed=framed, exact=exact)
                assert read(origin, len(truncated)) == "header"
            assert check(-1, end) == "bounds"
            assert check(end + 1, end) == "bounds"
            assert check(origin, end + 1) == "bounds"
            assert endpoint(data + b"x", origin, end + 1, framed=framed, exact=exact) == (
                "trailing" if exact else end
            )


def test_frames():
    assert len(v.FRAMES) == len({p for p, *_ in v.FRAMES}) == 5
    assert {len(p) for p, *_ in v.FRAMES} == {0, 1, 3, 8, 9}
    for payload, wire, consumed, next_cursor in v.FRAMES:
        assert wire == word(len(payload)) + payload
        assert consumed == len(wire) == 8 + len(payload)
        assert next_cursor == consumed + 3
        data = b"abc" + wire
        assert endpoint(data, 3, len(data), framed=True, exact=True) == next_cursor
        assert endpoint(data + b"!", 3, len(data) + 1, framed=True, exact=False) == next_cursor
        assert endpoint(data + b"!", 3, len(data) + 1, framed=True, exact=True) == "trailing"
        if payload:
            assert endpoint(data, 3, len(data) - 1, framed=True, exact=False) == "payload"


def test_streams():
    assert len(v.STREAMS) == len({data for data, _, _ in v.STREAMS}) == 7
    assert sorted(stops for _, stops, _ in v.STREAMS) == [(), (), (8,), (8,), (8, 17), (9,), (9,)]
    for data, stops, terminal in v.STREAMS:
        start = 0
        for stop in stops:
            assert endpoint(data, start, len(data), framed=True, exact=False) == stop
            expected = stop if stop == len(data) else "trailing"
            assert endpoint(data, start, len(data), framed=True, exact=True) == expected
            start = stop
        if terminal == "complete":
            assert start == len(data)
        else:
            assert terminal in {"header", "payload"}
            assert endpoint(data, start, len(data), framed=True, exact=False) == terminal


def test_symbolic_sizes():
    # Each target is applied separately to a valid payload length.
    for ceiling, prior in ((M, 0), (H, 0), (17, 0), (M, 8), (H, 8), (17, 8)):
        for delta in (-1, 0, 1):
            length = ceiling - prior - 8 + delta
            assert decimal(str(length)) == length
            size = 8 + positional(word(length), 256)
            assert size + prior == ceiling + delta
            assert (size + prior <= ceiling) == (delta <= 0)
            if prior:
                assert size <= ceiling
    for limit in (7, 8, 9):
        assert (len(b"Zm9vYg==") <= limit) == (limit >= 8)
    for ceiling in (8, H, M):
        last = 3 * (ceiling // 4)
        for n in (last - 1, last, last + 1):
            expanded = 4 * ((n + 2) // 3)
            assert (expanded <= ceiling) == (n <= last)


@given(st.integers(0, M), st.binary(max_size=128), st.binary(max_size=16))
def test_generated_wire(n: int, payload: bytes, prefix: bytes):
    assert decimal(str(n)) == n
    assert word(n) == n.to_bytes(8, "big")
    assert positional(word(n), 256) == n
    data = prefix + word(len(payload)) + payload
    start = len(prefix)
    assert endpoint(data, start, len(data), framed=False, exact=False) == start + 8
    assert endpoint(data, start, len(data), framed=True, exact=True) == len(data)
