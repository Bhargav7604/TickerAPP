// Sample market data for tests and the local design preview. Deterministic: the same numbers every run.
import { INDICATORS, decodeSnapshot, levelsOf } from "./boardData";

const SECTORS = ["Financial Services", "IT", "Oil & Gas", "Auto", "FMCG", "Healthcare", "Metals & Mining", "Capital Goods",
  "Telecom", "Power", "Realty", "Chemicals", "Consumer Durables", "Construction Materials"];
const NAMES = ["HDFCBANK", "ICICIBANK", "RELIANCE", "INFY", "TCS", "BHARTIARTL", "LT", "SBIN", "AXISBANK", "KOTAKBANK", "BAJFINANCE",
  "ITC", "HINDUNILVR", "MARUTI", "M&M", "TATAMOTORS", "SUNPHARMA", "CIPLA", "DRREDDY", "TATASTEEL", "JSWSTEEL", "HINDALCO", "NTPC",
  "POWERGRID", "ONGC", "COALINDIA", "ULTRACEMCO", "GRASIM", "ASIANPAINT", "TITAN", "HCLTECH", "WIPRO", "TECHM", "BAJAJ-AUTO",
  "EICHERMOT", "NESTLEIND", "BRITANNIA", "DLF", "GODREJPROP", "PIDILITIND", "SRF", "HAVELLS", "VOLTAS", "BEL", "HAL", "SIEMENS",
  "ABB", "TATAPOWER", "ADANIPORTS", "IOC", "BPCL", "GAIL", "PNB", "BANKBARODA", "CANBK", "IDFCFIRSTB", "FEDERALBNK", "AUBANK",
  "LUPIN", "AUROPHARMA", "DIVISLAB", "APOLLOHOSP", "PERSISTENT", "COFORGE", "MPHASIS", "LTIM", "VEDL", "NMDC", "SAIL", "JINDALSTEL",
  "AMBUJACEM", "ACC", "SHREECEM", "DALBHARAT", "INDUSTOWER", "IDEA", "TATACOMM", "OBEROIRLTY", "PRESTIGE", "PHOENIXLTD",
  "DEEPAKNTR", "AARTIIND", "PIIND", "UPL", "DIXON", "CROMPTON", "BLUESTARCO", "WHIRLPOOL", "TVSMOTOR", "HEROMOTOCO", "ASHOKLEY",
  "BHARATFORG", "MOTHERSON", "BOSCHLTD", "DABUR", "MARICO", "COLPAL", "GODREJCP", "TATACONSUM", "VBL", "ADANIGREEN", "NHPC",
  "TORNTPOWER", "CUMMINSIND", "POLYCAB", "KEI", "THERMAX", "SUZLON", "IRFC", "RVNL", "IRCTC", "ZYDUSLIFE", "ALKEM", "GLENMARK",
  "BIOCON", "KPITTECH", "TATAELXSI", "OFSS", "NATIONALUM", "HINDZINC", "RAMCOCEM", "JKCEMENT", "HFCL", "TEJASNET", "SOBHA",
  "BRIGADE", "NAVINFLUOR", "ATUL", "AMBER", "KAJARIACER", "CENTURYPLY", "SBILIFE", "HDFCLIFE", "ICICIGI", "CHOLAFIN", "SHRIRAMFIN",
  "MUTHOOTFIN", "PFC", "RECLTD", "LICHSGFIN", "ANGELONE", "BSE", "CDSL", "MCX", "PAYTM"];
const SENSEX = new Set(NAMES.slice(0, 30));
const N50 = new Set(NAMES.slice(0, 50));
const N100 = new Set(NAMES.slice(0, 95));

function random(seed) {
  let state = seed;
  return () => { state = (state * 1103515245 + 12345) % 2147483648; return state / 2147483648; };
}

