import base64
import re
import secrets
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.contrib.auth.hashers import check_password, make_password

CONTRACT_MONTHS = (
    ("current", "Current"),
    ("next", "Next"),
    ("far", "Far"),
)
GMAIL_SMTP_HOST = "smtp.gmail.com"
GMAIL_SMTP_PORT = 587

# TIMEFRAMES = (
#     ("Hourly", "Hourly"),
#     ("Daily", "Daily")
# )
#
# SIDES = (
#     ("BUY", "BUY"),
#     ("SELL", "SELL")
# )


class User(models.Model):
    username = models.CharField(max_length=50, unique=True)
    password = models.CharField(max_length=128)
    active_session_token = models.CharField(max_length=100, blank=True, default="")
    valid_until = models.DateField(blank=True, null=True)
    # C1: people who sign up themselves; accounts made in admin may leave these blank.
    full_name = models.CharField(max_length=100, blank=True, default="")
    email = models.EmailField(blank=True, null=True, unique=True)
    mobile = models.CharField(max_length=15, blank=True, default="")
    email_verified = models.BooleanField(default=False)
    joined_at = models.DateTimeField(blank=True, null=True)
    # Sign-up: what the person trades (comma-separated keys from accounts.TRADES), and when they tapped Join on the
    # WhatsApp community step after using a coupon.
    trades_in = models.CharField("What they trade", max_length=120, blank=True, default="")
    community_joined_at = models.DateTimeField("Tapped Join WhatsApp community", blank=True, null=True)


    nifty_expiry = models.DateField(default=timezone.now)
    banknifty_expiry = models.DateField(default=timezone.now)
    finnifty_expiry = models.DateField(default=timezone.now)
    sensex_expiry = models.DateField(default=timezone.now)
    contract_month = models.CharField(max_length=20, default="current", choices=CONTRACT_MONTHS)
    market_columns = models.JSONField(null=True, blank=True, default=None, editable=False)
    alerts_enabled = models.BooleanField(default=False)
    alert_email = models.EmailField(blank=True, default="")
    # alert_lot_threshold is the NIFTY threshold; SENSEX trades far fewer lots, so each index has its own.
    alert_lot_threshold = models.FloatField(default=400.0)
    banknifty_alert_lot_threshold = models.FloatField(default=400.0)
    sensex_alert_lot_threshold = models.FloatField(default=40.0)

    # started = models.BooleanField(default=False)
    # timeframe = models.CharField(max_length=100, default="Hourly", choices=TIMEFRAMES)
    # completion_status = models.IntegerField(default=0)
    #
    # # Report
    # num_trades = models.IntegerField(default=0)
    # num_long_trades = models.IntegerField(default=0)
    # num_short_trades = models.IntegerField(default=0)
    # num_profit_trades = models.IntegerField(default=0)
    # num_loss_trades = models.IntegerField(default=0)
    # total_profit = models.FloatField(default=0.0)
    # total_loss = models.FloatField(default=0.0)
    # maximum_gain = models.FloatField(default=0.0)
    # maximum_drawdown = models.FloatField(default=0.0)
    # avg_pnl_per_trade = models.FloatField(default=0.0)
    # brokerage = models.FloatField(default=0.0)
    # total_pnl = models.FloatField(default=0.0)
    #
    # trades = models.ManyToManyField("Trade", blank=True)

    def set_password(self, raw_password):
        self.password = make_password(raw_password)
        self.active_session_token = ""

    def check_password(self, raw_password):
        return check_password(raw_password, self.password)

    def __str__(self):
        return self.username

    class Meta:
        verbose_name = "App User"
        verbose_name_plural = "App Users"


class SMTPSettings(models.Model):
    enabled = models.BooleanField(default=False)
    host = models.CharField(max_length=200, default=GMAIL_SMTP_HOST)
    port = models.PositiveIntegerField(default=GMAIL_SMTP_PORT)
    username = models.CharField(max_length=200, blank=True, default="")
    password = models.CharField(max_length=200, blank=True, default="")
    from_email = models.EmailField(blank=True, default="")
    use_tls = models.BooleanField(default=True)
    use_ssl = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.host

    class Meta:
        verbose_name = "SMTP Setting"
        verbose_name_plural = "SMTP Settings"


class KiteSettings(models.Model):
    api_key = models.CharField(max_length=100, blank=True, default="")
    api_secret = models.CharField(max_length=100, blank=True, default="")
    access_token = models.CharField(max_length=100, blank=True, default="")
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return "Kite Settings"

    class Meta:
        verbose_name = "Kite Setting"
        verbose_name_plural = "Kite Settings"


class LiveMarketFeed(models.Model):
    owner = models.CharField(max_length=64, blank=True, default="")
    lease_until = models.FloatField(default=0)
    payload = models.JSONField(default=dict)
    updated_at = models.DateTimeField(default=timezone.now)


