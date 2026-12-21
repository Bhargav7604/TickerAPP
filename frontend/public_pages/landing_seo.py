"""The landing page "/" is a static file on the live site (nginx serves index.html), so its search-engine block is
written into frontend/gui/public/index.html at build time from the same data the page shows: the visible FAQ
(frontend/gui/src/content/landingFaq.json), the tools and guides, and the launch prices. A test fails when the file
is out of date; fix it with:  .venv/bin/python manage.py write_landing_seo"""
import html
import json
import re
from pathlib import Path

from django.conf import settings

ROOT = Path(__file__).resolve().parents[2]
INDEX = ROOT / "frontend" / "gui" / "public" / "index.html"
FAQ_FILE = ROOT / "frontend" / "gui" / "src" / "content" / "landingFaq.json"
HEAD = ("<!-- seo:head:start (written by manage.py write_landing_seo) -->", "<!-- seo:head:end -->")
BODY = ("<!-- seo:body:start -->", "<!-- seo:body:end -->")

TITLE = "Samatryx Terminal: NIFTY option chain, OI and straddles"
DESCRIPTION = ("Live NIFTY, BANKNIFTY and SENSEX option chain, open interest, straddles, money flow and alerts in "
               "one terminal for Indian traders. From ₹1,500 a month + GST.")
PRICES = (("Monthly", 1999, 1), ("12 months", 1500, 12))   # per month, before GST; checked against the plans by a test
TOOLS = (
    ("/tools/dashboard/", "Market dashboard", "Index cards, the market mood score, sector and Nifty 50 heatmaps and global cues."),
    ("/tools/index-analysis/", "Index analysis", "One market light per index, spot against futures, expiry dates and daily levels."),
    ("/tools/option-chain/", "Option chain with open interest", "ATM ±15 strikes, OI and OI change recorded every 3 minutes, and three PCR figures."),
    ("/tools/straddle-chart/", "Straddle chart", "ATM straddle prices recorded every minute for six indices and three expiries."),
    ("/tools/stock-scanner/", "Stock scanner and money flow", "13 checks per stock on 1, 3 and 5-minute bars, sector money and index stocks."),
    ("/tools/live-charts/", "Live charts", "Candles from 1 minute to 1 day with indicators and drawing tools, full screen."),
    ("/tools/price-alerts/", "Price alerts and My Trading", "Plain-fact alerts in the app, on Telegram and by email, and your own limits."),
)
GUIDES = (
    ("/guides/open-interest-option-chain/", "Open interest and the option chain: the complete guide"),
    ("/guides/put-call-ratio/", "Put-call ratio (PCR) explained"),
    ("/guides/straddle-price-expected-move/", "Straddle price and the expected move"),
    ("/guides/pivot-levels/", "Pivot levels: P, R1–R3 and S1–S3"),
    ("/guides/vwap-market-breadth/", "VWAP and market breadth"),
    ("/guides/market-timings-expiry-days/", "Market timings and expiry days"),
)
RISK = ("Samatryx Terminal describes the market. It does not give buy or sell advice. F&amp;O trading is high risk, "
        "and most individual traders lose money.")


def faqs():
    return json.loads(FAQ_FILE.read_text(encoding="utf-8"))


