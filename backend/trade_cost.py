"""Instructions v1.0, D1: the true cost of a planned trade, shown before it can be saved.

Quantity = lots x lot size; planned loss at stop = |entry - stop| x quantity; total = planned loss + estimated charges;
points to cover charges = estimated charges / quantity. Charges use the B10 rate table (ChargeRate) in force on the day,
for a round trip at the entry and the stop, plus the user's own brokerage per order.
"""
from .charges import rates_in_force

ESTIMATE = "Estimate. Price may jump past your stop."
SELLER_NOTE = "Loss can be much larger than planned."
NO_RATES = "Charges are not available: the charge rates for this market are not set up yet."
BSE_INDICES = ("sensex", "bankex")


def segment_of(instrument):
    return "fut" if instrument == "FUT" else "opt"


def exchange_of(index_key):
    return "BSE" if index_key in BSE_INDICES else "NSE"


def round_trip_charges(buy, sell, quantity, rates, brokerage):
    """Charges for buying `quantity` at `buy` and selling at `sell`, with rates as percentages (SEBI: rupees per crore)."""
    bought, sold = buy * quantity, sell * quantity
    turnover = bought + sold
    brokerage_total = brokerage * 2
    stt = bought * rates["sttBuy"] / 100 + sold * rates["sttSell"] / 100
    exchange = turnover * rates["exch"] / 100
    sebi = turnover * rates["sebi"] / 1e7
    stamp = bought * rates["stamp"] / 100
    gst = (brokerage_total + exchange + sebi) * rates["gst"] / 100
    return round(brokerage_total + stt + exchange + sebi + stamp + gst, 2)


def estimate_charges(side, instrument, index_key, quantity, open_price, close_price, brokerage, day):
    """Charges for opening at `open_price` and closing at `close_price`, or None when the rates are not set up."""
    rates = rates_in_force(day, exchange_of(index_key)).get(segment_of(instrument))
    if not rates:
        return None
    buy, sell = (open_price, close_price) if side == "buy" else (close_price, open_price)
    return round_trip_charges(buy, sell, quantity, rates["rates"], brokerage or 0)


def summary(side, instrument, lots, lot_size, entry, stop, charges):
    """The D1 results in the order the instructions give them."""
    quantity = lots * lot_size
    planned = round(abs(entry - stop) * quantity, 2)
    result = {"quantity": quantity, "plannedLoss": planned, "charges": charges,
              "total": None if charges is None else round(planned + charges, 2),
              "points": None if charges is None or not quantity else round(charges / quantity, 2),
              "estimate": ESTIMATE}
    if charges is None:
        result["chargesNote"] = NO_RATES
    if instrument != "FUT":
        if side == "buy":
            result["premiumAtRisk"] = round(entry * quantity, 2)   # shown as "plus charges"
        else:
            result["sellerNote"] = SELLER_NOTE
    return result


def true_cost(trade, brokerage, day):
    charges = estimate_charges(trade["side"], trade["instrument"], trade.get("index_key", ""), trade["lots"] * trade["lot_size"],
                               trade["entry"], trade["stop"], brokerage, day)
    return summary(trade["side"], trade["instrument"], trade["lots"], trade["lot_size"], trade["entry"], trade["stop"], charges)
