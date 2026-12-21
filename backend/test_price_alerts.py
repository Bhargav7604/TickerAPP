"""Instructions v1.0, A6: alerts are plain facts, sent once per user, per level, per day, with the same text everywhere."""
import datetime as dt
import json
import re
from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase

from . import price_alerts, price_store, switches
from .market_contracts import MARKET_TZ
from .models import DailyLevel, FeatureSwitches, PriceAlertEvent, PriceAlertRule, StraddleMinute, TraderProfile, User

DAY = dt.date(2026, 12, 21)
DIRECTION = re.compile(r"\b(above|below|rose|rise|fell|fall|up|down|buy|sell|bullish|bearish)\b", re.I)


def at(hour, minute):
    return dt.datetime.combine(DAY, dt.time(hour, minute), tzinfo=MARKET_TZ)


def spot(price, moment):
    price_store.record({"NSE:NIFTY 50": (price, moment.timestamp())}, price_store.STREAM, now=moment.timestamp())


def make_user(name, email=""):
    user = User(username=name, alert_email=email)
    user.set_password("local-test-password")
    user.save()
    return user


class PlainFactAlertTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        DailyLevel.objects.create(instrument="NSE:NIFTY 50", date=dt.date(2026, 12, 18), high=26100, low=25900, close=26050)
        self.user = make_user("alert-a", "a@example.test")
        TraderProfile.objects.create(user=self.user, telegram_chat_id="111")
        PriceAlertRule.objects.create(user=self.user, kind="prev_high_low", index_key="nifty")
        feed = patch("backend.data_badge.stream_state", return_value="live")   # D3: alerts run only while the feed is not Stopped
        self.stream = feed.start()
        self.addCleanup(feed.stop)

    def run_at(self, price, moment, **kwargs):
        spot(price, moment)
        return price_alerts.run_price_alerts(moment, **kwargs)

    def test_no_alert_while_the_feed_is_stopped(self):
        self.stream.return_value = "stopped"
        self.run_at(26000, at(10, 0))
        self.assertEqual(self.run_at(26104, at(10, 42)), [])

    def test_the_files_message_format(self):
        self.assertEqual(price_alerts.message("prev_high", "nifty", 26100.0, 26104, at(10, 42)),
                         "NIFTY spot crossed yesterday's high of 26,100. Price 26,104 at 10:42 IST.")

    def test_app_telegram_and_email_carry_the_same_facts_and_no_direction(self):
        sent = {}
        with patch("backend.price_alerts.send_telegram", side_effect=lambda chat, text: sent.setdefault("telegram", (chat, text)) and True), \
                patch("backend.price_alerts.send_email", side_effect=lambda address, text: sent.setdefault("email", (address, text)) and True):
            self.assertEqual(self.run_at(26090, at(10, 41)), [])          # first look of the day: nothing to compare yet
            events = self.run_at(26104.35, at(10, 42))
        self.assertEqual(len(events), 1)
        app = PriceAlertEvent.objects.get().message
        self.assertEqual(app, "NIFTY spot crossed yesterday's high of 26,100. Price 26,104.35 at 10:42 IST.")
        self.assertEqual(sent, {"telegram": ("111", app), "email": ("a@example.test", app)})
        self.assertIsNone(DIRECTION.search(app))
        event = PriceAlertEvent.objects.get()
        self.assertTrue(event.telegram_sent and event.email_sent)

    def test_once_per_user_per_level_per_day(self):
        other = make_user("alert-b")
        PriceAlertRule.objects.create(user=other, kind="prev_high_low", index_key="nifty")
        quiet = {"send": lambda event: None}
        self.run_at(26090, at(10, 41), **quiet)
        self.assertEqual(len(self.run_at(26104, at(10, 42), **quiet)), 2)   # one each for two users
        self.run_at(26095, at(10, 43), **quiet)
        self.assertEqual(self.run_at(26106, at(10, 44), **quiet), [])       # same level again today: not repeated
        self.assertEqual(len(self.run_at(25899, at(10, 45), **quiet)), 2)   # yesterday's low is another level
        self.assertEqual(PriceAlertEvent.objects.count(), 4)

    def test_own_price_and_straddle_levels(self):
        PriceAlertRule.objects.create(user=self.user, kind="price_level", index_key="nifty", level=26000)
        PriceAlertRule.objects.create(user=self.user, kind="straddle_level", index_key="nifty", level=250)
        expiry = dt.date(2026, 12, 29)

        def straddle(total, moment):
            StraddleMinute.objects.create(index_key="nifty", expiry=expiry, minute=moment.replace(tzinfo=None), atm=26000,
                                          lines={"keys": ["ATM"], "ce": [total / 2], "pe": [total / 2], "total": [total]})
        quiet = {"send": lambda event: None}
        with patch("backend.straddle.line_total", side_effect=lambda lines: lines["total"][0]):
            straddle(245, at(11, 0))
            self.run_at(25990, at(11, 0), **quiet)
            straddle(251.5, at(11, 1))
            events = self.run_at(26003, at(11, 1), **quiet)
        self.assertEqual(sorted(event.message for event in events), [
            "NIFTY ATM straddle (29 Dec 2026 expiry) crossed your level of 250. Price 251.50 at 11:01 IST.",
            "NIFTY spot crossed your level of 26,000. Price 26,003 at 11:01 IST."])

    def test_impossible_yesterday_values_send_nothing(self):
        DailyLevel.objects.filter(date=dt.date(2026, 12, 18)).update(high=26000)   # close above high
        self.run_at(25990, at(10, 41), send=lambda event: None)
        self.assertEqual(self.run_at(26010, at(10, 42), send=lambda event: None), [])

    def test_nothing_outside_market_hours(self):
        self.assertEqual(self.run_at(26200, at(16, 0)), [])


