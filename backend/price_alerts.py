"""Instructions v1.0, A6: alerts are plain facts.

Only three alerts exist: price crosses yesterday's high or low, price crosses a level the user set, and the ATM straddle
crosses a level the user set. Each is sent once per user, per level, per day, with the same text in the app, on Telegram
and by email, for example: "NIFTY spot crossed yesterday's high of 26,100. Price 26,104 at 10:42 IST." No direction,
no right or wrong marks. Index spot comes from the shared price store (B1), yesterday's high and low from DailyLevel (B4).
"""
import datetime as dt

import requests
from django.db import IntegrityError, transaction

from . import price_store, switches
from .levels import saved_levels
from .logger import log
from .market_calendar import equity_open
from .market_contracts import MARKET_TZ
from .oi_recorder import OPTION_INDEXES
from .dates import date_text   # B12's one date format: "30 Dec 2026"

ALERT_INDEXES = ("nifty", "banknifty", "finnifty", "midcpnifty", "sensex")
MAX_RULES = 30
FRESH_SECONDS = 120
LAST_TTL = 18 * 3600


def number(value):
    """26100 -> "26,100"; 26104.35 -> "26,104.35"."""
    text = f"{value:,.2f}"
    return text[:-3] if text.endswith(".00") else text




def message(kind, index_key, level, price, at, expiry=None):
    label = OPTION_INDEXES[index_key]
    when = f"Price {number(price)} at {at.astimezone(MARKET_TZ):%H:%M} IST."
    if kind == "prev_high":
        return f"{label} spot crossed yesterday's high of {number(level)}. {when}"
    if kind == "prev_low":
        return f"{label} spot crossed yesterday's low of {number(level)}. {when}"
    if kind == "price_level":
        return f"{label} spot crossed your level of {number(level)}. {when}"
    return f"{label} ATM straddle ({date_text(expiry)} expiry) crossed your level of {number(level)}. {when}"


def crossed(previous, current, level):
    """True when the price moved through `level` between two checks (touching it counts)."""
    if previous is None or current is None or level is None:
        return False
    return previous < level <= current or previous > level >= current


def spot_now(index_key, now):
    entry = price_store.spot(index_key)
    if not entry or now.timestamp() - entry["time"] > FRESH_SECONDS:
        return None
    return entry["price"]


def straddle_now(index_key, now):
    """(ATM straddle price, expiry) of the nearest expiry recorded this minute or the last one, or (None, None)."""
    from .models import StraddleMinute
    from .straddle import line_total
    since = (now - dt.timedelta(seconds=FRESH_SECONDS)).astimezone(MARKET_TZ).replace(tzinfo=None)
    row = (StraddleMinute.objects.filter(index_key=index_key, expiry__gte=now.date(), minute__gte=since)
           .order_by("expiry", "-minute").first())
    if row is None:
        return None, None
    return line_total(row.lines), row.expiry


def _last(series):
    from .live_cache import safe_get
    return safe_get(f"price-alerts:last:{series}")


def _remember(series, value, day):
    from .live_cache import safe_set
    safe_set(f"price-alerts:last:{series}", {"value": value, "day": day.isoformat()}, LAST_TTL)


def previous_value(series, day):
    stored = _last(series)
    return stored["value"] if stored and stored.get("day") == day.isoformat() else None


def send_telegram(chat_id, text):
    from .models import TelegramSettings
    settings = TelegramSettings.objects.filter(enabled=True).exclude(bot_token="").first()
    if not settings or not chat_id:
        return False
    try:
        requests.post(f"https://api.telegram.org/bot{settings.bot_token}/sendMessage", json={"chat_id": chat_id, "text": text},
                      timeout=6).raise_for_status()
        return True
    except Exception as exc:
        log(f"Telegram alert not delivered ({type(exc).__name__}).", "ERROR")
        return False


def deliver_email(smtp, address, subject, text):
    """Send one plain-text email with these SMTP settings; raises the SMTP error (used by the admin's test button)."""
    from django.core.mail import EmailMessage, get_connection
    connection = get_connection(host=smtp.host, port=smtp.port, username=smtp.username or None, password=smtp.password or None,
                                use_tls=smtp.use_tls, use_ssl=smtp.use_ssl, timeout=20)
    sender = smtp.from_email or smtp.username
    EmailMessage(subject, text, f"Samatryx Terminal <{sender}>", [address], connection=connection).send(fail_silently=False)


def send_email(address, text, subject="Samatryx Terminal alert"):
    """Sign-up and password codes, alerts and newsletter emails all go through the one SMTP setting in admin."""
    from .views import get_enabled_smtp_settings
    smtp = get_enabled_smtp_settings()
    if not smtp or not address or not (smtp.from_email or smtp.username):
        if address:
            log("Email not sent: no SMTP setting is turned on in admin (SMTP Settings).", "ERROR")
        return False
    try:
        deliver_email(smtp, address, subject, text)
        return True
    except Exception as exc:
        log(f"Email not delivered ({type(exc).__name__}: {str(exc)[:160]}).", "ERROR")
        return False


