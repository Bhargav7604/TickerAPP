import React from "react";
import { act, render, screen, within } from "@testing-library/react";
import MainPage from "./mainPage";
import IndexDesk from "./indexDesk";
import { searchTabs, NAV_ITEMS } from "./navbar";
import { ThemeProvider, THEME_KEY } from "../theme";
import { DEFAULT_SWITCHES, setSwitches } from "../switches";

jest.mock("./dashboard", () => ({ __esModule: true, default: () => <h1>Index dashboard</h1> }));
jest.mock("./home", () => ({ __esModule: true, default: () => <h1>Index Analysis page</h1> }));
jest.mock("lightweight-charts", () => ({ createChart: jest.fn(), LineSeries: "line", CandlestickSeries: "candle", HistogramSeries: "histogram", AreaSeries: "area", ColorType: { Solid: "solid" } }));

afterEach(() => { act(() => setSwitches(DEFAULT_SWITCHES)); window.history.replaceState(null, "", "/"); localStorage.clear(); });

const tabs = () => within(screen.getByRole("tablist", { name: "Indices tabs" })).getAllByRole("tab").map(tab => tab.textContent);

test("the Index desk tab sits beside Index Analysis, only while its switch is on", async () => {
  window.history.replaceState(null, "", "/#indices/desk");
  await act(async () => { render(<MainPage username="demo" />); });
  // Off: a saved link opens Index Analysis, and neither the tabs nor the menu search name the page.
  expect(screen.getByRole("heading", { name: "Index Analysis page" })).toBeInTheDocument();
  expect(tabs()).toEqual(["Index Analysis", "Index Stocks", "Levels and session phases"]);
  expect(searchTabs(NAV_ITEMS, "index desk")).toEqual([]);

  await act(async () => setSwitches({ indexDesk: true }));
  expect(tabs()).toEqual(["Index Analysis", "Index desk", "Index Stocks", "Levels and session phases"]);
  expect(await screen.findByTitle("Index desk")).toHaveAttribute("src", "/index-desk.html?theme=light");
  expect(searchTabs(NAV_ITEMS, "index desk").map(([id]) => id)).toEqual(["index-desk"]);

  await act(async () => setSwitches({ indexDesk: false }));
  expect(screen.queryByTitle("Index desk")).not.toBeInTheDocument();
});

test("the frame follows the dark look and may keep the screen on", () => {
  localStorage.setItem(THEME_KEY, "dark");
  render(<ThemeProvider><IndexDesk /></ThemeProvider>);
  const frame = screen.getByTitle("Index desk");
  expect(frame).toHaveAttribute("src", "/index-desk.html?theme=dark");
  expect(frame).toHaveAttribute("allow", "screen-wake-lock");
});
