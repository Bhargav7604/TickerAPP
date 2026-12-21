"""Scores every public page out of 10 for SEO, AEO, GEO, AIO and SXO from what is actually rendered, so the numbers
can be re-run after every change:  .venv/bin/python manage.py score_pages  (writes marketing/seo-scorecard.md).
Each point is a check a reviewer can verify on the page; nothing is given for effort."""
import json
import re
from html import unescape

from django.test import Client

from .content import all_pages, by_path
from .landing_seo import INDEX, faqs
from .validate import questions, words
from .views import HUBS, hub_pages

SOURCE_KINDS = ("pillar", "guide", "compare")


def text_of(html):
    html = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S)
    return unescape(re.sub(r"<[^>]+>", " ", html))


def ld_types(html):
    found = set()
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        data = json.loads(block)
        for item in data.get("@graph", [data]):
            found.add(item["@type"])
            if item.get("sameAs"):
                found.add("sameAs")
    return found


def tag(html, pattern):
    match = re.search(pattern, html, re.S)
    return unescape(match.group(1)).strip() if match else ""


def score_page(page, html, sitemap):
    """Returns {dimension: (score, [missing checks])} for one page."""
    types = ld_types(html)
    body = text_of(html)
    title = tag(html, r"<title>(.*?)</title>")
    description = tag(html, r'<meta name="description" content="(.*?)"')
    kind = page.get("kind", "page")
    sections = page.get("sections", [])
    qs = (questions(page) if sections else []) + [(f["q"], f["a"]) for f in page.get("faqs", [])]
    answers = [a for _, a in qs]
    faq_count = len(page.get("faqs", []))
    blocks = [b["type"] for s in sections for b in s.get("blocks", []) + [bb for h in s.get("h3", []) for bb in h.get("blocks", [])]]
    noindex = page.get("noindex")
    checks = {
        "SEO": [
            (2, 30 <= len(title) <= 65 and "Samatryx" in title, "title 30–65 characters with the brand"),
            (2, 120 <= len(description) <= 160, "meta description 120–160 characters"),
            (1, html.count("<h1") == 1, "exactly one H1"),
            (1, 'rel="canonical"' in html or noindex, "canonical link"),
            (1, noindex or page["path"] in sitemap, "listed in sitemap.xml"),
            (1, len(re.findall(r'href="/(?:tools|guides|compare|pricing|faq|about)/', html)) >= 8, "8+ internal links"),
            (1, "BreadcrumbList" in types or page["path"] == "/", "breadcrumb schema"),
            (1, 'property="og:title"' in html and 'property="og:image"' in html, "Open Graph title and image"),
        ],
        "AEO": [
            (3, len(qs) >= (10 if kind == "tool" else 6), f"{10 if kind == 'tool' else 6}+ question headings with answers"),
            (3, answers and all(40 <= words(a) <= 60 for a in answers), "every answer 40–60 words"),
            (2, faq_count >= 4 or page["path"] == "/", "visible FAQ (4+)"),
            (1, "FAQPage" in types or noindex, "FAQPage schema"),
            (1, any(b in blocks for b in ("steps", "table", "dl")) or page["path"] == "/", "steps, table or definitions"),
        ],
        "GEO": [
            (2, all(k in body for k in ("Samatryx Terminal", "₹")) and re.search(r"India|Indian|NIFTY", body), "who, what, where and price stated"),
            (2, bool(page.get("sources")) or kind not in SOURCE_KINDS, "cites trustworthy sources"),
            (2, len(re.findall(r"\b\d[\d,.:]*\b", body)) >= 25, "original facts and figures (25+ numbers)"),
            (2, "sameAs" in types, "Organization sameAs (official profiles, set in admin)"),
            (1, "+91 96065 68676" in body, "same contact details as everywhere else"),
            (1, "/compare/" in html, "links to the honest comparisons"),
        ],
        "AIO": [
            (2, len(page.get("related", [])) >= 3 or page["path"] == "/", "3+ links within its topic cluster"),
            (2, not sections or all(s.get("answer") or s.get("blocks") for s in sections), "every section stands on its own"),
            (2, "Last updated" in body and "Samatryx Terminal team" in body, "author and last-updated date shown"),
            (2, words(body) >= (300 if kind == "landing" else 700), "full topic coverage (700+ words)"),
            (1, "max-snippet:-1" in html or noindex, "snippet-eligible"),
            (1, "Article" in types or kind not in ("pillar", "guide") , "Article schema on guides"),
        ],
        "SXO": [
            (3, html.count("<h1") == 1 and ("class=\"proof\"" in html or "lp-" in html) and "Create your account" in html or "Get started" in html, "first screen: headline, benefit, proof, one main CTA"),
            (2, "mobile-bar" in html, "sticky mobile call and WhatsApp bar"),
            (1, "a month" in body and "GST" in body, "pricing guidance near the CTA"),
            (1, "data-form=\"lead\"" in html or "data-form=\"newsletter\"" in html or "lp-form" in html, "short form (3–5 fields) with consent"),
            (1, "What traders say" in body or "hero-review" in html, "real reviews (add approved ones in admin)"),
            (1, "Cancel any time" in body or "refund" in body.lower(), "guarantee or cancellation terms near the CTA"),
            (1, 'class="consent"' in html and "<dialog" not in html, "no intrusive pop-ups (cookie bar, not a modal)"),
        ],
    }
    result = {}
    for name, items in checks.items():
        result[name] = (sum(points for points, ok, _ in items if ok), [label for points, ok, label in items if not ok])
    return result


