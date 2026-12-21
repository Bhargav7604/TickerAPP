"""21 Dec 2026: when the market is closed or prices stop coming, pages keep the last values with their time, never 0 or
an empty screen, and no screen names the broker."""
import datetime as dt

from django.core.cache import cache
from django.test import TestCase

from . import last_values, sources
from .equity import QUOTE_CACHE_ID, cached_broker_result, last_broker_results
from .models import LastValue, MarketSnapshot
from .views import latest_snapshot_bounds


class BrokerFallbackTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_an_expired_session_gets_the_last_quotes_instead_of_an_error(self):
        cached_broker_result(QUOTE_CACHE_ID, "monday-session", ["NSE:INFY"], 3, lambda missing: {"NSE:INFY": {"ltp": 1520.5}})

        def refused(missing):
            raise RuntimeError("Incorrect `api_key` or `access_token`.")

        cache.delete(f"broker:{QUOTE_CACHE_ID}:next")
        entries = cached_broker_result(QUOTE_CACHE_ID, "tuesday-session", ["NSE:INFY"], 3, refused)
        self.assertEqual(entries["NSE:INFY"]["data"], {"ltp": 1520.5})
        with self.assertRaises(RuntimeError):  # nothing saved for this one: the error goes up as before
            cache.delete(f"broker:{QUOTE_CACHE_ID}:cooldown")
            cache.delete(f"broker:{QUOTE_CACHE_ID}:next")
            cached_broker_result(QUOTE_CACHE_ID, "tuesday-session", ["NSE:TCS"], 3, refused)

    def test_without_a_session_the_last_quotes_are_there_for_any_page(self):
        cached_broker_result(QUOTE_CACHE_ID, "session", ["NSE:INFY", "NSE:GONE"], 3,
                             lambda missing: {"NSE:INFY": {"ltp": 1520.5}})  # NSE:GONE omitted: "unavailable"
        self.assertEqual(set(last_broker_results(QUOTE_CACHE_ID, ["NSE:INFY", "NSE:GONE"])), {"NSE:INFY"})


class LastValueTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_last_answer_survives_a_cache_restart_and_shows_with_its_time(self):
        has = lambda data: bool(data["candles"])
        last_values.with_last("charts:candles:dow:5minute", {"candles": [{"time": 1, "close": 48210.5}], "message": ""}, has)
        cache.clear()  # Redis restarted over the weekend
        shown = last_values.with_last("charts:candles:dow:5minute", {"candles": [], "message": "The chart is not available right now."}, has)
        self.assertEqual((shown["candles"][0]["close"], shown["message"]), (48210.5, ""))
        self.assertIsNotNone(shown["lastSavedAt"])
        self.assertEqual(LastValue.objects.count(), 1)

    def test_nothing_saved_keeps_the_page_message(self):
        empty = {"candles": [], "message": "The chart is not available right now."}
        self.assertEqual(last_values.with_last("charts:candles:new:5minute", empty, lambda data: bool(data["candles"])), empty)


class LatestSessionTests(TestCase):
    def test_the_chart_shows_the_last_recorded_session_on_a_weekend(self):
        for day in (17, 18):  # Thursday and Friday
            MarketSnapshot.objects.create(index_key="nifty", symbol="NIFTY26DECFUT", contract_month="current",
                                          bucket_time=dt.datetime(2026, 12, day, 15, 25), index_level=26100, source="backend")
        start, end = latest_snapshot_bounds()
        self.assertEqual((start, end), (dt.datetime(2026, 12, 18), dt.datetime(2026, 12, 19)))


class SourceNameTests(TestCase):
    def test_saved_broker_names_show_as_the_exchange_feed(self):
        self.assertEqual(sources.public("Zerodha Kite Connect (day candle)"), "Exchange feed (day candle)")
        self.assertEqual(sources.public("Zerodha's contract list"), "Exchange feed contract list")
        self.assertNotIn("Zerodha", sources.STREAM + sources.QUOTE + sources.OI + sources.CANDLES)
