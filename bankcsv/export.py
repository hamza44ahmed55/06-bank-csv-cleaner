"""Writing the cleaned rows back out as CSV, safely.

Two rules matter here. Text that came from the statement is never allowed to
become a spreadsheet formula when the file is opened: a cell starting with
=, +, - or @ (after any leading spaces, tabs or a byte-order mark) is prefixed
with an apostrophe. Amounts are written as plain
numbers, so a genuine -45.00 stays a number and can still be summed.
"""

import csv
from decimal import Decimal
from typing import IO, Iterable

from bankcsv.clean import Transaction
from bankcsv.money import format_amount

FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
HEADER = ("date", "description", "amount", "balance")


def formula_risk(text: str) -> bool:
    """True when a spreadsheet would read this cell as a formula.

    Leading spaces and tabs count: Excel drops them before deciding, so
    "  =cmd" runs just as surely as "=cmd" does.
    """
    if not text:
        return False
    return text.lstrip(" \r\n\ufeff").startswith(FORMULA_PREFIXES)


def safe_text(text: str) -> str:
    """Neutralise a text cell so a spreadsheet shows it instead of running it."""
    cleaned = (text or "").replace("\r", " ").replace("\n", " ")
    if formula_risk(cleaned):
        # An apostrophe in front is what Excel and Sheets both treat as "text".
        return "'" + cleaned
    return cleaned


def _amount_cell(value: Decimal) -> str:
    """A bare number, negative sign and all, so it stays numeric."""
    return format_amount(value)


def write_rows(rows: Iterable[Transaction], stream: IO[str]) -> int:
    """Write the kept rows to an open text stream; return how many were written."""
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(HEADER)
    count = 0
    for row in rows:
        writer.writerow([
            row.date.isoformat(),
            safe_text(row.description),
            _amount_cell(row.amount),
            "" if row.balance is None else _amount_cell(row.balance),
        ])
        count += 1
    return count


def write_csv(rows: Iterable[Transaction], path: str) -> int:
    """Write the cleaned statement to a file on this machine."""
    with open(path, "w", encoding="utf-8", newline="") as handle:
        return write_rows(rows, handle)


def problems_csv(path: str, problems: Iterable[object]) -> int:
    """Write the problems beside the cleaned file, so nothing is lost.

    Every original cell keeps its own column, so a cell that happens to contain
    a separator stays readable, and every cell goes through the same guard as
    the clean file: an unreadable row is still text from the statement, and a
    spreadsheet must not run it.
    """
    items = list(problems)
    width = max((len(problem.cells) for problem in items), default=0)
    header = ["line", "reason"] + [f"cell {index}" for index in range(1, width + 1)]
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        for problem in items:
            cells = [safe_text(cell) for cell in problem.cells]
            cells += [""] * (width - len(cells))
            writer.writerow([problem.line_no, safe_text(problem.reason), *cells])
    return len(items)
