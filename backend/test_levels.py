"""Instructions v1.0, B4 (daily levels), B5 (level label) and B12 (one market calendar)."""
import datetime as dt
import json
import re
from pathlib import Path
from unittest.mock import MagicMock

from django.test import SimpleTestCase, TestCase

from . import levels
from .board_tracker import checked_candle
from .market_calendar import equity_open, equity_session, is_trading_day, last_completed_session, previous_trading_day, public_holidays
from .market_contracts import MARKET_TZ
from .models import AdminNotice, DailyLevel

EXAMPLE = (26100, 25900, 26050)


def ist(*args):
    return dt.datetime(*args, tzinfo=MARKET_TZ)


class FormulaTests(SimpleTestCase):
    def test_the_example_inputs_give_exactly_the_files_results(self):
        self.assertEqual(levels.rounded(levels.levels(*EXAMPLE)), {
            "P": 26016.67, "R1": 26133.33, "S1": 25933.33, "R2": 26216.67, "S2": 25816.67, "R3": 26333.33, "S3": 25733.33,
            "BC": 26000.0, "TC": 26033.33, "H3": 26105.0, "L3": 25995.0, "H4": 26160.0, "L4": 25940.0})

    def test_no_levels_unless_low_close_high_are_in_order(self):
        self.assertIsNone(levels.levels(26100, 25900, 26150))   # close above the high
        self.assertIsNone(levels.levels(25900, 26100, 26000))   # high below the low
        self.assertIsNone(levels.levels(26100, None, 26000))

    def test_b5_label_names_the_highest_resistance_crossed_or_lowest_support_broken(self):
        values = levels.levels(*EXAMPLE)
        self.assertEqual(levels.level_label(26220, values), "Above R2")
        self.assertEqual(levels.level_label(25800, values), "Below S2")
        self.assertEqual(levels.level_label(26400, values), "Above R3")
        self.assertEqual(levels.level_label(25920, values), "Below S1")
        self.assertEqual(levels.level_label(26050, values), "Between S1 and R1")


class CalendarTests(SimpleTestCase):
    def test_previous_trading_day_skips_weekends_and_holidays(self):
        self.assertEqual(previous_trading_day(dt.date(2026, 11, 25)), dt.date(2026, 11, 23))   # 24 Nov: Guru Nanak Jayanti
        self.assertEqual(previous_trading_day(dt.date(2026, 12, 28)), dt.date(2026, 12, 24))   # Christmas Friday, then the weekend
        self.assertEqual(last_completed_session(ist(2026, 12, 21, 11, 0)), dt.date(2026, 12, 18))
        self.assertEqual(last_completed_session(ist(2026, 12, 21, 15, 31)), dt.date(2026, 12, 21))

    def test_mcx_on_25_december_and_special_sessions(self):
        self.assertFalse(is_trading_day(dt.date(2026, 12, 25), "mcx"))
        self.assertTrue(is_trading_day(dt.date(2026, 11, 24), "mcx"))      # MCX evening session on Guru Nanak Jayanti
        self.assertFalse(equity_open(ist(2026, 11, 24, 10, 0)))
        self.assertTrue(equity_open(ist(2026, 11, 8, 14, 30)))              # Muhurat trading, a Sunday
        self.assertFalse(equity_open(ist(2026, 11, 8, 10, 0)))
        self.assertEqual(equity_session(dt.date(2026, 11, 8), derivatives=True), (dt.time(14, 20), dt.time(15, 40)))   # NSE/FAOP/76940
        self.assertEqual(equity_session(dt.date(2026, 11, 8)), (dt.time(14, 20), dt.time(15, 30)))
        self.assertTrue(is_trading_day(dt.date(2026, 1, 1)) and is_trading_day(dt.date(2026, 1, 1), "mcx"))   # MCX morning only

    def test_the_holidays_page_carries_the_same_list(self):
        source = (Path(__file__).resolve().parent.parent / "frontend/gui/src/holidayData.js").read_text()
        page = {}
        for match in re.finditer(r'\{ date: "([\d-]+)", name: "([^"]+)", kind: "(\w+)", equity: ("[^"]+"|\[[^\]]+\]),'
                                 r'(?: fno: (\[[^\]]+\]),)? mcx: ("[^"]+"|\[[^\]]+\]) \}', source):
            date, name, kind, equity, fno, mcx = match.groups()
            page[date] = {"date": date, "name": name, "kind": kind, "equity": json.loads(equity), "mcx": json.loads(mcx),
                          **({"fno": json.loads(fno)} if fno else {})}
        server = {row["date"]: row for row in public_holidays()}
        self.assertEqual(page, server)
        self.assertEqual(len(page), 23)


