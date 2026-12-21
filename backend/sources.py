"""Source names shown on screens. Instructions v1.0, A1: customers never see the broker's name, so every card says
"Exchange feed" until the licensed supplier is chosen; `public()` also cleans names saved before this change."""
import re

SUPPLIER = "Exchange feed"
STREAM = f"{SUPPLIER} (stream)"
QUOTE = f"{SUPPLIER} (quote)"
OI = f"{SUPPLIER} (quote, every 3 minutes)"
COMMODITY = f"{SUPPLIER} (MCX quote, every 5 minutes)"
CANDLES = f"{SUPPLIER} (5-minute candles)"
DAY_CANDLE = f"{SUPPLIER} (day candle)"

_BROKER = re.compile(r"Zerodha(?:'s)?(?: Kite Connect| Kite)?|Kite Connect", re.IGNORECASE)


def public(text):
    """A saved source name as a page shows it."""
    return _BROKER.sub(SUPPLIER, text) if isinstance(text, str) else text
