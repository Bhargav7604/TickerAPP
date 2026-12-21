"""Server-rendered public pages: readable by search engines and AI answer engines without JavaScript."""
import datetime as dt
import json

from django.conf import settings
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.cache import cache_control
from django.views.decorators.http import require_GET

from .content import all_pages, by_path
from .validate import questions

BRAND = "Samatryx Terminal"
COMMUNITY = "https://chat.whatsapp.com/Bwmyk1jddPi7ol6tDvRueY"
UPDATED = "2026-12-21"
HUBS = {
    "/tools/": {"kind": "tool", "nav": "Tools", "title": "Tools for Indian index traders",
                "h1": "Samatryx Terminal tools",
                "description": "Seven tools in one terminal: market dashboard, index analysis, option chain with OI, straddle chart, "
                               "stock scanner, live charts and price alerts.",
                "lead": "Each tool describes what the market is doing in plain words. Pick one to see what it shows and how to use it.",
                "facts": [("Tools in one terminal", "7, on the web and on your phone"),
                          ("Indices", "NIFTY, BANKNIFTY and SENSEX, plus FINNIFTY, MIDCPNIFTY and BANKEX straddles"),
                          ("Open interest", "Recorded every 3 minutes during market hours"),
                          ("Option chain", "Opens at the ATM strike with 15 strikes on each side"),
                          ("Straddles", "Recorded every minute for 6 indices × 3 expiries"),
                          ("Scanner", "13 checks per stock on 1, 3 and 5-minute bars"),
                          ("Charts", "8 candle sizes, from 1 minute to 1 day"),
                          ("Data badge", "Live, Late, Stopped or Closed, with the time of the last update in IST"),
                          ("Price", "₹1,999 a month, or ₹1,500 a month on the 12-month plan, plus 18% GST")]},
    "/guides/": {"kind": ("pillar", "guide"), "nav": "Guides", "title": "Guides to the Indian options market",
                 "h1": "Guides: open interest, PCR, straddles and levels",
                 "description": "Plain-English guides for NIFTY, BANKNIFTY and SENSEX traders: open interest, the option chain, "
                                "put-call ratio, straddles, pivot levels and timings.",
                 "lead": "Start with the complete guide to open interest and the option chain, then read the short guides it links to.",
                 "facts": [("Market hours (NSE and BSE)", "Shares 09:15–15:30 IST; F&O 09:15–15:45 from 7 Dec 2026, with contracts expiring that day stopping at 15:30"),
                           ("Weekly expiries", "NIFTY on Tuesday; SENSEX on Thursday"),
                           ("Monthly-only indices", "BANKNIFTY, FINNIFTY and MIDCPNIFTY: last Tuesday of the month"),
                           ("Open interest", "Recorded every 3 minutes in Samatryx Terminal"),
                           ("PCR figures", "3: all strikes, ATM ±2 strikes, and change in OI"),
                           ("Daily levels", "P = (H + L + C) ÷ 3 from the previous session, then R1–R3 and S1–S3"),
                           ("Written by", "Samatryx Terminal team, checked against NSE, BSE and SEBI pages")]},
    "/compare/": {"kind": "compare", "nav": "Compare", "title": "Compare option analytics tools",
                  "h1": "Compare: is Samatryx Terminal right for you?",
                  "description": "Honest comparisons: a broker's free option chain against Samatryx Terminal, and what to look "
                                 "for in an option analytics tool for weekly expiries.",
                  "lead": "What each kind of tool does well, where Samatryx Terminal fits, and when you need something else.",
                  "facts": [("What Samatryx Terminal is", "A market-data and analytics web app for Indian index and F&O traders"),
                            ("What it does not do", "Place orders, hold money, or give buy or sell advice"),
                            ("Open interest", "Recorded every 3 minutes; option chain at ATM ±15 strikes"),
                            ("Straddles", "Every minute for 6 indices × 3 expiries"),
                            ("Scanner", "13 checks per stock on 1, 3 and 5-minute bars"),
                            ("Put-call ratio", "3 figures: all strikes, ATM ±2 strikes and change in OI, each with its time"),
                            ("Charts", "8 candle sizes, from 1 minute to 1 day, with drawing tools"),
                            ("Session times", "Shares 09:15–15:30 IST; F&O to 15:45 from 7 Dec 2026"),
                            ("Alerts", "In the app, on Telegram and by email, once per level per day"),
                            ("Price", "₹1,999 a month, or ₹1,500 a month for 12 months (₹21,240 with GST)")]},
}
CRUMB_PARENTS = {"tool": "/tools/", "pillar": "/guides/", "guide": "/guides/", "compare": "/compare/"}


