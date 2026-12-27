"""Check refined classifications against the original Phase 1B.2 evidence."""

from collections import Counter

from .encoding_vectors import FRAMES, STREAMS
from .frames import Case, answer, cases, historical, reconcile


def test_domain():
    reads: Counter[Case] = Counter()
    exact: Counter[Case] = Counter()
    for state, n, data in cases():
        size, lo, pos, hi = state
        result = answer(data, state)
        historical(data, state, result)
        reads[state, n, result if isinstance(result, str) else "success"] += 1
        if (lo, pos, hi) == (0, 0, size):
            result = answer(data, state, exact=True)
            historical(data, state, result, exact=True)
            exact[state, n, result if isinstance(result, str) else "success"] += 1
    reconcile(reads, exact=False)
    reconcile(exact, exact=True)


def test_historical():
    for payload, wire, size, end in FRAMES:
        data = b"abc" + wire
        state = (end, 1, 3, end)
        result = answer(data, state)
        assert result == ((end, 11, 11, end), (end, 1, end, end))
        assert data[11:end] == payload and size == end - 3
        historical(data, state, result)
    for data, stops, terminal in STREAMS:
        pos = 0
        for stop in stops:
            state = (len(data), 0, pos, len(data))
            result = answer(data, state)
            historical(data, state, result)
            assert not isinstance(result, str) and result[1][2] == stop
            pos = stop
        if terminal != "complete":
            state = (len(data), 0, pos, len(data))
            result = answer(data, state)
            assert isinstance(result, str)
            historical(data, state, result)
