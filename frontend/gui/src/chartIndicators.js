// Indicators for the full-screen chart, worked out in the browser from the candles on screen.
// Each returns points { time, value } (Bollinger: { time, upper, middle, lower }) only where it has enough candles.

const IST_OFFSET_SECONDS = 19800;

/** Simple moving average of the closes. */
export function sma(bars, period) {
  const out = [];
  let sum = 0;
  bars.forEach((bar, i) => {
    sum += bar.close;
    if (i >= period) sum -= bars[i - period].close;
    if (i >= period - 1) out.push({ time: bar.time, value: sum / period });
  });
  return out;
}

/** Exponential moving average of the closes, started from the simple average of the first `period` closes. */
export function ema(bars, period) {
  const k = 2 / (period + 1);
  const out = [];
  let value = null;
  bars.forEach((bar, i) => {
    if (i < period - 1) return;
    value = value === null ? bars.slice(0, period).reduce((sum, b) => sum + b.close, 0) / period : bar.close * k + value * (1 - k);
    out.push({ time: bar.time, value });
  });
  return out;
}

/** Bollinger Bands: the simple average with bands `mult` standard deviations (of the same closes) above and below. */
export function bollinger(bars, period = 20, mult = 2) {
  return sma(bars, period).map((point, j) => {
    const window = bars.slice(j, j + period);
    const sd = Math.sqrt(window.reduce((sum, b) => sum + (b.close - point.value) ** 2, 0) / period);
    return { time: point.time, upper: point.value + mult * sd, middle: point.value, lower: point.value - mult * sd };
  });
}

/** Relative Strength Index with Wilder's smoothing, 0 to 100. */
export function rsi(bars, period = 14) {
  const out = [];
  let gain = 0;
  let loss = 0;
  for (let i = 1; i < bars.length; i += 1) {
    const change = bars[i].close - bars[i - 1].close;
    const up = Math.max(change, 0);
    const down = Math.max(-change, 0);
    if (i < period) { gain += up; loss += down; continue; }
    if (i === period) { gain = (gain + up) / period; loss = (loss + down) / period; }
    else { gain = (gain * (period - 1) + up) / period; loss = (loss * (period - 1) + down) / period; }
    out.push({ time: bars[i].time, value: loss === 0 ? (gain === 0 ? 50 : 100) : 100 - 100 / (1 + gain / loss) });
  }
  return out;
}

/** Volume-weighted average price, starting again each trading day (IST). Empty when the candles carry no volume (an index). */
export function vwap(bars) {
  const out = [];
  let day = null;
  let priceVolume = 0;
  let volume = 0;
  bars.forEach(bar => {
    const today = Math.floor((bar.time + IST_OFFSET_SECONDS) / 86400);
    if (today !== day) { day = today; priceVolume = 0; volume = 0; }
    const v = Number.isFinite(bar.volume) ? bar.volume : 0;
    priceVolume += (bar.high + bar.low + bar.close) / 3 * v;
    volume += v;
    if (volume > 0) out.push({ time: bar.time, value: priceVolume / volume });
  });
  return out;
}

export const hasVolume = bars => bars.some(bar => Number.isFinite(bar.volume) && bar.volume > 0);
