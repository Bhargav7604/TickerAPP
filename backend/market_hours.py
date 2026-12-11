"""Indian market session times in one place.

From 7 December 2026 (NSE circulars of 6 November 2026):
- equity cash: continuous trading 09:15-15:30, then the closing auction for F&O stocks 15:30-15:40 (matching done by
  15:45) and the post-closing session 15:50-16:00 at the official closing price;
- equity derivatives (stock and index F&O): 09:15-15:45, except contracts expiring that day, which stop at 15:30.
Before that date derivatives closed at 15:30 with cash.
"""
import datetime as dt

OPEN = dt.time(9, 15)
CASH_CLOSE = dt.time(15, 30)
CLOSING_AUCTION = (dt.time(15, 30), dt.time(15, 40))
POST_CLOSE_SESSION = (dt.time(15, 50), dt.time(16, 0))
FNO_CLOSE = dt.time(15, 45)
EXPIRING_CONTRACT_CLOSE = dt.time(15, 30)
FNO_EXTENDED_FROM = dt.date(2026, 12, 7)


def fno_close(day):
    """When equity derivatives stop trading on `day` (contracts expiring that day stop at EXPIRING_CONTRACT_CLOSE)."""
    return FNO_CLOSE if day >= FNO_EXTENDED_FROM else CASH_CLOSE


def fno_close_minutes(day):
    close = fno_close(day)
    return close.hour * 60 + close.minute


def is_fno_session(moment):
    """True on a weekday between the open and the derivatives close, through the last second of the closing minute."""
    close = fno_close(moment.date())
    return moment.weekday() < 5 and OPEN <= moment.time() <= dt.time(close.hour, close.minute, 59)
