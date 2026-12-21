"""Discipline tools: pre-trade checklist, learner's licence, self-control coach, personal danger times,
cooling-off, 'if you had followed the plan' lessons, emotion cost, replay of a day and the expiry-day report."""
import datetime as dt
from collections import defaultdict

from .market_contracts import MARKET_TZ
from . import sources, switches
from .models import Alert, CheckIn, MarketSnapshot, OptionOISnapshot, PriceAlertEvent, Trade, TraderProfile
from .oi_analysis import trend_payload
from .risk import rupees

TRADES_PER_DAY_LIMIT = 5
LOSSES_BEFORE_BREAK = 2
COOLING_OFF_LOSS_PCT = 2
COOLING_OFF_UNTIL = dt.time(9, 45)
LICENCE_TRADES = 20
LICENCE_DISCIPLINE_PCT = 80
DEMOTE_AFTER_BREAKS = 2
DANGER_MIN_TRADES = 3
DANGER_LOSS_RATE = 60
LEVEL_NAMES = {0: "Learner", 1: "Small", 2: "Standard"}
EMOTION_NAMES = {"fear": "Fear", "greed": "Greed", "anger": "Anger", "revenge": "Trying to win back a loss"}


def practice_on():
    """A2: practice money, practice trades, the Learner's licence and Replay sit behind one switch, off by default."""
    return switches.is_on("practice_mode")


def user_trades(user):
    """The trades a user may see. With practice mode off, old practice trades stay stored but hidden."""
    trades = Trade.objects.filter(user=user)
    return trades if practice_on() else trades.filter(practice=False)


def profile_for(user):
    return TraderProfile.objects.get_or_create(user=user)[0]


def naive(value):
    """The app stores plain IST clock times (USE_TZ is off); convert aware values to that form."""
    return value.astimezone(MARKET_TZ).replace(tzinfo=None) if value.tzinfo else value


def ist(value):
    return naive(value)


def epoch_of(value):
    return int((value if value.tzinfo else value.replace(tzinfo=MARKET_TZ)).timestamp())


def trades_on(user, day, practice=None):
    start = dt.datetime.combine(day, dt.time.min)
    trades = user_trades(user).filter(opened_at__gte=start, opened_at__lt=start + dt.timedelta(days=1))
    return trades if practice is None else trades.filter(practice=practice)


def closed(trades):
    return [trade for trade in trades if trade.exit is not None]


def month_real_pnl(user, now):
    start = naive(now).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return sum(trade.pnl for trade in closed(Trade.objects.filter(user=user, practice=False, opened_at__gte=start)))


def beyond_stop(trade):
    if trade.stop is None or trade.exit is None:
        return False
    return trade.exit < trade.stop - 1e-9 if trade.side == "buy" else trade.exit > trade.stop + 1e-9


def followed_plan(trade):
    return bool(trade.checklist_ready and trade.light_at_entry in ("green", "yellow") and trade.stop is not None and not beyond_stop(trade))


def discipline(trades):
    trades = closed(trades)
    if not trades:
        return 0, 0
    return len(trades), round(sum(followed_plan(trade) for trade in trades) / len(trades) * 100)


def licence(user, profile, now):
    practice_count, practice_pct = discipline(Trade.objects.filter(user=user, practice=True))
    real_count, real_pct = discipline(Trade.objects.filter(user=user, practice=False))
    level = 0
    if practice_count >= LICENCE_TRADES and practice_pct >= LICENCE_DISCIPLINE_PCT:
        level = 1
        if real_count >= LICENCE_TRADES and real_pct >= LICENCE_DISCIPLINE_PCT:
            level = 2
    breaks = sum(not followed_plan(trade) for trade in closed(Trade.objects.filter(user=user, opened_at__gte=naive(now) - dt.timedelta(days=7))))
    if breaks >= DEMOTE_AFTER_BREAKS:
        level = max(0, level - 1)
    if profile.licence_level != level:
        profile.licence_level = level
        profile.save(update_fields=["licence_level"])
    if level == 0:
        progress = (f"{min(practice_count, LICENCE_TRADES)} of {LICENCE_TRADES} practice trades done; "
                    f"you followed the plan in {practice_pct}% (need {LICENCE_DISCIPLINE_PCT}%).")
    elif level == 1:
        progress = (f"{min(real_count, LICENCE_TRADES)} of {LICENCE_TRADES} small real trades done; "
                    f"plan followed in {real_pct}% (need {LICENCE_DISCIPLINE_PCT}%).")
    else:
        progress = "Full money guard unlocked. Breaking the rules twice in a week moves you back a level."
    if breaks >= DEMOTE_AFTER_BREAKS:
        progress = f"You broke the plan {breaks} times this week, so you moved back a level. " + progress
    return {"level": level, "name": LEVEL_NAMES[level], "text": progress,
            "realAllowed": level >= 1, "maxLots": 1 if level == 1 else None}


