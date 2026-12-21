"""The last good answer of each market endpoint (21 Dec 2026).

When the market is closed, the broker session has expired or a request to the supplier fails, pages show the last values
they received (the last price where the market closed, the last candles, the last OI) with their time, never 0 or an
empty screen. Kept in the shared cache, with a Postgres copy at most once a minute per key so it survives restarts,
weekends and holidays.
"""
import time

from django.utils import timezone

from .live_cache import safe_get, safe_set

PREFIX = "last-value:"
TTL = 10 * 24 * 3600   # a long weekend plus holidays
DB_EVERY = 60          # seconds between Postgres copies of one key
_db_saved = {}


def remember(key, payload):
    """Keep `payload` as the last good answer for `key`; returns it unchanged."""
    now = time.time()
    safe_set(PREFIX + key, {"savedAt": now, "payload": payload}, TTL)
    if now - _db_saved.get(key, 0) >= DB_EVERY:
        _db_saved[key] = now
        try:
            from .models import LastValue
            LastValue.objects.update_or_create(key=key[:200], defaults={"payload": payload, "saved_at": timezone.now()})
        except Exception:
            pass  # the cache copy is enough until the next save
    return payload


def recall(key):
    """(payload, saved at epoch seconds) of the last good answer for `key`, or (None, None)."""
    hit = safe_get(PREFIX + key)
    if hit:
        return hit["payload"], hit["savedAt"]
    try:
        from .models import LastValue
        row = LastValue.objects.filter(key=key[:200]).first()
    except Exception:
        row = None
    if not row:
        return None, None
    saved = row.saved_at.timestamp()
    safe_set(PREFIX + key, {"savedAt": saved, "payload": row.payload}, TTL)
    return row.payload, saved


def shown(key, retry=None):
    """The last good answer for `key` as a page shows it (no message, with the time it was saved), or None."""
    last, saved = recall(key)
    return None if last is None else {**last, "message": "", "retryAfterMs": retry, "lastSavedAt": saved}


def with_last(key, payload, has_data):
    """`payload` when it has data (and keep it); otherwise the last good answer for `key`, else `payload`."""
    if has_data(payload):
        return remember(key, payload)
    return shown(key, payload.get("retryAfterMs")) or payload
