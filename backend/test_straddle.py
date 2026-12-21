import datetime as dt
import json
from unittest.mock import patch

import pandas as pd
from django.test import SimpleTestCase, TestCase

from . import straddle
from .market_contracts import MARKET_TZ
from django.core.cache import cache

from . import straddle_recorder
from .models import OptionOISnapshot, StraddleMinute, User
from .oi_recorder import SPOT_KEYS

DAY = dt.date(2026, 11, 20)
EXPIRY = dt.date(2026, 11, 24)
STRIKES = [25000.0 + 50 * n for n in range(21)]   # 25000 ... 26000


def prices_around(centre, spot_premium=0.0):
    """Made-up option prices: calls fall and puts rise with the strike; the synthetic future sits near centre + premium."""
    forward = centre + spot_premium
    prices = {}
    for strike in STRIKES:
        prices[(strike, "CE")] = round(max(forward - strike, 0) + 40 - abs(forward - strike) * 0.05, 2)
        prices[(strike, "PE")] = round(max(strike - forward, 0) + 40 - abs(forward - strike) * 0.05, 2)
    return prices


def snapshots(at, spot, prices, strikes=STRIKES):
    return [OptionOISnapshot(index_key="nifty", expiry=EXPIRY, strike=strike, option_type=kind, bucket_time=at, underlying=spot,
                             oi=1000, ltp=prices[(strike, kind)]) for strike in strikes for kind in ("CE", "PE")]


class LadderTests(SimpleTestCase):
    def test_atm_follows_the_synthetic_future_not_spot(self):
        # Spot 25510 is nearest 25500, but calls priced 70 points over puts there put the synthetic future at 25570.
        prices = {(25500.0, "CE"): 120.0, (25500.0, "PE"): 50.0}
        atm, synthetic = straddle.atm_and_synthetic(STRIKES, prices, 25510)
        self.assertEqual((STRIKES[atm], synthetic), (25550.0, 25570.0))
        # Without both legs at the spot strike, ATM is the strike nearest spot.
        self.assertEqual(STRIKES[straddle.atm_and_synthetic(STRIKES, {}, 25510)[0]], 25500.0)
        self.assertEqual(straddle.atm_and_synthetic(STRIKES, prices, None), (None, None))

    def test_ladder_pairs_calls_above_with_puts_below_and_leaves_missing_pairs_empty(self):
        prices = prices_around(25500)
        rows = {row["key"]: row for row in straddle.ladder(STRIKES, prices, STRIKES.index(25500.0))}
        self.assertEqual(list(rows), ["ITM1", "ATM", "OTM1", "OTM2", "OTM3", "OTM4", "OTM5", "OTM6", "OTM7"])
        self.assertEqual((rows["ATM"]["ceStrike"], rows["ATM"]["peStrike"], rows["ATM"]["total"]), (25500.0, 25500.0, 80.0))
        self.assertEqual((rows["OTM2"]["ceStrike"], rows["OTM2"]["peStrike"]), (25600.0, 25400.0))
        self.assertEqual((rows["ITM1"]["ceStrike"], rows["ITM1"]["peStrike"]), (25450.0, 25550.0))
        self.assertEqual(rows["OTM2"]["total"], round(prices[(25600.0, "CE")] + prices[(25400.0, "PE")], 2))
        edge = {row["key"]: row for row in straddle.ladder(STRIKES, prices, 2)}   # ATM 25100: no put seven strikes below
        self.assertEqual((edge["OTM2"]["peStrike"], edge["OTM3"]["total"]), (25000.0, None))
        del prices[(25550.0, "CE")]
        self.assertIsNone(straddle.ladder(STRIKES, prices, STRIKES.index(25500.0))[2]["total"])  # OTM1 lost its call


