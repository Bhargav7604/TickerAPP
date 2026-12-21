"""Instructions v1.0, Stage 3 accounts.

C1: sign-up with name, email, mobile and password, verified by a code sent by email; forgot password.
C7: passwords are hashed and checked against Django's password rules; sign-in, code and sign-up attempts are limited.
C8: Download my data and Delete my account (the password is asked for before deletion).
"""
import datetime as dt
import json
import re
import secrets

from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_http_methods

from . import switches
from .market_contracts import MARKET_TZ
from .throttle import blocked_minutes, clear, record_failure
from .views import issue_token, protected

CODE_MINUTES = 10
CODE_ATTEMPTS = 5
SEND_LIMIT, SEND_WINDOW = 5, dt.timedelta(hours=1)
SIGNUP_CLOSED = "Sign-up is not open yet."
CODE_SENT = "We sent a six-digit code to {email}. It works for 10 minutes."
RESET_SENT = "If an account uses this email, we sent it a six-digit code. It works for 10 minutes."
BAD_CODE = "The code is wrong or has expired. Ask for a new one."
MOBILE = re.compile(r"^(\+91)?[6-9]\d{9}$")
# Sign-up asks what the person trades (21 Dec 2026). Keys are stored on the account; labels are shown.
TRADES = {"index_options": "Index options", "stock_fno": "Stock F&O", "shares": "Shares", "commodities": "Commodities", "currency": "Currency"}


def reply(message, status=400, kind="error", **extra):
    return JsonResponse({"type": kind, "message": message, **extra}, status=status)


def body(request):
    try:
        return json.loads(request.body or "{}")
    except ValueError:
        return {}


def client_ip(request):
    forwarded = request.headers.get("X-Forwarded-For", "")
    return (forwarded.split(",")[0].strip() if forwarded else request.META.get("REMOTE_ADDR", "")) or "unknown"


def password_problems(password, user=None):
    try:
        validate_password(password, user)
        return ""
    except ValidationError as exc:
        return " ".join(exc.messages)


def send_code(email, purpose, user=None):
    """Store a new code (hashed) and email it. Returns False when no email could be sent."""
    from .models import OneTimeCode
    from .price_alerts import send_email
    code = f"{secrets.randbelow(10 ** 6):06d}"
    OneTimeCode.objects.filter(email__iexact=email, purpose=purpose, used=False).update(used=True)
    OneTimeCode.objects.create(email=email.lower(), purpose=purpose, code_hash=make_password(code),
                               expires_at=timezone.now() + dt.timedelta(minutes=CODE_MINUTES))
    what = "verify your email" if purpose == "signup" else "reset your password"
    text = (f"Your Samatryx Terminal code to {what} is:\n\n    {code}\n\nIt works for {CODE_MINUTES} minutes. "
            "Do not share it with anyone; Samatryx Terminal will never ask you for it.\n\n"
            "If you did not ask for this code, you can ignore this email.\n\nSamatryx Terminal")
    if send_email(email, text, subject=f"{code} is your Samatryx Terminal code"):
        return True
    from django.conf import settings
    if settings.DEBUG and getattr(settings, "PRINT_EMAILS_TO_CONSOLE", False):   # local trial runs only (dev settings)
        print(f"[local only] Samatryx Terminal code for {email} to {what}: {code}", flush=True)
        return True
    return False


def check_code(email, purpose, code):
    """True and the code is used up, or False (and the attempt counted)."""
    from .models import OneTimeCode
    row = OneTimeCode.objects.filter(email__iexact=email, purpose=purpose, used=False, expires_at__gt=timezone.now()).first()
    if not row or row.attempts >= CODE_ATTEMPTS:
        return False
    if not check_password(str(code or "").strip(), row.code_hash):
        row.attempts += 1
        row.save(update_fields=["attempts"])
        return False
    row.used = True
    row.save(update_fields=["used"])
    return True


def send_allowed(request, email):
    """At most five codes an hour for one email and twenty for one address."""
    for key, limit in ((f"code-email:{email.lower()}", SEND_LIMIT), (f"code-ip:{client_ip(request)}", 4 * SEND_LIMIT)):
        if blocked_minutes(key):
            return False
        record_failure(key, limit=limit, window=SEND_WINDOW, block=SEND_WINDOW)
    return True


