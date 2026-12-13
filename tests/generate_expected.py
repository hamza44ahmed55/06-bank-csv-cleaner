"""Write tests/expected-clean.json from the Python engine.

The browser engine is checked against these numbers, so the page and the
command line cannot disagree about which rows are readable.

    python3 tests/generate_expected.py
"""

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from bankcsv.clean import clean_file  # noqa: E402
from bankcsv.export import safe_text  # noqa: E402

EXAMPLE = ROOT / "data" / "example-statement.csv"


def main() -> None:
    """Write the fixture."""
    result = clean_file(str(EXAMPLE), dayfirst=True)
    payload = {
        "delimiter": result.delimiter,
        "preamble": len(result.preamble),
        "blank": result.blank_lines,
        "kept": [
            {
                "line": row.line_no,
                "date": row.date.isoformat(),
                "description": row.description,
                "amount": f"{row.amount:.2f}",
                "balance": None if row.balance is None else f"{row.balance:.2f}",
                "exported_description": safe_text(row.description),
            }
            for row in result.kept
        ],
        "problems": [
            {"line": problem.line_no, "cells": list(problem.cells)} for problem in result.problems
        ],
        "problem_lines": [problem.line_no for problem in result.problems],
    }
    out = ROOT / "tests" / "expected-clean.json"
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