/** A made-up day for each index, one point per 3-minute slot up to `minute`, from the open to the last price inside the day's range. */
function withPaths(indices, minute) {
  return indices.map((ix, n) => {
    const slots = Math.floor(minute / 3) + 1;
    const path = Array.from({ length: slots }, (_, i) => {
      const t = slots > 1 ? i / (slots - 1) : 1;
      const wave = Math.sin(i * 0.45 + n) * 0.35 + Math.sin(i * 0.11 + n * 2) * 0.45;
      const value = ix.open + (ix.ltp - ix.open) * t + wave * (ix.high - ix.low) * 0.45 * Math.sin(Math.PI * t);
      return +Math.min(ix.high, Math.max(ix.low, value)).toFixed(2);
    });
    path[path.length - 1] = ix.ltp;
    // The server sends the levels computed from the saved previous-session spot high, low and close (B4).
    const levels = levelsOf(ix.prevH, ix.prevL, ix.prevC);
    return { ...ix, path, levels: levels && Object.fromEntries(Object.entries(levels).map(([name, value]) => [name, +value.toFixed(2)])),
      levelsMessage: levels ? "" : "Levels not available" };
  });
}

export function makeBoardSnapshot({ minute = 245, status = "live" } = {}) {
  const rand = random(42);
  const fields = ["sym", "sector", "cap", "flags", "ltp", "prev", "open", "high", "low", "vwap", "volume", "avgVol", "prevH", "prevL",
    "hi52", "lo52", "oi", "prevOi", "flow", "flow30", "p30", "lc", "uc", "lot", "company", "prevC"];
  const rows = NAMES.map((sym, i) => {
    const sector = SECTORS[i % SECTORS.length];
    const fno = i % 9 !== 7;
    const flags = (i < 140 ? 1 : 0) | (fno ? 2 : 0) | (N50.has(sym) ? 4 : 0) | (SENSEX.has(sym) ? 8 : 0);
    const prev = Math.round((200 + rand() * 4000) * 20) / 20;
    const tilt = (sector === "IT" || sector === "Capital Goods" ? 0.9 : sector === "Metals & Mining" || sector === "Realty" ? -1.1 : 0) + (rand() - 0.5) * 3.6;
    const ltp = Math.round(prev * (1 + tilt / 100) * 20) / 20;
    const open = Math.round(prev * (1 + (rand() - 0.5) * 0.024) * 20) / 20;
    const high = Math.max(ltp, open) * (1 + rand() * 0.006), low = Math.min(ltp, open) * (1 - rand() * 0.006);
    const vwap = (high + low + ltp) / 3;
    const avgVol = Math.round(2e5 + rand() * 6e6);
    const volume = Math.round(avgVol * (minute + 1) / 375 * (0.5 + rand() * (i % 11 === 3 ? 4 : 1.6)));
    const prevOi = fno ? Math.round(1e6 + rand() * 4e7) : null;
    const oi = fno ? Math.round(prevOi * (1 + (rand() - 0.45) * 0.12)) : null;
    const flow = Math.round(volume * vwap * (tilt / 4 + (rand() - 0.5) * 0.3));
    const company = sym.charAt(0) + sym.slice(1).toLowerCase() + " Ltd.";
    return [sym, sector, N100.has(sym) ? (i < 60 ? "Large" : "Mid") : i < 140 ? "Small" : "", flags, ltp, prev, open, +high.toFixed(2), +low.toFixed(2),
      +vwap.toFixed(2), volume, avgVol, +(prev * 1.012).toFixed(2), +(prev * 0.988).toFixed(2), +(prev * (1.05 + rand() * 0.3)).toFixed(2),
      +(prev * (0.65 + rand() * 0.25)).toFixed(2), oi, prevOi, flow, Math.round(flow * (0.1 + rand() * 0.3)), +(ltp * (1 - tilt / 400)).toFixed(2),
      fno ? null : +(prev * 0.8).toFixed(2), fno ? null : +(prev * 1.2).toFixed(2), fno ? 250 + (i % 7) * 125 : null, company, prev];
  });
  // A few special cases the movers lists look for.
  rows[3][14] = rows[3][4];       // INFY at a 52-week high
  rows[19][15] = rows[19][4];     // TATASTEEL at a 52-week low
  const nifty = 23980.45;
  const coefficients = Object.fromEntries(NAMES.slice(0, 50).map((sym, i) => [sym, (0.11 - i * 0.0019) * nifty / rows[i][5] / 10]));
  return {
    type: "success", status, session: "2026-11-13", asOf: 1794560400, minute, paceFrac: (minute + 1) / 375, fields, rows,
    indices: withPaths([
      { key: "NIFTY", label: "NIFTY 50", ltp: nifty, prev: 23901.1, open: 23920, high: 24010.5, low: 23880.2, prevH: 24120, prevL: 23860, prevC: 23980 },
      { key: "SENSEX", label: "SENSEX", ltp: 78912.3, prev: 78701.2, open: 78750, high: 79010, low: 78620, prevH: 79100, prevL: 78500, prevC: 78701.2 },
      { key: "BANKNIFTY", label: "BANK NIFTY", ltp: 51874.2, prev: 52011.4, open: 52050, high: 52120, low: 51790, prevH: 52300, prevL: 51800, prevC: 52011.4 },
      { key: "FINNIFTY", label: "FIN NIFTY", ltp: 24120.6, prev: 24080.3, open: 24090, high: 24170, low: 24030, prevH: 24210, prevL: 23990, prevC: 24080.3 },
      { key: "MIDCPNIFTY", label: "MIDCAP SELECT", ltp: 12611.8, prev: 12540.1, open: 12550, high: 12640, low: 12520, prevH: 12600, prevL: 12480, prevC: 12540.1 },
      { key: "NIFTYNXT50", label: "NIFTY NEXT 50", ltp: 64210.5, prev: 64480.2, open: 64500, high: 64560, low: 64100, prevH: 64700, prevL: 64200, prevC: 64480.2 },
      { key: "NIFTY500", label: "NIFTY 500", ltp: 22140.7, prev: 22088.9, open: 22100, high: 22180, low: 22060, prevH: 22200, prevL: 22010, prevC: 22088.9 },
      { key: "INDIAVIX", label: "INDIA VIX", ltp: 13.42, prev: 14.01, open: 14.0, high: 14.2, low: 13.3, prevH: 14.5, prevL: 13.8, prevC: 14.01 },
    ], minute),
    pcr: 1.12, weights: { nifty: coefficients, sensex: {} },
    calendar: [
      { index: "NIFTY", cycle: "Weekly", lot: 65, next: ["2026-11-17", "2026-11-24", "2026-12-01"], daysTo: 4 },
      { index: "BANKNIFTY", cycle: "Monthly", lot: 30, next: ["2026-11-23", "2026-12-29"], daysTo: 10 },
      { index: "FINNIFTY", cycle: "Monthly", lot: 60, next: ["2026-11-23", "2026-12-29"], daysTo: 10 },
      { index: "MIDCPNIFTY", cycle: "Monthly", lot: 120, next: ["2026-11-23", "2026-12-29"], daysTo: 10 },
      { index: "SENSEX", cycle: "Weekly", lot: 20, next: ["2026-11-19", "2026-11-26"], daysTo: 6 },
    ],
    holidays: { "2026-11-24": "Guru Nanak Jayanti", "2026-12-25": "Christmas" }, message: "",
  };
}

