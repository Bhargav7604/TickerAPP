import React from "react";
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { createChart } from "lightweight-charts";
import LiveDashboard, { moveChart } from "./liveDashboard";
import { applyTick, tickText, timeText } from "./liveChart";
import { DEFAULT_ORDER } from "../dashboardData";

jest.mock("lightweight-charts", () => ({ createChart: jest.fn(), CandlestickSeries: "candlestick", BarSeries: "bar", LineSeries: "line", AreaSeries: "area",
  HistogramSeries: "histogram", ColorType: { Solid: "solid" } }));

let series;
let charts;
beforeEach(() => {
  localStorage.clear();
  series = [];
  charts = [];
  createChart.mockImplementation(() => {
    const chart = {
      live: [], clicks: [], moves: [],
      addSeries: (kind, options, pane) => {
        const item = { kind, pane, setData: jest.fn(), update: jest.fn(), applyOptions: jest.fn(), createPriceLine: jest.fn(line => line), removePriceLine: jest.fn(),
          coordinateToPrice: jest.fn(() => 25123.456) };
        series.push(item); chart.live.push(item); return item;
      },
      removeSeries: jest.fn(item => { chart.live = chart.live.filter(entry => entry !== item); }),
      applyOptions: jest.fn(), remove: jest.fn(), timeScale: () => ({ setVisibleLogicalRange: jest.fn(), fitContent: jest.fn() }),
      subscribeClick: handler => chart.clicks.push(handler), unsubscribeClick: jest.fn(),
      subscribeCrosshairMove: handler => chart.moves.push(handler), unsubscribeCrosshairMove: jest.fn(),
      priceScale: () => ({ applyOptions: jest.fn() }), panes: () => [], removePane: jest.fn(),
      takeScreenshot: jest.fn(() => ({ toDataURL: () => "data:image/png;base64,AAAA" })),
    };
    charts.push(chart);
    return chart;
  });
});

const T = 1794556500;  // a 5-minute boundary
const quote = (id, symbol, exchange, ltp, change, changePct) => ({ id, symbol, exchange, ltp, change, changePct, tradedAt: T + 61 });
function makeApi() {
  return {
    quotes: jest.fn(async () => ({ type: "success", message: "", charts: [
      quote("nifty-fut", "NIFTY26NOVFUT", "NFO", 25161.4, -147.3, -0.58), quote("banknifty", "NIFTY BANK", "NSE", 60967.75, -550.75, -0.9),
      quote("india-vix", "INDIA VIX", "NSE", 16, -0.62, -3.73), quote("crude-oil", "CRUDEOIL26NOVFUT", "MCX", 8388, 88, 1.06),
      quote("usd-inr", "USDINR26NOVFUT", "CDS", 94.345, 0.2225, 0.24)] })),
    candles: jest.fn(async () => ({ type: "success", candles: [{ time: T, open: 100, high: 101, low: 99, close: 100.5 }], message: "" })),
  };
}
async function setup(api = makeApi()) {
  await act(async () => { render(<LiveDashboard api={api} />); });
  return api;
}
const shownOrder = () => screen.getAllByRole("region").map(region => region.getAttribute("aria-label"));

test("six live charts in the default order, with prices and changes", async () => {
  const api = await setup();
  expect(shownOrder()).toEqual(["Dow Futures", "Nifty 50 Futures", "Bank Nifty", "India VIX", "Crude Oil", "USD / INR"]);
  const crude = screen.getByRole("region", { name: "Crude Oil" });
  expect(crude).toHaveTextContent("MCX:CRUDEOIL26NOVFUT");
  expect(crude).toHaveTextContent("8,388.00");
  expect(crude).toHaveTextContent("+88.00 (+1.06%)");
  expect(screen.getByRole("region", { name: "USD / INR" })).toHaveTextContent("94.3450");
  expect(within(screen.getByRole("region", { name: "Dow Futures" })).getByTitle("Dow futures chart (US30) from TradingView").getAttribute("src"))
    .toContain("symbol=CAPITALCOM%3AUS30");
  expect(api.candles).toHaveBeenCalledTimes(5);
  expect(api.candles).toHaveBeenCalledWith("crude-oil", "5minute", expect.anything());
  expect(screen.getByRole("button", { name: "Move Crude Oil" })).toBeInTheDocument();
});