def cooling_off(user, profile, now):
    if profile.capital and profile.monthly_loss_limit and -month_real_pnl(user, now) >= profile.monthly_loss_limit:
        return {"active": True, "allDay": True, "text": "Your monthly loss limit is reached. Real trading is locked until next month" + ("; practice only." if practice_on() else "."),
                "lesson": "Big losses usually come from trading after losses. A pause protects the money you still have."}
    if not profile.capital:
        return {"active": False}
    previous = (Trade.objects.filter(user=user, practice=False, opened_at__lt=dt.datetime.combine(now.date(), dt.time.min))
                .order_by("-opened_at").first())
    if not previous:
        return {"active": False}
    day = ist(previous.opened_at).date()
    loss = -sum(trade.pnl for trade in closed(trades_on(user, day, practice=False)))
    if loss >= profile.capital * COOLING_OFF_LOSS_PCT / 100 and now.time() < COOLING_OFF_UNTIL:
        return {"active": True, "allDay": False, "until": COOLING_OFF_UNTIL.strftime("%H:%M"),
                "text": f"Yesterday you lost {rupees(loss)}. " + ("The first 30 minutes today are practice only." if practice_on()
                                                                  else f"Real trading is locked until {COOLING_OFF_UNTIL:%H:%M}."),
                "lesson": "After a big loss, the mind wants to win it back fast. That is when the next loss happens. "
                          "Start calm, start small, and follow the checklist."}
    return {"active": False}


def mind_status(user, now):
    checkin = CheckIn.objects.filter(user=user, date=now.date()).first()
    losses = sum(1 for trade in closed(trades_on(user, now.date())) if trade.pnl < 0)
    if not checkin:
        return False, "Answer the three quick questions first.", checkin
    if not checkin.slept_well or checkin.upset or checkin.chasing_loss:
        return False, "You are tired, upset or trying to win back a loss. Take a 30-minute break.", checkin
    if losses >= LOSSES_BEFORE_BREAK:
        return False, f"You lost {losses} times today. Take a 30-minute break.", checkin
    return True, "You are calm and rested.", checkin


def checklist(user, profile, sizing, now, practice):
    """A5 "Check against my rules": only the user's own limits, stated as facts. It never calls a trade good or bad."""
    money = profile.practice_balance if practice else profile.capital
    if not money:
        return {"withinLimits": False, "checks": [{"name": "Trading money", "ok": False, "text": "Enter your trading money in My money to check your limits."}]}
    checks = []
    loss = sizing.get("wantedLoss")
    if loss is None:
        checks.append({"name": "Risk per trade", "ok": None, "text": sizing["text"]})
    else:
        checks.append({"name": "Risk per trade", "ok": loss <= sizing["budget"],
                       "text": f"At your stop this trade could lose {rupees(loss)} ({loss / money * 100:.1f}% of your money). "
                               f"Your limit is {profile.risk_per_trade_pct:g}% ({rupees(sizing['budget'])})."})
    if profile.monthly_loss_limit:
        lost = max(-month_real_pnl(user, now), 0)
        checks.append({"name": "Monthly loss limit", "ok": lost < profile.monthly_loss_limit,
                       "text": f"Lost this month: {rupees(lost)} of your {rupees(profile.monthly_loss_limit)} limit."})
    else:
        checks.append({"name": "Monthly loss limit", "ok": None, "text": "You have not set a monthly loss limit."})
    return {"withinLimits": all(check["ok"] is not False for check in checks), "checks": checks}


