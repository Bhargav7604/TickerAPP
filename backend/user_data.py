"""Instructions v1.0, C3: watchlists and settings saved to the user's account (limits and trades are already on the server).

The browser sends the values it keeps under these names; on another device it gets them back after sign-in. The first sign-in
after this change copies the old browser watchlist once ("migrated").
"""
import json

from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .views import protected

KEYS = {
    # watchlists
    "watchlist", "equity-lists", "index-options-lists",
    # settings
    "theme", "market", "index-stocks", "index-stocks-view", "dashboard-order", "dashboard-intervals", "oi-change-window",
    "oi-strike-range", "board-filter", "breadth-chart", "chart-type", "scanner", "market-layout", "straddle-chart",
    "guide-seen",
}
MIGRATED = "migrated"
MAX_BYTES = 64 * 1024


@csrf_exempt
@never_cache
@require_http_methods(["GET", "POST"])
def my_saved_data(request):
    from .models import UserData
    auth = protected(request)
    if isinstance(auth, JsonResponse):
        return auth
    user = auth[1]
    if request.method == "POST":
        try:
            values = json.loads(request.body or "{}")
        except ValueError:
            return JsonResponse({"type": "error", "message": "Invalid request."}, status=400)
        if not isinstance(values, dict):
            return JsonResponse({"type": "error", "message": "Invalid request."}, status=400)
        for key, value in values.items():
            if key not in KEYS and key != MIGRATED:
                continue
            if len(json.dumps(value)) > MAX_BYTES:
                return JsonResponse({"type": "error", "message": f"{key} is too large to save."}, status=400)
            UserData.objects.update_or_create(user=user, key=key, defaults={"value": value})
    rows = {row.key: row.value for row in UserData.objects.filter(user=user)}
    return JsonResponse({"type": "success", "migrated": bool(rows.pop(MIGRATED, False)), "data": rows})
