import React from "react";
import { act, render, screen } from "@testing-library/react";
import MainPage from "./components/mainPage";
import { GlobalCues } from "./components/globalCues";
import { chartOn } from "./dashboardData";
import { DEFAULT_SWITCHES, getSwitches, indexOn, setSwitches } from "./switches";

jest.mock("./components/dashboard", () => ({ __esModule: true, default: () => <h1>Index dashboard</h1> }));
jest.mock("./components/home", () => ({ __esModule: true, default: ({ market }) => <h1>Home · {market}</h1> }));
jest.mock("./components/commodityDetails", () => ({ __esModule: true, default: () => <h2>Commodity details</h2> }));
jest.mock("./components/liveDashboard", () => ({ __esModule: true, default: () => <h2>Live charts</h2> }));
jest.mock("./components/marketPage", () => ({ __esModule: true, default: () => <h1>Indian market page</h1> }));
jest.mock("lightweight-charts", () => ({ createChart: jest.fn(), LineSeries: "line", CandlestickSeries: "candle", HistogramSeries: "histogram", AreaSeries: "area", ColorType: { Solid: "solid" } }));

afterEach(() => { act(() => setSwitches(DEFAULT_SWITCHES)); window.history.replaceState(null, "", "/"); localStorage.clear(); });

test("A1: with MCX off the Commodity market disappears and the Indian market shows", async () => {
  localStorage.setItem("samatryx-market", "commodity");
  window.history.replaceState(null, "", "/#index");
  await act(async () => { render(<MainPage username="demo" />); });
  expect(screen.getByRole("group", { name: "Choose market" })).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "Home · commodity" })).toBeInTheDocument();
  await act(async () => setSwitches({ mcx: false }));
  expect(screen.queryByRole("group", { name: "Choose market" })).not.toBeInTheDocument();
  expect(await screen.findByRole("heading", { name: "Indian market page" })).toBeInTheDocument();
});

test("A1: global prices and MCX charts follow their switches", () => {
  const { container, rerender } = render(<GlobalCues height={300} />);
  expect(container.querySelector("iframe")).not.toBeNull();
  act(() => setSwitches({ globalPrices: false }));
  rerender(<GlobalCues height={300} />);
  expect(container.querySelector("iframe")).toBeNull();
  expect(chartOn("dow", getSwitches())).toBe(false);
  expect(chartOn("crude-oil", { ...getSwitches(), mcx: false })).toBe(false);
  expect(chartOn("nifty-fut", getSwitches())).toBe(true);
});

test("A1: SENSEX and BANKEX follow the BSE switch", () => {
  expect(indexOn("sensex")).toBe(true);
  act(() => setSwitches({ bse: false }));
  expect([indexOn("sensex"), indexOn("bankex"), indexOn("nifty")]).toEqual([false, false, true]);
});
