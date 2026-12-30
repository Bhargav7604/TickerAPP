"""Index desk and the internal page: who may open what, and what the site's own rules must allow."""
import re
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client, SimpleTestCase, TestCase

from . import index_desk, switches
from .models import FeatureSwitches, InternalAccess, InternalPageLog, RequestThrottle, User

URL = "/backend/research-analyst?page=ra&theme=dark"
SECRET_TEXT = "PRIVATE STRATEGY"


def switch(on):
    FeatureSwitches.objects.update_or_create(id=1, defaults={"index_desk": on})
    switches.clear()


class PublicPageTests(TestCase):
    def setUp(self):
        self.addCleanup(switches.clear)

    def test_the_page_opens_only_while_its_switch_is_on(self):
        switches.clear()
        self.assertEqual(self.client.get("/index-desk.html").status_code, 404)      # off by default
        switch(True)
        page = self.client.get("/index-desk.html?theme=light")
        self.assertEqual(page.status_code, 200)
        self.assertEqual(page.content, index_desk.PUBLIC_PAGE.read_bytes())         # served unchanged
        self.assertEqual(self.client.get("/index-desk.html", HTTP_IF_NONE_MATCH=page["ETag"]).status_code, 304)
        switch(False)
        self.assertEqual(self.client.get("/index-desk.html", HTTP_IF_NONE_MATCH=page["ETag"]).status_code, 404)

    def test_its_policy_allows_its_own_code_a_worker_and_nothing_from_outside(self):
        switch(True)
        page = self.client.get("/index-desk.html")
        policy = page["Content-Security-Policy"]
        self.assertEqual(len(re.findall(r"'sha256-[A-Za-z0-9+/]{43}='", policy)), 1)
        for part in ("default-src 'none'", "worker-src blob:", "connect-src 'self'", "frame-ancestors 'self'"):
            self.assertIn(part, policy)
        self.assertNotRegex(policy, r"script-src[^;]*unsafe|https?:")
        self.assertEqual(page["X-Frame-Options"], "SAMEORIGIN")

    def test_the_traders_page_holds_no_strategy_and_no_supplier_name(self):
        text = index_desk.PUBLIC_PAGE.read_text(encoding="utf-8")
        for word in ("THE ONE STRATEGY", "Research Analyst", "research-analyst"):
            self.assertNotIn(word, text)
        self.assertNotRegex(text, r"(?i)groww|zerodha|kite")
        self.assertIn("Not advice or a forecast", text)

    def test_the_switch_reaches_the_screens(self):
        self.assertIs(switches.DEFAULTS["index_desk"], False)
        switch(True)
        self.assertIs(switches.public()["indexDesk"], True)


