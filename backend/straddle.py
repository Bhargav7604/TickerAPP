"""Straddle and strangle prices through the session, for every option index and its nearest expiries.

ATM is the strike nearest the synthetic future (strike + call - put at the strike nearest spot), so a gap between spot and
futures never picks the wrong strike. OTM n pairs the call n strikes above ATM with the put n strikes below; ITM 1 pairs
the call one strike below with the put one strike above.

The day is drawn from the one-minute recordings (straddle_recorder) and, for days before those existed, from the OI
recorder's three-minute snapshots. While the market is open a live quote (the shared three-second cache) adds the latest
point and the strike table. The straddle VWAP is the sum of the ATM call's and put's average traded prices.
"""
import datetime as dt
import threading
from bisect import bisect_left

from django.db.models import Count, Max
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.gzip import gzip_page
from django.views.decorators.http import require_GET

from . import price_store, switches
from .board_tracker import SNAPSHOT_ID as BOARD_SNAPSHOT_ID
from .equity import QUOTE_CACHE_ID, broker, cached_broker_result, catalogue
from .live_cache import read_feed, remember, safe_get
from .logger import log
from .market_contracts import MARKET_TZ, market_today
from .market_hours import EXPIRING_CONTRACT_CLOSE, fno_close
from .models import OptionOISnapshot, StraddleMinute
from .oi_analysis import LIVE_KEY_PREFIX, LIVE_QUOTE_TTL, NO_DATA, day_snapshots, epoch, live_quote_fetcher, live_spot, parse_request
from .oi_recorder import INDEX_CHOICE_MESSAGE, OPTION_INDEXES, SPOT_KEYS, is_recording_time, select_strikes
from .views import protected

# (line, offset): the call sits `offset` strikes above ATM and the put `offset` strikes below.
LINES = (("ITM1", -1), ("ATM", 0)) + tuple((f"OTM{n}", n) for n in range(1, 8))
LIVE_STRIKES_EACH_SIDE = 9   # OTM 7 needs seven strikes either side of ATM, and ATM can sit a strike away from spot
TABLE_STRIKES_EACH_SIDE = 15   # B12: the strike table opens at ATM with 15 strikes on each side
EXPIRIES_SHOWN = 3
CLOSE_WINDOW = dt.timedelta(minutes=30)   # NSE settles F&O closing prices on the last half hour's trades
SERIES_TTL = 600
WATCH_TTL = 60
SERIES_CACHE_SIZE = 40
SERIES_FIELDS = ("spot", "synthetic", "atm", "ce", "pe", "ceOi", "peOi", "vwap", "vix")
_series_cache = {}
_series_lock = threading.Lock()


def nearest(strikes, price):
    """Index of the strike nearest a price in a sorted list."""
    position = bisect_left(strikes, price)
    return min((i for i in (position - 1, position) if 0 <= i < len(strikes)), key=lambda i: abs(strikes[i] - price))


def atm_and_synthetic(strikes, prices, spot):
    """(index of the ATM strike, synthetic future) from {(strike, "CE"|"PE"): price}. No call/put pair falls back to spot."""
    if not strikes or spot is None:
        return None, None
    near = nearest(strikes, spot)
    call, put = prices.get((strikes[near], "CE")), prices.get((strikes[near], "PE"))
    synthetic = round(strikes[near] + call - put, 2) if call is not None and put is not None else None
    return nearest(strikes, synthetic if synthetic is not None else spot), synthetic


def ladder(strikes, prices, atm):
    """The ITM 1, ATM and OTM 1-7 rows: each call and put strike, their prices and the pair's total."""
    rows = []
    for key, offset in LINES:
        call_at, put_at = atm + offset, atm - offset
        if not (0 <= call_at < len(strikes) and 0 <= put_at < len(strikes)):
            rows.append({"key": key, "ceStrike": None, "ce": None, "peStrike": None, "pe": None, "total": None})
            continue
        call, put = prices.get((strikes[call_at], "CE")), prices.get((strikes[put_at], "PE"))
        rows.append({"key": key, "ceStrike": strikes[call_at], "ce": call, "peStrike": strikes[put_at], "pe": put,
                     "total": round(call + put, 2) if call is not None and put is not None else None})
    return rows


