"""Instructions v1.0, D3: the data trust badge."""
import datetime as dt
import json
from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase

from . import data_badge
from .market_contracts import MARKET_TZ
from .models import DataBadgeSettings, User

NOW = 1_800_000_000.0


class BadgeStateTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def test_live_late_stopped_by_seconds(self):
        self.assertEqual(data_badge.state(NOW - 10, NOW, True), "live")
        self.assertEqual(data_badge.state(NOW - 11, NOW, True), "late")
        self.assertEqual(data_badge.state(NOW - 60, NOW, True), "late")
        self.assertEqual(data_badge.state(NOW - 61, NOW, True), "stopped")
        self.assertEqual(data_badge.state(None, NOW, True), "stopped")

    def test_closed_and_delayed(self):
        self.assertEqual(data_badge.state(NOW - 600, NOW, False), "closed")
        DataBadgeSettings.objects.create(delayed_minutes=15)
        self.assertEqual(data_badge.state(NOW - 1, NOW, True), "delayed")
        self.assertEqual(data_badge.label("delayed"), "Delayed 15 min")

    def test_limits_are_editable_on_the_server(self):
        DataBadgeSettings.objects.create(live_seconds=5, stopped_seconds=30)
        self.assertEqual(data_badge.state(NOW - 6, NOW, True), "late")
        self.assertEqual(data_badge.state(NOW - 31, NOW, True), "stopped")

    def test_interval_cards_late_after_one_missed_update_stopped_after_two(self):
        three = 3 * 60
        self.assertEqual(data_badge.state(NOW - three, NOW, True, 3), "live")
        self.assertEqual(data_badge.state(NOW - three - 31, NOW, True, 3), "late")
        self.assertEqual(data_badge.state(NOW - 2 * three - 31, NOW, True, 3), "stopped")

    def test_a_quiet_contract_is_judged_by_the_feed(self):
        # The stream badge reads the feed's last message, not a contract's last trade.
        moment = dt.datetime(2026, 12, 21, 11, 0, tzinfo=MARKET_TZ)
        with patch("backend.data_badge.feed_times", return_value={"stream": moment.timestamp() - 2, "board": None}):
            self.assertEqual(data_badge.stream_state(moment), "live")
        with patch("backend.data_badge.feed_times", return_value={"stream": moment.timestamp() - 90, "board": None}):
            self.assertEqual(data_badge.stream_state(moment), "stopped")
        self.assertEqual(data_badge.stream_state(dt.datetime(2026, 12, 21, 16, 0, tzinfo=MARKET_TZ)), "closed")


class DataStatusEndpointTests(TestCase):
    def test_needs_login_and_sends_limits_feeds_and_sources(self):
        self.assertEqual(self.client.get("/api/data-status/").status_code, 400)
        user = User(username="badge-user")
        user.set_password("test-password")
        user.save()
        token = self.client.post("/api/login/", json.dumps({"username": "badge-user", "password": "test-password"}),
                                 content_type="application/json").json()["jwtToken"]
        data = self.client.get("/api/data-status/", HTTP_AUTHORIZATION="jwt-token " + token).json()
        self.assertEqual((data["liveSeconds"], data["stoppedSeconds"], data["delayedMinutes"]), (10, 60, 0))
        self.assertEqual(set(data["feeds"]), {"stream", "board"})
        self.assertEqual(set(data["open"]), {"equity", "mcx"})
        self.assertEqual(data["sources"]["stream"], "Exchange feed (stream)")