def coach_warnings(user, new, now):
    warnings = []
    today = list(trades_on(user, now.date()))
    open_same = [trade for trade in today if trade.exit is None and trade.symbol == new["symbol"] and trade.side == new["side"]]
    worse = [trade for trade in open_same if (new["entry"] < trade.entry if new["side"] == "buy" else new["entry"] > trade.entry)]
    if worse:
        warnings.append("You're adding money to a losing trade.")
    if not today and new["lots"] > 1:
        warnings.append("Start small. Your first trade of the day is best with one lot.")
    if len(today) >= TRADES_PER_DAY_LIMIT:
        warnings.append("You've done enough trades today. Rest now.")
    if new.get("emotion") in ("revenge", "anger"):
        warnings.append("You are trading to win back a loss or while angry. That is when traders lose the most.")
    return warnings


def bucket_label(when, on_expiry):
    if on_expiry and when.hour >= 14:
        return "expiry day after 2 pm"
    start = when.replace(minute=0)
    end = start + dt.timedelta(hours=1)
    return f"{when:%A}s between {start:%-I}-{end:%-I %p}".replace("AM", "am").replace("PM", "pm")


def danger_times(user, now):
    buckets = defaultdict(list)
    for trade in closed(user_trades(user)):
        when = ist(trade.opened_at)
        buckets[bucket_label(when, trade.expiry == when.date())].append(trade.pnl)
    risky = []
    for label, results in buckets.items():
        losses = [pnl for pnl in results if pnl < 0]
        if len(results) >= DANGER_MIN_TRADES and len(losses) / len(results) * 100 >= DANGER_LOSS_RATE:
            risky.append({"label": label, "trades": len(results), "lossRate": round(len(losses) / len(results) * 100), "lost": round(-sum(losses))})
    risky.sort(key=lambda item: -item["lost"])
    current = None
    expiring_today = user_trades(user).filter(expiry=now.date()).exists()
    for item in risky:
        if item["label"] == bucket_label(now, expiring_today):
            current = f"You often lose on {item['label']}. It is {now:%-I:%M %p} now. Be careful.".replace("AM", "am").replace("PM", "pm")
    return {"times": risky, "now": current}


def plan_lessons(user, limit=10):
    lessons = []
    for trade in closed(user_trades(user))[:200]:
        if trade.pnl >= 0:
            continue
        loss = -trade.pnl
        if trade.light_at_entry == "red":
            saved, why = loss, "The light was red. Waiting would have saved"
        elif not trade.checklist_ready:
            saved, why = loss, "The check showed this trade over your own limits. Skipping it would have saved"
        elif beyond_stop(trade):
            planned = abs(trade.entry - trade.stop) * trade.lots * trade.lot_size
            saved, why = max(loss - planned, 0), "Exiting at your stop would have saved"
        else:
            continue
        if saved > 0:
            lessons.append({"tradeId": trade.id, "symbol": trade.symbol, "date": ist(trade.opened_at).date().isoformat(),
                            "lost": round(loss), "saved": round(saved), "text": f"{why} {rupees(saved)}."})
        if len(lessons) >= limit:
            break
    return {"lessons": lessons, "totalSaved": sum(item["saved"] for item in lessons)}


def emotion_cost(user, now):
    start = naive(now).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    cost = defaultdict(float)
    for trade in closed(user_trades(user).filter(opened_at__gte=start)):
        if trade.pnl < 0 and trade.emotion in EMOTION_NAMES:
            cost[trade.emotion] += -trade.pnl
    parts = [f"{EMOTION_NAMES[key].lower()} cost you {rupees(value)}" for key, value in sorted(cost.items(), key=lambda item: -item[1])]
    return {"byEmotion": {key: round(value) for key, value in cost.items()},
            "text": f"This month, {', '.join(parts)}." if parts else "This month no losses were tagged with fear, greed or anger."}


def futures_day(index_key, day):
    start = dt.datetime.combine(day, dt.time.min)
    return list(MarketSnapshot.objects.filter(index_key=index_key, contract_month="current", instrument_type="FUT",
                                              bucket_time__gte=start, bucket_time__lt=start + dt.timedelta(days=1)).order_by("bucket_time"))


def nearest_expiry_recorded(index_key, day):
    start = dt.datetime.combine(day, dt.time.min)
    return (OptionOISnapshot.objects.filter(index_key=index_key, bucket_time__gte=start, bucket_time__lt=start + dt.timedelta(days=1), expiry__gte=day)
            .order_by("expiry").values_list("expiry", flat=True).first())


def epoch(naive_ist):
    return int(naive_ist.replace(tzinfo=MARKET_TZ).timestamp())