def ld(base):
    org = {"@type": "Organization", "@id": f"{base}/#organization", "name": "Samatryx Terminal", "url": f"{base}/",
           "logo": f"{base}/android-chrome-512x512.png", "areaServed": "IN",
           "description": "Samatryx Terminal is an Indian market-data and analytics web app for index and F&O traders. "
                          "It describes the market in plain words and does not give buy or sell advice.",
           "contactPoint": {"@type": "ContactPoint", "telephone": "+91-96065-68676", "contactType": "customer support",
                            "areaServed": "IN", "availableLanguage": ["en"]}}
    app = {"@type": "SoftwareApplication", "@id": f"{base}/#app", "name": "Samatryx Terminal", "url": f"{base}/",
           "applicationCategory": "FinanceApplication", "operatingSystem": "Web browser on desktop and mobile",
           "publisher": {"@id": f"{base}/#organization"},
           "offers": [{"@type": "Offer", "name": name, "price": f"{price:.2f}", "priceCurrency": "INR", "url": f"{base}/pricing/",
                       "description": "Per month, plus 18% GST." + ("" if months == 1 else f" Billed for {months} months at once.")}
                      for name, price, months in PRICES]}
    site = {"@type": "WebSite", "@id": f"{base}/#website", "name": "Samatryx Terminal", "url": f"{base}/", "inLanguage": "en-IN",
            "publisher": {"@id": f"{base}/#organization"}}
    faq = {"@type": "FAQPage", "@id": f"{base}/#faq", "mainEntity": [
        {"@type": "Question", "name": item["q"], "acceptedAnswer": {"@type": "Answer", "text": item["a"]}} for item in faqs()]}
    data = {"@context": "https://schema.org", "@graph": [org, site, app, faq]}
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def head(base):
    e = html.escape
    return "\n".join([
        HEAD[0],
        f"    <title>{e(TITLE)}</title>",
        f'    <meta name="description" content="{e(DESCRIPTION)}" />',
        '    <meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large" />',
        f'    <link rel="canonical" href="{base}/" />',
        '    <meta property="og:type" content="website" />',
        '    <meta property="og:site_name" content="Samatryx Terminal" />',
        f'    <meta property="og:title" content="{e(TITLE)}" />',
        f'    <meta property="og:description" content="{e(DESCRIPTION)}" />',
        f'    <meta property="og:url" content="{base}/" />',
        f'    <meta property="og:image" content="{base}/samatryx-link-preview.png" />',
        '    <meta property="og:image:width" content="1200" />',
        '    <meta property="og:image:height" content="630" />',
        '    <meta property="og:locale" content="en_IN" />',
        '    <meta name="twitter:card" content="summary_large_image" />',
        f'    <script type="application/ld+json">{ld(base)}</script>',
        "    <style>.seo-prerender{max-width:980px;margin:0 auto;padding:32px 20px 64px;color:#F2F5FA;background:#0A1222;"
        "font:16px/1.6 system-ui,sans-serif}.seo-prerender a{color:#F2F5FA}.seo-prerender h1{font-size:34px;line-height:1.2}"
        "html,body{background:#0A1222}</style>",
        "    " + HEAD[1],
    ])


def body():
    e = html.escape
    parts = [BODY[0], '<div class="seo-prerender">',
             '<p><a href="/"><img src="/static/backend/brand/samatryx_horizontal_colour-on-dark.svg" alt="Samatryx Terminal" width="150" height="34" /></a></p>',
             "<h1>Samatryx Terminal: NIFTY, BANKNIFTY and SENSEX analytics, explained</h1>",
             "<p>Samatryx Terminal brings NIFTY, BANKNIFTY and SENSEX prices, open interest, straddles, money flow and live "
             "charts into one calm screen, and describes what the market is doing in plain words.</p>",
             "<p>Who it is for: index and F&amp;O traders in India. Where: in the browser on a laptop or phone. Price: ₹1,999 a "
             "month, or ₹1,500 a month on the 12-month plan, plus 18% GST.</p>",
             '<p><a href="/#signup">Create your account</a> · <a href="/pricing/">Pricing</a> · <a href="/faq/">FAQ</a> · <a href="/about/">About</a></p>',
             "<h2>Tools</h2><ul>"]
    parts += [f'<li><a href="{path}">{e(name)}</a>: {e(text)}</li>' for path, name, text in TOOLS]
    from .content import by_path   # only pages that are published, so the static copy never links to a missing page
    published = by_path()
    guides = [(path, name) for path, name in GUIDES if path in published]
    if guides:
        parts += ["</ul><h2>Guides</h2><ul>"] + [f'<li><a href="{path}">{e(name)}</a></li>' for path, name in guides]
    parts += ["</ul>"]
    if any(page["kind"] == "compare" for page in published.values()):
        parts += ['<p><a href="/compare/">Compare option analytics tools</a></p>']
    parts += ["<h2>Frequently asked questions</h2>",
              '<p>Answers by the <a href="/about/">Samatryx Terminal team</a> · Last updated <time datetime="2026-12-21">21 Dec 2026</time></p>']
    parts += [f"<h3>{e(item['q'])}</h3><p>{e(item['a'])}</p>" for item in faqs()]
    parts += ['<p>Phone and WhatsApp: <a href="tel:+919606568676">+91 96065 68676</a></p>', f"<p>{RISK}</p>", "</div>", BODY[1]]
    return "".join(parts)


def rendered(text=None):
    text = INDEX.read_text(encoding="utf-8") if text is None else text
    base = settings.SITE_URL
    text = re.sub(re.escape(HEAD[0]) + r".*?" + re.escape(HEAD[1]), lambda m: head(base).strip(), text, flags=re.S)
    text = re.sub(re.escape(BODY[0]) + r".*?" + re.escape(BODY[1]), lambda m: body(), text, flags=re.S)
    return text


def write():
    INDEX.write_text(rendered(), encoding="utf-8")
