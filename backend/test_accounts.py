"""Instructions v1.0, Stage 3: C1 sign-up and forgot password, C2 plans, C3 saved data, C7 security, C8 my data, C10 alerts."""
import datetime as dt
import json
import re
from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings

from . import plans
from .throttle import clear as clear_throttle
from .market_contracts import MARKET_TZ
from .models import (Coupon, CouponUse, DeveloperAlertSettings, FeatureSwitches, Invoice, OneTimeCode, Plan, Subscription, Trade,
                     TraderProfile, User, UserData)

GOOD_PASSWORD = "river-maple-4821"


def switch(**values):
    FeatureSwitches.objects.update_or_create(id=1, defaults=values)
    cache.clear()


class Mailbox:
    def __init__(self):
        self.sent = []

    def __call__(self, address, text, subject="Samatryx Terminal alert"):
        self.sent.append((address, text, subject))
        return True

    def last_code(self):
        return re.search(r"\b(\d{6})\b", self.sent[-1][1]).group(1)


class ApiCase(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.mail = Mailbox()
        mailer = patch("backend.price_alerts.send_email", self.mail)
        mailer.start()
        self.addCleanup(mailer.stop)

    def post(self, url, data, headers=None):
        return self.client.post(url, json.dumps(data), content_type="application/json", **(headers or {}))

    def login(self, username, password=GOOD_PASSWORD):
        reply = self.post("/api/login/", {"username": username, "password": password}).json()
        return {"HTTP_AUTHORIZATION": "jwt-token " + reply["jwtToken"]} if reply.get("jwtToken") else reply

    def make_user(self, name, **fields):
        user = User(username=name, **fields)
        user.set_password(GOOD_PASSWORD)
        user.save()
        return user


SIGNUP = {"name": "Asha Rao", "email": "asha@example.test", "mobile": "98450 12345", "password": GOOD_PASSWORD, "trades": ["index_options"]}


class SignUpTests(ApiCase):
    def test_closed_until_the_switch_is_on(self):
        self.assertEqual(self.client.get("/api/signup/status/").json()["open"], False)
        self.assertEqual(self.post("/api/signup/", SIGNUP).status_code, 403)
        self.assertFalse(User.objects.exists())

    def test_a_new_person_joins_verifies_by_code_and_resets_a_password_without_help(self):
        switch(signup=True)
        made = self.post("/api/signup/", SIGNUP)
        self.assertEqual(made.status_code, 200, made.content)
        user = User.objects.get(email="asha@example.test")
        self.assertEqual((user.full_name, user.mobile, user.email_verified), ("Asha Rao", "9845012345", False))
        self.assertNotIn(GOOD_PASSWORD, user.password)            # C7: stored as a hash
        self.assertTrue(user.password.startswith(("pbkdf2_", "argon2", "bcrypt")))
        self.assertFalse(OneTimeCode.objects.filter(code_hash__contains=self.mail.last_code()).exists())
        # Before the code is entered, signing in asks for it.
        self.assertEqual(self.login("asha@example.test")["type"], "VerifyEmail")
        self.assertEqual(self.post("/api/signup/verify/", {"email": "asha@example.test", "code": "000000"}).status_code, 400)
        verified = self.post("/api/signup/verify/", {"email": "asha@example.test", "code": self.mail.last_code()}).json()
        self.assertIn("jwtToken", verified)
        self.assertIn("HTTP_AUTHORIZATION", self.login("asha@example.test"))
        # Forgot password: a code by email, then a new password; the old one stops working.
        self.assertEqual(self.post("/api/password/forgot/", {"email": "asha@example.test"}).status_code, 200)
        new_password = "harbour-lantern-7395"
        reset = self.post("/api/password/reset/", {"email": "asha@example.test", "code": self.mail.last_code(), "password": new_password})
        self.assertEqual(reset.status_code, 200, reset.content)
        self.assertNotIn("HTTP_AUTHORIZATION", self.login("asha@example.test"))
        self.assertIn("HTTP_AUTHORIZATION", self.login("asha@example.test", new_password))

    def test_weak_passwords_bad_mobiles_and_taken_emails_are_refused(self):
        switch(signup=True)
        self.assertEqual(self.post("/api/signup/", {**SIGNUP, "password": "12345678"}).status_code, 400)
        self.assertEqual(self.post("/api/signup/", {**SIGNUP, "mobile": "12345"}).status_code, 400)
        self.make_user("old", email="asha@example.test", email_verified=True)
        self.assertIn("already uses this email", self.post("/api/signup/", SIGNUP).json()["message"])

    def test_forgot_password_does_not_reveal_who_has_an_account(self):
        nobody = self.post("/api/password/forgot/", {"email": "nobody@example.test"}).json()
        self.make_user("someone", email="someone@example.test", email_verified=True)
        someone = self.post("/api/password/forgot/", {"email": "someone@example.test"}).json()
        self.assertEqual(nobody["message"], someone["message"])
        self.assertEqual(len(self.mail.sent), 1)

    def test_the_sign_in_page_no_longer_says_from_your_administrator(self):
        from pathlib import Path
        form = Path(__file__).resolve().parent.parent / "frontend" / "gui" / "src" / "components" / "loginForm.jsx"
        self.assertNotIn("from your administrator", form.read_text())


class SecurityTests(ApiCase):
    def test_sign_in_attempts_are_limited(self):
        self.make_user("guarded")
        for _ in range(5):
            self.post("/api/login/", {"username": "guarded", "password": "wrong-password"})
        self.assertEqual(self.post("/api/login/", {"username": "guarded", "password": GOOD_PASSWORD}).status_code, 429)

    def test_wrong_codes_are_limited(self):
        switch(signup=True)
        self.post("/api/signup/", SIGNUP)
        for _ in range(5):
            self.post("/api/signup/verify/", {"email": "asha@example.test", "code": "000000"})
        self.assertEqual(self.post("/api/signup/verify/", {"email": "asha@example.test", "code": self.mail.last_code()}).status_code, 429)

    def test_one_user_cannot_open_another_users_data(self):
        owner, other = self.make_user("owner"), self.make_user("other")
        trade = Trade.objects.create(user=owner, practice=False, symbol="TESTFUT", side="buy", lot_size=1, entry=100, stop=90)
        UserData.objects.create(user=owner, key="watchlist", value=["SECRET"])
        headers = self.login("other")
        self.assertEqual(self.post(f"/api/trader/trades/{trade.id}/close/", {"exit": 101}, headers).status_code, 404)
        self.assertEqual(self.client.get("/api/trader/trades/", **headers).json()["trades"], [])
        self.assertEqual(self.client.get("/api/me/data/", **headers).json()["data"], {})
        self.assertNotIn("SECRET", self.client.get("/api/me/export/", **headers).content.decode())
        trade.refresh_from_db()
        self.assertIsNone(trade.exit)

    def test_the_browser_gets_no_secret_keys(self):
        self.make_user("plain")
        headers = self.login("plain")
        text = self.client.get("/api/current-user/", **headers).content.decode().lower()
        for secret in ("api_secret", "access_token", "bot_token", "smtp", "secret_key"):
            self.assertNotIn(secret, text)


class MyDataTests(ApiCase):
    def test_download_contains_the_trades_and_delete_needs_the_password(self):
        user = self.make_user("leaver", email="leaver@example.test", full_name="Lee Ver")
        Trade.objects.create(user=user, practice=False, symbol="NIFTY26DECFUT", side="buy", lot_size=65, entry=100, stop=90)
        TraderProfile.objects.create(user=user, daily_loss_limit=2000)
        UserData.objects.create(user=user, key="watchlist", value=["RELIANCE"])
        headers = self.login("leaver")
        download = self.client.get("/api/me/export/", **headers)
        self.assertIn("attachment", download["Content-Disposition"])
        data = json.loads(download.content)
        self.assertEqual(data["trades"][0]["symbol"], "NIFTY26DECFUT")
        self.assertEqual(data["savedData"]["watchlist"], ["RELIANCE"])
        self.assertEqual(data["limits"]["daily_loss_limit"], 2000)
        self.assertEqual(self.post("/api/me/delete/", {"password": "wrong"}, headers).status_code, 403)
        self.assertTrue(User.objects.filter(username="leaver").exists())
        self.assertEqual(self.post("/api/me/delete/", {"password": GOOD_PASSWORD}, headers).status_code, 200)
        self.assertFalse(User.objects.filter(username="leaver").exists())
        self.assertFalse(Trade.objects.exists())
        self.assertFalse(UserData.objects.exists())


class SavedDataTests(ApiCase):
    def test_the_same_watchlist_on_phone_and_laptop_and_the_old_one_copied_once(self):
        self.make_user("two-devices")
        laptop = self.login("two-devices")
        first = self.client.get("/api/me/data/", **laptop).json()
        self.assertEqual((first["migrated"], first["data"]), (False, {}))
        self.post("/api/me/data/", {"watchlist": ["INFY", "TCS"], "theme": "dark", "migrated": True, "not-a-key": 1}, laptop)
        phone = self.login("two-devices")
        saved = self.client.get("/api/me/data/", **phone).json()
        self.assertEqual((saved["migrated"], saved["data"]), (True, {"watchlist": ["INFY", "TCS"], "theme": "dark"}))


@override_settings(DEBUG=True)
class PlanTests(ApiCase):
    def setUp(self):
        super().setUp()
        self.plan = Plan.objects.create(name="Monthly", price="499.00", period_days=30)
        self.user = self.make_user("payer", email="payer@example.test", full_name="Pay Er")
        self.headers = self.login("payer")

    def test_payments_off_shows_plans_and_takes_no_payment(self):
        page = self.client.get("/api/plans/", **self.headers).json()
        self.assertEqual((page["payments"], page["plans"][0]["name"], page["plans"][0]["price"]), (False, "Monthly", 499.0))
        self.assertEqual(self.post("/api/plans/subscribe/", {"planId": self.plan.id}, self.headers).status_code, 403)
        self.assertFalse(Invoice.objects.exists())

    def test_payment_failed_payment_cancellation_and_expiry(self):
        switch(payments=True)
        day = dt.datetime.now(MARKET_TZ).date()
        paid = self.post("/api/plans/subscribe/", {"planId": self.plan.id}, self.headers).json()
        self.assertEqual(paid["subscription"]["paidUntil"], (day + dt.timedelta(days=29)).isoformat())
        self.assertTrue(paid["invoice"]["number"].startswith("SAM-"))
        self.user.refresh_from_db()
        self.assertEqual(self.user.valid_until, day + dt.timedelta(days=29))
        invoice = self.client.get(f"/api/plans/invoices/{paid['invoice']['number']}/", **self.headers)
        self.assertIn("₹499.00", invoice.content.decode())
        # A failed payment issues a failed invoice and keeps the paid date.
        with patch("backend.plans.provider", return_value=plans.TestProvider(fail=True)):
            failed = self.post("/api/plans/subscribe/", {"planId": self.plan.id}, self.headers)
        self.assertEqual(failed.status_code, 402)
        self.assertEqual(Invoice.objects.filter(status="failed").count(), 1)
        self.assertEqual(Subscription.objects.get(user=self.user).paid_until, day + dt.timedelta(days=29))
        # Cancelling stops the next payment; access continues until the paid date.
        cancelled = self.post("/api/plans/cancel/", {}, self.headers).json()
        self.assertFalse(cancelled["subscription"]["autoRenew"])
        self.assertEqual(self.client.get("/api/trader/", **self.headers).status_code, 200)
        renewals = plans.plan_jobs(dt.datetime.combine(day + dt.timedelta(days=30), dt.time(9, 5)), send=Mailbox(), company=plans.TestProvider())
        self.assertEqual((renewals["renewed"], renewals["expired"]), (0, 1))
        # Expired: sign-in still works, but only the plans and account pages open.
        User.objects.filter(pk=self.user.pk).update(valid_until=day - dt.timedelta(days=1))
        headers = self.login("payer")
        self.assertEqual(self.client.get("/api/trader/", **headers).json()["type"], "PlanRequired")
        self.assertEqual(self.client.get("/api/plans/", **headers).status_code, 200)
        self.assertTrue(self.client.get("/api/current-user/", **headers).json()["planRequired"])

    def test_reminder_before_renewal_and_renewal_on_the_day(self):
        switch(payments=True)
        day = dt.date(2026, 12, 21)
        plans.record_payment(self.user, self.plan, True, "test", "first", day)
        mailbox = Mailbox()
        paid_until = Subscription.objects.get(user=self.user).paid_until
        plans.plan_jobs(dt.datetime.combine(paid_until - dt.timedelta(days=2), dt.time(9, 5)), send=mailbox, company=plans.TestProvider())
        self.assertIn("renews on", mailbox.sent[0][1])
        plans.plan_jobs(dt.datetime.combine(paid_until - dt.timedelta(days=1), dt.time(9, 5)), send=mailbox, company=plans.TestProvider())
        self.assertEqual(len(mailbox.sent), 1)   # one reminder per period
        result = plans.plan_jobs(dt.datetime.combine(paid_until + dt.timedelta(days=1), dt.time(9, 5)), send=mailbox, company=plans.TestProvider())
        self.assertEqual(result["renewed"], 1)
        self.assertEqual(Subscription.objects.get(user=self.user).paid_until, paid_until + dt.timedelta(days=30))


class ErrorAlertTests(ApiCase):
    def test_a_server_error_reaches_the_developer_once(self):
        DeveloperAlertSettings.objects.create(email="dev@example.test")
        from .error_alerts import notify
        try:
            raise RuntimeError("quote batch failed")
        except RuntimeError as exc:
            self.assertTrue(notify("worker job record_straddles", exc))
            self.assertFalse(notify("worker job record_straddles", exc))
        self.assertEqual(self.mail.sent[0][0], "dev@example.test")
        self.assertIn("RuntimeError: quote batch failed", self.mail.sent[0][1])


class JoinWithCouponTests(ApiCase):
    """21 Dec 2026: sign up (with what you trade), then the plan step; TIDI ACADEMY gives 30 days free, then the
    WhatsApp community step."""

    def setUp(self):
        super().setUp()
        switch(signup=True)

    def join(self, **extra):
        self.assertEqual(self.post("/api/signup/", {**SIGNUP, **extra}).status_code, 200)
        verified = self.post("/api/signup/verify/", {"email": SIGNUP["email"], "code": self.mail.last_code()}).json()
        return verified, {"HTTP_AUTHORIZATION": "jwt-token " + verified["jwtToken"]}

    def test_sign_up_asks_what_you_trade(self):
        refused = self.post("/api/signup/", {**SIGNUP, "trades": []})
        self.assertEqual((refused.status_code, refused.json()["message"]), (400, "Choose what you trade."))
        self.join(trades=["shares", "index_options", "nonsense"])
        self.assertEqual(User.objects.get(email=SIGNUP["email"]).trades_in, "index_options,shares")

    def test_tidi_academy_gives_30_days_free_then_the_whatsapp_step(self):
        verified, headers = self.join()
        self.assertTrue(verified["planRequired"])                                 # the plan step comes first
        self.assertEqual(self.client.get("/api/trader/", **headers).json()["type"], "PlanRequired")
        self.assertTrue(self.client.get("/api/current-user/", **headers).json()["planRequired"])
        wrong = self.post("/api/plans/coupon/", {"code": "FREE100"}, headers)
        self.assertEqual((wrong.status_code, wrong.json()["message"]), (400, "This coupon code is not valid."))
        used = self.post("/api/plans/coupon/", {"code": " tidi  academy "}, headers)   # case and spaces do not matter
        self.assertEqual(used.status_code, 200, used.content)
        day = dt.datetime.now(MARKET_TZ).date()
        self.assertEqual(used.json()["accessUntil"], (day + dt.timedelta(days=29)).isoformat())
        self.assertIn("free for you until", used.json()["message"])
        self.assertEqual(used.json()["community"], {"required": True, "link": "https://chat.whatsapp.com/Bwmyk1jddPi7ol6tDvRueY"})
        self.assertEqual(self.client.get("/api/trader/", **headers).status_code, 200)   # the terminal opens
        self.assertFalse(self.client.get("/api/current-user/", **headers).json()["planRequired"])
        # Once per account.
        again = self.post("/api/plans/coupon/", {"code": "TIDI ACADEMY"}, headers)
        self.assertEqual((again.status_code, again.json()["message"]), (400, "You have already used this coupon."))
        # The WhatsApp step stays until Join is tapped, also after signing in again.
        signed_in = self.post("/api/login/", {"username": SIGNUP["email"], "password": GOOD_PASSWORD}).json()
        self.assertTrue(signed_in["community"]["required"])
        headers = {"HTTP_AUTHORIZATION": "jwt-token " + signed_in["jwtToken"]}
        joined = self.post("/api/plans/community/", {}, headers).json()
        self.assertFalse(joined["community"]["required"])
        self.assertIsNotNone(User.objects.get(email=SIGNUP["email"]).community_joined_at)
        self.assertFalse(self.client.get("/api/current-user/", **headers).json()["community"]["required"])

    def test_vayuv_and_bnioptimus_work_like_tidi_academy(self):
        # Migration 0050 (24 Dec 2026): 30 days free, the WhatsApp step, no last day and no limit on uses.
        tidi = Coupon.objects.get(key="TIDIACADEMY")
        terms = lambda coupon: (coupon.free_days, coupon.community_link, coupon.active, coupon.valid_until, coupon.max_uses)
        _, headers = self.join()
        day = dt.datetime.now(MARKET_TZ).date()
        for code, typed in (("VAYUV", "vayuv"), ("BNIOPTIMUS", " BNI Optimus ")):
            self.assertEqual(terms(Coupon.objects.get(code=code)), terms(tidi))
            User.objects.filter(email=SIGNUP["email"]).update(valid_until=dt.date(2026, 1, 1))
            used = self.post("/api/plans/coupon/", {"code": typed}, headers)
            self.assertEqual((used.status_code, used.json()["accessUntil"]), (200, (day + dt.timedelta(days=29)).isoformat()), used.content)
            self.assertTrue(used.json()["community"]["required"])

    def test_coupon_limits(self):
        _, headers = self.join()
        Coupon.objects.create(code="old one", active=False)
        Coupon.objects.create(code="ended", valid_until=dt.date(2026, 1, 1))
        full = Coupon.objects.create(code="ten only", max_uses=1)
        CouponUse.objects.create(coupon=full, user=self.make_user("first"), free_until=dt.date(2027, 1, 1))
        self.assertEqual(self.post("/api/plans/coupon/", {"code": "OLD ONE"}, headers).status_code, 400)
        self.assertEqual(self.post("/api/plans/coupon/", {"code": "ended"}, headers).status_code, 400)
        self.assertEqual(self.post("/api/plans/coupon/", {"code": "ten only"}, headers).json()["message"], "This coupon code has been fully used.")
        self.assertEqual(self.post("/api/plans/coupon/", {"code": ""}, headers).json()["message"], "Enter a coupon code.")
        # Guessing is limited: ten wrong codes in an hour, then a wait.
        for _ in range(8):
            self.post("/api/plans/coupon/", {"code": "GUESS"}, headers)
        self.assertEqual(self.post("/api/plans/coupon/", {"code": "TIDI ACADEMY"}, headers).status_code, 429)
        # A coupon without a community link has no WhatsApp step.
        clear_throttle(f"coupon:{User.objects.get(email=SIGNUP['email']).pk}")
        User.objects.filter(email=SIGNUP["email"]).update(valid_until=dt.date(2026, 1, 1))
        Coupon.objects.create(code="NO GROUP", free_days=7)
        reply = self.post("/api/plans/coupon/", {"code": "no group"}, headers).json()
        self.assertEqual(reply["community"], {"required": False, "link": ""})

    def test_launch_plans_come_with_the_release(self):
        # Migration 0045: ₹1,999 a month, or ₹1,500 a month for 12 months, both excluding GST.
        cards = self.client.get("/api/plans/public/").json()["plans"]
        self.assertEqual([(card["name"], card["monthlyPrice"], card["months"], card["price"], card["periodDays"], card["ribbon"]) for card in cards],
                         [("Monthly", 1999.0, 1, 2358.82, 30, ""), ("12 months", 1500.0, 12, 21240.0, 365, "Best value")])
        self.assertEqual(cards[1]["features"][0], "Everything in Monthly")

    def test_pricing_cards_from_admin_with_gst_worked_out(self):
        Plan.objects.all().delete()                                                   # the launch plans from migration 0045
        Plan.objects.create(name="Go Annual", monthly_price="999.00", months=12, features="Market mood\n\nOI analysis \n", ribbon="Best value")
        Plan.objects.create(name="Hidden", price="1.00", active=False)
        cards = self.client.get("/api/plans/public/").json()["plans"]                # no sign-in needed
        self.assertEqual(len(cards), 1)
        card = cards[0]
        self.assertEqual((card["monthlyPrice"], card["months"], card["features"], card["ribbon"]), (999.0, 12, ["Market mood", "OI analysis"], "Best value"))
        self.assertEqual((card["price"], card["periodDays"]), (14145.84, 365))    # 999 × 12 + 18% GST, a year of access

    def test_admin_made_accounts_keep_their_old_expiry_message(self):
        self.make_user("staff", valid_until=dt.date(2026, 1, 1))
        self.assertEqual(self.login("staff")["message"], "User validity expired. Contact admin.")


class CodeEmailTests(TestCase):
    """21 Dec 2026: sign-up codes were not arriving because no SMTP setting was turned on; the email itself is now
    easy to spot, and the admin can send a test email that says what went wrong."""

    def test_the_code_email_has_the_code_in_its_subject_and_a_clear_sender(self):
        from django.core import mail
        from backend.accounts import send_code
        from backend.models import SMTPSettings
        SMTPSettings.objects.create(enabled=True, username="sender@example.test", password="x", from_email="sender@example.test")
        with patch("django.core.mail.get_connection", return_value=mail.get_connection("django.core.mail.backends.locmem.EmailBackend")):
            self.assertTrue(send_code("asha@example.test", "signup"))
        message = mail.outbox[-1]
        code = re.search(r"\b(\d{6})\b", message.body).group(1)
        self.assertEqual(message.subject, f"{code} is your Samatryx Terminal code")
        self.assertEqual(message.from_email, "Samatryx Terminal <sender@example.test>")
        self.assertEqual(message.to, ["asha@example.test"])
        self.assertIn("works for", message.body)

    def test_without_an_smtp_setting_the_code_is_not_sent_and_the_log_says_why(self):
        from backend.accounts import send_code
        with patch("backend.price_alerts.log") as log, self.settings(PRINT_EMAILS_TO_CONSOLE=False):
            self.assertFalse(send_code("asha@example.test", "signup"))
        self.assertIn("no SMTP setting is turned on", log.call_args[0][0])

    def test_admin_test_button_reports_the_smtp_error_and_gmail_spaces_are_removed(self):
        import smtplib
        from backend.models import SMTPSettings
        from django.contrib.auth import get_user_model
        admin = get_user_model().objects.create_superuser("boss", "boss@example.test", GOOD_PASSWORD)
        self.client.force_login(admin)
        self.client.post("/admin/backend/smtpsettings/add/", {"enabled": "on", "host": "smtp.gmail.com", "port": 587,
                                                               "username": "sender@gmail.com", "password": "abcd efgh ijkl mnop",
                                                               "from_email": "", "use_tls": "on"})
        row = SMTPSettings.objects.get()
        self.assertEqual((row.password, row.from_email), ("abcdefghijklmnop", "sender@gmail.com"))
        refused = smtplib.SMTPAuthenticationError(535, b"Username and Password not accepted")
        with patch("backend.price_alerts.deliver_email", side_effect=refused):
            page = self.client.post("/admin/backend/smtpsettings/", {"action": "send_test_email", "_selected_action": [row.pk]}, follow=True)
        self.assertContains(page, "SMTPAuthenticationError")
        self.assertContains(page, "App Password")
        with patch("backend.price_alerts.deliver_email") as deliver:
            page = self.client.post("/admin/backend/smtpsettings/", {"action": "send_test_email", "_selected_action": [row.pk]}, follow=True)
        self.assertEqual(deliver.call_args[0][1], "boss@example.test")
        self.assertContains(page, "Test email sent to boss@example.test")
