"""Amounts as they actually arrive in a bank export, turned into Decimals.

Banks write the same number in many ways: "1,250.50", "1.250,50", "(45.00)" for
a debit, "45.00-", "45.00 EGP", "٤٥٠". This module accepts those and refuses
everything else with the original text in the message, so a bad row can be
reported by the person who can fix it.
"""

import re
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

ZERO = Decimal("0.00")
CENT = Decimal("0.01")
_CURRENCY = re.compile(r"(EGP|USD|EUR|ج\.م|جنيه|LE|\$|€)\s*$", re.IGNORECASE)
_ARABIC_DIGITS = {ord("٠") + i: ord("0") + i for i in range(10)}
_ARABIC_DIGITS.update({ord("۰") + i: ord("0") + i for i in range(10)})
# Arabic decimal separator and thousands separator.
_ARABIC_DIGITS[ord("٫")] = ord(".")
_ARABIC_DIGITS[ord("٬")] = ord(",")


def _normalise(text: str) -> str:
    """Fold Arabic-Indic digits, drop spaces and a trailing currency marker."""
    folded = text.translate(_ARABIC_DIGITS)
    folded = _CURRENCY.sub("", folded.strip()).strip()
    # Some exports pad thousands with spaces: "1 250.50".
    return folded.replace(" ", "").replace("\u00a0", "").replace("\u202f", "")


def _pick_separators(body: str) -> str:
    """Decide what the thousands and decimal separators are in this number."""
    last_comma = body.rfind(",")
    last_dot = body.rfind(".")
    if last_comma == -1 and last_dot == -1:
        return body
    if last_comma != -1 and last_dot != -1:
        # Whichever comes last is the decimal separator: 1.250,50 vs 1,250.50
        decimal_sep = "," if last_comma > last_dot else "."
        thousands_sep = "." if decimal_sep == "," else ","
        return body.replace(thousands_sep, "").replace(decimal_sep, ".")
    sep = "," if last_comma != -1 else "."
    head, _, tail = body.rpartition(sep)
    # One separator is thousands when it splits a 1-3 digit group from exactly
    # three digits ("1,250", "1.250"). A leading zero keeps it a decimal point,
    # so "0.005" stays five thousandths instead of becoming five.
    if (len(tail) == 3 and head and head.isdigit() and head != "0" and len(head) <= 3
            and sep not in head):
        return body.replace(sep, "")
    return body.replace(sep, ".") if sep == "," else body


def parse_amount(text: object) -> Decimal:
    """Parse one amount, or raise ValueError quoting what was there."""
    if text is None:
        raise ValueError("amount is empty")
    raw = str(text)
    body = _normalise(raw)
    if not body:
        raise ValueError("amount is empty")
    negative = False
    if body.startswith("(") and body.endswith(")"):
        negative = True
        body = body[1:-1].strip()
    if body.endswith("-"):
        negative = True
        body = body[:-1].strip()
    if body.startswith("-"):
        negative = True
        body = body[1:].strip()
    if body.startswith("+"):
        body = body[1:].strip()
    if not body:
        raise ValueError(f"amount {raw!r} has no digits")
    body = _pick_separators(body)
    if not re.fullmatch(r"[0-9]+(\.[0-9]+)?", body):
        raise ValueError(f"amount {raw!r} is not a number")
    try:
        value = Decimal(body)
    except InvalidOperation:
        raise ValueError(f"amount {raw!r} is not a number") from None
    value = value.quantize(CENT, rounding=ROUND_HALF_UP)
    return -value if negative else value


def format_amount(value: Decimal) -> str:
    """A plain two-decimal string with a leading minus for negatives."""
    return f"{value.quantize(CENT, rounding=ROUND_HALF_UP):.2f}"
