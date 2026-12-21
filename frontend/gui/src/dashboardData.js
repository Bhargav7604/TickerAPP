export const DASHBOARD_CHARTS = [
  { id: "dow", label: "Dow Futures", source: "tradingview" },
  { id: "nifty-fut", label: "Nifty 50 Futures" },
  { id: "banknifty", label: "Bank Nifty" },
  { id: "india-vix", label: "India VIX" },
  { id: "crude-oil", label: "Crude Oil" },
  { id: "usd-inr", label: "USD / INR", precision: 4 },
];
export const DEFAULT_ORDER = DASHBOARD_CHARTS.map(chart => chart.id);
// A1: the Dow chart is a global price (TradingView) and crude oil is MCX; each leaves with its switch.
export const chartOn = (id, switches) => (id === "dow" ? switches.globalPrices : id === "crude-oil" ? switches.mcx : true);
/** The Dow chart: TradingView's embed. Full screen it also gets TradingView's drawing tools and date ranges. */
export const dowSrc = (theme, full = false) => "https://s.tradingview.com/widgetembed/?" + new URLSearchParams({
  symbol: "CAPITALCOM:US30", interval: "5", theme, style: "1", locale: "en", timezone: "Asia/Kolkata",
  hidesidetoolbar: full ? "0" : "1", symboledit: "0", saveimage: full ? "1" : "0", withdateranges: full ? "1" : "0",
});
export const CANDLE_SIZES = [["minute", "1m"], ["5minute", "5m"], ["15minute", "15m"], ["60minute", "1h"], ["day", "1D"]];
const ORDER_KEY = "samatryx-dashboard-order";
const SIZES_KEY = "samatryx-dashboard-intervals";

export function makeDashboardApi(request) {
  async function get(route, signal) {
    const result = await request(route, "GET", null, true, false, true, signal);
    if (result?.type !== "success") throw new Error(result?.message || "Live prices are unavailable right now.");
    return result;
  }
  return {
    quotes: signal => get("dashboard/quotes/", signal),
    candles: (id, interval, signal) => get(`dashboard/candles/?${new URLSearchParams({ id, interval })}`, signal),
  };
}

/** Saved order, with unknown charts dropped and any new chart added at the end. */
export function readOrder() {
  let saved = [];
  try { saved = JSON.parse(localStorage.getItem(ORDER_KEY)) || []; } catch { saved = []; }
  const known = Array.isArray(saved) ? saved.filter((id, index) => DEFAULT_ORDER.includes(id) && saved.indexOf(id) === index) : [];
  return [...known, ...DEFAULT_ORDER.filter(id => !known.includes(id))];
}
export const saveOrder = order => { try { localStorage.setItem(ORDER_KEY, JSON.stringify(order)); } catch { /* storage unavailable */ } };

export function readSizes() {
  try {
    const saved = JSON.parse(localStorage.getItem(SIZES_KEY)) || {};
    return Object.fromEntries(Object.entries(saved).filter(([, size]) => DETAIL_SIZES.some(([value]) => value === size)));
  } catch { return {}; }
}
export const saveSizes = sizes => { try { localStorage.setItem(SIZES_KEY, JSON.stringify(sizes)); } catch { /* storage unavailable */ } };

// ---- chart tools (each card and its full screen) -------------------------------------------------------------------------------
export const DETAIL_SIZES = [["minute", "1m"], ["3minute", "3m"], ["5minute", "5m"], ["10minute", "10m"], ["15minute", "15m"],
  ["30minute", "30m"], ["60minute", "1h"], ["day", "1D"]];
export const CHART_TYPES = [["candles", "Candles"], ["bars", "Bars"], ["line", "Line"], ["area", "Area"]];
export const INDICATORS = [
  { id: "volume", label: "Volume", needsVolume: true },
  { id: "sma20", label: "SMA 20" },
  { id: "ema50", label: "EMA 50" },
  { id: "vwap", label: "VWAP", needsVolume: true, intraday: true },
  { id: "bb", label: "Bollinger Bands (20, 2)" },
  { id: "rsi", label: "RSI 14" },
];
const VIEWS_KEY = "samatryx-chart-views";
const MAX_LINES = 12;
export const DEFAULT_VIEW = { type: "candles", indicators: ["volume"], lines: [] };

const readJson = (key, fallback) => { try { const value = JSON.parse(localStorage.getItem(key)); return value ?? fallback; } catch { return fallback; } };
const writeJson = (key, value) => { try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* storage unavailable */ } };

function cleanView(view) {
  const v = view && typeof view === "object" ? view : {};
  return {
    type: CHART_TYPES.some(([value]) => value === v.type) ? v.type : DEFAULT_VIEW.type,
    indicators: Array.isArray(v.indicators)
      ? v.indicators.filter((id, i, all) => INDICATORS.some(item => item.id === id) && all.indexOf(id) === i) : DEFAULT_VIEW.indicators,
    lines: Array.isArray(v.lines) ? v.lines.filter(Number.isFinite).slice(-MAX_LINES) : [],
  };
}
/** Each chart's type, indicators and horizontal lines, kept on this device. A chart's card and full screen share them. */
export function readViews() {
  const saved = readJson(VIEWS_KEY, {});
  if (!saved || typeof saved !== "object" || Array.isArray(saved)) return {};
  return Object.fromEntries(Object.entries(saved).filter(([id]) => DEFAULT_ORDER.includes(id)).map(([id, view]) => [id, cleanView(view)]));
}
export const viewOf = (views, id) => views[id] || DEFAULT_VIEW;
export const withView = (views, id, patch) => ({ ...views, [id]: cleanView({ ...viewOf(views, id), ...patch }) });
export const saveViews = views => writeJson(VIEWS_KEY, views);
