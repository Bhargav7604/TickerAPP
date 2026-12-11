"""Fast shared storage for live data that every web worker reads.

In production Django's cache is Redis (settings: REDIS_URL), so the market-feed worker publishes each feed once and
all gunicorn workers read the same bytes; in tests and development it is the process's own memory. Every call here
degrades to "not cached" if the cache is unreachable, so a Redis outage slows pages down but never breaks them.
"""
import json
import logging
import threading
import time

from django.core.cache import cache
from django.utils import timezone

from .models import LiveMarketFeed

logger = logging.getLogger(__name__)

FEED_TTL = 900          # a published feed survives a worker restart; readers judge staleness by its age
BUILD_LOCK_SECONDS = 30  # longest a single-flight build may hold its lock
BUILD_WAIT_STEPS = 50    # 50 × 0.1 s: how long a request waits for another worker's build

_parsed = {}
_parsed_lock = threading.Lock()


def safe_get(key, default=None):
    try:
        return cache.get(key, default)
    except Exception:
        logger.warning("cache read failed for %s", key, exc_info=True)
        return default


def safe_get_many(keys):
    try:
        return cache.get_many(keys)
    except Exception:
        logger.warning("cache read failed", exc_info=True)
        return {}


def safe_set(key, value, timeout):
    try:
        cache.set(key, value, timeout)
        return True
    except Exception:
        logger.warning("cache write failed for %s", key, exc_info=True)
        return False


def safe_set_many(values, timeout):
    try:
        cache.set_many(values, timeout)
        return True
    except Exception:
        logger.warning("cache write failed", exc_info=True)
        return False


def safe_add(key, value, timeout):
    try:
        return cache.add(key, value, timeout)
    except Exception:
        logger.warning("cache lock failed for %s", key, exc_info=True)
        return True  # with no cache there is no one to coordinate with: go ahead


def safe_delete(key):
    try:
        cache.delete(key)
    except Exception:
        logger.warning("cache delete failed for %s", key, exc_info=True)


# ---- feeds the market-feed worker publishes ---------------------------------------------------------------------

def feed_key(pk):
    return f"feed:{pk}"


def publish_feed(pk, payload, now=None):
    """Store a feed as ready JSON with its publish time. Returns the JSON text."""
    body = json.dumps(payload, separators=(",", ":"), default=str)
    safe_set(feed_key(pk), (now or time.time(), body), FEED_TTL)
    return body


def read_feed_body(pk):
    """(JSON text, age in seconds) of a feed: the shared cache first, else its Postgres row; (None, None) if neither."""
    value = safe_get(feed_key(pk))
    if value:
        published_at, body = value
        return body, max(0.0, time.time() - published_at)
    row = LiveMarketFeed.objects.filter(pk=pk).values("payload", "updated_at").first()
    if not row or not row["payload"]:
        return None, None
    return json.dumps(row["payload"], separators=(",", ":"), default=str), (timezone.now() - row["updated_at"]).total_seconds()


def read_feed(pk):
    """(payload dict, age in seconds) of a feed, parsing each published version once per process."""
    value = safe_get(feed_key(pk))
    if value:
        published_at, body = value
        with _parsed_lock:
            memo = _parsed.get(pk)
            if memo and memo[0] == published_at:
                return memo[1], max(0.0, time.time() - published_at)
        payload = json.loads(body)
        with _parsed_lock:
            _parsed[pk] = (published_at, payload)
        return payload, max(0.0, time.time() - published_at)
    row = LiveMarketFeed.objects.filter(pk=pk).values("payload", "updated_at").first()
    if not row or not row["payload"]:
        return None, None
    return row["payload"], (timezone.now() - row["updated_at"]).total_seconds()


# ---- results that are expensive to build ----------------------------------------------------------------------

def remember(key, ttl, build):
    """The cached value for `key`, else build it once across all workers (others wait briefly for it), cache, return."""
    hit = safe_get(key)
    if hit is not None:
        return hit
    lock = f"{key}:building"
    if safe_add(lock, 1, BUILD_LOCK_SECONDS):
        try:
            value = build()
            if value is not None:
                safe_set(key, value, ttl)
            return value
        finally:
            safe_delete(lock)
    for _ in range(BUILD_WAIT_STEPS):
        time.sleep(0.1)
        hit = safe_get(key)
        if hit is not None:
            return hit
    return build()