@never_cache
@require_GET
def signup_status(request):
    """The sign-in page asks whether to show Create account (no sign-in needed)."""
    return JsonResponse({"type": "success", "open": switches.is_on("signup")})


@csrf_exempt
@require_http_methods(["POST"])
def signup(request):
    from .models import User
    if not switches.is_on("signup"):
        return reply(SIGNUP_CLOSED, 403)
    data = body(request)
    name = str(data.get("name", "")).strip()[:100]
    email = str(data.get("email", "")).strip().lower()
    mobile = re.sub(r"[\s-]", "", str(data.get("mobile", "")))
    password = str(data.get("password", ""))
    trades = data.get("trades") if isinstance(data.get("trades"), list) else []
    trades = [key for key in TRADES if key in {str(item) for item in trades}]
    try:
        validate_email(email)
    except ValidationError:
        return reply("Enter a valid email address.")
    if len(name) < 2:
        return reply("Enter your name.")
    if not MOBILE.match(mobile):
        return reply("Enter a 10-digit Indian mobile number.")
    if not trades:
        return reply("Choose what you trade.")
    problems = password_problems(password, User(username=email, email=email, full_name=name))
    if problems:
        return reply(problems)
    existing = User.objects.filter(email__iexact=email).first() or User.objects.filter(username__iexact=email).first()
    if existing and (existing.email_verified or not existing.joined_at):
        return reply("An account already uses this email. Sign in, or use Forgot password.")
    if not send_allowed(request, email):
        return reply("Too many codes asked for. Try again in an hour.", 429)
    user = existing or User(username=email, email=email)
    user.full_name, user.mobile, user.email_verified, user.trades_in = name, mobile, False, ",".join(trades)
    user.joined_at = user.joined_at or timezone.now()
    # 21 Dec 2026: after sign-up comes the plan step; a new account opens the terminal once it has a plan or a coupon.
    user.valid_until = dt.datetime.now(MARKET_TZ).date() - dt.timedelta(days=1)
    user.set_password(password)
    user.save()
    if not send_code(email, "signup", user):
        return reply("We could not send the code right now. Try again in a few minutes.", 503)
    return reply(CODE_SENT.format(email=email), 200, "success", email=email)


@csrf_exempt
@require_http_methods(["POST"])
def signup_verify(request):
    from .models import User
    data = body(request)
    email = str(data.get("email", "")).strip().lower()
    key = f"verify:{email}"
    wait = blocked_minutes(key)
    if wait:
        return reply(f"Too many wrong codes. Try again in {wait} minute{'s' if wait != 1 else ''}.", 429)
    user = User.objects.filter(email__iexact=email, email_verified=False).exclude(joined_at=None).first()
    if not user or not check_code(email, "signup", data.get("code")):
        record_failure(key)
        return reply(BAD_CODE)
    clear(key)
    user.email_verified = True
    user.save(update_fields=["email_verified"])
    return JsonResponse({"type": "success", "message": "Your email is verified.", "jwtToken": issue_token(user),
                         "planRequired": bool(user.valid_until and user.valid_until < dt.datetime.now(MARKET_TZ).date())})


@csrf_exempt
@require_http_methods(["POST"])
def signup_resend(request):
    from .models import User
    email = str(body(request).get("email", "")).strip().lower()
    user = User.objects.filter(email__iexact=email, email_verified=False).exclude(joined_at=None).first()
    if user:
        if not send_allowed(request, email):
            return reply("Too many codes asked for. Try again in an hour.", 429)
        send_code(email, "signup", user)
    return reply(CODE_SENT.format(email=email), 200, "success", email=email)


@csrf_exempt
@require_http_methods(["POST"])
def password_forgot(request):
    """Same answer whether or not the email has an account, so the page does not reveal who has one."""
    from .models import User
    email = str(body(request).get("email", "")).strip().lower()
    user = User.objects.filter(email__iexact=email).first()
    if user and send_allowed(request, email):
        send_code(email, "reset", user)
    return reply(RESET_SENT, 200, "success")


