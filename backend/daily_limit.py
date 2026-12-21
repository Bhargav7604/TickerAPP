"""Instructions v1.0, D2: My daily limit.

The user sets a maximum loss in rupees and a maximum number of trades for one day. Loss counts today's closed diary trades
after charges (profits reduce it); each new trade recorded today counts once. When either limit is reached, new plans are
blocked until 09:00 on the next trading day; exits and viewing stay open. The lock is stored on the server, so refreshing,
signing out or changing device does not remove it. A stricter limit works at once; a looser one starts on the next trading day.
"""
import datetime as dt

from . import coach
from .market_calendar import is_trading_day
from .trade_cost import estimate_charges

LOCKED = "You have reached the limit you set. Planning opens again at 09:00 on the next trading day."
NOTICE = "This locks planning in Samatryx only. It does not stop trades at your broker."
REOPEN = dt.time(9, 0)


def next_trading_day(day):
    day += dt.timedelta(days=1)
    while not is_trading_day(day):
        day += dt.timedelta(days=1)
    return day


def reopens_at(now):
    return dt.datetime.combine(next_trading_day(now.date()), REOPEN)


def trade_charges(trade, brokerage):
    day = (trade.closed_at or trade.opened_at).date()
    charges = estimate_charges(trade.side, trade.instrument, trade.index_key, trade.lots * trade.lot_size, trade.entry, trade.exit,
                               brokerage, day)
    return charges or 0


def usage(user, profile, now):
    """(net loss today after charges, never below 0; trades recorded today)."""
    start = dt.datetime.combine(now.date(), dt.time.min)
    end = start + dt.timedelta(days=1)
    trades = coach.user_trades(user)
    closed = trades.filter(exit__isnull=False, closed_at__gte=start, closed_at__lt=end)
    net = sum(trade.pnl - trade_charges(trade, profile.brokerage_per_order) for trade in closed)
    return round(max(-net, 0), 2), trades.filter(opened_at__gte=start, opened_at__lt=end).count()


def apply_pending(profile, now):
    """Looser limits saved earlier take effect on their start day."""
    if profile.next_limits_from and now.date() >= profile.next_limits_from:
        if profile.next_daily_loss_limit is not None:
            profile.daily_loss_limit = profile.next_daily_loss_limit
        if profile.next_daily_trade_limit is not None:
            profile.daily_trade_limit = profile.next_daily_trade_limit
        profile.next_daily_loss_limit = profile.next_daily_trade_limit = profile.next_limits_from = None
        profile.save(update_fields=["daily_loss_limit", "daily_trade_limit", "next_daily_loss_limit", "next_daily_trade_limit",
                                    "next_limits_from"])


def stricter(new, current):
    """0 means no limit. A limit where there was none, or a lower one, is stricter."""
    return new > 0 and (current <= 0 or new < current)


def change_limits(profile, loss_limit, trade_limit, now):
    """Save new limits: stricter ones now, looser ones from the next trading day. Returns the list of looser changes."""
    apply_pending(profile, now)
    later = []
    for value, field, pending in ((loss_limit, "daily_loss_limit", "next_daily_loss_limit"),
                                  (trade_limit, "daily_trade_limit", "next_daily_trade_limit")):
        if value is None:
            continue
        current = getattr(profile, field)
        if value == current:
            setattr(profile, pending, None)
        elif stricter(value, current):
            setattr(profile, field, value)
            setattr(profile, pending, None)
        else:
            setattr(profile, pending, value)
            later.append(field)
    has_pending = profile.next_daily_loss_limit is not None or profile.next_daily_trade_limit is not None
    profile.next_limits_from = next_trading_day(now.date()) if has_pending else None
    profile.save()
    return later


def status(user, profile, now):
    """The limit state for the desk. Reaching a limit stores the lock until 09:00 on the next trading day."""
    now = coach.naive(now)
    apply_pending(profile, now)
    locked = bool(profile.daily_lock_until and now < profile.daily_lock_until)
    loss, count = usage(user, profile, now)
    if not locked:
        reached = ((profile.daily_loss_limit > 0 and loss >= profile.daily_loss_limit)
                   or (profile.daily_trade_limit > 0 and count >= profile.daily_trade_limit))
        if reached:
            profile.daily_lock_until = reopens_at(now)
            profile.save(update_fields=["daily_lock_until"])
            locked = True
    pending = None
    if profile.next_limits_from:
        pending = {"from": profile.next_limits_from.isoformat(), "lossLimit": profile.next_daily_loss_limit,
                   "tradeLimit": profile.next_daily_trade_limit}
    return {"lossLimit": profile.daily_loss_limit, "tradeLimit": profile.daily_trade_limit, "lossToday": loss, "tradesToday": count,
            "locked": locked, "message": LOCKED if locked else "",
            "until": profile.daily_lock_until.isoformat(timespec="minutes") if locked else None,
            "pending": pending, "notice": NOTICE}
