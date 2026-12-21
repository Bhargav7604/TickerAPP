"""Read-only stock derivatives and index options, with separate catalogues."""
import datetime as dt
import hashlib
import math
import re
import time
import weakref
from datetime import timedelta
from zoneinfo import ZoneInfo

import pandas as pd
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from . import last_values, market_data, price_store
from .market_hours import fno_close
from .live_cache import safe_add, safe_delete, safe_get, safe_get_many, safe_set, safe_set_many
from .market_contracts import CONTRACT_MONTH_INDEX, CONTRACT_NAMES, get_master_contract, market_today, resolve_contract_rows
from .models import KiteSettings
from .views import protected

IST = ZoneInfo("Asia/Kolkata")
MAX_CONTRACTS = 64   # B12: an ATM ±15 option page is 62 contracts (31 strikes, CE and PE), plus the selected one
OPTION_STRIKES_EACH_SIDE = 15   # B12: option lists open at ATM with 15 strikes on each side
OPTION_PAGE = 49
CONTRACT_LOOKUP_LIMIT = 200  # one contracts call resolves every saved watchlist (10 lists of up to 50, deduplicated)
# Chart interval -> (Kite interval, seconds a fetched chart stays fresh)
CHART_INTERVALS = {"1": ("minute", 30), "5": ("5minute", 60), "15": ("15minute", 120), "day": ("day", 900)}
INTRADAY_LOOKBACK_DAYS = 7   # intraday charts show the latest session within a week, so weekends and holidays still chart
DAILY_LOOKBACK_DAYS = 180
# The two shared broker caches: REST quotes and REST candle history. Each paces its own calls across all workers.
QUOTE_CACHE_ID = 2
HISTORY_CACHE_ID = 3
BROKER_PACE = {QUOTE_CACHE_ID: 1.05, HISTORY_CACHE_ID: 0.34}  # Zerodha: ~1 quote call/s, ~3 history calls/s
BROKER_LOCK_SECONDS = 15     # longest one fetch may hold its cache's lock
BROKER_WAIT_STEPS = 12       # 12 × 0.1 s a request waits for another worker's fetch
BROKER_RETENTION = 600       # entries older than this are gone, as before
BROKER_ERROR_COOLDOWN = 5    # after a broker error, wait before trying again
INDEX_OPTION_EXCHANGES = {"NIFTY": "NFO", "BANKNIFTY": "NFO", "FINNIFTY": "NFO", "MIDCPNIFTY": "NFO", "SENSEX": "BFO", "BANKEX": "BFO"}


def stock_derivative_mask(frame):
    cash_symbols = set(frame.loc[
        (frame["exchange"] == "NSE") & (frame["instrument_type"] == "EQ"), "tradingsymbol"
    ])
    return (
        (frame["exchange"] == "NFO")
        & frame["segment"].isin(["NFO-FUT", "NFO-OPT"])
        & frame["instrument_type"].isin(["FUT", "CE", "PE"])
        & frame["name"].isin(cash_symbols)
    )


_catalogues = {}


def catalogue(index_options=False):
    """Stock derivatives, or index options, from the master contract list. Filtered once per process for each
    master-file version and day (the list has ~42,000 rows); callers only read the result."""
    frame = get_master_contract()
    key = (id(frame), index_options, market_today())
    hit = _catalogues.get(key)
    if hit and hit[0]() is frame:  # the same table, not a new one that reused a freed object's id
        return hit[1]
    if len(_catalogues) > 8:
        _catalogues.clear()
    result = _filter_catalogue(frame, index_options)
    _catalogues[key] = (weakref.ref(frame), result)
    return result


def _filter_catalogue(frame, index_options):
    if index_options:
        return frame[
            frame["name"].isin(INDEX_OPTION_EXCHANGES)
            & frame["exchange"].eq(frame["name"].map(INDEX_OPTION_EXCHANGES))
            & frame["segment"].eq(frame["exchange"] + "-OPT")
            & frame["instrument_type"].isin(["CE", "PE"])
            & (frame["expiry"] >= pd.Timestamp(market_today()))
            & (frame["lot_size"] > 0)
        ]
    if "stock_derivative" not in frame:
        return frame.iloc[0:0]
    return frame[
        frame["stock_derivative"].eq(True)
        & frame["exchange"].eq("NFO")
        & frame["segment"].isin(["NFO-FUT", "NFO-OPT"])
        & frame["instrument_type"].isin(["FUT", "CE", "PE"])
        & (frame["expiry"] >= pd.Timestamp(market_today()))
        & (frame["lot_size"] > 0)
    ]


