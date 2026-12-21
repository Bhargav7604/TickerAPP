"""Instructions v1.0, C10: send server errors to the developer (email and Telegram from admin, Developer error alerts).

The same error is sent at most once every 5 minutes, so a failing page or job cannot flood the developer.
"""
import hashlib
import traceback

from .logger import log


def notify(where, exc):
    """Alert the developer about `exc` raised in `where` (a page path or a job name). Never raises."""
    try:
        from .models import DeveloperAlertSettings
        from .price_alerts import send_email, send_telegram
        from .throttle import allow_once
        row = DeveloperAlertSettings.objects.order_by("id").first()
        if not row or not (row.email or row.telegram_chat_id):
            return False
        signature = hashlib.sha1(f"{where}:{type(exc).__name__}:{exc}".encode()).hexdigest()[:16]
        if not allow_once(f"dev-alert:{signature}"):
            return False
        last = traceback.format_exception(type(exc), exc, exc.__traceback__)[-3:]
        text = f"Samatryx Terminal server error in {where}: {type(exc).__name__}: {str(exc)[:300]}\n" + "".join(last)[-1500:]
        sent = False
        if row.email:
            sent = send_email(row.email, text) or sent
        if row.telegram_chat_id:
            sent = send_telegram(row.telegram_chat_id, text[:3500]) or sent
        return sent
    except Exception as failure:   # the alert itself must never break a page or a job
        log(f"Developer alert not sent ({type(failure).__name__}).", "ERROR")
        return False


class ErrorAlertMiddleware:
    """Unhandled page errors reach the developer; the visitor still gets the normal error reply."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_exception(self, request, exception):
        notify(request.path, exception)
        return None
