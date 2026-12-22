"""Footprint candles: how much was bought and sold at each price inside a candle, for the index futures.

An index itself has no volume, so the current-month future is used. The exchange feed sends about one update a second for
each contract, not every single trade, so the split is an estimate and is labelled so on the page. Between two updates the
rise in the day's traded volume is one block, placed at the last traded price. Its side follows the Lee-Ready rule: above
the middle of the best bid and ask that stood before it is a buy, below it a sell; exactly in the middle, a price above the
last one is a buy and below it a sell, and an unchanged price keeps the side before it.

The market-feed worker owns the recorder. It feeds it raw ticks, publishes the minutes still in memory every second to the
shared cache, and saves each finished minute to Postgres. The API adds the minutes up into candles of the chosen size.
"""
import datetime as dt
import math
import statistics
import threading
import time

from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.gzip import gzip_page
from django.views.decorators.http import require_GET

from . import market_data, switches
from .live_cache import remember, safe_get, safe_set
from .market_calendar import equity_open, equity_session
from .market_contracts import CONTRACT_NAMES, MARKET_TZ
from .market_hours import OPEN
from .models import FootprintMinute
from .views import protected

# Points in one price row. The first is the row that is recorded; the others are sums of it.
ROWS = {"nifty": (1, 2, 5, 10, 20), "banknifty": (5, 10, 20, 50, 100), "sensex": (5, 10, 20, 50, 100)}
INTERVALS = (1, 3, 5, 15, 30, 60)   # minutes
ROWS_WANTED = 12                    # the automatic row size gives a usual candle about this many rows
MAX_CANDLES = 120
MAX_ROWS = 400                      # a candle never has more rows than this, whatever the feed sends
RETENTION_DAYS = 14
KEEP_MINUTES = 5                    # saved minutes stay in memory this long, so the page never waits for the database copy
QUIET_SECONDS = 30                  # no ticks at all for this long: the volume in between is not placed anywhere
LIVE_KEY, LIVE_TTL = "footprint:live", 900
DAY_TTL = 15
VIEW_TTL = 1
UPDATE_FIELDS = ["open", "high", "low", "close", "buy", "sell", "cells"]
SELL, BUY = 0, 1                    # places in a cell


def best_price(tick, side):
    levels = (tick.get("depth") or {}).get(side) or []
    price = levels[0].get("price") if levels else None
    return price if isinstance(price, (int, float)) and price > 0 else None


def trade_side(price, before, last_side=None):
    """BUY, SELL or None (not known) for a trade at `price`, given the update before it."""
    bid, ask = before.get("bid"), before.get("ask")
    if bid and ask and ask >= bid:
        middle = (bid + ask) / 2
        if price > middle:
            return BUY
        if price < middle:
            return SELL
    if price > before["price"]:
        return BUY
    if price < before["price"]:
        return SELL
    return last_side


def row_of(price, size):
    # The small addition keeps 26105.0 stored as 26104.999… in its own row.
    return math.floor(price / size + 1e-6) * size


def new_bar(index_key, symbol, minute, price):
    return {"index": index_key, "symbol": symbol, "minute": minute, "open": price, "high": price, "low": price, "close": price,
            "buy": 0, "sell": 0, "cells": {}}


def add_bar(total, bar):
    """Add a later bar into `total` (same contract); returns `total`."""
    total["high"], total["low"] = max(total["high"], bar["high"]), min(total["low"], bar["low"])
    total["close"] = bar["close"]
    total["buy"] += bar["buy"]
    total["sell"] += bar["sell"]
    for price, (sell, buy) in bar["cells"].items():
        cell = total["cells"].setdefault(price, [0, 0])
        cell[SELL] += sell
        cell[BUY] += buy
    return total


def pack(bar):
    return {**bar, "minute": bar["minute"].isoformat(), "cells": [[price, *cell] for price, cell in sorted(bar["cells"].items())]}


def unpack(data):
    return {**data, "minute": dt.datetime.fromisoformat(data["minute"]), "cells": {price: [sell, buy] for price, sell, buy in data["cells"]}}


