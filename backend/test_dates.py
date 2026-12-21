"""Instructions v1.0, B12: one date format, "28 Sep 2027"."""
import datetime as dt

from django.test import SimpleTestCase

from .dates import date_text, weekday_date_text


class DateTextTests(SimpleTestCase):
    def test_one_date_format(self):
        self.assertEqual(date_text(dt.date(2027, 9, 28)), "28 Sep 2027")
        self.assertEqual(date_text(dt.date(2026, 12, 8)), "8 Dec 2026")
        self.assertEqual(date_text(dt.date(2026, 12, 29), year=False), "29 Dec")
        self.assertEqual(weekday_date_text(dt.date(2026, 11, 3), year=False), "Tue 3 Nov")
