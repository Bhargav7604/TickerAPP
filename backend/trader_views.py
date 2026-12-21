"""Trader desk API: money guard, checklist, journal, coach, alerts report card, replay, expiry report and mentor sharing."""
import datetime as dt
import json
import secrets

from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_http_methods

from . import coach, daily_limit, trade_cost
from . import price_alerts, switches
from .decision import decision_payload, india_vix
from .equity import broker, catalogue
from .market_contracts import CONTRACT_NAMES, MARKET_TZ, get_master_contract, resolve_contracts
from .models import Alert, CheckIn, PriceAlertEvent, PriceAlertRule, Trade, TraderProfile
from .oi_analysis import atm_strike, chain_payload, years_to_expiry
from .risk import (break_even_odds, expiry_close_level, option_cost, position_size, protect_profit,
                   seller_alarm, stock_expiry_warning, what_if)
from .views import protected
from .dates import date_text

INSTRUMENTS = ("FUT", "CE", "PE")
OWN_STOP = "Enter your own stop price"  # A4: the stop is always the user's own; the app never suggests one.
SIDES = ("buy", "sell")


def user_or_error(request):
    auth = protected(request)
    return (None, auth) if isinstance(auth, JsonResponse) else (auth[1], None)


def error(message, status=400):
    return JsonResponse({"type": "error", "message": message}, status=status)


def now_ist():
    return dt.datetime.now(MARKET_TZ)


def body(request):
    try:
        return json.loads(request.body or "{}")
    except ValueError:
        raise ValueError("Invalid request.")


def number(data, key, required=False, minimum=None):
    value = data.get(key)
    if value in (None, ""):
        if required:
            raise ValueError(f"{key} is required.")
        return None
    try:
        value = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{key} must be a number.")
    if minimum is not None and value < minimum:
        raise ValueError(f"{key} must be at least {minimum:g}.")
    return value


PRACTICE_OFF = "Practice mode is switched off."


def practicing(profile):
    """Practice money counts only while the practice switch is on (A2)."""
    return coach.practice_on() and profile.practice_mode


def profile_payload(profile):
    payload = {"capital": profile.capital, "riskPct": profile.risk_per_trade_pct, "monthlyLossLimit": profile.monthly_loss_limit,
               "brokerage": profile.brokerage_per_order, "language": profile.language, "telegramLinked": bool(profile.telegram_chat_id), "mentorLink": profile.mentor_token or None}
    if coach.practice_on():
        payload.update(practiceMode=profile.practice_mode, practiceBalance=round(profile.practice_balance, 2))
    return payload


def card_for(payload, index_key):
    return next((card for card in payload["cards"] if card["key"] == index_key), None)


def contract_row(symbol):
    frame = get_master_contract()
    rows = frame[frame["tradingsymbol"].eq(symbol) & frame["instrument_type"].isin(INSTRUMENTS)]
    return rows.iloc[0] if not rows.empty else None


def own_stop(data):
    try:
        stop = number(data, "stop", minimum=0.05)
    except ValueError:
        raise ValueError(OWN_STOP)
    if stop is None:
        raise ValueError(OWN_STOP)
    return stop


