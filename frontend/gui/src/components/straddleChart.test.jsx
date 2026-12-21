import React from "react";
import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { createChart, createSeriesMarkers } from "lightweight-charts";
import StraddleChart from "./straddleChart";
import { makeStraddlePayload, makeWatchPayload } from "../straddleFixtures";

jest.mock("lightweight-charts", () => ({
  createChart: jest.fn(), createSeriesMarkers: jest.fn(), createTextWatermark: jest.fn(),
  LineSeries: "line", CandlestickSeries: "candle", ColorType: { Solid: "solid" },
}));

let charts;
beforeEach(() => {
  jest.useFakeTimers("modern");
  jest.setSystemTime(new Date("2026-11-23T11:20:30+05:30"));
  localStorage.clear();
  charts = [];
  createChart.mockImplementation(() => {
    const chart = { series: [], timeScale: jest.fn(() => ({ fitContent: jest.fn(), getVisibleLogicalRange: () => ({ from: 0, to: 100 }), setVisibleLogicalRange: jest.fn() })),
      addSeries: jest.fn((type, options) => {
        const series = { type, options, setData: jest.fn(), applyOptions: jest.fn(), createPriceLine: jest.fn(price => ({ price })), removePriceLine: jest.fn() };
        chart.series.push(series);
        return series;
      }),
      applyOptions: jest.fn(), priceScale: () => ({ applyOptions: jest.fn() }), panes: () => [{}], subscribeCrosshairMove: jest.fn(), remove: jest.fn(),
      takeScreenshot: jest.fn() };
    charts.push(chart);
    return chart;
  });
  createSeriesMarkers.mockImplementation(() => ({ setMarkers: jest.fn() }));
  require("lightweight-charts").createTextWatermark.mockImplementation(() => ({ applyOptions: jest.fn() }));
});
afterEach(() => { jest.useRealTimers(); });

function makeApi(overrides = {}) {
  return {
    expiries: jest.fn(async () => ({ type: "success", expiries: ["2026-11-24", "2026-12-01", "2026-12-08"], recorded: ["2026-11-24"] })),
    load: jest.fn(async (index, expiry) => makeStraddlePayload({ index, expiry, points: 126 })),
    watch: jest.fn(async () => makeWatchPayload()),
    ...overrides,
  };
}
async function renderPage(api = makeApi()) {
  await act(async () => { render(<StraddleChart api={api} />); });
  await act(async () => { jest.advanceTimersByTime(0); });
  return api;
}
const visible = series => series.applyOptions.mock.calls.at(-1)?.[0].visible;

test("the watch strip lists all six indices and switches the main chart", async () => {
  const api = await renderPage();
  const strip = screen.getByRole("group", { name: "Straddle watch" });
  expect(within(strip).getAllByRole("button").map(item => item.querySelector("p").textContent))
    .toEqual(["NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY", "SENSEX", "BANKEX"]);
  expect(within(strip).getAllByRole("button")[0]).toHaveAttribute("aria-pressed", "true");
  expect(api.load).toHaveBeenCalledWith("nifty", "2026-11-24", "", expect.anything());
  await act(async () => { fireEvent.click(within(strip).getAllByRole("button")[5]); });
  await act(async () => { jest.advanceTimersByTime(0); });
  expect(api.expiries).toHaveBeenLastCalledWith("bankex", expect.anything());
  expect(api.load).toHaveBeenLastCalledWith("bankex", "2026-11-24", "", expect.anything());
  expect(screen.getByRole("region", { name: "BANKEX straddle" })).toBeInTheDocument();
  expect(JSON.parse(localStorage.getItem("utraders-straddle-chart")).panels[0]).toBe("bankex");
});

test("stats, three expiries and the strike table with ATM and the lowest straddle", async () => {
  await renderPage();
  const panel = screen.getByRole("region", { name: "NIFTY straddle" });
  const payload = makeStraddlePayload({ index: "nifty", points: 126 });
  const atm = payload.current.rows.find(row => row.key === "ATM").total;
  expect(within(panel).getByTestId("straddle-price")).toHaveTextContent(atm.toLocaleString("en-IN", { minimumFractionDigits: 2 }));
  const stats = within(panel).getByTestId("straddle-stats");
  ["Spot", "Synthetic", "CE · PE", "Avg straddle", "VWAP", "ATM OI", "DTE", "Indicative close", "Last updated"].forEach(label => expect(stats).toHaveTextContent(label));
  // The closing half hour has not started at 11:20.
  expect(stats).toHaveTextContent("starts 15:15–15:45");
  fireEvent.mouseDown(within(panel).getByRole("combobox", { name: "NIFTY expiry" }));
  expect(screen.getAllByRole("option").map(option => option.textContent)).toEqual(["Tue, 24 Nov 2026", "Tue, 01 Dec 2026", "Tue, 08 Dec 2026"]);
  fireEvent.keyDown(screen.getByRole("listbox"), { key: "Escape" });
  const table = within(panel).getByRole("table", { name: "NIFTY strikes" });
  const header = [...table.querySelectorAll("th")].map(cell => cell.textContent);
  expect(header).toEqual(["CE OI", "CE", "Strike", "PE", "PE OI", "Straddle"]);
  const current = table.querySelector('tr[aria-current="true"]');
  expect(current).toHaveTextContent("ATM");
  expect(within(table).getByText("Lowest")).toBeInTheDocument();
  fireEvent.click(within(panel).getByRole("button", { name: "Details" }));
  expect(within(panel).getByRole("table", { name: "Straddle and strangle prices" })).toBeInTheDocument();
});

