"""Checks every public page against the content rules (run: .venv/bin/python manage.py test frontend)."""
import re

from .content import all_pages

KINDS = {"tool", "pillar", "guide", "compare", "page", "landing"}
INTENTS = {"informational", "commercial", "transactional", "navigational"}
BANNED = re.compile(r"\b(sure[- ]?shot|guaranteed (?:profit|returns?|income)|jackpot|multi-?baggers?|buy (?:call|signal)s?|"
                    r"sell (?:call|signal)s?|stock tips?|trading tips?|accurate calls?|100% accura\w+|risk[- ]free|"
                    r"zerodha|kite connect|get rich|double your)\b", re.IGNORECASE)
REQUIRED = ("path", "kind", "nav", "title", "description", "intent", "h1", "lead", "proof", "cta", "summary", "sections",
            "faqs", "related", "sources", "updated", "author")


def words(text):
    return len(re.findall(r"[\w₹%.,'’-]+", text or ""))


def texts(page):
    """Every piece of visible text on a page."""
    out = [page.get(key, "") for key in ("title", "description", "h1", "lead", "summary")] + list(page.get("proof", []))
    def blocks(items):
        for block in items or []:
            out.append(block.get("text", ""))
            for item in block.get("items", []) + block.get("head", []):
                out.extend(item if isinstance(item, list) else [item])
            for row in block.get("rows", []):
                out.extend(row)
    for section in page.get("sections", []):
        out += [section.get("h2", ""), section.get("answer", "")]
        blocks(section.get("blocks"))
        for sub in section.get("h3", []):
            out += [sub.get("h3", ""), sub.get("answer", "")]
            blocks(sub.get("blocks"))
    for faq in page.get("faqs", []):
        out += [faq.get("q", ""), faq.get("a", "")]
    return [str(text) for text in out if text]


def questions(page):
    """(heading, answer) for every question heading on the page (h2 and h3)."""
    found = []
    for section in page.get("sections", []):
        if section.get("h2", "").endswith("?"):
            found.append((section["h2"], section.get("answer", "")))
        for sub in section.get("h3", []):
            if sub.get("h3", "").endswith("?"):
                found.append((sub["h3"], sub.get("answer", "")))
    return found


def problems(page, paths):
    name = page.get("path", "?")
    out = [f"{name}: missing {key}" for key in REQUIRED if key not in page]
    if out:
        return out
    say = lambda message: out.append(f"{name}: {message}")
    if not (page["path"].startswith("/") and page["path"].endswith("/")):
        say("path must start and end with /")
    if page["kind"] not in KINDS:
        say(f"unknown kind {page['kind']}")
    if page["intent"] not in INTENTS:
        say(f"unknown intent {page['intent']}")
    if not 20 <= len(page["title"]) <= 42:
        say(f"title is {len(page['title'])} chars (20-42)")
    if not 120 <= len(page["description"]) <= 160:
        say(f"description is {len(page['description'])} chars (120-160)")
    if len(page["h1"]) > 70 or len(page["nav"]) > 24:
        say("h1 over 70 chars or nav over 24")
    if words(page["lead"]) > 45:
        say(f"lead is {words(page['lead'])} words (max 45)")
    if len(page["proof"]) != 3 or any(words(point) > 12 for point in page["proof"]):
        say("proof needs 3 points of 12 words or fewer")
    if not 40 <= words(page["summary"]) <= 60:
        say(f"summary is {words(page['summary'])} words (40-60)")
    for heading, answer in questions(page) + [(faq["q"], faq["a"]) for faq in page["faqs"]]:
        if not 40 <= words(answer) <= 60:
            say(f"answer to '{heading}' is {words(answer)} words (40-60)")
    count = len(questions(page))
    if page["kind"] == "tool" and (count != 10 or len(page["faqs"]) < 5):
        say(f"tool pages need exactly 10 question headings ({count}) and 5+ FAQs ({len(page['faqs'])})")
    if page["kind"] in ("pillar", "guide", "compare") and (count < 6 or len(page["faqs"]) < 4):
        say(f"guides need 6+ question headings ({count}) and 4+ FAQs ({len(page['faqs'])})")
    published = {"/" + path.strip("/").split("/")[0] + "/" for path in paths if path.strip("/").count("/") >= 1}
    for link in page["related"]:
        section = "/" + link.strip("/").split("/")[0] + "/"
        # A link into a section with no pages yet (e.g. /guides/ before its pages go live) is hidden on the page;
        # a link to a missing page inside a published section is a mistake.
        if link not in paths and section in published:
            say(f"related link {link} is not a page")
    for source in page["sources"]:
        if not source.get("url", "").startswith("https://"):
            say(f"source {source} needs an https URL")
    for text in texts(page):
        hit = BANNED.search(text)
        if hit:
            say(f"banned wording '{hit.group(0)}' in: {text[:80]}")
    return out


def all_problems():
    pages = all_pages()
    paths = {page["path"] for page in pages} | {"/", "/pricing/", "/faq/", "/about/", "/tools/", "/guides/", "/compare/"}
    seen, out = set(), []
    for page in pages:
        if page.get("path") in seen:
            out.append(f"{page.get('path')}: duplicate path")
        seen.add(page.get("path"))
        out += problems(page, paths)
    return out