class StraddlePayloadTests(TestCase):
    def setUp(self):
        straddle.clear_cache()
        self.addCleanup(straddle.clear_cache)
        self.morning = dt.datetime.combine(DAY, dt.time(9, 18))
        OptionOISnapshot.objects.bulk_create(snapshots(self.morning, 25490, prices_around(25500))
                                             + snapshots(self.morning + dt.timedelta(minutes=3), 25612, prices_around(25600)))
        # An earlier session for the same expiry, to list as a second day.
        OptionOISnapshot.objects.bulk_create(snapshots(dt.datetime(2026, 11, 19, 15, 30), 25400, prices_around(25400), STRIKES[:3]))

    def at(self, hour, minute):
        return dt.datetime.combine(DAY, dt.time(hour, minute), tzinfo=MARKET_TZ)

    def test_after_the_close_the_recorded_day_is_drawn_with_its_last_point_as_current(self):
        with patch("backend.straddle.live_point") as live:
            payload = straddle.straddle_payload("nifty", EXPIRY, now=self.at(16, 0))
        live.assert_not_called()
        self.assertEqual((payload["day"], payload["days"], payload["dte"], payload["live"]), ("2026-11-20", ["2026-11-20", "2026-11-19"], 4, False))
        self.assertEqual(payload["series"]["atm"], [25500.0, 25600.0])
        self.assertEqual(payload["series"]["lines"]["ATM"], [80.0, 80.0])
        self.assertEqual(payload["series"]["times"], [int(self.at(9, 18).timestamp()), int(self.at(9, 21).timestamp())])
        self.assertEqual((payload["current"]["atm"], payload["current"]["spot"]), (25600.0, 25612))
        self.assertEqual(payload["message"], "")

    def test_live_quotes_add_the_latest_point_without_growing_the_cached_day(self):
        live = straddle.point(int(self.at(9, 23).timestamp()) + 40, STRIKES, prices_around(25650), 25655)
        with patch("backend.straddle.live_point", return_value=live):
            payload = straddle.straddle_payload("nifty", EXPIRY, now=self.at(9, 23))
        self.assertTrue(payload["live"])
        self.assertEqual(payload["series"]["atm"], [25500.0, 25600.0, 25650.0])
        self.assertEqual(payload["current"]["at"], live["at"])
        with patch("backend.straddle.live_point", return_value=None):
            again = straddle.straddle_payload("nifty", EXPIRY, now=self.at(9, 23))
        self.assertEqual((again["live"], again["series"]["atm"]), (False, [25500.0, 25600.0]))

    def test_rows_backfilled_into_the_day_rebuild_the_cached_series(self):
        with patch("backend.straddle.live_point", return_value=None):
            straddle.straddle_payload("nifty", EXPIRY, now=self.at(16, 0))
            OptionOISnapshot.objects.bulk_create(snapshots(self.morning - dt.timedelta(minutes=3), 25450, prices_around(25450)))
            payload = straddle.straddle_payload("nifty", EXPIRY, now=self.at(16, 0))
        self.assertEqual(payload["series"]["atm"], [25450.0, 25500.0, 25600.0])

    def test_a_day_without_recordings_is_empty_with_the_usual_message(self):
        payload = straddle.straddle_payload("nifty", EXPIRY, day=dt.date(2026, 11, 18), now=self.at(16, 0))
        self.assertEqual((payload["series"]["times"], payload["current"]), ([], None))
        self.assertIn("No OI recorded yet", payload["message"])