def contract(row):
    return {
        "id": row["exchange"] + ":" + row["tradingsymbol"], "symbol": row["tradingsymbol"],
        "underlying": row["name"], "kind": row["instrument_type"],
        "expiry": row["expiry"].date().isoformat(), "strike": float(row["strike"]),
        "lotSize": int(row["lot_size"]), "tickSize": float(row["tick_size"]),
    }


def contract_records(rows):
    """contract() for a whole frame at once: the futures list has ~600 rows, and iterrows was most of its time."""
    if rows.empty:
        return []
    return pd.DataFrame({
        "id": rows["exchange"] + ":" + rows["tradingsymbol"], "symbol": rows["tradingsymbol"],
        "underlying": rows["name"], "kind": rows["instrument_type"],
        "expiry": rows["expiry"].dt.strftime("%Y-%m-%d"), "strike": rows["strike"].astype(float),
        "lotSize": rows["lot_size"].astype(int), "tickSize": rows["tick_size"].astype(float),
    }).to_dict("records")


def read_ids(request, limit=MAX_CONTRACTS):
    ids = list(dict.fromkeys(filter(None, request.GET.get("ids", "").split(","))))
    if len(ids) > limit or any(len(value) > 100 for value in ids):
        raise ValueError(f"Select no more than {limit} contracts.")
    return ids


def selected_rows(ids, index_options=False):
    frame = catalogue(index_options)
    rows = frame[(frame["exchange"] + ":" + frame["tradingsymbol"]).isin(ids)]
    if len(rows) != len(ids):
        raise ValueError("A contract is expired or unavailable. Refresh the contract list.")
    return rows


def failure(message, status=400):
    return JsonResponse({"type": "error", "message": message}, status=status)


def option_contracts(rows, params, index_options=False):
    rows = rows[rows["instrument_type"].isin(["CE", "PE"])]
    stocks = sorted(rows["name"].unique().tolist())
    if index_options:
        stocks = [name for name in INDEX_OPTION_EXCHANGES if name in stocks]
    default = "NIFTY" if index_options else "RELIANCE"
    subject = "index" if index_options else "stock"
    underlying = params.get("underlying") or (default if default in stocks else next(iter(stocks), ""))
    if underlying and underlying not in stocks:
        raise ValueError(f"Select an available {subject}.")
    rows = rows[rows["name"].eq(underlying)]
    expiries = sorted(rows["expiry"].dt.strftime("%Y-%m-%d").unique().tolist())
    expiry = params.get("expiry") or next(iter(expiries), "")
    if expiry and expiry not in expiries:
        raise ValueError(f"Select an available expiry for this {subject}.")
    rows = rows[rows["expiry"].dt.strftime("%Y-%m-%d").eq(expiry)]
    strikes = sorted(float(value) for value in rows["strike"].unique())
    strike = params.get("strike", "")
    atm = option_atm(underlying, strikes, index_options)
    if strike == "" and atm is not None:
        centre = strikes.index(atm)
        window = strikes[max(0, centre - OPTION_STRIKES_EACH_SIDE):centre + OPTION_STRIKES_EACH_SIDE + 1]
        rows = rows[rows["strike"].isin(window)]
    if strike != "":
        strike = float(strike)
        if strike not in strikes:
            raise ValueError("Select an available strike for this expiry.")
        rows = rows[rows["strike"].eq(strike)]
    side = params.get("option_type", "all")
    if side not in ("all", "CE", "PE"):
        raise ValueError("Invalid option type.")
    if side != "all":
        rows = rows[rows["instrument_type"].eq(side)]
    page = int(params.get("page", "0"))
    if page < 0 or page > 10000:
        raise ValueError("Invalid options page.")
    rows = rows.sort_values(["strike", "instrument_type"])
    size = max(OPTION_PAGE, len(rows)) if strike == "" and atm is not None else OPTION_PAGE   # the ATM window is one page
    return JsonResponse({"type": "success", "contracts": contract_records(rows.iloc[page * size:(page + 1) * size]),
                         "total": len(rows), "pageSize": size, "asOf": market_today().isoformat(),
                         "filters": {"indices" if index_options else "stocks": stocks, "expiries": expiries, "strikes": strikes,
                                     "underlying": underlying, "expiry": expiry, "strike": strike, "atm": atm,
                                     "eachSide": OPTION_STRIKES_EACH_SIDE if atm is not None else None}})