def describe(data):
    """Validate a proposed trade and fill lot size, symbol and expiry from the instrument catalogue."""
    instrument, side = data.get("instrument", "FUT"), data.get("side", "buy")
    if instrument not in INSTRUMENTS or side not in SIDES:
        raise ValueError("Choose futures, a call or a put, and buy or sell.")
    trade = {"instrument": instrument, "side": side, "lots": int(number(data, "lots", minimum=1) or 1),
             "entry": number(data, "entry", minimum=0.05), "stop": own_stop(data),
             "strike": number(data, "strike"), "symbol": str(data.get("symbol") or "").strip().upper(),
             "index_key": data.get("index", "") if data.get("index") in CONTRACT_NAMES else "", "emotion": data.get("emotion", "calm")}
    if trade["emotion"] not in dict(Trade.EMOTIONS):
        trade["emotion"] = "calm"
    try:
        trade["expiry"] = dt.date.fromisoformat(data["expiry"]) if data.get("expiry") else None
    except ValueError:
        raise ValueError("Select a valid expiry.")
    if instrument == "FUT" and trade["index_key"] and not trade["symbol"]:
        # Index futures are monthly; the option expiry picked in the form does not apply to them.
        trade["symbol"] = (resolve_contracts("current").get(trade["index_key"]) or {}).get("symbol", "")
    row = contract_row(trade["symbol"]) if trade["symbol"] else None
    if row is None and trade["index_key"] and trade["expiry"]:
        frame = catalogue(index_options=True)
        match = frame[frame["name"].eq(CONTRACT_NAMES[trade["index_key"]]) & frame["expiry"].dt.date.eq(trade["expiry"])
                      & frame["instrument_type"].eq(instrument)]
        if instrument != "FUT":
            match = match[match["strike"].astype(float).eq(trade["strike"] or -1)]
        row = match.iloc[0] if not match.empty else None
    if row is not None:
        trade["symbol"], trade["lot_size"] = row["tradingsymbol"], int(row["lot_size"])
        trade["expiry"] = row["expiry"].date()
        if instrument != "FUT":
            trade["strike"] = float(row["strike"])
        if row["name"] in CONTRACT_NAMES.values():
            trade["index_key"] = next(key for key, name in CONTRACT_NAMES.items() if name == row["name"])
    else:
        trade["lot_size"] = int(number(data, "lotSize", minimum=1) or 0)
        if not trade["symbol"] or not trade["lot_size"]:
            raise ValueError("Pick a contract, or enter its symbol and lot size.")
    if instrument != "FUT" and not trade["strike"]:
        raise ValueError("Enter the option strike.")
    return trade


def market_inputs(trade):
    """Spot, years to expiry, IV and latest premium for an index option from the recorded/live chain."""
    if not trade["index_key"] or not trade["expiry"]:
        return None, None, None, None, None
    chain = chain_payload(trade["index_key"], trade["expiry"])
    spot = chain.get("underlying")
    years = years_to_expiry(trade["expiry"], now_ist().replace(tzinfo=None))
    row = next((row for row in chain.get("rows", []) if row["strike"] == trade.get("strike")), None)
    side = row and row.get("call" if trade["instrument"] == "CE" else "put")
    return chain, spot, years, side and side.get("iv"), side and side.get("ltp")


def broker_margin(trade):
    client, _ = broker()
    if not client or not trade["symbol"]:
        return None
    try:
        exchange = "BFO" if trade["index_key"] == "sensex" else "NFO"
        result = client.order_margins([{"exchange": exchange, "tradingsymbol": trade["symbol"], "transaction_type": "SELL",
                                        "variety": "regular", "product": "NRML", "order_type": "MARKET",
                                        "quantity": trade["lots"] * trade["lot_size"]}])
        return float(result[0]["total"])
    except Exception:
        return None


