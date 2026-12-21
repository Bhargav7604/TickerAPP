"""Instructions v1.0, B7: the three PCRs, always for one selected expiry and with the time they were measured.

    PCR (all strikes)   total put OI ÷ total call OI, every listed strike
    PCR (ATM ±2)        put OI ÷ call OI for the ATM strike and two strikes on each side
    PCR (change in OI)  change in put OI ÷ change in call OI (against the previous trading day's last record of the
                        same expiry); "Not available" when either change is zero or negative

All three come from one saved whole-chain record (OptionChainTotal), so every page shows the same numbers.
"""
import datetime as dt

from .market_contracts import MARKET_TZ
from .dates import date_text

NOT_AVAILABLE = "Not available"
LABELS = {"all": "PCR (all strikes)", "atm": "PCR (ATM ±2)", "change": "PCR (change in OI)"}
ATM_EACH_SIDE = 2


def _ratio(numerator, denominator):
    return round(numerator / denominator, 2) if denominator and denominator > 0 else None


def chain_totals(listed, quotes, spot):
    """Whole-chain totals from {name: (strike, "CE"|"PE")} (every listed contract of one expiry) and {name: oi}."""
    oi = {"CE": 0.0, "PE": 0.0}
    count = {"CE": 0, "PE": 0}
    quoted = {"CE": 0, "PE": 0}
    by_strike = {}
    for name, (strike, option_type) in listed.items():
        count[option_type] += 1
        value = quotes.get(name)
        if value is None:
            continue
        quoted[option_type] += 1
        oi[option_type] += value
        by_strike.setdefault(strike, {})[option_type] = value
    strikes = sorted({strike for strike, _ in listed.values()})
    atm = min(strikes, key=lambda strike: abs(strike - spot)) if strikes and spot else None
    atm_call = atm_put = None
    if atm is not None:
        position = strikes.index(atm)
        near = strikes[max(0, position - ATM_EACH_SIDE):position + ATM_EACH_SIDE + 1]
        if all("CE" in by_strike.get(strike, {}) and "PE" in by_strike.get(strike, {}) for strike in near):
            atm_call = sum(by_strike[strike]["CE"] for strike in near)
            atm_put = sum(by_strike[strike]["PE"] for strike in near)
    return {"call_oi": oi["CE"], "put_oi": oi["PE"], "call_listed": count["CE"], "put_listed": count["PE"],
            "call_quoted": quoted["CE"], "put_quoted": quoted["PE"], "atm_strike": atm, "atm_call_oi": atm_call, "atm_put_oi": atm_put}


def previous_close(index_key, expiry, day):
    """The last record of the same expiry before `day`: the previous trading day's closing totals."""
    from .models import OptionChainTotal
    return (OptionChainTotal.objects.filter(index_key=index_key, expiry=expiry, bucket_time__lt=dt.datetime.combine(day, dt.time.min))
            .order_by("-bucket_time").first())


def values(total, previous):
    """{"all", "atm", "change"} as numbers or None (shown as "Not available")."""
    if total is None:
        return {"all": None, "atm": None, "change": None}
    change = None
    if total.complete and previous is not None and previous.complete:
        put, call = total.put_oi - previous.put_oi, total.call_oi - previous.call_oi
        change = _ratio(put, call) if put > 0 and call > 0 else None
    return {"all": _ratio(total.put_oi, total.call_oi) if total.complete else None,
            "atm": _ratio(total.atm_put_oi, total.atm_call_oi) if total.atm_call_oi is not None else None,
            "change": change}


def epoch(naive_ist):
    return int(naive_ist.replace(tzinfo=MARKET_TZ).timestamp())


def reading_set(index_key, expiry, at=None):
    """What a page shows: the expiry, the time of the record and the three named PCRs."""
    from .models import OptionChainTotal
    if expiry is None:
        return None
    rows = OptionChainTotal.objects.filter(index_key=index_key, expiry=expiry)
    if at is not None:
        rows = rows.filter(bucket_time__lte=at)
    total = rows.order_by("-bucket_time").first()
    previous = previous_close(index_key, expiry, total.bucket_time.date()) if total else None
    found = values(total, previous)
    return {"expiry": expiry.isoformat(), "expiryText": date_text(expiry),
            "time": epoch(total.bucket_time) if total else None, "clock": f"{total.bucket_time:%H:%M}" if total else None,
            "items": [{"key": key, "label": label, "value": found[key], "text": f"{found[key]:.2f}" if found[key] is not None else NOT_AVAILABLE}
                      for key, label in LABELS.items()]}


def change_by_bucket(index_key, expiry, day):
    """{bucket_time: PCR (change in OI) or None} for one day, for the OI trend table."""
    from .models import OptionChainTotal
    start = dt.datetime.combine(day, dt.time.min)
    previous = previous_close(index_key, expiry, day)
    rows = OptionChainTotal.objects.filter(index_key=index_key, expiry=expiry, bucket_time__gte=start, bucket_time__lt=start + dt.timedelta(days=1))
    return {row.bucket_time.replace(tzinfo=None): values(row, previous)["change"] for row in rows}


def nearest_expiry(index_key, today):
    from .models import OptionChainTotal
    return (OptionChainTotal.objects.filter(index_key=index_key, expiry__gte=today).order_by("expiry")
            .values_list("expiry", flat=True).first())
