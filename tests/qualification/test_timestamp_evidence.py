"""Civil date ordinals and seconds since midnight, independent of production."""

from datetime import date
from itertools import product

# 24 complete 400-year cycles followed by 399 years.
YEARS = 9999
LEAPS = YEARS // 4 - YEARS // 100 + YEARS // 400
DATES = 365 * YEARS + LEAPS
SECONDS = 24 * 60 * 60


def dates():
    for ordinal in range(1, date.max.toordinal() + 1):
        yield date.fromordinal(ordinal).isoformat() + "T12:34:56Z"


def clocks():
    for h, m, s in product(range(24), range(60), range(60)):
        yield f"2000-02-29T{h:02}:{m:02}:{s:02}Z"


def substitutions(base: str):
    for i in range(20):
        for code in range(128):
            yield i, code, base[:i] + chr(code) + base[i + 1 :]


def test_populations():
    assert (YEARS, LEAPS, DATES, SECONDS) == (9999, 2424, 3652059, 86400)
    assert date.min.toordinal() == 1 and date.max.toordinal() == DATES
    assert (
        sum(date(y, 3, 1).toordinal() - date(y, 2, 28).toordinal() - 1 for y in range(1, 10000))
        == LEAPS
    )
