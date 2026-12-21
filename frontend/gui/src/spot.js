// B1: every page shows an index spot the same way, from the server's shared price store: the price and its IST time.
const PRICE = new Intl.NumberFormat("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export const spotPrice = spot => (spot && Number.isFinite(spot.price) ? PRICE.format(spot.price) : "--");
export const spotTime = spot => (spot && spot.clock ? `${spot.clock} IST` : "");
export const spotText = (label, spot) => (spot && Number.isFinite(spot.price) ? `${label} ${spotPrice(spot)} · ${spotTime(spot)}` : "");

// B2: futures are never named as the index. "NIFTY26DECFUT" -> "NIFTY FUT DEC" (other names are returned unchanged).
export const futuresLabel = symbol => {
  const match = /^([A-Z&-]+?)\d{2}([A-Z]{3})FUT$/.exec(symbol || "");
  return match ? `${match[1]} FUT ${match[2]}` : symbol || "";
};
