"""Instructions v1.0, B10: one editable table of charge rates, each with a start date and source; the API serves those in force."""
import datetime as dt
import json
from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase

from .charges import rates_in_force
from .models import ChargeRate, User

SOURCE = "https://example.test/circular"
CHARGES = {"stt_buy": "0", "stt_sell": "0.0625", "exchange": "0.00173", "stamp": "0.002", "sebi": "10", "gst": "18"}


def add(segment, charge, rate, start, exchange="TEST"):
    return ChargeRate.objects.create(exchange=exchange, segment=segment, charge=charge, rate=Decimal(rate), basis="% of sell value",
                                     start_date=start, source_url=SOURCE)


class RatesInForceTests(TestCase):
    def setUp(self):
        for charge, rate in CHARGES.items():
            add("fut", charge, rate, dt.date(2025, 4, 1))
        add("fut", "stt_sell", "0.05", dt.date(2026, 4, 1))   # a new rate is a new row with its start date

    def test_each_charge_uses_the_latest_row_started_on_or_before_the_day(self):
        self.assertEqual(rates_in_force(dt.date(2026, 3, 31), "TEST")["fut"]["rates"]["sttSell"], 0.0625)
        april = rates_in_force(dt.date(2026, 4, 1), "TEST")["fut"]
        self.assertEqual(april["rates"], {"sttBuy": 0, "sttSell": 0.05, "exch": 0.00173, "stamp": 0.002, "sebi": 10, "gst": 18})
        stt = next(item for item in april["sources"] if item["charge"] == "STT on sell")
        self.assertEqual((stt["from"], stt["source"], stt["basis"]), ("2026-04-01", SOURCE, "% of sell value"))

    def test_a_segment_missing_a_charge_is_left_out_rather_than_calculated_on_part_of_the_rates(self):
        add("opt", "stt_sell", "0.15", dt.date(2026, 4, 1))
        self.assertNotIn("opt", rates_in_force(dt.date(2026, 11, 14), "TEST"))
        self.assertEqual(rates_in_force(dt.date(2025, 3, 31), "TEST"), {})


class SeededRatesTests(TestCase):
    def test_the_seeded_nse_rates_match_the_official_pages(self):
        rates = rates_in_force(dt.date(2026, 12, 21))
        self.assertEqual(list(rates), ["eqi", "eqd", "fut", "opt"])
        self.assertEqual(rates["fut"]["rates"], {"sttBuy": 0, "sttSell": 0.05, "exch": 0.00183, "stamp": 0.002, "sebi": 10, "gst": 18})
        self.assertEqual(rates["opt"]["rates"], {"sttBuy": 0, "sttSell": 0.15, "exch": 0.03553, "stamp": 0.003, "sebi": 10, "gst": 18})
        self.assertEqual((rates["eqd"]["rates"]["sttBuy"], rates["eqi"]["rates"]["sttSell"], rates["eqi"]["rates"]["exch"]), (0.1, 0.025, 0.00307))
        self.assertTrue(all(item["source"].startswith("https://") for segment in rates.values() for item in segment["sources"]))


class ChargesEndpointTests(TestCase):
    def setUp(self):
        user = User(username="charges-test")
        user.set_password("local-test-password")
        user.save()
        response = self.client.post("/api/login/", json.dumps({"username": user.username, "password": "local-test-password"}),
                                    content_type="application/json")
        self.headers = {"HTTP_AUTHORIZATION": "jwt-token " + response.json()["jwtToken"]}

    def test_needs_login_and_serves_the_nse_rates_in_force(self):
        self.assertEqual(self.client.get("/api/charges/").status_code, 400)
        ChargeRate.objects.all().delete()
        for charge, rate in CHARGES.items():
            add("fut", charge, rate, dt.date(2026, 4, 1), exchange="NSE")
        with patch("backend.charges.dt") as clock:
            clock.datetime.now.return_value = dt.datetime(2026, 12, 21, 10, 0)
            data = self.client.get("/api/charges/", **self.headers).json()
        self.assertEqual((data["type"], data["asOf"], list(data["segments"])), ("success", "2026-12-21", ["fut"]))

    def test_an_empty_table_says_so_instead_of_using_rates_from_code(self):
        ChargeRate.objects.all().delete()
        response = self.client.get("/api/charges/", **self.headers)
        self.assertEqual(response.status_code, 503)
        self.assertIn("Add them in admin under Charge rates", response.json()["message"])