test("series toggles, intervals, candles, layouts and multiple charts", async () => {
  await renderPage();
  const chart = charts.at(-1);
  // straddle, avg, vwap, spot, synthetic, vix, then the eight strangle lines
  expect(chart.series).toHaveLength(14);
  const [straddle, avg, vwap, spot] = chart.series;
  expect([visible(straddle), visible(avg), visible(vwap), visible(spot)]).toEqual([true, true, true, false]);
  expect(straddle.setData.mock.calls.at(-1)[0]).toHaveLength(126);
  fireEvent.click(screen.getByRole("checkbox", { name: "Spot" }));
  expect(visible(charts.at(-1).series[3])).toBe(true);
  expect(chart.applyOptions).toHaveBeenLastCalledWith({ leftPriceScale: { visible: true } });
  fireEvent.click(screen.getByRole("button", { name: "5m" }));
  expect(charts.at(-1).series[0].setData.mock.calls.at(-1)[0]).toHaveLength(26);
  fireEvent.click(screen.getByRole("button", { name: "Candle" }));
  const candles = charts.at(-1);
  expect(candles.series[0].type).toBe("candle");
  expect(candles.series[0].setData.mock.calls.at(-1)[0][0]).toEqual(expect.objectContaining({ open: expect.any(Number), high: expect.any(Number) }));
  fireEvent.click(screen.getByRole("button", { name: "Table" }));
  expect(screen.queryByRole("img", { name: /NIFTY straddle chart/ })).not.toBeInTheDocument();
  expect(screen.getByRole("table", { name: "NIFTY strikes" })).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Chart" }));
  await act(async () => { fireEvent.click(screen.getByRole("button", { name: "4" })); });
  await act(async () => { jest.advanceTimersByTime(0); });
  expect(["NIFTY", "BANKNIFTY", "SENSEX", "FINNIFTY"].map(label => screen.getByRole("region", { name: `${label} straddle` }))).toHaveLength(4);
  expect(JSON.parse(localStorage.getItem("utraders-straddle-chart"))).toMatchObject({ interval: 5, chartType: "candle", view: "chart", charts: 4 });
}, 15000);   // four charts render here: slow when every suite runs in parallel

test("chart tools zoom and reset, and ATM shifts are marked", async () => {
  await renderPage();
  const tools = within(screen.getAllByRole("toolbar", { name: "Chart tools" })[0]);
  ["Zoom in", "Zoom out", "Reset zoom", "Download chart", "Full screen"].forEach(name => expect(tools.getByRole("button", { name })).toBeInTheDocument());
  const scale = charts.at(-1).timeScale.mock.results.at(-1);
  fireEvent.click(tools.getByRole("button", { name: "Zoom in" }));
  const zoomed = charts.at(-1).timeScale.mock.results.at(-1).value.setVisibleLogicalRange;
  expect(zoomed).toHaveBeenCalledWith({ from: 15, to: 85 });
  expect(scale).toBeDefined();
  const markers = createSeriesMarkers.mock.results.at(-1).value.setMarkers;
  expect(markers.mock.calls.at(-1)[0].length).toBeGreaterThan(0);
  expect(markers.mock.calls.at(-1)[0][0]).toMatchObject({ shape: "circle", position: "aboveBar" });
});

test("A6: a straddle alert is a saved level the server sends once a day when the straddle crosses it", async () => {
  const reply = rules => ({ type: "success", rules, alerts: [], email: "", telegram: false, indexes: [["nifty", "NIFTY"], ["banknifty", "BANKNIFTY"]] });
  const alertsApi = { alerts: jest.fn(async () => reply([])),
    saveAlert: jest.fn(async body => reply(body.remove ? [] : [{ id: 5, kind: "straddle_level", index: body.index, label: "NIFTY", level: Number(body.level) }])) };
  await act(async () => { render(<StraddleChart api={makeApi()} alertsApi={alertsApi} />); });
  expect(screen.getByText("Alert me when the NIFTY ATM straddle crosses")).toBeInTheDocument();
  expect(screen.queryByRole("combobox", { name: "Alert direction" })).not.toBeInTheDocument();   // no above/below
  fireEvent.change(screen.getByRole("textbox", { name: "Alert level" }), { target: { value: "500" } });
  await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Save alert" })); });
  expect(alertsApi.saveAlert).toHaveBeenCalledWith({ kind: "straddle_level", index: "nifty", level: "500" });
  expect(charts.at(-1).series[0].createPriceLine).toHaveBeenCalledWith(expect.objectContaining({ price: 500, title: "Alert" }));
  await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Remove straddle alert 500.00" })); });
  expect(alertsApi.saveAlert).toHaveBeenLastCalledWith({ remove: 5 });
});

test("a failed load says why and the page keeps the other controls", async () => {
  await renderPage(makeApi({ load: jest.fn(async () => { throw new Error("Instrument catalogue unavailable."); }) }));
  expect(screen.getByRole("alert")).toHaveTextContent("Instrument catalogue unavailable.");
  expect(screen.getByRole("group", { name: "Chart settings" })).toBeInTheDocument();
});

test("a hidden tab waits, then loads as soon as it is shown again", async () => {
  const visibility = jest.spyOn(document, "visibilityState", "get").mockReturnValue("hidden");
  const api = await renderPage();
  expect(api.load).not.toHaveBeenCalled();
  expect(api.watch).not.toHaveBeenCalled();
  visibility.mockReturnValue("visible");
  await act(async () => { document.dispatchEvent(new Event("visibilitychange")); });
  await act(async () => { jest.advanceTimersByTime(0); });
  expect(api.watch).toHaveBeenCalledTimes(1);
  expect(api.load).toHaveBeenCalledTimes(1);
  expect(screen.getByTestId("straddle-price")).toBeInTheDocument();
  visibility.mockRestore();
});
