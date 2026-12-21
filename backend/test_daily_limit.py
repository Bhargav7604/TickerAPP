"""Instructions v1.0, D1 (true cost before the trade) and D2 (my daily limit)."""
import datetime as dt
import json
from unittest.mock import patch

from django.test import TestCase

from . import daily_limit, trade_cost
from .market_contracts import MARKET_TZ
from .models import TraderProfile, User


class TrueCostTests(TestCase):
    def test_the_example_from_the_instructions(self):
        # Buy 1 NIFTY option lot of 65 at 100, stop 80, charges 65.
        result = trade_cost.summary("buy", "CE", 1, 65, 100, 80, 65)
        self.assertEqual((result["quantity"], result["plannedLoss"], result["total"], result["points"], result["premiumAtRisk"]),
                         (65, 1300, 1365, 1, 6500))
        self.assertEqual(result["estimate"], "Estimate. Price may jump past your stop.")
        self.assertNotIn("sellerNote", result)

    def test_option_sellers_see_the_warning_and_no_premium_line(self):
        result = trade_cost.summary("sell", "PE", 2, 65, 100, 130, 80)
        self.assertEqual(result["sellerNote"], "Loss can be much larger than planned.")
        self.assertNotIn("premiumAtRisk", result)
        self.assertEqual((result["plannedLoss"], result["total"]), (3900, 3980))

    def test_charges_come_from_the_rate_table(self):
        # Seeded NSE option rates: STT 0.15% on the sell side, exchange 0.03553%, stamp 0.003% on the buy side, SEBI ₹10 a crore, GST 18%.
        charges = trade_cost.estimate_charges("buy", "CE", "nifty", 65, 100, 80, 20, dt.date(2026, 12, 21))
        bought, sold = 6500, 5200
        exchange = (bought + sold) * 0.03553 / 100
        sebi = (bought + sold) * 10 / 1e7
        expected = 40 + sold * 0.15 / 100 + exchange + sebi + bought * 0.003 / 100 + (40 + exchange + sebi) * 0.18
        self.assertAlmostEqual(charges, round(expected, 2), places=2)
        self.assertIsNone(trade_cost.estimate_charges("buy", "CE", "sensex", 20, 100, 80, 20, dt.date(2026, 12, 21)))
        missing = trade_cost.summary("buy", "CE", 1, 20, 100, 80, None)
        self.assertIsNone(missing["total"])
        self.assertIn("not set up", missing["chargesNote"])


def login(client, name):
    user = User(username=name)
    user.set_password("test-password")
    user.save()
    token = client.post("/api/login/", json.dumps({"username": name, "password": "test-password"}), content_type="application/json").json()["jwtToken"]
    return user, {"HTTP_AUTHORIZATION": "jwt-token " + token}


TRADE = {"symbol": "TESTFUT", "lotSize": 10, "instrument": "FUT", "side": "buy", "lots": 1, "entry": 100, "stop": 90}
MONDAY = dt.datetime(2026, 12, 21, 11, 0, tzinfo=MARKET_TZ)


