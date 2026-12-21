"""The one gateway to the market-data supplier (instructions v1.0, A1).

Screens and jobs never call the supplier directly. Every REST client comes from connect() here (equity.broker() and the
snapshot recorder use it) and every websocket subscription is filtered by token_on(). Instruments of a switched-off
segment (NSE shares, NSE F&O, BSE, MCX, global prices; see switches.py) are dropped before a request leaves the server,
so a switched-off segment's prices never enter the app. Stored data from before a switch was turned off is refused at
the API with refuse() / segment_required().
"""
import functools
import threading

from django.http import JsonResponse
from kiteconnect import KiteConnect

from . import sources, switches

SOURCE = sources.SUPPLIER
# A token's exchange comes from the contract list; failing that, from its low byte (Kite's segment code).
# Indices (9) are listed by NSE, BSE, MCX and GLOBAL, so an index missing from the contract list counts as NSE.
SEGMENT_EXCHANGE = {1: "NSE", 2: "NFO", 3: "CDS", 4: "BSE", 5: "BFO", 6: "BCD", 7: "MCX", 8: "MCXSX", 9: "NSE", 12: "NCO"}
SWITCHED_OFF = {"mcx": "MCX data is switched off.", "bse": "BSE data is switched off.", "nse_shares": "NSE share data is switched off.",
                "nse_fno": "NSE F&O data is switched off.", "global_prices": "Global prices are switched off."}
_map_lock = threading.Lock()
_map_cache = {"frame": None, "exchanges": {}}


def exchange_map(frame=None):
    """{instrument token: exchange} for every contract in the contract list, built once per list."""
    if frame is None:
        from .market_contracts import get_master_contract
        frame = get_master_contract()
    with _map_lock:
        if _map_cache["frame"] is not frame:
            _map_cache["exchanges"] = {int(token): str(exchange) for token, exchange in zip(frame["instrument_token"], frame["exchange"])}
            _map_cache["frame"] = frame
        return _map_cache["exchanges"]


def token_exchange(token, frame=None):
    token = int(token)
    try:
        known = exchange_map(frame).get(token)
    except Exception:
        known = None
    return known or SEGMENT_EXCHANGE.get(token & 0xFF, "NSE")


def token_on(token, frame=None):
    try:
        return switches.exchange_on(token_exchange(token, frame))
    except (TypeError, ValueError):
        return False


def _names(instruments):
    """Kite accepts quote("A", "B") and quote(["A", "B"])."""
    if len(instruments) == 1 and isinstance(instruments[0], (list, tuple, set)):
        return list(instruments[0])
    return list(instruments)


class GuardedClient:
    """A Kite client that only asks the supplier for instruments of switched-on segments."""

    source = SOURCE

    def __init__(self, client):
        self._client = client

    def _by_name(self, method, instruments):
        allowed = [name for name in _names(instruments) if switches.instrument_on(name)]
        return getattr(self._client, method)(allowed) if allowed else {}

    def quote(self, *instruments):
        data = self._by_name("quote", instruments)
        # B1: every quote also updates the shared price store (only where it is newer than what is stored).
        try:
            from . import price_store
            price_store.record({name: (quote.get("last_price"), None) for name, quote in data.items() if isinstance(quote, dict)}, price_store.QUOTE)
        except Exception:
            pass
        return data

    def ltp(self, *instruments):
        return self._by_name("ltp", instruments)

    def ohlc(self, *instruments):
        return self._by_name("ohlc", instruments)

    def historical_data(self, instrument_token, *args, **kwargs):
        return self._client.historical_data(instrument_token, *args, **kwargs) if token_on(instrument_token) else []

    def instruments(self, exchange=None):
        if exchange and not switches.exchange_on(exchange):
            return []
        rows = self._client.instruments(exchange) if exchange else self._client.instruments()
        return [row for row in rows if switches.exchange_on(row.get("exchange"))]

    def order_margins(self, orders):
        allowed = [order for order in orders if switches.exchange_on(order.get("exchange"))]
        return self._client.order_margins(allowed) if allowed else []

    def __getattr__(self, name):
        # Account calls (profile, margins) carry no market prices.
        return getattr(self._client, name)


def connect(api_key, access_token, timeout=8):
    return GuardedClient(KiteConnect(api_key=api_key, access_token=access_token, timeout=timeout))


def refuse(segment):
    """A 403 for an API whose segment is switched off, else None."""
    return None if switches.is_on(segment) else JsonResponse({"type": "error", "message": SWITCHED_OFF[segment]}, status=403)


def refuse_index(index_key):
    """A 403 when the index's exchange is switched off (SENSEX and BANKEX are BSE), else None."""
    if switches.index_on(index_key):
        return None
    return JsonResponse({"type": "error", "message": SWITCHED_OFF["bse" if str(index_key).lower() in switches.BSE_INDEXES else "nse_fno"]}, status=403)


def index_param_required(view):
    """View decorator: a request naming an index (?index=sensex) answers 403 while that index's exchange is switched off."""
    @functools.wraps(view)
    def guarded(request, *args, **kwargs):
        key = request.GET.get("index")
        return (refuse_index(key) if key else None) or view(request, *args, **kwargs)
    return guarded


def segment_required(segment):
    """View decorator: the view answers 403 while its segment is switched off."""
    def wrap(view):
        @functools.wraps(view)
        def guarded(request, *args, **kwargs):
            return refuse(segment) or view(request, *args, **kwargs)
        return guarded
    return wrap
