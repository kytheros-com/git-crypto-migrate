"""Unbounded Phase 1C.7 expectations and independent bounded-domain inventories."""

from collections import Counter
from itertools import product

from .cursors import State, valid
from .encoding_oracles import endpoint, positional, word
from .math_vectors import H, M
from .reader import states

type Case = tuple[State, int | None, str]
type Answer = tuple[State, State] | str


def answer(data: bytes, state: State, *, exact: bool = False) -> Answer:
    size, lo, pos, hi = state
    assert valid(state) and size == len(data)
    q = pos + 8
    if q > hi:
        return "TRUNCATED_HEADER"
    n = positional((data[i] for i in range(pos, q)), 256)
    end = q + n
    if 8 + n > M:
        return "FRAME_LENGTH_OVERFLOW"
    if end > M:
        return "FRAME_ENDPOINT_OVERFLOW"
    if end > hi:
        return "TRUNCATED_PAYLOAD"
    if exact and end != hi:
        return "TRAILING_DATA"
    return (size, q, q, end), (size, lo, end, hi)


def historical(data: bytes, state: State, result: Answer, *, exact: bool = False):
    _, _, pos, hi = state
    coarse = endpoint(data, pos, hi, framed=True, exact=exact)
    if isinstance(result, str):
        assert coarse == {"TRUNCATED_HEADER": "header", "TRAILING_DATA": "trailing"}.get(
            result, "payload"
        )
    else:
        assert coarse == result[1][2]


def declarations(pos: int) -> list[int]:
    edge = M - (pos + 8)
    return sorted({*range(18), H, H + 1, M - 9, M - 8, M - 7, M - 1, M, edge - 1, edge, edge + 1})


def cases():
    for state in states():
        size, _, pos, hi = state
        base = bytes(7 + 13 * i for i in range(size))
        if hi - pos < 8:
            yield state, None, base
        else:
            for n in declarations(pos):
                yield state, n, base[:pos] + word(n) + base[pos + 8 :]


def inventory(*, exact: bool) -> Counter[Case]:
    # Separate Cartesian enumeration and subtraction predicates. Enumerate
    # distances from M, independently of the header fixture generator.
    expected: Counter[Case] = Counter()
    for size, lo, pos, hi in product(range(17), repeat=4):
        state = (size, lo, pos, hi)
        if not valid(state) or (exact and (lo, pos, hi) != (0, 0, size)):
            continue
        if pos + 8 > hi:
            expected[state, None, "TRUNCATED_HEADER"] += 1
            continue
        distances = {0, 1, 7, 8, 9, pos + 7, pos + 8, pos + 9}
        numbers = [*range(18), 2**63 - 1, 2**63, *(2**64 - 1 - d for d in distances)]
        for n in numbers:
            if n > M - 8:
                label = "FRAME_LENGTH_OVERFLOW"
            elif n > M - 8 - pos:
                label = "FRAME_ENDPOINT_OVERFLOW"
            elif n > hi - pos - 8:
                label = "TRUNCATED_PAYLOAD"
            elif exact and n < hi - 8:
                label = "TRAILING_DATA"
            else:
                label = "success"
            expected[state, n, label] += 1
    return expected


def reconcile(observed: Counter[Case], *, exact: bool):
    expected = inventory(exact=exact)
    assert observed == expected
    assert len(observed) == observed.total()
    assert len({state for state, _, _ in observed}) == (17 if exact else 4845)
    counts = Counter(label for _, _, label in observed.elements())
    if exact:
        assert counts == {
            "success": 9,
            "TRAILING_DATA": 36,
            "TRUNCATED_HEADER": 8,
            "FRAME_LENGTH_OVERFLOW": 27,
            "TRUNCATED_PAYLOAD": 153,
        }
    else:
        assert counts == {
            "success": 1287,
            "TRUNCATED_HEADER": 4350,
            "FRAME_LENGTH_OVERFLOW": 1485,
            "FRAME_ENDPOINT_OVERFLOW": 1122,
            "TRUNCATED_PAYLOAD": 9603,
        }
        successes = Counter(
            (n == 0, p + 8 + n == hi)
            for (_, _, p, hi), n, label in observed
            if label == "success" and n is not None
        )
        assert successes == {
            (True, True): 165,
            (True, False): 330,
            (False, True): 330,
            (False, False): 462,
        }
        restricted = sum(
            p + 8 + n <= s
            for (s, _, p, _), n, label in observed
            if label == "TRUNCATED_PAYLOAD" and n is not None
        )
        assert restricted == 792 and counts["TRUNCATED_PAYLOAD"] - restricted == 8811
