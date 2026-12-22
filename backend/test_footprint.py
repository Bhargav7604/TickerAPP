import datetime as dt
import json
from unittest.mock import Mock, patch

from django.core.cache import cache
from django.test import SimpleTestCase, TestCase

from . import footprint
from .footprint import BUY, SELL, FootprintRecorder, footprint_payload, trade_side
from .live_feed import SharedMarketFeed
from .market_contracts import MARKET_TZ
from .models import FeatureSwitches, FootprintMinute, KiteSettings, User
from .test_security_feed import instrument_frame

DAY = dt.date(2026, 12, 22)   # a Tuesday, a trading day
TOKEN = 101
CONTRACTS = {"current": {"nifty": {"token": TOKEN, "symbol": "NIFTY26DECFUT"}, "banknifty": {"token": 102, "symbol": "BANKNIFTY26DECFUT"}},
             "next": {"nifty": {"token": 201, "symbol": "NIFTY27JANFUT"}}}


def at(hour, minute, second=0, day=DAY):
    return dt.datetime.combine(day, dt.time(hour, minute, second), tzinfo=MARKET_TZ)


def tick(price, volume, bid=None, ask=None, token=TOKEN):
    depth = {"buy": [{"price": bid or price - 0.5, "quantity": 65}], "sell": [{"price": ask or price + 0.5, "quantity": 65}]}
    return {"instrument_token": token, "last_price": price, "volume_traded": volume, "depth": depth}


def recorder(*updates):
    made = FootprintRecorder()
    made.configure(CONTRACTS)
    for now, *values in updates:
        made.on_ticks([tick(*values)], now)
    return made


def only_bar(made):
    (bar,) = made.bars.values()
    return bar


class TradeSideTests(SimpleTestCase):
    def test_side_follows_the_middle_of_the_bid_and_ask_before_the_trade(self):
        before = {"price": 26100, "bid": 26099, "ask": 26101}
        self.assertEqual(trade_side(26101, before), BUY)
        self.assertEqual(trade_side(26099, before), SELL)
        # A fall that still trades at the ask is a buy: the bid and ask come before the last price.
        self.assertEqual(trade_side(26101, {"price": 26105, "bid": 26099, "ask": 26101}), BUY)

    def test_in_the_middle_the_price_move_decides_then_the_side_before(self):
        self.assertEqual(trade_side(26100, {"price": 26099, "bid": 26099, "ask": 26101}), BUY)
        self.assertEqual(trade_side(26100, {"price": 26101, "bid": 26099, "ask": 26101}), SELL)
        self.assertEqual(trade_side(26100, {"price": 26100, "bid": 26099, "ask": 26101}, SELL), SELL)
        self.assertIsNone(trade_side(26100, {"price": 26100, "bid": 26099, "ask": 26101}))

    def test_without_a_bid_and_ask_only_the_price_move_is_used(self):
        self.assertEqual(trade_side(26101, {"price": 26100, "bid": None, "ask": None}), BUY)
        self.assertEqual(trade_side(26099, {"price": 26100, "bid": None, "ask": 26101}), SELL)


class RecorderTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_volume_between_two_updates_goes_to_its_price_and_side(self):
        made = recorder((at(10, 0, 0), 26100, 1000, 26099, 26101), (at(10, 0, 1), 26101, 1650, 26100, 26102),
                        (at(10, 0, 2), 26100, 1780, 26099, 26101), (at(10, 0, 3), 26100, 1780))
        bar = only_bar(made)
        self.assertEqual((bar["buy"], bar["sell"]), (650, 130))
        self.assertEqual(bar["cells"], {26101: [0, 650], 26100: [130, 0]})
        self.assertEqual((bar["open"], bar["high"], bar["low"], bar["close"]), (26101, 26101, 26100, 26100))
        self.assertEqual((bar["index"], bar["symbol"]), ("nifty", "NIFTY26DECFUT"))

    def test_no_volume_is_lost_when_the_side_is_unknown(self):
        bar = only_bar(recorder((at(10, 0), 26100, 1000, 26099, 26101), (at(10, 0, 1), 26100, 1065, 26099, 26101)))
        self.assertEqual((bar["buy"], bar["sell"]), (32, 33))

    def test_the_first_update_a_gap_and_a_new_day_only_set_the_starting_volume(self):
        self.assertEqual(recorder((at(10, 0), 26100, 5_000_000)).bars, {})
        made = recorder((at(10, 0), 26100, 1000))
        made.reset()   # the feed closed and came back
        made.on_ticks([tick(26120, 90_000)], at(10, 0, 5))
        self.assertEqual(made.bars, {})
        made.on_ticks([tick(26130, 200_000)], at(10, 0, 50))   # nothing heard for longer than QUIET_SECONDS
        self.assertEqual(made.bars, {})
        made = recorder((at(15, 44, 59), 26100, 900_000))
        made.on_ticks([tick(26200, 950_000)], at(9, 15, 1, DAY + dt.timedelta(days=1)))
        self.assertEqual(made.bars, {})

    def test_the_opening_session_and_closed_days_are_not_counted(self):
        made = recorder((at(9, 7), 26100, 0), (at(9, 7, 1), 26110, 40_000), (at(9, 15, 0), 26112, 41_000), (at(9, 15, 1), 26113, 41_650))
        self.assertEqual((only_bar(made)["buy"], only_bar(made)["sell"]), (650, 0))
        saturday = dt.date(2026, 12, 19)
        self.assertEqual(recorder((at(11, 0, 0, saturday), 26100, 10), (at(11, 0, 1, saturday), 26101, 99)).bars, {})
        christmas = dt.date(2026, 12, 25)
        self.assertEqual(recorder((at(11, 0, 0, christmas), 26100, 10), (at(11, 0, 1, christmas), 26101, 99)).bars, {})

    def test_other_months_and_unknown_instruments_are_ignored(self):
        made = recorder()
        for second, volume in ((0, 100), (1, 900)):
            made.on_ticks([tick(26300, volume, token=201), tick(1, volume, token=999), {"instrument_token": TOKEN}], at(10, 0, second))
        self.assertEqual(made.bars, {})

    def test_finished_minutes_are_saved_once_and_the_running_one_waits(self):
        made = recorder((at(10, 0, 0), 26100, 1000), (at(10, 0, 30), 26101, 1650), (at(10, 0, 55), 26101, 1650), (at(10, 1, 1), 26102, 1780))
        self.assertEqual(made.save(at(10, 1, 3)), 1)
        self.assertEqual(made.save(at(10, 1, 3)), 0)
        row = FootprintMinute.objects.get()
        self.assertEqual((row.minute, row.buy, row.sell, row.cells), (dt.datetime(2026, 12, 22, 10, 0), 650, 0, [[26101, 0, 650]]))
        self.assertEqual(made.save(at(10, 1, 10), everything=True), 1)
        self.assertEqual(FootprintMinute.objects.count(), 2)

    def test_a_restart_goes_on_with_the_minute_that_was_part_recorded(self):
        recorder((at(10, 0, 0), 26100, 1000), (at(10, 0, 5), 26101, 1650)).save(at(10, 0, 6), everything=True)
        after = recorder((at(10, 0, 20), 26100, 3000), (at(10, 0, 21), 26099, 3130))
        after.publish(at(10, 0, 22))
        after.save(at(10, 1, 3))
        row = FootprintMinute.objects.get()
        self.assertEqual((row.open, row.high, row.low, row.close, row.buy, row.sell), (26101, 26101, 26099, 26099, 650, 130))

    def test_a_failed_save_is_tried_again(self):
        made = recorder((at(10, 0, 0), 26100, 1000), (at(10, 0, 1), 26101, 1650))
        made.restore(at(10, 0, 2))
        with patch.object(FootprintMinute.objects, "bulk_create", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                made.save(at(10, 1, 3))
        self.assertEqual(made.save(at(10, 2, 3)), 1)

    def test_old_days_are_removed_at_the_open_and_saved_minutes_leave_memory(self):
        for days in (20, 3):
            FootprintMinute.objects.create(index_key="nifty", symbol="X", minute=dt.datetime(2026, 12, 22, 10) - dt.timedelta(days=days),
                                           open=1, high=1, low=1, close=1)
        made = recorder((at(9, 15, 0), 26100, 1000), (at(9, 15, 1), 26101, 1650))
        made.save(at(9, 15, 3))
        self.assertEqual(FootprintMinute.objects.count(), 1)
        made.save(at(9, 16, 3))
        self.assertEqual(len(made.bars), 1)
        made.save(at(9, 25, 3))
        self.assertEqual(made.bars, {})


class FeedHookTests(TestCase):
    def setUp(self):
        KiteSettings.objects.create(api_key="k", api_secret="s", access_token="t")
        self.enterContext(patch("backend.live_feed.get_master_contract", return_value=instrument_frame()))

    def feed(self, made):
        feed = SharedMarketFeed(lambda run: run(), ticker_factory=lambda *a, **k: Mock(MODE_FULL="full"), footprint=made)
        feed.configure()
        feed.on_connect(feed.ticker, {})
        return feed

    def test_the_feed_hands_over_its_current_futures_raw_ticks_and_reconnects(self):
        made = Mock(wraps=FootprintRecorder())
        feed = self.feed(made)
        made.configure.assert_called_with(feed.contracts)
        made.reset.assert_called_once()
        ticks = [tick(25000, 10)]
        feed.on_ticks(feed.ticker, ticks)
        made.on_ticks.assert_called_once_with(ticks)
        feed.on_close(feed.ticker)
        feed.on_connect(feed.ticker, {})
        self.assertEqual(made.reset.call_count, 2)

    def test_a_footprint_error_never_stops_the_feed_and_is_logged_once(self):
        made = Mock(**{"on_ticks.side_effect": RuntimeError("bad tick")})
        feed = self.feed(made)
        with self.assertLogs("backend.live_feed", "ERROR") as logs:
            for price in (25000, 25001):
                feed.on_ticks(feed.ticker, [tick(price, 10)])
        self.assertEqual(len(logs.records), 1)
        self.assertEqual(feed.ticks[str(TOKEN)]["last_price"], 25001)


class PayloadTests(TestCase):
    def setUp(self):
        cache.clear()

    def minute(self, hour, minute, price, sell, buy, day=DAY, **extra):
        values = {"index_key": "nifty", "symbol": "NIFTY26DECFUT", "open": price, "high": price, "low": price, "close": price,
                  "buy": buy, "sell": sell, "cells": [[int(price), sell, buy]], **extra}
        return FootprintMinute.objects.create(minute=dt.datetime.combine(day, dt.time(hour, minute)), **values)

    def test_minutes_add_up_into_candles_rows_delta_and_running_delta(self):
        self.minute(9, 15, 26100, 300, 100)
        self.minute(9, 17, 26103, 0, 50)
        self.minute(9, 19, 26101, 10, 40)
        self.minute(9, 20, 26101, 0, 500)
        data = footprint_payload("nifty", 5, 1, now=at(16, 0))
        first, second = data["candles"]
        self.assertEqual((first["open"], first["high"], first["low"], first["close"]), (26100, 26103, 26100, 26101))
        # High to low, with a row for the price nobody traded at.
        self.assertEqual(first["rows"], [[26103, 0, 50], [26102, 0, 0], [26101, 10, 40], [26100, 300, 100]])
        self.assertEqual((first["sell"], first["buy"], first["delta"], first["cum"], first["most"]), (310, 190, -120, -120, 26100))
        self.assertEqual((second["delta"], second["cum"]), (500, 380))
        self.assertEqual(data["totals"], {"buy": 690, "sell": 310, "delta": 380})
        self.assertEqual(first["time"], int(at(9, 15).timestamp()))
        self.assertEqual(footprint_payload("nifty", 5, 5, now=at(16, 0))["candles"][0]["rows"], [[26100, 310, 190]])
        for candle in data["candles"]:
            self.assertEqual((sum(row[1] for row in candle["rows"]), sum(row[2] for row in candle["rows"])), (candle["sell"], candle["buy"]))

    def test_candles_are_counted_from_the_open(self):
        for hour, minute in ((9, 15), (10, 14), (10, 15), (15, 44)):
            self.minute(hour, minute, 26100, 1, 1)
        starts = [dt.datetime.fromtimestamp(candle["time"], MARKET_TZ).strftime("%H:%M")
                  for candle in footprint_payload("nifty", 60, 1, now=at(16, 0))["candles"]]
        self.assertEqual(starts, ["09:15", "10:15", "15:15"])

    def test_the_automatic_row_keeps_a_usual_candle_to_about_twelve_rows(self):
        self.minute(9, 15, 26100, 1, 1, high=26109)
        self.assertEqual(footprint_payload("nifty", 5, now=at(16, 0))["row"], 1)
        self.minute(9, 20, 26100, 1, 1, high=26145)
        self.minute(9, 25, 26100, 1, 1, high=26148)
        cache.clear()
        self.assertEqual(footprint_payload("nifty", 5, now=at(16, 0))["row"], 5)

    def test_the_running_minute_comes_from_memory_over_its_saved_copy(self):
        self.minute(10, 0, 26100, 5, 5)
        made = recorder((at(10, 0, 0), 26100, 1000), (at(10, 0, 1), 26101, 1650), (at(10, 0, 31), 26101, 1650), (at(10, 1, 0), 26102, 1780))
        made.restored = True
        made.publish(at(10, 1, 0))
        data = footprint_payload("nifty", 1, 1, now=at(10, 1, 2))
        self.assertEqual([(candle["buy"], candle["sell"]) for candle in data["candles"]], [(650, 0), (130, 0)])
        self.assertTrue(data["live"])
        self.assertEqual(data["updatedAt"], int(at(10, 1, 0).timestamp()))
        self.assertFalse(footprint_payload("nifty", 1, 1, now=at(10, 5))["live"])

    def test_the_last_session_stays_on_screen_after_the_close_and_before_the_next_trades(self):
        self.minute(15, 44, 26100, 5, 9)
        data = footprint_payload("nifty", 5, now=at(9, 10, 0, DAY + dt.timedelta(days=1)))
        self.assertEqual((data["day"], data["live"], len(data["candles"]), data["message"]), ("2026-12-22", False, 1, ""))
        self.assertTrue(data["startedLate"])   # the recording began long after 09:15

    def test_days_are_listed_and_a_missing_day_falls_back_to_the_latest(self):
        self.minute(9, 15, 26000, 1, 2, day=DAY - dt.timedelta(days=1))
        self.minute(9, 15, 26100, 3, 4)
        data = footprint_payload("nifty", 5, day=DAY - dt.timedelta(days=1), now=at(16, 0))
        self.assertEqual((data["days"], data["day"], data["candles"][0]["buy"]), (["2026-12-22", "2026-12-21"], "2026-12-21", 2))
        self.assertEqual(footprint_payload("nifty", 5, day=dt.date(2026, 1, 1), now=at(16, 0))["day"], "2026-12-22")

    def test_nothing_recorded_says_so(self):
        self.assertIn("09:15", footprint_payload("sensex", 5, now=at(18, 0))["message"])
        self.assertEqual(footprint_payload("sensex", 5, now=at(11, 0))["message"], "Waiting for the first trades.")


class ApiTests(TestCase):
    def setUp(self):
        cache.clear()
        user = User(username="viewer", email="viewer@example.com")
        user.set_password("test-password")
        user.save()
        response = self.client.post("/api/login/", json.dumps({"username": "viewer", "password": "test-password"}), content_type="application/json")
        self.headers = {"HTTP_AUTHORIZATION": "jwt-token " + response.json()["jwtToken"]}

    def get(self, query="", **headers):
        return self.client.get(f"/api/footprint/{query}", **(headers or self.headers))

    def test_sign_in_is_needed_and_choices_are_checked(self):
        self.assertEqual(self.client.get("/api/footprint/").status_code, 400)
        self.assertEqual(self.get().status_code, 200)
        for query in ("?index=finnifty", "?interval=7", "?row=3", "?interval=x", "?day=tomorrow", "?index=banknifty&row=1"):
            self.assertEqual(self.get(query).status_code, 400, query)

    def test_a_switched_off_exchange_shows_nothing(self):
        FeatureSwitches.objects.update_or_create(pk=1, defaults={"nse_fno": False})
        cache.clear()
        self.assertEqual(self.get("?index=nifty").status_code, 403)
        self.assertEqual(self.get("?index=sensex").status_code, 200)

    def test_the_answer_has_what_the_page_needs(self):
        recorder((at(10, 0, 0), 26100, 1000), (at(10, 0, 1), 26101, 1650)).save(at(10, 1, 3))
        data = self.get("?index=nifty&interval=5").json()
        self.assertEqual(data["type"], "success")
        self.assertEqual((data["symbol"], data["interval"], data["day"], data["rows"]), ("NIFTY26DECFUT", 5, "2026-12-22", [1, 2, 5, 10, 20]))
        self.assertEqual(set(data["candles"][0]), {"time", "open", "high", "low", "close", "buy", "sell", "delta", "cum", "rows", "most"})
