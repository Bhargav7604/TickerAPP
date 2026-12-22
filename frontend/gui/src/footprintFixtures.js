// Sample footprint candles for the design preview and tests. The numbers are made up; they are not market data.
import { FOOTPRINT_INDICES } from "./footprintData";

const BASES = { nifty: [26180, [1, 2, 5, 10, 20], 65], banknifty: [59240, [5, 10, 20, 50, 100], 30], sensex: [85310, [5, 10, 20, 50, 100], 20] };
const OPEN = 9 * 60 + 15;

function randomFrom(seed) {   // mulberry32: the same sample on every load
  let state = seed;
  return () => { state = (state + 0x6D2B79F5) | 0; let t = Math.imul(state ^ (state >>> 15), 1 | state); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

/** A day of made-up trades that can go on trading: {bars, trade(count)}. Each bar is one minute. */
export function sampleDay(index = "nifty", minutes = 246, seed = 7) {
  const [base, [step], lot] = BASES[index];
  const random = randomFrom(seed + base);
  const bars = [];
  let price = base, drift = 0;
  const trade = (bar, count) => {
    for (let i = 0; i < count; i += 1) {
      drift = drift * 0.985 + (random() - 0.5) * 0.12;
      price = Math.round((price + (random() - 0.5 + drift * 0.25) * step * 2.6) * 10) / 10;
      const buying = random() < 0.5 + drift * 0.25;
      const quantity = lot * Math.ceil(random() ** 6 * 60 + random() * 5);
      if (!bar.cells.size) Object.assign(bar, { open: price, high: price, low: price });
      bar.high = Math.max(bar.high, price); bar.low = Math.min(bar.low, price); bar.close = price;
      const at = Math.floor(price / step + 1e-6) * step;
      const cell = bar.cells.get(at) || [0, 0];
      cell[buying ? 1 : 0] += quantity;
      bar.cells.set(at, cell);
    }
  };
  for (let minute = 0; minute < minutes; minute += 1) {
    const bar = { minute: OPEN + minute, cells: new Map() };
    trade(bar, 46);
    bars.push(bar);
  }
  return { bars, trade: count => trade(bars[bars.length - 1], count) };
}

export function makeFootprintPayload({ index = "nifty", interval = 5, row = 0, day = "2026-12-22", live = true, sample = sampleDay(index) } = {}) {
  const [, rows] = BASES[index];
  const groups = new Map();
  sample.bars.forEach(bar => {
    const start = OPEN + Math.floor((bar.minute - OPEN) / interval) * interval;
    groups.set(start, [...(groups.get(start) || []), bar]);
  });
  const ranges = [...groups.values()].map(bars => Math.max(...bars.map(bar => bar.high)) - Math.min(...bars.map(bar => bar.low))).sort((a, b) => a - b);
  const size = Number(row) || rows.find(value => ranges[Math.floor(ranges.length / 2)] / value < 12) || rows[rows.length - 1];
  const midnight = Date.parse(`${day}T00:00:00+05:30`) / 1000;
  const rowOf = price => Math.floor(price / size + 1e-6) * size;
  let cum = 0, bought = 0, sold = 0;
  const candles = [...groups].map(([start, bars]) => {
    const high = Math.max(...bars.map(bar => bar.high)), low = Math.min(...bars.map(bar => bar.low));
    const cells = new Map();
    for (let price = rowOf(high); price >= rowOf(low); price -= size) cells.set(price, [price, 0, 0]);
    bars.forEach(bar => bar.cells.forEach(([sell, buy], price) => { const cell = cells.get(rowOf(price)); cell[1] += sell; cell[2] += buy; }));
    const list = [...cells.values()];
    const sell = list.reduce((sum, cell) => sum + cell[1], 0), buy = list.reduce((sum, cell) => sum + cell[2], 0);
    cum += buy - sell; bought += buy; sold += sell;
    return { time: midnight + start * 60, open: bars[0].open, high, low, close: bars[bars.length - 1].close, buy, sell, delta: buy - sell, cum, rows: list,
      most: list.reduce((best, cell) => cell[1] + cell[2] > best[1] + best[2] ? cell : best)[0] };
  });
  return { type: "success", index, label: FOOTPRINT_INDICES.find(([key]) => key === index)[1], interval, rows, row: size, days: [day, "2026-12-21"], day,
    symbol: `${index.toUpperCase()}26DECFUT`, candles: candles.slice(-120), totals: { buy: bought, sell: sold, delta: cum }, live, marketOpen: live,
    startedAt: midnight + OPEN * 60, startedLate: false, updatedAt: candles[candles.length - 1].time, message: "" };
}

/** The design preview: the last candle keeps trading, so the page moves as it does in market hours. */
export function makeFootprintPreviewApi() {
  const day = new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Kolkata" }).format(new Date());
  const samples = {};
  return {
    load: async ({ index, interval, row }) => {
      const sample = samples[index] || (samples[index] = sampleDay(index));
      sample.trade(3);
      return makeFootprintPayload({ index, interval, row, day, sample });
    },
  };
}
