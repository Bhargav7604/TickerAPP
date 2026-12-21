"""Instructions v1.0, D3 (B11): the data trust badge on every card that shows a market number.

Live: streaming price updated within the last 10 seconds. Late: more than 10 and up to 60 seconds old. Stopped: no update
for more than 60 seconds during market hours. Delayed: the licensed feed is delayed by design. Closed: the exchange is
closed. A 3 or 5-minute card shows Late after one missed update and Stopped after two. Streaming cards are judged by the
feed connection (the time of the feed's last message) and the exchange clock, never by one contract's last trade, so a
quiet contract is not a stopped feed. The limits are editable in admin (Data badge settings).
"""
import datetime as dt
import time

from django.core.cache import cache
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from .market_calendar import equity_open, mcx_trading_day
from .market_contracts import MARKET_TZ

CACHE_KEY = "data-badge-settings-v1"
DEFAULTS = {"liveSeconds": 10, "stoppedSeconds": 60, "delayedMinutes": 0}
GRACE_SECONDS = 30          # an interval card's update may arrive this late before it counts as missed
STREAM_FEED, BOARD_FEED = 1, 7
SOURCES = {
    "stream": "Zerodha Kite Connect (stream)",
    "board": "Zerodha Kite Connect (stream)",
    "quote": "Zerodha Kite Connect (quote)",
    "oi": "Zerodha Kite Connect (quote, every 3 minutes)",
    "commodity": "Zerodha Kite Connect (MCX quote, every 5 minutes)",
    "candles": "Zerodha Kite Connect (5-minute candles)",
}


def settings():
    values = cache.get(CACHE_KEY)
    if values is None:
        from .models import DataBadgeSettings
        row = DataBadgeSettings.objects.order_by("id").first()
        values = ({"liveSeconds": row.live_seconds, "stoppedSeconds": row.stopped_seconds, "delayedMinutes": row.delayed_minutes}
                  if row else dict(DEFAULTS))
        cache.set(CACHE_KEY, values, 10)
    return values


def label(state, config=None):
    config = config or settings()
    return {"live": "Live", "late": "Late", "stopped": "Stopped", "closed": "Closed",
            "delayed": f"Delayed {config['delayedMinutes']} min"}[state]


def state(updated, now, is_open, interval_minutes=None, config=None):
    """The badge for data last updated at `updated` (epoch seconds), at `now` (epoch seconds)."""
    config = config or settings()
    if not is_open:
        return "closed"
    if config["delayedMinutes"]:
        return "delayed"
    if not updated:
        return "stopped"
    age = now - updated
    if interval_minutes:
        step = interval_minutes * 60
        return "live" if age <= step + GRACE_SECONDS else "late" if age <= 2 * step + GRACE_SECONDS else "stopped"
    return "live" if age <= config["liveSeconds"] else "late" if age <= config["stoppedSeconds"] else "stopped"


def market_open(segment, moment):
    moment = moment.astimezone(MARKET_TZ)
    if segment == "mcx":
        from .commodities import mcx_session
        return mcx_trading_day(moment.date()) and mcx_session(moment)["open"]
    return equity_open(moment)


def feed_times():
    """Epoch seconds of the last message on the index stream and on the stock board stream (None before the first)."""
    from .live_cache import read_feed
    times = {}
    for name, pk, field in (("stream", STREAM_FEED, "lastMessage"), ("board", BOARD_FEED, "lastTick")):
        try:
            payload, _ = read_feed(pk)
        except Exception:
            payload = None
        value = (payload or {}).get(field)
        times[name] = float(value) if value else None
    return times


def stream_state(now=None):
    """The index stream's badge right now; price alerts pause while it is Stopped."""
    now = now or dt.datetime.now(MARKET_TZ)
    return state(feed_times()["stream"], now.timestamp(), market_open("equity", now))


@never_cache
@require_GET
def data_status(request):
    from .views import protected
    auth = protected(request)
    if isinstance(auth, JsonResponse):
        return auth
    now = dt.datetime.now(MARKET_TZ)
    return JsonResponse({"type": "success", "serverNow": time.time(), **settings(),
                         "open": {"equity": market_open("equity", now), "mcx": market_open("mcx", now)},
                         "feeds": feed_times(), "sources": SOURCES, "graceSeconds": GRACE_SECONDS})
