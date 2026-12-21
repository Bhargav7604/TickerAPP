"""Website marketing (21 Dec 2026): the short lead form (call back or walkthrough booking), the newsletter with its
five-email welcome sequence, and the tracking settings the public pages read. Every form needs explicit consent;
nothing here is sent to any third party except by email through the site's own SMTP settings."""
import datetime as dt
import json
import re
import secrets

from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .accounts import client_ip
from .logger import log

SETTINGS_KEY = "marketing-settings-v1"
HOURLY_LIMIT = 6            # form posts an hour from one address
WELCOME_DAYS = (0, 2, 4, 7, 10)
PHONE = re.compile(r"^\+?[0-9 ()-]{10,16}$")
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
TRADES = ("Index options", "Stock F&O", "Shares (cash)", "Commodities", "Just learning")
RISK_LINE = ("Samatryx Terminal describes the market. It does not give buy or sell advice. "
             "F&O trading is high risk, and most individual traders lose money.")


def marketing_settings():
    """The one settings row as a dict (cached briefly), with defaults when it does not exist yet."""
    values = cache.get(SETTINGS_KEY)
    if values is None:
        from .models import MarketingSettings
        row = MarketingSettings.objects.order_by("id").first() or MarketingSettings()
        values = {"ga4": row.ga4_id.strip(), "gtm": row.gtm_id.strip(), "pixel": row.meta_pixel_id.strip(),
                  "searchConsole": row.search_console_token.strip(),
                  "sameAs": [line.strip() for line in row.same_as.splitlines() if line.strip().startswith("https://")],
                  "whatsapp": re.sub(r"\D", "", row.whatsapp_number), "phone": row.phone.strip(), "email": row.email.strip(),
                  "notify": row.lead_notify_email.strip()}
        cache.set(SETTINGS_KEY, values, 30)
    return values


def clear_settings_cache():
    cache.delete(SETTINGS_KEY)


def send_mail(address, subject, text):
    """One plain-text email through the admin's SMTP settings. Local runs may print it instead (dev settings)."""
    from .price_alerts import send_email
    if send_email(address, text, subject=subject):
        return True
    if settings.DEBUG and getattr(settings, "PRINT_EMAILS_TO_CONSOLE", False):
        print(f"[local only] email to {address}: {subject}\n{text}\n", flush=True)
        return True
    return False


def allowed(request, what):
    key = f"marketing-{what}:{client_ip(request)}"
    count = cache.get(key, 0)
    if count >= HOURLY_LIMIT:
        return False
    cache.set(key, count + 1, 3600)
    return True


def body_of(request):
    try:
        data = json.loads(request.body or b"{}")
    except ValueError:
        data = {}
    return data if isinstance(data, dict) else {}


def clean(value, limit):
    return re.sub(r"\s+", " ", str(value or "")).strip()[:limit]


def utm_of(data):
    raw = data.get("utm") if isinstance(data.get("utm"), dict) else {}
    return {key: clean(raw.get(key), 80) for key in ("source", "medium", "campaign", "term", "content", "gclid", "fbclid") if raw.get(key)}


@csrf_exempt
@require_http_methods(["POST"])
def lead(request):
    """A call-back or walkthrough request: name, mobile, optional email, what they trade, consent."""
    data = body_of(request)
    if data.get("website"):   # a hidden field only bots fill in
        return JsonResponse({"type": "success"})
    name, phone, email = clean(data.get("name"), 80), clean(data.get("phone"), 20), clean(data.get("email"), 120).lower()
    kind = "demo" if data.get("kind") == "demo" else "callback"
    if not name or not PHONE.match(phone):
        return JsonResponse({"type": "error", "message": "Enter your name and a 10-digit mobile number."}, status=400)
    if email and not EMAIL.match(email):
        return JsonResponse({"type": "error", "message": "Check the email address."}, status=400)
    if data.get("consent") is not True:
        return JsonResponse({"type": "error", "message": "Tick the box so we may contact you."}, status=400)
    if not allowed(request, "lead"):
        return JsonResponse({"type": "error", "message": "Too many requests. Please message us on WhatsApp instead."}, status=429)
    from .models import Lead
    row = Lead.objects.create(kind=kind, name=name, phone=phone, email=email, trades_in=clean(data.get("trades"), 60),
                              preferred_time=clean(data.get("time"), 40), page=clean(data.get("page"), 200),
                              utm=utm_of(data), consent_at=timezone.now())
    notify = marketing_settings()["notify"]
    if notify:
        send_mail(notify, f"New website {row.get_kind_display().lower()}: {name}",
                  f"{name}\n{phone}\n{email or '-'}\nTrades: {row.trades_in or '-'}\nTime: {row.preferred_time or '-'}\n"
                  f"Page: {row.page or '-'}\nCampaign: {json.dumps(row.utm) if row.utm else '-'}")
    return JsonResponse({"type": "success", "thankYou": f"/thank-you/?type={kind}"})


