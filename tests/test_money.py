"""Amounts as banks write them."""

import unittest
from decimal import Decimal

from bankcsv.money import format_amount, parse_amount


class AmountTests(unittest.TestCase):
    def test_plain_and_signed(self):
        self.assertEqual(parse_amount("45.00"), Decimal("45.00"))
        self.assertEqual(parse_amount("-45.00"), Decimal("-45.00"))
        self.assertEqual(parse_amount("+45"), Decimal("45.00"))

    def test_parentheses_and_trailing_minus_are_debits(self):
        self.assertEqual(parse_amount("(120.00)"), Decimal("-120.00"))
        self.assertEqual(parse_amount("120.00-"), Decimal("-120.00"))

    def test_thousands_and_decimal_separators(self):
        self.assertEqual(parse_amount("1,250.50"), Decimal("1250.50"))
        self.assertEqual(parse_amount("1.250,50"), Decimal("1250.50"))
        self.assertEqual(parse_amount("1,250"), Decimal("1250.00"))
        self.assertEqual(parse_amount("12,500"), Decimal("12500.00"))

    def test_a_leading_zero_keeps_a_dot_a_decimal_point(self):
        self.assertEqual(parse_amount("0.005"), Decimal("0.01"), "half a piastre rounds up")
        self.assertEqual(parse_amount("0.004"), Decimal("0.00"))

    def test_currency_markers_and_spaces_are_ignored(self):
        self.assertEqual(parse_amount("45.00 EGP"), Decimal("45.00"))
        self.assertEqual(parse_amount(" 45.00 ج.م "), Decimal("45.00"))
        self.assertEqual(parse_amount("1 250.50"), Decimal("1250.50"))

    def test_arabic_indic_digits(self):
        self.assertEqual(parse_amount("٤٥٠"), Decimal("450.00"))
        self.assertEqual(parse_amount("١٢٣٤٫٥"), Decimal("1234.50"))

    def test_refusals_quote_the_original(self):
        for bad in ("abc", "", "  ", "12.3.4", "1e3", "--5", "("):
            with self.assertRaises(ValueError) as caught:
                parse_amount(bad)
            self.assertIn("amount", str(caught.exception))

    def test_format_is_two_places_with_a_minus(self):
        self.assertEqual(format_amount(Decimal("-45")), "-45.00")
        self.assertEqual(format_amount(Decimal("1250.5")), "1250.50")


if __name__ == "__main__":
    unittest.main()
