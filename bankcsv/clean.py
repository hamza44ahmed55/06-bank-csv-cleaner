"""Reading a statement export: keep the rows that make sense, report the rest.

The point of this module is the difference between handling an error and hiding
one. A row that cannot be read is never dropped quietly: it comes back as a
Problem with its line number, the reason and the cells as they were, so the
person holding the statement can see exactly what the bank gave them.
"""

import csv
import datetime
import io
from dataclasses import dataclass, field
from decimal import Decimal

from bankcsv.dates import AmbiguousDate, parse_date
from bankcsv.money import parse_amount

ENCODINGS = ("utf-8-sig", "utf-8", "cp1256", "cp1252")

DATE_ALIASES = ("date", "transaction date", "value date", "التاريخ", "تاريخ العملية")
DESCRIPTION_ALIASES = ("description", "details", "narrative", "البيان", "التفاصيل")
AMOUNT_ALIASES = ("amount", "value", "المبلغ", "القيمة")
BALANCE_ALIASES = ("balance", "الرصيد")


@dataclass(frozen=True)
class Transaction:
    """One row that could be read in full."""

    line_no: int
    date: datetime.date
    description: str
    amount: Decimal
    balance: Decimal | None = None


@dataclass(frozen=True)
class Problem:
    """One row that could not be read, and why, in the words of the file."""

    line_no: int
    reason: str
    cells: tuple[str, ...]


@dataclass
class CleanResult:
    """Everything the cleaner found: what it kept, what it kept out, and why.

    ``warnings`` are rows that were kept but are not quite right (an unreadable
    balance, say). Keeping the transaction and saying what is missing is better
    than throwing away a real payment over a column the total does not use.
    """

    kept: list[Transaction] = field(default_factory=list)
    problems: list[Problem] = field(default_factory=list)
    warnings: list[Problem] = field(default_factory=list)
    encoding: str = ""
    delimiter: str = ","
    preamble: list[str] = field(default_factory=list)
    blank_lines: int = 0
    columns: dict[str, int] = field(default_factory=dict)

    @property
    def total_rows(self) -> int:
        """Rows that carried data, read or not."""
        return len(self.kept) + len(self.problems)

    def warning_reasons(self) -> dict[str, int]:
        """How many kept rows carry a warning, by reason."""
        counts: dict[str, int] = {}
        for problem in self.warnings:
            counts[problem.reason] = counts.get(problem.reason, 0) + 1
        return dict(sorted(counts.items(), key=lambda item: (-item[1], item[0])))

    def reasons(self) -> dict[str, int]:
        """How many rows failed for each reason, biggest first."""
        counts: dict[str, int] = {}
        for problem in self.problems:
            counts[problem.reason] = counts.get(problem.reason, 0) + 1
        return dict(sorted(counts.items(), key=lambda item: (-item[1], item[0])))


def decode(data: bytes, encoding: str | None = None) -> tuple[str, str]:
    """Decode the file and say which encoding worked, rather than guessing silently."""
    if encoding:
        return data.decode(encoding), encoding
    for candidate in ENCODINGS:
        try:
            return data.decode(candidate), candidate
        except UnicodeDecodeError:
            continue
    raise ValueError(
        "the file is not text this tool can read; tried " + ", ".join(ENCODINGS)
    )


def _sniff_delimiter(sample: str) -> str:
    """Guess the delimiter from the first few lines, defaulting to a comma."""
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except csv.Error:
        return ","


def _key(cell: str) -> str:
    """A header cell reduced to a comparable key."""
    return " ".join(cell.strip().lower().replace("_", " ").split())


def _column_index(header: list[str], aliases: tuple[str, ...]) -> int | None:
    keys = [_key(cell) for cell in header]
    for alias in aliases:
        if alias in keys:
            return keys.index(alias)
    return None


def _find_header(rows: list[list[str]]) -> int:
    """The first row that names at least two of the columns we need."""
    for index, row in enumerate(rows):
        keys = {_key(cell) for cell in row}
        known = sum(1 for group in (DATE_ALIASES, DESCRIPTION_ALIASES, AMOUNT_ALIASES)
                    if keys & set(group))
        if known >= 2:
            return index
    raise ValueError(
        "no header row found: looked for a row naming a date, a description and an amount"
    )


def clean_text(text: str, dayfirst: bool | None = None) -> CleanResult:
    """Clean already-decoded statement text."""
    sample = "\n".join(text.splitlines()[:20])
    delimiter = _sniff_delimiter(sample)
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    rows: list[list[str]] = []
    # The line the record starts on, not the line it ends on: a quoted field may
    # hold a line break, and the person looking at their statement counts from
    # the top of the file.
    line_numbers: list[int] = []
    for row in reader:
        rows.append(row)
        line_numbers.append(reader.line_num - sum(cell.count("\n") for cell in row))
    result = CleanResult(delimiter=delimiter)

    header_at = _find_header(rows)
    header = rows[header_at]
    result.preamble = ["".join(row) for row in rows[:header_at] if any(cell.strip() for cell in row)]

    columns = {
        "date": _column_index(header, DATE_ALIASES),
        "description": _column_index(header, DESCRIPTION_ALIASES),
        "amount": _column_index(header, AMOUNT_ALIASES),
        "balance": _column_index(header, BALANCE_ALIASES),
    }
    missing = [name for name in ("date", "description", "amount") if columns[name] is None]
    if missing:
        raise ValueError(
            "the header has no " + " or ".join(missing) + " column; found: "
            + ", ".join(cell for cell in header if cell.strip())
        )
    result.columns = {name: index for name, index in columns.items() if index is not None}
    width = len(header)

    for index in range(header_at + 1, len(rows)):
        row = rows[index]
        offset = line_numbers[index]
        if not any(cell.strip() for cell in row):
            result.blank_lines += 1
            continue
        if len([cell for cell in row if cell.strip()]) < 3 or len(row) != width:
            result.problems.append(
                Problem(offset, f"expected {width} columns, found {len(row)}", tuple(row))
            )
            continue
        cells = tuple(cell.strip() for cell in row)

        def cell(name: str) -> str:
            index = columns[name]
            return cells[index] if index is not None and index < len(cells) else ""

        try:
            date = parse_date(cell("date"), dayfirst=dayfirst)
        except AmbiguousDate as error:
            result.problems.append(Problem(offset, f"ambiguous date: {error}", cells))
            continue
        except ValueError as error:
            result.problems.append(Problem(offset, str(error), cells))
            continue

        try:
            amount = parse_amount(cell("amount"))
        except ValueError as error:
            result.problems.append(Problem(offset, str(error), cells))
            continue

        description = cell("description")
        if not description:
            result.problems.append(Problem(offset, "description is empty", cells))
            continue

        balance: Decimal | None = None
        if columns["balance"] is not None and cell("balance"):
            try:
                balance = parse_amount(cell("balance"))
            except ValueError as error:
                # The payment itself is readable and belongs in the total; the
                # balance is reported as a warning rather than losing the row.
                result.warnings.append(Problem(offset, f"balance: {error}", cells))

        result.kept.append(Transaction(offset, date, description, amount, balance))

    return result


def clean_file(path: str, dayfirst: bool | None = None, encoding: str | None = None) -> CleanResult:
    """Read a statement file from disk and clean it. Nothing leaves this machine."""
    with open(path, "rb") as handle:
        data = handle.read()
    text, used = decode(data, encoding)
    result = clean_text(text, dayfirst=dayfirst)
    result.encoding = used
    return result
