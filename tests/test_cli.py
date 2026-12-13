"""The command line: exit codes, reported problems, and no tracebacks."""

import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRY = os.path.join(ROOT, "statement_cleaner.py")
EXAMPLE = os.path.join(ROOT, "data", "example-statement.csv")


def run(*args: str):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    done = subprocess.run([sys.executable, ENTRY, *args], capture_output=True, text=True,
                          encoding="utf-8", cwd=ROOT, env=env)
    return done.returncode, done.stdout, done.stderr


class CliTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.clean = os.path.join(self.dir, "clean.csv")
        self.problems = os.path.join(self.dir, "problems.csv")

    def test_a_file_with_problems_exits_one_and_says_why(self):
        code, out, err = run("clean", "--in", EXAMPLE, "--dayfirst",
                             "--out", self.clean, "--problems", self.problems)
        self.assertEqual(code, 1, err)
        self.assertIn("Kept: 7", out)
        self.assertIn("Kept out: 4", out)
        self.assertIn("2026-02-30", out)

    def test_a_clean_file_exits_zero(self):
        source = os.path.join(self.dir, "clean-source.csv")
        with open(source, "w", encoding="utf-8") as handle:
            handle.write("date,description,amount\n2026-12-01,قهوة,-10.00\n")
        code, out, err = run("clean", "--in", source, "--out", self.clean,
                             "--problems", self.problems)
        self.assertEqual(code, 0, err)
        self.assertIn("Kept: 1", out)

    def test_the_cleaned_file_holds_the_kept_rows(self):
        run("clean", "--in", EXAMPLE, "--dayfirst", "--out", self.clean, "--problems", self.problems)
        with open(self.clean, encoding="utf-8", newline="") as handle:
            rows = list(csv.reader(handle))
        self.assertEqual(rows[0], ["date", "description", "amount", "balance"])
        self.assertEqual(len(rows), 8)

    def test_the_problem_file_holds_every_problem_with_its_line(self):
        run("clean", "--in", EXAMPLE, "--dayfirst", "--out", self.clean, "--problems", self.problems)
        with open(self.problems, encoding="utf-8", newline="") as handle:
            rows = list(csv.reader(handle))
        self.assertEqual(len(rows), 5, "header plus four problems")
        self.assertEqual([row[0] for row in rows[1:]], ["9", "10", "11", "15"])

    def test_a_formula_description_is_neutralised_in_the_output(self):
        run("clean", "--in", EXAMPLE, "--dayfirst", "--out", self.clean, "--problems", self.problems)
        with open(self.clean, encoding="utf-8", newline="") as handle:
            rows = list(csv.reader(handle))
        descriptions = [row[1] for row in rows[1:]]
        self.assertTrue(any(text.startswith("'=HYPERLINK") for text in descriptions))
        self.assertFalse(any(text.startswith("=") for text in descriptions))
        amounts = [row[2] for row in rows[1:]]
        self.assertIn("-245.50", amounts, "a debit is still a number")

    def test_json_output(self):
        code, out, err = run("clean", "--in", EXAMPLE, "--dayfirst", "--json",
                             "--out", self.clean, "--problems", self.problems)
        self.assertEqual(code, 1, err)
        data = json.loads(out)
        self.assertEqual(data["kept"], 7)
        self.assertEqual(data["problems"], 4)
        self.assertEqual(data["encoding"], "utf-8-sig")
        self.assertEqual(len(data["rows"]), 7)

    def test_report_gives_the_net_of_the_kept_rows(self):
        code, out, err = run("report", "--in", EXAMPLE, "--dayfirst")
        self.assertEqual(code, 1, err)
        self.assertIn("Net of the kept rows", out)
        self.assertIn("EGP", out)

    def test_arabic_output(self):
        code, out, err = run("report", "--in", EXAMPLE, "--dayfirst", "--lang", "ar")
        self.assertEqual(code, 1, err)
        self.assertIn("السطور", out)
        self.assertIn("ج.م", out)

    def test_writing_the_clean_rows_over_the_statement_is_refused(self):
        source = os.path.join(self.dir, "statement.csv")
        body = "date,description,amount\n2026-12-01,قهوة,-10.00\n"
        with open(source, "w", encoding="utf-8") as handle:
            handle.write(body)
        code, out, err = run("clean", "--in", source, "--out", source)
        self.assertEqual(code, 2)
        self.assertIn("statement itself", err)
        with open(source, encoding="utf-8") as handle:
            self.assertEqual(handle.read(), body, "the statement is untouched")

    def test_one_output_written_over_the_other_is_refused(self):
        source = os.path.join(self.dir, "statement.csv")
        with open(source, "w", encoding="utf-8") as handle:
            handle.write("date,description,amount\n2026-12-01,قهوة,-10.00\n")
        same = os.path.join(self.dir, "both.csv")
        code, out, err = run("clean", "--in", source, "--out", same, "--problems", same)
        self.assertEqual(code, 2)
        self.assertIn("same file", err)
        self.assertFalse(os.path.exists(same))

    def test_a_bad_balance_is_a_warning_not_a_lost_row(self):
        source = os.path.join(self.dir, "bad-balance.csv")
        with open(source, "w", encoding="utf-8") as handle:
            handle.write("date,description,amount,balance\n2026-12-01,قهوة,-10.00,n/a\n")
        code, out, err = run("report", "--in", source)
        self.assertEqual(code, 0, "the row was read, so there is nothing to warn about the exit code")
        self.assertIn("Kept, with a warning", out)
        self.assertIn("Kept: 1", out)

    def test_a_missing_file_is_one_line_without_a_traceback(self):
        code, out, err = run("report", "--in", os.path.join(self.dir, "nope.csv"))
        self.assertEqual(code, 2)
        self.assertNotIn("Traceback", err)
        self.assertEqual(len(err.strip().splitlines()), 1)

    def test_a_file_with_no_header_is_refused_clearly(self):
        source = os.path.join(self.dir, "no-header.csv")
        with open(source, "w", encoding="utf-8") as handle:
            handle.write("some,random,text\n1,2,3\n")
        code, out, err = run("report", "--in", source)
        self.assertEqual(code, 2)
        self.assertIn("no header row", err)

    def test_an_ambiguous_date_is_reported_not_guessed(self):
        source = os.path.join(self.dir, "ambiguous.csv")
        with open(source, "w", encoding="utf-8") as handle:
            handle.write("date,description,amount\n03/04/2026,قهوة,-10.00\n")
        code, out, err = run("report", "--in", source)
        self.assertEqual(code, 1, "cleaned, but the row was kept out")
        self.assertIn("ambiguous", out)

    def test_help_names_the_exit_codes(self):
        code, out, err = run("--help")
        self.assertEqual(code, 0, err)
        self.assertIn("exit:", out)
        self.assertIn("clean", out)

    def test_unknown_command(self):
        code, out, err = run("frobnicate", "--in", EXAMPLE)
        self.assertEqual(code, 2)
        self.assertIn("frobnicate", err)


if __name__ == "__main__":
    unittest.main()
