import React from "react";
import { fireEvent, render, screen } from "@testing-library/react";
import { createChart } from "lightweight-charts";
import { CHART } from "../ui/brand";
import EquityChart from "./equityChart";
import { ThemeProvider, useTheme } from "../theme";

jest.mock("lightweight-charts", () => ({ createChart: jest.fn(), CandlestickSeries: "candlestick", LineSeries: "line", HistogramSeries: "histogram", ColorType: { Solid: "solid" } }));
const Toggle = () => { const { toggleTheme } = useTheme(); return <button onClick={toggleTheme}>Theme</button>; };

test("switching to dark mode recolors the chart without discarding its zoom or data", () => {
  localStorage.clear();
  const price = { setData: jest.fn(), applyOptions: jest.fn() };
  const volume = { ...price, setData: jest.fn(), applyOptions: jest.fn(), priceScale: () => ({ applyOptions: jest.fn() }) };
  const fitContent = jest.fn();
  const chart = { addSeries: type => type === "line" ? price : volume, applyOptions: jest.fn(), timeScale: () => ({ fitContent }), subscribeCrosshairMove: jest.fn(), remove: jest.fn() };
  createChart.mockReturnValue(chart);
  const originalObserver = window.ResizeObserver;
  window.ResizeObserver = class { observe() {} disconnect() {} };
  try {
    const view = render(<ThemeProvider><Toggle /><EquityChart contract={{ id: "test", symbol: "TEST", underlying: "TEST" }} candles={[{ time: 1234, close: 100, volume: 5 }]} /></ThemeProvider>);
    expect(chart.applyOptions).toHaveBeenLastCalledWith(expect.objectContaining({ layout: expect.objectContaining({ background: { type: "solid", color: CHART.light.background } }) }));
    fireEvent.click(screen.getByRole("button", { name: "Theme" }));
    expect(chart.applyOptions).toHaveBeenLastCalledWith(expect.objectContaining({ layout: expect.objectContaining({ background: { type: "solid", color: CHART.dark.background } }) }));
    expect(price.applyOptions).toHaveBeenLastCalledWith({ color: CHART.dark.price });
    expect(createChart).toHaveBeenCalledTimes(1);
    expect(fitContent).toHaveBeenCalledTimes(1);
    expect(price.setData).toHaveBeenCalledTimes(1);
    view.unmount();
    expect(chart.remove).toHaveBeenCalledTimes(1);
  } finally { window.ResizeObserver = originalObserver; delete document.documentElement.dataset.theme; }
});

test("terminal renders actual OHLC candles on the light chart and closes on demand", () => {
  const price = { setData: jest.fn(), applyOptions: jest.fn() };
  const volume = { setData: jest.fn(), applyOptions: jest.fn(), priceScale: () => ({ applyOptions: jest.fn() }) };
  const chart = { addSeries: jest.fn(type => type === "candlestick" ? price : volume), applyOptions: jest.fn(), timeScale: () => ({ fitContent: jest.fn() }), subscribeCrosshairMove: jest.fn(), remove: jest.fn() };
  createChart.mockReturnValue(chart);
  const originalObserver = window.ResizeObserver;
  window.ResizeObserver = class { observe() {} disconnect() {} };
  const onClose = jest.fn();
  try {
    const view = render(<EquityChart contract={{ id: "test", symbol: "TEST", underlying: "TEST" }} candles={[{ time: 1234, open: 99, high: 102, low: 98, close: 100, volume: 5 }]} terminal onClose={onClose} />);
    expect(chart.addSeries).toHaveBeenCalledWith("candlestick", expect.anything());
    expect(price.setData).toHaveBeenCalledWith([{ time: 1234, open: 99, high: 102, low: 98, close: 100 }]);
    expect(chart.applyOptions).toHaveBeenLastCalledWith(expect.objectContaining({ layout: expect.objectContaining({ background: { type: "solid", color: CHART.light.background } }) }));
    fireEvent.click(screen.getByRole("button", { name: "Collapse chart panel" }));
    expect(onClose).toHaveBeenCalledTimes(1);
    view.unmount();
  } finally { window.ResizeObserver = originalObserver; }
});

test("refreshed candles update the chart in place, keeping the zoom, and the interval buttons call back", () => {
  const price = { setData: jest.fn(), applyOptions: jest.fn() };
  const volume = { setData: jest.fn(), applyOptions: jest.fn(), priceScale: () => ({ applyOptions: jest.fn() }) };
  const fitContent = jest.fn();
  const chart = { addSeries: jest.fn(type => type === "histogram" ? volume : price), applyOptions: jest.fn(), timeScale: () => ({ fitContent }), subscribeCrosshairMove: jest.fn(), remove: jest.fn() };
  createChart.mockClear();
  createChart.mockReturnValue(chart);
  const onInterval = jest.fn();
  const contract = { id: "test", symbol: "TEST", underlying: "TEST" };
  const view = render(<EquityChart contract={contract} candles={[{ time: 60, close: 100, volume: 5 }]} interval="5" onInterval={onInterval} />);
  view.rerender(<EquityChart contract={contract} candles={[{ time: 60, close: 100, volume: 5 }, { time: 120, close: 101, volume: 3 }]} interval="5" onInterval={onInterval} />);
  expect(createChart).toHaveBeenCalledTimes(1);
  expect(price.setData).toHaveBeenLastCalledWith([{ time: 60, value: 100 }, { time: 120, value: 101 }]);
  expect(fitContent).toHaveBeenCalledTimes(1);
  const intervals = screen.getByRole("group", { name: "Chart interval" });
  expect([...intervals.querySelectorAll("button")].map(button => button.textContent)).toEqual(["1m", "5m", "15m", "1D"]);
  expect(screen.getByRole("button", { name: "5m" })).toHaveAttribute("aria-pressed", "true");
  fireEvent.click(screen.getByRole("button", { name: "1D" }));
  expect(onInterval).toHaveBeenCalledWith("day");
  // A new interval builds a new chart, fitted to its own data.
  view.rerender(<EquityChart contract={contract} candles={[{ time: 86400, close: 99, volume: 9 }]} interval="day" onInterval={onInterval} />);
  expect(createChart).toHaveBeenCalledTimes(2);
  expect(fitContent).toHaveBeenCalledTimes(2);
  expect(screen.getByRole("region", { name: "TEST chart" })).toHaveTextContent("Daily");
  view.unmount();
});
