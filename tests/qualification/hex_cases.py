"""AF-003 full-width cases from Phase 1B.2 and explicit base-16 arithmetic."""

from .encoding_vectors import PATTERNS

DIGITS = "0123456789abcdef"


def spelling(raw: bytes) -> str:
    return "".join(DIGITS[b // 16] + DIGITS[b % 16] for b in raw)


def patterns(width: int):
    for unit, pair in PATTERNS:
        yield unit * (width // len(unit)), pair * (width // len(unit))
    for raw in (
        b"\xaa\x55" * (width // 2),
        b"\x55\xaa" * (width // 2),
        bytes(range(width)),
        bytes(reversed(range(width))),
    ):
        yield raw, spelling(raw)


def octets(width: int):
    for i in range(width):
        for n in range(256):
            yield bytes(i) + bytes([n]) + bytes(width - i - 1)


def nibbles(width: int):
    for i in range(2 * width):
        for n in range(16):
            yield "0" * i + DIGITS[n] + "0" * (2 * width - i - 1)


def unpack(body: str) -> bytes:
    return bytes(
        16 * DIGITS.index(a) + DIGITS.index(b) for a, b in zip(body[::2], body[1::2], strict=True)
    )


def substitutions(text: str):
    for i in range(len(text)):
        for n in range(128):
            yield i, n, text[:i] + chr(n) + text[i + 1 :]