def plan_for(user, profile, trade, payload, now):
    card = card_for(payload, trade["index_key"]) if trade["index_key"] else None
    practice = practicing(profile)
    chain, spot, years, iv, ltp = market_inputs(trade)
    if trade["entry"] is None:
        trade["entry"] = ltp if trade["instrument"] != "FUT" else (card and card["futures"]["price"])   # B2: futures, not spot
    if trade["entry"] is None:
        raise ValueError("Enter the price you plan to trade at.")
    result = {"trade": {key: (value.isoformat() if isinstance(value, dt.date) else value) for key, value in trade.items()}}
    stop = trade["stop"]
    # With practice off there is no licence ladder, so no lot cap from it.
    level = coach.licence(user, profile, now)["level"] if coach.practice_on() else 2
    capital = profile.practice_balance if practice else profile.capital
    result["sizing"] = {**position_size(capital, profile.risk_per_trade_pct, trade["entry"], stop, trade["lot_size"],
                                        2 if practice else level, trade["lots"]), "stop": stop}
    # A5: the check tests only the user's own limits; no market verdict, no coach warnings, no lottery line.
    result["checklist"] = coach.checklist(user, profile, result["sizing"], now, practice)
    # D1: planned loss at stop, estimated charges, total and points to cover charges, before Save is possible.
    result["cost"] = trade_cost.true_cost({**trade, "stop": stop}, profile.brokerage_per_order, now.date())
    result["whatIf"] = what_if(trade, spot, years, iv)
    label = card["label"] if card else trade["symbol"]
    if trade["instrument"] != "FUT":
        when = "3:30 pm today" if trade["expiry"] == now.date() else f"expiry on {date_text(trade['expiry'])}"
        if trade["side"] == "buy":
            result["breakEven"] = break_even_odds(spot, trade["strike"], trade["entry"], trade["instrument"], years, iv, label, when)
        else:
            result["sellerAlarm"] = seller_alarm(spot or trade["strike"], trade["strike"], trade["instrument"], trade["entry"], trade["lots"],
                                                 trade["lot_size"], years, iv, label, broker_margin(trade))
        option_row = next((row for row in (chain or {}).get("rows", []) if row["strike"] == trade["strike"]), None)
        side = option_row and option_row.get("call" if trade["instrument"] == "CE" else "put")
        if side and side.get("decayPerHour"):
            result["timeLoss"] = f"This option loses about ₹{side['decayPerHour'] * trade['lots']:,.0f} every hour for your {trade['lots']} lot{'s' if trade['lots'] != 1 else ''}, even if the market doesn't move."
    warning = stock_expiry_warning(trade, spot or trade["entry"], now.date())
    if warning:
        result["stockExpiry"] = warning
    return result


def enforce(user, profile, trade, now):
    if practicing(profile):
        return None
    level = coach.licence(user, profile, now) if coach.practice_on() else {"realAllowed": True, "maxLots": None}
    if not level["realAllowed"]:
        return "Learner's licence: real trading unlocks after 20 disciplined practice trades. Use practice money for now."
    cool = coach.cooling_off(user, profile, now)
    if cool.get("active"):
        return cool["text"]
    if level["maxLots"] and trade["lots"] > level["maxLots"]:
        return "Small licence: one lot at a time until you complete 20 disciplined real trades."
    return None