test("each chart's candle size can change and is remembered", async () => {
  const api = await setup();
  const crude = screen.getByRole("region", { name: "Crude Oil" });
  await act(async () => { fireEvent.click(within(crude).getByRole("button", { name: "15m" })); });
  expect(api.candles).toHaveBeenLastCalledWith("crude-oil", "15minute", expect.anything());
  expect(JSON.parse(localStorage.getItem("samatryx-dashboard-intervals"))).toEqual({ "crude-oil": "15minute" });
});

test("a saved order is used, and Reset order goes back to the default", async () => {
  localStorage.setItem("samatryx-dashboard-order", JSON.stringify(["usd-inr", "crude-oil", "gold", "usd-inr"]));
  await setup();
  expect(shownOrder()).toEqual(["USD / INR", "Crude Oil", "Dow Futures", "Nifty 50 Futures", "Bank Nifty", "India VIX"]);
  await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Reset order" })); });
  expect(shownOrder()).toEqual(["Dow Futures", "Nifty 50 Futures", "Bank Nifty", "India VIX", "Crude Oil", "USD / INR"]);
  expect(JSON.parse(localStorage.getItem("samatryx-dashboard-order"))).toEqual(DEFAULT_ORDER);
  expect(screen.getByRole("button", { name: "Reset order" })).toBeDisabled();
});

test("dropping a chart on another takes its place", () => {
  expect(moveChart(DEFAULT_ORDER, "crude-oil", "dow")).toEqual(["crude-oil", "dow", "nifty-fut", "banknifty", "india-vix", "usd-inr"]);
  expect(moveChart(DEFAULT_ORDER, "dow", "usd-inr")).toEqual(["nifty-fut", "banknifty", "india-vix", "crude-oil", "usd-inr", "dow"]);
  expect(moveChart(DEFAULT_ORDER, "dow", null)).toBe(DEFAULT_ORDER);
});

test("live prices grow the current candle or start the next one", () => {
  const candles = [{ time: T, open: 100, high: 101, low: 99, close: 100.5 }];
  expect(applyTick(candles, 102, T + 120, "5minute")).toEqual({ time: T, open: 100, high: 102, low: 99, close: 102 });
  expect(applyTick(candles, 98, T + 299, "5minute")).toEqual({ time: T, open: 100, high: 101, low: 98, close: 98 });
  expect(applyTick(candles, 99.5, T + 610, "5minute")).toEqual({ time: T + 600, open: 99.5, high: 99.5, low: 99.5, close: 99.5 });
  expect(applyTick(candles, 99.5, T - 1, "5minute")).toBeNull();
  expect(applyTick([], 99.5, T, "5minute")).toBeNull();
});

test("the live price is applied to the chart", async () => {
  await setup();
  expect(series.length).toBe(5);
  expect(series.some(item => item.update.mock.calls.some(([bar]) => bar.close === 8388))).toBe(true);
});


// ---- the full-screen chart (21 Dec 2026: every chart can be opened and explored, not only the Dow) ----------------

const openChart = async name => {
  fireEvent.click(screen.getByRole("button", { name: `Open ${name} chart` }));
  const dialog = await screen.findByRole("dialog", { name: `${name} chart` });
  if (name !== "Dow Futures") await within(dialog).findByTestId("chart-legend");   // candles loaded
  return dialog;
};
const closeChart = async dialog => {
  fireEvent.click(within(dialog).getByRole("button", { name: "Close chart" }));
  await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
};
const detailChart = () => charts[charts.length - 1];

