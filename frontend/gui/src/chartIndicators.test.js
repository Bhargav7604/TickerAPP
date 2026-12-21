import { bollinger, ema, hasVolume, rsi, sma, vwap } from "./chartIndicators";

const bars = closes => closes.map((close, i) => ({ time: 1000 + i * 60, open: close, high: close + 1, low: close - 1, close, volume: 10 }));

test("simple and exponential moving averages", () => {
  const b = bars([1, 2, 3, 4, 5, 6]);
  expect(sma(b, 3)).toEqual([{ time: 1120, value: 2 }, { time: 1180, value: 3 }, { time: 1240, value: 4 }, { time: 1300, value: 5 }]);
  // Seeded with the simple average of the first three closes (2), then close × 0.5 + previous × 0.5.
  expect(ema(b, 3).map(p => p.value)).toEqual([2, 3, 4, 5]);
  expect(sma(b, 10)).toEqual([]);
});

test("Bollinger Bands use the population standard deviation of the same closes", () => {
  const [point] = bollinger(bars([2, 4, 4, 4, 5, 5, 7, 9]), 8, 2);
  expect(point).toEqual({ time: 1420, upper: 9, middle: 5, lower: 1 });   // mean 5, standard deviation 2
});

test("RSI with Wilder's smoothing", () => {
  const up = rsi(bars([1, 2, 3, 4, 5]), 3);
  expect(up.map(p => p.value)).toEqual([100, 100]);
  const flat = rsi(bars([5, 5, 5, 5]), 3);
  expect(flat.map(p => p.value)).toEqual([50]);
  // Gains 1, 0 and losses 0, 1 over two changes: equal averages -> 50; then a gain of 2 -> (0.5 + 2) / 2 vs 0.5 / 2.
  const mixed = rsi(bars([10, 11, 10, 12]), 2);
  expect(mixed[0].value).toBeCloseTo(50);
  expect(mixed[1].value).toBeCloseTo(100 - 100 / (1 + 1.25 / 0.25));
});

test("VWAP starts again each IST trading day and needs volume", () => {
  const day1 = 1797824700;   // 09:15 IST on one day
  const day2 = day1 + 86400;
  const b = [
    { time: day1, high: 12, low: 8, close: 10, volume: 100 },
    { time: day1 + 60, high: 22, low: 18, close: 20, volume: 300 },
    { time: day2, high: 31, low: 29, close: 30, volume: 50 },
  ];
  expect(vwap(b).map(p => p.value)).toEqual([10, 17.5, 30]);
  expect(vwap(b.map(bar => ({ ...bar, volume: 0 })))).toEqual([]);
  expect(hasVolume(b)).toBe(true);
  expect(hasVolume([{ volume: 0 }, {}])).toBe(false);
});