class LivePointTests(TestCase):
    def setUp(self):
        straddle.clear_cache()
        rows = [{"name": "NIFTY", "expiry": pd.Timestamp(EXPIRY), "strike": strike, "exchange": "NFO", "instrument_type": kind,
                 "tradingsymbol": f"NIFTY26N24{int(strike)}{kind}", "lot_size": 65} for strike in STRIKES for kind in ("CE", "PE")]
        self.frame = pd.DataFrame(rows)
        prices = prices_around(25600)

        class Client:
            def quote(self, *names):
                quotes = {}
                for name in names:
                    if name == SPOT_KEYS["nifty"]:
                        quotes[name] = {"last_price": 25602.5, "ohlc": {}, "oi": None}
                        continue
                    symbol = name.split(":", 1)[1]
                    strike, kind = float(symbol[10:-2]), symbol[-2:]
                    quotes[name] = {"last_price": prices[(strike, kind)], "oi": 10, "ohlc": {"close": 1}, "volume": 5}
                return quotes
        self.client = Client()

    def test_live_ladder_comes_from_the_shared_quote_cache(self):
        with patch("backend.straddle.broker", return_value=(self.client, "session")), \
                patch("backend.straddle.catalogue", return_value=self.frame):
            current = straddle.live_point("nifty", EXPIRY)
        self.assertEqual((current["spot"], current["atm"]), (25602.5, 25600.0))
        self.assertEqual([row["total"] for row in current["rows"]][:2], [round(prices_around(25600)[(25550.0, "CE")] + prices_around(25600)[(25650.0, "PE")], 2), 80.0])
        self.assertIsNotNone(current["rows"][-1]["total"])   # OTM 7 is inside the live strike window

    def test_a_known_spot_quotes_only_the_strikes_around_atm(self):
        asked = []
        quote = self.client.quote
        self.client.quote = lambda *names: asked.extend(names) or quote(*names)
        with patch("backend.straddle.broker", return_value=(self.client, "session")), \
                patch("backend.straddle.catalogue", return_value=self.frame), patch("backend.straddle.live_spot", return_value=25602.5):
            current = straddle.live_point("nifty", EXPIRY)
        self.assertEqual(current["atm"], 25600.0)
        # B12: the index plus calls and puts for the ±15 strike table; here that is every listed strike (25000 to 26000).
        self.assertEqual(len(asked), 1 + 2 * 21)

    def test_no_zerodha_session_means_no_live_point(self):
        with patch("backend.straddle.broker", return_value=(None, None)):
            self.assertIsNone(straddle.live_point("nifty", EXPIRY))


class StraddleViewTests(TestCase):
    def setUp(self):
        straddle.clear_cache()
        user = User(username="straddle-test")
        user.set_password("local-test-password")
        user.save()
        response = self.client.post("/api/login/", json.dumps({"username": user.username, "password": "local-test-password"}),
                                    content_type="application/json")
        self.headers = {"HTTP_AUTHORIZATION": "jwt-token " + response.json()["jwtToken"]}

    def test_the_view_checks_the_user_and_the_inputs(self):
        self.assertEqual(self.client.get("/api/straddle/?index=nifty&expiry=2026-11-24").status_code, 400)
        bad_index = self.client.get("/api/straddle/?index=niftyit&expiry=2026-11-24", **self.headers)
        self.assertEqual((bad_index.status_code, bad_index.json()["message"]),
                         (400, "Select NIFTY, BANKNIFTY, FINNIFTY, MIDCPNIFTY, SENSEX or BANKEX."))
        bankex = self.client.get("/api/straddle/?index=bankex&expiry=2026-11-24", **self.headers)
        self.assertEqual((bankex.status_code, bankex.json()["label"]), (200, "BANKEX"))
        bad_day = self.client.get("/api/straddle/?index=nifty&expiry=2026-11-24&day=yesterday", **self.headers)
        self.assertEqual((bad_day.status_code, bad_day.json()["message"]), (400, "Select a valid day."))

    def test_the_view_returns_the_payload(self):
        OptionOISnapshot.objects.bulk_create(snapshots(dt.datetime.combine(DAY, dt.time(9, 18)), 25490, prices_around(25500)))
        with patch("backend.straddle.live_point", return_value=None):
            data = self.client.get(f"/api/straddle/?index=nifty&expiry={EXPIRY}&day={DAY}", **self.headers).json()
        self.assertEqual((data["type"], data["label"], data["current"]["atm"]), ("success", "NIFTY", 25500.0))


