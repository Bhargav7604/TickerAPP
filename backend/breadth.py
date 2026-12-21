"""Instructions v1.0, B8: one stock count on every page.

Every count comes from the same saved board snapshot (feed 7, written by the market worker), with one rule:
up = last price above yesterday's close, down = below, unchanged = equal, not available = no price in the snapshot.
up + down + unchanged + not available = total stocks.
"""
from .live_cache import read_feed

SNAPSHOT_ID = 7
NOT_AVAILABLE = "Not available"


def snapshot_rows():
    """({symbol: row dict}, {"asOf": epoch, "session": "YYYY-MM-DD"}) from the latest board snapshot."""
    payload, _ = read_feed(SNAPSHOT_ID)
    if not payload or not payload.get("fields"):
        return {}, {"asOf": None, "session": None}
    fields = payload["fields"]
    rows = {}
    for values in payload.get("rows") or []:
        row = dict(zip(fields, values))
        rows[row["sym"]] = row
    return rows, {"asOf": payload.get("asOf"), "session": payload.get("session")}


def move(ltp, prev):
    if not ltp or not prev:
        return "notAvailable"
    return "up" if ltp > prev else "down" if ltp < prev else "unchanged"


def count(symbols, rows):
    """{"up", "down", "unchanged", "notAvailable", "total"} for the given symbols in one snapshot."""
    result = {"up": 0, "down": 0, "unchanged": 0, "notAvailable": 0}
    for symbol in symbols:
        row = rows.get(symbol) or {}
        result[move(row.get("ltp"), row.get("prev"))] += 1
    return {**result, "total": len(symbols)}
