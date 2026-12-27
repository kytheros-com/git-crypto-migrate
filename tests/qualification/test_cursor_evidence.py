"""Check the cursor oracle against interval cardinalities and literal octets."""

from collections import Counter
from math import comb

from . import cursors as v


def test_inventory():
    seen: Counter[v.State] = Counter()
    exercised: Counter[v.Request] = Counter()
    successes = 0
    for state in v.states():
        seen[state] += 1
        size, lo, pos, hi = state
        for n in v.requests(size):
            exercised[(*state, n)] += 1
            answer = v.outcome(state, n)
            if n > hi - pos:
                assert answer is None
                continue
            assert answer is not None
            advanced, payload, child = answer
            assert v.valid(advanced) and v.valid(child)
            assert advanced == (size, lo, child[3], hi)
            assert child[:3] == (size, pos, pos)
            assert payload == v.backing(size)[pos : child[3]]
            assert len(payload) == n
            successes += 1
    v.reconcile(seen, exercised)
    # Success is equivalent to choosing lo <= pos <= end <= hi.
    assert successes == sum(comb(s + 4, 4) for s in range(9)) == 1287


def test_literals():
    state = (5, 1, 2, 4)
    assert v.backing(5) == bytes([17, 40, 63, 86, 109])
    assert v.outcome(state, 2) == ((5, 1, 4, 4), b"?V", (5, 2, 2, 4))
    assert v.outcome(state, 3) is None
    assert v.outcome(state, 0) == (state, b"", (5, 2, 2, 2))
    for good, bad in v.INVALID:
        assert v.valid(good)
        assert not v.valid(bad)