def hub_pages(path):
    """The indexable pages a hub lists; a hub with none is not served or linked."""
    kinds = HUBS[path]["kind"] if isinstance(HUBS[path]["kind"], tuple) else (HUBS[path]["kind"],)
    return sorted((p for p in all_pages() if p["kind"] in kinds and not p.get("noindex")), key=lambda p: p["kind"] != "pillar")


def site_context():
    from backend.marketing import marketing_settings
    values = marketing_settings()
    guides = hub_pages("/guides/")
    return {"name": BRAND, "url": settings.SITE_URL, "community": COMMUNITY, "settings": values,
            "guides": [(p["path"], p["nav"]) for p in guides[:6]], "compare": bool(hub_pages("/compare/")),
            "whatsapp": f"https://wa.me/{values['whatsapp']}?text=" + "Hi%20Samatryx%2C%20I%20have%20a%20question%20about%20the%20terminal.",
            "tel": "tel:+" + values["whatsapp"] if values["whatsapp"] else "", "phone": values["phone"]}


def ld_json(data):
    """JSON-LD that cannot close its own script tag."""
    return json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")


def organization(site):
    org = {"@type": "Organization", "@id": f"{site['url']}/#organization", "name": BRAND, "url": f"{site['url']}/",
           "logo": f"{site['url']}/android-chrome-512x512.png", "areaServed": "IN",
           "description": "Samatryx Terminal is an Indian market-data and analytics web app for index and F&O traders. "
                          "It describes the market in plain words and does not give buy or sell advice.",
           "contactPoint": {"@type": "ContactPoint", "telephone": site["phone"].replace(" ", "-"), "contactType": "customer support",
                            "areaServed": "IN", "availableLanguage": ["en"]}}
    if site["settings"]["email"]:
        org["email"] = site["settings"]["email"]
    if site["settings"]["sameAs"]:
        org["sameAs"] = site["settings"]["sameAs"]
    return org


def software(site, plans):
    app = {"@type": "SoftwareApplication", "@id": f"{site['url']}/#app", "name": BRAND, "applicationCategory": "FinanceApplication",
           "operatingSystem": "Web browser on desktop and mobile", "url": f"{site['url']}/",
           "publisher": {"@id": f"{site['url']}/#organization"}}
    if plans:
        app["offers"] = [{"@type": "Offer", "name": plan["name"], "price": f"{plan['monthlyPrice'] or plan['price']:.2f}",
                          "priceCurrency": "INR", "url": f"{site['url']}/pricing/",
                          "description": f"Per month, plus 18% GST. {plan['priceText']}"} for plan in plans]
    return app


def plan_cards():
    from backend.models import Plan
    from backend.plans import plan_payload
    cards = []
    plans = [plan_payload(plan) for plan in Plan.objects.filter(active=True)]
    base = max((plan["monthlyPrice"] or 0 for plan in plans if plan["months"] == 1), default=0)
    for plan in plans:
        months = plan["months"] or 1
        saving = round((base - (plan["monthlyPrice"] or base)) * months) if months > 1 and base else 0
        plan["priceText"] = (f"₹{plan['price']:,.2f} charged every month, including GST." if months == 1
                             else f"₹{plan['price']:,.2f} charged every {months} months, including GST.")
        plan["saving"] = f"Save ₹{saving:,} a year" if saving > 0 and months == 12 else (f"Save ₹{saving:,}" if saving > 0 else "")
        plan["monthlyText"] = f"₹{plan['monthlyPrice']:,.0f}" if plan["monthlyPrice"] else f"₹{plan['price']:,.0f}"
        cards.append(plan)
    return cards


def crumbs(page):
    items = [("Home", "/")]
    parent = CRUMB_PARENTS.get(page.get("kind"))
    if parent:
        items.append((HUBS[parent]["nav"], parent))
    if page["path"] != parent:
        items.append((page["nav"], page["path"]))
    return items


def breadcrumb_ld(site, items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": index, "name": name, "item": f"{site['url']}{path}"} for index, (name, path) in enumerate(items, 1)]}


def faq_ld(page):
    pairs = questions(page) + [(faq["q"], faq["a"]) for faq in page.get("faqs", [])]
    return {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                                               for q, a in pairs]} if pairs else None


def date_text(value):
    return dt.date.fromisoformat(value).strftime("%-d %b %Y")


def testimonials():
    from backend.models import Testimonial
    return list(Testimonial.objects.filter(approved=True)[:6])


