"""The public website (21 Dec 2026): content rules, every page rendering with its structured data, the sitemap and
robots.txt, the landing page's static search block, the lead and newsletter forms and the welcome emails."""
import datetime as dt
import json
import re
from unittest import mock

from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone

from backend.models import Lead, Plan, Subscriber, Testimonial
from frontend.public_pages import landing_seo
from frontend.public_pages.content import all_pages
from frontend.public_pages.validate import BANNED, all_problems, words
from frontend.public_pages.views import HUBS


def ld_blocks(html):
    return [json.loads(block) for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)]


def ld_types(html):
    return {item["@type"] for block in ld_blocks(html) for item in block.get("@graph", [block])}


class ContentTests(TestCase):
    def test_every_page_follows_the_content_rules(self):
        self.assertEqual(all_problems(), [])

    def test_the_landing_faq_gives_direct_answers(self):
        faq = landing_seo.faqs()
        self.assertEqual(len(faq), 10)
        for item in faq:
            self.assertTrue(item["q"].endswith("?"), item["q"])
            self.assertTrue(40 <= words(item["a"]) <= 60, item["q"])
            self.assertIsNone(BANNED.search(item["q"] + " " + item["a"]), item["q"])

    def test_the_landing_page_search_block_is_up_to_date(self):
        # Fix with: .venv/bin/python manage.py write_landing_seo
        self.assertEqual(landing_seo.INDEX.read_text(encoding="utf-8"), landing_seo.rendered())

    def test_the_landing_prices_match_the_plans(self):
        plans = {(plan.months, float(plan.monthly_price)) for plan in Plan.objects.filter(active=True)}
        self.assertEqual({(months, float(price)) for _, price, months in landing_seo.PRICES}, plans)

    def test_the_landing_search_block_carries_the_faq(self):
        text = landing_seo.INDEX.read_text(encoding="utf-8")
        data = ld_blocks(text)[0]["@graph"]
        faq = next(item for item in data if item["@type"] == "FAQPage")
        self.assertEqual([q["name"] for q in faq["mainEntity"]], [item["q"] for item in landing_seo.faqs()])
        self.assertIn("<h1>", text)
        self.assertNotIn("Zerodha", text)


class PageTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_every_page_renders_with_its_title_answers_and_structured_data(self):
        for page in all_pages():
            with self.subTest(page=page["path"]):
                response = self.client.get(page["path"])
                self.assertEqual(response.status_code, 200)
                html = response.content.decode()
                self.assertIn(f"<title>{page['title']} | Samatryx Terminal</title>", html.replace("&amp;", "&").replace("&#x27;", "'"))
                self.assertEqual(html.count("<h1>"), 1)
                self.assertIn("Organization", ld_types(html))
                self.assertIn("BreadcrumbList", ld_types(html))
                self.assertIn("Last updated", html)
                self.assertIn("does not give investment advice or buy or sell recommendations", html)
                self.assertIn("mobile-bar", html)
                if page.get("noindex"):
                    self.assertIn('content="noindex, follow"', html)
                else:
                    self.assertIn(f'<link rel="canonical" href="https://samatryx.trade{page["path"]}">', html)
                if page.get("faqs") and not page.get("noindex"):
                    self.assertIn("FAQPage", ld_types(html))
                self.assertNotIn("Zerodha", html)

    def test_the_last_line_of_the_footer_is_the_powered_by_line(self):
        for path in ("/pricing/", "/tools/option-chain/", "/faq/"):
            footer = self.client.get(path).content.decode().split('<footer class="foot">')[1].split("</footer>")[0]
            self.assertTrue(footer.rstrip().endswith("Powered by Kirtan Advisory Pvt Ltd.</p>"), path)

    def test_hubs_list_their_pages_and_empty_hubs_are_never_linked(self):
        from frontend.public_pages.views import hub_pages
        footer = self.client.get("/pricing/").content.decode()
        for path in HUBS:
            response = self.client.get(path)
            if hub_pages(path):
                self.assertEqual(response.status_code, 200)
                self.assertIn("CollectionPage", ld_types(response.content.decode()))
            else:
                self.assertEqual(response.status_code, 404)
                self.assertNotIn(f'href="{path}"', footer)
        self.assertContains(self.client.get("/tools/"), 'href="/tools/option-chain/"')
        if hub_pages("/guides/"):
            self.assertContains(self.client.get("/guides/"), "Start here")

    def test_pricing_shows_the_plans_from_admin(self):
        html = self.client.get("/pricing/").content.decode()
        self.assertIn("₹1,999", html)
        self.assertIn("₹1,500", html)
        self.assertIn("Save ₹5,988 a year", html)
        self.assertIn("SoftwareApplication", ld_types(html))

    def test_only_approved_reviews_are_shown(self):
        Testimonial.objects.create(name="Not approved", text="Draft review")
        Testimonial.objects.create(name="Approved person", detail="Options trader", text="Clear option chain", approved=True)
        html = self.client.get("/pricing/").content.decode()
        self.assertIn("Clear option chain", html)
        self.assertNotIn("Draft review", html)

    def test_sitemap_lists_indexable_pages_only(self):
        xml = self.client.get("/sitemap.xml").content.decode()
        self.assertIn("<loc>https://samatryx.trade/</loc>", xml)
        for page in all_pages():
            self.assertEqual(f"<loc>https://samatryx.trade{page['path']}</loc>" in xml, not page.get("noindex"), page["path"])

    def test_robots_points_to_the_sitemap(self):
        text = self.client.get("/robots.txt").content.decode()
        self.assertIn("Sitemap: https://samatryx.trade/sitemap.xml", text)
        self.assertIn("Disallow: /api/", text)

    def test_site_config_gives_contact_details_without_secrets(self):
        values = self.client.get("/api/site-config/").json()
        self.assertTrue(values["whatsapp"].startswith("https://wa.me/919606568676"))
        self.assertEqual(set(values), {"ga4", "gtm", "pixel", "whatsapp", "tel", "phone", "guides", "learn"})
        self.assertTrue(all(self.client.get(path).status_code == 200 for path, _ in values["learn"]))


class LeadTests(TestCase):
    def setUp(self):
        cache.clear()

    def post(self, path, data):
        return self.client.post(path, json.dumps(data), content_type="application/json")

    def test_a_lead_needs_name_mobile_and_consent(self):
        self.assertEqual(self.post("/api/leads/", {"name": "Asha", "phone": "98765", "consent": True}).status_code, 400)
        self.assertEqual(self.post("/api/leads/", {"name": "Asha", "phone": "+91 98765 43210"}).status_code, 400)
        reply = self.post("/api/leads/", {"name": "Asha", "phone": "+91 98765 43210", "trades": "Index options", "kind": "demo",
                                          "consent": True, "page": "/start/", "utm": {"source": "google", "campaign": "launch"}})
        self.assertEqual(reply.json()["thankYou"], "/thank-you/?type=demo")
        lead = Lead.objects.get()
        self.assertEqual((lead.kind, lead.trades_in, lead.utm["source"]), ("demo", "Index options", "google"))
        self.assertIsNotNone(lead.consent_at)

    def test_bots_filling_the_hidden_field_are_ignored(self):
        self.assertEqual(self.post("/api/leads/", {"name": "Bot", "phone": "+91 98765 43210", "consent": True, "website": "x"}).status_code, 200)
        self.assertFalse(Lead.objects.exists())

    def test_too_many_requests_are_refused(self):
        for _ in range(6):
            self.post("/api/leads/", {"name": "Asha", "phone": "+91 98765 43210", "consent": True})
        self.assertEqual(self.post("/api/leads/", {"name": "Asha", "phone": "+91 98765 43210", "consent": True}).status_code, 429)