def from_row(row):
    return {"index": row.index_key, "symbol": row.symbol, "minute": row.minute, "open": row.open, "high": row.high, "low": row.low,
            "close": row.close, "buy": row.buy, "sell": row.sell, "cells": {price: [sell, buy] for price, sell, buy in row.cells}}


class FootprintRecorder:
    def __init__(self):
        self.lock = threading.Lock()
        self.contracts = {}   # instrument token: (index key, contract symbol)
        self.before = {}      # instrument token: price, bid, ask, volume and day of its last update
        self.sides = {}       # instrument token: side of its last trade
        self.bars = {}        # (index key, minute): bar
        self.unsaved = set()
        self.seen = 0.0
        self.changed = False
        self.restored = False

    def configure(self, contracts):
        """The current-month futures from the feed's own contract list."""
        current = contracts.get("current") or {}
        chosen = {int(row["token"]): (key, row["symbol"]) for key, row in current.items() if key in ROWS and row and row.get("token")}
        with self.lock:
            self.contracts = chosen

    def reset(self):
        """The feed stopped: the next update only sets the starting volume, because trades in the gap have no price."""
        with self.lock:
            self.before = {}

    def on_ticks(self, ticks, now=None):
        now = now or dt.datetime.now(MARKET_TZ)
        stamp = now.timestamp()
        is_open = equity_open(now)
        with self.lock:
            if stamp - self.seen > QUIET_SECONDS:
                self.before = {}
            self.seen = stamp
            for tick in ticks:
                token = tick.get("instrument_token")
                price, volume = tick.get("last_price"), tick.get("volume_traded")
                if token not in self.contracts or not price or volume is None:
                    continue
                if not is_open:
                    self.before.pop(token, None)   # the opening session's volume has no buy or sell side
                    continue
                before = self.before.get(token)
                self.before[token] = {"price": price, "bid": best_price(tick, "buy"), "ask": best_price(tick, "sell"),
                                      "volume": volume, "day": now.date()}
                if before is None or before["day"] != now.date():
                    continue
                traded = volume - before["volume"]
                if traded > 0:
                    self.add_trade(token, price, traded, trade_side(price, before, self.sides.get(token)), now)

    def add_trade(self, token, price, traded, side, now):
        index_key, symbol = self.contracts[token]
        minute = now.replace(second=0, microsecond=0, tzinfo=None)
        key = (index_key, minute)
        bar = self.bars.get(key)
        if bar is None or bar["symbol"] != symbol:
            bar = self.bars[key] = new_bar(index_key, symbol, minute, price)
        bar["high"], bar["low"], bar["close"] = max(bar["high"], price), min(bar["low"], price), price
        cell = bar["cells"].setdefault(row_of(price, ROWS[index_key][0]), [0, 0])
        buy = traded if side == BUY else 0 if side == SELL else traded // 2
        cell[BUY] += buy
        cell[SELL] += traded - buy
        bar["buy"] += buy
        bar["sell"] += traded - buy
        if side is not None:
            self.sides[token] = side
        self.unsaved.add(key)
        self.changed = True

    def restore(self, now=None):
        """After a restart, go on with the minute that was already part recorded."""
        if self.restored:
            return
        now = now or dt.datetime.now(MARKET_TZ)
        rows = [from_row(row) for row in FootprintMinute.objects.filter(minute=now.replace(second=0, microsecond=0, tzinfo=None))]
        with self.lock:
            self.restored = True
            for saved in rows:
                key = (saved["index"], saved["minute"])
                newer = self.bars.get(key)
                if newer is None or newer["symbol"] == saved["symbol"]:
                    self.bars[key] = add_bar(saved, newer) if newer else saved

    def publish(self, now=None):
        """The minutes in memory to the shared cache, when anything traded since the last time."""
        self.restore(now)
        with self.lock:
            if not self.changed:
                return False
            self.changed = False
            payload = {"at": self.seen, "bars": [pack(bar) for bar in self.bars.values()]}
        return safe_set(LIVE_KEY, payload, LIVE_TTL)

    def save(self, now=None, everything=False):
        """Finished minutes (or, when the worker stops, every minute) to Postgres. Returns how many were saved."""
        self.restore(now)
        minute = (now or dt.datetime.now(MARKET_TZ)).replace(second=0, microsecond=0, tzinfo=None)
        with self.lock:
            due = [key for key in self.unsaved if everything or key[1] < minute]
            rows = [pack(self.bars[key]) for key in due]
            self.unsaved.difference_update(due)
        try:
            FootprintMinute.objects.bulk_create(
                [FootprintMinute(index_key=row["index"], symbol=row["symbol"], minute=dt.datetime.fromisoformat(row["minute"]),
                                 **{field: row[field] for field in UPDATE_FIELDS}) for row in rows],
                update_conflicts=True, unique_fields=["index_key", "symbol", "minute"], update_fields=UPDATE_FIELDS)
        except Exception:
            with self.lock:
                self.unsaved.update(due)   # try again next minute
            raise
        with self.lock:
            for key in [key for key in self.bars if key not in self.unsaved and key[1] < minute - dt.timedelta(minutes=KEEP_MINUTES)]:
                del self.bars[key]
        if minute.time() == OPEN:
            FootprintMinute.objects.filter(minute__lt=minute - dt.timedelta(days=RETENTION_DAYS)).delete()
        return len(rows)