@never_cache
@require_GET
def overview(request):
    user, failure = user_or_error(request)
    if failure:
        return failure
    now = now_ist()
    profile = coach.profile_for(user)
    payload = decision_payload(now)
    prices = {card["key"]: card["futures"]["price"] for card in payload["cards"]}   # open futures trades are valued at futures
    open_trades = []
    for trade in coach.user_trades(user).filter(exit__isnull=True)[:30]:
        item = coach.trade_payload(trade)
        current = None
        if trade.instrument == "FUT" and trade.index_key:
            current = prices.get(trade.index_key)
        elif trade.index_key and trade.expiry and trade.strike:
            row = next((row for row in chain_payload(trade.index_key, trade.expiry).get("rows", []) if row["strike"] == trade.strike), None)
            current = row and (row.get("call" if trade.instrument == "CE" else "put") or {}).get("ltp")
        item["current"] = current
        item["protect"] = protect_profit(trade.side, trade.entry, current, trade.lots, trade.lot_size) if current else None
        item["stockExpiry"] = stock_expiry_warning({"index_key": trade.index_key, "expiry": trade.expiry, "lots": trade.lots, "lot_size": trade.lot_size,
                                                    "instrument": trade.instrument, "side": trade.side, "strike": trade.strike, "symbol": trade.symbol},
                                                   current or trade.entry, now.date())
        open_trades.append(item)
    ok, mind_text, checkin = coach.mind_status(user, now)
    expiry_levels, atm_strikes = {}, {}
    for card in payload["cards"]:
        if card["expiry"]:
            chain = chain_payload(card["key"], dt.date.fromisoformat(card["expiry"]["date"]))
            expiry_levels[card["key"]] = expiry_close_level(chain.get("rows", []), chain.get("underlying"))
            # B12: the plan's strike box starts at the current ATM strike (nearest listed strike to spot).
            atm_strikes[card["key"]] = atm_strike([row["strike"] for row in chain.get("rows", [])], chain.get("underlying"))
    return JsonResponse({
        "type": "success", "profile": profile_payload(profile), "practice": coach.practice_on(),
        "licence": coach.licence(user, profile, now) if coach.practice_on() else None,
        "coolingOff": coach.cooling_off(user, profile, now), "checkin": {"done": bool(checkin), "ok": ok, "text": mind_text},
        "dangerTimes": coach.danger_times(user, now), "emotionCost": coach.emotion_cost(user, now), "lessons": coach.plan_lessons(user),
        "monthPnl": round(coach.month_real_pnl(user, now)), "dailyLimit": daily_limit.status(user, profile, now), "openTrades": open_trades,
        "recentTrades": [coach.trade_payload(trade) for trade in coach.user_trades(user).filter(exit__isnull=False)[:30]],
        "optionCost": option_cost(india_vix()), "expiryLevels": expiry_levels, "atmStrikes": atm_strikes,
        "cards": [{key: card[key] for key in ("key", "label", "price", "light", "expiry")} for card in payload["cards"]],
        "calendar": payload["calendar"], "disclaimer": payload["disclaimer"],
    })


@csrf_exempt
@require_http_methods(["POST"])
def update_profile(request):
    user, failure = user_or_error(request)
    if failure:
        return failure
    try:
        data, profile = body(request), coach.profile_for(user)
        if not coach.practice_on() and ("practiceMode" in data or data.get("resetPractice")):
            return error(PRACTICE_OFF, 403)
        for key, field, minimum in (("capital", "capital", 0), ("riskPct", "risk_per_trade_pct", 0.1), ("monthlyLossLimit", "monthly_loss_limit", 0),
                                    ("brokerage", "brokerage_per_order", 0)):
            value = number(data, key, minimum=minimum)
            if value is not None:
                setattr(profile, field, value)
        if profile.risk_per_trade_pct > 5:
            raise ValueError("Risking more than 5% of your money on one trade is not allowed.")
        if "practiceMode" in data:
            profile.practice_mode = bool(data["practiceMode"])
        if data.get("language") in dict(TraderProfile.LANGUAGES):
            profile.language = data["language"]
        if "telegramChatId" in data:
            profile.telegram_chat_id = str(data["telegramChatId"] or "").strip()[:40]
        if data.get("resetPractice"):
            profile.practice_balance = 100000
        profile.save()
        later = []
        if "dailyLossLimit" in data or "dailyTradeLimit" in data:
            loss_limit, trade_limit = number(data, "dailyLossLimit", minimum=0), number(data, "dailyTradeLimit", minimum=0)
            later = daily_limit.change_limits(profile, loss_limit, None if trade_limit is None else int(trade_limit), now_ist())
        return JsonResponse({"type": "success", "profile": profile_payload(profile),
                             "dailyLimit": daily_limit.status(user, profile, now_ist()), "looserLater": bool(later)})
    except ValueError as exc:
        return error(str(exc))


@csrf_exempt
@require_http_methods(["POST"])
def checkin(request):
    user, failure = user_or_error(request)
    if failure:
        return failure
    data, today = body(request), now_ist().date()
    CheckIn.objects.update_or_create(user=user, date=today, defaults={
        "slept_well": bool(data.get("sleptWell")), "upset": bool(data.get("upset")), "chasing_loss": bool(data.get("chasingLoss"))})
    ok, text, _ = coach.mind_status(user, now_ist())
    return JsonResponse({"type": "success", "ok": ok, "text": text})


