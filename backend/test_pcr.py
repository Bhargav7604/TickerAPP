"""Instructions v1.0, B7: all three PCRs recalculated by hand from one saved option chain."""
import datetime as dt
from unittest.mock import patch

from django.test import TestCase

from . import pcr
from .models import OptionChainTotal

EXPIRY = dt.date(2026, 12, 29)
STRIKES = [25900, 25950, 26000, 26050, 26100, 26150, 26200]
CALLS = [100, 200, 300, 400, 500, 600, 700]   # total 2,800; ATM 26,050 ±2 (25,950-26,150): 2,000
PUTS = [900, 800, 700, 600, 300, 200, 100]    # total 3,600; ATM ±2: 2,600


def saved_chain(bucket, calls=CALLS, puts=PUTS, missing=()):
    listed, quotes = {}, {}
    for strike, call, put in zip(STRIKES, calls, puts):
        for option_type, oi in (("CE", call), ("PE", put)):
            name = f"NFO:NIFTY26DEC{strike}{option_type}"
            listed[name] = (float(strike), option_type)
            if name not in missing:
                quotes[name] = float(oi)
    return OptionChainTotal.objects.create(index_key="nifty", expiry=EXPIRY, bucket_time=bucket, underlying=26040,
                                           **pcr.chain_totals(listed, quotes, 26040))


def texts(reading):
    return {item["label"]: item["text"] for item in reading["items"]}


class NamedPcrTests(TestCase):
    def setUp(self):
        # The previous trading day's last record of the same expiry: calls 2,400, puts 3,000.
        OptionChainTotal.objects.create(index_key="nifty", expiry=EXPIRY, bucket_time=dt.datetime(2026, 12, 18, 15, 27), call_oi=2400,
                                        put_oi=3000, call_listed=7, put_listed=7, call_quoted=7, put_quoted=7)

    def test_all_three_by_hand_from_one_saved_chain(self):
        saved = saved_chain(dt.datetime(2026, 12, 21, 11, 3))
        self.assertEqual((saved.call_oi, saved.put_oi, saved.atm_strike, saved.atm_call_oi, saved.atm_put_oi), (2800, 3600, 26050, 2000, 2600))
        reading = pcr.reading_set("nifty", EXPIRY)
        self.assertEqual(texts(reading), {
            "PCR (all strikes)": "1.29",    # 3,600 ÷ 2,800
            "PCR (ATM ±2)": "1.30",         # 2,600 ÷ 2,000
            "PCR (change in OI)": "1.50",   # (3,600 − 3,000) ÷ (2,800 − 2,400) = 600 ÷ 400
        })
        self.assertEqual((reading["expiryText"], reading["clock"]), ("29 Dec 2026", "11:03"))

    def test_change_in_oi_is_not_available_when_either_change_is_zero_or_negative(self):
        saved_chain(dt.datetime(2026, 12, 21, 11, 3), puts=[900, 800, 700, 600, 300, 200, -700])   # puts total 2,800: change −200
        self.assertEqual(texts(pcr.reading_set("nifty", EXPIRY))["PCR (change in OI)"], "Not available")
        saved_chain(dt.datetime(2026, 12, 21, 11, 6), calls=[100, 200, 300, 400, 500, 600, 300])   # calls total 2,400: change 0
        self.assertEqual(texts(pcr.reading_set("nifty", EXPIRY))["PCR (change in OI)"], "Not available")

    def test_a_chain_with_a_missing_quote_is_not_called_all_strikes(self):
        saved_chain(dt.datetime(2026, 12, 21, 11, 3), missing={"NFO:NIFTY26DEC26200CE"})
        found = texts(pcr.reading_set("nifty", EXPIRY))
        self.assertEqual((found["PCR (all strikes)"], found["PCR (change in OI)"]), ("Not available", "Not available"))
        self.assertEqual(found["PCR (ATM ±2)"], "1.30")

    def test_home_reads_the_same_record_as_the_option_chain(self):
        from .board_tracker import BoardTracker
        saved_chain(dt.datetime(2026, 12, 21, 11, 3))
        tracker = BoardTracker.__new__(BoardTracker)
        with patch("backend.board_tracker.dt") as clock:
            clock.datetime.now.return_value = dt.datetime(2026, 12, 21, 11, 4)
            extras = tracker.minute_extras()
        self.assertEqual(extras["pcrs"], pcr.reading_set("nifty", EXPIRY))
        self.assertEqual(extras["pcr"], 1.29)