# ---- the page ---------------------------------------------------------------------------------------------------------

def epoch(moment):
    return int(moment.replace(tzinfo=MARKET_TZ).timestamp())


def day_range(day):
    start = dt.datetime.combine(day, dt.time.min)
    return start, start + dt.timedelta(days=1)


def saved_minutes(index_key, day):
    start, end = day_range(day)
    rows = FootprintMinute.objects.filter(index_key=index_key, minute__gte=start, minute__lt=end).order_by("minute")
    return [pack(from_row(row)) for row in rows]


def live_minutes(index_key):
    payload = safe_get(LIVE_KEY) or {}
    return [unpack(bar) for bar in payload.get("bars", []) if bar["index"] == index_key], payload.get("at")


def minutes_of(index_key, day, live):
    """Every recorded minute of the day in order, the ones still in memory over their saved copies."""
    bars = {bar["minute"]: bar for bar in map(unpack, remember(f"footprint:day:{index_key}:{day}", DAY_TTL,
                                                               lambda: saved_minutes(index_key, day)) or [])}
    bars.update({bar["minute"]: bar for bar in live if bar["minute"].date() == day})
    ordered = [bars[minute] for minute in sorted(bars)]
    return [bar for bar in ordered if bar["symbol"] == ordered[-1]["symbol"]]