def option_atm(underlying, strikes, index_options):
    """B12: the listed strike nearest the underlying's spot (index spot from the shared price store, a stock's last price from
    the shared board snapshot), or None when no price is known yet; the list then starts from the lowest strike as before."""
    if not strikes or not underlying:
        return None
    try:
        if index_options:
            entry = price_store.spot(underlying.lower())
            spot = entry["price"] if entry else None
        else:
            from .breadth import snapshot_rows
            spot = (snapshot_rows()[0].get(underlying) or {}).get("ltp")
    except Exception:
        spot = None
    if not spot:
        return None
    return min(strikes, key=lambda strike: abs(strike - spot))


@never_cache
@require_GET
def contracts(request, index_options=False):
    auth = protected(request)
    if isinstance(auth, JsonResponse):
        return auth
    try:
        rows = catalogue(index_options)
        ids = read_ids(request, CONTRACT_LOOKUP_LIMIT)
        if ids:
            rows = rows[(rows["exchange"] + ":" + rows["tradingsymbol"]).isin(ids)]
        else:
            kind = request.GET.get("kind", "options" if index_options else "FUT")
            if kind == "options":
                return option_contracts(rows, request.GET, index_options)
            if index_options and kind == "FUT":
                raise ValueError("Only index options are available in this view.")
            if kind not in ("FUT", "CE", "PE", "all"):
                raise ValueError("Invalid contract type.")
            if kind != "all":
                rows = rows[rows["instrument_type"].eq(kind)]
            query = re.sub(r"(?<=\d),(?=\d)", "", request.GET.get("q", "").strip().upper()[:80])
            search = rows["name"] + " " + rows["tradingsymbol"] + " " + rows["instrument_type"] + " " + rows["strike"].astype(str)
            for word in query.split():
                rows = rows[rows["instrument_type"].eq(word)] if word in ("FUT", "CE", "PE") else rows[search.loc[rows.index].str.contains(word, regex=False, na=False)]
        rows = rows.sort_values(["name", "expiry", "strike", "instrument_type"])
        total = len(rows)
        limit = 1000 if not index_options and request.GET.get("kind", "FUT") == "FUT" else 50
        return JsonResponse({"type": "success", "contracts": contract_records(rows.head(limit)),
                             "total": total, "asOf": market_today().isoformat(),
                             "message": "" if total else "No matching contracts. The daily instrument catalogue may need refreshing."})
    except ValueError as exc:
        return failure(str(exc))
    except (OSError, KeyError):
        return failure("Instrument catalogue unavailable. Ask the administrator to refresh it.", 503)


def number(value):
    return float(value) if isinstance(value, (int, float)) and math.isfinite(value) else None


def price(value):
    # Kite sends 0 for open/high/low/average_price when a contract has not traded today.
    value = number(value)
    return value if value and value > 0 else None


def timestamp(value):
    # Never-traded contracts carry a Unix-epoch last_trade_time.
    if not isinstance(value, dt.datetime) or value.year < 2000:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=IST)
    return value.isoformat()


def quote_payload(raw, lot_size):
    ltp = number(raw.get("last_price"))
    ohlc = {key: price(raw.get("ohlc", {}).get(key)) for key in ("open", "high", "low", "close")}
    close = ohlc["close"]
    depth = {}
    for side in ("buy", "sell"):
        depth[side] = [{"price": number(level.get("price")),
                        "lots": number(level.get("quantity")) / lot_size}
                       for level in raw.get("depth", {}).get(side, [])[:5]
                       if number(level.get("quantity")) is not None and (number(level.get("price")) or 0) > 0]
    return {
        "ltp": ltp, "change": (ltp - close) if close and ltp is not None else None,
        "changePct": (ltp / close - 1) * 100 if close and ltp is not None else None,
        "volumeLots": number(raw.get("volume")) / lot_size if number(raw.get("volume")) is not None else None,
        "oiLots": number(raw.get("oi")) / lot_size if number(raw.get("oi")) is not None else None,
        "bid": depth["buy"][0]["price"] if depth["buy"] else None,
        "ask": depth["sell"][0]["price"] if depth["sell"] else None,
        "depth": depth, "ohlc": ohlc, "vwap": price(raw.get("average_price")),
        "quotedAt": timestamp(raw.get("timestamp")), "lastTradeAt": timestamp(raw.get("last_trade_time")),
    }


