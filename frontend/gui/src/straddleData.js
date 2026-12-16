import { LINE_COLORS } from "./ui/brand";

// Straddle Chart data: every option index's ATM straddle and strangles (backend/straddle.py, straddle_recorder.py).
const INDIA_OFFSET_SECONDS = 19800;
const SESSION_OPEN_MINUTE = 9 * 60 + 15;

export function makeStraddleApi(request) {
  async function get(route, params, signal) {
    const query = params ? `?${new URLSearchParams(params)}` : "";
    const result = await request(`${route}/${query}`, "GET", null, true, false, true, signal);
    if (result?.type !== "success") throw new Error(result?.message || "Straddle data is unavailable right now.");
    return result;
  }
  return {
    expiries: (index, signal) => get("straddle/expiries", { index }, signal),
    load: (index, expiry, day, signal) => get("straddle", { index, expiry, ...(day ? { day } : {}) }, signal),
    watch: signal => get("straddle/watch", null, signal),
  };
}

export const INDICES = [["nifty", "NIFTY"], ["banknifty", "BANKNIFTY"], ["finnifty", "FINNIFTY"], ["midcpnifty", "MIDCPNIFTY"],
  ["sensex", "SENSEX"], ["bankex", "BANKEX"]];
export const INTERVALS = [1, 2, 3, 5, 10, 15, 30];

// Lines in legend order. ATM is the straddle; OTM n is the strangle n strikes out; ITM 1 is the pair one strike in.
export const LINES = [
  ["ATM", "ATM", LINE_COLORS.orange], ["OTM1", "OTM 1", LINE_COLORS.blue], ["OTM2", "OTM 2", LINE_COLORS.green], ["OTM3", "OTM 3", LINE_COLORS.violet],
  ["OTM4", "OTM 4", LINE_COLORS.olive], ["OTM5", "OTM 5", LINE_COLORS.teal], ["OTM6", "OTM 6", LINE_COLORS.magenta], ["OTM7", "OTM 7", LINE_COLORS.leaf],
  ["ITM1", "ITM 1", LINE_COLORS.slate],
];
export const STRANGLES = LINES.filter(([key]) => key !== "ATM");
export const TABLE_ORDER = ["ITM1", "ATM", "OTM1", "OTM2", "OTM3", "OTM4", "OTM5", "OTM6", "OTM7"];

// The chart's series toggles. Spot and synthetic use the left price scale, India VIX its own.
export const SERIES = [
  ["straddle", "ATM Straddle", LINE_COLORS.orange], ["shift", "ATM Shift", LINE_COLORS.violet], ["avg", "Avg Straddle", LINE_COLORS.magenta],
  ["vwap", "VWAP", LINE_COLORS.blue], ["spot", "Spot", LINE_COLORS.green], ["synthetic", "Synthetic", LINE_COLORS.slate], ["vix", "India VIX", LINE_COLORS.olive],
];
export const DEFAULT_SERIES = ["straddle", "shift", "avg", "vwap"];

const minuteOfDay = seconds => Math.floor((seconds + INDIA_OFFSET_SECONDS) / 60) % 1440;
const finite = value => Number.isFinite(value);
const lastFinite = values => { for (let i = values.length - 1; i >= 0; i -= 1) if (finite(values[i])) return values[i]; return null; };
const FIELDS = ["spot", "synthetic", "atm", "ce", "pe", "ceOi", "peOi", "vwap", "vix"];

/** The day at a coarser interval, buckets aligned to the 09:15 open. Each bucket keeps its latest values, and the ATM
 * straddle becomes a candle that opens at the previous close, so one-minute snapshots still draw real candles. */
export function aggregate(series, minutes = 1) {
  if (!series) return null;
  const out = { times: [], candles: [], ...Object.fromEntries(FIELDS.map(field => [field, []])),
    lines: Object.fromEntries(Object.keys(series.lines || {}).map(key => [key, []])) };
  const atm = series.lines?.ATM || [];
  let bucket = null, members = [], previousClose = null;
  const flush = () => {
    if (bucket === null) return;
    out.times.push(bucket);
    FIELDS.forEach(field => out[field].push(lastFinite(members.map(i => series[field]?.[i]))));
    Object.keys(out.lines).forEach(key => out.lines[key].push(lastFinite(members.map(i => series.lines[key]?.[i]))));
    const values = members.map(i => atm[i]).filter(finite);
    if (values.length) {
      const open = finite(previousClose) ? previousClose : values[0];
      const close = values[values.length - 1];
      out.candles.push({ open, high: Math.max(open, ...values), low: Math.min(open, ...values), close });
      previousClose = close;
    } else {
      out.candles.push(null);
    }
  };
  (series.times || []).forEach((time, index) => {
    const offset = ((minuteOfDay(time) - SESSION_OPEN_MINUTE) % minutes + minutes) % minutes;
    const start = time - offset * 60 - (time % 60);
    if (start !== bucket) { flush(); bucket = start; members = []; }
    members.push(index);
  });
  flush();
  return out;
}

/** The running average of the straddle through the day (null until its first price). */
export function runningAverage(values) {
  let sum = 0, count = 0;
  return (values || []).map(value => {
    if (finite(value)) { sum += value; count += 1; }
    return count ? Math.round(sum / count * 100) / 100 : null;
  });
}

/** Where the ATM strike changed: [{time, from, to}]. */
export function shiftPoints(times, atm) {
  const shifts = [];
  let previous = null;
  (times || []).forEach((time, index) => {
    const value = atm?.[index];
    if (!finite(value)) return;
    if (finite(previous) && value !== previous) shifts.push({ time, from: previous, to: value });
    previous = value;
  });
  return shifts;
}

/** The indicative close: the straddle's average over the closing half hour, "waiting" before it, "forming" during it. */
export function indicativeClose(series, window, nowSeconds) {
  if (!window || !series) return null;
  const values = series.times.map((time, index) => (time >= window.from && time < window.to ? series.lines?.ATM?.[index] : null)).filter(finite);
  const status = nowSeconds < window.from ? "waiting" : nowSeconds < window.to ? "forming" : "final";
  const value = values.length ? Math.round(values.reduce((sum, value) => sum + value, 0) / values.length * 100) / 100 : null;
  return { status, value, count: values.length, from: window.from, to: window.to };
}

/** {value, change, pct, since} for the ATM straddle against its first price of the day, or null. */
export function changeSinceOpen(series, current) {
  const values = series?.lines?.ATM || [];
  const first = values.findIndex(value => finite(value));
  const now = current?.rows?.find(row => row.key === "ATM")?.total;
  if (first < 0 || !finite(now)) return null;
  const change = now - values[first];
  return { value: now, change, pct: values[first] ? change / values[first] * 100 : null, since: series.times[first] };
}

/** Whether an alert should fire: the straddle at or beyond the level in the chosen direction. */
export const alertHit = (alert, value) => Boolean(alert?.armed && finite(alert.level) && finite(value)
  && (alert.direction === "above" ? value >= alert.level : value <= alert.level));

/** Open interest in lakh / crore, the way Indian option chains show it. */
export function compactOi(value) {
  if (!finite(value)) return "--";
  if (Math.abs(value) >= 1e7) return `${(value / 1e7).toFixed(2)} Cr`;
  if (Math.abs(value) >= 1e5) return `${(value / 1e5).toFixed(2)} L`;
  return value.toLocaleString("en-IN");
}
