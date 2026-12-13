"""Statement dates, and the refusal to guess an ambiguous one."""

import datetime
import unittest

from bankcsv.dates import AmbiguousDate, parse_date


class DateTests(unittest.TestCase):
    def test_iso(self):
        self.assertEqual(parse_date("2026-12-01"), datetime.date(2026, 12, 1))

    def test_short_forms_with_an_unambiguous_day(self):
        self.assertEqual(parse_date("25/12/2026"), datetime.date(2026, 12, 25))
        self.assertEqual(parse_date("12/25/2026"), datetime.date(2026, 12, 25))
        self.assertEqual(parse_date("01.12.2026", dayfirst=True), datetime.date(2026, 12, 1))

    def test_two_digit_years(self):
        self.assertEqual(parse_date("01/12/26", dayfirst=True), datetime.date(2026, 12, 1))

    def test_month_names(self):
        self.assertEqual(parse_date("12 Dec 2026"), datetime.date(2026, 12, 12))
        self.assertEqual(parse_date("1 September 2026"), datetime.date(2026, 9, 1))

    def test_an_ambiguous_date_is_refused_not_guessed(self):
        with self.assertRaises(AmbiguousDate) as caught:
            parse_date("03/04/2026")
        message = str(caught.exception)
        self.assertIn("two ways", message)
        self.assertIn("day/month", message)

    def test_dayfirst_settles_it(self):
        self.assertEqual(parse_date("03/04/2026", dayfirst=True), datetime.date(2026, 4, 3))
        self.assertEqual(parse_date("03/04/2026", dayfirst=False), datetime.date(2026, 3, 4))

    def test_impossible_dates_are_refused(self):
        for bad in ("2026-02-30", "2026-13-01", "31/11/2026", "00/01/2026"):
            with self.assertRaises(ValueError):
                parse_date(bad)

    def test_junk_is_refused(self):
        for bad in ("", "next week", "2026", "12/12"):
            with self.assertRaises(ValueError):
                parse_date(bad)


if __name__ == "__main__":
    unittest.main()