/** A scanner response for the same stocks: strong agreement for a handful, mixed for the rest. */
export function makeScanner(bars = 3, snapshot = makeBoardSnapshot()) {
  const rand = random(7);
  const rows = snapshot.rows.map(([sym, , , , ltp, prev], i) => {
    const bias = i % 6 === 0 ? 1 : i % 6 === 1 ? -1 : 0;
    const sides = INDICATORS.map(([id], j) => {
      if (id === "oi" && i % 9 === 7) return ".";
      if (bias && j < 3) return bias > 0 ? "+" : "-";
      const roll = rand();
      if (bias) return roll < 0.85 ? (bias > 0 ? "+" : "-") : "0";
      return roll < 0.35 ? "+" : roll < 0.7 ? "-" : "0";
    }).join("");
    const details = { vwap: [+((ltp - prev) / prev * 40).toFixed(2)], st: [+(ltp * (bias < 0 ? 1.006 : 0.994)).toFixed(2)], rsi: [bias > 0 ? 64 : bias < 0 ? 34 : 51],
      macd: [bias > 0 ? 0.42 : -0.31], orb: [+(prev * 1.004).toFixed(2), +(prev * 0.996).toFixed(2)], cpr: [+(prev * 0.998).toFixed(2), +(prev * 1.002).toFixed(2)],
      pdhl: [+(prev * 1.012).toFixed(2), +(prev * 0.988).toFixed(2)], vol: [+(1 + rand() * 2).toFixed(2)], oi: ["LB", 4.2], rs: [+((ltp - prev) / prev * 100 - 0.33).toFixed(2)],
      dr: [Math.round(rand() * 100)], sec: ["acc"] };
    return [sym, sides, details];
  });
  return { type: "success", asOf: snapshot.asOf, minute: snapshot.minute, bars, indicators: INDICATORS.map(([id]) => id), core: ["vwap", "st", "ema"], rows, message: "" };
}

