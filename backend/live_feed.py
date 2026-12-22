"""One broker connection, shared through the database by every web worker."""
import logging
import math
import threading
import time
import uuid

from django.db.models import Q
from django.utils import timezone
from kiteconnect import KiteTicker

from . import market_data
from . import price_store
from .instruments import SPOT_INSTRUMENTS, resolve_spot_tokens
from .live_cache import publish_feed
from .market_contracts import contract_to_payload, get_master_contract, resolve_contract_rows
from .models import KiteSettings, LiveMarketFeed


logger = logging.getLogger(__name__)

LEASE_SECONDS = 30
FEED_DB_EVERY = 5  # seconds between Postgres copies of the tick feed; the shared cache gets every second
TICK_FIELDS = (
    "last_price", "change", "average_traded_price", "volume_traded",
    "total_buy_quantity", "total_sell_quantity", "oi", "oi_day_high", "oi_day_low",
)


def public_tick(tick):
    result = {}
    for field in TICK_FIELDS:
        value = tick.get(field)
        if isinstance(value, (int, float)) and math.isfinite(value):
            result[field] = value
    result["ohlc"] = {
        key: value for key, value in tick.get("ohlc", {}).items()
        if key in ("open", "high", "low", "close")
        and isinstance(value, (int, float)) and math.isfinite(value)
    }
    result["receivedAt"] = int(time.time() * 1000)
    return result


