import React from "react";
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import Footprint, { BigCandle } from "./footprint";
import { makeFootprintPayload } from "../footprintFixtures";
import { setSwitches } from "../switches";
import { candleClock } from "../footprintData";

// The candle in the user's picture: twelve prices, 267.8K sold and 118.0K bought.
const SELL = [0, 8200, 10600, 13500, 7300, 7000, 14700, 2500, 117000, 18500, 60900, 7600];
const BUY = [4300, 11200, 15200, 3600, 15600, 607, 11100, 18100, 9300, 21700, 4400, 2900];
const sum = values => values.reduce((total, value) => total + value, 0);
const PICTURE = { time: 1797911100, open: 26106, high: 26160, low: 26101, close: 26152, sell: sum(SELL), buy: sum(BUY), delta: sum(BUY) - sum(SELL), cum: 1840000,
  rows: SELL.map((sell, i) => [26155 - i * 5, sell, BUY[i]]), most: 26115 };

beforeEach(() => { localStorage.clear(); setSwitches({ nseFno: true, bse: true }); });

const api = (options = {}) => ({ load: jest.fn(async ({ index, interval, row, day }) => makeFootprintPayload({ index, interval, row, ...(day ? { day } : {}), ...options })) });

test("the big candle shows sell on the left, buy on the right, both deltas and both totals", () => {
  render(<BigCandle candle={PICTURE} row={5} />);
  const rows = within(screen.getByRole("table")).getAllByRole("row").slice(1);
  expect(rows).toHaveLength(12);
  expect(within(rows[8]).getAllByRole("cell").map(cell => cell.textContent)).toEqual(["26,115", "1.17L", "9.3K"]);
  expect(within(rows[5]).getAllByRole("cell").map(cell => cell.textContent)).toEqual(["26,130", "7.0K", "607"]);
  // The busiest price is the brightest, half as much is a step darker, and nothing traded is palest.
  expect(within(rows[8]).getByText("1.17L")).toHaveClass("fp-s5");
  expect(within(rows[10]).getByText("60.9K")).toHaveClass("fp-s4");
  expect(within(rows[0]).getByText("0")).toHaveClass("fp-s0");
  ["▼ −1.50L", "▲ +18.40L", "2.68L", "1.18L"].forEach(text => expect(screen.getByText(text)).toBeInTheDocument());
});

test("the page opens on the latest candle and a recent candle opens large when clicked", async () => {
  render(<Footprint api={api()} />);
  const recent = await screen.findByRole("group", { name: "Recent footprint candles" });
  const big = screen.getByRole("region", { name: "Selected candle" });
  expect(within(big).getByText("Building now")).toBeInTheDocument();
  const columns = within(recent).getAllByRole("button");
  expect(columns[columns.length - 1]).toHaveAttribute("aria-pressed", "true");
  fireEvent.click(columns[1]);
  expect(columns[1]).toHaveAttribute("aria-pressed", "true");
  expect(within(big).queryByText("Building now")).not.toBeInTheDocument();
  expect(within(big).getByText(new RegExp(`^${candleClock(Number(columns[1].dataset.time))}–`))).toBeInTheDocument();
  fireEvent.click(within(big).getByRole("button", { name: "Latest" }));
  expect(within(big).getByText("Building now")).toBeInTheDocument();
});

test("Earlier and Later turn the page, and the arrow keys walk through the candles", async () => {
  render(<Footprint api={api()} />);
  const recent = await screen.findByRole("group", { name: "Recent footprint candles" });
  const times = () => within(recent).getAllByRole("button").map(button => Number(button.dataset.time));
  const first = times();
  expect(screen.getByRole("button", { name: "Later" })).toBeDisabled();
  fireEvent.click(screen.getByRole("button", { name: "Earlier" }));
  expect(times()[times().length - 1]).toBe(first[0]);
  fireEvent.click(screen.getByRole("button", { name: "Later" }));
  expect(times()).toEqual(first);
  fireEvent.keyDown(within(recent).getAllByRole("button")[0], { key: "ArrowLeft" });
  expect(times()[0]).toBe(first[0] - 300);
  await waitFor(() => expect(document.activeElement.dataset.time).toBe(String(first[0] - 300)));
});

test("index, candle size, price row and day are asked for, and the first two are remembered", async () => {
  const source = api();
  render(<Footprint api={source} />);
  await screen.findByRole("group", { name: "Recent footprint candles" });
  expect(source.load.mock.calls[0][0]).toEqual({ index: "nifty", interval: 5, row: "", day: "" });
  fireEvent.click(screen.getByRole("button", { name: "BANKNIFTY" }));
  expect(await screen.findByText("BANKNIFTY FUT DEC")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "15m" }));
  await waitFor(() => expect(source.load.mock.calls.slice(-1)[0][0]).toMatchObject({ index: "banknifty", interval: 15 }));
  fireEvent.mouseDown(screen.getByRole("combobox", { name: "Price row" }));
  fireEvent.click(await screen.findByRole("option", { name: "Row: 50 pts" }));
  await waitFor(() => expect(source.load.mock.calls.slice(-1)[0][0]).toMatchObject({ row: 50 }));
  fireEvent.mouseDown(screen.getByRole("combobox", { name: "Day" }));
  fireEvent.click(await screen.findByRole("option", { name: "21 Dec 2026" }));
  await waitFor(() => expect(source.load.mock.calls.slice(-1)[0][0]).toMatchObject({ day: "2026-12-21" }));
  expect(JSON.parse(localStorage.getItem("samatryx-footprint"))).toEqual({ index: "banknifty", interval: 15 });
});

test("the page says the numbers are estimates and gives no advice", async () => {
  const { container } = render(<Footprint api={api()} />);
  expect(await screen.findByText("These numbers are estimates.")).toBeInTheDocument();
  expect(container.textContent).not.toMatch(/zerodha|kite|should (buy|sell)|target|stop.?loss|bullish|bearish/i);
});

test("after the close the last session stays, and a late start is explained", async () => {
  render(<Footprint api={{ load: async () => ({ ...makeFootprintPayload({ live: false }), startedLate: true }) }} />);
  expect(await screen.findByText("Last candle")).toBeInTheDocument();
  expect(screen.getByText(/Recording began at 09:15 IST on this day/)).toBeInTheDocument();
});

test("nothing recorded, an error and switched-off data each show a message instead of an empty page", async () => {
  const empty = { ...makeFootprintPayload(), candles: [], days: [], day: null, symbol: null, totals: null, message: "Waiting for the first trades." };
  const { unmount } = render(<Footprint api={{ load: async () => empty }} />);
  expect(await screen.findByText("Waiting for the first trades.")).toBeInTheDocument();
  unmount();
  const failed = render(<Footprint api={{ load: async () => { throw new Error("Footprint candles are not available right now."); } }} />);
  expect(await screen.findByText("Footprint candles are not available right now.")).toBeInTheDocument();
  failed.unmount();
  act(() => setSwitches({ nseFno: false }));
  const source = api();
  render(<Footprint api={source} />);
  await screen.findByRole("group", { name: "Recent footprint candles" });
  expect(screen.queryByRole("button", { name: "NIFTY" })).not.toBeInTheDocument();
  expect(source.load.mock.calls[0][0].index).toBe("sensex");
});