// Design preview only: the seeded NSE charge rates (B10), as /api/charges/ serves them from the admin table.
const PREVIEW_LEVIES = "https://www.nseindia.com/static/invest/first-time-investor-sebi-turnover-fees-stt-other-levies";
const PREVIEW_TXN = "https://nsearchives.nseindia.com/content/circulars/FA73061.pdf";
function previewSegment(name, rates, sellBasis, exchangeBasis) {
  const row = (charge, rate, basis, from, source) => ({ charge, rate, basis, from, source, note: "" });
  return { name, rates, sources: [
    row("STT on buy", rates.sttBuy, "% of buy value", "2026-04-01", PREVIEW_LEVIES),
    row("STT on sell", rates.sttSell, sellBasis, "2026-04-01", PREVIEW_LEVIES),
    row("Exchange transaction charge", rates.exch, exchangeBasis, "2026-03-01", PREVIEW_TXN),
    row("Stamp duty (buy)", rates.stamp, "% of buy value", "2020-07-01", PREVIEW_LEVIES),
    row("SEBI turnover fee", rates.sebi, "₹ per crore of turnover", "2021-04-01", PREVIEW_LEVIES),
    row("GST", rates.gst, "% of brokerage + exchange charge + SEBI fee", "2017-07-01", PREVIEW_LEVIES),
  ] };
}
export const PREVIEW_CHARGES = { type: "success", asOf: "2026-11-14", exchange: "NSE", segments: {
  eqi: previewSegment("Equity intraday", { sttBuy: 0, sttSell: 0.025, exch: 0.00307, stamp: 0.003, sebi: 10, gst: 18 }, "% of sell value", "% of turnover (buy + sell)"),
  eqd: previewSegment("Equity delivery", { sttBuy: 0.1, sttSell: 0.1, exch: 0.00307, stamp: 0.015, sebi: 10, gst: 18 }, "% of sell value", "% of turnover (buy + sell)"),
  fut: previewSegment("Futures", { sttBuy: 0, sttSell: 0.05, exch: 0.00183, stamp: 0.002, sebi: 10, gst: 18 }, "% of sell value", "% of turnover (buy + sell)"),
  opt: previewSegment("Options (premium)", { sttBuy: 0, sttSell: 0.15, exch: 0.03553, stamp: 0.003, sebi: 10, gst: 18 }, "% of sell premium", "% of premium turnover (buy + sell)"),
} };

export function makeBoardPreviewApi() {
  const later = value => new Promise(resolve => setTimeout(() => resolve(value), 80));
  const snapshot = makeBoardSnapshot();
  return {
    snapshot: () => later(snapshot),
    charges: () => later(PREVIEW_CHARGES),
    // D3 (design preview only): both streams updated two seconds ago, market open, limits as in admin.
    dataStatus: () => {
      const now = Date.now() / 1000;
      return later({ type: "success", serverNow: now, liveSeconds: 10, stoppedSeconds: 60, delayedMinutes: 0, graceSeconds: 30,
        open: { equity: true, mcx: true }, feeds: { stream: now - 2, board: now - 2 },
        sources: { stream: "Zerodha Kite Connect (stream)", board: "Zerodha Kite Connect (stream)", quote: "Zerodha Kite Connect (quote)" } });
    },
    scanner: bars => later(makeScanner(bars, snapshot)),
    candles: sym => {
      const row = snapshot.rows.find(r => r[0] === sym);
      const start = Math.floor(Date.UTC(2026, 10, 13, 3, 45) / 1000);
      let price = row ? row[5] : 1000;
      const candles = Array.from({ length: 82 }, (_, i) => {
        const open = price;
        price = +(price * (1 + Math.sin(i / 6) * 0.0015 + 0.0002)).toFixed(2);
        return { time: start + i * 180, open, high: Math.max(open, price) * 1.0008, low: Math.min(open, price) * 0.9992, close: price };
      });
      return later({ type: "success", symbol: sym, candles, message: "" });
    },
  };
}