def pack_ladder(rows):
    """The ladder as stored with each minute: {key: [call strike, call, put strike, put, total]}."""
    return {row["key"]: [row["ceStrike"], row["ce"], row["peStrike"], row["pe"], row["total"]] for row in rows}


def unpack_ladder(lines):
    rows = []
    for key, _ in LINES:
        value = (lines or {}).get(key)
        if isinstance(value, list) and len(value) == 5:
            rows.append({"key": key, "ceStrike": value[0], "ce": value[1], "peStrike": value[2], "pe": value[3], "total": value[4]})
        else:
            rows.append({"key": key, "ceStrike": None, "ce": None, "peStrike": None, "pe": None,
                         "total": value if isinstance(value, (int, float)) else None})
    return rows


def line_total(lines, key="ATM"):
    return next((row["total"] for row in unpack_ladder(lines) if row["key"] == key), None)


def pair_sum(first, second):
    return round(first + second, 2) if first is not None and second is not None else None


def point(at, strikes, prices, spot, ois=None, averages=None, vix=None):
    """One moment of the day: spot, synthetic, ATM, the ladder, the ATM legs' OI and the straddle VWAP."""
    atm, synthetic = atm_and_synthetic(strikes, prices, spot)
    if atm is None:
        return None
    ois, averages, strike = ois or {}, averages or {}, strikes[atm]
    return {"at": at, "spot": spot, "synthetic": synthetic, "atm": strike, "rows": ladder(strikes, prices, atm),
            "ce": prices.get((strike, "CE")), "pe": prices.get((strike, "PE")),
            "ceOi": ois.get((strike, "CE")), "peOi": ois.get((strike, "PE")),
            "vwap": pair_sum(averages.get((strike, "CE")), averages.get((strike, "PE"))), "vix": vix}


def strike_table(strikes, prices, ois, atm, each_side=TABLE_STRIKES_EACH_SIDE):
    """CE OI, CE, strike, PE, PE OI and straddle for the strikes around ATM; flags ATM and the cheapest straddle."""
    if atm not in strikes:
        return []
    centre = strikes.index(atm)
    rows = []
    for strike in strikes[max(0, centre - each_side):centre + each_side + 1]:
        call, put = prices.get((strike, "CE")), prices.get((strike, "PE"))
        rows.append({"strike": strike, "ce": call, "pe": put, "ceOi": ois.get((strike, "CE")), "peOi": ois.get((strike, "PE")),
                     "straddle": pair_sum(call, put), "atm": strike == atm, "lowest": False})
    priced = [row for row in rows if row["straddle"] is not None]
    if priced:
        min(priced, key=lambda row: row["straddle"])["lowest"] = True
    return rows


def empty_series():
    return {"times": [], **{field: [] for field in SERIES_FIELDS}, "lines": {key: [] for key, _ in LINES}}


def append_point(series, current):
    series["times"].append(current["at"])
    for field in SERIES_FIELDS:
        series[field].append(current.get(field))
    totals = {row["key"]: row["total"] for row in current["rows"]}
    for key, _ in LINES:
        series["lines"][key].append(totals.get(key))


def copy_series(series):
    return {"times": [*series["times"]], **{field: [*series[field]] for field in SERIES_FIELDS},
            "lines": {key: [*values] for key, values in series["lines"].items()}}


def build_series(buckets):
    """(series, last point) from the three-minute OI snapshots {bucket_time: {(strike, type): snapshot}}."""
    strikes = sorted({strike for snaps in buckets.values() for strike, _ in snaps})
    series, last = empty_series(), None
    for bucket_time, snaps in buckets.items():
        prices = {item: row.ltp for item, row in snaps.items() if row.ltp}
        ois = {item: row.oi for item, row in snaps.items()}
        spot = next((row.underlying for row in snaps.values() if row.underlying), None)
        current = point(epoch(bucket_time), strikes, prices, spot, ois)
        if current is None:
            continue
        append_point(series, current)
        last = current
    return series, last


def day_range(day):
    start = dt.datetime.combine(day, dt.time.min)
    return start, start + dt.timedelta(days=1)