class LastValue(models.Model):
    """The last good answer of a market endpoint (21 Dec 2026), shown when the market is closed or prices are not coming."""
    key = models.CharField(max_length=200, primary_key=True)
    payload = models.JSONField(default=dict)
    saved_at = models.DateTimeField(default=timezone.now)


class MarketSnapshot(models.Model):
    INDEX_CHOICES = (
        ("nifty", "NIFTY"),
        ("banknifty", "BANKNIFTY"),
        ("sensex", "SENSEX"),
        ("crudeoil", "CRUDE OIL"),
        ("naturalgas", "NATURAL GAS"),
        ("gold", "GOLD"),
        ("silver", "SILVER"),
        ("copper", "COPPER"),
        ("zinc", "ZINC"),
    )

    index_key = models.CharField(max_length=20, choices=INDEX_CHOICES)
    contract_month = models.CharField(max_length=20, default="current", choices=CONTRACT_MONTHS)
    symbol = models.CharField(max_length=50)
    instrument_type = models.CharField(max_length=10, default="FUT")
    strike = models.FloatField(blank=True, null=True)
    bucket_time = models.DateTimeField(db_index=True)
    index_level = models.FloatField(default=0.0)
    net_lots = models.FloatField(default=0.0)
    demand_supply_ratio = models.FloatField(blank=True, null=True)
    volume_traded = models.FloatField(blank=True, null=True)
    interval_volume = models.FloatField(blank=True, null=True)
    vwap = models.FloatField(blank=True, null=True)
    source = models.CharField(max_length=20, default="backend")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.symbol} {self.bucket_time:%Y-%m-%d %H:%M}"

    class Meta:
        verbose_name = "Market Snapshot"
        verbose_name_plural = "Market Snapshots"
        constraints = [
            models.UniqueConstraint(
                fields=["index_key", "contract_month", "symbol", "bucket_time"],
                name="unique_market_snapshot_bucket",
            ),
        ]
        indexes = [
            models.Index(fields=["bucket_time", "index_key"]),
            models.Index(fields=["contract_month", "symbol"]),
        ]


# class Trade(models.Model):
#     date = models.DateTimeField(default=timezone.now)
#     ticker = models.CharField(max_length=100)
#     side = models.CharField(max_length=100, choices=SIDES)
#     entry_price = models.FloatField(default=0)
#     exit_price = models.FloatField(default=0)
#     pnl = models.FloatField(default=0)
#
#     def __str__(self):
#         return f"{self.ticker} - {self.date}"


class OptionOISnapshot(models.Model):
    """Open interest for one index option strike, recorded every three minutes (bucket_time is naive IST)."""

    index_key = models.CharField(max_length=20)
    expiry = models.DateField()
    strike = models.FloatField()
    option_type = models.CharField(max_length=2)
    bucket_time = models.DateTimeField()
    underlying = models.FloatField(blank=True, null=True)
    oi = models.FloatField()
    ltp = models.FloatField(blank=True, null=True)
    prev_close = models.FloatField(blank=True, null=True)
    volume = models.FloatField(blank=True, null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["index_key", "expiry", "strike", "option_type", "bucket_time"],
                                    name="unique_option_oi_bucket"),
        ]
        indexes = [models.Index(fields=["index_key", "expiry", "bucket_time"])]


class OptionChainTotal(models.Model):
    """Instructions v1.0, B7: one expiry's whole option chain at a three-minute bucket (bucket_time is naive IST): total call and
    put OI over every listed strike, and the ATM strike with two strikes on each side. Every PCR shown is worked out from these."""

    index_key = models.CharField(max_length=20)
    expiry = models.DateField()
    bucket_time = models.DateTimeField()
    underlying = models.FloatField(blank=True, null=True)
    call_oi = models.FloatField()
    put_oi = models.FloatField()
    call_listed = models.PositiveIntegerField(help_text="Call contracts listed for this expiry.")
    put_listed = models.PositiveIntegerField(help_text="Put contracts listed for this expiry.")
    call_quoted = models.PositiveIntegerField(help_text="Call contracts with an OI quote in this bucket.")
    put_quoted = models.PositiveIntegerField(help_text="Put contracts with an OI quote in this bucket.")
    atm_strike = models.FloatField(blank=True, null=True)
    atm_call_oi = models.FloatField(blank=True, null=True, help_text="Call OI of the ATM strike and two strikes on each side.")
    atm_put_oi = models.FloatField(blank=True, null=True, help_text="Put OI of the ATM strike and two strikes on each side.")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["index_key", "expiry", "bucket_time"], name="unique_option_chain_total")]
        indexes = [models.Index(fields=["index_key", "expiry", "bucket_time"])]

    @property
    def complete(self):
        return self.call_quoted == self.call_listed and self.put_quoted == self.put_listed and self.call_listed > 0


class OptionOIBaseline(models.Model):
    """Previous trading day's closing OI, so 'OI change' matches broker option chains."""

    index_key = models.CharField(max_length=20)
    expiry = models.DateField()
    strike = models.FloatField()
    option_type = models.CharField(max_length=2)
    trade_date = models.DateField()
    prev_oi = models.FloatField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["index_key", "expiry", "strike", "option_type", "trade_date"],
                                    name="unique_option_oi_baseline"),
        ]