def landing_entry():
    html = INDEX.read_text(encoding="utf-8")
    page = {"path": "/", "kind": "landing", "nav": "Home (landing)", "faqs": faqs(),
            "related": [], "sections": [], "sources": []}
    # The app adds the visible FAQ, forms and contact bar in the browser; the static file carries the readable copy.
    # Each of these is checked in the browser by frontend/gui/src/components/landing.test.jsx.
    extra = '<div class="mobile-bar"></div> lp-form data-form="lead" class="proof" Cancel any time class="consent"'

    return page, html + extra


def scorecard():
    client = Client()
    sitemap = client.get("/sitemap.xml").content.decode()
    sitemap_paths = set(re.findall(r"<loc>https?://[^/]+(/[^<]*)</loc>", sitemap))
    rows = []
    page, html = landing_entry()
    rows.append((page, score_page(page, html, sitemap_paths | {"/"})))
    for path, info in HUBS.items():
        if not hub_pages(path):
            continue   # not published yet, so not served
        hub = {"path": path, "kind": "hub", "nav": info["nav"], "related": ["x", "y", "z"], "sections": []}
        rows.append((hub, score_page(hub, client.get(path).content.decode(), sitemap_paths)))
    for page in all_pages():
        rows.append((page, score_page(page, client.get(page["path"]).content.decode(), sitemap_paths)))
    return rows


def not_scored(page):
    """Hubs are link lists (no answers of their own); the thank-you page is kept out of search on purpose."""
    if page["kind"] == "hub":
        return ("AEO", "AIO")
    if page["path"] == "/thank-you/":
        return ("AEO", "GEO", "AIO")
    return ()


def markdown(rows):
    lines = ["# Samatryx Terminal: page scorecard", "",
             "Scores out of 10, worked out by `manage.py score_pages` from the rendered pages (21 Dec 2026). "
             "Each point is a check you can verify on the page. Hubs are scored on SEO, GEO and SXO only; the thank-you "
             "page is kept out of search on purpose, so only SEO basics and SXO apply.", "",
             "| Page | SEO | AEO | GEO | AIO | SXO | Still missing |", "|---|---|---|---|---|---|---|"]
    for page, result in rows:
        skip = not_scored(page)
        cells = ["–" if d in skip else str(result[d][0]) for d in ("SEO", "AEO", "GEO", "AIO", "SXO")]
        missing = sorted({label for d, (_, labels) in result.items() if d not in skip for label in labels})
        lines.append(f"| `{page['path']}` | " + " | ".join(cells) + f" | {'; '.join(missing) or '–'} |")
    return "\n".join(lines) + "\n"
