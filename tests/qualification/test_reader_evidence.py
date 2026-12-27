"""Check positions and word weights before exercising the shared reader."""

from collections import Counter

from .cursors import State
from .encoding_oracles import word
from .encoding_vectors import WORDS
from .reader import answer, reconcile, states


def test_inventory():
    observed: Counter[tuple[State, str]] = Counter()
    for state in states():
        size, lo, pos, hi = state
        data = bytes(range(128, 128 + size))
        result = answer(data, state)
        if result is None:
            label = "physical" if pos + 8 > size else "bounded"
        else:
            n, advanced = result
            assert advanced == (size, lo, pos + 8, hi)
            assert word(n) == data[pos : pos + 8]
            label = "end" if advanced[2] == hi else "tail"
        observed[state, label] += 1
    reconcile(observed)


def test_literals():
    for n, data in WORDS:
        backing = b"ab" + data + b"xy"
        assert answer(backing, (12, 1, 2, 11)) == (n, (12, 1, 10, 11))
        assert answer(backing, (12, 1, 2, 9)) is None