class SavedLevelTests(TestCase):
    def test_after_the_close_spot_high_low_close_are_saved_for_the_last_completed_days(self):
        client = MagicMock()
        client.historical_data.return_value = [
            {"date": ist(2026, 12, 18), "open": 1, "high": 26100, "low": 25900, "close": 26050},
            {"date": ist(2026, 12, 21), "open": 1, "high": 26200, "low": 26000, "close": 26150}]
        saved = levels.save_daily_levels(client, now=ist(2026, 12, 21, 15, 50), indices=[("NSE:NIFTY 50", 256265)])
        self.assertEqual(saved, 2)
        row = DailyLevel.objects.get(instrument="NSE:NIFTY 50", date=dt.date(2026, 12, 18))
        self.assertEqual((row.high, row.low, row.close), EXAMPLE)
        # Before 15:40 only earlier sessions are saved: today's close is not final yet.
        DailyLevel.objects.all().delete()
        levels.save_daily_levels(client, now=ist(2026, 12, 21, 15, 35), indices=[("NSE:NIFTY 50", 256265)])
        self.assertEqual(list(DailyLevel.objects.values_list("date", flat=True)), [dt.date(2026, 12, 18)])

    def test_pages_use_the_last_completed_trading_day_before_the_session(self):
        DailyLevel.objects.create(instrument="NSE:NIFTY 50", date=dt.date(2026, 12, 24), high=26100, low=25900, close=26050)
        DailyLevel.objects.create(instrument="NSE:NIFTY 50", date=dt.date(2026, 12, 23), high=1, low=1, close=1)
        shown = levels.saved_levels(["NSE:NIFTY 50"], ist(2026, 12, 28, 10, 0), session=dt.date(2026, 12, 28))["NSE:NIFTY 50"]
        self.assertEqual((shown["date"], shown["close"], shown["levels"]["P"], shown["message"]), ("2026-12-24", 26050, 26016.67, ""))
        earlier = levels.saved_levels(["NSE:NIFTY 50"], ist(2026, 12, 24, 10, 0), session=dt.date(2026, 12, 24))["NSE:NIFTY 50"]
        self.assertEqual((earlier["date"], earlier["close"]), ("2026-12-23", 1))
        none = levels.saved_levels(["NSE:NIFTY 50"], ist(2026, 12, 22, 10, 0), session=dt.date(2026, 12, 22))["NSE:NIFTY 50"]
        self.assertEqual((none["levels"], none["message"]), (None, "Levels not available"))

    def test_impossible_values_show_levels_not_available_and_alert_the_developer_once(self):
        DailyLevel.objects.create(instrument="NSE:NIFTY 50", date=dt.date(2026, 12, 18), high=26000, low=25900, close=26050)
        for _ in range(2):
            shown = levels.saved_levels(["NSE:NIFTY 50"], ist(2026, 12, 21, 10, 0), session=dt.date(2026, 12, 21))["NSE:NIFTY 50"]
        self.assertEqual((shown["levels"], shown["message"]), (None, "Levels not available"))
        notice = AdminNotice.objects.get()
        self.assertEqual((notice.kind, notice.date), ("levels", dt.date(2026, 12, 18)))
        self.assertIn("fail L <= C <= H", notice.message)

    def test_stock_levels_need_one_candle_from_the_right_day(self):
        session = dt.date(2026, 12, 21)
        self.assertEqual(checked_candle("ABC", ["2026-12-18", 1, 110, 100, 105, 9], session), ["2026-12-18", 1, 110, 100, 105, 9])
        self.assertIsNone(checked_candle("ABC", ["2026-12-17", 1, 110, 100, 105, 9], session))   # a day too old
        self.assertIsNone(checked_candle("ABC", ["2026-12-18", 1, 104, 100, 105, 9], session))   # close above high
        self.assertEqual(AdminNotice.objects.filter(kind="levels").count(), 1)