def cached_series(index_key, expiry, day):
    """The day's three-minute series, rebuilt only when the recorder or its history backfill has added rows."""
    start, end = day_range(day)
    stamp = tuple(OptionOISnapshot.objects.filter(index_key=index_key, expiry=expiry, bucket_time__gte=start, bucket_time__lt=end)
                  .aggregate(latest=Max("bucket_time"), rows=Count("id")).values())
    key = (index_key, expiry, day)
    with _series_lock:
        hit = _series_cache.get(key)
        if hit and hit[0] == stamp:
            return hit[1]
    value = build_series(day_snapshots(index_key, expiry, day))
    with _series_lock:
        _series_cache[key] = (stamp, value)
        while len(_series_cache) > SERIES_CACHE_SIZE:
            _series_cache.pop(next(iter(_series_cache)))
    return value


def clear_cache():
    with _series_lock:
        _series_cache.clear()


def minute_point(row):
    return {"at": epoch(row["minute"]), "spot": row["spot"], "synthetic": row["synthetic"], "atm": row["atm"],
            "ce": row["ce"], "pe": row["pe"], "ceOi": row["ce_oi"], "peOi": row["pe_oi"],
            "vwap": pair_sum(row["ce_avg"], row["pe_avg"]), "vix": row["vix"], "rows": unpack_ladder(row["lines"])}


def build_minute_series(index_key, expiry, day):
    start, end = day_range(day)
    rows = StraddleMinute.objects.filter(index_key=index_key, expiry=expiry, minute__gte=start, minute__lt=end).order_by("minute").values()
    series, last = empty_series(), None
    for row in rows:
        last = minute_point(row)
        append_point(series, last)
    return series, last


def minute_series(index_key, expiry, day):
    """(series, last point) from the one-minute recordings, or None when that day has none."""
    start, end = day_range(day)
    stamp = StraddleMinute.objects.filter(index_key=index_key, expiry=expiry, minute__gte=start, minute__lt=end) \
        .aggregate(latest=Max("minute"), rows=Count("id"))
    if not stamp["rows"]:
        return None
    key = f"straddle:series:{index_key}:{expiry}:{day}:{stamp['latest']:%H%M}:{stamp['rows']}"
    return remember(key, SERIES_TTL, lambda: build_minute_series(index_key, expiry, day))


def recorded_days(index_key, expiry):
    days = set(StraddleMinute.objects.filter(index_key=index_key, expiry=expiry).dates("minute", "day"))
    days |= set(OptionOISnapshot.objects.filter(index_key=index_key, expiry=expiry).dates("bucket_time", "day"))
    return sorted(days, reverse=True)


def board_vix():
    """India VIX from the board feed, which streams it, or None."""
    snapshot, age = read_feed(BOARD_SNAPSHOT_ID)
    if snapshot and age is not None and age < 120:
        return next((index.get("ltp") for index in snapshot.get("indices", []) if index.get("key") == "INDIAVIX"), None)
    return None


def live_point(index_key, expiry):
    """The ladder and strike table from live quotes, or None when Zerodha is not connected or the expiry is not listed."""
    client, session = broker()
    if not client:
        return None
    frame = catalogue(index_options=True)
    listed = frame[frame["name"].eq(OPTION_INDEXES[index_key]) & frame["expiry"].dt.date.eq(expiry)]
    if listed.empty:
        return None
    spot_key = LIVE_KEY_PREFIX + SPOT_KEYS[index_key]
    every = {f"{LIVE_KEY_PREFIX}{row.exchange}:{row.tradingsymbol}": (float(row.strike), row.instrument_type) for row in listed.itertuples()}
    spot = live_spot(index_key)
    if spot is None:
        # Nothing streamed or recorded yet: one request prices the index with the whole expiry (a few hundred quotes at most),
        # since a second request straight after would land in the shared cache's cooldown.
        names = every
    else:
        # The page quotes enough strikes for the ±15 table; the three-minute recorder keeps its own narrower set.
        chosen = set(select_strikes([strike for strike, _ in every.values()], spot,
                                    each_side=max(LIVE_STRIKES_EACH_SIDE, TABLE_STRIKES_EACH_SIDE)))
        names = {key: item for key, item in every.items() if item[0] in chosen}
    entries = cached_broker_result(QUOTE_CACHE_ID, session, [spot_key, *names], LIVE_QUOTE_TTL, live_quote_fetcher(client))
    prices, ois, averages = {}, {}, {}
    for key, item in names.items():
        data = (entries.get(key) or {}).get("data") or {}
        if data.get("ltp"):
            prices[item] = data["ltp"]
            ois[item] = data.get("oi")
            averages[item] = data.get("avg") or None
    fetched = [entry["at"] for key, entry in entries.items() if key != spot_key and entry.get("data")]
    if not prices or not fetched:
        return None
    stored = price_store.spot(index_key)  # B1: the shared store's spot, as every page shows it
    spot = stored["price"] if stored else ((entries.get(spot_key) or {}).get("data") or {}).get("ltp") or spot
    strikes = sorted({strike for strike, _ in names.values()})
    current = point(int(min(fetched)), strikes, prices, spot, ois, averages, board_vix())
    if current:
        current["table"] = strike_table(strikes, prices, ois, current["atm"])
    return current