class StraddleMinute(models.Model):
    """The ATM straddle and strangles of one index option expiry, recorded every minute (minute is naive IST).

    ce/pe are the ATM call and put prices, ce_avg/pe_avg their day's average traded prices (the straddle VWAP is their
    sum), and lines holds each pair: {"ITM1" | "ATM" | "OTM1".."OTM7": [call strike, call, put strike, put, total]}.
    """

    index_key = models.CharField(max_length=20)
    expiry = models.DateField()
    minute = models.DateTimeField()
    spot = models.FloatField(blank=True, null=True)
    spot_close = models.FloatField(blank=True, null=True)
    synthetic = models.FloatField(blank=True, null=True)
    atm = models.FloatField()
    ce = models.FloatField(blank=True, null=True)
    pe = models.FloatField(blank=True, null=True)
    ce_oi = models.FloatField(blank=True, null=True)
    pe_oi = models.FloatField(blank=True, null=True)
    ce_avg = models.FloatField(blank=True, null=True)
    pe_avg = models.FloatField(blank=True, null=True)
    vix = models.FloatField(blank=True, null=True)
    lines = models.JSONField(default=dict)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["index_key", "expiry", "minute"], name="unique_straddle_minute")]
        indexes = [models.Index(fields=["index_key", "expiry", "minute"])]


class FootprintMinute(models.Model):
    """Estimated buy and sell volume at each price of an index future, one row a minute (minute is naive IST).

    cells is [[row price, sell quantity, buy quantity], ...]; buy and sell are their sums. See footprint.py for the estimate.
    """

    index_key = models.CharField(max_length=20)
    symbol = models.CharField(max_length=60)
    minute = models.DateTimeField()
    open = models.FloatField()
    high = models.FloatField()
    low = models.FloatField()
    close = models.FloatField()
    buy = models.BigIntegerField(default=0)
    sell = models.BigIntegerField(default=0)
    cells = models.JSONField(default=list)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["index_key", "symbol", "minute"], name="unique_footprint_minute")]
        indexes = [models.Index(fields=["index_key", "minute"])]


class MarketNote(models.Model):
    """An admin-written 'Must know today' item, such as big news or a rule change."""

    LEVELS = (("info", "Information"), ("warning", "Be careful"), ("danger", "Risky day: turn every light red"))

    date = models.DateField(default=timezone.localdate)
    message = models.CharField(max_length=240)
    level = models.CharField(max_length=10, choices=LEVELS, default="info")

    def __str__(self):
        return f"{self.date} {self.message}"

    class Meta:
        ordering = ["-date", "-id"]
        verbose_name = "Must-know note"
        verbose_name_plural = "Must-know notes"


class TraderProfile(models.Model):
    """Per-trader money rules, practice account and learner's licence."""

    LANGUAGES = (("en", "English"), ("hi", "हिन्दी"), ("kn", "ಕನ್ನಡ"), ("te", "తెలుగు"))
    LEVELS = ((0, "Learner: practice money only"), (1, "Small: one lot at a time"), (2, "Standard: full money guard"))

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="trader")
    capital = models.FloatField(default=0)
    risk_per_trade_pct = models.FloatField(default=1.0)
    monthly_loss_limit = models.FloatField(default=0)
    practice_mode = models.BooleanField(default=True)
    practice_balance = models.FloatField(default=100000)
    licence_level = models.PositiveSmallIntegerField(default=0, choices=LEVELS)
    language = models.CharField(max_length=2, default="en", choices=LANGUAGES)
    telegram_chat_id = models.CharField(max_length=40, blank=True, default="")
    mentor_token = models.CharField(max_length=48, blank=True, default="")
    # D1: brokerage per order used in the cost estimate before a trade.
    brokerage_per_order = models.FloatField(default=20)
    # D2: My daily limit (0 = not set). Looser limits wait in next_* until next_limits_from; the lock is kept on the server.
    daily_loss_limit = models.FloatField(default=0)
    daily_trade_limit = models.PositiveIntegerField(default=0)
    next_daily_loss_limit = models.FloatField(blank=True, null=True)
    next_daily_trade_limit = models.PositiveIntegerField(blank=True, null=True)
    next_limits_from = models.DateField(blank=True, null=True)
    daily_lock_until = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(auto_now=True)


