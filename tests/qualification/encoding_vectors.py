"""AF-003 examples and synthetic perturbations. See README for provenance."""

from .math_vectors import M

DECIMALS = (("0", 0), ("1", 1), ("10000000000000000000", 10**19), ("18446744073709551615", M))
# Category, passing spelling, isolated perturbation.
DECIMAL_ERRORS = (
    ("empty", "0", ""),
    ("zero", "0", "00"),
    ("leading", "1", "01"),
    ("plus", "1", "+1"),
    ("minus", "1", "-1"),
    ("left", "1", " 1"),
    ("middle", "12", "1\t2"),
    ("right", "1", "1\n"),
    ("unicode", "1", "١"),
    ("nul", "12", "1\x002"),
    ("suffix", "1", "1x"),
    ("fraction", "1", "1.0"),
    ("exponent", "1", "1e0"),
    ("overflow", "18446744073709551615", "18446744073709551616"),
    ("width", "10000000000000000000", "100000000000000000000"),
    ("excess", "1", "1" * 5000),
)

ZERO = bytes(8)
ONE = bytes(7) + b"\x01"
WORDS = (
    (0, ZERO),
    (1, ONE),
    (M, b"\xff" * 8),
    (0x0123456789ABCDEF, b"\x01\x23\x45\x67\x89\xab\xcd\xef"),
    (0xFF00000000000001, b"\xff\0\0\0\0\0\0\1"),
)
# Payload, wire, consumed bytes, next position from offset 3.
FRAMES = (
    (b"", ZERO, 8, 11),
    (b"A", ONE + b"A", 9, 12),
    (b"\xff\0B", bytes(7) + b"\3\xff\0B", 11, 14),
    (ZERO, bytes(7) + b"\x08" + ZERO, 16, 19),
    (ONE + b"A", bytes(7) + b"\x09" + ONE + b"A", 17, 20),
)
# Wire from offset zero, successive successful endpoints, terminal outcome.
STREAMS = (
    (ZERO + ONE + b"A", (8, 17), "complete"),
    (ZERO + ONE, (8,), "payload"),
    (ZERO + b"A", (8,), "header"),
    (ONE + b"A", (9,), "complete"),
    (ONE + b"AB", (9,), "header"),
    (ONE, (), "payload"),
    (b"\xff" * 8, (), "payload"),
)

TAGS = (
    ("source", "sha1:", 20),
    ("destination", "sha1:", 20),
    ("source", "sha256:", 32),
    ("destination", "sha256:", 32),
    ("digest", "sha256:", 32),
    ("digest", "sha512:", 64),
)
PATTERNS = ((b"\0", "00"), (b"\xff", "ff"), (b"\x01\xab\xcd\xef", "01abcdef"))


def hex_errors(prefix: str, body: str):
    yield "missing", body
    yield "separator", prefix[:-1] + "-" + body
    yield "unknown", "sha999:" + body
    yield "prefix-case", prefix.upper() + body
    yield "upper", prefix + body.upper()
    yield "mixed", prefix + body[0].upper() + body[1:]
    yield "digit", prefix + "g" + body[1:]
    yield "nul", prefix + "\0" + body[1:]
    yield "space", prefix + " " + body[1:]
    yield "short", prefix + body[:-1]
    yield "long", prefix + body + "0"
    yield "tail", prefix + body + "\n"
    yield "width", prefix + ("f" * (64 if len(body) != 64 else 40))