@csrf_exempt
@require_http_methods(["POST"])
def newsletter(request):
    """Newsletter sign-up with consent; the first welcome email (with the expiry-day checklist) goes out at once."""
    data = body_of(request)
    if data.get("website"):
        return JsonResponse({"type": "success"})
    email, name = clean(data.get("email"), 120).lower(), clean(data.get("name"), 80)
    if not EMAIL.match(email):
        return JsonResponse({"type": "error", "message": "Enter a valid email address."}, status=400)
    if data.get("consent") is not True:
        return JsonResponse({"type": "error", "message": "Tick the box to get the emails."}, status=400)
    if not allowed(request, "newsletter"):
        return JsonResponse({"type": "error", "message": "Too many requests. Please try again later."}, status=429)
    from .models import Subscriber
    row = Subscriber.objects.filter(email=email).first()
    if row is None:
        row = Subscriber.objects.create(email=email, name=name, source=clean(data.get("page"), 200), consent_at=timezone.now(),
                                        token=secrets.token_urlsafe(24), next_send_at=timezone.now())
    elif row.unsubscribed_at:
        row.unsubscribed_at, row.consent_at, row.step, row.next_send_at = None, timezone.now(), 0, timezone.now()
        row.save(update_fields=["unsubscribed_at", "consent_at", "step", "next_send_at"])
    send_due_welcome_emails(only=row.pk)
    return JsonResponse({"type": "success", "thankYou": "/thank-you/?type=newsletter"})


def cta_of(email):
    """The email's button, or the tools page while the page it points to is not published yet."""
    from frontend.public_pages.content import by_path
    path = email["cta"]["path"]
    if path.startswith("/#") or path.split("?")[0] in by_path():
        return email["cta"]["label"], path
    return "See what each tool shows", "/tools/"


def welcome_text(email, row, base):
    lines = [paragraph for item in email["paragraphs"] for paragraph in (item, "")]   # each email writes its own greeting
    label, path = cta_of(email)
    lines += [f"{label}: {base}{path}", "", "—", RISK_LINE,
              f"Unsubscribe: {base}/unsubscribe/{row.token}/"]
    return "\n".join(lines)


def send_due_welcome_emails(now=None, only=None):
    """Send every welcome email that is due (a minute job in the market-feed worker); returns how many went out."""
    from frontend.public_pages.emails import WELCOME
    from .models import Subscriber
    now = now or timezone.now()
    base = getattr(settings, "SITE_URL", "").rstrip("/")
    rows = Subscriber.objects.filter(unsubscribed_at__isnull=True, next_send_at__lte=now, step__lt=len(WELCOME))
    if only:
        rows = rows.filter(pk=only)
    sent = 0
    for row in rows[:50]:
        email = WELCOME[row.step]
        if not send_mail(row.email, email["subject"], welcome_text(email, row, base)):
            continue
        row.step += 1
        row.next_send_at = (row.created_at + dt.timedelta(days=WELCOME[row.step]["day"])) if row.step < len(WELCOME) else None
        row.save(update_fields=["step", "next_send_at"])
        sent += 1
    return sent