@csrf_exempt
@require_http_methods(["POST"])
def plan(request):
    user, failure = user_or_error(request)
    if failure:
        return failure
    try:
        now = now_ist()
        profile = coach.profile_for(user)
        limit = daily_limit.status(user, profile, now)
        if limit["locked"]:
            return error(limit["message"], 403)   # D2: new plans wait until 09:00 on the next trading day
        trade = describe(body(request))
        return JsonResponse({"type": "success", **plan_for(user, profile, trade, decision_payload(now), now)})
    except ValueError as exc:
        return error(str(exc))


@csrf_exempt
@require_http_methods(["GET", "POST"])
def trades(request):
    user, failure = user_or_error(request)
    if failure:
        return failure
    if request.method == "GET":
        return JsonResponse({"type": "success", "trades": [coach.trade_payload(trade) for trade in coach.user_trades(user)[:100]]})
    try:
        now = now_ist()
        profile = coach.profile_for(user)
        limit = daily_limit.status(user, profile, now)
        if limit["locked"]:
            return error(limit["message"], 403)
        trade = describe(body(request))
        blocked = enforce(user, profile, trade, now)
        if blocked:
            return error(blocked, 403)
        payload = decision_payload(now)
        planned = plan_for(user, profile, dict(trade), payload, now)
        card = card_for(payload, trade["index_key"]) if trade["index_key"] else None
        record = Trade.objects.create(
            user=user, opened_at=coach.naive(now), practice=practicing(profile), index_key=trade["index_key"], symbol=trade["symbol"], instrument=trade["instrument"],
            strike=trade["strike"], expiry=trade["expiry"], side=trade["side"], lots=trade["lots"], lot_size=trade["lot_size"],
            entry=planned["trade"]["entry"], stop=planned["sizing"]["stop"], emotion=trade["emotion"],
            light_at_entry=card["light"]["color"] if card else "", checklist_ready=planned["checklist"]["withinLimits"],
            alert=Alert.objects.filter(index_key=trade["index_key"], created_at__gte=coach.naive(now) - dt.timedelta(minutes=30)).first() if trade["index_key"] else None,
            note=str(body(request).get("note", ""))[:240])
        return JsonResponse({"type": "success", "trade": coach.trade_payload(record), "warnings": coach.coach_warnings(user, trade, now),
                             "dailyLimit": daily_limit.status(user, profile, now)})
    except ValueError as exc:
        return error(str(exc))


@csrf_exempt
@require_http_methods(["POST"])
def close_trade(request, trade_id):
    user, failure = user_or_error(request)
    if failure:
        return failure
    trade = coach.user_trades(user).filter(pk=trade_id, exit__isnull=True).first()
    if not trade:
        return error("Open trade not found.", 404)
    try:
        trade.exit = number(body(request), "exit", required=True, minimum=0)
    except ValueError as exc:
        return error(str(exc))
    trade.closed_at = coach.naive(now_ist())
    trade.save(update_fields=["exit", "closed_at"])
    if trade.practice:
        profile = coach.profile_for(user)
        profile.practice_balance += trade.pnl
        profile.save(update_fields=["practice_balance"])
    lesson = next((item for item in coach.plan_lessons(user)["lessons"] if item["tradeId"] == trade.id), None)
    # D2: exits stay open while locked; a loss that reaches the limit locks new plans from here.
    limit = daily_limit.status(user, coach.profile_for(user), now_ist())
    return JsonResponse({"type": "success", "trade": coach.trade_payload(trade), "lesson": lesson, "dailyLimit": limit})


