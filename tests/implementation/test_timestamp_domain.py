"""Reconcile actual accepted spellings in ordinal and seconds order."""

from calendar import monthrange
from collections import Counter
from datetime import date, time

from git_crypto_migrate.primitives.timestamp import validate_timestamp
from git_crypto_migrate.types.timestamp import Timestamp, TimestampFailure

from ..qualification import test_timestamp_evidence as cases
from ..qualification.encoding_oracles import month_end


def accept(text: str) -> str:
    result = validate_timestamp(text=text)
    assert type(result) is Timestamp and result.text == text
    return result.text


def test_dates():
    years: Counter[int] = Counter()
    leaps = total = 0
    for text in cases.dates():
        value = accept(text)
        day = date.fromisoformat(value[:10])
        total += 1
        # Strict consecutive indices plus final cardinality require multiplicity one.
        assert day.toordinal() == total and value[10:] == "T12:34:56Z"
        years[day.year] += 1
        if day.month == 2 and day.day == 29:
            leaps += 1
    assert total == cases.DATES and leaps == cases.LEAPS
    assert years == {
        y: date(y, 12, 31).toordinal() - date(y, 1, 1).toordinal() + 1 for y in range(1, 10000)
    }


def test_clocks():
    total = 0
    for text in cases.clocks():
        value = accept(text)
        assert value[:11] == "2000-02-29T" and value[-1] == "Z"
        t = time.fromisoformat(value[11:-1])
        assert (t.hour * 60 + t.minute) * 60 + t.second == total
        total += 1
    assert total == cases.SECONDS


def test_invalid_dates():
    counts: Counter[TimestampFailure] = Counter()
    for y in range(1, 10000):
        seen: Counter[tuple[int, int]] = Counter()
        for m in (0, 13, 99):
            accept(f"{y:04}-01-01T12:34:56Z")
            assert validate_timestamp(text=f"{y:04}-{m:02}-01T12:34:56Z") is TimestampFailure.MONTH
            seen[m, 1] += 1
            counts[TimestampFailure.MONTH] += 1
        for m in range(1, 13):
            last = monthrange(y, m)[1]
            for bad in (0, *range(last + 1, 33), 99):
                accept(f"{y:04}-{m:02}-{last:02}T12:34:56Z")
                assert (
                    validate_timestamp(text=f"{y:04}-{m:02}-{bad:02}T12:34:56Z")
                    is TimestampFailure.DAY
                )
                counts[TimestampFailure.DAY] += 1
                seen[m, bad] += 1
        expected = Counter([(0, 1), (13, 1), (99, 1)])
        for month in range(1, 13):
            end = month_end(y, month)
            expected.update((month, d) for d in (0, 29, 30, 31, 32, 99) if not 1 <= d <= end)
        assert seen == expected
    assert counts == {
        TimestampFailure.MONTH: 29997,
        TimestampFailure.DAY: 34 * 12 * 9999 - cases.DATES,
    }
