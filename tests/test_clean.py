"""Reading a statement: what is kept, what is reported, and how it says so."""

import os
import unittest
from decimal import Decimal

from bankcsv.clean import clean_file, clean_text, decode

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLE = os.path.join(ROOT, "data", "example-statement.csv")

HEADER = "date,description,amount,balance\n"


class CleanTests(unittest.TestCase):
    def test_the_example_keeps_the_good_rows_and_reports_the_rest(self):
        result = clean_file(EXAMPLE, dayfirst=True)
        self.assertEqual(len(result.kept), 7)
        self.assertEqual(len(result.problems), 4)
        self.assertEqual(len(result.preamble), 3, "the bank's preamble is not data")
        self.assertEqual(result.encoding, "utf-8-sig")

    def test_every_problem_names_its_line_and_reason(self):
        result = clean_file(EXAMPLE, dayfirst=True)
        by_line = {problem.line_no: problem.reason for problem in result.problems}
        self.assertIn("description is empty", by_line[9])
        self.assertIn("abc", by_line[10])
        self.assertIn("2026-02-30", by_line[11])
        self.assertIn("expected 4 columns", by_line[15])

    def test_a_problem_keeps_the_cells_as_they_were(self):
        result = clean_file(EXAMPLE, dayfirst=True)
        problem = next(p for p in result.problems if p.line_no == 10)
        self.assertEqual(problem.cells[2], "abc")

    def test_amounts_and_dates_are_read_from_the_row(self):
        result = clean_file(EXAMPLE, dayfirst=True)
        first = result.kept[0]
        self.assertEqual(first.amount, Decimal("-245.50"))
        self.assertEqual(first.balance, Decimal("10754.50"))
        self.assertEqual(first.date.isoformat(), "2026-12-01")

    def test_european_and_thousands_forms_are_both_read(self):
        result = clean_file(EXAMPLE, dayfirst=True)
        amounts = {row.line_no: row.amount for row in result.kept}
        self.assertEqual(amounts[13], Decimal("-1250.50"), "1.250,50 is European")
        self.assertEqual(amounts[14], Decimal("1250.50"), "1,250.50 is plain")

    def test_an_ambiguous_date_is_reported_when_the_bank_convention_is_not_given(self):
        text = HEADER + "03/04/2026,قهوة تجريبية,-10.00,100.00\n"
        result = clean_text(text)
        self.assertEqual(result.kept, [])
        self.assertEqual(len(result.problems), 1)
        self.assertIn("ambiguous date", result.problems[0].reason)

    def test_the_same_row_is_read_once_dayfirst_is_given(self):
        text = HEADER + "03/04/2026,قهوة تجريبية,-10.00,100.00\n"
        result = clean_text(text, dayfirst=True)
        self.assertEqual(len(result.kept), 1)
        self.assertEqual(result.kept[0].date.isoformat(), "2026-04-03")

    def test_a_header_without_an_amount_column_is_refused(self):
        text = "date,description\n2026-12-01,قهوة\n"
        with self.assertRaises(ValueError) as caught:
            clean_text(text)
        self.assertIn("amount", str(caught.exception))

    def test_blank_lines_are_counted_not_reported(self):
        text = HEADER + "2026-12-01,قهوة,-10.00,100.00\n\n\n"
        result = clean_text(text)
        self.assertEqual(len(result.kept), 1)
        self.assertEqual(result.blank_lines, 2)
        self.assertEqual(result.problems, [])

    def test_a_semicolon_file_is_read(self):
        text = "date;description;amount\n2026-12-01;قهوة;-10,00\n"
        result = clean_text(text)
        self.assertEqual(result.delimiter, ";")
        self.assertEqual(result.kept[0].amount, Decimal("-10.00"))

    def test_cp1256_is_decoded_and_named(self):
        data = "date,description,amount\n2026-12-01,مخبز,-5.00\n".encode("cp1256")
        text, used = decode(data)
        self.assertEqual(used, "cp1256")
        self.assertIn("مخبز", text)

    def test_reasons_are_counted_for_the_summary(self):
        result = clean_file(EXAMPLE, dayfirst=True)
        reasons = result.reasons()
        self.assertEqual(sum(reasons.values()), len(result.problems))
        self.assertEqual(result.total_rows, len(result.kept) + len(result.problems))

    def test_an_unreadable_balance_keeps_the_row_and_warns(self):
        text = HEADER + "2026-12-01,قهوة,-10.00,not-a-number\n"
        result = clean_text(text)
        self.assertEqual(len(result.kept), 1, "a real payment is not lost over a balance")
        self.assertIsNone(result.kept[0].balance)
        self.assertEqual(len(result.warnings), 1)
        self.assertIn("balance", result.warnings[0].reason)
        self.assertEqual(result.problems, [])

    def test_a_row_with_an_extra_column_is_a_problem(self):
        text = HEADER + "2026-12-01,قهوة,-10.00,100.00,EXTRA\n"
        result = clean_text(text)
        self.assertEqual(result.kept, [])
        self.assertIn("expected 4 columns, found 5", result.problems[0].reason)

    def test_the_line_number_after_a_quoted_newline_is_the_physical_line(self):
        text = (HEADER
                + '2026-12-01,"قهوة\nسطر تاني",-10.00,100.00\n'
                + "2026-12-02,شاي,abc,100.00\n")
        result = clean_text(text)
        self.assertEqual(result.kept[0].description, "قهوة\nسطر تاني")
        self.assertEqual(result.problems[0].line_no, 4, "the bad row is on line 4 of the file")

    def test_warning_reasons_are_counted(self):
        text = (HEADER
                + "2026-12-01,قهوة,-10.00,x\n"
                + "2026-12-02,شاي,-5.00,y\n")
        result = clean_text(text)
        self.assertEqual(len(result.kept), 2)
        self.assertEqual(sum(result.warning_reasons().values()), 2)

    def test_a_row_with_a_quoted_comma_keeps_its_description(self):
        text = HEADER + '2026-12-01,"قهوة, وشاي",-10.00,100.00\n'
        result = clean_text(text)
        self.assertEqual(result.kept[0].description, "قهوة, وشاي")


if __name__ == "__main__":
    unittest.main()
