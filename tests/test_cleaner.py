"""Unit tests for the CSV Cleaner Toolkit. Run with:

    python3 -m unittest discover -s tests -v

Standard library only — same promise as the tool itself.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from cleaner import (  # noqa: E402
    clean_rows,
    normalize_date,
    normalize_email,
    normalize_header,
    normalize_phone,
)


class TestPhone(unittest.TestCase):
    def test_hk_local_gets_prefix(self):
        self.assertEqual(normalize_phone("9123 4567"), ("+85291234567", None))

    def test_hk_with_country_code_no_plus(self):
        self.assertEqual(normalize_phone("(852) 9876 5432"), ("+85298765432", None))

    def test_international_kept(self):
        self.assertEqual(normalize_phone("+44 20 7946 0958"), ("+442079460958", None))

    def test_too_short_flagged(self):
        value, issue = normalize_phone("123")
        self.assertEqual(issue, "invalid_phone")

    def test_empty(self):
        self.assertEqual(normalize_phone("  "), ("", "empty"))


class TestEmail(unittest.TestCase):
    def test_lowercased(self):
        self.assertEqual(normalize_email("USER@Example.COM"), ("user@example.com", None))

    def test_invalid_flagged(self):
        self.assertEqual(normalize_email("not-an-email")[1], "invalid_email")


class TestDate(unittest.TestCase):
    def test_slash_dmy(self):
        self.assertEqual(normalize_date("05/01/2026"), ("2026-01-05", None))

    def test_month_name(self):
        self.assertEqual(normalize_date("9 Jan 2026"), ("2026-01-09", None))

    def test_impossible_date_flagged(self):
        self.assertEqual(normalize_date("32/13/2026")[1], "invalid_date")


class TestHeader(unittest.TestCase):
    def test_normalised(self):
        self.assertEqual(normalize_header("  Phone Number "), "phone_number")


class TestCleanRows(unittest.TestCase):
    def test_dedupes_by_email_after_normalisation(self):
        rows = [
            {"name": "A", "email": "A@Example.com", "phone": "9123 4567"},
            {"name": "A again", "email": "a@example.com", "phone": "91234567"},
            {"name": "B", "email": "b@example.com", "phone": "6234 5678"},
        ]
        cleaned, issues, stats = clean_rows(rows)
        self.assertEqual(len(cleaned), 2)
        self.assertEqual(stats["duplicates_removed"], 1)
        self.assertTrue(any(i["reason"].startswith("duplicate_of_row_") for i in issues))

    def test_phone_normalised_in_rows(self):
        rows = [{"name": "A", "email": "a@example.com", "phone": "9123 4567"}]
        cleaned, _, _ = clean_rows(rows)
        self.assertEqual(cleaned[0]["phone"], "+85291234567")


if __name__ == "__main__":
    unittest.main()
