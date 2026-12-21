"""Instructions v1.0, B10: the NSE charge rates in force on 21 Dec 2026, each checked on an official page.

The exchange line is NSE's transaction charge plus the NSE IPFT contribution, which is what a trading member pays NSE per crore:
cash 307, futures 183, options 3,553 (premium). NSE/FA/73061 moved part of IPFT into the transaction charge from 1 Mar 2026
"ensuring no impact in the overall outflow", so the total is unchanged. Later changes are new rows with their own start date."""
import datetime as dt
from decimal import Decimal

from django.db import migrations

NSE_LEVIES = "https://www.nseindia.com/static/invest/first-time-investor-sebi-turnover-fees-stt-other-levies"
NSE_TXN = "https://nsearchives.nseindia.com/content/circulars/FA73061.pdf"
STT_NOTE = "Finance Act 2026; NSE circular NSE/FATAX/73524 (31 Mar 2026)."
TXN_NOTE = "Transaction charge plus NSE IPFT; split revised 1 Mar 2026, total unchanged (NSE/FA/73061)."

APR_2026, MAR_2026, JUL_2020, APR_2021, JUL_2017 = (dt.date(2026, 4, 1), dt.date(2026, 3, 1), dt.date(2020, 7, 1),
                                                   dt.date(2021, 4, 1), dt.date(2017, 7, 1))
GST_BASIS = "% of brokerage + exchange charge + SEBI fee"
ROWS = [
    # segment, charge, rate, basis, start, source, note
    ("eqi", "stt_buy", "0", "% of buy value (no STT on intraday buys)", APR_2026, NSE_LEVIES, STT_NOTE),
    ("eqi", "stt_sell", "0.025", "% of sell value", APR_2026, NSE_LEVIES, STT_NOTE),
    ("eqd", "stt_buy", "0.1", "% of buy value", APR_2026, NSE_LEVIES, STT_NOTE),
    ("eqd", "stt_sell", "0.1", "% of sell value", APR_2026, NSE_LEVIES, STT_NOTE),
    ("fut", "stt_buy", "0", "% of buy value (no STT on buys)", APR_2026, NSE_LEVIES, STT_NOTE),
    ("fut", "stt_sell", "0.05", "% of sell value", APR_2026, NSE_LEVIES, STT_NOTE + " Was 0.02%."),
    ("opt", "stt_buy", "0", "% of buy premium (none; exercised options pay 0.15% of intrinsic value)", APR_2026, NSE_LEVIES, STT_NOTE),
    ("opt", "stt_sell", "0.15", "% of sell premium", APR_2026, NSE_LEVIES, STT_NOTE + " Was 0.10%."),
    ("eqi", "exchange", "0.00307", "% of turnover (buy + sell)", MAR_2026, NSE_TXN, TXN_NOTE),
    ("eqd", "exchange", "0.00307", "% of turnover (buy + sell)", MAR_2026, NSE_TXN, TXN_NOTE),
    ("fut", "exchange", "0.00183", "% of turnover (buy + sell)", MAR_2026, NSE_TXN, TXN_NOTE),
    ("opt", "exchange", "0.03553", "% of premium turnover (buy + sell)", MAR_2026, NSE_TXN, TXN_NOTE),
    ("eqi", "stamp", "0.003", "% of buy value", JUL_2020, NSE_LEVIES, "Indian Stamp Act, uniform rates from 1 Jul 2020."),
    ("eqd", "stamp", "0.015", "% of buy value", JUL_2020, NSE_LEVIES, "Indian Stamp Act, uniform rates from 1 Jul 2020."),
    ("fut", "stamp", "0.002", "% of buy value", JUL_2020, NSE_LEVIES, "Indian Stamp Act, uniform rates from 1 Jul 2020."),
    ("opt", "stamp", "0.003", "% of buy premium", JUL_2020, NSE_LEVIES, "Indian Stamp Act, uniform rates from 1 Jul 2020."),
] + [(segment, "sebi", "10", "₹ per crore of turnover", APR_2021, NSE_LEVIES, "SEBI turnover fee (0.0001%).")
     for segment in ("eqi", "eqd", "fut", "opt")] \
  + [(segment, "gst", "18", GST_BASIS, JUL_2017, NSE_LEVIES, "Not charged on STT or stamp duty.")
     for segment in ("eqi", "eqd", "fut", "opt")]


def seed(apps, schema_editor):
    ChargeRate = apps.get_model("backend", "ChargeRate")
    for segment, charge, rate, basis, start, source, note in ROWS:
        ChargeRate.objects.get_or_create(exchange="NSE", segment=segment, charge=charge, start_date=start,
                                         defaults={"rate": Decimal(rate), "basis": basis, "source_url": source, "note": note})


def unseed(apps, schema_editor):
    apps.get_model("backend", "ChargeRate").objects.filter(exchange="NSE", source_url__in=[NSE_LEVIES, NSE_TXN]).delete()


class Migration(migrations.Migration):
    dependencies = [("backend", "0039_charge_rates")]
    operations = [migrations.RunPython(seed, unseed)]
