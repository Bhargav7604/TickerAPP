import { candleWindow, rowSpan, rowsDown, signedVolume, strength, volumeText } from "./footprintData";

test("quantities stay short and never round into the wrong unit", () => {
  expect([0, 607, 8200, 99940, 99960, 117000, 26780000].map(value => volumeText(value))).toEqual(["0", "607", "8.2K", "99.9K", "1.00L", "1.17L", "2.68Cr"]);
  expect([99960, 149790, 9999600].map(value => volumeText(value, 2))).toEqual(["99.96K", "1.50L", "1.00Cr"]);
  expect([-149790, 0, 23660].map(value => signedVolume(value, 2))).toEqual(["−1.50L", "0", "+23.66K"]);
  expect(volumeText(undefined)).toBe("--");
});

test("colour strength follows the share of the candle's busiest price", () => {
  expect([0, 5, 20, 40, 60, 100].map(value => strength(value, 100))).toEqual([0, 1, 2, 3, 4, 5]);
  expect(strength(0, 0)).toBe(0);
});

test("the window moves back in time and always stays full", () => {
  const candles = [1, 2, 3, 4, 5];
  expect(candleWindow(candles, 3)).toEqual([3, 4, 5]);
  expect(candleWindow(candles, 3, 1)).toEqual([2, 3, 4]);
  expect(candleWindow(candles, 3, 99)).toEqual([1, 2, 3]);
  expect(candleWindow(candles, 9, 4)).toEqual(candles);
});

test("candles on screen share one set of price rows", () => {
  const candle = (top, bottom) => ({ rows: [[top, 1, 1], [bottom, 1, 1]] });
  expect(rowSpan([candle(110, 100), candle(120, 105)], 5)).toEqual({ top: 120, count: 5 });
  expect(rowsDown(125, 120, 5)).toBe(0);
  expect(rowsDown(110, 120, 5)).toBe(3);
});
