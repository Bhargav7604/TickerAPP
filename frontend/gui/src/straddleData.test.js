import { aggregate, alertHit, changeSinceOpen, compactOi, indicativeClose, runningAverage, shiftPoints } from "./straddleData";
import { makeStraddlePayload } from "./straddleFixtures";

const clock = seconds => new Date(seconds * 1000).toLocaleTimeString("en-GB", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit" });

test("one-minute recordings roll up into session-aligned buckets with real candles", () => {
  const series = makeStraddlePayload({ points: 32 }).series;   // 09:15 ... 09:46, every minute
  const same = aggregate(series, 1);
  expect(same.times).toEqual(series.times);
  expect(same.lines.ATM).toEqual(series.lines.ATM);
  const fives = aggregate(series, 5);
  expect(fives.times.map(clock)).toEqual(["09:15", "09:20", "09:25", "09:30", "09:35", "09:40", "09:45"]);
  // Each bucket closes at its last minute; the next candle opens at that close.
  expect(fives.lines.ATM[0]).toBe(series.lines.ATM[4]);
  expect(fives.candles[0]).toEqual({ open: series.lines.ATM[0], close: series.lines.ATM[4],
    high: Math.max(...series.lines.ATM.slice(0, 5)), low: Math.min(...series.lines.ATM.slice(0, 5)) });
  expect(fives.candles[1].open).toBe(fives.candles[0].close);
  expect(fives.vwap[1]).toBe(series.vwap[9]);
  const thirty = aggregate(series, 30);
  expect(thirty.times.map(clock)).toEqual(["09:15", "09:45"]);
  expect(aggregate(null, 5)).toBeNull();
});

test("a live point a few seconds into a minute joins that minute instead of adding a bar", () => {
  const series = makeStraddlePayload({ points: 3 }).series;
  const withLive = { ...series, times: [...series.times, series.times[2] + 40], lines: { ...series.lines, ATM: [...series.lines.ATM, 99] },
    vwap: [...series.vwap, 98] };
  const rolled = aggregate(withLive, 1);
  expect(rolled.times).toEqual(series.times);
  expect(rolled.lines.ATM[2]).toBe(99);
});

test("running average, ATM shifts and the indicative close", () => {
  expect(runningAverage([null, 10, 20, null, 30])).toEqual([null, 10, 15, 15, 20]);
  expect(shiftPoints([1, 2, 3, 4], [25500, 25500, 25550, 25550])).toEqual([{ time: 3, from: 25500, to: 25550 }]);
  const series = { times: [100, 160, 220, 280], lines: { ATM: [50, 40, 30, 20] } };
  expect(indicativeClose(series, { from: 150, to: 280 }, 120)).toMatchObject({ status: "waiting", value: 35, count: 2 });
  expect(indicativeClose(series, { from: 150, to: 280 }, 200).status).toBe("forming");
  expect(indicativeClose(series, { from: 150, to: 280 }, 900)).toMatchObject({ status: "final", value: 35 });
  expect(indicativeClose(series, { from: 400, to: 500 }, 900).value).toBeNull();
  expect(indicativeClose(series, null, 900)).toBeNull();
});

test("the change since the open compares the live straddle with its first price of the day", () => {
  const payload = makeStraddlePayload({ points: 5 });
  const move = changeSinceOpen(payload.series, payload.current);
  const first = payload.series.lines.ATM[0];
  expect(move.value).toBe(payload.series.lines.ATM[4]);
  expect(move.change).toBeCloseTo(move.value - first);
  expect(move.pct).toBeCloseTo((move.value - first) / first * 100);
  expect(changeSinceOpen({ times: [], lines: { ATM: [] } }, payload.current)).toBeNull();
});

test("an armed alert fires at or beyond its level in the chosen direction", () => {
  expect(alertHit({ armed: true, direction: "below", level: 75 }, 75)).toBe(true);
  expect(alertHit({ armed: true, direction: "below", level: 75 }, 75.1)).toBe(false);
  expect(alertHit({ armed: true, direction: "above", level: 120 }, 121)).toBe(true);
  expect(alertHit({ armed: false, direction: "above", level: 120 }, 121)).toBe(false);
  expect(alertHit({ armed: true, direction: "above", level: NaN }, 121)).toBe(false);
});

test("open interest reads in lakh and crore", () => {
  expect(compactOi(4215000)).toBe("42.15 L");
  expect(compactOi(123456789)).toBe("12.35 Cr");
  expect(compactOi(950)).toBe("950");
  expect(compactOi(null)).toBe("--");
});