test("every chart opens full screen with more candle sizes, chart types, indicators and the candle under the cursor", async () => {
  const api = await setup();
  DEFAULT_ORDER.forEach(id => expect(screen.getByRole("button", { name: `Open ${{ dow: "Dow Futures", "nifty-fut": "Nifty 50 Futures", banknifty: "Bank Nifty",
    "india-vix": "India VIX", "crude-oil": "Crude Oil", "usd-inr": "USD / INR" }[id]} chart` })).toBeInTheDocument());
  const dialog = await openChart("Nifty 50 Futures");
  expect(dialog).toHaveTextContent("NFO:NIFTY26NOVFUT · exchange prices");
  expect(within(dialog).getAllByRole("button").map(b => b.textContent)).toEqual(expect.arrayContaining(["1m", "3m", "5m", "10m", "15m", "30m", "1h", "1D"]));
  fireEvent.click(within(dialog).getByRole("button", { name: "30m" }));
  expect(api.candles).toHaveBeenLastCalledWith("nifty-fut", "30minute", expect.anything());
  // The candle under the cursor (the latest one until the mouse moves).
  expect(await within(dialog).findByTestId("chart-legend")).toHaveTextContent("O 100.00 H 101.00 L 99.00 C 100.50");
  // Chart type: the price series is rebuilt as a line.
  expect(detailChart().live.map(item => item.kind)).toContain("candlestick");
  fireEvent.click(within(dialog).getByRole("button", { name: "Line" }));
  expect(detailChart().live.map(item => item.kind)).toContain("line");
  expect(detailChart().live.map(item => item.kind)).not.toContain("candlestick");
  // Indicators: RSI goes in its own pane; volume is offered only where there is traded volume.
  fireEvent.click(within(dialog).getByRole("button", { name: /^Indicators/ }));
  expect(screen.getByRole("menuitem", { name: /Volume/ })).toHaveAttribute("aria-disabled", "true");
  expect(screen.getByRole("menuitem", { name: /Volume/ })).toHaveTextContent("Not available: no traded volume for an index");
  fireEvent.click(screen.getByRole("menuitem", { name: /RSI 14/ }));
  expect(detailChart().live.some(item => item.pane === 1)).toBe(true);
  expect(within(dialog).getByTestId("chart-legend")).toHaveTextContent("RSI 14 --");   // named in the readout; one candle is too few for a value
  expect(JSON.parse(localStorage.getItem("samatryx-chart-views"))).toEqual({ "nifty-fut": { type: "line", indicators: ["volume", "rsi"], lines: [] } });
  // Close returns to the six charts.
  fireEvent.keyDown(screen.getByRole("menu"), { key: "Escape" });
  await waitFor(() => expect(screen.queryByRole("menu")).not.toBeInTheDocument());
  await closeChart(dialog);
});

test("each card has TradingView-style tools: candle sizes with more under the arrow, chart type, indicators, a picture and the candle readout", async () => {
  const api = await setup();
  const crude = screen.getByRole("region", { name: "Crude Oil" });
  const sizes = within(crude).getByRole("group", { name: "Crude Oil candle size" });
  expect(within(sizes).getAllByRole("button").map(b => b.textContent)).toEqual(["1m", "5m", "15m", "1h", "1D"]);
  // More candle sizes: 30m is picked from the menu and then shown with the others.
  fireEvent.click(within(crude).getByRole("button", { name: "More candle sizes" }));
  expect(screen.getAllByRole("menuitem").map(item => item.textContent)).toEqual(["1m", "3m", "5m", "10m", "15m", "30m", "1h", "1D"]);
  fireEvent.click(screen.getByRole("menuitem", { name: "30m" }));
  expect(api.candles).toHaveBeenLastCalledWith("crude-oil", "30minute", expect.anything());
  expect(within(sizes).getByRole("button", { name: "30m" })).toHaveAttribute("aria-pressed", "true");
  // The readout over the chart (O H L C of the latest candle).
  expect(await within(crude).findByTestId("chart-legend")).toHaveTextContent("O 100.00 H 101.00 L 99.00 C 100.50");
  // Chart type.
  fireEvent.click(within(crude).getByRole("button", { name: "Chart type: Candles" }));
  fireEvent.click(screen.getByRole("menuitem", { name: "Area" }));
  expect(within(crude).getByRole("button", { name: "Chart type: Area" })).toBeInTheDocument();
  // Indicators.
  fireEvent.click(within(crude).getByRole("button", { name: /^Indicators/ }));
  fireEvent.click(screen.getByRole("menuitem", { name: /EMA 50/ }));
  expect(JSON.parse(localStorage.getItem("samatryx-chart-views"))).toEqual({ "crude-oil": { type: "area", indicators: ["volume", "ema50"], lines: [] } });
  fireEvent.keyDown(screen.getByRole("menu"), { key: "Escape" });
  await waitFor(() => expect(screen.queryByRole("menu")).not.toBeInTheDocument());
  // A picture of the card's chart.
  const click = jest.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
  fireEvent.click(within(crude).getByRole("button", { name: "Save a picture of the chart" }));
  expect(click).toHaveBeenCalledTimes(1);
  click.mockRestore();
  // Full screen opens with the card's choices.
  const dialog = await openChart("Crude Oil");
  expect(within(dialog).getByRole("button", { name: "30m" })).toHaveAttribute("aria-pressed", "true");
  expect(within(dialog).getByRole("button", { name: "Area" })).toHaveAttribute("aria-pressed", "true");
  expect(within(dialog).getByRole("button", { name: /^Indicators/ })).toHaveTextContent("Indicators (1)");   // EMA 50; one candle has no volume
});