def broker():
    credentials = KiteSettings.objects.order_by("-updated_at", "-id").first()
    if not credentials or not credentials.api_key or not credentials.access_token:
        return None, None
    session = hashlib.sha256((credentials.api_key + ":" + credentials.access_token).encode()).hexdigest()
    # A1: the client comes from the data module, which drops instruments of switched-off segments.
    return market_data.connect(credentials.api_key, credentials.access_token), session


def broker_entry_key(cache_id, session, key):
    """One shared-cache entry per broker result; the session is part of the name, so a new login starts fresh."""
    return f"broker:{cache_id}:{session[:16]}:" + hashlib.blake2b(key.encode(), digest_size=12).hexdigest()


LAST_GOOD_TTL = 10 * 24 * 3600  # a long weekend plus holidays


def last_entry_key(cache_id, key):
    """The last good result of a key from any session: kept after the session expires, unlike broker_entry_key."""
    return f"broker-last:{cache_id}:" + hashlib.blake2b(key.encode(), digest_size=12).hexdigest()


def last_broker_results(cache_id, keys):
    """21 Dec 2026: the last good result of each key, {key: {"at", "data"}}. Pages show these while the market is closed,
    the broker session has expired or the broker fails, so a price never turns into 0 or an empty screen."""
    names = {key: last_entry_key(cache_id, key) for key in keys}
    found = safe_get_many(list(names.values())) if names else {}
    return {key: found[name] for key, name in names.items() if found.get(name) and found[name].get("data") is not None}


def _fresh(entry, ttl, now):
    return entry is not None and now - entry["at"] < ttl


def cached_broker_result(cache_id, session, keys, ttl, fetch):
    """Broker results shared by every worker through the cache, one entry per key.

    Only stale or missing keys are fetched. Fetches for one cache id run one at a time and at least
    BROKER_PACE[cache_id] seconds apart across all workers (Zerodha's REST limits). A request whose keys are being
    fetched by another worker waits up to BROKER_WAIT_STEPS × 0.1 s for them instead of returning empty-handed.
    ttl may be a function of the key.
    """
    ttl_for = ttl if callable(ttl) else (lambda key: ttl)
    names = {key: broker_entry_key(cache_id, session, key) for key in keys}
    lock, pace, cooldown = f"broker:{cache_id}:lock", f"broker:{cache_id}:next", f"broker:{cache_id}:cooldown"

    def load(wanted):
        found = safe_get_many([names[key] for key in wanted])
        return {key: found[names[key]] for key in wanted if found.get(names[key]) is not None}

    entries = load(keys)
    for step in range(BROKER_WAIT_STEPS + 1):
        now = time.time()
        missing = [key for key in keys if not _fresh(entries.get(key), ttl_for(key), now)]
        if not missing or safe_get(cooldown):
            break
        if now >= (safe_get(pace) or 0) and safe_add(lock, 1, BROKER_LOCK_SECONDS):
            try:
                entries.update(load(missing))  # another worker may have just fetched them
                missing = [key for key in keys if not _fresh(entries.get(key), ttl_for(key), time.time())]
                if missing:
                    safe_set(pace, time.time() + BROKER_PACE[cache_id], 60)
                    values = fetch(missing)
                    fetched_at = time.time()
                    safe_set(pace, fetched_at + BROKER_PACE[cache_id], 60)  # a fetch of several batches ends later
                    # An omitted broker result is stored as None ("unavailable"), never replaced with an old value.
                    fresh = {key: {"at": fetched_at, "data": values.get(key)} for key in missing}
                    safe_set_many({names[key]: value for key, value in fresh.items()}, BROKER_RETENTION)
                    safe_set_many({last_entry_key(cache_id, key): value for key, value in fresh.items() if value["data"] is not None},
                                  LAST_GOOD_TTL)
                    entries.update(fresh)
            except Exception:
                safe_set(cooldown, 1, BROKER_ERROR_COOLDOWN)
                # An expired session or a broker error: the last good results, if there are any, instead of an error.
                fallback = {**last_broker_results(cache_id, missing), **{key: entries[key] for key in missing if key in entries}}
                if not fallback:
                    raise
                entries.update(fallback)
            finally:
                safe_delete(lock)
            break
        if step == BROKER_WAIT_STEPS:
            break
        time.sleep(0.1)
        entries.update(load(missing))
    absent = [key for key in keys if key not in entries]
    if absent:
        entries.update(last_broker_results(cache_id, absent))  # cooling down after an error, or still being fetched
    return {key: value for key, value in entries.items() if key in names}


