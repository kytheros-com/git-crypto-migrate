"""AF-003 spelling, byte and calendar controls."""

import base64
import re
from datetime import date, datetime
from itertools import product

import pytest
from hypothesis import given
from hypothesis import strategies as st

from . import encoding_vectors as v
from .encoding_oracles import (
    canonical64,
    month_end,
    pad_variants,
    scalar_bytes,
    sextets,
    timestamp_errors,
)


def test_tags():
    widths = {"sha1:": 20, "sha256:": 32, "sha512:": 64}
    allowed = {
        "source": ("sha1:", "sha256:"),
        "destination": ("sha1:", "sha256:"),
        "digest": ("sha256:", "sha512:"),
    }
    expected = {(role, tag, widths[tag]) for role, tags in allowed.items() for tag in tags}
    assert len(v.TAGS) == len(expected) and set(v.TAGS) == expected
    assert len(v.PATTERNS) == 3
    assert {raw for raw, _ in v.PATTERNS} == {b"\0", b"\xff", b"\x01\xab\xcd\xef"}
    for role, tag, width in v.TAGS:
        grammar = re.compile(tag + r"[0-9a-f]{%d}" % (2 * width))
        for raw, digits in v.PATTERNS:
            data = raw * (width // len(raw))
            text = tag + digits * (width // len(raw))
            assert grammar.fullmatch(text)
            assert tag + "".join(f"{n:02x}" for n in data) == text
        body = "f" * (2 * width)
        assert grammar.fullmatch(tag + body)
        errors = list(v.hex_errors(tag, body))
        keys = "missing separator unknown prefix-case upper mixed digit nul space short long tail width"
        assert sorted(k for k, _ in errors) == sorted(keys.split())
        assert len(set(bad for _, bad in errors)) == len(errors)
        for _, bad in errors:
            assert not grammar.fullmatch(bad)
        for other, size in widths.items():
            if other != tag:
                # A complete valid spelling in another context fails this field binding.
                alternate = other + "f" * (2 * size)
                assert any(t == other and w == size for _, t, w in v.TAGS)
                assert ((role, other, size) in v.TAGS) == (other in allowed[role])
                assert not grammar.fullmatch(alternate)
                assert not grammar.fullmatch(other + body)


def test_base64():
    assert len(v.BASE64) == len(dict(v.BASE64)) == 11
    assert {len(raw) % 3 for raw, _ in v.BASE64} == {0, 1, 2}
    for raw, text in v.BASE64:
        assert sextets(raw) == text and canonical64(text)
    keys = "url-slash url-plus missing absent extra misplaced left middle right unicode invalid pad4 pad2"
    assert sorted(k for k, _, _ in v.BASE64_ERRORS) == sorted(keys.split())
    assert len({bad for _, _, bad in v.BASE64_ERRORS}) == len(v.BASE64_ERRORS)
    for key, good, bad in v.BASE64_ERRORS:
        assert good in dict(v.BASE64).values() and canonical64(good)
        assert not canonical64(bad)
        if key in {"pad4", "pad2"}:
            assert base64.b64decode(bad, validate=True) == base64.b64decode(good, validate=True)
        elif key.startswith("url"):
            assert base64.urlsafe_b64decode(bad) == base64.b64decode(good, validate=True)


@pytest.mark.parametrize("width,total,aliases", [(1, 256, 3840), (2, 65536, 196608)])
def test_terminal_groups(width: int, total: int, aliases: int):
    count = rejected = 0
    for octets in product(range(256), repeat=width):
        raw = bytes(octets)
        canonical = sextets(raw)
        assert canonical == base64.b64encode(raw).decode("ascii")
        assert canonical64(canonical)
        count += 1
        variants = list(pad_variants(raw))
        assert len(set(variants)) == len(variants) == (15 if width == 1 else 3)
        for candidate in variants:
            assert len(candidate) == 4 and candidate.endswith("=" * (3 - width))
            assert base64.b64decode(candidate, validate=True) == raw
            assert not canonical64(candidate)
            rejected += 1
    assert (count, rejected) == (total, aliases)


@given(st.binary(max_size=128), st.text(max_size=64))
def test_generated_text(data: bytes, text: str):
    encoded = sextets(data)
    assert canonical64(encoded) and encoded == base64.b64encode(data).decode("ascii")
    assert len(encoded) == 4 * ((len(data) + 2) // 3)
    assert b"".join(scalar_bytes(ord(c)) for c in text) == text.encode("utf-8")


def test_scalars():
    points = (127, 128, 2047, 2048, 0xD7FF, 0xE000, 65535, 65536, 0x10FFFF, 0xFEFF)
    required = {chr(n) for n in points} | {"", "A\0B", "é", "e\u0301"}
    assert len(v.UTF8) == len(required) and set(dict(v.UTF8)) == required
    for text, data in v.UTF8:
        assert b"".join(scalar_bytes(ord(c)) for c in text) == data
        assert data.decode("utf-8") == text
    assert dict(v.UTF8)["é"] != dict(v.UTF8)["e\u0301"]
    # U+FEFF is a scalar. AF-004 through AF-006 exclude a leading artifact BOM.
    bom = dict(v.UTF8)["\ufeff"]
    assert (bom + b"A").decode("utf-8") == "\ufeffA"
    for n in range(128):
        assert scalar_bytes(n) == bytes([n])
    for n in (0xD800, 0xDBFF, 0xDC00, 0xDFFF):
        with pytest.raises(UnicodeEncodeError):
            chr(n).encode("utf-8")
    keys = "over2 over3 over4 continuation lead broken high low above"
    assert sorted(k for k, _, _ in v.UTF8_ERRORS) == sorted(keys.split())
    assert len({bad for _, _, bad in v.UTF8_ERRORS}) == len(v.UTF8_ERRORS)
    for _, good, bad in v.UTF8_ERRORS:
        assert good.decode("utf-8")
        with pytest.raises(UnicodeDecodeError):
            bad.decode("utf-8")
    for n in (128, 2048, 65536):
        wire = scalar_bytes(n)
        assert wire.decode("utf-8") == chr(n)
        for cut in range(1, len(wire)):
            with pytest.raises(UnicodeDecodeError):
                wire[:cut].decode("utf-8")


def test_calendar():
    assert len(v.TIMES) == 3
    assert [datetime.fromisoformat(t).year for t in v.TIMES] == [1, 2000, 9999]
    for text in v.TIMES:
        assert not timestamp_errors(text)
    keys = "year wide century month0 month13 day0 hour minute second missing date clock"
    keys += " lower-t lower-z fraction offset unknown unicode left right"
    assert sorted(k for k, _, _ in v.TIME_ERRORS) == sorted(keys.split())
    assert len({bad for _, _, bad in v.TIME_ERRORS}) == len(v.TIME_ERRORS)
    reasons = {"month0": "month", "month13": "month", "century": "day", "day0": "day"}
    for key, good, bad in v.TIME_ERRORS:
        assert not timestamp_errors(good)
        reason = key if key in ("year", "hour", "minute", "second") else reasons.get(key, "syntax")
        assert timestamp_errors(bad) == {reason}
    # A complete Gregorian cycle includes all century residues.
    for year, month in product(range(1601, 2001), range(1, 13)):
        last = month_end(year, month)
        end = date(year, month, last)
        assert date.fromordinal(end.toordinal() + 1).day == 1
        assert not timestamp_errors(end.isoformat() + "T23:59:59Z")
        assert timestamp_errors(f"{year}-{month:02}-{last + 1:02}T23:59:59Z") == {"day"}


def test_utf8_rejection_classes():
    # Inspect the actual bit patterns independently of Python's decoder.
    for key, good, bad in v.UTF8_ERRORS:
        lead = bad[0]
        if key == "continuation":
            assert len(bad) == 1 and 128 <= lead < 192
        elif key == "lead":
            assert len(bad) == 1 and lead >= 248
        elif key == "broken":
            assert bad[:1] == good[:1] and len(bad) == 2 and not 128 <= bad[1] < 192
        else:
            width = len(bad)
            assert f"{lead:08b}".startswith("1" * width + "0")
            assert all(128 <= b < 192 for b in bad[1:])
            bits = f"{lead:08b}"[width + 1 :] + "".join(f"{b:08b}"[2:] for b in bad[1:])
            n = int(bits, 2)
            if key.startswith("over"):
                assert width == int(key[-1]) and n == ord(good.decode()) == 0
            else:
                assert n == {"high": 0xD800, "low": 0xDFFF, "above": 0x110000}[key]