class NewsletterTests(TestCase):
    def setUp(self):
        cache.clear()

    def post(self, data):
        return self.client.post("/api/newsletter/", json.dumps(data), content_type="application/json")

    def test_welcome_sequence_runs_on_day_0_2_4_7_10_and_stops_on_unsubscribe(self):
        from backend.marketing import send_due_welcome_emails
        from frontend.public_pages.emails import WELCOME
        sent = []
        with mock.patch("backend.marketing.send_mail", side_effect=lambda to, subject, text: sent.append((subject, text)) or True):
            self.assertEqual(self.post({"email": "a@example.test"}).status_code, 400)   # no consent
            self.assertEqual(self.post({"email": "a@example.test", "consent": True}).json()["thankYou"], "/thank-you/?type=newsletter")
            row = Subscriber.objects.get()
            self.assertEqual((row.step, len(sent)), (1, 1))
            self.assertIn("/free/expiry-day-checklist/", sent[0][1])
            self.assertIn(f"/unsubscribe/{row.token}/", sent[0][1])
            self.assertIn("does not give buy or sell advice", sent[0][1])
            start = row.created_at
            self.assertEqual(send_due_welcome_emails(now=start + dt.timedelta(days=1)), 0)
            self.assertEqual(send_due_welcome_emails(now=start + dt.timedelta(days=2, minutes=1)), 1)
            self.assertEqual(sent[1][0], WELCOME[1]["subject"])
            self.assertEqual(self.client.get(f"/unsubscribe/{row.token}/").status_code, 200)
            self.assertEqual(send_due_welcome_emails(now=start + dt.timedelta(days=30)), 0)
        self.assertEqual(len(sent), 2)
        self.assertIsNotNone(Subscriber.objects.get().unsubscribed_at)

    def test_all_five_emails_go_out_in_order(self):
        from backend.marketing import send_due_welcome_emails
        from frontend.public_pages.emails import WELCOME
        self.assertEqual([email["day"] for email in WELCOME], [0, 2, 4, 7, 10])
        subjects = []
        with mock.patch("backend.marketing.send_mail", side_effect=lambda to, subject, text: subjects.append(subject) or True):
            self.post({"email": "b@example.test", "consent": True})
            start = Subscriber.objects.get().created_at
            for day in (2, 4, 7, 10, 20):
                send_due_welcome_emails(now=start + dt.timedelta(days=day, minutes=1))
        self.assertEqual(subjects, [email["subject"] for email in WELCOME])
        self.assertIsNone(Subscriber.objects.get().next_send_at)

    def test_emails_are_retried_when_sending_fails(self):
        from backend.marketing import send_due_welcome_emails
        with mock.patch("backend.marketing.send_mail", return_value=False):
            self.post({"email": "c@example.test", "consent": True})
        self.assertEqual(Subscriber.objects.get().step, 0)
        with mock.patch("backend.marketing.send_mail", return_value=True):
            self.assertEqual(send_due_welcome_emails(now=timezone.now() + dt.timedelta(minutes=5)), 1)


class AdminTests(TestCase):
    def test_marketing_screens_open_in_admin_and_settings_reach_the_pages(self):
        from django.contrib.auth import get_user_model
        from backend.models import MarketingSettings
        admin = get_user_model().objects.create_superuser("boss", "boss@example.test", "x-Strong-Pass-1")
        self.client.force_login(admin)
        for name in ("marketingsettings", "lead", "subscriber", "testimonial"):
            self.assertEqual(self.client.get(f"/admin/backend/{name}/").status_code, 200, name)
            self.assertEqual(self.client.get(f"/admin/backend/{name}/add/").status_code, 200, name)
        MarketingSettings.objects.create(ga4_id="G-TEST123", same_as="https://www.youtube.com/@example\nnot-a-url")
        cache.clear()
        self.client.logout()
        html = self.client.get("/pricing/").content.decode()
        self.assertIn('data-ga4="G-TEST123"', html)
        org = next(item for block in ld_blocks(html) for item in block["@graph"] if item["@type"] == "Organization")
        self.assertEqual(org["sameAs"], ["https://www.youtube.com/@example"])
        self.assertNotIn("not-a-url", html)
