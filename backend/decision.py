"""Plain-language home cards: market direction, futures positions, trap warning, the signal light and expected range.

Every rule is deliberately simple and spelled out here so it can be reviewed and back-tested.
Samatryx describes the market; nothing here tells anyone to buy or sell.
"""
import datetime as dt
import math
import time

import requests
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from .market_calendar import is_trading_day
from . import pcr, price_store, sources, switches
from .equity import broker, catalogue
from .board_tracker import SNAPSHOT_ID as BOARD_SNAPSHOT_ID
from .live_cache import read_feed, remember, safe_get, safe_set
from .market_hours import EXPIRING_CONTRACT_CLOSE, fno_close
from .market_contracts import CONTRACT_NAMES, MARKET_TZ, resolve_contracts
from .models import MarketNote, MarketSnapshot
from .oi_analysis import chain_payload, trend_payload, years_to_expiry
from .risk import expiry_close_level, option_cost
from .views import protected
from .dates import date_text, weekday_date_text

LABELS = {"nifty": "NIFTY", "banknifty": "BANKNIFTY", "sensex": "SENSEX"}
STRIKE_STEPS = {"nifty": 50, "banknifty": 100, "sensex": 100}
MARKET_OPEN = dt.time(9, 15)
OPENING_CAUTION_END = dt.time(9, 30)
EXPIRY_LAST_HOUR = dt.time(14, 30)
LATE_AFTER = dt.timedelta(minutes=10)
DIRECTION_WINDOW = dt.timedelta(minutes=30)
DIRECTION_MIN_MOVE_PCT = 0.15
OI_STRENGTH_MIN = 20
BAN_LIST_URL = "https://nsearchives.nseindia.com/content/fo/fo_secban.csv"
BAN_LIST_RETRY = 15 * 60
DECISION_TTL = 15  # seconds one built set of cards is shared by every request
# The brand's full disclaimer, plus the adviser line. The app translates this exact text (frontend i18n.js).
DISCLAIMER = ("Samatryx Terminal describes the market. It does not give buy or sell advice. F&O trading is high risk, and "
              "most individual traders lose money. Please talk to a SEBI-registered adviser before you invest.")
# Instructions v1.0, A5: the exact words for the light and the futures position line.
LIGHT_LABELS = {"green": "Signals mostly agree", "yellow": "Mixed signals", "red": "High-risk conditions"}
FUTURES_UP = "Futures positions rising with price"
FUTURES_DOWN = "Futures positions rising as price falls"
NO_POSITION_CHANGE = "No clear position change"
PREVIOUS_OI_TTL = 6 * 3600
_ban_cache = {}


def compact(value):
    size = abs(value)
    if size >= 1e7:
        return f"{value / 1e7:.2f} Cr"
    if size >= 1e5:
        return f"{value / 1e5:.2f} L"
    return f"{value:,.0f}"


def market_open(now):
    """Index futures trade to 15:45 from 7 Dec 2026 (15:30 before)."""
    return is_trading_day(now.date()) and MARKET_OPEN <= now.time() <= fno_close(now.date())  # B12: holidays from the calendar


