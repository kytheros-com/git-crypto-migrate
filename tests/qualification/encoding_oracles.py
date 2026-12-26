"""Test relations over supplied examples. No project codecs or artifact parsing."""

import re
from collections.abc import Iterable

from .math_vectors import M

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"


def positional(digits: Iterable[int], radix: int) -> int:
    return sum(digit * radix**i for i, digit in enumerate(reversed(tuple(digits))))


def decimal(text: str) -> int | str:
    if len(text) > 20:
        return "width"
    if not re.fullmatch("0|[1-9][0-9]*", text):
        return "lexical"
    n = positional((ord(c) - 48 for c in text), 10)
    return n if n <= M else "overflow"


def word(n: int) -> bytes:
    return bytes(n // 256**i % 256 for i in reversed(range(8)))


def endpoint(data: bytes, start: int, extent: int, *, framed: bool, exact: bool) -> int | str:
    """Classify a supplied interval. Never slice by a declared payload size."""
    if not 0 <= start <= extent <= len(data):
        return "bounds"
    end = start + 8
    if end > extent:
        return "header"
    if framed:
        end += positional(data[start:end], 256)
        if end > extent:
            return "payload"
    return "trailing" if exact and end != extent else end


def sextets(raw: bytes) -> str:
    bits = "".join(f"{octet:08b}" for octet in raw)
    groups = (bits[i : i + 6].ljust(6, "0") for i in range(0, len(bits), 6))
    return "".join(ALPHABET[int(group, 2)] for group in groups) + "=" * (-len(raw) % 3)


def pad_variants(raw: bytes):
    """Single terminal group of one or two bytes, with every nonzero unused suffix."""
    canonical = sextets(raw)
    last = len(raw)
    unused = 6 * (last + 1) - last * 8
    first = ALPHABET.index(canonical[last])
    for delta in range(1, 2**unused):
        yield canonical[:last] + ALPHABET[first + delta] + canonical[last + 1 :]


def canonical64(text: str) -> bool:
    if not re.fullmatch(r"(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?", text):
        return False
    digits = text.rstrip("=")
    return not digits or ALPHABET.index(digits[-1]) % (4 ** (len(text) - len(digits))) == 0


def scalar_bytes(n: int) -> bytes:
    """Lay the scalar's bits into the UTF-8 prefix template."""
    assert 0 <= n <= 0x10FFFF and not 0xD800 <= n <= 0xDFFF
    if n < 128:
        return bytes([n])
    count = 1 if n < 2048 else 2 if n < 65536 else 3
    head = (0, 0xC0, 0xE0, 0xF0)[count] + (n >> (6 * count))
    return bytes([head] + [128 + ((n >> (6 * i)) & 63) for i in reversed(range(count))])


def month_end(year: int, month: int) -> int:
    leap = year % 400 == 0 or (year % 4 == 0 and year % 100 != 0)
    return (31, 28 + leap, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)[month - 1]


def timestamp_errors(text: str) -> set[str]:
    match = re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)Z", text, re.ASCII)
    if not match:
        return {"syntax"}
    year, month, day, hour, minute, second = map(int, match.groups())
    checks = {
        "year": year >= 1,
        "month": 1 <= month <= 12,
        "day": 1 <= day <= (month_end(year, month) if 1 <= month <= 12 else 31),
        "hour": hour < 24,
        "minute": minute < 60,
        "second": second < 60,
    }
    return {key for key, valid in checks.items() if not valid}
