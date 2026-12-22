// Footprint candles: estimated buy and sell volume at each price inside a candle (backend/footprint.py).
export const FOOTPRINT_INDICES = [["nifty", "NIFTY"], ["banknifty", "BANKNIFTY"], ["sensex", "SENSEX"]];
export const FOOTPRINT_SIZES = [[1, "1m"], [3, "3m"], [5, "5m"], [15, "15m"], [30, "30m"], [60, "1h"]];
export const footprintOn = (index, switches) => (index === "sensex" ? switches.bse : switches.nseFno);

const PREFS_KEY = "samatryx-footprint";
const DEFAULTS = { index: "nifty", interval: 5 };

export function makeFootprintApi(request) {
  return {
    load: async ({ index, interval, row, day }, signal) => {
      const query = new URLSearchParams({ index, interval, ...(row ? { row } : {}), ...(day ? { day } : {}) });
      const result = await request(`footprint/?${query}`, "GET", null, true, false, true, signal);
      if (result?.type !== "success") throw new Error(result?.message || "Footprint candles are not available right now.");
      return result;
    },
  };
}

export function readFootprintPrefs() {
  try {
    const saved = JSON.parse(localStorage.getItem(PREFS_KEY)) || {};
    return {
      index: FOOTPRINT_INDICES.some(([key]) => key === saved.index) ? saved.index : DEFAULTS.index,
      interval: FOOTPRINT_SIZES.some(([size]) => size === saved.interval) ? saved.interval : DEFAULTS.interval,
    };
  } catch { return DEFAULTS; }
}
export const saveFootprintPrefs = prefs => { try { localStorage.setItem(PREFS_KEY, JSON.stringify(prefs)); } catch { /* storage unavailable */ } };

/** Quantity in few characters: 607, 8.2K, 1.17L, 2.68Cr. `places` is for the big totals (149.79K). */
export function volumeText(value, places = 1) {
  if (!Number.isFinite(value)) return "--";
  const size = Math.abs(value);
  // The limits sit where rounding would otherwise show 100.0K or 100.00L.
  const [unit, mark, digits] = size >= 99.995e5 ? [1e7, "Cr", 2] : size >= 99.95e3 && !(places === 2 && size < 99.995e3) ? [1e5, "L", 2]
    : size >= 1000 ? [1e3, "K", places] : [1, "", 0];
  return `${value < 0 ? "−" : ""}${(size / unit).toFixed(digits)}${mark}`;
}
export const signedVolume = (value, places = 1) => `${value > 0 ? "+" : ""}${volumeText(value, places)}`;

/** How strongly a cell is coloured, 0 (nothing traded) to 5 (the busiest of the candle). */
export function strength(value, busiest) {
  if (!(value > 0) || !(busiest > 0)) return 0;
  const share = value / busiest;
  return share > 0.8 ? 5 : share > 0.5 ? 4 : share > 0.3 ? 3 : share > 0.12 ? 2 : 1;
}
export const busiestCell = candle => candle.rows.reduce((most, [, sell, buy]) => Math.max(most, sell, buy), 0);

/** The candles on screen: `count` of them ending `back` candles before the latest. */
export function candleWindow(candles, count, back = 0) {
  const end = Math.max(Math.min(count, candles.length), candles.length - Math.max(0, back));
  return candles.slice(Math.max(0, end - count), end);
}

/** The price rows shared by the candles on screen: {top: price of the highest row, count}. */
export function rowSpan(candles, row) {
  if (!candles.length) return { top: 0, count: 0 };
  const top = Math.max(...candles.map(candle => candle.rows[0][0]));
  const bottom = Math.min(...candles.map(candle => candle.rows[candle.rows.length - 1][0]));
  return { top, count: Math.round((top - bottom) / row) + 1 };
}
/** Rows from the top edge of the highest row down to a price (a fraction inside a row). */
export const rowsDown = (price, top, row) => (top + row - price) / row;

export const candleClock = seconds => new Date(seconds * 1000).toLocaleTimeString("en-GB", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit" });
export const priceText = (value, places = 0) => Number.isFinite(value) ? value.toLocaleString("en-IN", { minimumFractionDigits: places, maximumFractionDigits: places }) : "--";
