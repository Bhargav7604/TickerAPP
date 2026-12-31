// Sample option chain and index signals for the Home tests and the local design preview.
const STRIKES = [25250, 25300, 25350, 25400, 25450, 25500, 25550, 25600, 25650];

export function makeChainPayload({ live = true } = {}) {
  const BUILDUPS = ["Long Build-up", "Short Build-up", "Short Covering", "Long Unwinding"];
  const rows = STRIKES.map((strike, i) => ({ strike,
    call: { oi: 1e6 + i * 1e5, oiChange: 2e4 - i * 5e3, oiChangeWindow: 4e3 - i * 1e3, buildupWindow: BUILDUPS[i % 4], ltp: 300 - i * 30,
      volume: 4e6 - i * 2e5, iv: 12 + i * 0.2, delta: Math.round((0.8 - i * 0.075) * 100) / 100 },
    put: { oi: 2e6 - i * 1e5, oiChange: -1e4 + i * 4e3, oiChangeWindow: -2e3 + i * 800, buildupWindow: BUILDUPS[(i + 1) % 4], ltp: 20 + i * 30,
      volume: 3e6 + i * 1e5, iv: 13 - i * 0.15, delta: Math.round((-0.2 - i * 0.075) * 100) / 100 } }));
  const sum = (side, field) => rows.reduce((total, row) => total + row[side][field], 0);
  return {
    type: "success", live, expiry: "2026-11-24", underlying: 25448.6, atm: 25450, window: 15, range: "atm", totalStrikes: 9,
    maxPain: 25400, atmIv: 12.8, rows,
    totals: { callOi: sum("call", "oi"), putOi: sum("put", "oi"), callOiChange: sum("call", "oiChange"), putOiChange: sum("put", "oiChange"), pcr: 0.94 },
    windowTotals: { callOiChange: sum("call", "oiChangeWindow"), putOiChange: sum("put", "oiChangeWindow") },
  };
}

const card = (key, label, price, pct, light, direction, players) => ({
  key, label, symbol: `${label}26NOVFUT`, price, change: { value: Math.round(price * pct) / 100, pct, since: "yesterday" },
  asOf: Math.floor(Date.parse("2026-11-23T14:30:00+05:30") / 1000), late: false, live: true,
  direction: { code: direction[0], label: direction[1], detail: "Sample data." },
  bigPlayers: { code: players[0], label: players[1], detail: "Sample data." },
  trap: null, light: { color: light[0], label: light[1], reasons: ["Sample data."] },
  range: null, expiryLevel: null, expiry: { date: "2026-11-24", isToday: false, cycle: "weekly", text: "Weekly options expire 24 Nov" }, numbers: { netLots: null, oi: null, pcrs: { expiry: "2026-11-24", expiryText: "24 Nov 2026", clock: "14:27", items: [
    { key: "all", label: "PCR (all strikes)", value: 0.94, text: "0.94" }, { key: "atm", label: "PCR (ATM ±2)", value: 1.08, text: "1.08" },
    { key: "change", label: "PCR (change in OI)", value: 1.21, text: "1.21" }] } },
  // B2: price is the index (spot); the futures contract shows under it with its full name.
  spot: { price, time: Math.floor(Date.parse("2026-11-23T14:30:00+05:30") / 1000), clock: "14:30:00", source: "Sample data", closeDate: null },
  futures: { label: `${label} FUT NOV`, symbol: `${label}26NOVFUT`, price: Math.round(price * 1.004 * 10) / 10, expiry: "2026-11-24", expiryText: "Futures expire 24 Nov" },
});

export function makeDecisionPayload() {
  const expiry = [{ date: "2026-11-24", label: "Tomorrow" }, { date: "2026-12-01", label: "Tue 01 Dec" }];
  return {
    type: "success", mustKnow: [], calendar: { nifty: expiry, banknifty: expiry, sensex: [{ date: "2026-11-27", label: "Fri 27 Nov" }] },
    expiryToday: [], marketOpen: true, lastHour: false, closesAt: Math.floor(Date.parse("2026-11-23T15:30:00+05:30") / 1000),
    now: Math.floor(Date.parse("2026-11-23T14:30:00+05:30") / 1000), disclaimer: "Sample data for the design preview.", optionCost: null, cards: [
      card("nifty", "NIFTY", 25448.6, -0.52, ["red", "High-risk conditions"], ["down", "Going down"], ["selling", "Futures positions rising as price falls"]),
      card("banknifty", "BANKNIFTY", 56120, 0.31, ["green", "Signals mostly agree"], ["up", "Going up"], ["buying", "Futures positions rising with price"]),
      card("sensex", "SENSEX", 83510.2, -0.18, ["yellow", "Mixed signals"], ["flat", "Going nowhere"], ["none", "No clear position change"]),
    ],
  };
}

