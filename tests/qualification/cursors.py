"""Phase 1C.5 integer relations. Coordinates and bytes have no production dependencies."""

from collections import Counter
from itertools import combinations_with_replacement, product
from math import comb

from .math_vectors import M

type State = tuple[int, int, int, int]  # backing size, lower, position, upper
type Request = tuple[int, int, int, int, int]

# Isolate each ordering violation with its nearest passing control.
INVALID = (
    ((3, 0, 1, 2), (3, -1, 1, 2)),
    ((3, 1, 1, 2), (3, 2, 1, 2)),
    ((3, 1, 2, 2), (3, 1, 3, 2)),
    ((3, 1, 2, 3), (3, 1, 2, 4)),
    ((M, 0, 0, 0), (M + 1, 0, 0, 0)),
)


def valid(state: State) -> bool:
    size, lo, pos, hi = state
    return 0 <= lo <= pos <= hi <= size <= M


def states():
    for size in range(9):
        for lo, pos, hi in combinations_with_replacement(range(size + 1), 3):
            yield size, lo, pos, hi


def requests(size: int):
    return (*range(size + 2), 2**63, M - 1, M)


def backing(size: int) -> bytes:
    return bytes(17 + 23 * i for i in range(size))


def outcome(state: State, n: int) -> tuple[State, bytes, State] | None:
    # Unbounded mathematical addition. Gather individual octets without slicing.
    size, lo, pos, hi = state
    end = pos + n
    if end > hi:
        return None
    payload = bytes(17 + 23 * i for i in range(pos, end))
    return (size, lo, end, hi), payload, (size, pos, pos, end)


def reconcile(seen: Counter[State], exercised: Counter[Request]):
    # Independently filter a Cartesian product and enumerate request magnitudes.
    expected = Counter(
        (size, lo, pos, hi)
        for size, lo, pos, hi in product(range(9), repeat=4)
        if valid((size, lo, pos, hi))
    )
    required = Counter(
        (*state, n)
        for state in expected
        for n in (
            *range(state[0] + 2),
            9223372036854775808,
            18446744073709551614,
            18446744073709551615,
        )
    )
    assert len(expected) == sum(comb(s + 3, 3) for s in range(9)) == 495
    assert len(required) == sum((s + 5) * comb(s + 3, 3) for s in range(9)) == 5643
    assert seen == expected
    assert exercised == required