class Alert(models.Model):
    """Append-only alert record. Each row's hash covers the previous row's hash, so any later edit is detectable."""

    STRENGTHS = (("strong", "Strong"), ("medium", "Medium"), ("weak", "Weak"))
    STATUSES = (("wait", "Wait"), ("confirmed", "Confirmed"))

    created_at = models.DateTimeField(default=timezone.now, db_index=True)
    index_key = models.CharField(max_length=20)
    kind = models.CharField(max_length=20)
    strength = models.CharField(max_length=10, choices=STRENGTHS)
    status = models.CharField(max_length=10, choices=STATUSES)
    direction = models.CharField(max_length=5, blank=True, default="")
    message = models.CharField(max_length=240)
    price = models.FloatField()
    previous_hash = models.CharField(max_length=64)
    record_hash = models.CharField(max_length=64, unique=True)
    # Outcome is filled once, later, by the automatic checker; it is not part of the locked content.
    checked_at = models.DateTimeField(blank=True, null=True)
    check_price = models.FloatField(blank=True, null=True)
    outcome = models.CharField(max_length=10, blank=True, default="")

    LOCKED_FIELDS = ("created_at", "index_key", "kind", "strength", "status", "direction", "message", "price", "previous_hash", "record_hash")

    def save(self, *args, **kwargs):
        if self.pk:
            original = Alert.objects.filter(pk=self.pk).values(*self.LOCKED_FIELDS).first()
            if original and any(original[field] != getattr(self, field) for field in self.LOCKED_FIELDS):
                raise ValueError("Alerts are locked once sent and cannot be changed.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("Alerts are locked once sent and cannot be deleted.")

    class Meta:
        ordering = ["-created_at", "-id"]


class Trade(models.Model):
    """A trader's journal entry, real or practice."""

    SIDES = (("buy", "Buy"), ("sell", "Sell"))
    EMOTIONS = (("calm", "Calm"), ("fear", "Fear"), ("greed", "Greed"), ("anger", "Anger"), ("revenge", "Winning back a loss"))

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="trades")
    opened_at = models.DateTimeField(default=timezone.now)
    closed_at = models.DateTimeField(blank=True, null=True)
    practice = models.BooleanField(default=True)
    index_key = models.CharField(max_length=20, blank=True, default="")
    symbol = models.CharField(max_length=50)
    instrument = models.CharField(max_length=3, default="FUT")
    strike = models.FloatField(blank=True, null=True)
    expiry = models.DateField(blank=True, null=True)
    side = models.CharField(max_length=4, choices=SIDES)
    lots = models.PositiveIntegerField(default=1)
    lot_size = models.PositiveIntegerField(default=1)
    entry = models.FloatField()
    stop = models.FloatField(blank=True, null=True)
    exit = models.FloatField(blank=True, null=True)
    emotion = models.CharField(max_length=10, choices=EMOTIONS, default="calm")
    light_at_entry = models.CharField(max_length=6, blank=True, default="")
    checklist_ready = models.BooleanField(default=False)
    alert = models.ForeignKey(Alert, on_delete=models.SET_NULL, blank=True, null=True)
    note = models.CharField(max_length=240, blank=True, default="")

    @property
    def pnl(self):
        if self.exit is None:
            return None
        sign = 1 if self.side == "buy" else -1
        return round((self.exit - self.entry) * sign * self.lots * self.lot_size, 2)

    class Meta:
        ordering = ["-opened_at", "-id"]


class CheckIn(models.Model):
    """The three mind questions asked before the first trade of the day."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="checkins")
    date = models.DateField()
    slept_well = models.BooleanField()
    upset = models.BooleanField()
    chasing_loss = models.BooleanField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "date"], name="one_checkin_per_day")]


class DataBadgeSettings(models.Model):
    """Instructions v1.0, D3: the limits behind the data trust badge, editable on the server. Keep one row."""

    live_seconds = models.PositiveSmallIntegerField("Live while the last update is at most (seconds)", default=10)
    stopped_seconds = models.PositiveSmallIntegerField("Stopped after no update for more than (seconds)", default=60)
    delayed_minutes = models.PositiveSmallIntegerField(
        "Licensed feed delay (minutes)", default=0,
        help_text="0 for a real-time feed. Set it (for example 15) when the licensed feed is delayed by design; cards then show Delayed.")
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        from django.core.cache import cache
        cache.delete("data-badge-settings-v1")

    def __str__(self):
        return "Data badge settings"

    class Meta:
        verbose_name = "Data badge settings"
        verbose_name_plural = "Data badge settings"


class FeatureSwitches(models.Model):
    """Server settings that turn data segments and features on or off without new code (instructions v1.0, A1, A2, A6).
    Keep one row; with no row the defaults below apply."""

    nse_shares = models.BooleanField("NSE shares and indices", default=True)
    nse_fno = models.BooleanField("NSE futures and options", default=True)
    bse = models.BooleanField("BSE (SENSEX, BANKEX and their options)", default=True)
    mcx = models.BooleanField("MCX commodities", default=True)
    global_prices = models.BooleanField("Global prices", default=True)
    practice_mode = models.BooleanField("Practice mode (practice money, practice trades, Learner's licence, Replay)", default=False)
    swing_alerts = models.BooleanField("Swing alerts", default=False)
    signup = models.BooleanField("Sign-up open (C1)", default=False,
                                 help_text="Off until launch: the sign-in page shows no Create account link and the sign-up API refuses.")
    payments = models.BooleanField("Payments on (C2)", default=False,
                                   help_text="Off until a payment company is chosen: the plans page shows the plans and takes no payment.")
    index_desk = models.BooleanField(
        "Index desk", default=False,
        help_text="Shows the Index desk tab and opens its page. It holds two demo days only. Keep it off on the live site until "
                  "the live feed works, the exchange data licence is signed and a lawyer has read the page.")
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        from .switches import clear
        clear()

    def __str__(self):
        return "Feature switches"

    class Meta:
        verbose_name = "Feature switches"
        verbose_name_plural = "Feature switches"


def new_authenticator_key():
    return base64.b32encode(secrets.token_bytes(20)).decode()


class InternalAccess(models.Model):
    """The admin accounts the owner names for the internal page (backend/index_desk.py). Being a superuser is not enough."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="internal_access",
                                help_text="An admin account with staff status. It needs its own password.")
    active = models.BooleanField(default=True)
    note = models.CharField(max_length=120, blank=True, default="", help_text="Who this is and why they need it.")
    secret = models.CharField(max_length=32, default=new_authenticator_key, editable=False)
    confirmed_at = models.DateTimeField("Authenticator set up", blank=True, null=True, editable=False)
    last_step = models.BigIntegerField(default=0, editable=False)   # the last code used, so no code works twice
    created_at = models.DateTimeField(auto_now_add=True)

    def new_key(self):
        self.secret, self.confirmed_at, self.last_step = new_authenticator_key(), None, 0
        self.save()

    def __str__(self):
        return str(self.user)

    class Meta:
        verbose_name = "Internal page access"
        verbose_name_plural = "Internal page access"