class CodeTests(SimpleTestCase):
    def test_codes_match_the_published_rfc_6238_examples(self):
        secret = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"   # "12345678901234567890"
        for moment, code in ((59, "287082"), (1111111109, "081804"), (1234567890, "005924"), (20000000000, "353130")):
            self.assertEqual(index_desk.code_at(secret, moment // 30), code)


class InternalPageTests(TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name) / "page.html"
        self.file.write_text(f"<html><script>const a='{SECRET_TEXT}'</script></html>", encoding="utf-8")
        patcher = patch.object(index_desk, "PRIVATE_PAGE", self.file)
        patcher.start()
        self.addCleanup(patcher.stop)
        accounts = get_user_model().objects
        self.analyst = accounts.create_user("analyst", password="x", is_staff=True)
        self.other = accounts.create_superuser("boss", password="x")
        self.access = InternalAccess.objects.create(user=self.analyst)
        self.client.force_login(self.analyst)

    def code(self, offset=0):
        import time
        return index_desk.code_at(self.access.secret, int(time.time() // 30) + offset)

    def enter(self, code=None):
        return self.client.post(URL, {"code": code or self.code()})

    def assertNothing(self, client, url=URL):
        for reply in (client.get(url), client.post(url, {"code": self.code()})):
            self.assertEqual(reply.status_code, 404)
            self.assertNotIn(SECRET_TEXT, reply.content.decode())
            self.assertNotIn("authenticator", reply.content.decode().lower())

    def test_a_named_person_gets_the_page_only_after_the_code_and_every_opening_is_logged(self):
        first = self.client.get(URL)
        self.assertNotIn(SECRET_TEXT, first.content.decode())
        self.assertIn(self.access.secret[:4], first.content.decode())      # the setup key, first visit
        accepted = self.enter()
        self.assertEqual((accepted.status_code, accepted["Location"]), (302, URL))
        for _ in range(2):
            page = self.client.get(URL)
            self.assertIn(SECRET_TEXT, page.content.decode())
        self.assertIn("no-store", page["Cache-Control"])
        self.assertIn("'sha256-", page["Content-Security-Policy"])
        self.assertEqual(list(InternalPageLog.objects.order_by("id").values_list("username", "event")),
                         [("analyst", "code_ok"), ("analyst", "opened"), ("analyst", "opened")])

    def test_everyone_else_gets_not_found(self):
        self.assertNothing(Client())                                        # signed out, or a copied address
        boss = Client()
        boss.force_login(self.other)
        self.assertNothing(boss)                                            # a superuser the owner did not name
        plain = Client()
        plain.force_login(get_user_model().objects.create_user("plain", password="x"))
        self.assertNothing(plain)
        trader = User(username="trader")
        trader.set_password("right-password")
        trader.save()
        token = self.client.post("/api/login/", {"username": "trader", "password": "right-password"}, content_type="application/json").json()["jwtToken"]
        self.assertEqual(Client().get(URL, HTTP_AUTHORIZATION="jwt-token " + token).status_code, 404)

    def test_the_role_is_checked_again_on_every_request(self):
        self.enter()
        self.assertEqual(self.client.get(URL).status_code, 200)
        InternalAccess.objects.update(active=False)
        self.assertNothing(self.client)
        InternalAccess.objects.update(active=True)
        get_user_model().objects.filter(pk=self.analyst.pk).update(is_staff=False)
        self.assertNothing(self.client)

    def test_no_address_serves_the_file_itself(self):
        name = "Samatryx_Index_Desk_Admin.html"
        for path in (f"/{name}", f"/static/{name}", f"/runtime/private/{name}", f"/backend/{name}", "/backend/research-analyst/", "/backend/"):
            self.assertEqual(self.client.get(path).status_code, 404, path)

    def test_a_code_works_once_and_five_wrong_ones_wait_fifteen_minutes(self):
        code = self.code()
        self.enter(code)
        other_browser = Client()
        other_browser.force_login(self.analyst)
        self.assertContains(other_browser.post(URL, {"code": code}), "used already")
        for _ in range(4):
            other_browser.post(URL, {"code": "000000"})
        self.assertContains(other_browser.post(URL, {"code": self.code(1)}), "Too many wrong codes")
        RequestThrottle.objects.all().delete()
        self.assertEqual(other_browser.post(URL, {"code": self.code(1)}).status_code, 302)

    def test_the_setup_key_shows_once_and_a_new_key_ends_the_old_login(self):
        old = self.access.secret
        self.enter()
        other_browser = Client()
        other_browser.force_login(self.analyst)
        self.assertNotIn(old[:4], other_browser.get(URL).content.decode())
        self.access.refresh_from_db()
        self.access.new_key()
        self.assertNotIn(SECRET_TEXT, self.client.get(URL).content.decode())
        self.assertNotEqual(self.access.secret, old)

    def test_a_missing_file_says_so(self):
        self.enter()
        self.file.unlink()
        self.assertContains(self.client.get(URL), "not on this server yet", status_code=503)

    def test_the_admin_site_shows_the_page_only_to_named_people(self):
        self.assertContains(self.client.get("/admin/research-analyst/"), "/backend/research-analyst?page=ra&amp;theme=dark")
        self.assertContains(self.client.get("/admin/"), "/admin/research-analyst/")
        self.client.force_login(self.other)
        self.assertEqual(self.client.get("/admin/research-analyst/").status_code, 404)
        self.assertNotContains(self.client.get("/admin/"), "/admin/research-analyst/")
        self.assertEqual(Client().get("/admin/research-analyst/").status_code, 302)      # the usual admin sign-in
        # The access list never shows the authenticator key.
        self.assertNotContains(self.client.get(f"/admin/backend/internalaccess/{self.access.pk}/change/"), self.access.secret)


class SiteRuleTests(SimpleTestCase):
    """Rules outside Django that would leave the page blank, or leak the private one."""

    def test_the_web_server_sends_both_pages_to_django_and_lets_the_app_frame_its_own_page(self):
        text = (settings.BASE_DIR / "docker" / "frontend" / "nginx.conf").read_text()
        self.assertIn(r"location ~ ^/(index-desk\.html$|backend/) {", text)
        app = text[text.index("location = / {"):]
        self.assertEqual(app.count("frame-src 'self' "), 2)

    def test_the_offline_helper_never_stores_them(self):
        text = (settings.BASE_DIR / "frontend" / "gui" / "public" / "sw.js").read_text()
        skip = re.search(r"const SKIP = \[(.*?)\]", text).group(1)
        self.assertIn('"/backend/"', skip)
        self.assertIn('"/index-desk.html"', skip)

    def test_the_private_page_stays_out_of_the_repository_and_the_image(self):
        for name in (".gitignore", ".dockerignore"):
            self.assertRegex((settings.BASE_DIR / name).read_text(), r"(?m)^runtime/?$")
