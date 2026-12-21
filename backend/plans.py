"""Instructions v1.0, C2: plans page, payment, invoice, renewal reminder and cancellation.

Plan names and prices are kept in admin (Plan), never in code. Until a payment company is chosen the Payments switch stays
off: the plans page shows the plans and takes no payment. Cancelling stops the next payment; access continues until the
paid date. A failed payment leaves access running to the paid date. After the paid date the account can still sign in, but
only the plans and account pages open until it pays again.
"""
import datetime as dt
import json

from django.conf import settings
from django.db import transaction
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.utils.html import escape
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_http_methods

from . import switches
from .dates import date_text
from .market_contracts import MARKET_TZ
from .throttle import blocked_minutes, record_failure
from .views import protected

PAYMENTS_OFF = "Payment is not switched on yet."
NO_PROVIDER = "No payment company is set up yet."
REMINDER_DAYS = 3
COUPON_LIMIT, COUPON_WINDOW = 10, dt.timedelta(hours=1)
BAD_COUPON = "This coupon code is not valid."


class TestProvider:
    """Local and automated tests only (DEBUG): pays at once, or fails when asked to."""
    name = "test"

    def __init__(self, fail=False):
        self.fail = fail

    def charge(self, user, plan, renewal=False):
        return (not self.fail), f"test-{timezone.now().timestamp():.0f}"


def provider():
    """The payment company in use. None until one is chosen (instructions v1.0, Stage 0 decision for C2)."""
    return TestProvider() if settings.DEBUG else None


def today():
    return dt.datetime.now(MARKET_TZ).date()


def user_from(request):
    auth = protected(request, allow_expired=True)
    return (None, auth) if isinstance(auth, JsonResponse) else (auth[1], None)


def plan_payload(plan):
    return {"id": plan.id, "name": plan.name, "price": float(plan.price), "periodDays": plan.period_days, "description": plan.description,
            "monthlyPrice": float(plan.monthly_price) if plan.monthly_price is not None else None, "months": plan.months,
            "features": [line.strip() for line in plan.features.splitlines() if line.strip()], "ribbon": plan.ribbon}


def community_status(user):
    """After a coupon with a WhatsApp community link, the person taps Join before going on."""
    from .models import CouponUse
    use = CouponUse.objects.filter(user=user).exclude(coupon__community_link="").select_related("coupon").first()
    needed = bool(use) and user.community_joined_at is None
    return {"required": needed, "link": use.coupon.community_link if use else ""}


def subscription_payload(subscription, day=None):
    if not subscription:
        return None
    day = day or today()
    return {"plan": plan_payload(subscription.plan), "status": subscription.status, "statusText": dict(subscription.STATUSES)[subscription.status],
            "paidUntil": subscription.paid_until.isoformat(), "paidUntilText": date_text(subscription.paid_until),
            "autoRenew": subscription.auto_renew, "active": subscription.paid_until >= day}


def invoice_payload(invoice):
    return {"number": invoice.number, "plan": invoice.plan_name, "amount": float(invoice.amount), "status": invoice.status,
            "periodStart": invoice.period_start.isoformat(), "periodEnd": invoice.period_end.isoformat(),
            "issuedAt": invoice.issued_at.isoformat(timespec="minutes") if invoice.issued_at else None}


@transaction.atomic
def record_payment(user, plan, ok, provider_name, reference, day=None):
    """Apply one payment result: extend access and issue a paid invoice, or issue a failed invoice and keep the paid date."""
    from .models import Invoice, Subscription, User
    day = day or today()
    user = User.objects.select_for_update().get(pk=user.pk)
    subscription = Subscription.objects.filter(user=user).first()
    current_end = subscription.paid_until if subscription else None
    start = max(day, current_end + dt.timedelta(days=1)) if current_end else day
    end = start + dt.timedelta(days=plan.period_days - 1)
    invoice = Invoice.objects.create(number=f"PENDING-{timezone.now().timestamp()}-{user.pk}", user=user, billed_name=user.full_name or user.username,
                                     billed_email=user.email or user.alert_email or "", plan_name=plan.name, amount=plan.price,
                                     period_start=start, period_end=end, status="paid" if ok else "failed",
                                     provider=provider_name, provider_ref=reference or "")
    invoice.number = f"SAM-{invoice.issued_at:%Y}-{invoice.pk:06d}"
    invoice.save(update_fields=["number"])
    if ok:
        if subscription:
            subscription.plan, subscription.paid_until, subscription.status, subscription.auto_renew = plan, end, "active", True
            subscription.cancelled_at = None
        else:
            subscription = Subscription(user=user, plan=plan, paid_until=end, status="active")
        subscription.provider, subscription.provider_ref = provider_name, reference or ""
        subscription.save()
        user.valid_until = end
        user.save(update_fields=["valid_until"])
    elif subscription:
        subscription.status = "payment_failed"
        subscription.save(update_fields=["status", "updated_at"])
    return invoice, subscription