class InternalPageLog(models.Model):
    """Every opening of the internal page, and every code typed for it."""

    OPENED, CODE_ACCEPTED, WRONG_CODE = "opened", "code_ok", "code_wrong"
    EVENTS = ((OPENED, "Opened the page"), (CODE_ACCEPTED, "Code accepted"), (WRONG_CODE, "Wrong code"))

    username = models.CharField(max_length=150)
    event = models.CharField(max_length=12, choices=EVENTS)
    address = models.CharField("Network address", max_length=45, blank=True, default="")
    created_at = models.DateTimeField("When", auto_now_add=True)

    def __str__(self):
        return f"{self.username}: {self.get_event_display()}"

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "Internal page log"
        verbose_name_plural = "Internal page log"


class PriceAlertRule(models.Model):
    """Instructions v1.0, A6: the only alerts users can set. Each fires once per user, level and day."""

    KINDS = (("prev_high_low", "Price crosses yesterday's high or low"), ("price_level", "Price crosses my level"),
             ("straddle_level", "Straddle price crosses my level"))

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="price_alert_rules")
    kind = models.CharField(max_length=20, choices=KINDS)
    index_key = models.CharField(max_length=20)
    level = models.FloatField(blank=True, null=True, help_text="Empty for yesterday's high or low.")
    on = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["kind", "index_key", "level"]

    def __str__(self):
        return f"{self.user}: {self.get_kind_display()} {self.index_key} {self.level or ''}".strip()


class PriceAlertEvent(models.Model):
    """One sent alert: the same text went to the app, Telegram and email."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="price_alert_events")
    key = models.CharField(max_length=80, help_text="kind:index:level")
    day = models.DateField()
    message = models.CharField(max_length=240)
    price = models.FloatField()
    created_at = models.DateTimeField(auto_now_add=True)
    telegram_sent = models.BooleanField(default=False)
    email_sent = models.BooleanField(default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "key", "day"], name="price_alert_once_per_level_per_day")]
        ordering = ["-created_at"]

    def __str__(self):
        return self.message


class DailyLevel(models.Model):
    """Instructions v1.0, B4: one completed session's spot high, low and close for an index, saved after the close."""

    instrument = models.CharField(max_length=40, help_text='"EXCHANGE:SYMBOL", e.g. "NSE:NIFTY 50".')
    date = models.DateField()
    open = models.FloatField(null=True, blank=True, help_text="B6: the official spot open, for the expiry report.")
    high = models.FloatField()
    low = models.FloatField()
    close = models.FloatField()
    source = models.CharField(max_length=80, default="Exchange feed (day candle)")
    saved_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["instrument", "date"], name="daily_level_once_per_day")]
        indexes = [models.Index(fields=["instrument", "-date"])]

    def __str__(self):
        return f"{self.instrument} {self.date}: H {self.high} L {self.low} C {self.close}"


class AdminNotice(models.Model):
    """Something the developer must check (instructions v1.0, B4 and B9): one row per problem and day, shown in admin."""

    kind = models.CharField(max_length=30)
    key = models.CharField(max_length=120)
    date = models.DateField()
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    resolved = models.BooleanField(default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["kind", "key", "date"], name="admin_notice_once_per_day")]
        ordering = ["resolved", "-created_at"]

    def __str__(self):
        return f"{self.kind}: {self.message}"


