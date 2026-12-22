import signal
import threading
import time

from apscheduler.schedulers.background import BackgroundScheduler
from django.core.management.base import BaseCommand, CommandError
from django.db import close_old_connections
from twisted.internet import reactor

from backend.footprint import FootprintRecorder
from backend.live_feed import SharedMarketFeed
from backend.master_contract_updater import fetch_master_contract
from backend.oi_recorder import record_option_oi
from backend.straddle_recorder import record_straddles
from backend.alerts import run_alert_cycle
from backend.index_stocks import refresh_stock_history, sync_index_constituents
from backend.index_weights import refresh_all_index_weights
from backend.snapshot_recorder import record_market_snapshot
from backend.board_jobs import maintain_board, publish_board_scanner
from backend.board_tracker import BoardTracker
from backend.commodity_home import record_commodity_snapshot
from backend.levels import save_daily_levels
from backend.marketing import send_due_welcome_emails
from backend.price_alerts import run_price_alerts
from backend.plans import plan_jobs
from backend.error_alerts import notify


class Command(BaseCommand):
    help = "Run the shared broker feed, the five-minute snapshot recorder and the three-minute option OI recorder."

    def handle(self, *args, **options):
        stopped = threading.Event()
        tracker = BoardTracker()
        footprint = FootprintRecorder()
        feed = SharedMarketFeed(reactor.callFromThread, tracker=tracker, footprint=footprint)
        if not feed.renew_lease():
            raise CommandError("A market-feed worker is already running for this database.")

        def stop(*_):
            stopped.set()

        signal.signal(signal.SIGTERM, stop)
        signal.signal(signal.SIGINT, stop)
        thread = threading.Thread(target=reactor.run, kwargs={"installSignalHandlers": False}, daemon=True)
        thread.start()

        def guarded(job):
            close_old_connections()
            try:
                if feed.owns_lease():
                    job()
            except Exception as exc:
                notify(f"worker job {getattr(job, '__name__', job)}", exc)   # C10: job errors reach the developer
                raise
            finally:
                close_old_connections()

        scheduler = BackgroundScheduler(timezone="Asia/Kolkata")
        scheduler.add_job(guarded, "date", args=[fetch_master_contract])
        scheduler.add_job(guarded, "cron", hour=8, minute=30, args=[fetch_master_contract])
        scheduler.add_job(guarded, "cron", minute="*/5", second=5,
                          args=[record_market_snapshot], coalesce=True, max_instances=1)
        scheduler.add_job(guarded, "cron", minute="*/3", second=20,
                          args=[record_option_oi], coalesce=True, max_instances=1)
        scheduler.add_job(guarded, "cron", minute="*/5", second=40,
                          args=[run_alert_cycle], coalesce=True, max_instances=1)
        # Straddle Chart: every index's ATM straddle and strangles for its three nearest expiries, each minute.
        scheduler.add_job(guarded, "cron", minute="*", second=50,
                          args=[record_straddles], coalesce=True, max_instances=1)
        # Footprint candles: each finished minute of buy and sell volume by price goes to the database.
        scheduler.add_job(guarded, "cron", minute="*", second=3, args=[footprint.save], coalesce=True, max_instances=1)
        scheduler.add_job(guarded, "cron", day_of_week="mon-fri", hour=8, minute=40, args=[sync_index_constituents])
        scheduler.add_job(guarded, "date", args=[refresh_stock_history])
        # Market, Money Flow and Intraday pages: cap lists, quotes, missed minute bars and daily stats; then the scanner.
        scheduler.add_job(guarded, "date", args=[sync_index_constituents])
        scheduler.add_job(guarded, "cron", minute="*", second=12, args=[lambda: maintain_board(tracker)],
                          coalesce=True, max_instances=1)
        scheduler.add_job(guarded, "cron", minute="*", second=35, args=[lambda: publish_board_scanner(tracker)],
                          coalesce=True, max_instances=1)
        # Commodity view of Home: net lots and prices of the MCX futures every five minutes while MCX is open (09:00-23:55).
        scheduler.add_job(guarded, "cron", minute="*/5", second=15, args=[record_commodity_snapshot], coalesce=True, max_instances=1)
        # Sector contribution weights: once each trading morning, retried before and after the open if it failed.
        scheduler.add_job(guarded, "date", args=[refresh_all_index_weights])
        scheduler.add_job(guarded, "cron", day_of_week="mon-fri", hour=8, minute=45, second=5,
                          args=[refresh_all_index_weights], coalesce=True, max_instances=1)
        scheduler.add_job(guarded, "cron", day_of_week="mon-fri", hour=9, minute="5,25", second=5,
                          args=[refresh_all_index_weights], coalesce=True, max_instances=1)
        # During the session the weights are refitted with today's minutes, so they follow any same-day change.
        scheduler.add_job(guarded, "cron", day_of_week="mon-fri", hour="9-15", minute="15,45", second=35,
                          args=[lambda: refresh_all_index_weights(intraday=True)], coalesce=True, max_instances=1)
        scheduler.add_job(guarded, "cron", day_of_week="mon-fri", hour="8-15", minute="*/10", second=50,
                          args=[refresh_stock_history], coalesce=True, max_instances=1)
        # B4: every index's spot high, low and close once the session closes (refreshed until 16:30), and at start-up
        # for the last completed sessions the worker missed. Pages read levels from these rows.
        scheduler.add_job(guarded, "date", args=[save_daily_levels])
        scheduler.add_job(guarded, "cron", hour="15-16", minute="*/10", second=25, args=[save_daily_levels],
                          coalesce=True, max_instances=1)
        # C2: renewal reminders, renewals and expiry, once a day.
        scheduler.add_job(guarded, "cron", hour=9, minute=5, args=[plan_jobs], coalesce=True, max_instances=1)
        # A6: plain-fact alerts (yesterday's high or low, user price and straddle levels), checked every minute.
        scheduler.add_job(guarded, "cron", minute="*", second=55, args=[run_price_alerts], coalesce=True, max_instances=1)
        # Website newsletter: the five-email welcome sequence (day 0, 2, 4, 7, 10), checked every five minutes.
        scheduler.add_job(guarded, "cron", minute="*/5", second=20, args=[send_due_welcome_emails], coalesce=True, max_instances=1)
        scheduler.start()
        self.stdout.write("Shared market-feed worker started.")
        next_configure = 0
        try:
            while not stopped.is_set():
                close_old_connections()
                if not feed.renew_lease():
                    raise CommandError("Market-feed ownership changed; stopping this worker.")
                if time.monotonic() >= next_configure:
                    try:
                        feed.configure()
                    except Exception as exc:
                        feed.disconnect()
                        self.stderr.write(f"Feed configuration unavailable ({type(exc).__name__}); retrying.")
                    next_configure = time.monotonic() + 5
                feed.publish()
                try:
                    tracker.publish_snapshot()
                except Exception as exc:
                    self.stderr.write(f"Board snapshot unavailable ({type(exc).__name__}).")
                try:
                    footprint.publish()
                except Exception as exc:
                    self.stderr.write(f"Footprint candles unavailable ({type(exc).__name__}).")
                stopped.wait(1)
        finally:
            scheduler.shutdown(wait=True)
            try:
                footprint.save(everything=True)   # the minute in progress, picked up again by the next worker
            except Exception as exc:
                self.stderr.write(f"Footprint candles not saved ({type(exc).__name__}).")
            feed.stop()
            reactor.callFromThread(reactor.stop)
            thread.join(timeout=5)