@never_cache
@require_GET
def plans(request):
    from .models import Invoice, Plan, Subscription
    user, failure = user_from(request)
    if failure:
        return failure
    subscription = Subscription.objects.filter(user=user).select_related("plan").first()
    return JsonResponse({"type": "success", "payments": switches.is_on("payments"), "message": "" if switches.is_on("payments") else PAYMENTS_OFF,
                         "plans": [plan_payload(plan) for plan in Plan.objects.filter(active=True)], "community": community_status(user),
                         "subscription": subscription_payload(subscription),
                         "accessUntil": user.valid_until.isoformat() if user.valid_until else None,
                         "invoices": [invoice_payload(invoice) for invoice in Invoice.objects.filter(user=user)[:24]]})


@never_cache
@require_GET
def public_plans(request):
    """The landing page's pricing cards (no sign-in)."""
    from .models import Plan
    return JsonResponse({"type": "success", "plans": [plan_payload(plan) for plan in Plan.objects.filter(active=True)]})


@csrf_exempt
@require_http_methods(["POST"])
def redeem_coupon(request):
    """The plan step's coupon box. A code works once per account and gives its days of free access from today."""
    from .models import Coupon, CouponUse, User
    user, failure = user_from(request)
    if failure:
        return failure
    key = f"coupon:{user.pk}"
    wait = blocked_minutes(key)
    if wait:
        return JsonResponse({"type": "error", "message": f"Too many wrong codes. Try again in {wait} minute{'s' if wait != 1 else ''}."}, status=429)
    try:
        code = str(json.loads(request.body or "{}").get("code", ""))
    except ValueError:
        code = ""
    if not Coupon.key_of(code):
        return JsonResponse({"type": "error", "message": "Enter a coupon code."}, status=400)
    day = today()
    with transaction.atomic():
        coupon = Coupon.objects.select_for_update().filter(key=Coupon.key_of(code), active=True).first()
        if not coupon or (coupon.valid_until and coupon.valid_until < day):
            record_failure(key, limit=COUPON_LIMIT, window=COUPON_WINDOW, block=COUPON_WINDOW)
            return JsonResponse({"type": "error", "message": BAD_COUPON}, status=400)
        if CouponUse.objects.filter(coupon=coupon, user=user).exists():
            return JsonResponse({"type": "error", "message": "You have already used this coupon."}, status=400)
        if coupon.max_uses is not None and coupon.uses.count() >= coupon.max_uses:
            return JsonResponse({"type": "error", "message": "This coupon code has been fully used."}, status=400)
        free_until = day + dt.timedelta(days=coupon.free_days - 1)
        CouponUse.objects.create(coupon=coupon, user=user, free_until=free_until)
        user = User.objects.select_for_update().get(pk=user.pk)
        if not user.valid_until or user.valid_until < free_until:
            user.valid_until = free_until
            user.save(update_fields=["valid_until"])
    return JsonResponse({"type": "success", "message": f"Coupon applied. Samatryx Terminal is free for you until {date_text(user.valid_until)}.",
                         "accessUntil": user.valid_until.isoformat(), "accessUntilText": date_text(user.valid_until),
                         "community": community_status(user)})


@csrf_exempt
@require_http_methods(["POST"])
def community_joined(request):
    """The person tapped Join on the WhatsApp community step (we cannot see whether they joined)."""
    user, failure = user_from(request)
    if failure:
        return failure
    if user.community_joined_at is None:
        user.community_joined_at = timezone.now()
        user.save(update_fields=["community_joined_at"])
    return JsonResponse({"type": "success", "community": community_status(user)})


