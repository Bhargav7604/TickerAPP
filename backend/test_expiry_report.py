"""Instructions v1.0, B6: the expiry report stays locked until the official close, then uses official spot values."""
import datetime as dt

from django.test import TestCase

from . import coach
from .market_contracts import MARKET_TZ
from .models import DailyLevel, User

EXPIRY = dt.date(2026, 12, 29)   # a Tuesday: NIFTY monthly expiry


def at(hour, minute):
    return dt.datetime.combine(EXPIRY, dt.time(hour, minute), MARKET_TZ)


class ExpiryReportLockTests(TestCase):
    def setUp(self):
        self.user = User(username="reporter")
        self.user.set_password("local-test-password")
        self.user.save()
        DailyLevel.objects.create(instrument="NSE:NIFTY 50", date=EXPIRY, open=26010.5, high=26180.25, low=25940.0, close=26105.8, source="Zerodha Kite Connect (day candle)")

    def test_at_11_the_report_is_locked_and_shows_no_closing_price(self):
        report = coach.expiry_report(self.user, "nifty", EXPIRY, at(11, 0))
        self.assertEqual(report, {"date": "2026-12-29", "index": "nifty", "locked": True, "text": "Live: report comes after market close"})

    def test_after_the_official_close_it_uses_the_official_spot_values(self):
        report = coach.expiry_report(self.user, "nifty", EXPIRY, at(15, 45))
        self.assertFalse(report["locked"])
        self.assertEqual(report["market"]["close"], 26105.8)
        self.assertEqual(report["market"]["text"], "Opened at 26,010.50, moved between 25,940.00 and 26,180.25, closed at 26,105.80.")

    def test_the_lock_follows_the_close_and_future_days_stay_locked(self):
        self.assertTrue(coach.expiry_report(self.user, "nifty", EXPIRY, at(15, 29))["locked"])
        self.assertFalse(coach.expiry_report(self.user, "nifty", EXPIRY, at(15, 30))["locked"])
        self.assertTrue(coach.expiry_report(self.user, "nifty", EXPIRY + dt.timedelta(days=1), at(16, 0))["locked"])

    def test_a_past_day_without_saved_official_values_shows_no_market_numbers(self):
        report = coach.expiry_report(self.user, "banknifty", EXPIRY, at(16, 0))
        self.assertNotIn("market", report)
