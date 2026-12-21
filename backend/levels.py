"""Instructions v1.0, B4 and B5: daily levels from one completed session's spot high, low and close.

After each close the market worker saves every index's spot H, L and C (DailyLevel). Pages use the last completed trading
day, skipping weekends and holidays (market_calendar). One formula set, below; if L <= C <= H is false the page shows
"Levels not available" and the developer gets an admin notice.
"""
import datetime as dt
import math

from . import sources
from .logger import log
from .market_calendar import last_completed_session, previous_trading_day
from .market_contracts import MARKET_TZ

NOT_AVAILABLE = "Levels not available"
SOURCE = sources.DAY_CANDLE
SAVE_FROM = dt.time(15, 40)    # the index close is final a few minutes after 15:30
SAVE_UNTIL = dt.time(16, 30)   # today's row is refreshed until then, then kept
RESISTANCES = ("R3", "R2", "R1")
SUPPORTS = ("S3", "S2", "S1")


def _finite(value):
    return isinstance(value, (int, float)) and math.isfinite(value)


def levels(high, low, close):
    """Pivot, R1-R3, S1-S3, CPR and Camarilla H3/L3/H4/L4 by the file's formulas, or None unless L <= C <= H."""
    if not all(_finite(value) for value in (high, low, close)) or not low <= close <= high:
        return None
    pivot = (high + low + close) / 3
    spread = high - low
    middle = (high + low) / 2
    return {
        "P": pivot,
        "R1": 2 * pivot - low, "S1": 2 * pivot - high,
        "R2": pivot + spread, "S2": pivot - spread,
        "R3": high + 2 * (pivot - low), "S3": low - 2 * (high - pivot),
        "BC": min(middle, 2 * pivot - middle), "TC": max(middle, 2 * pivot - middle),   # CPR lines (H+L)/2 and 2P-(H+L)/2
        "H3": close + spread * 1.1 / 4, "L3": close - spread * 1.1 / 4,
        "H4": close + spread * 1.1 / 2, "L4": close - spread * 1.1 / 2,
    }


def rounded(values):
    return {name: round(value, 2) for name, value in values.items()} if values else None


def level_label(price, values):
    """B5: the highest resistance crossed or the lowest support broken, else "Between S1 and R1"."""
    if not values or not _finite(price):
        return None
    for name in RESISTANCES:
        if price > values[name]:
            return f"Above {name}"
    for name in SUPPORTS:
        if price < values[name]:
            return f"Below {name}"
    return "Between S1 and R1"


def notify(kind, key, message, day=None):
    """One admin notice per problem and day; never breaks the caller."""
    from .models import AdminNotice
    try:
        AdminNotice.objects.get_or_create(kind=kind, key=key[:120], date=day or dt.datetime.now(MARKET_TZ).date(),
                                          defaults={"message": message})
    except Exception as exc:
        log(f"Admin notice not saved ({type(exc).__name__}: {exc}): {message}", "ERROR")


def checked(instrument, day, high, low, close):
    """levels() for one instrument and day; a failed L <= C <= H check also raises an admin notice."""
    values = levels(high, low, close)
    if values is None and all(_finite(value) for value in (high, low, close)):
        notify("levels", f"{instrument}:{day}", f"{instrument} {day}: high {high}, low {low}, close {close} fail L <= C <= H. "
                                                f"Pages show \"{NOT_AVAILABLE}\".", day)
    return values


def levels_day(now, saved=lambda day: True):
    """The completed session whose levels apply now: today's once its close is saved, else the trading day before."""
    day = last_completed_session(now)
    if day == now.date() and not saved(day):
        day = previous_trading_day(day)
    return day


def saved_levels(instruments, now=None, session=None):
    """{instrument: {"date", "high", "low", "close", "levels", "message"}} from DailyLevel: the last completed trading day
    before the session shown (`session`), or, with no session, the last completed one by `now`."""
    from .models import DailyLevel
    now = now or dt.datetime.now(MARKET_TZ)
    result = {}
    if session is not None:
        days = {name: previous_trading_day(session) for name in instruments}
    else:
        today_rows = set(DailyLevel.objects.filter(instrument__in=instruments, date=now.date()).values_list("instrument", flat=True))
        days = {name: levels_day(now, lambda day, name=name: name in today_rows) for name in instruments}
    rows = {(row.instrument, row.date): row for row in DailyLevel.objects.filter(instrument__in=instruments, date__in=set(days.values()))}
    for name, day in days.items():
        row = rows.get((name, day))
        values = checked(name, day, row.high, row.low, row.close) if row else None
        result[name] = {"date": day.isoformat(), "high": row.high if row else None, "low": row.low if row else None,
                        "close": row.close if row else None, "levels": rounded(values), "message": "" if values else NOT_AVAILABLE}
    return result


def save_daily_levels(client=None, now=None, indices=None):
    """Save each index's spot H, L and C for the last completed session (and the one before, when missing)."""
    from .board_universe import BOARD_INDICES, universe
    from .equity import broker
    from .models import DailyLevel
    now = now or dt.datetime.now(MARKET_TZ)
    today = now.date()
    if client is None:
        client, _ = broker()
    if client is None:
        return 0
    days = {previous_trading_day(today), last_completed_session(now)}
    if today in days and now.time() < SAVE_FROM:
        days.discard(today)
    if indices is None:
        indices = [(f"{BOARD_INDICES[index['key']][0]}:{index['name']}", index["token"]) for index in universe(now)[1]]
    saved = 0
    for instrument, token in indices:
        wanted = sorted(day for day in days if day == today and now.time() <= SAVE_UNTIL
                        or not DailyLevel.objects.filter(instrument=instrument, date=day).exists())
        if not wanted:
            continue
        try:
            candles = client.historical_data(token, wanted[0] - dt.timedelta(days=7), wanted[-1], "day")
        except Exception as exc:
            log(f"Daily levels: {instrument} day candles unavailable ({type(exc).__name__}: {exc}).", "ERROR")
            continue
        by_day = {(candle["date"].date() if hasattr(candle["date"], "date") else candle["date"]): candle for candle in candles or []}
        for day in wanted:
            candle = by_day.get(day)
            if candle is None:
                continue
            DailyLevel.objects.update_or_create(instrument=instrument, date=day, defaults={
                "open": float(candle["open"]) if candle.get("open") is not None else None,
                "high": float(candle["high"]), "low": float(candle["low"]), "close": float(candle["close"]), "source": SOURCE})
            checked(instrument, day, float(candle["high"]), float(candle["low"]), float(candle["close"]))
            saved += 1
    return saved