@csrf_exempt
@require_http_methods(["POST"])
def subscribe(request):
    from .models import Plan
    user, failure = user_from(request)
    if failure:
        return failure
    if not switches.is_on("payments"):
        return JsonResponse({"type": "error", "message": PAYMENTS_OFF}, status=403)
    company = provider()
    if not company:
        return JsonResponse({"type": "error", "message": NO_PROVIDER}, status=503)
    try:
        plan = Plan.objects.get(pk=int(json.loads(request.body or "{}").get("planId")), active=True)
    except (ValueError, TypeError, Plan.DoesNotExist):
        return JsonResponse({"type": "error", "message": "Choose a plan."}, status=400)
    ok, reference = company.charge(user, plan)
    invoice, subscription = record_payment(user, plan, ok, company.name, reference)
    if not ok:
        return JsonResponse({"type": "error", "message": "The payment did not go through. Nothing was charged; try again.",
                             "invoice": invoice_payload(invoice)}, status=402)
    return JsonResponse({"type": "success", "message": f"Paid. Your plan runs until {date_text(subscription.paid_until)}.",
                         "subscription": subscription_payload(subscription), "invoice": invoice_payload(invoice)})


@csrf_exempt
@require_http_methods(["POST"])
def cancel(request):
    from .models import Subscription
    user, failure = user_from(request)
    if failure:
        return failure
    subscription = Subscription.objects.filter(user=user).select_related("plan").first()
    if not subscription:
        return JsonResponse({"type": "error", "message": "You have no plan to cancel."}, status=404)
    subscription.auto_renew, subscription.status, subscription.cancelled_at = False, "cancelled", timezone.now()
    subscription.save(update_fields=["auto_renew", "status", "cancelled_at", "updated_at"])
    return JsonResponse({"type": "success", "subscription": subscription_payload(subscription),
                         "message": f"Cancelled. There will be no next payment; your access continues until {date_text(subscription.paid_until)}."})


@never_cache
@require_GET
def invoice(request, number):
    from .models import Invoice
    user, failure = user_from(request)
    if failure:
        return failure
    row = Invoice.objects.filter(user=user, number=number).first()
    if not row:
        return JsonResponse({"type": "error", "message": "Invoice not found."}, status=404)
    lines = [("Invoice", row.number), ("Date", date_text(row.issued_at.date())), ("Billed to", f"{row.billed_name} · {row.billed_email}"),
             ("Plan", row.plan_name), ("Period", f"{date_text(row.period_start)} to {date_text(row.period_end)}"),
             ("Amount (including GST)", f"₹{row.amount:,.2f}"), ("Status", row.get_status_display())]
    rows = "".join(f"<tr><th>{escape(name)}</th><td>{escape(value)}</td></tr>" for name, value in lines)
    html = (f"<!doctype html><html lang='en'><head><meta charset='utf-8'><title>{escape(row.number)}</title></head>"
            "<body style='font-family:sans-serif;max-width:640px;margin:32px auto'><h1>Samatryx Terminal</h1>"
            "<p><em>Seller name, address and GSTIN: to come from Kiran.</em></p>"
            f"<table cellpadding='6'>{rows}</table></body></html>")
    response = HttpResponse(html, content_type="text/html; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{row.number}.html"'
    return response


def plan_jobs(now=None, send=None, company=None):
    """Daily: renewal reminders before the paid date, renewal payments on it, and expiry after it."""
    from .models import Subscription
    from .price_alerts import send_email
    send = send or send_email
    company = company if company is not None else provider()
    day = (now or dt.datetime.now(MARKET_TZ)).date()
    done = {"reminded": 0, "renewed": 0, "failed": 0, "expired": 0}
    for subscription in Subscription.objects.select_related("user", "plan"):
        user, plan = subscription.user, subscription.plan
        address = user.email or user.alert_email
        days_left = (subscription.paid_until - day).days
        if 0 <= days_left <= REMINDER_DAYS and subscription.reminded_for != subscription.paid_until and address:
            text = (f"Your Samatryx Terminal plan ({plan.name}) renews on {date_text(subscription.paid_until + dt.timedelta(days=1))} "
                    f"for ₹{plan.price:,.2f}. You can cancel any time before then in Settings, Plans."
                    if subscription.auto_renew else
                    f"Your Samatryx Terminal plan ({plan.name}) ends on {date_text(subscription.paid_until)}.")
            if send(address, text):
                subscription.reminded_for = subscription.paid_until
                subscription.save(update_fields=["reminded_for", "updated_at"])
                done["reminded"] += 1
        if days_left < 0 and subscription.auto_renew and subscription.status != "payment_failed" and company and switches.is_on("payments"):
            ok, reference = company.charge(user, plan, renewal=True)
            record_payment(user, plan, ok, company.name, reference, day)
            done["renewed" if ok else "failed"] += 1
            subscription.refresh_from_db()
        if subscription.paid_until < day and subscription.status != "expired" and (not subscription.auto_renew or subscription.status == "payment_failed"):
            subscription.status = "expired"
            subscription.save(update_fields=["status", "updated_at"])
            done["expired"] += 1
    return done