def paced_broker_call(cache_id, call, wait=8.0):
    """One broker call taken in turn with every worker's cached fetches (same lock and pace), for background jobs
    that must not be skipped. Raises TimeoutError when the broker stays busy for `wait` seconds."""
    lock, pace = f"broker:{cache_id}:lock", f"broker:{cache_id}:next"
    deadline = time.time() + wait
    while True:
        now = time.time()
        if now >= (safe_get(pace) or 0) and safe_add(lock, 1, BROKER_LOCK_SECONDS):
            try:
                safe_set(pace, now + BROKER_PACE[cache_id], 60)
                return call()
            finally:
                safe_set(pace, time.time() + BROKER_PACE[cache_id], 60)
                safe_delete(lock)
        if now >= deadline:
            raise TimeoutError("The broker stayed busy.")
        time.sleep(0.05)


def cache_retry_ms(cache_id, entries, keys, ttl):
    """None when every key is fresh; else how soon the browser should ask again (until the next allowed fetch)."""
    now = time.time()
    if all(_fresh(entries.get(key), ttl, now) for key in keys):
        return None
    next_at = safe_get(f"broker:{cache_id}:next") or now
    return max(250, min(1500, math.ceil((next_at - now) * 1000)))


@never_cache
@require_GET
def quotes(request, index_options=False):
    auth = protected(request)
    if isinstance(auth, JsonResponse):
        return auth
    try:
        ids = read_ids(request)
        # B1: NIFTY spot from the shared price store, with its time, as Home, Option Chain and Straddle show it.
        spot = price_store.public(price_store.spot("nifty"))
        if not ids:
            return JsonResponse({"type": "success", "quotes": {}, "status": "empty", "spot": spot})
        rows = selected_rows(ids, index_options)
        client, session = broker()
        if not client:
            # No session (market closed, session expired): the last quotes received, with their time.
            last = last_broker_results(QUOTE_CACHE_ID, ids)
            data = {key: {**value["data"], "fetchedAt": value["at"], "stale": True} for key, value in last.items()}
            return JsonResponse({"type": "success", "quotes": data, "status": "closed" if data else "offline", "spot": spot,
                                 "message": "" if data else "Live prices are not available right now."})
        lots = {row["exchange"] + ":" + row["tradingsymbol"]: int(row["lot_size"]) for _, row in rows.iterrows()}
        def fetch(missing):
            raw = client.quote(missing)
            return {key: quote_payload(value, lots[key]) for key, value in raw.items() if key in lots}
        entries = cached_broker_result(QUOTE_CACHE_ID, session, ids, 3, fetch)
        data = {key: {**value["data"], "fetchedAt": value["at"], "stale": time.time() - value["at"] > 15}
                for key, value in entries.items() if value["data"] is not None}
        retry = cache_retry_ms(QUOTE_CACHE_ID, entries, ids, 3)
        unavailable = [key for key, value in entries.items() if value["data"] is None]
        return JsonResponse({"type": "success", "quotes": data, "status": "waiting" if retry else "ready", "spot": spot,
                             "retryAfterMs": retry, "unavailableIds": unavailable})
    except ValueError as exc:
        return failure(str(exc))
    except Exception:
        return failure("Quotes unavailable. Check the broker session and market-data access in admin.", 503)


def chart_interval(request):
    value = request.GET.get("interval", "5")
    if value not in CHART_INTERVALS:
        raise ValueError("Select a 1, 5 or 15 minute or a daily chart.")
    return value