def recorded_table(index_key, expiry, day, atm):
    """The strike table from the day's latest three-minute OI snapshot, centred on the given ATM."""
    start, end = day_range(day)
    rows = OptionOISnapshot.objects.filter(index_key=index_key, expiry=expiry, bucket_time__gte=start, bucket_time__lt=end)
    latest = rows.aggregate(latest=Max("bucket_time"))["latest"]
    if latest is None or atm is None:
        return []
    snaps = list(rows.filter(bucket_time=latest).values("strike", "option_type", "ltp", "oi"))
    prices = {(row["strike"], row["option_type"]): row["ltp"] for row in snaps if row["ltp"]}
    ois = {(row["strike"], row["option_type"]): row["oi"] for row in snaps}
    strikes = sorted({row["strike"] for row in snaps})
    return strike_table(strikes, prices, ois, atm) if atm in strikes else strike_table(strikes, prices, ois, strikes[nearest(strikes, atm)])


def close_window(day, expiry):
    """The half hour whose average gives the indicative close: it ends at 15:30 for expiring contracts, else at the F&O close."""
    end = dt.datetime.combine(day, EXPIRING_CONTRACT_CLOSE if day == expiry else fno_close(day))
    return {"from": epoch(end - CLOSE_WINDOW), "to": epoch(end)}


def straddle_payload(index_key, expiry, day=None, now=None):
    now = now or dt.datetime.now(MARKET_TZ)
    today = now.date()
    days = recorded_days(index_key, expiry)
    day = day or (days[0] if days else today)
    source = "1min"
    found = minute_series(index_key, expiry, day) if day in days else None
    if found is None:
        source = "3min"
        found = cached_series(index_key, expiry, day) if day in days else (empty_series(), None)
    series, last = found
    live = None
    if day == today and (is_recording_time(now) or last is None):
        try:
            live = live_point(index_key, expiry)
        except Exception as exc:
            log(f"Straddle live quote unavailable ({type(exc).__name__}: {exc}).", "ERROR")
    if live and (not series["times"] or live["at"] > series["times"][-1]):
        series = copy_series(series)   # the cached series must not grow with every request
        append_point(series, live)
    current = live or last
    if live and live.get("table"):
        table = live["table"]
    else:
        table = recorded_table(index_key, expiry, day, current["atm"]) if current else []
    if current:
        current = {key: value for key, value in current.items() if key != "table"}
    return {"index": index_key, "label": OPTION_INDEXES[index_key], "expiry": expiry.isoformat(), "day": day.isoformat(),
            "days": [item.isoformat() for item in days], "dte": (expiry - today).days, "live": live is not None,
            "source": source, "current": current, "series": series, "table": table, "closeWindow": close_window(day, expiry),
            "marketOpen": is_recording_time(now), "message": "" if current else NO_DATA,
            "spot": price_store.public(price_store.spot(index_key)) if day == today else None}


def straddle_expiries(index_key, today=None):
    """The next three listed expiries, plus any still-open expiry that has recordings."""
    today = today or market_today()
    recorded = set(StraddleMinute.objects.filter(index_key=index_key, expiry__gte=today).values_list("expiry", flat=True).distinct())
    recorded |= set(OptionOISnapshot.objects.filter(index_key=index_key, expiry__gte=today).values_list("expiry", flat=True).distinct())
    try:
        frame = catalogue(index_options=True)
        listed = [expiry for expiry in sorted(frame[frame["name"].eq(OPTION_INDEXES[index_key])]["expiry"].dt.date.unique())
                  if expiry >= today][:EXPIRIES_SHOWN]
    except (OSError, KeyError):
        listed = []
    expiries = sorted(set(listed) | recorded)[:EXPIRIES_SHOWN] if listed else sorted(recorded)[:EXPIRIES_SHOWN]
    return {"expiries": [expiry.isoformat() for expiry in expiries], "recorded": [expiry.isoformat() for expiry in sorted(recorded)]}


