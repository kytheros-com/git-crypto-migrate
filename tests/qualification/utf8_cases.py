"""Phase 1B.2 bit templates and independent bounded UTF-8 inventories."""

from collections import Counter
from itertools import product

from .encoding_oracles import scalar_bytes


def spelling(n: int, width: int) -> bytes:
    """Force a prefix width even for a prohibited magnitude or overlong form."""
    head = {2: 192, 3: 224, 4: 240}[width]
    suffix = []
    for _ in range(width - 1):
        n, digit = divmod(n, 64)
        suffix.append(128 + digit)
    return bytes([head + n, *reversed(suffix)])


def points():
    for n in range(0x110000):
        surrogate = 0xD800 <= n <= 0xDFFF
        yield n, spelling(n, 3) if surrogate else scalar_bytes(n), surrogate


def verify_points(seen: bytearray, counts: Counter[int]):
    # Partition independently at every prefix and scalar-domain boundary.
    for start, end, width in (
        (0, 128, 1),
        (128, 2048, 2),
        (2048, 55296, 3),
        (55296, 57344, 0),
        (57344, 65536, 3),
        (65536, 1114112, 4),
    ):
        assert seen.count(width + 1, start, end) == end - start
    assert counts == {1: 128, 2: 1920, 3: 61440, 4: 1048576, 0: 2048}


def short():
    for width in range(3):
        for digits in product(range(256), repeat=width):
            yield bytes(digits)


def short_answer(data: bytes) -> str | tuple[int, ...]:
    if all(b < 128 for b in data):
        return tuple(data)
    if len(data) == 2 and data[0] < 128:
        return short_answer(data[1:])
    first = data[0]
    if first not in range(194, 245):
        return "INVALID_LEAD"
    if len(data) == 1:
        return "TRUNCATED_SEQUENCE"
    second = data[1]
    if second not in range(128, 192):
        return "INVALID_CONTINUATION"
    value = (first % 32) * 64 + second % 64
    if first < 224:
        return (value,)
    # Complete the supplied prefix with zero continuation payloads and
    # classify the resulting mathematical interval before noting truncation.
    if first < 240:
        low = ((first % 16) * 64 + second % 64) * 64
        if low < 2048:
            return "OVERLONG"
        if 55296 <= low < 57344:
            return "ENCODED_SURROGATE"
    else:
        low = ((first % 8) * 64 + second % 64) * 4096
        if low < 65536:
            return "OVERLONG"
        if low > 1114111:
            return "OUT_OF_RANGE"
    return "TRUNCATED_SEQUENCE"


def reconcile_short(seen: Counter[bytes], counts: Counter[str]):
    expected = Counter([b""])
    expected.update(bytes([i]) for i in range(256))
    expected.update(bytes(divmod(i, 256)) for i in range(65536))
    assert seen == expected
    assert counts == {
        "empty": 1,
        "ascii": 128,
        "ascii_pair": 16384,
        "two_byte": 1920,
        "INVALID_LEAD": 77 * (1 + 128 + 256),
        "INVALID_CONTINUATION": 51 * 192,
        "TRUNCATED_SEQUENCE": 51 * 129 + 21 * 64 - 128,
        "OVERLONG": 48,
        "ENCODED_SURROGATE": 32,
        "OUT_OF_RANGE": 48,
    }


def category(result: str | tuple[int, ...]) -> str:
    if isinstance(result, str):
        return result
    if len(result) == 1 and result[0] >= 128:
        return "two_byte"
    return ("empty", "ascii", "ascii_pair")[len(result)]