def candle_response(row, interval="5"):
    """Candles for one contract; without a session or after a broker error, the last candles received (21 Dec 2026)."""
    key = f"candles:{row['exchange']}:{row['tradingsymbol']}:{CHART_INTERVALS[interval][0]}"
    try:
        payload = candle_payload(row, interval)
    except Exception:
        last = last_values.shown(key)
        if last is None:
            raise
        return JsonResponse({"type": "success", **last})
    return JsonResponse({"type": "success", **last_values.with_last(key, payload, lambda data: bool(data["candles"]))})


def candle_payload(row, interval="5"):
    """Candles for one contract through the shared rate-limited cache: the latest session's 1, 5 or 15 minute
    candles (today's while the market is open; the last trading day before it opens, on weekends and holidays),
    or about six months of daily candles."""
    client, session = broker()
    if not client:
        return {"candles": [], "message": "The chart is not available right now."}
    kite_interval, ttl = CHART_INTERVALS[interval]
    now = dt.datetime.now(IST)
    if interval == "day":
        start = (now - timedelta(days=DAILY_LOOKBACK_DAYS)).replace(hour=0, minute=0, second=0, microsecond=0)
        end = now
    else:
        start = (now - timedelta(days=INTRADAY_LOOKBACK_DAYS)).replace(hour=9, minute=15, second=0, microsecond=0)
        close = fno_close(now.date())
        end = min(now, now.replace(hour=close.hour, minute=close.minute, second=0, microsecond=0))
    key = f"{row['exchange']}:{row['tradingsymbol']}:{kite_interval}:{now.date().isoformat()}"

    def fetch(_):
        candles = [candle for candle in client.historical_data(int(row["instrument_token"]), start, end, kite_interval, oi=True)
                   if number(candle.get("close")) is not None and number(candle.get("volume")) is not None]
        if interval != "day" and candles:
            session_day = max(candle["date"].date() for candle in candles)
            candles = [candle for candle in candles if candle["date"].date() == session_day]
        return {key: [{"time": int(candle["date"].timestamp()), "close": number(candle.get("close")),
                       "open": number(candle.get("open")), "high": number(candle.get("high")),
                       "low": number(candle.get("low")),
                       "volume": number(candle.get("volume")) / int(row["lot_size"])}
                      for candle in candles]}
    entries = cached_broker_result(HISTORY_CACHE_ID, session, [key], ttl, fetch)
    candles = entries.get(key, {}).get("data") or []
    session_day = (pd.Timestamp(candles[-1]["time"], unit="s", tz="Asia/Kolkata").date().isoformat()
                   if candles and interval != "day" else None)
    return {"symbol": row["tradingsymbol"], "interval": interval, "candles": candles,
            "session": session_day, "retryAfterMs": cache_retry_ms(HISTORY_CACHE_ID, entries, [key], ttl),
            "message": "" if key in entries else "Loading chart. Please wait."}


@never_cache
@require_GET
def history(request, index_options=False):
    auth = protected(request)
    if isinstance(auth, JsonResponse):
        return auth
    try:
        ids = read_ids(request)
        if len(ids) != 1:
            raise ValueError("Select one contract for the chart.")
        return candle_response(selected_rows(ids, index_options).iloc[0], chart_interval(request))
    except ValueError as exc:
        return failure(str(exc))
    except Exception:
        return failure("Chart unavailable. Historical-data access or a fresh broker session may be required.", 503)


@never_cache
@require_GET
def index_future_history(request):
    """Candles for the Home chart: the NIFTY, BANKNIFTY or SENSEX future of the chosen month."""
    auth = protected(request)
    if isinstance(auth, JsonResponse):
        return auth
    index_key, contract_month = request.GET.get("index", ""), request.GET.get("contract", "current")
    if index_key not in CONTRACT_NAMES or contract_month not in CONTRACT_MONTH_INDEX:
        return failure("Select NIFTY, BANKNIFTY or SENSEX and a contract month.")
    try:
        row = resolve_contract_rows().get((contract_month, index_key))
        if row is None:
            return failure("This futures contract is not in the contract list yet.", 503)
        return candle_response(row)
    except Exception:
        return failure("Chart unavailable. Historical-data access or a fresh broker session may be required.", 503)