def candle_start(minute, interval):
    """Candles are counted from 09:15, as on every other chart in the app."""
    first = minute.replace(hour=OPEN.hour, minute=OPEN.minute)
    return first + dt.timedelta(minutes=(minute - first) // dt.timedelta(minutes=interval) * interval)


def build_candles(minutes, interval):
    candles = []
    for bar in minutes:
        start = candle_start(bar["minute"], interval)
        if not candles or candles[-1]["minute"] != start:
            candles.append(new_bar(bar["index"], bar["symbol"], start, bar["open"]))
        add_bar(candles[-1], bar)
    return candles


def automatic_row(candles, choices):
    """The smallest row that keeps a usual candle readable."""
    usual = statistics.median(bar["high"] - bar["low"] for bar in candles) if candles else 0
    return next((size for size in choices if usual / size < ROWS_WANTED), choices[-1])


def price_rows(bar, size):
    """[[row price, sell, buy], …] from the high to the low, with a row for every price between them."""
    rows = {}
    for price, (sell, buy) in bar["cells"].items():
        row = rows.setdefault(row_of(price, size), [0, 0])
        row[SELL] += sell
        row[BUY] += buy
    top, bottom = row_of(bar["high"], size), row_of(bar["low"], size)
    count = min(MAX_ROWS, round((top - bottom) / size) + 1)
    return [[top - i * size, *rows.get(top - i * size, (0, 0))] for i in range(count)]


def recorded_days(index_key, live):
    days = set(FootprintMinute.objects.filter(index_key=index_key).dates("minute", "day"))
    return sorted(days | {bar["minute"].date() for bar in live}, reverse=True)


def footprint_payload(index_key, interval=5, row=None, day=None, now=None):
    now = now or dt.datetime.now(MARKET_TZ)
    live, seen = live_minutes(index_key)
    days = recorded_days(index_key, live)
    chosen = day if day in days else days[0] if days else None
    is_open = equity_open(now)
    base = {"index": index_key, "label": CONTRACT_NAMES[index_key], "interval": interval, "rows": list(ROWS[index_key]),
            "days": [item.isoformat() for item in days], "marketOpen": is_open}
    if chosen is None:
        message = ("Waiting for the first trades." if is_open else
                   "Footprint candles start when the market opens at 09:15 IST. Nothing has been recorded yet.")
        return {**base, "symbol": None, "row": row or ROWS[index_key][0], "day": None, "candles": [], "totals": None, "live": False,
                "startedAt": None, "startedLate": False, "updatedAt": None, "message": message}
    minutes = minutes_of(index_key, chosen, live)
    bars = build_candles(minutes, interval)
    size = row or automatic_row(bars, ROWS[index_key])
    candles, running = [], 0
    for bar in bars:
        rows = price_rows(bar, size)
        running += bar["buy"] - bar["sell"]
        candles.append({"time": epoch(bar["minute"]), "open": bar["open"], "high": bar["high"], "low": bar["low"], "close": bar["close"],
                        "buy": bar["buy"], "sell": bar["sell"], "delta": bar["buy"] - bar["sell"], "cum": running, "rows": rows,
                        "most": max(rows, key=lambda item: item[1] + item[2])[0]})
    today = chosen == now.date()
    session = equity_session(chosen, derivatives=True)
    first = minutes[0]["minute"]
    live_now = bool(today and is_open and seen and now.timestamp() - seen < 60)
    return {**base, "symbol": minutes[-1]["symbol"], "row": size, "day": chosen.isoformat(), "candles": candles[-MAX_CANDLES:],
            "totals": {"buy": sum(bar["buy"] for bar in bars), "sell": sum(bar["sell"] for bar in bars), "delta": running},
            "live": live_now, "startedAt": epoch(first),
            "startedLate": bool(session and first > dt.datetime.combine(chosen, session[0]) + dt.timedelta(minutes=2)),
            "updatedAt": int(seen) if live_now else epoch(minutes[-1]["minute"]) + 60, "message": ""}


def refused(index_key):
    """Futures belong to NSE F&O, or to BSE for SENSEX."""
    return market_data.refuse("bse" if index_key in switches.BSE_INDEXES else "nse_fno")


@gzip_page
@never_cache
@require_GET
def footprint(request):
    auth = protected(request)
    if isinstance(auth, JsonResponse):
        return auth
    index_key = request.GET.get("index", "nifty")
    if index_key not in ROWS:
        return JsonResponse({"type": "error", "message": "Choose NIFTY, BANKNIFTY or SENSEX."}, status=400)
    off = refused(index_key)
    if off:
        return off
    try:
        interval = int(request.GET.get("interval") or 5)
        row = int(request.GET["row"]) if request.GET.get("row") else None
        day = dt.date.fromisoformat(request.GET["day"]) if request.GET.get("day") else None
    except ValueError:
        interval = row = day = None
    if interval not in INTERVALS or (row is not None and row not in ROWS[index_key]):
        return JsonResponse({"type": "error", "message": "Choose one of the listed candle sizes, price rows and days."}, status=400)
    payload = remember(f"footprint:view:{index_key}:{interval}:{row}:{day}", VIEW_TTL, lambda: footprint_payload(index_key, interval, row, day))
    return JsonResponse({"type": "success", **payload})
