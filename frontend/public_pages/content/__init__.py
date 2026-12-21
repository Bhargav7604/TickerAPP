"""Page content as plain data. Every module in this package defines PAGES, a list of page dicts:

{
    "path": "/tools/option-chain/",      # always starts and ends with "/"
    "kind": "tool",                      # tool | pillar | guide | compare | page | landing (marketing, noindex)
    "nav": "Option chain",               # short label for hubs, menus and breadcrumbs (<= 24 chars)
    "title": "NIFTY option chain with OI build-up",   # 20-42 chars; " | Samatryx Terminal" is added
    "description": "...",                # meta description, 120-160 chars
    "intent": "commercial",              # informational | commercial | transactional | navigational
    "h1": "...",                         # one per page, <= 70 chars
    "lead": "...",                       # first screen: the benefit, <= 45 words
    "proof": ["...", "...", "..."],      # 3 short facts from the product (<= 12 words each), no invented numbers
    "cta": {"label": "Create your account", "href": "/#signup"},   # the one main call to action
    "summary": "...",                    # "In short": who, what, for whom (and price where it fits), 40-60 words
    "sections": [                        # tools: exactly 10 question headings across h2 + h3; guides: 6-12
        {"h2": "What does the option chain show?", "answer": "40-60 words", "blocks": [...],
         "h3": [{"h3": "...?", "answer": "40-60 words", "blocks": [...]}]},
    ],
    "faqs": [{"q": "...?", "a": "40-60 words"}],   # visible FAQ at the end: tools 5+, guides 4+, pages as needed
    "related": ["/guides/open-interest/"],          # internal links (must exist)
    "sources": [{"label": "NSE: Market timings", "url": "https://..."}],   # only URLs checked to exist
    "updated": "2026-12-21", "author": "Samatryx Terminal team",
    "noindex": False,                    # True for ad landing, thank-you and lead-magnet pages
}

Blocks: {"type": "p", "text": "..."} · {"type": "list", "items": [...]} · {"type": "steps", "items": [...]} ·
{"type": "table", "head": [...], "rows": [[...], ...]} · {"type": "dl", "items": [["term", "definition"], ...]} ·
{"type": "note", "text": "..."}. Text is plain (no HTML); write ₹ amounts and dates like "21 Dec 2026".

Rules (checked by validate.py): describe the market, never buy or sell advice (instructions v1.0, A5); no invented
reviews, user counts, results, people or awards; every fact must be true of the product today.
"""
import importlib
import pkgutil

MODULES = ["landing", "tools", "guides", "compare", "pages", "marketing"]


def all_pages():
    pages = []
    for name in MODULES:
        try:
            module = importlib.import_module(f"{__name__}.{name}")
        except ModuleNotFoundError as exc:
            if exc.name == f"{__name__}.{name}":
                continue
            raise
        pages.extend(getattr(module, "PAGES", []))
    return pages


def by_path():
    return {page["path"]: page for page in all_pages()}
