"""Instructions v1.0, B1: one shared price store. Home, Option Chain, Straddle and Equity show the same NIFTY spot and time."""
import datetime as dt
import json
import time
from unittest.mock import MagicMock, patch

import pandas as pd
from django.core.cache import cache
from django.test import TestCase

from . import market_data, price_store, straddle
from .live_feed import SharedMarketFeed
from .models import KiteSettings, User
from .oi_analysis import live_chain_payload
from .test_oi import EXPIRY, FakeKite
from .tests import instrument_frame


class StoreTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def test_keeps_exchange_contract_time_and_source_and_only_newer_prices(self):
        price_store.record({"NSE:NIFTY 50": (26105.9, 1000.0)}, price_store.STREAM)
        price_store.record({"NSE:NIFTY 50": (26103.8, 999.0)}, price_store.QUOTE)   # older: ignored
        entry = price_store.spot("nifty")
        self.assertEqual(entry, {"price": 26105.9, "exchange": "NSE", "contract": "NIFTY 50", "time": 1000.0, "source": price_store.STREAM})
        price_store.record({"NSE:NIFTY 50": (26104.3, 1001.0)}, price_store.QUOTE)
        self.assertEqual((price_store.spot("nifty")["price"], price_store.spot("nifty")["source"]), (26104.3, price_store.QUOTE))
        self.assertEqual(price_store.public(price_store.spot("nifty"))["clock"], dt.datetime.fromtimestamp(1001, price_store.MARKET_TZ).strftime("%H:%M:%S"))

    def test_quotes_through_the_data_module_update_the_store(self):
        kite = MagicMock()
        kite.quote.return_value = {"NSE:NIFTY 50": {"last_price": 26105.9}}
        market_data.GuardedClient(kite).quote(["NSE:NIFTY 50"])
        self.assertEqual(price_store.spot("nifty")["price"], 26105.9)

    def test_stream_ticks_reach_the_store_each_second(self):
        KiteSettings.objects.create(api_key="key", access_token="token")
        feed = SharedMarketFeed(lambda run: None, ticker_factory=lambda *args, **kwargs: MagicMock())
        with patch("backend.live_feed.get_master_contract", return_value=instrument_frame()):
            feed.configure()
        feed.connected, feed.last_message = True, time.time()
        feed.on_ticks(feed.ticker, [{"instrument_token": 101, "last_price": 26105.9}])
        self.assertIsNone(price_store.spot("nifty"))   # written on the next publish, not per tick
        feed.publish()
        self.assertEqual((price_store.spot("nifty")["price"], price_store.spot("nifty")["source"]), (26105.9, price_store.STREAM))


class SameSpotEverywhereTests(TestCase):
    def setUp(self):
        cache.clear()
        straddle.clear_cache()
        self.addCleanup(cache.clear)
        user = User(username="spot-test")
        user.set_password("local-test-password")
        user.save()
        login = self.client.post("/api/login/", json.dumps({"username": user.username, "password": "local-test-password"}), content_type="application/json")
        self.headers = {"HTTP_AUTHORIZATION": "jwt-token " + login.json()["jwtToken"]}
        pace = patch.dict("backend.equity.BROKER_PACE", {2: 0, 3: 0})
        pace.start()
        self.addCleanup(pace.stop)

    def test_home_option_chain_straddle_and_equity_show_one_spot_and_time(self):
        frame = pd.DataFrame([{"name": "NIFTY", "exchange": "NFO", "tradingsymbol": f"NIFTY26O27{strike}{option_type}",
                               "strike": strike, "instrument_type": option_type, "expiry": pd.Timestamp(EXPIRY)}
                              for strike in range(22000, 23250, 50) for option_type in ("CE", "PE")])
        # Option Chain: its spot quote goes through the data module into the store, and the page shows the store's entry.
        with patch("backend.oi_analysis.broker", return_value=(market_data.GuardedClient(FakeKite()), "session")), \
                patch("backend.oi_analysis.catalogue", return_value=frame):
            chain = live_chain_payload("nifty", EXPIRY)
        shown = (chain["spot"]["price"], chain["spot"]["clock"])
        self.assertEqual(shown[0], chain["underlying"])

        home = self.client.get("/api/board/snapshot/", **self.headers).json()["spots"]["NIFTY"]
        equity = self.client.get("/api/equity/quotes/", **self.headers).json()["spot"]
        with patch("backend.straddle.live_point", return_value=None):
            straddle_page = straddle.straddle_payload("nifty", EXPIRY)["spot"]
        self.assertEqual({(page["price"], page["clock"]) for page in (home, equity, straddle_page)}, {shown})