BASE64 = (
    (b"", ""),
    (b"f", "Zg=="),
    (b"fo", "Zm8="),
    (b"foo", "Zm9v"),
    (b"foob", "Zm9vYg=="),
    (b"fooba", "Zm9vYmE="),
    (b"foobar", "Zm9vYmFy"),
    (b"\xff", "/w=="),
    (b"\xff\0", "/wA="),
    (b"\xfb\xff\xff", "+///"),
    (b"\xf8\0\0", "+AAA"),
)
BASE64_ERRORS = (
    ("url-slash", "/wA=", "_wA="),
    ("url-plus", "+AAA", "-AAA"),
    ("missing", "/wA=", "/wA"),
    ("absent", "/w==", "/w"),
    ("extra", "/wA=", "/wA=="),
    ("misplaced", "/wA=", "/w=A"),
    ("left", "/wA=", " /wA="),
    ("middle", "/wA=", "/w A="),
    ("right", "/wA=", "/wA=\n"),
    ("unicode", "/wA=", "/wÄ="),
    ("invalid", "/wA=", "/w!="),
    ("pad4", "/w==", "/x=="),
    ("pad2", "/wA=", "/wB="),
)

UTF8 = (
    ("", b""),
    ("A\0B", b"A\0B"),
    ("\x7f", b"\x7f"),
    ("\x80", b"\xc2\x80"),
    ("\u07ff", b"\xdf\xbf"),
    ("\u0800", b"\xe0\xa0\x80"),
    ("\ud7ff", b"\xed\x9f\xbf"),
    ("\ue000", b"\xee\x80\x80"),
    ("\uffff", b"\xef\xbf\xbf"),
    ("\U00010000", b"\xf0\x90\x80\x80"),
    ("\U0010ffff", b"\xf4\x8f\xbf\xbf"),
    ("\ufeff", b"\xef\xbb\xbf"),
    ("é", b"\xc3\xa9"),
    ("e\u0301", b"e\xcc\x81"),
)
UTF8_ERRORS = (
    ("over2", b"\0", b"\xc0\x80"),
    ("over3", b"\0", b"\xe0\x80\x80"),
    ("over4", b"\0", b"\xf0\x80\x80\x80"),
    ("continuation", b"\xc2\x80", b"\x80"),
    ("lead", b"A", b"\xff"),
    ("broken", b"\xc2\x80", b"\xc2A"),
    ("high", b"\xed\x9f\xbf", b"\xed\xa0\x80"),
    ("low", b"\xee\x80\x80", b"\xed\xbf\xbf"),
    ("above", b"\xf4\x8f\xbf\xbf", b"\xf4\x90\x80\x80"),
)
TIMES = ("0001-01-01T00:00:00Z", "2000-02-29T23:59:59Z", "9999-12-31T23:59:59Z")
MIDNIGHT = "2000-01-01T00:00:00Z"
TIME_ERRORS = (
    ("year", TIMES[0], "0000-01-01T00:00:00Z"),
    ("wide", TIMES[2], "10000-12-31T23:59:59Z"),
    ("century", TIMES[1], "1900-02-29T23:59:59Z"),
    ("month0", MIDNIGHT, "2000-00-01T00:00:00Z"),
    ("month13", MIDNIGHT, "2000-13-01T00:00:00Z"),
    ("day0", MIDNIGHT, "2000-01-00T00:00:00Z"),
    ("hour", MIDNIGHT, "2000-01-01T24:00:00Z"),
    ("minute", MIDNIGHT, "2000-01-01T00:60:00Z"),
    ("second", "2016-12-31T23:59:59Z", "2016-12-31T23:59:60Z"),
    ("missing", MIDNIGHT, "200001-01T00:00:00Z"),
    ("date", MIDNIGHT, "2000/01-01T00:00:00Z"),
    ("clock", MIDNIGHT, "2000-01-01T00-00:00Z"),
    ("lower-t", MIDNIGHT, "2000-01-01t00:00:00Z"),
    ("lower-z", MIDNIGHT, "2000-01-01T00:00:00z"),
    ("fraction", MIDNIGHT, MIDNIGHT[:-1] + ".0Z"),
    ("offset", MIDNIGHT, MIDNIGHT[:-1] + "+00:00"),
    ("unknown", MIDNIGHT, MIDNIGHT[:-1] + "-00:00"),
    ("unicode", MIDNIGHT, "٢" + MIDNIGHT[1:]),
    ("left", MIDNIGHT, " " + MIDNIGHT),
    ("right", MIDNIGHT, MIDNIGHT + "\n"),
)