def recorded_watch(today):
    """The watch strip from the database: each index's latest minute for its nearest open expiry."""
    from .straddle_recorder import watch_entry   # the recorder imports this module
    indices = {}
    for key in OPTION_INDEXES:
        row = (StraddleMinute.objects.filter(index_key=key, expiry__gte=today).order_by("expiry", "-minute").first())
        if row is not None:
            indices[key] = watch_entry(key, row.expiry, row, today)
            continue
        latest = OptionOISnapshot.objects.filter(index_key=key, expiry__gte=today).order_by("expiry", "-bucket_time") \
            .values_list("expiry", "bucket_time").first()
        if latest is None:
            continue
        snaps = OptionOISnapshot.objects.filter(index_key=key, expiry=latest[0], bucket_time=latest[1])
        prices = {(row.strike, row.option_type): row.ltp for row in snaps if row.ltp}
        spot = next((row.underlying for row in snaps if row.underlying), None)
        current = point(epoch(latest[1]), sorted({strike for strike, _ in prices}), prices, spot)
        if current is None:
            continue
        straddle = next((row["total"] for row in current["rows"] if row["key"] == "ATM"), None)
        indices[key] = {"index": key, "label": OPTION_INDEXES[key], "expiry": latest[0].isoformat(), "dte": (latest[0] - today).days,
                        "spot": spot, "change": None, "changePct": None, "atm": current["atm"], "straddle": straddle,
                        "pctOfSpot": round(straddle / spot * 100, 2) if straddle is not None and spot else None, "at": current["at"]}
    return {"at": max((entry["at"] for entry in indices.values()), default=None), "vix": None, "indices": indices}


def watch_payload(now=None):
    from .straddle_recorder import WATCH_KEY
    now = now or dt.datetime.now(MARKET_TZ)
    today = now.date()
    watch = safe_get(WATCH_KEY)
    if not watch or not watch.get("indices"):
        watch = remember(f"straddle:watch:recorded:{today}", WATCH_TTL, lambda: recorded_watch(today))
    order = list(OPTION_INDEXES)
    # A1: SENSEX and BANKEX leave the list while BSE is switched off.
    rows = sorted((entry for entry in watch["indices"].values() if switches.index_on(entry["index"])), key=lambda entry: order.index(entry["index"]))
    for entry in rows:
        entry["dte"] = (dt.date.fromisoformat(entry["expiry"]) - today).days
    return {"at": watch.get("at"), "vix": watch.get("vix") or board_vix(), "indices": rows, "marketOpen": is_recording_time(now)}


def authorised(request):
    auth = protected(request)
    return auth if isinstance(auth, JsonResponse) else None


@gzip_page
@never_cache
@require_GET
def straddle(request):
    refused = authorised(request)
    if refused:
        return refused
    try:
        index_key, expiry = parse_request(request)
    except ValueError as exc:
        return JsonResponse({"type": "error", "message": str(exc)}, status=400)
    try:
        day = dt.date.fromisoformat(request.GET["day"]) if request.GET.get("day") else None
    except ValueError:
        return JsonResponse({"type": "error", "message": "Select a valid day."}, status=400)
    try:
        return JsonResponse({"type": "success", **straddle_payload(index_key, expiry, day)})
    except (OSError, KeyError):
        return JsonResponse({"type": "error", "message": "Instrument catalogue unavailable."}, status=503)


@never_cache
@require_GET
def expiries(request):
    refused = authorised(request)
    if refused:
        return refused
    index_key = request.GET.get("index", "nifty")
    if index_key not in OPTION_INDEXES:
        return JsonResponse({"type": "error", "message": INDEX_CHOICE_MESSAGE}, status=400)
    return JsonResponse({"type": "success", **straddle_expiries(index_key)})


@gzip_page
@never_cache
@require_GET
def watch(request):
    refused = authorised(request)
    if refused:
        return refused
    return JsonResponse({"type": "success", **watch_payload()})
