"""Command line for the statement cleaner.

Exit codes carry the answer, because a script needs to tell the difference:
  0  every row was read
  1  the file was cleaned but some rows were kept out and reported
  2  nothing could be done (missing file, no header, unreadable text)
"""

import argparse
import json
import os
import sys
from decimal import Decimal

from bankcsv.clean import CleanResult, clean_file
from bankcsv.export import problems_csv, write_csv
from bankcsv.formatting import label, money, table

COMMANDS = ("clean", "report")
EXIT_CLEAN = 0
EXIT_PROBLEMS = 1
EXIT_FAILED = 2


class CliError(Exception):
    """A problem the user can fix, printed without a traceback."""


class Parser(argparse.ArgumentParser):
    """argparse that raises CliError instead of dumping usage."""

    def error(self, message: str) -> None:  # type: ignore[override]
        raise CliError(message)


def build_parser() -> Parser:
    """The command line surface."""
    parser = Parser(prog="statement_cleaner.py")
    sub = parser.add_subparsers(dest="command", parser_class=Parser)

    def common(sp: Parser) -> None:
        sp.add_argument("--in", dest="source", required=True, help="the statement CSV")
        sp.add_argument("--dayfirst", dest="dayfirst", action="store_true", default=None)
        sp.add_argument("--monthfirst", dest="dayfirst", action="store_false")
        sp.add_argument("--encoding", default=None)
        sp.add_argument("--json", action="store_true")
        sp.add_argument("--lang", default="en", choices=["ar", "en"])

    clean = sub.add_parser("clean")
    common(clean)
    clean.add_argument("--out", default=None, help="where to write the cleaned CSV")
    clean.add_argument("--problems", default=None, help="where to write the problem rows")

    common(sub.add_parser("report"))
    return parser


def summary(result: CleanResult, lang: str) -> str:
    """The few lines a person needs: what was read, what was kept, what was not."""
    lines = [
        f"{label(lang, 'encoding')}: {result.encoding or 'utf-8'}   "
        f"{label(lang, 'delimiter')}: {result.delimiter!r}",
        f"{label(lang, 'rows')}: {result.total_rows}   "
        f"{label(lang, 'kept')}: {len(result.kept)}   "
        f"{label(lang, 'problems')}: {len(result.problems)}   "
        f"{label(lang, 'blank')}: {result.blank_lines}",
    ]
    if result.preamble:
        lines.append(f"{label(lang, 'preamble')}: {len(result.preamble)}")
    if result.warnings:
        rows = [[str(count), reason] for reason, count in result.warning_reasons().items()]
        lines.append(table([label(lang, "count"), label(lang, "warning")], rows))
    if result.problems:
        rows = [[str(count), reason] for reason, count in result.reasons().items()]
        lines.append(table([label(lang, "count"), label(lang, "reason")], rows))
    return "\n".join(lines)


def problems_list(result: CleanResult, lang: str) -> str:
    """Every problem row, with its line number and the cells as they came."""
    rows = [[str(problem.line_no), problem.reason, " | ".join(problem.cells)]
            for problem in result.problems]
    return table([label(lang, "line"), label(lang, "reason"), label(lang, "cells")], rows)


def default_outputs(source: str) -> tuple[str, str]:
    """Where the cleaned rows and the problem rows go when no path is given."""
    stem, _ = os.path.splitext(source)
    return stem + ".clean.csv", stem + ".problems.csv"


def check_outputs(source: str, out: str, problems_path: str) -> None:
    """Refuse to write over the statement, or to write one output over the other."""
    if os.path.realpath(out) == os.path.realpath(source):
        raise CliError("--out is the statement itself; the statement would be overwritten")
    if os.path.realpath(problems_path) == os.path.realpath(source):
        raise CliError("--problems is the statement itself; the statement would be overwritten")
    if os.path.realpath(out) == os.path.realpath(problems_path):
        raise CliError("--out and --problems are the same file; the problem report would replace the cleaned rows")


def cmd_clean(args: argparse.Namespace) -> int:
    default_out, default_problems = default_outputs(args.source)
    out = args.out or default_out
    problems_path = args.problems or default_problems
    check_outputs(args.source, out, problems_path)
    result = clean_file(args.source, dayfirst=args.dayfirst, encoding=args.encoding)
    write_csv(result.kept, out)
    problems_csv(problems_path, result.problems)

    if args.json:
        payload = {
            "encoding": result.encoding,
            "delimiter": result.delimiter,
            "kept": len(result.kept),
            "problems": len(result.problems),
            "warnings": len(result.warnings),
            "blank_lines": result.blank_lines,
            "reasons": result.reasons(),
            "warning_reasons": result.warning_reasons(),
            "out": out,
            "problems_out": problems_path,
            "rows": [
                {"date": row.date.isoformat(), "description": row.description,
                 "amount": f"{row.amount:.2f}",
                 "balance": None if row.balance is None else f"{row.balance:.2f}"}
                for row in result.kept
            ],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=1))
    else:
        print(summary(result, args.lang))
        if result.problems:
            print()
            print(problems_list(result, args.lang))
        print()
        print(f"{label(args.lang, 'wrote')}: {out}")
        print(f"{label(args.lang, 'wrote')}: {problems_path}")
    return EXIT_PROBLEMS if result.problems else EXIT_CLEAN


def cmd_report(args: argparse.Namespace) -> int:
    result = clean_file(args.source, dayfirst=args.dayfirst, encoding=args.encoding)
    total = sum((row.amount for row in result.kept), Decimal("0.00"))
    if args.json:
        print(json.dumps({"encoding": result.encoding, "kept": len(result.kept),
                          "problems": len(result.problems), "reasons": result.reasons(),
                          "warnings": len(result.warnings), "net": f"{total:.2f}"},
                         ensure_ascii=False, indent=1))
    else:
        print(summary(result, args.lang))
        if result.problems:
            print()
            print(problems_list(result, args.lang))
        if result.kept:
            print(f"{label(args.lang, 'net')}: {money(total, args.lang)}")
    return EXIT_PROBLEMS if result.problems else EXIT_CLEAN


HANDLERS = {"clean": cmd_clean, "report": cmd_report}


def main(argv: list[str] | None = None) -> int:
    """Run one command and return the exit code."""
    argv = sys.argv[1:] if argv is None else argv
    try:
        if argv and argv[0] in ("-h", "--help", "help"):
            print("usage: statement_cleaner.py <command> --in statement.csv [--out clean.csv]")
            print("commands: " + ", ".join(COMMANDS))
            print("exit: 0 every row read, 1 cleaned with reported problems, 2 failed")
            return 0
        if not argv:
            raise CliError("no command given (use one of: " + ", ".join(COMMANDS) + ")")
        if argv[0] not in COMMANDS:
            raise CliError(f"unknown command: {argv[0]} (use one of: " + ", ".join(COMMANDS) + ")")
        args = build_parser().parse_args(argv)
        return HANDLERS[args.command](args)
    except CliError as error:
        message = str(error)
    except ValueError as error:
        message = str(error)
    except OSError as error:
        message = f"cannot read or write a file: {error.filename or error}"
    except Exception as error:  # never show a traceback to the person holding the statement
        message = f"unexpected error: {error}"
    print(f"error: {' '.join(message.split())}", file=sys.stderr)
    return EXIT_FAILED
