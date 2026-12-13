"""Statement dates in the formats banks actually export.

The important rule here is that an ambiguous date is refused, not guessed:
"03/04/2026" is either 3 April or 4 March, and quietly picking one turns a
reporting problem into wrong numbers. The caller says which convention the bank
uses, or the row is reported as a problem.
"""

import datetime
import re

_MONTHS = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9, "oct": 10,
    "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}
_ISO = re.compile(r"^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})$")
_SHORT = re.compile(r"^(\d{1,2})[-/.](\d{1,2})[-/.](\d{2,4})$")
_NAMED = re.compile(r"^(\d{1,2})[ -]([A-Za-z]{3,9})[ -](\d{2,4})$")


class AmbiguousDate(ValueError):
    """A date that reads two ways, and both are real dates."""


def _year(text: str) -> int:
    year = int(text)
    if year < 100:
        # Two-digit years in statements are recent; 70-99 is the last century.
        return 2000 + year if year < 70 else 1900 + year
    return year


def _make(year: int, month: int, day: int, raw: str) -> datetime.date:
    try:
        return datetime.date(year, month, day)
    except ValueError:
        raise ValueError(f"date {raw!r} is not a real calendar date") from None


def parse_date(text: object, dayfirst: bool | None = None) -> datetime.date:
    """Parse one date. dayfirst=None refuses a date that reads two ways."""
    if text is None:
        raise ValueError("date is empty")
    raw = str(text).strip()
    if not raw:
        raise ValueError("date is empty")

    match = _ISO.match(raw)
    if match:
        year, month, day = (int(part) for part in match.groups())
        return _make(year, month, day, raw)

    match = _NAMED.match(raw)
    if match:
        day_text, name, year_text = match.groups()
        month = _MONTHS.get(name.lower())
        if month is None:
            raise ValueError(f"date {raw!r} has an unknown month name {name!r}")
        return _make(_year(year_text), month, int(day_text), raw)

    match = _SHORT.match(raw)
    if match:
        first, second, year_text = match.groups()
        year = _year(year_text)
        a, b = int(first), int(second)
        if a > 12 and b > 12:
            raise ValueError(f"date {raw!r} has two numbers above 12")
        if a > 12:
            return _make(year, b, a, raw)  # day first, it must be
        if b > 12:
            return _make(year, a, b, raw)  # month first, it must be
        if dayfirst is None:
            raise AmbiguousDate(
                f"date {raw!r} reads two ways: {a:02d}/{b:02d} as day/month or month/day; "
                "say which the bank uses"
            )
        return _make(year, b, a, raw) if dayfirst else _make(year, a, b, raw)

    raise ValueError(f"date {raw!r} is not a date this tool recognises")