def day_alerts(day, index_key=None):
    start = dt.datetime.combine(day, dt.time.min)
    alerts = Alert.objects.filter(created_at__gte=start, created_at__lt=start + dt.timedelta(days=1)).order_by("created_at")
    return alerts.filter(index_key=index_key) if index_key else alerts


def replay(day):
    indexes = {}
    for key in ("nifty", "banknifty", "sensex"):
        rows = futures_day(key, day)
        expiry = nearest_expiry_recorded(key, day)
        oi = trend_payload(key, expiry, 3, 7, day=day)["series"] if expiry else []
        indexes[key] = {"prices": [{"time": epoch(row.bucket_time.replace(tzinfo=None)), "price": row.index_level, "netLots": row.net_lots} for row in rows],
                        "oi": [{"time": point["time"], "diff": point["diff"], "callOiChange": point["callOiChange"], "putOiChange": point["putOiChange"]} for point in oi]}
    from .alerts import alert_payload
    return {"date": day.isoformat(), "indexes": indexes, "alerts": [alert_payload(alert) for alert in day_alerts(day)]}


def available_days(limit=30):
    days = MarketSnapshot.objects.filter(contract_month="current").dates("bucket_time", "day", order="DESC")[:limit]
    return [day.isoformat() for day in days]


REPORT_LOCKED = "Live: report comes after market close"


def report_locked(day, now):
    """B6: a day's report opens only after that day's official close (the cash close, IST, from the market calendar)."""
    from .market_calendar import equity_session
    if day > now.date():
        return True
    session = equity_session(day)
    return bool(day == now.date() and session and now.time() < session[1])


def official_day(index_key, day):
    """B6: the official spot values of the day (B4's DailyLevel, saved from the exchange day candle after the close)."""
    from .models import DailyLevel
    from .price_store import spot_name
    return DailyLevel.objects.filter(instrument=spot_name(index_key), date=day).first()


def expiry_report(user, index_key, day, now=None):
    now = now or dt.datetime.now(MARKET_TZ)
    if report_locked(day, now):
        return {"date": day.isoformat(), "index": index_key, "locked": True, "text": REPORT_LOCKED}
    official = official_day(index_key, day)
    # A6: the user's own plain-fact alerts that day; no right or wrong marks.
    alerts = PriceAlertEvent.objects.filter(user=user, day=day, key__contains=f":{index_key}:").count()
    trades = [trade for trade in trades_on(user, day) if trade.index_key == index_key]
    result = {"date": day.isoformat(), "index": index_key, "locked": False}
    if official:
        moved = f"moved between {official.low:,.2f} and {official.high:,.2f}, closed at {official.close:,.2f}."
        result["market"] = {"open": official.open, "high": official.high, "low": official.low, "close": official.close, "source": sources.public(official.source),
                            "text": (f"Opened at {official.open:,.2f}, {moved}" if official.open is not None else moved[0].upper() + moved[1:])}
    result["alerts"] = {"count": alerts, "text": f"{alerts} alert{'s' if alerts != 1 else ''} sent to you that day." if alerts else "No alerts that day."}
    done = closed(trades)
    pnl = sum(trade.pnl for trade in done)
    kept = sum(followed_plan(trade) for trade in done)
    result["you"] = {"trades": len(trades), "pnl": round(pnl), "followedPlan": kept,
                     "text": (f"You made {len(trades)} trade{'s' if len(trades) != 1 else ''} and {'made' if pnl >= 0 else 'lost'} {rupees(pnl)}. "
                              f"You followed the plan in {kept} of {len(done)}.") if trades else "You did not trade this index that day."}
    return result


def trade_payload(trade):
    return {"id": trade.id, "openedAt": epoch_of(trade.opened_at), "closedAt": epoch_of(trade.closed_at) if trade.closed_at else None,
            "practice": trade.practice, "index": trade.index_key, "symbol": trade.symbol, "instrument": trade.instrument,
            "strike": trade.strike, "expiry": trade.expiry.isoformat() if trade.expiry else None, "side": trade.side,
            "lots": trade.lots, "lotSize": trade.lot_size, "entry": trade.entry, "stop": trade.stop, "exit": trade.exit,
            "pnl": trade.pnl, "emotion": trade.emotion, "lightAtEntry": trade.light_at_entry,
            "checklistReady": trade.checklist_ready, "followedPlan": followed_plan(trade) if trade.exit is not None else None, "note": trade.note}