@csrf_exempt
@require_http_methods(["POST"])
def password_reset(request):
    from .models import User
    data = body(request)
    email = str(data.get("email", "")).strip().lower()
    key = f"reset:{email}"
    wait = blocked_minutes(key)
    if wait:
        return reply(f"Too many wrong codes. Try again in {wait} minute{'s' if wait != 1 else ''}.", 429)
    user = User.objects.filter(email__iexact=email).first()
    password = str(data.get("password", ""))
    if user:
        problems = password_problems(password, user)
        if problems:
            return reply(problems)
    if not user or not check_code(email, "reset", data.get("code")):
        record_failure(key)
        return reply(BAD_CODE)
    clear(key)
    clear(f"login:{user.username.lower()}")
    user.set_password(password)          # also ends every signed-in session
    user.email_verified = True           # the code proved the email
    user.save()
    return reply("Your password is changed. Sign in with the new password.", 200, "success")


# ---- C8: my data -------------------------------------------------------------------------------------------------

def user_from(request):
    auth = protected(request, allow_expired=True)
    return (None, auth) if isinstance(auth, JsonResponse) else (auth[1], None)


def export_payload(user):
    from .models import CheckIn, Invoice, PriceAlertEvent, PriceAlertRule, Subscription, Trade, TraderProfile, User, UserData
    user = User.objects.get(pk=user.pk)
    profile = TraderProfile.objects.filter(user=user).values(
        "capital", "risk_per_trade_pct", "monthly_loss_limit", "brokerage_per_order", "daily_loss_limit", "daily_trade_limit",
        "language", "telegram_chat_id").first()
    subscription = Subscription.objects.filter(user=user).select_related("plan").first()

    def rows(queryset, fields):
        return [{field: (value.isoformat() if hasattr(value, "isoformat") else value) for field, value in row.items()}
                for row in queryset.values(*fields)]

    return {
        "exportedAt": dt.datetime.now(MARKET_TZ).isoformat(timespec="seconds"),
        "account": {"username": user.username, "name": user.full_name, "email": user.email, "mobile": user.mobile,
                    "joinedAt": user.joined_at.isoformat() if user.joined_at else None, "alertEmail": user.alert_email},
        "limits": profile,
        "trades": rows(Trade.objects.filter(user=user).order_by("opened_at"),
                       ["opened_at", "closed_at", "practice", "index_key", "symbol", "instrument", "strike", "expiry", "side", "lots",
                        "lot_size", "entry", "stop", "exit", "emotion", "note"]),
        "checkIns": rows(CheckIn.objects.filter(user=user).order_by("date"), ["date", "slept_well", "upset", "chasing_loss"]),
        "priceAlerts": rows(PriceAlertRule.objects.filter(user=user), ["kind", "index_key", "level", "on"]),
        "alertsSent": rows(PriceAlertEvent.objects.filter(user=user), ["day", "message", "price"]),
        "savedData": {row.key: row.value for row in UserData.objects.filter(user=user)},
        "plan": {"name": subscription.plan.name, "status": subscription.status, "paidUntil": subscription.paid_until.isoformat()}
        if subscription else None,
        "invoices": rows(Invoice.objects.filter(user=user), ["number", "plan_name", "amount", "period_start", "period_end", "status", "issued_at"]),
    }


@never_cache
@require_GET
def my_data(request):
    user, failure = user_from(request)
    if failure:
        return failure
    text = json.dumps(export_payload(user), indent=2, default=str, ensure_ascii=False)
    response = HttpResponse(text, content_type="application/json; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="samatryx-terminal-my-data.json"'
    return response


@csrf_exempt
@require_http_methods(["POST"])
def delete_account(request):
    """Deletes the account and everything saved with it. Invoices are kept for the tax record with the user link cleared."""
    user, failure = user_from(request)
    if failure:
        return failure
    from .models import User
    user = User.objects.get(pk=user.pk)
    key = f"delete:{user.pk}"
    if blocked_minutes(key):
        return reply("Too many wrong passwords. Try again later.", 429)
    if not user.check_password(str(body(request).get("password", ""))):
        record_failure(key)
        return reply("The password is wrong.", 403)
    clear(key)
    user.delete()
    return reply("Your account and its data are deleted.", 200, "success")