def alerts_reply(user):
    rules = PriceAlertRule.objects.filter(user=user)
    events = PriceAlertEvent.objects.filter(user=user)[:100]
    linked = bool(TraderProfile.objects.filter(user=user).exclude(telegram_chat_id="").exists())
    return JsonResponse({"type": "success", "rules": [price_alerts.rule_payload(rule) for rule in rules],
                         "alerts": [price_alerts.event_payload(event) for event in events], "email": user.alert_email, "telegram": linked,
                         "indexes": [[key, price_alerts.OPTION_INDEXES[key]] for key in price_alerts.ALERT_INDEXES if switches.index_on(key)]})


@csrf_exempt
@never_cache
@require_http_methods(["GET", "POST"])
def alerts(request):
    """A6: the user's own plain-fact alerts (yesterday's high or low, price levels, straddle levels) and what was sent.
    No right or wrong marks, accuracy or report card; the old swing alert log stays in admin."""
    user, failure = user_or_error(request)
    if failure:
        return failure
    if request.method == "POST":
        try:
            data = body(request)
            if data.get("remove"):
                PriceAlertRule.objects.filter(user=user, id=int(data["remove"])).delete()
                return alerts_reply(user)
            kind, index_key, level = price_alerts.parse_rule(data)
        except (TypeError, ValueError) as exc:
            return error(str(exc))
        if PriceAlertRule.objects.filter(user=user).count() >= price_alerts.MAX_RULES:
            return error(f"Up to {price_alerts.MAX_RULES} alerts. Remove one first.")
        PriceAlertRule.objects.get_or_create(user=user, kind=kind, index_key=index_key, level=level)
    return alerts_reply(user)


@never_cache
@require_GET
def replay_day(request):
    user, failure = user_or_error(request)
    if failure:
        return failure
    if not coach.practice_on():
        return error(PRACTICE_OFF, 403)
    days = coach.available_days()
    try:
        day = dt.date.fromisoformat(request.GET.get("date") or (days[0] if days else now_ist().date().isoformat()))
    except ValueError:
        return error("Select a valid date.")
    return JsonResponse({"type": "success", "days": days, **coach.replay(day)})


@never_cache
@require_GET
def expiry_report(request):
    user, failure = user_or_error(request)
    if failure:
        return failure
    index_key = request.GET.get("index", "nifty")
    if index_key not in CONTRACT_NAMES:
        return error("Select NIFTY, BANKNIFTY or SENSEX.")
    try:
        day = dt.date.fromisoformat(request.GET.get("date") or now_ist().date().isoformat())
    except ValueError:
        return error("Select a valid date.")
    return JsonResponse({"type": "success", **coach.expiry_report(user, index_key, day, now_ist())})


@csrf_exempt
@require_http_methods(["POST"])
def mentor_link(request):
    user, failure = user_or_error(request)
    if failure:
        return failure
    profile = coach.profile_for(user)
    profile.mentor_token = "" if body(request).get("revoke") else secrets.token_urlsafe(24)
    profile.save(update_fields=["mentor_token"])
    return JsonResponse({"type": "success", "mentorLink": profile.mentor_token or None})


@never_cache
@require_GET
def mentor_view(request, token):
    """Read-only view a trader shares with their mentor. Anyone holding the link can read it until it is revoked."""
    profile = TraderProfile.objects.filter(mentor_token=token).exclude(mentor_token="").select_related("user").first()
    if not profile or len(token) < 20:
        return error("This mentor link is not valid or was turned off.", 404)
    user, now = profile.user, now_ist()
    count, pct = coach.discipline(coach.user_trades(user))
    return JsonResponse({"type": "success", "trader": user.username[:2] + "***",
                         "licence": coach.licence(user, profile, now) if coach.practice_on() else None,
                         "discipline": {"trades": count, "followedPct": pct}, "emotionCost": coach.emotion_cost(user, now),
                         "lessons": coach.plan_lessons(user), "dangerTimes": coach.danger_times(user, now),
                         "trades": [coach.trade_payload(trade) for trade in coach.user_trades(user)[:60]]})
