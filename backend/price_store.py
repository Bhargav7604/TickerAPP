"""Instructions v1.0, B1: one latest price for each instrument, with its exchange, contract, time and source.

Written once a second by the live feed (index spot and index futures ticks) and by every REST quote that passes through
the data module, which only replaces an entry with a newer one. Every card that shows an index spot reads it from here,
together with its time, so all pages show the same number with the same time.
"""
import datetime as dt
import time

from . import sources
from .live_cache import safe_get_many, safe_set_many
from .market_contracts import MARKET_TZ

PREFIX = "price-store:"
TTL = 10 * 24 * 3600  # 21 Dec 2026: the last price where the market closed stays through weekends and holidays
STREAM = sources.STREAM
QUOTE = sources.QUOTE


def _key(name):
    return PREFIX + name


def record(prices, source, now=None):
    """prices: {"NSE:NIFTY 50": (price, at_seconds)}. Keeps an entry only when it is newer than the stored one."""
    now = time.time() if now is None else now
    clean = {name: (float(price), float(at if at is not None else now)) for name, (price, at) in prices.items()
             if isinstance(price, (int, float)) and price > 0}
    if not clean:
        return 0
    stored = safe_get_many([_key(name) for name in clean])
    fresh = {}
    for name, (price, at) in clean.items():
        old = stored.get(_key(name))
        if old and old.get("time", 0) > at:
            continue
        exchange, _, contract = name.partition(":")
        fresh[_key(name)] = {"price": price, "exchange": exchange, "contract": contract, "time": at, "source": source}
    safe_set_many(fresh, TTL)
    return len(fresh)


def latest(name):
    return safe_get_many([_key(name)]).get(_key(name))


def latest_many(names):
    stored = safe_get_many([_key(name) for name in names])
    return {name: stored[_key(name)] for name in names if _key(name) in stored}


def spot_name(index_key):
    from .instruments import OPTION_SPOT_INSTRUMENTS
    exchange, symbol = OPTION_SPOT_INSTRUMENTS[index_key]
    return f"{exchange}:{symbol}"


def spot(index_key):
    """{"price", "exchange", "contract", "time", "source"} for the index spot, or None (also while its segment is off)."""
    from . import switches
    try:
        name = spot_name(index_key)
    except KeyError:
        return None
    return latest(name) if switches.exchange_on(name.split(":")[0]) else None


def board_spots():
    """Every Home index card's spot by board key ("NIFTY", "SENSEX", ...), as pages show it."""
    from . import switches
    from .board_universe import BOARD_INDICES
    names = {key: f"{exchange}:{symbol}" for key, (exchange, symbol, _) in BOARD_INDICES.items() if switches.exchange_on(exchange)}
    stored = latest_many(list(names.values()))
    return {key: public(stored[name]) for key, name in names.items() if name in stored}


def clock(entry):
    """HH:MM:SS IST of an entry's time."""
    return dt.datetime.fromtimestamp(entry["time"], MARKET_TZ).strftime("%H:%M:%S") if entry else None


def public(entry):
    """What a page shows: the price, its time (epoch seconds and HH:MM:SS IST) and source."""
    if not entry:
        return None
    return {"price": entry["price"], "time": entry["time"], "clock": clock(entry), "source": sources.public(entry["source"]), "contract": entry["contract"]}
