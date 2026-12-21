"""Records the ATM straddle and strangles of every option index, for its three nearest expiries, every minute.

One spot + India VIX quote, then the strikes within STRIKES_EACH_SIDE of spot for each index and expiry (two quote
calls of at most 400 instruments), taken in turn with the app's own broker calls. Each index and expiry gets one
StraddleMinute row; the nearest expiry of each index also feeds the watch strip, kept in the shared cache.
"""
import datetime as dt
from collections import defaultdict

from kiteconnect.exceptions import TokenException

from .equity import QUOTE_CACHE_ID, broker, catalogue, paced_broker_call
from .live_cache import safe_set
from .logger import log
from .market_contracts import MARKET_TZ
from .market_hours import OPEN, is_fno_session
from .models import StraddleMinute
from .oi_recorder import OPTION_INDEXES, SPOT_KEYS, select_strikes
from .straddle import LIVE_STRIKES_EACH_SIDE, atm_and_synthetic, ladder, line_total, pack_ladder

EXPIRIES_PER_INDEX = 3
STRIKES_EACH_SIDE = LIVE_STRIKES_EACH_SIDE
QUOTE_BATCH_SIZE = 400          # Zerodha refuses longer requests with "400 Bad request": 500 option names are too long, 450 pass
VIX_KEY = "NSE:INDIA VIX"
WATCH_KEY = "straddle:watch"
WATCH_TTL = 15 * 60
RETENTION_DAYS = 14
UPDATE_FIELDS = ["spot", "spot_close", "synthetic", "atm", "ce", "pe", "ce_oi", "pe_oi", "ce_avg", "pe_avg", "vix", "lines"]


def epoch(moment):
    return int(moment.replace(tzinfo=MARKET_TZ).timestamp())


def quote(client, names):
    """Quotes for any number of instruments, in batches that wait their turn with the app's broker calls."""
    result = {}
    for start in range(0, len(names), QUOTE_BATCH_SIZE):
        batch = names[start:start + QUOTE_BATCH_SIZE]
        result.update(paced_broker_call(QUOTE_CACHE_ID, lambda batch=batch: client.quote(*batch)) or {})
    return result


def watch_entry(key, expiry, row, today):
    straddle = line_total(row.lines)
    change = round(row.spot - row.spot_close, 2) if row.spot is not None and row.spot_close else None
    return {
        "index": key, "label": OPTION_INDEXES[key], "expiry": expiry.isoformat(), "dte": (expiry - today).days,
        "spot": row.spot, "change": change, "changePct": round(change / row.spot_close * 100, 2) if change is not None else None,
        "atm": row.atm, "straddle": straddle,
        "pctOfSpot": round(straddle / row.spot * 100, 2) if straddle is not None and row.spot else None,
        "at": epoch(row.minute),
    }


def record_straddles(now=None, client=None):
    now = now or dt.datetime.now(MARKET_TZ)
    if not is_fno_session(now):
        return 0
    if client is None:
        client, _ = broker()
        if client is None:
            return 0
    today = now.date()
    minute = now.replace(second=0, microsecond=0, tzinfo=None)
    try:
        frame = catalogue(index_options=True)
        spots = quote(client, [*SPOT_KEYS.values(), VIX_KEY])
        vix = (spots.get(VIX_KEY) or {}).get("last_price")
        instruments, groups = {}, {}
        for key, name in OPTION_INDEXES.items():
            spot_quote = spots.get(SPOT_KEYS[key]) or {}
            spot = spot_quote.get("last_price")
            if spot is None:
                continue
            rows = frame[frame["name"].eq(name)]
            expiries = [expiry for expiry in sorted(rows["expiry"].dt.date.unique()) if expiry >= today][:EXPIRIES_PER_INDEX]
            for expiry in expiries:
                listed = rows[rows["expiry"].dt.date.eq(expiry)]
                strikes = select_strikes(listed["strike"].astype(float).tolist(), spot, each_side=STRIKES_EACH_SIDE)
                chosen = listed[listed["strike"].astype(float).isin(strikes)]
                for row in chosen.itertuples():
                    instruments[f"{row.exchange}:{row.tradingsymbol}"] = (key, expiry, float(row.strike), row.instrument_type)
                groups[(key, expiry)] = {"spot": spot, "close": (spot_quote.get("ohlc") or {}).get("close"), "strikes": strikes}
        quotes = quote(client, list(instruments))
        legs = defaultdict(dict)
        for name, (key, expiry, strike, kind) in instruments.items():
            found = quotes.get(name)
            if found and found.get("last_price"):
                legs[(key, expiry)][(strike, kind)] = found
        records, watch = [], {}
        for (key, expiry), info in groups.items():
            group = legs.get((key, expiry)) or {}
            prices = {item: found["last_price"] for item, found in group.items()}
            strikes = sorted(info["strikes"])
            position, synthetic = atm_and_synthetic(strikes, prices, info["spot"])
            if position is None or not prices:
                continue
            atm = strikes[position]
            call, put = group.get((atm, "CE")) or {}, group.get((atm, "PE")) or {}
            record = StraddleMinute(
                index_key=key, expiry=expiry, minute=minute, spot=info["spot"], spot_close=info["close"], synthetic=synthetic,
                atm=atm, ce=call.get("last_price"), pe=put.get("last_price"), ce_oi=call.get("oi"), pe_oi=put.get("oi"),
                ce_avg=call.get("average_price") or None, pe_avg=put.get("average_price") or None, vix=vix,
                lines=pack_ladder(ladder(strikes, prices, position)))
            records.append(record)
            if key not in watch:   # expiries are in date order, so the first one seen is the nearest
                watch[key] = watch_entry(key, expiry, record, today)
        StraddleMinute.objects.bulk_create(records, update_conflicts=True, unique_fields=["index_key", "expiry", "minute"],
                                           update_fields=UPDATE_FIELDS)
        if watch:
            safe_set(WATCH_KEY, {"at": epoch(minute), "vix": vix, "indices": watch}, WATCH_TTL)
        if minute.time() == OPEN:
            StraddleMinute.objects.filter(minute__lt=minute - dt.timedelta(days=RETENTION_DAYS)).delete()
        return len(records)
    except TokenException as exc:
        log(f"Kite TokenException in straddle recorder: {exc}", "ERROR")
    except Exception as exc:
        log(f"Error {type(exc).__name__}: {exc} while recording straddles.", "ERROR")
    return 0
