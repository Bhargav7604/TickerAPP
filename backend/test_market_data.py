"""Instructions v1.0, A1: one data module, and a switch per segment (NSE shares, NSE F&O, BSE, MCX, global prices)."""
import datetime as dt
import json
from unittest.mock import MagicMock, patch
from zoneinfo import ZoneInfo

from django.test import TestCase

from . import market_data, switches
from .live_feed import SharedMarketFeed
from .models import FeatureSwitches, KiteSettings, User
from .tests import instrument_frame

IST = ZoneInfo("Asia/Kolkata")
MCX_ROUTES = ("/api/commodities/", "/api/commodities/home/", "/api/commodities/overview/", "/api/commodities/history/",
              "/api/commodities/insights/", "/api/commodities/candles/")


def switch(**values):
    FeatureSwitches.objects.update_or_create(id=1, defaults=values)
    switches.clear()


class GuardedClientTests(TestCase):
    def setUp(self):
        self.kite = MagicMock()
        self.kite.quote.side_effect = lambda names: {name: {"last_price": 1} for name in names}
        self.client = market_data.GuardedClient(self.kite)

    def test_switched_off_segments_never_reach_the_supplier(self):
        switch(mcx=False)
        data = self.client.quote(["NFO:NIFTY26DECFUT", "MCX:CRUDEOIL26DECFUT", "NSE:RELIANCE"])
        self.assertEqual(sorted(data), ["NFO:NIFTY26DECFUT", "NSE:RELIANCE"])
        self.kite.quote.assert_called_once_with(["NFO:NIFTY26DECFUT", "NSE:RELIANCE"])
        self.assertEqual(self.client.quote("MCX:GOLD26DECFUT"), {})
        self.assertEqual(self.kite.quote.call_count, 1)  # nothing sent when every name is switched off
        self.assertEqual(self.client.historical_data(114296327, "2026-12-01", "2026-12-18", "day"), [])  # an MCX token (low byte 7)
        self.kite.historical_data.assert_not_called()
        self.assertEqual(self.client.instruments("MCX"), [])

    def test_bse_and_global_follow_their_own_switches(self):
        switch(bse=False, global_prices=False)
        self.assertEqual(sorted(self.client.quote("BSE:SENSEX", "BFO:SENSEX26DECFUT", "NSE:NIFTY 50")), ["NSE:NIFTY 50"])
        frame = instrument_frame()
        self.assertFalse(market_data.token_on(103, frame))   # SENSEX index, listed by BSE in the contract list
        self.assertTrue(market_data.token_on(101, frame))    # NIFTY 50
        self.assertFalse(market_data.token_on(1020, frame))  # SENSEX futures on BFO
        self.assertFalse(switches.exchange_on("GLOBAL"))

    def test_everything_on_by_default_and_the_source_is_named(self):
        self.assertEqual(sorted(self.client.quote("MCX:CRUDEOIL26DECFUT", "BSE:SENSEX")), ["BSE:SENSEX", "MCX:CRUDEOIL26DECFUT"])
        self.assertEqual(market_data.GuardedClient.source, "Zerodha Kite Connect")
        self.assertEqual(market_data.token_exchange(256265 & ~0xFF | 2), "NFO")


class SwitchedOffApiTests(TestCase):
    def setUp(self):
        user = User(username="switch-test")
        user.set_password("local-test-password")
        user.save()
        login = self.client.post("/api/login/", json.dumps({"username": user.username, "password": "local-test-password"}), content_type="application/json")
        self.headers = {"HTTP_AUTHORIZATION": "jwt-token " + login.json()["jwtToken"]}

    def test_mcx_off_removes_every_mcx_api_and_the_rest_still_works(self):
        switch(mcx=False)
        for route in MCX_ROUTES:
            response = self.client.get(route, **self.headers)
            self.assertEqual((route, response.status_code, response.json()["message"]), (route, 403, "MCX data is switched off."))
        self.assertFalse(self.client.get("/api/current-user/", **self.headers).json()["switches"]["mcx"])
        self.assertEqual(self.client.get("/api/oi/expiries/", {"index": "nifty"}, **self.headers).status_code, 200)

    def test_bse_off_refuses_sensex_and_bankex(self):
        switch(bse=False)
        for route, index in (("/api/oi/chain/", "sensex"), ("/api/straddle/expiries/", "bankex"), ("/api/index-stocks/", "sensex")):
            response = self.client.get(route, {"index": index}, **self.headers)
            self.assertEqual((route, response.status_code, response.json()["message"]), (route, 403, "BSE data is switched off."))
        self.assertEqual(self.client.get("/api/straddle/expiries/", {"index": "nifty"}, **self.headers).status_code, 200)

    @patch("backend.decision.ban_list", return_value=[])
    @patch("backend.decision.expiry_calendar", return_value={"nifty": [], "banknifty": [], "sensex": []})
    @patch("backend.decision.resolve_contracts", return_value={})
    def test_bse_off_drops_the_sensex_card(self, *_):
        from .decision import decision_payload
        switch(bse=False)
        data = decision_payload(dt.datetime(2026, 10, 28, 11, 0, tzinfo=IST))
        self.assertEqual([card["label"] for card in data["cards"]], ["NIFTY", "BANKNIFTY"])


class FeedSubscriptionTests(TestCase):
    def test_switched_off_tokens_are_not_subscribed(self):
        KiteSettings.objects.create(api_key="key", access_token="token")
        switch(bse=False)
        tickers = []

        def factory(*args, **kwargs):
            ticker = MagicMock()
            tickers.append(ticker)
            return ticker

        feed = SharedMarketFeed(lambda run: None, ticker_factory=factory)
        with patch("backend.live_feed.get_master_contract", return_value=instrument_frame()):
            feed.configure()
        self.assertTrue(tickers)
        self.assertTrue(feed.tokens)
        self.assertFalse({103, 1020, 1021, 1022} & set(feed.tokens))  # SENSEX spot and futures stay out
        self.assertIn(101, feed.tokens)