@require_GET
@cache_control(public=True, max_age=300)
def page(request, path):
    page = by_path().get(path)
    if page is None:
        raise Http404()
    site = site_context()
    plans = plan_cards() if page["kind"] in ("tool", "page", "compare", "landing") else []
    items = crumbs(page)
    url = f"{site['url']}{page['path']}"
    graph = [organization(site), breadcrumb_ld(site, items)]
    if page["kind"] in ("tool", "compare") or page["path"] == "/pricing/":
        graph.append(software(site, plans))
    if page["kind"] in ("pillar", "guide", "compare"):
        graph.append({"@type": "Article", "headline": page["h1"], "description": page["description"], "mainEntityOfPage": url,
                      "datePublished": page["updated"], "dateModified": page["updated"], "inLanguage": "en-IN",
                      "author": {"@type": "Organization", "name": page["author"], "url": f"{site['url']}/about/"},
                      "publisher": {"@id": f"{site['url']}/#organization"},
                      "citation": [source["url"] for source in page.get("sources", [])]})
    if page["path"] == "/about/":
        graph.append({"@type": "AboutPage", "url": url, "name": page["h1"], "about": {"@id": f"{site['url']}/#organization"}})
    faq = faq_ld(page)
    if faq and not page.get("noindex"):
        graph.append(faq)
    related = [by_path()[link] for link in page.get("related", []) if link in by_path()]
    return render(request, "public/page.html", {
        "page": page, "site": site, "plans": plans, "crumbs": items, "canonical": url, "updated_text": date_text(page["updated"]),
        "ld": ld_json({"@context": "https://schema.org", "@graph": graph}), "related": related, "reviews": testimonials(),
        "lead_form": page["path"] in ("/start/", "/pricing/", "/about/"), "kinds": request.GET.get("type", ""),
        "toc": page["kind"] in ("pillar", "guide", "compare") and len(page.get("sections", [])) > 3,
    })


@require_GET
@cache_control(public=True, max_age=300)
def hub(request, path):
    info = HUBS[path]
    pages = hub_pages(path)
    site = site_context()
    hub_page = {**info, "path": path, "kind": "hub", "updated": UPDATED}
    items = [("Home", "/"), (info["nav"], path)]
    graph = [organization(site), breadcrumb_ld(site, items),
             {"@type": "CollectionPage", "name": info["h1"], "url": f"{site['url']}{path}",
              "hasPart": [{"@type": "WebPage", "name": p["h1"], "url": f"{site['url']}{p['path']}"} for p in pages]}]
    return render(request, "public/hub.html", {"page": hub_page, "pages": pages, "site": site, "crumbs": items,
                                               "canonical": f"{site['url']}{path}", "updated_text": date_text(UPDATED),
                                               "ld": ld_json({"@context": "https://schema.org", "@graph": graph})})


@require_GET
@cache_control(public=True, max_age=3600)
def sitemap(request):
    base = settings.SITE_URL
    entries = [("/", UPDATED, "1.0")] + [(path, UPDATED, "0.8") for path in HUBS if hub_pages(path)]
    entries += [(p["path"], p["updated"], "0.9" if p["kind"] in ("tool", "pillar") or p["path"] == "/pricing/" else "0.7")
                for p in all_pages() if not p.get("noindex")]
    body = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    body += [f"  <url><loc>{base}{path}</loc><lastmod>{updated}</lastmod><priority>{priority}</priority></url>"
             for path, updated, priority in entries]
    body.append("</urlset>")
    return HttpResponse("\n".join(body), content_type="application/xml")


@require_GET
@cache_control(public=True, max_age=3600)
def robots(request):
    lines = ["User-agent: *", "Allow: /", "Disallow: /api/", "Disallow: /admin/", "Disallow: /thank-you/", "Disallow: /unsubscribe/",
             "", f"Sitemap: {settings.SITE_URL}/sitemap.xml"]
    return HttpResponse("\n".join(lines) + "\n", content_type="text/plain")


@require_GET
def site_config(request):
    """What the landing page's script needs (it is a static file on the live site): tracking IDs and contact details."""
    site = site_context()
    values = site["settings"]
    learn = [[path, name] for path, name in site["guides"][:3]] + ([["/compare/", "Compare tools"]] if site["compare"] else [])
    return JsonResponse({"ga4": values["ga4"], "gtm": values["gtm"], "pixel": values["pixel"], "whatsapp": site["whatsapp"],
                         "tel": site["tel"], "phone": site["phone"], "guides": bool(site["guides"]), "learn": learn})


def unsubscribe(request, token):
    from django.utils import timezone
    from backend.models import Subscriber
    row = Subscriber.objects.filter(token=token).first()
    if row and not row.unsubscribed_at:
        row.unsubscribed_at = timezone.now()
        row.save(update_fields=["unsubscribed_at"])
    site = site_context()
    return render(request, "public/simple.html", {"site": site, "page": {"title": "Unsubscribed", "noindex": True, "path": "/unsubscribe/"},
                                                  "heading": "You are unsubscribed" if row else "This link has expired",
                                                  "text": "You will get no more newsletter emails from Samatryx Terminal." if row
                                                  else "If you still get emails, reply to one of them and we will remove you."})