/** Index Stocks sample data for the local design preview, built from the same sample stocks. */
export function makeIndexStocksPreviewApi() {
  const later = value => new Promise(resolve => setTimeout(() => resolve(value), 80));
  const snapshot = decodeSnapshot(makeBoardSnapshot());
  const members = { nifty: ["NIFTY 50", "NIFTY", st => st.n50], sensex: ["SENSEX", "SENSEX", st => st.sx],
    banknifty: ["BANK NIFTY", "BANKNIFTY", st => st.sector === "Financial Services"] };
  const side = test => test > 0 ? "bull" : test < 0 ? "bear" : "flat";
  const load = async index => {
    const [label, key, test] = members[index] || members.nifty;
    const stocks = snapshot.stocks.filter(test).map(st => {
      const vsVwapPct = (st.ltp - st.vwap) / st.vwap * 100;
      const checks = [{ name: "Change", side: side(st.pc) }, { name: "VWAP", side: side(vsVwapPct) }, { name: "Open", side: side(st.ltp - st.open) }];
      const bull = checks.filter(check => check.side === "bull").length, bear = checks.filter(check => check.side === "bear").length;
      return { symbol: st.sym, company: st.company, sector: st.sector, ltp: st.ltp, prevClose: st.prev, change: st.ltp - st.prev, changePct: st.pc,
        open: st.open, high: st.high, low: st.low, vwap: st.vwap, vsVwapPct, volume: st.volume,
        rangePos: st.high > st.low ? (st.ltp - st.low) / (st.high - st.low) : 0.5, futures: null, pivots: null, checks, bull, bear,
        score: bull - bear, state: bull >= 3 ? "bullish" : bear >= 3 ? "bearish" : "choppy" };
    }).sort((a, b) => b.changePct - a.changePct).map((row, i) => ({ ...row, rank: i + 1 }));
    const up = stocks.filter(st => st.changePct > 0).length, down = stocks.filter(st => st.changePct < 0).length;
    const sectors = Object.values(stocks.reduce((groups, st) => {
      const group = groups[st.sector] = groups[st.sector] || { name: st.sector, total: 0, up: 0, down: 0, stocks: [] };
      group.total += st.changePct; group.up += st.changePct > 0 ? 1 : 0; group.down += st.changePct < 0 ? 1 : 0;
      group.stocks.push({ symbol: st.symbol, changePct: st.changePct });
      return groups;
    }, {})).map(group => ({ ...group, avgChangePct: group.total / group.stocks.length })).sort((a, b) => b.avgChangePct - a.avgChangePct);
    const ix = snapshot.idx[key];
    return later({ type: "success", index, label, marketOpen: true, stocks, asOf: snapshot.asOf, sessionDate: snapshot.session,
      spot: { ltp: ix.ltp, change: ix.ltp - ix.prev, changePct: ix.pc },
      breadth: { up, down, flat: stocks.length - up - down, bullish: stocks.filter(st => st.state === "bullish").length,
        bearish: stocks.filter(st => st.state === "bearish").length, choppy: stocks.filter(st => st.state === "choppy").length,
        mood: up >= down ? "More stocks rising" : "More stocks falling", moodSide: up >= down ? "up" : "down" },
      sectors, leading: sectors[0], lagging: sectors[sectors.length - 1], missing: [], levelsReady: 0, retryAfterMs: null,
      message: "Sample data for the design preview." });
  };
  return { load, heatmap: () => Promise.reject(new Error("The heatmap is not part of the design preview.")) };
}
