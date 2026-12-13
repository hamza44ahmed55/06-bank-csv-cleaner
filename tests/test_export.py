"""Writing the cleaned rows out without handing a spreadsheet a formula."""

import csv
import datetime
import io
import os
import tempfile
import unittest
from decimal import Decimal

from bankcsv.clean import Transaction
from bankcsv.export import formula_risk, problems_csv, safe_text, write_csv, write_rows


def row(description: str, amount: str = "-10.00", day: str = "2026-12-01") -> Transaction:
    """One kept row for the export tests."""
    return Transaction(1, datetime.date.fromisoformat(day), description, Decimal(amount))


class ExportTests(unittest.TestCase):
    def test_a_formula_looking_description_is_neutralised(self):
        for dangerous in ('=SUM(A1:A9)', '+1+1', '-cmd', '@import', '\tTab'):
            self.assertTrue(formula_risk(dangerous), dangerous)
            self.assertTrue(safe_text(dangerous).startswith("'"), dangerous)

    def test_a_formula_hidden_behind_leading_spaces_is_still_neutralised(self):
        for sneaky in ("  =SUM(A1:A9)", " \t=cmd", "\ufeff@import"):
            self.assertTrue(formula_risk(sneaky), repr(sneaky))
            self.assertTrue(safe_text(sneaky).startswith("'"), repr(sneaky))

    def test_a_problem_row_is_written_as_text_in_its_own_columns(self):
        class Problem:
            line_no = 4
            reason = "amount '=1+1' is not a number"
            cells = ("2026-12-05", "=cmd|calc", "=1+1", "x")

        directory = tempfile.mkdtemp()
        path = os.path.join(directory, "problems.csv")
        problems_csv(path, [Problem()])
        with open(path, encoding="utf-8", newline="") as handle:
            rows = list(csv.reader(handle))
        self.assertEqual(rows[0], ["line", "reason", "cell 1", "cell 2", "cell 3", "cell 4"])
        self.assertEqual(rows[1][2], "2026-12-05")
        self.assertEqual(rows[1][3], "'=cmd|calc", "a formula cell is neutralised, and the bar survives")
        self.assertEqual(rows[1][4], "'=1+1")
        self.assertFalse(any(cell.startswith("=") for cell in rows[1]))

    def test_ordinary_text_is_untouched(self):
        self.assertEqual(safe_text("قهوة"), "قهوة")
        self.assertEqual(safe_text("ATM withdrawal"), "ATM withdrawal")

    def test_newlines_in_a_description_do_not_break_the_row(self):
        self.assertEqual(safe_text("سطر\nتاني"), "سطر تاني")

    def test_negative_amounts_stay_numbers(self):
        out = io.StringIO()
        write_rows([row("قهوة", "-45.00")], out)
        reader = list(csv.reader(io.StringIO(out.getvalue())))
        self.assertEqual(reader[0], ["date", "description", "amount", "balance"])
        self.assertEqual(reader[1][2], "-45.00", "a debit is still a number, not text")
        self.assertEqual(Decimal(reader[1][2]), Decimal("-45.00"))

    def test_a_formula_description_survives_as_text(self):
        out = io.StringIO()
        write_rows([row('=HYPERLINK("http://x","y")')], out)
        reader = list(csv.reader(io.StringIO(out.getvalue())))
        self.assertEqual(reader[1][1], '\'=HYPERLINK("http://x","y")')
        self.assertFalse(reader[1][1].startswith("="))

    def test_write_csv_and_read_it_back(self):
        directory = tempfile.mkdtemp()
        path = os.path.join(directory, "clean.csv")
        count = write_csv([row("قهوة"), row("شاي", "12.50")], path)
        self.assertEqual(count, 2)
        with open(path, encoding="utf-8", newline="") as handle:
            rows = list(csv.reader(handle))
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[2][2], "12.50")

    def test_problems_are_written_beside_the_clean_file(self):
        class Problem:
            line_no = 7
            reason = "amount 'abc' is not a number"
            cells = ("2026-12-05", "مخبز", "abc")

        directory = tempfile.mkdtemp()
        path = os.path.join(directory, "problems.csv")
        self.assertEqual(problems_csv(path, [Problem()]), 1)
        with open(path, encoding="utf-8", newline="") as handle:
            rows = list(csv.reader(handle))
        self.assertEqual(rows[1][0], "7")
        self.assertIn("abc", rows[1][1])


if __name__ == "__main__":
    unittest.main()
