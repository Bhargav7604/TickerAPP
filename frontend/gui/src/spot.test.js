import { decodeSnapshot } from "./boardData";
import { futuresLabel, spotPrice, spotText, spotTime } from "./spot";

const spot = { price: 26105.9, time: 1766381525, clock: "10:42:05", source: "Zerodha Kite Connect (stream)", contract: "NIFTY 50" };

test("B1: one way to show an index spot and its IST time", () => {
  expect(spotPrice(spot)).toBe("26,105.90");
  expect(spotTime(spot)).toBe("10:42:05 IST");
  expect(spotText("NIFTY", spot)).toBe("NIFTY 26,105.90 · 10:42:05 IST");
  expect(spotText("NIFTY", null)).toBe("");
});

test("B1: Home's index cards take the price store's spot instead of the board's own copy", () => {
  const snapshot = decodeSnapshot({ indices: [{ key: "NIFTY", label: "NIFTY 50", ltp: 26103.8, prev: 26000 }], spots: { NIFTY: spot } });
  expect(snapshot.idx.NIFTY.ltp).toBe(26105.9);
  expect(snapshot.idx.NIFTY.spot.clock).toBe("10:42:05");
  expect(snapshot.idx.NIFTY.pc).toBeCloseTo(0.4073, 3);
  expect(decodeSnapshot({ indices: [{ key: "NIFTY", ltp: 26103.8, prev: 26000 }] }).idx.NIFTY.ltp).toBe(26103.8);
});

test("B2: futures carry their full name, never the bare index name", () => {
  expect(futuresLabel("NIFTY26DECFUT")).toBe("NIFTY FUT DEC");
  expect(futuresLabel("BANKNIFTY27JANFUT")).toBe("BANKNIFTY FUT JAN");
  expect(futuresLabel("SENSEX26DECFUT")).toBe("SENSEX FUT DEC");
});