def minute_rows(day, count, start=dt.time(9, 15), atm=25500.0):
    rows = []
    for n in range(count):
        straddle_price = 200.0 - n
        rows.append(StraddleMinute(
            index_key="nifty", expiry=EXPIRY, minute=dt.datetime.combine(day, start) + dt.timedelta(minutes=n), spot=25490.0 + n,
            spot_close=25400.0, synthetic=25495.0 + n, atm=atm, ce=100.0 - n, pe=100.0, ce_oi=1000.0 + n, pe_oi=2000.0,
            ce_avg=101.0, pe_avg=99.0, vix=13.5,
            lines={"ATM": [atm, 100.0 - n, atm, 100.0, straddle_price], "OTM1": [atm + 50, 60.0, atm - 50, 55.0, 115.0]}))
    return rows


class MinuteSeriesTests(TestCase):
    def setUp(self):
        straddle.clear_cache()
        StraddleMinute.objects.bulk_create(minute_rows(DAY, 5))
        OptionOISnapshot.objects.bulk_create(snapshots(dt.datetime.combine(DAY, dt.time(9, 18)), 25490, prices_around(25500)))

    def at(self, hour, minute):
        return dt.datetime.combine(DAY, dt.time(hour, minute), tzinfo=MARKET_TZ)

    def test_minute_recordings_draw_the_day_with_vwap_oi_vix_and_a_strike_table(self):
        with patch("backend.straddle.live_point") as live:
            payload = straddle.straddle_payload("nifty", EXPIRY, now=self.at(16, 0))
        live.assert_not_called()
        series = payload["series"]
        self.assertEqual(payload["source"], "1min")
        self.assertEqual(len(series["times"]), 5)
        self.assertEqual(series["times"][1] - series["times"][0], 60)
        self.assertEqual(series["lines"]["ATM"], [200.0, 199.0, 198.0, 197.0, 196.0])
        self.assertEqual((series["vwap"][0], series["vix"][0], series["ceOi"][2], series["peOi"][2]), (200.0, 13.5, 1002.0, 2000.0))
        current = payload["current"]
        self.assertEqual((current["atm"], current["ce"], current["pe"]), (25500.0, 96.0, 100.0))
        otm1 = next(row for row in current["rows"] if row["key"] == "OTM1")
        self.assertEqual((otm1["ceStrike"], otm1["peStrike"], otm1["total"]), (25550.0, 25450.0, 115.0))
        # The strike table comes from the latest OI snapshot: ATM ±15 (B12; here every listed strike), ATM and the cheapest flagged.
        table = payload["table"]
        self.assertEqual([row["strike"] for row in table], STRIKES)
        self.assertEqual([row["strike"] for row in table if row["atm"]], [25500.0])
        self.assertEqual([row["strike"] for row in table if row["lowest"]], [25500.0])
        self.assertEqual(table[10]["ceOi"], 1000)
        self.assertEqual(payload["closeWindow"], {"from": int(self.at(15, 0).timestamp()), "to": int(self.at(15, 30).timestamp())})

    def test_new_minutes_rebuild_the_cached_series(self):
        with patch("backend.straddle.live_point", return_value=None):
            straddle.straddle_payload("nifty", EXPIRY, now=self.at(16, 0))
            StraddleMinute.objects.bulk_create(minute_rows(DAY, 2, start=dt.time(9, 20)))
            payload = straddle.straddle_payload("nifty", EXPIRY, now=self.at(16, 0))
        self.assertEqual(len(payload["series"]["times"]), 7)

    def test_live_point_extends_the_minutes_and_brings_its_own_table(self):
        live = straddle.point(int(self.at(9, 21).timestamp()), STRIKES, prices_around(25550), 25552,
                              {(25550.0, "CE"): 7.0}, {(25550.0, "CE"): 40.0, (25550.0, "PE"): 41.0})
        live["table"] = [{"strike": 25550.0, "atm": True}]
        with patch("backend.straddle.live_point", return_value=live):
            payload = straddle.straddle_payload("nifty", EXPIRY, now=self.at(9, 21))
        self.assertTrue(payload["live"])
        self.assertEqual((payload["series"]["atm"][-1], payload["series"]["vwap"][-1], payload["series"]["ceOi"][-1]), (25550.0, 81.0, 7.0))
        self.assertEqual(payload["table"], [{"strike": 25550.0, "atm": True}])
        self.assertNotIn("table", payload["current"])

    def test_the_closing_window_follows_the_new_fno_close_and_expiry_day(self):
        friday, expiry = dt.date(2026, 12, 11), dt.date(2026, 12, 15)
        window = straddle.close_window(friday, expiry)
        self.assertEqual(dt.datetime.fromtimestamp(window["from"], MARKET_TZ).time(), dt.time(15, 15))
        self.assertEqual(dt.datetime.fromtimestamp(window["to"], MARKET_TZ).time(), dt.time(15, 45))
        on_expiry = straddle.close_window(expiry, expiry)
        self.assertEqual(dt.datetime.fromtimestamp(on_expiry["to"], MARKET_TZ).time(), dt.time(15, 30))