export const makeOiPreviewApi = () => ({
  expiries: async () => ({ type: "success", expiries: ["2026-11-24", "2026-12-01"], recorded: ["2026-11-24"], intervals: [3, 6, 15, 30, 60], strikeWindows: [5, 7, 10, 15] }),
  liveChain: async () => makeChainPayload(),
  chain: async () => makeChainPayload({ live: false }),
  trend: async () => { throw new Error("The OI trend is not in the sample data. Open the Option chain page."); },
});
export const makeDecisionPreviewApi = () => ({
  decision: async () => makeDecisionPayload(),
  contribution: async () => { throw new Error("Sector contribution is not in the sample data."); },
  candles: async () => ({ type: "success", candles: [] }),
});

// ---- Live Charts: sample candles for every candle size, made from a fixed seed so the preview is the same each time.
const DASHBOARD_SAMPLES = {
  "nifty-fut": { symbol: "NIFTY26DECFUT", exchange: "NFO", price: 26105.9, prev: 26020.4, volume: 90000 },
  banknifty: { symbol: "NIFTY BANK", exchange: "NSE", price: 59812.25, prev: 59990.1, volume: 0 },
  "india-vix": { symbol: "INDIA VIX", exchange: "NSE", price: 13.42, prev: 13.95, volume: 0 },
  "crude-oil": { symbol: "CRUDEOIL26DECFUT", exchange: "MCX", price: 5912, prev: 5868, volume: 4000 },
  "usd-inr": { symbol: "USDINR26DECFUT", exchange: "CDS", price: 90.4275, prev: 90.3125, volume: 250000 },
};
const PREVIEW_STEPS = { minute: 60, "3minute": 180, "5minute": 300, "10minute": 600, "15minute": 900, "30minute": 1800, "60minute": 3600, day: 86400 };
const PREVIEW_END = 1797845400;   // 21 Dec 2026, 15:00 IST

function seeded(seed) {
  let value = seed % 2147483647 || 1;
  return () => { value = value * 16807 % 2147483647; return (value - 1) / 2147483646; };
}

/** Candles inside NSE hours (09:15 to 15:30 IST, weekdays) ending at the sample price. */
export function makeSampleCandles(id, interval, count = 400) {
  const sample = DASHBOARD_SAMPLES[id];
  const step = PREVIEW_STEPS[interval];
  if (!sample || !step) return [];
  const times = [];
  for (let t = Math.floor(PREVIEW_END / step) * step; times.length < count; t -= step) {
    const ist = new Date((t + 19800) * 1000);
    const minutes = ist.getUTCHours() * 60 + ist.getUTCMinutes();
    const weekday = ist.getUTCDay() % 6 !== 0;
    if (weekday && (interval === "day" || (minutes >= 555 && minutes < 930))) times.unshift(interval === "day" ? t - 19800 + 33300 : t);
  }
  const random = seeded([...id, ...interval].reduce((sum, ch) => sum * 31 + ch.charCodeAt(0), 7));
  const swing = sample.price * (interval === "day" ? 0.011 : 0.0009 * Math.sqrt(step / 60));
  let close = sample.price;
  const reversed = times.reverse().map(time => {
    const open = close + (random() - 0.5) * swing * 1.6;
    const high = Math.max(open, close) + random() * swing * 0.7;
    const low = Math.min(open, close) - random() * swing * 0.7;
    const bar = { time, open, high, low, close, volume: sample.volume ? Math.round(sample.volume * (0.4 + random() * 1.4) * Math.sqrt(step / 60)) : 0 };
    close = open;
    return bar;
  });
  return reversed.reverse();
}

export const makeDashboardPreviewApi = () => ({
  quotes: async () => ({ type: "success", message: "", charts: Object.entries(DASHBOARD_SAMPLES).map(([id, s]) => ({
    id, symbol: s.symbol, exchange: s.exchange, ltp: s.price, change: s.price - s.prev, changePct: (s.price - s.prev) / s.prev * 100, tradedAt: PREVIEW_END,
  })) }),
  candles: async (id, interval) => ({ type: "success", message: "", candles: makeSampleCandles(id, interval) }),
});