class DailyLimitApiTests(TestCase):
    def setUp(self):
        self.user, self.headers = login(self.client, "limit-user")
        self.post("/api/trader/profile/", {"capital": 500000, "riskPct": 1})

    def post(self, url, data):
        return self.client.post(url, json.dumps(data), content_type="application/json", **self.headers)

    def test_plan_shows_the_true_cost_before_save(self):
        plan = self.post("/api/trader/plan/", {**TRADE, "instrument": "FUT"}).json()
        cost = plan["cost"]
        self.assertEqual((cost["quantity"], cost["plannedLoss"]), (10, 100))
        self.assertGreater(cost["charges"], 0)
        self.assertEqual(cost["total"], round(100 + cost["charges"], 2))

    @patch("backend.daily_limit.trade_charges", return_value=40)
    def test_a_2000_loss_locks_planning_on_every_device_but_exits_stay_open(self, _charges):
        with patch("backend.trader_views.now_ist", return_value=MONDAY):
            self.post("/api/trader/profile/", {"dailyLossLimit": 2000})
            losing = self.post("/api/trader/trades/", {**TRADE, "entry": 300, "stop": 100}).json()["trade"]
            still_open = self.post("/api/trader/trades/", TRADE).json()["trade"]
            # pnl -1,960 and charges 40: a net loss of exactly 2,000.
            closed = self.post(f"/api/trader/trades/{losing['id']}/close/", {"exit": 104}).json()
            self.assertEqual(closed["trade"]["pnl"], -1960)
            self.assertTrue(closed["dailyLimit"]["locked"])
            limit = self.client.get("/api/trader/", **self.headers).json()["dailyLimit"]
            self.assertTrue(limit["locked"])
            self.assertEqual((limit["lossToday"], limit["until"]), (2000, "2026-12-22T09:00"))
            self.assertEqual(limit["message"], "You have reached the limit you set. Planning opens again at 09:00 on the next trading day.")
            self.assertEqual(limit["notice"], "This locks planning in Samatryx only. It does not stop trades at your broker.")
            for url in ("/api/trader/plan/", "/api/trader/trades/"):
                self.assertEqual(self.post(url, TRADE).status_code, 403)
            # A second device (a new sign-in) is locked too; the lock is on the server.
            self.client.post("/api/logout/", **self.headers)
            token = self.client.post("/api/login/", json.dumps({"username": "limit-user", "password": "test-password"}),
                                     content_type="application/json").json()["jwtToken"]
            self.headers = {"HTTP_AUTHORIZATION": "jwt-token " + token}
            self.assertEqual(self.post("/api/trader/plan/", TRADE).status_code, 403)
            self.assertEqual(self.post(f"/api/trader/trades/{still_open['id']}/close/", {"exit": 101}).status_code, 200)
        self.assertEqual(TraderProfile.objects.get(user=self.user).daily_lock_until, dt.datetime(2026, 12, 22, 9, 0))
        with patch("backend.trader_views.now_ist", return_value=dt.datetime(2026, 12, 22, 9, 1, tzinfo=MARKET_TZ)):
            self.assertEqual(self.post("/api/trader/plan/", TRADE).status_code, 200)

    def test_the_trade_count_limit(self):
        with patch("backend.trader_views.now_ist", return_value=MONDAY):
            self.post("/api/trader/profile/", {"dailyTradeLimit": 2})
            self.assertEqual(self.post("/api/trader/trades/", TRADE).status_code, 200)
            second = self.post("/api/trader/trades/", TRADE).json()
            self.assertTrue(second["dailyLimit"]["locked"])
            self.assertEqual(self.post("/api/trader/trades/", TRADE).status_code, 403)


class LimitChangeTests(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="change-user", password="x")
        self.profile = TraderProfile.objects.create(user=self.user, daily_loss_limit=3000, daily_trade_limit=4)

    def test_stricter_now_looser_next_trading_day(self):
        friday = dt.datetime(2026, 12, 18, 15, 0)
        later = daily_limit.change_limits(self.profile, 2000, 6, friday)
        self.assertEqual(later, ["daily_trade_limit"])
        self.assertEqual((self.profile.daily_loss_limit, self.profile.daily_trade_limit), (2000, 4))
        self.assertEqual(self.profile.next_limits_from, dt.date(2026, 12, 21))   # Monday, the next trading day
        daily_limit.apply_pending(self.profile, dt.datetime(2026, 12, 19, 10, 0))
        self.assertEqual(self.profile.daily_trade_limit, 4)
        daily_limit.apply_pending(self.profile, dt.datetime(2026, 12, 21, 8, 0))
        self.assertEqual(self.profile.daily_trade_limit, 6)
        self.assertIsNone(self.profile.next_limits_from)

    def test_removing_a_limit_is_looser(self):
        later = daily_limit.change_limits(self.profile, 0, None, dt.datetime(2026, 12, 21, 10, 0))
        self.assertEqual(later, ["daily_loss_limit"])
        self.assertEqual(self.profile.daily_loss_limit, 3000)
        self.assertEqual(self.profile.next_daily_loss_limit, 0)

    def test_the_lock_ends_at_nine_on_the_next_trading_day(self):
        # 24 Dec 2026 is a Thursday; 25 Dec is a holiday, so planning opens on Monday 28 Dec.
        self.assertEqual(daily_limit.reopens_at(dt.datetime(2026, 12, 24, 14, 0)), dt.datetime(2026, 12, 28, 9, 0))