class SharedMarketFeed:
    def __init__(self, dispatch, ticker_factory=KiteTicker, tracker=None, footprint=None):
        self.owner = uuid.uuid4().hex
        self.tracker = tracker
        self.footprint = footprint
        self.footprint_failed = False
        self.extra_tokens = {}
        self.dispatch = dispatch
        self.ticker_factory = ticker_factory
        self.lock = threading.RLock()
        self.ticker = None
        self.signature = None
        self.tokens = []
        self.contracts = {}
        self.spot_tokens = {}
        self.ticks = {}
        self.connected = False
        self.last_message = 0
        self.last_db_publish = 0.0
        self.last_db_status = None
        self.exhausted = False
        self.pending_prices = {}
        self.price_names = {}
        # The last tick of each instrument, kept after the feed stops (market closed, session expired) so pages show the
        # last price where the market closed instead of nothing. Seeded from the saved feed row, so it survives restarts.
        self.last_ticks = {}
        self.last_tick_at = None
        self.restored = False

    def restore_last(self):
        """Last ticks, contracts and spot tokens from the saved feed row, once, before the first publish."""
        if self.restored:
            return
        self.restored = True
        row = LiveMarketFeed.objects.filter(pk=1).values_list("payload", flat=True).first() or {}
        ticks = row.get("ticks") or row.get("lastTicks") or {}
        with self.lock:
            if not self.last_ticks and isinstance(ticks, dict):
                self.last_ticks = dict(ticks)
                self.last_tick_at = row.get("lastTickAt") or row.get("lastMessage")
            if not self.contracts and isinstance(row.get("contracts"), dict):
                self.contracts = row["contracts"]
            if not self.spot_tokens and isinstance(row.get("spotTokens"), dict):
                self.spot_tokens = row["spotTokens"]

    def renew_lease(self):
        now = time.time()
        LiveMarketFeed.objects.get_or_create(pk=1)
        return bool(LiveMarketFeed.objects.filter(pk=1).filter(
            Q(owner=self.owner) | Q(lease_until__lt=now)
        ).update(owner=self.owner, lease_until=now + LEASE_SECONDS))

    def owns_lease(self):
        return LiveMarketFeed.objects.filter(pk=1, owner=self.owner, lease_until__gt=time.time()).exists()

    def configure(self):
        credentials = KiteSettings.objects.order_by("-updated_at", "-id").first()
        if not credentials or not credentials.api_key or not credentials.access_token:
            self.disconnect()
            return
        frame = get_master_contract()
        contracts = {}
        tokens = set()
        names = {}
        for (month, key), row in resolve_contract_rows(frame).items():
            token = int(row["instrument_token"])
            contracts.setdefault(month, {})[key] = {**contract_to_payload(row), "token": token}
            tokens.add(token)
            names[token] = f"{row.get('exchange') or 'NFO'}:{row['tradingsymbol']}"
        spots = resolve_spot_tokens(frame)
        names.update({token: f"{SPOT_INSTRUMENTS[key][0]}:{SPOT_INSTRUMENTS[key][1]}" for key, token in spots.items() if token is not None})
        tokens.update(token for token in spots.values() if token is not None)
        # A1: only instruments of switched-on segments are subscribed (a switch change gives a new signature and a reconnect).
        tokens = sorted(token for token in tokens if market_data.token_on(token, frame))
        extra = {}
        if self.tracker is not None:
            try:
                extra = self.tracker.configure()
            except Exception:
                extra = dict(self.extra_tokens)  # keep the last good board subscription
        extra = {token: mode for token, mode in extra.items() if market_data.token_on(token, frame)}
        # B1: the board's index spots (FINNIFTY, INDIA VIX, ...) go to the shared price store as well.
        board_indices = getattr(self.tracker, "indices", None)
        for index in board_indices if isinstance(board_indices, list) else []:
            names.setdefault(index["token"], f"{market_data.token_exchange(index['token'], frame)}:{index['name']}")
        signature = (credentials.api_key, credentials.access_token, tuple(tokens), tuple(sorted(extra.items())))
        with self.lock:
            self.contracts = contracts
            self.spot_tokens = spots
            self.price_names = names
            if self.footprint is not None:
                self.footprint.configure(contracts)
            if signature == self.signature and not self.exhausted:
                return
        self.disconnect()
        ticker = self.ticker_factory(credentials.api_key, credentials.access_token,
                                     reconnect=True, reconnect_max_tries=10, reconnect_max_delay=30)
        with self.lock:
            self.signature = signature
            self.tokens = tokens
            self.extra_tokens = extra
            self.ticker = ticker
            self.exhausted = False
        ticker.on_connect = self.on_connect
        ticker.on_ticks = self.on_ticks
        ticker.on_message = self.on_message
        ticker.on_close = self.on_close
        ticker.on_error = self.on_close
        ticker.on_reconnect = self.on_reconnect
        ticker.on_noreconnect = self.on_noreconnect
        self.dispatch(ticker.connect)

    def on_connect(self, ticker, response):
        with self.lock:
            if ticker is not self.ticker:
                ticker.close()
                return
            full = sorted(set(self.tokens) | {token for token, mode in self.extra_tokens.items() if mode == "full"})
            quote = sorted({token for token, mode in self.extra_tokens.items() if mode == "quote"} - set(full))
            ticker.subscribe(full + quote)
            ticker.set_mode(ticker.MODE_FULL, full)
            if quote:
                ticker.set_mode(ticker.MODE_QUOTE, quote)
            self.connected = True
            self.last_message = time.time()
            if self.footprint is not None:
                self.footprint.reset()   # trades made while the feed was away have no price

    def on_ticks(self, ticker, ticks):
        with self.lock:
            if ticker is not self.ticker or not self.connected:
                return
            names = getattr(self, "price_names", {})
            for tick in ticks:
                token = tick.get("instrument_token")
                if token in self.tokens:
                    self.ticks[str(token)] = self.last_ticks[str(token)] = public_tick(tick)
                    self.last_tick_at = time.time()
                if token in names:
                    self.pending_prices[names[token]] = (tick.get("last_price"), time.time())
            self.last_message = time.time()
        if self.tracker is not None and self.extra_tokens:
            try:
                self.tracker.on_ticks(ticks)
            except Exception:
                pass  # the board must never stop the index feed
        if self.footprint is not None:
            try:
                self.footprint.on_ticks(ticks)
            except Exception:   # nor may the footprint candles; the first failure is logged, not one every second
                if not self.footprint_failed:
                    self.footprint_failed = True
                    logger.exception("footprint candles could not use a tick")

    def on_message(self, ticker, payload, is_binary):
        with self.lock:
            if ticker is self.ticker:
                self.last_message = time.time()

    def on_close(self, ticker, *args):
        with self.lock:
            if ticker is self.ticker:
                self.connected = False
                self.ticks = {}

    def on_reconnect(self, ticker, attempts):
        self.on_close(ticker)

    def on_noreconnect(self, ticker):
        with self.lock:
            if ticker is self.ticker:
                self.exhausted = True
                self.connected = False
                self.ticks = {}

    def last_payload(self):
        """The last ticks with their time, for pages to show while the feed is not live."""
        return {"lastTicks": dict(self.last_ticks), "lastTickAt": self.last_tick_at}

    def publish(self):
        try:
            self.restore_last()
        except Exception:
            pass  # a missing row only means there is nothing to show yet
        with self.lock:
            live = self.connected and time.time() - self.last_message < 30
            payload = {
                "status": "live" if live else "offline",
                "lastMessage": self.last_message or None,   # D3: the badge judges streaming cards by the feed connection
                "ticks": dict(self.ticks) if live else {},
                "contracts": self.contracts,
                "spotTokens": self.spot_tokens,
            }
            if not live:
                payload.update(self.last_payload())
        # Every second to the shared cache, which pages read; to Postgres every few seconds as the fallback copy.
        publish_feed(1, payload)
        # B1: the same ticks feed the shared price store (index spots and futures), timed when the server received them.
        with self.lock:
            prices, self.pending_prices = (self.pending_prices if live else {}), {}
        if prices:
            price_store.record(prices, price_store.STREAM)
        if payload["status"] == self.last_db_status and time.time() - self.last_db_publish < FEED_DB_EVERY:
            return 1
        self.last_db_publish, self.last_db_status = time.time(), payload["status"]
        return LiveMarketFeed.objects.filter(pk=1, owner=self.owner).update(
            payload=payload, updated_at=timezone.now()
        )

    def disconnect(self):
        with self.lock:
            ticker = self.ticker
            self.ticker = None
            self.signature = None
            self.connected = False
            self.ticks = {}
        if ticker:
            self.dispatch(ticker.close)

    def stop(self):
        self.disconnect()
        with self.lock:
            payload = {"status": "offline", "contracts": self.contracts, "spotTokens": self.spot_tokens, **self.last_payload()}
        LiveMarketFeed.objects.filter(pk=1, owner=self.owner).update(
            owner="", lease_until=0, payload=payload, updated_at=timezone.now()
        )
