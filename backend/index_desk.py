"""Index desk (developer package, 30 Dec 2026): the traders' page and the internal Research Analyst page.

Both pages are finished HTML files and are served unchanged, so a new version is a file swap. Their code sits inside the
page, which the site's own content security policy refuses, so each is sent with a policy that allows exactly that code.
"""
import base64
import hashlib
import hmac
import re
import struct
import time
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from django.http import Http404, HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import condition, require_http_methods, require_safe

from . import switches, throttle
from .accounts import client_ip
from .models import InternalAccess, InternalPageLog

PUBLIC_PAGE = settings.BASE_DIR / "templates" / "index_desk" / "Samatryx_Index_Desk.html"
# Never in the repository or the image: it holds the owner's private strategy. On the server /app/runtime is a volume.
PRIVATE_PAGE = settings.BASE_DIR / "runtime" / "private" / "Samatryx_Index_Desk_Admin.html"
SECOND_STEP_SECONDS = 12 * 3600
SESSION_KEY = "internal-second-step"
CODE_SECONDS = 30


# ---------------------------------------------------------------- the pages
@lru_cache(maxsize=4)
def _load(path, modified):
    """(page, its security policy, its etag). `modified` makes a swapped file load again."""
    body = Path(path).read_bytes()
    scripts = " ".join("'sha256-%s'" % base64.b64encode(hashlib.sha256(code).digest()).decode()
                       for code in re.findall(rb"<script>(.*?)</script>", body, re.S))
    policy = (f"default-src 'none'; script-src {scripts}; style-src 'unsafe-inline'; font-src data:; img-src 'self' data:; "
              "connect-src 'self'; worker-src blob:; base-uri 'none'; form-action 'none'; frame-ancestors 'self'")
    return body, policy, '"%s"' % hashlib.sha256(body).hexdigest()[:32]


def load(path):
    return _load(str(path), Path(path).stat().st_mtime_ns)


def page_response(path):
    body, policy, _ = load(path)
    response = HttpResponse(body, content_type="text/html; charset=utf-8")
    response["Content-Security-Policy"] = policy
    return response


def _public_etag(request):
    return load(PUBLIC_PAGE)[2] if switches.is_on("index_desk") else None


@require_safe
@condition(etag_func=_public_etag)
def public_page(request):
    if not switches.is_on("index_desk"):
        raise Http404
    response = page_response(PUBLIC_PAGE)
    response["Cache-Control"] = "no-cache"   # ask each time, so switching the page off works at once
    return response


# ---------------------------------------------------------------- the second login step (RFC 6238, any authenticator app)
def code_at(secret, step):
    digest = hmac.new(base64.b32decode(secret), struct.pack(">Q", step), hashlib.sha1).digest()
    offset = digest[-1] & 15
    return "%06d" % ((struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF) % 1_000_000)


def matching_step(access, code, now=None):
    """The 30-second step this code belongs to, one step early or late allowed. A used code never works again."""
    current = int((time.time() if now is None else now) // CODE_SECONDS)
    for step in (current - 1, current, current + 1):
        if step > access.last_step and hmac.compare_digest(code_at(access.secret, step), code):
            return step
    return None


def access_for(user):
    """The named, active staff account's row, or None. Read again on every request."""
    if not (user.is_authenticated and user.is_active and user.is_staff):
        return None
    return InternalAccess.objects.filter(user=user, active=True).first()


def _mark(access):
    return hashlib.sha256(access.secret.encode()).hexdigest()[:16]   # a new key ends every earlier second step


def _second_step_done(request, access):
    saved = request.session.get(SESSION_KEY) or {}
    return saved.get("mark") == _mark(access) and saved.get("until", 0) > time.time()


def _log(request, event):
    InternalPageLog.objects.create(username=request.user.get_username(), event=event, address=client_ip(request)[:45])


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
def research_page(request):
    access = access_for(request.user)
    if not access:
        raise Http404
    if _second_step_done(request, access):
        if not Path(PRIVATE_PAGE).is_file():
            return render(request, "index_desk/second_step.html", {"missing": True}, status=503)
        _log(request, InternalPageLog.OPENED)
        response = page_response(PRIVATE_PAGE)
        response["X-Robots-Tag"] = "noindex, nofollow"
        response["Referrer-Policy"] = "no-referrer"
        return response

    key, error = f"internal-code:{access.user_id}", ""
    if request.method == "POST":
        minutes = throttle.blocked_minutes(key)
        if minutes:
            error = f"Too many wrong codes. Try again in {minutes} minute{'s' if minutes != 1 else ''}."
        else:
            step = matching_step(access, re.sub(r"\D", "", request.POST.get("code", "")))
            # Only one request can use a code: the update finds no row when another one has just used it.
            if step and InternalAccess.objects.filter(pk=access.pk, last_step__lt=step).update(
                    last_step=step, confirmed_at=access.confirmed_at or timezone.now()):
                throttle.clear(key)
                request.session[SESSION_KEY] = {"mark": _mark(access), "until": time.time() + SECOND_STEP_SECONDS}
                _log(request, InternalPageLog.CODE_ACCEPTED)
                return HttpResponseRedirect(request.get_full_path())
            throttle.record_failure(key)
            _log(request, InternalPageLog.WRONG_CODE)
            error = "That code is not right, or it was used already. Wait for the next one and try again."
    # The setup key shows only until the first correct code.
    setup = "" if access.confirmed_at else " ".join(re.findall(".{1,4}", access.secret))
    return render(request, "index_desk/second_step.html", {"error": error, "setup": setup})


@never_cache
def admin_frame(request):
    """The page inside the admin site. Wrapped in admin_view, so signed-out visitors meet the usual admin sign-in."""
    if not access_for(request.user):
        raise Http404
    from django.contrib import admin
    return render(request, "admin/research_analyst.html", {**admin.site.each_context(request), "title": "Research Analyst, internal"})
