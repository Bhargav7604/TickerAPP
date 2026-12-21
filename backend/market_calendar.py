"""Instructions v1.0, B12: NSE, BSE and MCX holidays and sessions in one place, for every market-open check on the server.

Checked against the exchange circulars (see HOLIDAY_SOURCES). frontend/gui/src/holidayData.js carries the same list for the
Holidays page; test_market_calendar keeps the two identical. Update both each December when the next year is published.

kind: "trading" (exchanges shut), "settlement" (markets trade, settlement waits a day) or "special" (an extra session).
equity (NSE, BSE, NFO, BFO): "closed", "open" or (start, end) of a special session.
mcx: "closed", "evening" (from 17:00), "open" or (start, end).
"""
import datetime as dt

from .market_hours import CASH_CLOSE, OPEN, fno_close

HOLIDAYS = [
    ("2026-01-15", "Municipal Corporation Election", "trading", "closed", "evening"),
    ("2026-01-26", "Republic Day", "trading", "closed", "closed"),
    ("2026-02-01", "Union Budget session", "special", ("09:15", "15:30"), ("09:00", "17:00")),
    ("2026-02-19", "Chhatrapati Shivaji Maharaj Jayanti", "settlement", "open", "open"),
    ("2026-03-03", "Holi", "trading", "closed", "evening"),
    ("2026-03-19", "Gudi Padwa", "settlement", "open", "open"),
    ("2026-03-26", "Ram Navami", "trading", "closed", "evening"),
    ("2026-03-31", "Mahavir Jayanti", "trading", "closed", "evening"),
    ("2026-04-01", "Annual Bank Closing", "settlement", "open", "open"),
    ("2026-04-03", "Good Friday", "trading", "closed", "closed"),
    ("2026-04-14", "Dr. Baba Saheb Ambedkar Jayanti", "trading", "closed", "evening"),
    ("2026-05-01", "Maharashtra Day", "trading", "closed", "evening"),
    ("2026-05-28", "Bakri Id (Eid-ul-Adha)", "trading", "closed", "evening"),
    ("2026-06-26", "Muharram", "trading", "closed", "evening"),
    ("2026-08-26", "Id-E-Milad", "settlement", "open", "open"),
    ("2026-09-14", "Ganesh Chaturthi", "trading", "closed", "evening"),
    ("2026-10-02", "Mahatma Gandhi Jayanti", "trading", "closed", "closed"),
    ("2026-10-20", "Dussehra", "trading", "closed", "evening"),
    ("2026-11-08", "Diwali Laxmi Pujan (Muhurat trading)", "special", ("14:20", "15:30"), ("14:20", "15:30")),
    ("2026-11-10", "Diwali Balipratipada", "trading", "closed", "evening"),
    ("2026-11-24", "Guru Nanak Jayanti", "trading", "closed", "evening"),
    ("2026-12-25", "Christmas", "trading", "closed", "closed"),
]
BY_DATE = {row[0]: {"date": row[0], "name": row[1], "kind": row[2], "equity": row[3], "mcx": row[4]} for row in HOLIDAYS}
HOLIDAY_SOURCES = []
MCX_OPEN = dt.time(9, 0)
MCX_EVENING = dt.time(17, 0)


def _time(text):
    return dt.time(int(text[:2]), int(text[3:5]))


def holiday(day):
    return BY_DATE.get(day.isoformat())


def equity_session(day, derivatives=False):
    """(open, close) of the equity market on `day`, or None when it does not trade (weekend or holiday)."""
    row = holiday(day)
    status = row["equity"] if row else ("open" if day.weekday() < 5 else "closed")
    if status == "closed":
        return None
    if isinstance(status, tuple):
        return _time(status[0]), _time(status[1])
    return OPEN, fno_close(day) if derivatives else CASH_CLOSE


def mcx_trading_day(day):
    row = holiday(day)
    status = row["mcx"] if row else ("open" if day.weekday() < 5 else "closed")
    return status != "closed"


def is_trading_day(day, segment="equity"):
    return mcx_trading_day(day) if segment == "mcx" else equity_session(day) is not None


def previous_trading_day(day, segment="equity"):
    """The last trading day strictly before `day`, skipping weekends and holidays."""
    day -= dt.timedelta(days=1)
    while not is_trading_day(day, segment):
        day -= dt.timedelta(days=1)
    return day


def last_completed_session(now):
    """The last equity trading day whose cash session has closed by `now` (IST): today after the close, else the one before."""
    today = now.date()
    session = equity_session(today)
    if session and now.time() >= session[1]:
        return today
    return previous_trading_day(today)


def equity_open(moment, derivatives=True):
    """True during the equity session of a trading day (F&O hours by default), through the last second of the closing minute."""
    session = equity_session(moment.date(), derivatives)
    return bool(session) and session[0] <= moment.time() <= dt.time(session[1].hour, session[1].minute, 59)


def public_holidays():
    """The list as the Holidays page and the board expect it."""
    return [{**row, "equity": list(row["equity"]) if isinstance(row["equity"], tuple) else row["equity"],
             "mcx": list(row["mcx"]) if isinstance(row["mcx"], tuple) else row["mcx"]} for row in BY_DATE.values()]
