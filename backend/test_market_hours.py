import datetime as dt
from zoneinfo import ZoneInfo

from django.test import SimpleTestCase

from .decision import market_open
from .market_hours import fno_close, is_fno_session
from .oi_recorder import is_recording_time
from .snapshot_recorder import is_market_time

IST = ZoneInfo("Asia/Kolkata")


def at(day, hour, minute, second=0):
    return dt.datetime(2026, 12, day, hour, minute, second, tzinfo=IST)


class MarketHoursTests(SimpleTestCase):
    def test_derivatives_trade_to_1545_from_7_december_2026(self):
        self.assertEqual(fno_close(dt.date(2026, 12, 4)), dt.time(15, 30))
        self.assertEqual(fno_close(dt.date(2026, 12, 7)), dt.time(15, 45))
        friday = 11
        for check in (is_fno_session, is_recording_time, market_open, is_market_time):
            self.assertTrue(check(at(friday, 15, 40)), check.__name__)
            self.assertTrue(check(at(friday, 15, 45)), check.__name__)
            self.assertFalse(check(at(friday, 15, 46)), check.__name__)
            self.assertFalse(check(at(friday, 9, 14)), check.__name__)
            # The Friday before the change still closed at 15:30.
            self.assertFalse(check(at(4, 15, 40)), check.__name__)
        self.assertTrue(is_fno_session(at(friday, 15, 45, 59)))
        self.assertFalse(is_fno_session(at(12, 11, 0)))  # Saturday
