"""Phase 1C.6 integer coordinates and Phase 1B.2 positional answers."""

from collections import Counter
from itertools import combinations_with_replacement, product
from math import comb

from .cursors import State, valid
from .encoding_oracles import positional


def states():
    for lo, pos, hi, size in combinations_with_replacement(range(17), 4):
        yield size, lo, pos, hi


def answer(data: bytes, state: State) -> tuple[int, State] | None:
    size, lo, pos, hi = state
    assert valid(state) and len(data) == size
    end = pos + 8
    if end > hi:
        return None
    return positional((data[i] for i in range(pos, end)), 256), (size, lo, end, hi)


def reconcile(observed: Counter[tuple[State, str]]):
    # Independent Cartesian inventory, classified by available lengths.
    expected: Counter[tuple[State, str]] = Counter()
    for size, lo, pos, hi in product(range(17), repeat=4):
        state = (size, lo, pos, hi)
        if not valid(state):
            continue
        if hi - pos >= 8:
            category = "end" if hi - pos == 8 else "tail"
        else:
            category = "physical" if size - pos < 8 else "bounded"
        expected[state, category] += 1
    assert observed == expected
    counts = Counter(label for _, label in observed.elements())
    assert counts.total() == comb(20, 4) == 4845
    # Remove eight mandatory bytes, then count ordered coordinates.
    assert counts["end"] == comb(11, 3) == 165
    assert counts["tail"] == comb(11, 4) == 330
    # Each physically complete start permits eight insufficient upper bounds.
    assert counts["bounded"] == 8 * sum((p + 1) * (9 - p) for p in range(9)) == 1320
    assert counts["physical"] == 3030