def option_frame(name="NIFTY", expiries=(EXPIRY, dt.date(2026, 12, 1), dt.date(2026, 12, 8), dt.date(2026, 12, 29)), exchange="NFO"):
    rows = [{"name": name, "expiry": pd.Timestamp(expiry), "strike": strike, "exchange": exchange, "instrument_type": kind,
             "tradingsymbol": f"{name}{expiry:%y%m%d}{int(strike)}{kind}", "lot_size": 65}
            for expiry in expiries for strike in STRIKES for kind in ("CE", "PE")]
    return pd.DataFrame(rows)


class RecorderTests(TestCase):
    def setUp(self):
        prices = prices_around(25600)

        class Client:
            calls = []

            def quote(self, *names):
                self.calls.append(len(names))
                quotes = {}
                for name in names:
                    if name == SPOT_KEYS["nifty"]:
                        quotes[name] = {"last_price": 25602.5, "ohlc": {"close": 25500.0}}
                    elif name == straddle_recorder.VIX_KEY:
                        quotes[name] = {"last_price": 14.2}
                    elif name.startswith("NFO:NIFTY"):
                        symbol = name.split(":", 1)[1]
                        strike, kind = float(symbol[11:-2]), symbol[-2:]
                        quotes[name] = {"last_price": prices[(strike, kind)], "oi": 500, "average_price": prices[(strike, kind)] + 1}
                return quotes
        self.client = Client()
        self.frame = option_frame()

    def record(self, moment):
        with patch("backend.straddle_recorder.catalogue", return_value=self.frame), \
                patch("backend.straddle_recorder.paced_broker_call", lambda cache_id, call: call()):
            return straddle_recorder.record_straddles(now=moment, client=self.client)

    def test_each_minute_saves_three_expiries_and_the_watch_strip(self):
        moment = dt.datetime(2026, 11, 20, 10, 31, 50, tzinfo=MARKET_TZ)
        self.assertEqual(self.record(moment), 3)
        rows = list(StraddleMinute.objects.order_by("expiry"))
        self.assertEqual([row.expiry for row in rows], [EXPIRY, dt.date(2026, 12, 1), dt.date(2026, 12, 8)])
        first = rows[0]
        self.assertEqual((first.minute, first.atm, first.spot, first.spot_close, first.vix), (dt.datetime(2026, 11, 20, 10, 31), 25600.0, 25602.5, 25500.0, 14.2))
        self.assertEqual((first.ce, first.pe, first.ce_oi, first.ce_avg + first.pe_avg), (40.0, 40.0, 500, 82.0))
        self.assertEqual(first.lines["ATM"], [25600.0, 40.0, 25600.0, 40.0, 80.0])
        watch = cache.get(straddle_recorder.WATCH_KEY)
        self.assertEqual(list(watch["indices"]), ["nifty"])
        entry = watch["indices"]["nifty"]
        self.assertEqual((entry["expiry"], entry["straddle"], entry["change"], entry["changePct"], entry["pctOfSpot"]),
                         ("2026-11-24", 80.0, 102.5, 0.4, round(80 / 25602.5 * 100, 2)))
        # Spot and VIX first, then every chosen strike in one batch; a rerun in the same minute updates the rows.
        self.assertEqual(self.client.calls[0], len(SPOT_KEYS) + 1)
        self.assertEqual(self.record(moment), 3)
        self.assertEqual(StraddleMinute.objects.count(), 3)

    def test_quote_requests_stay_short_enough_for_zerodha(self):
        # 684 names is a normal minute. Zerodha answers "400 Bad request" when 500 long option names go in one request.
        names = [f"NFO:MIDCPNIFTY26DEC{13000 + i}CE" for i in range(684)]
        client = type("Client", (), {"sizes": [], "quote": lambda self, *batch: self.sizes.append(len(batch)) or dict.fromkeys(batch, {})})()
        with patch("backend.straddle_recorder.paced_broker_call", lambda cache_id, call: call()):
            found = straddle_recorder.quote(client, names)
        self.assertEqual(len(found), 684)
        self.assertEqual(sum(client.sizes), 684)
        self.assertLessEqual(max(client.sizes), 400)

    def test_nothing_is_recorded_outside_the_fno_session(self):
        self.assertEqual(self.record(dt.datetime(2026, 11, 20, 16, 1, tzinfo=MARKET_TZ)), 0)
        self.assertEqual(self.record(dt.datetime(2026, 11, 20, 9, 14, tzinfo=MARKET_TZ)), 0)
        self.assertFalse(StraddleMinute.objects.exists())