class TelegramSettings(models.Model):
    """Bot used to send alerts to traders who link Telegram. Create one with @BotFather."""

    bot_token = models.CharField(max_length=80, blank=True, default="")
    enabled = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Telegram settings"
        verbose_name_plural = "Telegram settings"


class IndexConstituent(models.Model):
    """A stock inside NIFTY 50, BANK NIFTY or SENSEX. NSE lists refresh daily; edit SENSEX here after BSE rebalances."""

    INDEXES = (("nifty", "NIFTY 50"), ("banknifty", "BANK NIFTY"), ("sensex", "SENSEX"), ("nifty500", "NIFTY 500"),
               ("nifty100", "NIFTY 100"), ("midcap150", "NIFTY MIDCAP 150"))

    index_key = models.CharField(max_length=10, choices=INDEXES)
    symbol = models.CharField(max_length=30, help_text="NSE trading symbol, for example RELIANCE.")
    company = models.CharField(max_length=120, blank=True, default="")
    sector = models.CharField(max_length=60, blank=True, default="")
    series = models.CharField(max_length=4, blank=True, default="EQ",
                              help_text="NSE series. Non-EQ stocks (REITs are RR, trade-for-trade is BE) are quoted as SYMBOL-SERIES.")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["index_key", "symbol"]
        constraints = [models.UniqueConstraint(fields=["index_key", "symbol"], name="one_constituent_per_index")]

    def __str__(self):
        return f"{self.get_index_key_display()}: {self.symbol}"


class UniverseStats(models.Model):
    """Once-a-day numbers for each stock on the Market, Money Flow and Intraday pages, from Zerodha daily candles."""

    symbol = models.CharField(max_length=30, unique=True, help_text="NSE symbol, or an index name such as NIFTY 50.")
    stats_on = models.DateField(help_text="Day these numbers were fetched.")
    recent = models.JSONField(default=list, help_text="Last few daily candles [[date, open, high, low, close, volume], ...], oldest first.")
    high_52w = models.FloatField(blank=True, null=True)
    low_52w = models.FloatField(blank=True, null=True)
    avg_volume = models.FloatField(blank=True, null=True, help_text="Average daily volume over the last 20 sessions.")
    fut_symbol = models.CharField(max_length=40, blank=True, default="")
    fut_oi = models.JSONField(default=dict, help_text="{date: closing open interest} for fut_symbol.")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Universe stats"
        verbose_name_plural = "Universe stats"

    def __str__(self):
        return f"{self.symbol} for {self.stats_on}"


class IndexWeights(models.Model):
    """How many index points each stock moves the index per rupee, refitted every trading morning from minute prices."""

    index_key = models.CharField(max_length=10, unique=True)
    computed_on = models.DateField()
    sessions = models.PositiveSmallIntegerField(default=0, help_text="Complete trading sessions used for the fit.")
    fit_error = models.FloatField(default=0, help_text="Typical gap, in index points, between the index and its stocks during the fit.")
    coefficients = models.JSONField(default=dict, help_text="{symbol: index points per rupee}")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Index weights"
        verbose_name_plural = "Index weights"

    def __str__(self):
        return f"{self.index_key} weights from {self.computed_on}"


class StockDailyHistory(models.Model):
    """Recent daily candles for one stock: previous-session pivots and the futures OI change baseline."""

    symbol = models.CharField(max_length=30, unique=True)
    candles = models.JSONField(default=list, help_text="[[date, open, high, low, close], ...] oldest first, cash market.")
    futures_symbol = models.CharField(max_length=40, blank=True, default="")
    futures_oi = models.JSONField(default=dict, help_text="{date: closing OI} for futures_symbol.")
    updated_on = models.DateField(blank=True, null=True)


class RequestThrottle(models.Model):
    """Recent attempts per key (a login name, or one user's alert emails) so guessing and spam are slowed down."""

    key = models.CharField(max_length=120, unique=True)
    count = models.PositiveIntegerField(default=0)
    window_start = models.DateTimeField()
    blocked_until = models.DateTimeField(blank=True, null=True)


class ChargeRate(models.Model):
    """Instructions v1.0, B10: every trading charge rate in one admin table, each with the date it starts and its official
    source. The Tools charges calculator uses the rates in force on the day (GET /api/charges/)."""

    SEGMENTS = [("eqi", "Equity intraday"), ("eqd", "Equity delivery"), ("fut", "Futures"), ("opt", "Options (premium)")]
    CHARGES = [("stt_buy", "STT on buy"), ("stt_sell", "STT on sell"), ("exchange", "Exchange transaction charge"),
               ("stamp", "Stamp duty (buy)"), ("sebi", "SEBI turnover fee"), ("gst", "GST")]

    exchange = models.CharField(max_length=8, default="NSE")
    segment = models.CharField(max_length=4, choices=SEGMENTS)
    charge = models.CharField(max_length=12, choices=CHARGES)
    rate = models.DecimalField(max_digits=12, decimal_places=6)
    basis = models.CharField(max_length=80, help_text='What the rate applies to, e.g. "% of sell value", "₹ per crore of turnover".')
    start_date = models.DateField(help_text="The first day this rate applies.")
    source_url = models.URLField(max_length=500, help_text="The official page or circular the rate comes from.")
    note = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["exchange", "segment", "charge", "-start_date"]
        constraints = [models.UniqueConstraint(fields=["exchange", "segment", "charge", "start_date"], name="charge_rate_once_per_start")]

    def __str__(self):
        return f"{self.exchange} {self.get_segment_display()} {self.get_charge_display()} {self.rate} from {self.start_date}"