test("horizontal lines: pick the tool, click the chart, and the line is kept for that chart", async () => {
  await setup();
  let dialog = await openChart("Crude Oil");
  fireEvent.click(within(dialog).getByRole("button", { name: /Horizontal line/ }));
  expect(within(dialog).getByRole("status")).toHaveTextContent("Click on the chart to place a horizontal line.");
  act(() => { detailChart().clicks.forEach(handler => handler({ point: { x: 40, y: 120 }, time: T })); });
  const price = detailChart().live[0];
  expect(price.createPriceLine).toHaveBeenCalledWith(expect.objectContaining({ price: 25123.46 }));
  const savedLines = () => JSON.parse(localStorage.getItem("samatryx-chart-views"))["crude-oil"].lines;
  expect(savedLines()).toEqual([25123.46]);
  expect(within(dialog).getByRole("button", { name: /Horizontal line/ })).toHaveAttribute("aria-pressed", "false");   // one line per click of the tool
  // Clicking the chart without the tool adds nothing.
  act(() => { detailChart().clicks.forEach(handler => handler({ point: { x: 40, y: 150 } })); });
  expect(savedLines()).toHaveLength(1);
  // A screenshot is a PNG of the chart.
  const click = jest.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
  fireEvent.click(within(dialog).getByRole("button", { name: "Save a picture of the chart" }));
  expect(detailChart().takeScreenshot).toHaveBeenCalled();
  expect(click).toHaveBeenCalledTimes(1);
  click.mockRestore();
  await closeChart(dialog);
  // Opened again, the line is still there; Clear lines removes it.
  dialog = await openChart("Crude Oil");
  expect(detailChart().live[0].createPriceLine).toHaveBeenCalledWith(expect.objectContaining({ price: 25123.46 }));
  fireEvent.click(within(dialog).getByRole("button", { name: "Clear lines (1)" }));
  expect(savedLines()).toEqual([]);
});

test("the Dow chart opens full screen with TradingView's own tools", async () => {
  await setup();
  const dialog = await openChart("Dow Futures");
  const frame = within(dialog).getByTitle("Dow futures chart (US30) from TradingView, full screen");
  expect(frame.getAttribute("src")).toContain("hidesidetoolbar=0");
  expect(frame.getAttribute("src")).toContain("withdateranges=1");
  expect(within(dialog).queryByRole("button", { name: /^Indicators/ })).not.toBeInTheDocument();
});

test("time labels: the date where a new day starts, the clock inside a day", () => {
  const nineFifteen = 1797824700;   // 09:15 IST
  expect(tickText(nineFifteen, 2, "15minute")).toMatch(/^\d{1,2} [A-Z][a-z]{2}$/);
  expect(tickText(nineFifteen, 3, "15minute")).toBe("09:15");
  expect(tickText(nineFifteen, 3, "day")).toMatch(/^\d{1,2} [A-Z][a-z]{2}$/);
  expect(timeText(nineFifteen, "15minute")).toMatch(/^\d{1,2} [A-Z][a-z]{2} 09:15$/);
  expect(timeText(nineFifteen, "day")).toMatch(/^\d{1,2} [A-Z][a-z]{2} \d{4}$/);
});
