"""Instructions v1.0, B10: the charge rates in force, from the ChargeRate admin table only (no rates in code)."""
import datetime as dt

from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from .market_contracts import MARKET_TZ
from .views import protected

FIELDS = {"stt_buy": "sttBuy", "stt_sell": "sttSell", "exchange": "exch", "stamp": "stamp", "sebi": "sebi", "gst": "gst"}


def rates_in_force(day, exchange="NSE"):
    """{segment: {"name", "rates": {field: number}, "sources": [...]}} using, for each charge, the latest row starting on or
    before `day`. A segment missing any charge is left out, so the calculator never runs on a partial set."""
    from .models import ChargeRate
    names = dict(ChargeRate.SEGMENTS)
    labels = dict(ChargeRate.CHARGES)
    chosen = {}
    for row in ChargeRate.objects.filter(exchange=exchange, start_date__lte=day).order_by("segment", "charge", "-start_date"):
        chosen.setdefault((row.segment, row.charge), row)
    result = {}
    for segment, name in ChargeRate.SEGMENTS:
        rows = [chosen.get((segment, charge)) for charge in FIELDS]
        if not all(rows):
            continue
        result[segment] = {
            "name": name,
            "rates": {FIELDS[row.charge]: float(row.rate) for row in rows},
            "sources": [{"charge": labels[row.charge], "rate": float(row.rate), "basis": row.basis, "from": row.start_date.isoformat(),
                         "source": row.source_url, "note": row.note} for row in rows],
        }
    return result


@never_cache
@require_GET
def charge_rates(request):
    auth = protected(request)
    if isinstance(auth, JsonResponse):
        return auth
    today = dt.datetime.now(MARKET_TZ).date()
    segments = rates_in_force(today)
    if not segments:
        return JsonResponse({"type": "error", "message": "Charge rates are not set up yet. Add them in admin under Charge rates."}, status=503)
    return JsonResponse({"type": "success", "asOf": today.isoformat(), "exchange": "NSE", "segments": segments})