class SwingAlertSwitchTests(TestCase):
    def setUp(self):
        user = make_user("alert-api")
        login = self.client.post("/api/login/", json.dumps({"username": user.username, "password": "local-test-password"}), content_type="application/json")
        self.headers = {"HTTP_AUTHORIZATION": "jwt-token " + login.json()["jwtToken"]}
        switches.clear()

    def test_swing_alerts_are_off_everywhere(self):
        from .alerts import run_alert_cycle
        self.assertFalse(FeatureSwitches.objects.exists() and FeatureSwitches.objects.get().swing_alerts)
        with patch("backend.alerts.generate_alerts") as generate:
            run_alert_cycle()
        generate.assert_not_called()
        email = self.client.post("/api/alerts/send/", json.dumps({"indexKey": "nifty"}), content_type="application/json", **self.headers)
        self.assertEqual((email.status_code, email.json()["message"]), (403, "Swing alerts are switched off."))

    def test_users_set_only_the_three_plain_alerts_and_see_no_marks(self):
        added = self.client.post("/api/trader/alerts/", json.dumps({"kind": "price_level", "index": "nifty", "level": "26000"}),
                                 content_type="application/json", **self.headers).json()
        self.assertEqual([(rule["kind"], rule["level"]) for rule in added["rules"]], [("price_level", 26000.0)])
        bad = self.client.post("/api/trader/alerts/", json.dumps({"kind": "trend", "index": "nifty"}), content_type="application/json", **self.headers)
        self.assertEqual(bad.status_code, 400)
        listed = self.client.get("/api/trader/alerts/", **self.headers).json()
        self.assertFalse({"reportCard", "record", "hitRate", "outcome"} & set(json.dumps(listed).replace('"', " ").split()))
        removed = self.client.post("/api/trader/alerts/", json.dumps({"remove": added["rules"][0]["id"]}), content_type="application/json", **self.headers).json()
        self.assertEqual(removed["rules"], [])