class OneTimeCode(models.Model):
    """C1: a six-digit code sent by email to verify a new account or reset a password. Only its hash is stored."""

    PURPOSES = (("signup", "Verify email"), ("reset", "Reset password"))
    email = models.EmailField(db_index=True)
    purpose = models.CharField(max_length=10, choices=PURPOSES)
    code_hash = models.CharField(max_length=128)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    used = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]


class Plan(models.Model):
    """C2: plan names and prices live here, never in code.

    The pricing cards show "₹<monthly price> / Month (Excluding GST), For <months> Months". When the monthly price is
    filled in, the amount charged (monthly price × months + GST) and the days of access are worked out from it on save."""

    GST_RATE = Decimal("0.18")
    name = models.CharField(max_length=60)
    monthly_price = models.DecimalField("Price per month (₹, excluding GST)", max_digits=10, decimal_places=2, blank=True, null=True,
                                        help_text="Shown on the pricing card. Fill this in and the two fields below are worked out on save.")
    months = models.PositiveSmallIntegerField("Months per payment", default=1, help_text="Shown as “For 12 Months”.")
    price = models.DecimalField("Price (₹, including GST)", max_digits=10, decimal_places=2,
                                help_text="The amount charged per payment. Worked out when the monthly price is filled in.")
    period_days = models.PositiveSmallIntegerField("Days of access per payment", default=30)
    description = models.CharField(max_length=240, blank=True, default="")
    features = models.TextField(blank=True, default="", help_text="One feature per line, listed on the pricing card.")
    ribbon = models.CharField(max_length=30, blank=True, default="", help_text="Optional corner ribbon, e.g. “Most popular”.")
    active = models.BooleanField(default=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    def save(self, *args, **kwargs):
        if self.monthly_price is not None:
            self.monthly_price = Decimal(str(self.monthly_price))
            self.months = max(1, int(self.months or 1))
            self.price = (self.monthly_price * self.months * (1 + self.GST_RATE)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            self.period_days = round(self.months * 365 / 12)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} (₹{self.price})"

    class Meta:
        ordering = ["sort_order", "price", "id"]


class Subscription(models.Model):
    """C2: one per user. Access runs to paid_until; cancelling stops the next payment only."""

    STATUSES = (("active", "Active"), ("cancelled", "Cancelled: access until the paid date"), ("payment_failed", "Last payment failed"),
                ("expired", "Expired"))
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="subscription")
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT)
    status = models.CharField(max_length=16, choices=STATUSES, default="active")
    paid_until = models.DateField()
    auto_renew = models.BooleanField(default=True)
    cancelled_at = models.DateTimeField(blank=True, null=True)
    reminded_for = models.DateField(blank=True, null=True)
    provider = models.CharField(max_length=30, blank=True, default="")
    provider_ref = models.CharField(max_length=100, blank=True, default="")
    updated_at = models.DateTimeField(auto_now=True)


class Invoice(models.Model):
    """C2: one per payment attempt. Kept when an account is deleted (the user link is cleared)."""

    STATUSES = (("paid", "Paid"), ("failed", "Failed"))
    number = models.CharField(max_length=30, unique=True)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True, related_name="invoices")
    billed_name = models.CharField(max_length=100, blank=True, default="")
    billed_email = models.EmailField(blank=True, default="")
    plan_name = models.CharField(max_length=60)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    period_start = models.DateField()
    period_end = models.DateField()
    status = models.CharField(max_length=8, choices=STATUSES)
    provider = models.CharField(max_length=30, blank=True, default="")
    provider_ref = models.CharField(max_length=100, blank=True, default="")
    issued_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-issued_at", "-id"]