def direction(points):
    """points: [(time, futures price, vwap)] oldest first. Compares now with ~30 minutes ago and with VWAP."""
    if len(points) < 2:
        return {"code": "flat", "label": "Going nowhere", "detail": "Not enough data yet today.", "move": 0}
    last_time, last, vwap = points[-1]
    base_time, base = next(((t, p) for t, p, _ in reversed(points) if last_time - t >= DIRECTION_WINDOW), points[0][:2])
    move = (last - base) / base * 100
    minutes = int((last_time - base_time).total_seconds() // 60)
    side = "" if vwap is None else f" and {'above' if last >= vwap else 'below'} today's average price (VWAP {vwap:,.1f})"
    detail = f"Futures {'up' if move >= 0 else 'down'} {abs(move):.2f}% in the last {minutes} minutes{side}."
    if move >= DIRECTION_MIN_MOVE_PCT and (vwap is None or last >= vwap):
        return {"code": "up", "label": "Going up", "detail": detail, "move": round(move, 2)}
    if move <= -DIRECTION_MIN_MOVE_PCT and (vwap is None or last <= vwap):
        return {"code": "down", "label": "Going down", "detail": detail, "move": round(move, 2)}
    return {"code": "flat", "label": "Going nowhere", "detail": detail, "move": round(move, 2)}


def big_players(oi_row, net_lots):
    """Option writers' put-vs-call OI build-up near ATM, confirmed (or contradicted) by the futures order book."""
    details, options, futures = [], 0, 0
    if oi_row:
        strength = oi_row["strength"]
        options = 1 if strength >= OI_STRENGTH_MIN else -1 if strength <= -OI_STRENGTH_MIN else 0
        details.append(f"Option sellers added {compact(oi_row['putOiChange'])} put OI and {compact(oi_row['callOiChange'])} "
                       f"call OI near today's price ({'more put selling, which usually means they expect the market to hold or rise' if strength > 0 else 'more call selling, which usually means they expect the market to stay down'}).")
    if net_lots:
        futures = 1 if net_lots > 0 else -1
        details.append(f"In futures, {abs(net_lots):,.0f} more lots are waiting to {'buy' if net_lots > 0 else 'sell'}.")
    if options and futures and options != futures:
        sign = 0
    else:
        sign = options or futures
    code = {1: "buying", -1: "selling", 0: "mixed"}[sign]
    label = {"buying": FUTURES_UP, "selling": FUTURES_DOWN, "mixed": NO_POSITION_CHANGE}[code]
    return {"code": code, "label": label, "detail": " ".join(details) or "No position data yet today."}


def futures_position(price, close, oi, previous_oi):
    """The line shown on a card: futures open interest against the last session, named only when price and OI meet
    the condition (A5). The light keeps its own calculation in big_players()."""
    if not (price and close and oi and previous_oi):
        return {"code": "none", "label": NO_POSITION_CHANGE, "detail": "No futures open interest from the last session to compare with yet."}
    oi_pct, move = (oi / previous_oi - 1) * 100, (price / close - 1) * 100
    detail = (f"Futures open interest {'up' if oi_pct >= 0 else 'down'} {abs(oi_pct):.1f}% since the last session; "
              f"futures price {'up' if move >= 0 else 'down'} {abs(move):.2f}%.")
    if oi > previous_oi and price > close:
        return {"code": "buying", "label": FUTURES_UP, "detail": detail}
    if oi > previous_oi and price < close:
        return {"code": "selling", "label": FUTURES_DOWN, "detail": detail}
    return {"code": "none", "label": NO_POSITION_CHANGE, "detail": detail}


def previous_futures_oi(token, today):
    """Closing open interest of the futures contract in its last session (one broker call per contract per day)."""
    key = f"previous-futures-oi:{token}:{today.isoformat()}"
    cached = safe_get(key)
    if cached is not None:
        return cached or None
    client, _ = broker()
    value = 0
    if client and token:
        try:
            candles = client.historical_data(int(token), today - dt.timedelta(days=10), today - dt.timedelta(days=1), "day", oi=True)
            value = (candles[-1].get("oi") if candles else 0) or 0
        except Exception:
            value = 0
    safe_set(key, value, PREVIOUS_OI_TTL if value else 300)
    return value or None


def trap(direction_code, players_code):
    if direction_code == "up" and players_code == "selling":
        return {"message": "Careful. This rise may not last. Don't chase it.",
                "detail": "Price is rising, but big players are building positions that gain if it falls."}
    if direction_code == "down" and players_code == "buying":
        return {"message": "Careful. This fall may not last. Don't chase it.",
                "detail": "Price is falling, but big players are building positions that gain if it rises."}
    return None


def light(now, is_open, late, expiry_today, trap_warning, direction_code, players_code, danger_notes,
          opening_end=OPENING_CAUTION_END):
    if not is_open:
        return {"color": "grey", "label": "Market closed", "reasons": ["Showing the last trading session."]}
    red = []
    if late:
        red.append("Our data is late, so these numbers may be old.")
    if now.time() < opening_end:
        red.append("First 15 minutes of the day: prices jump around.")
    if expiry_today and now.time() >= EXPIRY_LAST_HOUR:
        red.append("Last hour of expiry: option prices can jump fast.")
    if trap_warning:
        red.append("Price and big players disagree (possible trap).")
    red.extend(f"Big news today: {note}" for note in danger_notes)
    if red:
        return {"color": "red", "label": LIGHT_LABELS["red"], "reasons": red}
    yellow = []
    if direction_code == "flat":
        yellow.append("The market is going nowhere.")
    if players_code == "mixed":
        yellow.append("Big players are not clearly on one side.")
    elif direction_code != "flat" and {"up": "buying", "down": "selling"}[direction_code] != players_code:
        yellow.append("Price and big players point different ways.")
    if yellow:
        return {"color": "yellow", "label": LIGHT_LABELS["yellow"], "reasons": yellow}
    return {"color": "green", "label": LIGHT_LABELS["green"], "reasons": ["Price direction and big players agree."]}


def expected_range(key, chain, expiry, now):
    if not chain or not chain.get("rows") or not chain.get("underlying"):
        return None
    spot, atm = chain["underlying"], chain.get("atm")
    row = next((row for row in chain["rows"] if row["strike"] == atm), None)
    ivs = [side["iv"] for side in (row.get("call"), row.get("put")) if row and side and side.get("iv")] if row else []
    years = years_to_expiry(expiry, now.replace(tzinfo=None))
    if not ivs or years <= 0:
        return None
    iv = sum(ivs) / len(ivs)
    move = spot * iv / 100 * math.sqrt(years)
    step = STRIKE_STEPS[key]
    low, high = math.floor((spot - move) / step) * step, math.ceil((spot + move) / step) * step
    when = "today's close" if expiry == now.date() else f"expiry on {date_text(expiry)}"
    below = [row for row in chain["rows"] if row["strike"] <= spot and row.get("put")]
    above = [row for row in chain["rows"] if row["strike"] >= spot and row.get("call")]
    support = max(below, key=lambda row: row["put"]["oi"])["strike"] if below else None
    resistance = max(above, key=lambda row: row["call"]["oi"])["strike"] if above else None
    return {"low": low, "high": high, "spot": spot, "iv": round(iv, 1), "expiry": expiry.isoformat(),
            "support": support, "resistance": resistance,
            "text": f"{LABELS[key]} will most likely stay between {low:,.0f} and {high:,.0f} until {when} (about a 2 in 3 chance)."}


def ban_list(today):
    """Today's NSE F&O ban list, fetched once for every worker (a failed fetch is retried after BAN_LIST_RETRY)."""
    key = f"decision:ban:{today.isoformat()}"
    cached = _ban_cache.get(today) or safe_get(key)
    if cached and (cached["names"] is not None or time.time() - cached["at"] < BAN_LIST_RETRY):
        return cached["names"]
    names = None
    try:
        response = requests.get(BAN_LIST_URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=6)
        response.raise_for_status()
        lines = response.text.strip().splitlines()
        names = [line.split(",", 1)[1].strip() for line in lines[1:] if "," in line]
    except Exception:
        names = None
    entry = {"names": names, "at": time.time()}
    _ban_cache.clear()
    _ban_cache[today] = entry
    safe_set(key, entry, 86400 if names is not None else BAN_LIST_RETRY)
    return names


def expiry_calendar(today):
    frame = catalogue(index_options=True)
    calendar = {}
    for key, name in CONTRACT_NAMES.items():
        expiries = sorted(date for date in frame[frame["name"].eq(name)]["expiry"].dt.date.unique() if date >= today)[:3]
        calendar[key] = [{
            "date": date.isoformat(),
            "label": "Today" if date == today else "Tomorrow" if date == today + dt.timedelta(days=1) else weekday_date_text(date, year=False),
            "thisWeek": date.isocalendar()[:2] == today.isocalendar()[:2],
        } for date in expiries]
    return calendar


def live_quotes():
    payload, age = read_feed(1)
    if not payload or payload.get("status") != "live" or age > 15:
        return None
    return payload


def futures_label(key, expiry):
    """B2: futures always carry their full name, e.g. "NIFTY FUT DEC"; the plain index name is kept for spot."""
    return f"{LABELS[key]} FUT {expiry:%b}".upper() if expiry else f"{LABELS[key]} FUT"


def short_date(day):
    return date_text(day, year=False)


def options_expiry(expiries, today):
    """B3: the expiry text read from the options contracts shown: "Weekly options expire today" on the day, otherwise
    "Weekly options expire 30 Dec". The cycle comes from the contract dates (weekly when the next two are a week apart)."""
    if not expiries:
        return None
    dates = [dt.date.fromisoformat(entry["date"]) for entry in expiries]
    cycle = "Weekly" if len(dates) > 1 and (dates[1] - dates[0]).days <= 8 else "Monthly"
    is_today = dates[0] == today
    return {"date": dates[0].isoformat(), "isToday": is_today, "cycle": cycle.lower(),
            "text": f"{cycle} options expire {'today' if is_today else short_date(dates[0])}"}


def futures_expiry_text(expiry, today):
    """B3: "Futures expire 29 Dec" from the futures contract shown ("Futures expire today" on its last day)."""
    if not expiry:
        return None
    return f"Futures expire {'today' if expiry == today else short_date(expiry)}"


def spot_reading(key):
    """B2: the index value itself (spot) from the shared price store, with its change against the last saved spot close
    (B4's DailyLevel). With no stored price (before the first tick of the day) the last saved close is shown, dated."""
    from .levels import saved_levels
    from .models import DailyLevel
    name = price_store.spot_name(key)
    entry = price_store.spot(key)
    if entry:
        session = dt.datetime.fromtimestamp(entry["time"], MARKET_TZ)
        previous = saved_levels([name], session=session.date())[name]["close"]
        reading = {**price_store.public(entry), "closeDate": None}
    else:
        if not switches.exchange_on(name.split(":")[0]):
            return None
        row = DailyLevel.objects.filter(instrument=name).order_by("-date").first()
        if not row:
            return None
        before = DailyLevel.objects.filter(instrument=name, date__lt=row.date).order_by("-date").first()
        previous = before.close if before else None
        reading = {"price": row.close, "time": None, "clock": None, "source": sources.public(row.source), "contract": name, "closeDate": row.date.isoformat()}
    price = reading["price"]
    reading["change"] = ({"value": round(price - previous, 2), "pct": round((price / previous - 1) * 100, 2), "since": "yesterday"}
                         if previous else None)
    return reading


def card(key, now, contracts, calendar, danger_notes, feed):
    symbol = (contracts.get(key) or {}).get("symbol")
    latest = MarketSnapshot.objects.filter(index_key=key, symbol=symbol).order_by("-bucket_time").first() if symbol else None
    points, net_lots, as_of = [], None, None
    if latest:
        day = dt.datetime.combine(latest.bucket_time.date(), dt.time.min)
        rows = MarketSnapshot.objects.filter(index_key=key, symbol=symbol, bucket_time__gte=day).order_by("bucket_time")
        points = [(row.bucket_time.replace(tzinfo=None), row.index_level, row.vwap) for row in rows if row.index_level]
        net_lots, as_of = latest.net_lots, latest.bucket_time.replace(tzinfo=None)
    price, change = (points[-1][1] if points else None), None
    position = futures_position(None, None, None, None)
    if points:
        change = {"value": round(points[-1][1] - points[0][1], 2), "pct": round((points[-1][1] / points[0][1] - 1) * 100, 2), "since": "open"}
    if feed:
        token = ((feed.get("contracts") or {}).get("current", {}).get(key) or {}).get("token")
        tick = (feed.get("ticks") or {}).get(str(token)) or {}
        if tick.get("last_price"):
            price, as_of = tick["last_price"], now.replace(tzinfo=None)
            close = (tick.get("ohlc") or {}).get("close")
            if close:
                change = {"value": round(price - close, 2), "pct": round((price / close - 1) * 100, 2), "since": "yesterday"}
            if points:
                points.append((as_of, price, points[-1][2]))
            if tick.get("oi"):
                position = futures_position(price, close, tick["oi"], previous_futures_oi(token, now.date()))
    expiries = calendar.get(key) or []
    expiry = dt.date.fromisoformat(expiries[0]["date"]) if expiries else None
    oi_row, chain, oi_expiry = None, None, None
    if expiry:
        trend = trend_payload(key, expiry, 3, 7)
        oi_row = trend["rows"][0] if trend.get("rows") else None
        chain = chain_payload(key, expiry)
        oi_expiry = expiry
    is_open = market_open(now)
    late = bool(is_open and (as_of is None or now.replace(tzinfo=None) - as_of > LATE_AFTER))
    move = direction(points)
    players = big_players(oi_row, net_lots)
    warning = trap(move["code"], players["code"])
    expiry_today = expiry == now.date()
    futures_expiry = (contracts.get(key) or {}).get("expiry")
    futures_expiry = dt.date.fromisoformat(futures_expiry) if futures_expiry else None
    spot = spot_reading(key)
    return {
        # B2: "price"/"change" are the index (spot); the futures contract is shown under it with its full label.
        "key": key, "label": LABELS[key], "symbol": symbol,
        "price": spot["price"] if spot else None, "change": spot["change"] if spot else None, "spot": spot,
        "futures": {"label": futures_label(key, futures_expiry), "symbol": symbol, "price": price, "change": change,
                    "expiry": futures_expiry.isoformat() if futures_expiry else None,
                    "expiryText": futures_expiry_text(futures_expiry, now.date())},
        "asOf": int(as_of.replace(tzinfo=MARKET_TZ).timestamp()) if as_of else None, "late": late, "live": bool(feed),
        "direction": move, "bigPlayers": position, "trap": warning,
        "light": light(now, is_open, late, expiry_today, warning, move["code"], players["code"], danger_notes),
        "range": expected_range(key, chain, oi_expiry, now) if oi_expiry else None,
        "expiryLevel": expiry_close_level(chain.get("rows", []), chain.get("underlying")) if chain else None,
        "expiry": options_expiry(expiries, now.date()),
        "numbers": {"netLots": net_lots, "oi": oi_row and {k: oi_row[k] for k in ("callOiChange", "putOiChange", "diff", "strength")},
                    "pcrs": pcr.reading_set(key, oi_expiry)},   # B7: the three named PCRs, nearest expiry, with time
    }


def must_know(now, cards, calendar, notes, banned):
    items = []
    is_open = market_open(now)
    if not is_open:
        items.append({"level": "info", "text": "The market is closed. Cards show the last trading session."})
    late = [card for card in cards if card["late"]]
    if late:
        last = max((card["asOf"] for card in late if card["asOf"]), default=None)
        moment = dt.datetime.fromtimestamp(last, MARKET_TZ) if last else None
        when = f"{date_text(moment)}, {moment:%H:%M}" if moment else "unknown"
        items.append({"level": "danger", "text": f"Our data is late (last update {when} IST). Numbers may be old, so please don't rely on them."})
    if is_open and now.time() < OPENING_CAUTION_END:
        items.append({"level": "warning", "text": "First 15 minutes of the day: prices jump around. Many traders wait."})
    for key, expiries in calendar.items():
        if expiries and expiries[0]["label"] == "Today":
            items.append({"level": "danger", "text": f"{LABELS[key]} options expire today. After 2:30 pm prices can jump very fast."})
        elif expiries and expiries[0]["label"] == "Tomorrow":
            items.append({"level": "warning", "text": f"{LABELS[key]} options expire tomorrow."})
    if banned:
        items.append({"level": "warning", "text": f"In F&O ban today (no new positions allowed): {', '.join(banned)}."})
    elif banned is None:
        items.append({"level": "info", "text": "Could not load today's F&O ban list from NSE."})
    items.extend({"level": note.level, "text": note.message} for note in notes)
    order = {"danger": 0, "warning": 1, "info": 2}
    return sorted(items, key=lambda item: order.get(item["level"], 3))


def india_vix():
    """India VIX from the board feed, which streams it; a broker quote only when the feed has none."""
    snapshot, age = read_feed(BOARD_SNAPSHOT_ID)
    if snapshot and age is not None and age < 60:
        vix = next((index.get("ltp") for index in snapshot.get("indices", []) if index.get("key") == "INDIAVIX"), None)
        if vix:
            return vix
    client, _ = broker()
    if not client:
        return None
    try:
        return client.quote("NSE:INDIA VIX")["NSE:INDIA VIX"]["last_price"]
    except Exception:
        return None


def decision_payload(now=None):
    now = now or dt.datetime.now(MARKET_TZ)
    today = now.date()
    notes = list(MarketNote.objects.filter(date=today))
    danger_notes = [note.message for note in notes if note.level == "danger"]
    calendar = expiry_calendar(today)
    contracts = resolve_contracts("current")
    feed = live_quotes()
    # A1: an index whose exchange is switched off (SENSEX with BSE off) has no card.
    cards = [card(key, now, contracts, calendar, danger_notes, feed) for key in CONTRACT_NAMES if switches.index_on(key)]
    expiring = [key for key, expiries in calendar.items() if expiries and expiries[0]["label"] == "Today"]
    # On expiry day the countdown is to the expiring contracts' close (15:30); other days to the F&O close.
    close = dt.datetime.combine(today, EXPIRING_CONTRACT_CLOSE if expiring else fno_close(today), tzinfo=MARKET_TZ)
    return {
        "cards": cards, "mustKnow": must_know(now, cards, calendar, notes, ban_list(today)), "calendar": calendar,
        "expiryToday": expiring, "marketOpen": market_open(now),
        "lastHour": bool(expiring and market_open(now) and EXPIRY_LAST_HOUR <= now.time() <= EXPIRING_CONTRACT_CLOSE),
        "closesAt": int(close.timestamp()), "now": int(now.timestamp()), "disclaimer": DISCLAIMER,
        "optionCost": option_cost(india_vix()) if market_open(now) else None,
    }


@never_cache
@require_GET
def decision(request):
    auth = protected(request)
    if isinstance(auth, JsonResponse):
        return auth
    try:
        # Every user sees the same cards, so one build serves all requests for DECISION_TTL seconds.
        payload = remember("decision:payload", DECISION_TTL, decision_payload)
        return JsonResponse({"type": "success", **payload, "now": int(time.time())})
    except (OSError, KeyError):
        return JsonResponse({"type": "error", "message": "Market data is unavailable right now."}, status=503)
