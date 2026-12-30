"""Feature switches (instructions v1.0, A1, A2, A6): read the admin row, with safe defaults when it is missing."""
from django.core.cache import cache

DEFAULTS = {"nse_shares": True, "nse_fno": True, "bse": True, "mcx": True, "global_prices": True,
            "practice_mode": False, "swing_alerts": False, "signup": False, "payments": False,
            "index_desk": False}
CACHE_KEY = "feature-switches-v1"
CACHE_SECONDS = 5
# Kite exchange codes and the switch that covers each. NSE currency and commodity derivatives (CDS, NCO) count as NSE F&O,
# BSE currency (BCD) as BSE, and GLOBAL indices as global prices. Anything else is off.
EXCHANGE_SWITCH = {"NSE": "nse_shares", "NFO": "nse_fno", "CDS": "nse_fno", "NCO": "nse_fno", "BSE": "bse", "BFO": "bse", "BCD": "bse",
                   "MCX": "mcx", "GLOBAL": "global_prices"}
# Index keys used across the app and the exchange that lists each.
BSE_INDEXES = {"sensex", "bankex"}


def current():
    values = cache.get(CACHE_KEY)
    if values is None:
        from .models import FeatureSwitches
        row = FeatureSwitches.objects.order_by("id").first()
        values = {name: bool(getattr(row, name)) for name in DEFAULTS} if row else dict(DEFAULTS)
        cache.set(CACHE_KEY, values, CACHE_SECONDS)
    return values


def is_on(name):
    return bool(current().get(name, DEFAULTS[name]))


def clear():
    cache.delete(CACHE_KEY)


def exchange_on(exchange):
    name = EXCHANGE_SWITCH.get(str(exchange or "").upper())
    return bool(name) and is_on(name)


def instrument_on(instrument):
    """'NFO:NIFTY26DECFUT' style names; a bare name without an exchange is NSE."""
    text = str(instrument)
    return exchange_on(text.split(":", 1)[0] if ":" in text else "NSE")


def index_on(index_key):
    return is_on("bse") if str(index_key).lower() in BSE_INDEXES else is_on("nse_shares") or is_on("nse_fno")


def public():
    """What the browser needs to hide switched-off screens."""
    values = current()
    return {"nseShares": values["nse_shares"], "nseFno": values["nse_fno"], "bse": values["bse"], "mcx": values["mcx"],
            "globalPrices": values["global_prices"], "practice": values["practice_mode"], "swingAlerts": values["swing_alerts"],
            "signup": values["signup"], "payments": values["payments"], "indexDesk": values["index_desk"]}