class UserData(models.Model):
    """C3: watchlists and settings saved to the account, so phone and laptop show the same."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="saved_data")
    key = models.CharField(max_length=60)
    value = models.JSONField(null=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("user", "key")


class DeveloperAlertSettings(models.Model):
    """C10: where server errors are sent. Keep one row."""

    email = models.EmailField("Developer email", blank=True, default="")
    telegram_chat_id = models.CharField("Developer Telegram chat ID", max_length=40, blank=True, default="")
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return "Developer error alerts"

    class Meta:
        verbose_name = "Developer error alerts"
        verbose_name_plural = "Developer error alerts"


class Coupon(models.Model):
    """A code typed on the plan step after sign-up. TIDI ACADEMY (set up 21 Dec 2026) gives 30 days free."""

    code = models.CharField(max_length=40, help_text="As people type it, e.g. TIDI ACADEMY. Case and spaces do not matter.")
    key = models.CharField(max_length=40, unique=True, editable=False)
    free_days = models.PositiveSmallIntegerField("Days of free access", default=30)
    community_link = models.URLField("WhatsApp community link", blank=True, default="",
                                     help_text="When filled in, people who use this code must tap Join on this link before they continue.")
    active = models.BooleanField(default=True)
    valid_until = models.DateField("Last day it can be used", blank=True, null=True)
    max_uses = models.PositiveIntegerField("Most uses", blank=True, null=True, help_text="Blank: no limit.")
    note = models.CharField(max_length=120, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    @staticmethod
    def key_of(code):
        return re.sub(r"[^A-Z0-9]", "", str(code or "").upper())[:40]

    def save(self, *args, **kwargs):
        self.code = " ".join(str(self.code).split()).upper()
        self.key = self.key_of(self.code)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.code

    class Meta:
        ordering = ["-created_at", "-id"]


class CouponUse(models.Model):
    """One per account and code: an account can use a code once."""

    coupon = models.ForeignKey(Coupon, on_delete=models.PROTECT, related_name="uses")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="coupon_uses")
    used_at = models.DateTimeField(auto_now_add=True)
    free_until = models.DateField()

    class Meta:
        ordering = ["-used_at", "-id"]
        constraints = [models.UniqueConstraint(fields=["coupon", "user"], name="one_use_per_account")]


# ---- Website marketing (21 Dec 2026): leads, newsletter, reviews and tracking settings --------------------------------

class MarketingSettings(models.Model):
    """Tracking IDs and official profiles for the public website. Keep one row. Nothing loads until a visitor accepts
    cookies, and each tag loads only when its ID is filled in."""
    ga4_id = models.CharField("Google Analytics 4 measurement ID", max_length=32, blank=True, help_text="Looks like G-XXXXXXXXXX.")
    gtm_id = models.CharField("Google Tag Manager container ID", max_length=32, blank=True, help_text="Looks like GTM-XXXXXXX.")
    meta_pixel_id = models.CharField("Meta Pixel ID", max_length=32, blank=True, help_text="Digits only.")
    search_console_token = models.CharField("Search Console verification token", max_length=120, blank=True,
                                            help_text="The content value of Google's HTML-tag verification.")
    same_as = models.TextField("Official profiles", blank=True,
                               help_text="One URL per line (Instagram, YouTube, LinkedIn, X, Facebook). They go into the "
                                         "Organization schema \"sameAs\" and the site footer, so keep them identical everywhere.")
    whatsapp_number = models.CharField("WhatsApp chat number", max_length=20, default="919606568676",
                                       help_text="Country code and number, digits only.")
    phone = models.CharField("Phone shown on the website", max_length=20, default="+91 96065 68676")
    email = models.EmailField("Contact email shown on the website", blank=True)
    lead_notify_email = models.EmailField("Send new leads to", blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return "Marketing settings"

    class Meta:
        verbose_name = verbose_name_plural = "Marketing settings"


class Lead(models.Model):
    """A call-back or walkthrough request from the website's short form."""
    KINDS = (("callback", "Call back"), ("demo", "Walkthrough booking"))
    kind = models.CharField(max_length=10, choices=KINDS, default="callback")
    name = models.CharField(max_length=80)
    phone = models.CharField("Mobile / WhatsApp", max_length=20)
    email = models.EmailField(blank=True)
    trades_in = models.CharField("What they trade", max_length=60, blank=True)
    preferred_time = models.CharField(max_length=40, blank=True)
    page = models.CharField("Form on page", max_length=200, blank=True)
    utm = models.JSONField("Campaign (UTM)", default=dict, blank=True)
    consent_at = models.DateTimeField()
    contacted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.get_kind_display()})"

    class Meta:
        ordering = ("-created_at",)


class Subscriber(models.Model):
    """A newsletter subscriber who gets the five-email welcome sequence (day 0, 2, 4, 7, 10)."""
    email = models.EmailField(unique=True)
    name = models.CharField(max_length=80, blank=True)
    source = models.CharField(max_length=200, blank=True)
    consent_at = models.DateTimeField()
    token = models.CharField(max_length=40, unique=True)
    step = models.PositiveSmallIntegerField("Welcome emails sent", default=0)
    next_send_at = models.DateTimeField(null=True, blank=True)
    unsubscribed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.email

    class Meta:
        ordering = ("-created_at",)


class Testimonial(models.Model):
    """A real customer review, shown near the sign-up buttons only once approved. Never add invented reviews."""
    name = models.CharField(max_length=80)
    detail = models.CharField("Who they are", max_length=80, blank=True, help_text="e.g. 'Options trader, Pune'.")
    text = models.TextField(max_length=400)
    rating = models.PositiveSmallIntegerField(default=5)
    approved = models.BooleanField(default=False, help_text="Tick only with the customer's written permission to publish.")
    sort = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ("sort", "-created_at")
