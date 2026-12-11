// Sample Straddle Chart responses for tests and the design preview: a session where the straddle decays into expiry.
import { INDICES, LINES } from "./straddleData";

const BASES = { nifty: [25480, 50, 210], banknifty: [57120, 100, 480], finnifty: [26950, 50, 190], midcpnifty: [13020, 25, 120],
  sensex: [83950, 100, 640], bankex: [64480, 100, 560] };
const at = (day, minutes) => Date.parse(`${day}T09:15:00+05:30`) / 1000 + minutes * 60;
const round2 = value => Math.round(value * 100) / 100;

/** The ladder at one moment: the straddle is `straddle`, each strike out is cheaper, ITM 1 dearer. */
export function makeRows(atm, straddle, step = 50) {
  return LINES.map(([key]) => {
    const offset = key === "ATM" ? 0 : key === "ITM1" ? -1 : Number(key.slice(3));
    const total = round2(key === "ITM1" ? straddle * 1.32 : straddle * Math.exp(-0.42 * offset));
    const ce = round2(total * (offset >= 0 ? 0.47 : 0.62));
    return { key, ceStrike: atm + offset * step, ce, peStrike: atm - offset * step, pe: round2(total - ce), total };
  });
}

/** CE OI, CE, strike, PE, PE OI and straddle for ATM ±5, with ATM and the cheapest straddle flagged. */
export function makeTable(atm, straddle, step = 50) {
  const rows = Array.from({ length: 11 }, (_, i) => {
    const offset = i - 5;
    const strike = atm + offset * step;
    const ce = round2(Math.max(straddle / 2 - offset * step * 0.45, 2));
    const pe = round2(Math.max(straddle / 2 + offset * step * 0.45, 2));
    return { strike, ce, pe, ceOi: 4.2e6 - Math.abs(offset + 2) * 3.1e5, peOi: 3.8e6 - Math.abs(offset - 2) * 2.9e5,
      straddle: round2(ce + pe + Math.abs(offset) * 1.5), atm: offset === 0, lowest: false };
  });
  rows.reduce((low, row) => (row.straddle < low.straddle ? row : low)).lowest = true;
  return rows;
}

export function makeStraddlePayload({ day = "2026-11-23", expiry = "2026-11-24", points = 120, step = 1, live = true, index = "nifty",
  label = (INDICES.find(([key]) => key === index) || [null, index.toUpperCase()])[1] } = {}) {
  const [base, strikeStep, start] = BASES[index] || BASES.nifty;
  const series = { times: [], spot: [], synthetic: [], atm: [], ce: [], pe: [], ceOi: [], peOi: [], vwap: [], vix: [],
    lines: Object.fromEntries(LINES.map(([key]) => [key, []])) };
  let current = null;
  for (let i = 0; i < points; i += 1) {
    const spot = round2(base - i * 0.2 * step * strikeStep / 50 + Math.sin(i * step / 21) * strikeStep * 0.6);
    const atm = Math.round((spot + 2) / strikeStep) * strikeStep;
    const straddle = round2(start * Math.exp(-i * step / 285) + Math.sin(i * step / 12) * start * 0.02);
    const rows = makeRows(atm, straddle, strikeStep);
    const atmRow = rows.find(row => row.key === "ATM");
    const time = at(day, step * i);
    const point = { at: time, spot, synthetic: round2(spot + 2), atm, ce: atmRow.ce, pe: atmRow.pe, ceOi: 3.9e6 + i * 4e3, peOi: 3.6e6 + i * 6e3,
      vwap: round2(start * Math.exp(-i * step / 400) * 0.97), vix: round2(13.4 + Math.sin(i * step / 40) * 0.4) };
    series.times.push(time);
    ["spot", "synthetic", "atm", "ce", "pe", "ceOi", "peOi", "vwap", "vix"].forEach(field => series[field].push(point[field]));
    rows.forEach(row => series.lines[row.key].push(row.total));
    current = { ...point, rows };
  }
  const last = current || { atm: base, rows: [] };
  const atmTotal = last.rows.find(row => row.key === "ATM")?.total || start;
  const closeTo = Date.parse(`${day}T15:45:00+05:30`) / 1000;
  return { type: "success", index, label, expiry, day, days: [day, "2026-11-20"], dte: 1, live, source: step === 1 ? "1min" : "3min",
    current, series, table: current ? makeTable(last.atm, atmTotal, strikeStep) : [], closeWindow: { from: closeTo - 1800, to: closeTo },
    marketOpen: live, message: current ? "" : "No OI recorded yet for this expiry." };
}

export function makeWatchPayload({ day = "2026-11-23", expiry = "2026-11-24", minutes = 120, marketOpen = true } = {}) {
  return { type: "success", at: at(day, minutes), vix: 13.6, marketOpen, indices: INDICES.map(([index, label], i) => {
    const [base, step, start] = BASES[index];
    const straddle = round2(start * Math.exp(-minutes / 285) + Math.sin(minutes / 12) * start * 0.02);
    const change = round2(base * (i % 2 ? -0.0042 : 0.0031));
    return { index, label, expiry, dte: 1 + (i % 3), spot: base, change, changePct: round2(change / (base - change) * 100),
      atm: Math.round(base / step) * step, straddle, pctOfSpot: round2(straddle / base * 100), at: at(day, minutes) };
  }) };
}

/** The design preview's straddles, dated today so the clock reads naturally. */
export function makeStraddlePreviewApi() {
  const today = new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Kolkata" }).format(new Date());
  const later = value => new Promise(resolve => setTimeout(() => resolve(value), 80));
  return {
    expiries: () => later({ type: "success", expiries: [today, "2026-12-15", "2026-12-22"], recorded: [today] }),
    // A whole recorded session, 09:15 to 15:45, so the indicative close has its half hour.
    load: (index, expiry) => later(makeStraddlePayload({ day: today, expiry, index, live: false, points: 391 })),
    watch: () => later(makeWatchPayload({ day: today, expiry: today, minutes: 390, marketOpen: false })),
  };
}