def deliver(event):
    """The app already shows the saved event; Telegram and email get the same text."""
    from .models import TraderProfile
    chat_id = TraderProfile.objects.filter(user=event.user).values_list("telegram_chat_id", flat=True).first()
    event.telegram_sent = send_telegram(chat_id, event.message)
    event.email_sent = send_email(event.user.alert_email, event.message)
    event.save(update_fields=["telegram_sent", "email_sent"])


def record(user, key, day, text, price):
    """A new event, or None when this user already had this level today."""
    from .models import PriceAlertEvent
    try:
        with transaction.atomic():
            event, created = PriceAlertEvent.objects.get_or_create(user=user, key=key, day=day, defaults={"message": text, "price": price})
    except IntegrityError:
        return None
    return event if created else None


def run_price_alerts(now=None, send=deliver):
    """Minute job: compare each watched price with the last check and send the alerts it crossed."""
    from .models import PriceAlertRule
    from .instruments import OPTION_SPOT_INSTRUMENTS
    now = now or dt.datetime.now(MARKET_TZ)
    if not equity_open(now):
        return []
    from .data_badge import stream_state
    if stream_state(now) == "stopped":
        return []   # D3: alerts pause while the feed is Stopped
    day = now.date()
    rules = [rule for rule in PriceAlertRule.objects.filter(on=True, index_key__in=ALERT_INDEXES).select_related("user")
             if switches.index_on(rule.index_key)]
    keys = {rule.index_key for rule in rules}
    spots = {key: spot_now(key, now) for key in keys}
    straddles = {key: straddle_now(key, now) for key in {rule.index_key for rule in rules if rule.kind == "straddle_level"}}
    names = {key: "{}:{}".format(*OPTION_SPOT_INSTRUMENTS[key]) for key in keys}
    yesterday = saved_levels(list(names.values()), now, session=day) if any(rule.kind == "prev_high_low" for rule in rules) else {}
    before = {f"spot:{key}": previous_value(f"spot:{key}", day) for key in spots}
    before.update({f"straddle:{key}:{expiry}": previous_value(f"straddle:{key}:{expiry}", day) for key, (_, expiry) in straddles.items() if expiry})
    sent = []
    for rule in rules:
        key = rule.index_key
        if rule.kind == "straddle_level":
            price, expiry = straddles.get(key, (None, None))
            checks = [("straddle_level", rule.level, before.get(f"straddle:{key}:{expiry}"))] if expiry else []
        else:
            price, expiry = spots.get(key), None
            if rule.kind == "prev_high_low":
                saved = yesterday.get(names[key]) or {}
                checks = [("prev_high", saved.get("high"), before.get(f"spot:{key}")), ("prev_low", saved.get("low"), before.get(f"spot:{key}"))] \
                    if saved.get("levels") else []   # only from a checked, right-day high and low
            else:
                checks = [("price_level", rule.level, before.get(f"spot:{key}"))]
        for kind, level, previous in checks:
            if not crossed(previous, price, level):
                continue
            event = record(rule.user, f"{kind}:{key}:{level:.2f}", day, message(kind, key, level, price, now, expiry), price)
            if event:
                sent.append(event)
                send(event)
    for key, price in spots.items():
        if price is not None:
            _remember(f"spot:{key}", price, day)
    for key, (price, expiry) in straddles.items():
        if price is not None and expiry:
            _remember(f"straddle:{key}:{expiry}", price, day)
    return sent


def rule_payload(rule):
    return {"id": rule.id, "kind": rule.kind, "index": rule.index_key, "label": OPTION_INDEXES.get(rule.index_key, rule.index_key),
            "level": rule.level, "on": rule.on}


def event_payload(event):
    return {"id": event.id, "message": event.message, "price": event.price, "day": event.day.isoformat(),
            "time": int(event.created_at.timestamp()), "telegram": event.telegram_sent, "email": event.email_sent}


def parse_rule(body):
    """(kind, index_key, level) from a request body, or ValueError with the message to show."""
    kind, index_key = body.get("kind"), body.get("index")
    if kind not in ("prev_high_low", "price_level", "straddle_level"):
        raise ValueError("Choose yesterday's high or low, a price level or a straddle level.")
    if index_key not in ALERT_INDEXES or not switches.index_on(index_key):
        raise ValueError("Choose " + ", ".join(OPTION_INDEXES[key] for key in ALERT_INDEXES if switches.index_on(key)) + ".")
    if kind == "prev_high_low":
        return kind, index_key, None
    try:
        level = round(float(body.get("level")), 2)
    except (TypeError, ValueError):
        raise ValueError("Enter a level.") from None
    if not 0 < level < 10_000_000:
        raise ValueError("Enter a level above zero.")
    return kind, index_key, level