class WatchAndExpiryTests(TestCase):
    def setUp(self):
        StraddleMinute.objects.bulk_create(minute_rows(DAY, 3))

    def test_the_watch_strip_reads_the_recorder_and_falls_back_to_the_database(self):
        now = dt.datetime.combine(DAY, dt.time(16, 0), tzinfo=MARKET_TZ)
        recorded = straddle.watch_payload(now)
        self.assertEqual([entry["index"] for entry in recorded["indices"]], ["nifty"])
        entry = recorded["indices"][0]
        self.assertEqual((entry["straddle"], entry["dte"], entry["spot"], entry["changePct"]), (198.0, 4, 25492.0, 0.36))
        cache.set(straddle_recorder.WATCH_KEY, {"at": 1, "vix": 12.0, "indices": {
            "sensex": {"index": "sensex", "expiry": "2026-11-26", "straddle": 300.0},
            "nifty": {"index": "nifty", "expiry": "2026-11-24", "straddle": 90.0}}})
        live = straddle.watch_payload(now)
        self.assertEqual([(entry["index"], entry["dte"]) for entry in live["indices"]], [("nifty", 4), ("sensex", 6)])
        self.assertEqual(live["vix"], 12.0)

    def test_three_expiries_are_offered(self):
        with patch("backend.straddle.catalogue", return_value=option_frame()):
            result = straddle.straddle_expiries("nifty", today=DAY)
        self.assertEqual(result["expiries"], ["2026-11-24", "2026-12-01", "2026-12-08"])
        self.assertEqual(result["recorded"], ["2026-11-24"])


class StrikeTableTests(SimpleTestCase):
    def test_the_table_flags_atm_and_the_cheapest_straddle(self):
        prices = {(25450.0, "CE"): 90.0, (25450.0, "PE"): 30.0, (25500.0, "CE"): 60.0, (25500.0, "PE"): 55.0,
                  (25550.0, "CE"): 35.0, (25550.0, "PE"): 90.0}
        table = straddle.strike_table([25450.0, 25500.0, 25550.0], prices, {(25500.0, "PE"): 9.0}, 25500.0)
        self.assertEqual([(row["strike"], row["straddle"], row["atm"], row["lowest"]) for row in table],
                         [(25450.0, 120.0, False, False), (25500.0, 115.0, True, True), (25550.0, 125.0, False, False)])
        self.assertEqual(table[1]["peOi"], 9.0)
        self.assertEqual(straddle.strike_table([25450.0], prices, {}, 25500.0), [])
