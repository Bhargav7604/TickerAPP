import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { DEFAULT_SWITCHES, setSwitches } from "../switches";
import Dashboard from "./dashboard";
import { makeDesignData, PREVIEW_TIME } from "../designFixtures";

// Swing alerts are off by default (A6); most tests here cover how the tab behaves when an admin turns them on.
beforeEach(() => act(() => setSwitches({ swingAlerts: true })));
afterEach(() => { localStorage.removeItem("samatryx-market-layout"); act(() => setSwitches(DEFAULT_SWITCHES)); });

const setup = extra => {
  const props = { ...makeDesignData(), handleContractMonthChange: jest.fn(), handleDashboardRefresh: jest.fn(), ...extra };
  return { props, ...render(<Dashboard {...props} />) };
};

test("A6: with swing alerts switched off there is no Swing alerts tab", () => {
  act(() => setSwitches({ swingAlerts: false }));
  setup();
  expect(screen.queryByRole("tab", { name: /Swing alerts/ })).not.toBeInTheDocument();
  expect(screen.getByRole("tab", { name: "Snapshots" })).toHaveAttribute("aria-selected", "true");
});

test("renders one comparison table with real metric units and selects the charted index", () => {
  setup();
  const comparison = screen.getByRole("region", { name: "Index comparison" });
  expect(within(comparison).getAllByRole("article")).toHaveLength(3);
  expect(within(comparison).getAllByText("Away from VWAP")).toHaveLength(3);
  fireEvent.click(screen.getByRole("button", { name: "Chart banknifty" }));
  expect(screen.getByLabelText("chart index")).toHaveValue("banknifty");
  expect(screen.getByRole("button", { name: "Chart banknifty" })).toHaveAttribute("aria-pressed", "true");
});

test("month controls delegate changes and never combine another contract's snapshots", () => {
  const { props, rerender } = setup();
  fireEvent.click(screen.getByRole("button", { name: "Next", exact: true }));
  expect(props.handleContractMonthChange).toHaveBeenCalledWith("next");
  const next = makeDesignData("next");
  rerender(<Dashboard {...next} chartHistory={props.chartHistory} />);
  expect(screen.getByText("No snapshots in this window")).toBeInTheDocument();
  expect(screen.queryByText("NIFTY26OCTFUT")).not.toBeInTheDocument();
});

test("activity tabs expose the entire session and filter snapshots independently from the chart", () => {
  setup();
  fireEvent.click(screen.getByRole("tab", { name: "Snapshots" }));
  expect(screen.getByRole("tab", { name: "Snapshots" })).toHaveAttribute("aria-selected", "true");
  const table = screen.getByRole("table", { name: "Recent snapshots across all indices" });
  expect(within(table).getAllByRole("row")).toHaveLength(205);
  fireEvent.change(screen.getByLabelText("recent snapshots index"), { target: { value: "sensex" } });
  expect(within(table).getAllByRole("row")).toHaveLength(69);
  expect(within(table).getAllByText("09:00")).toHaveLength(1);
  expect(screen.getByLabelText("chart index")).toHaveValue("nifty");
});

test("activity tab keyboard controls keep focus and selection aligned", () => {
  setup();
  const alerts = screen.getByRole("tab", { name: "Swing alerts" });
  alerts.focus();
  fireEvent.keyDown(alerts, { key: "ArrowRight" });
  expect(screen.getByRole("tab", { name: "Snapshots" })).toHaveFocus();
  fireEvent.keyDown(document.activeElement, { key: "Home" });
  expect(alerts).toHaveFocus();
});

test("chart keyboard inspection shows selected time, index, net lots, and ratio", () => {
  setup();
  fireEvent.keyDown(screen.getByRole("group", { name: /five-minute chart/ }), { key: "End" });
  const readout = screen.getByLabelText("Selected chart sample");
  expect(readout).toHaveTextContent("14:35");
  expect(readout).toHaveTextContent("25,206.8");
  expect(readout).toHaveTextContent("+1,262");
  fireEvent.change(screen.getByLabelText("chart right metric"), { target: { value: "ratio" } });
  fireEvent.keyDown(screen.getByRole("group", { name: /five-minute chart/ }), { key: "End" });
  expect(readout).toHaveTextContent("Ratio");
  expect(readout).toHaveTextContent("1.18");
});

test("chart supports touch/pointer selection without needing a hover", () => {
  setup();
  const svg = screen.getByRole("img", { name: /NIFTY FUT OCT and/ });
  jest.spyOn(svg, "getBoundingClientRect").mockReturnValue({ left: 0, top: 0, width: 800, height: 304 });
  fireEvent(svg, new MouseEvent("pointerdown", { bubbles: true, clientX: 740 }));
  expect(screen.getByLabelText("Selected chart sample")).toHaveTextContent("+1,262");
});

test("five-minute axis and full-session range remain available", () => {
  setup();
  fireEvent.change(screen.getByLabelText("chart time range"), { target: { value: "full" } });
  const svg = screen.getByRole("img", { name: /NIFTY FUT OCT and/ });
  expect(within(svg).getByText("09:00")).toBeInTheDocument();
  expect(within(svg).getByText("09:05")).toBeInTheDocument();
  expect(within(svg).getByText("15:30")).toBeInTheDocument();
});

test("a closed market or stopped feed keeps the last prices on screen", () => {
  // 21 Dec 2026: the last price where the market closed stays, never a dash, with no "reconnecting" banner.
  setup({ feedStatus: "offline", spotPrices: {} });
  const comparison = screen.getByRole("region", { name: "Index comparison" });
  const nifty = within(comparison).getByRole("article", { name: /^NIFTY FUT [A-Z]{3} overview$/ });
  expect(nifty.querySelector(".market-card-price b")).not.toHaveTextContent(/^\-$/);
  expect(nifty.querySelector('[data-column="netLots"] dd')).not.toHaveTextContent(/^\-$/);
  expect(screen.queryByText(/Reconnecting/)).not.toBeInTheDocument();
});

test("snapshot preview groups each index over the matching futures and net-lot columns", () => {
  setup();
  const preview = screen.getByRole("region", { name: "Five-minute snapshot preview" });
  const rows = within(preview).getAllByRole("row");
  const groups = within(rows[0]).getAllByRole("columnheader");
  expect(groups.map(header => header.textContent)).toEqual(["Time", "Nifty", "Banknifty", "Sensex"]);
  expect(groups[0]).toHaveAttribute("scope", "col");
  expect(groups[0]).toHaveAttribute("rowspan", "2");
  groups.slice(1).forEach(header => {
    expect(header).toHaveAttribute("scope", "colgroup");
    expect(header).toHaveAttribute("colspan", "2");
  });
  const metrics = within(rows[1]).getAllByRole("columnheader");
  expect(metrics.map(header => header.textContent)).toEqual(["Futures", "Net lots", "Futures", "Net lots", "Futures", "Net lots"]);
  metrics.forEach(header => expect(header).toHaveAttribute("scope", "col"));
  expect(within(rows[2]).getByRole("rowheader")).toHaveTextContent("14:35");
  expect(within(rows[2]).getAllByRole("cell").map(cell => cell.textContent)).toEqual([
    "25,206.8", "▲\u00a0+1,262", "56,842.5", "▼\u00a0-438", "82,614.7", "▲\u00a0+214",
  ]);
});

test("swing alerts use each index's own threshold, count exact matches and list without popup alerts", () => {
  const data = makeDesignData();
  const series = (key, lots) => lots.map((netLots, i) => ({ symbol: data.settings.symbols[key].symbol,
    time: PREVIEW_TIME - (lots.length - 1 - i) * 300000, indexLevel: 100, netLots, ratio: 1 }));
  setup({
    settings: { ...data.settings, alertsEnabled: false, alertLotThresholds: { nifty: 400, banknifty: 400, sensex: 40 } },
    chartHistory: { nifty: series("nifty", [0, 399, 0]), banknifty: series("banknifty", [0, -400]), sensex: series("sensex", [0, 44, 30]) },
  });
  const panel = screen.getByRole("tabpanel");
  expect(within(panel).getByText("Banknifty 5-min lot swing")).toBeInTheDocument();
  expect(within(panel).getByText("Sensex 5-min lot swing")).toBeInTheDocument();
  expect(within(panel).queryByText("Nifty 5-min lot swing")).not.toBeInTheDocument();
  expect(within(panel).getByText(/SENSEX 40 lots or more/)).toBeInTheDocument();
  expect(screen.getByRole("tab", { name: "Swing alerts" })).toHaveTextContent("2");
});

test("live swing alerts are listed at once, merge into their window and the newest is highlighted", () => {
  const data = makeDesignData();
  const series = (key, lots) => lots.map((netLots, i) => ({ symbol: data.settings.symbols[key].symbol,
    time: PREVIEW_TIME - (lots.length - 1 - i) * 300000, indexLevel: 100, netLots, ratio: 1 }));
  const sensex = series("sensex", [0, 44, 30]);
  const banknifty = series("banknifty", [0, -400]);
  const live = { indexKey: "sensex", indexName: "Sensex", symbol: sensex[2].symbol, previousTime: sensex[2].time,
    time: sensex[2].time + 60000, previousNetLots: 30, currentNetLots: 154, swingLots: 124, threshold: 40 };
  const merged = { indexKey: "banknifty", indexName: "Banknifty", symbol: banknifty[0].symbol, previousTime: banknifty[0].time,
    time: banknifty[0].time + 120000, previousNetLots: 0, currentNetLots: -420, swingLots: -420, threshold: 400 };
  setup({
    settings: { ...data.settings, alertsEnabled: true, alertLotThresholds: { nifty: 400, banknifty: 400, sensex: 40 } },
    chartHistory: { nifty: series("nifty", [0, 0]), banknifty, sensex },
    swingAlerts: [merged, live],
  });
  const panel = screen.getByRole("tabpanel");
  expect(within(panel).getByText(/Sound alerts are on/)).toBeInTheDocument();
  const latest = panel.querySelectorAll(".side-row.is-latest");
  expect(latest).toHaveLength(1);
  expect(latest[0]).toHaveTextContent("Latest");
  expect(latest[0]).toHaveTextContent("Live");
  expect(latest[0]).toHaveTextContent("▲ +30 → ▲ +154 lots");
  expect(latest[0]).toHaveTextContent("▲ +124 lots");
  const bank = within(panel).getByText("Banknifty 5-min lot swing").closest(".side-row");
  expect(bank).not.toHaveClass("is-latest");
  expect(bank).toHaveTextContent(/0 → ▼ -400 lots · alert at \d\d:\d\d/);
  expect(screen.getByRole("tab", { name: "Swing alerts" })).toHaveTextContent("3");
});

test("the chart switches between candles, line, area and columns and remembers the choice", () => {
  localStorage.clear();
  setup();
  const types = screen.getByRole("group", { name: "chart type" });
  expect(within(types).getAllByRole("button").map(button => button.textContent)).toEqual(["Candles", "Line", "Area", "Columns"]);
  expect(within(types).getByRole("button", { name: "Candles" })).toHaveAttribute("aria-pressed", "true");
  expect(screen.getByText("Candles built from 5-minute snapshots")).toBeInTheDocument();
  const svg = () => screen.getByRole("img", { name: /NIFTY FUT OCT and/ });
  expect(svg().querySelectorAll("rect").length).toBeGreaterThan(5);
  fireEvent.click(within(types).getByRole("button", { name: "Columns" }));
  expect(svg().querySelectorAll("rect").length).toBeGreaterThan(5);
  expect(screen.getByText("Net lots up")).toBeInTheDocument();
  fireEvent.click(within(types).getByRole("button", { name: "Area" }));
  expect(svg().querySelector('path[fill^="url("]')).not.toBeNull();
  fireEvent.click(within(types).getByRole("button", { name: "Line" }));
  expect(svg().querySelectorAll("rect")).toHaveLength(0);
  expect(localStorage.getItem("samatryx-chart-type")).toBe("line");
});

test("candles come from the broker when available and only for the charted contract", async () => {
  localStorage.setItem("samatryx-chart-type", "candles");
  const start = new Date("2026-10-09T14:00:00+05:30").getTime() / 1000;
  const candle = (index, open, close) => ({ time: start + index * 300, open, high: Math.max(open, close) + 10, low: Math.min(open, close) - 10, close, volume: 5 });
  const loadCandles = jest.fn(async () => ({ type: "success", symbol: "NIFTY26OCTFUT", candles: [candle(0, 25150, 25180), candle(1, 25180, 25170)] }));
  setup({ loadCandles });
  expect(await screen.findByText("5-minute futures candles")).toBeInTheDocument();
  expect(loadCandles).toHaveBeenCalledWith("nifty", "current", expect.anything());
  expect(screen.getByRole("img", { name: /NIFTY FUT OCT and/ }).querySelectorAll("rect")).toHaveLength(2);
});

test("Market overview switches between cards, rows and columns and remembers the choice", () => {
  const { props, unmount } = setup();
  const layouts = screen.getByRole("group", { name: "Market overview layout" });
  expect(within(layouts).getAllByRole("button").map(button => button.getAttribute("aria-label"))).toEqual(["Cards", "Rows", "Columns"]);
  // Current / Next / Far stays a labelled text switch; the view switch is icons only.
  expect(within(screen.getByRole("group", { name: "contract month" })).getByRole("button", { name: "Current" })).toHaveAttribute("aria-pressed", "true");
  expect(within(layouts).getByRole("button", { name: "Cards" })).toHaveTextContent("");
  expect(within(layouts).getByRole("button", { name: "Cards" })).toHaveAttribute("aria-pressed", "true");
  expect(within(screen.getByRole("region", { name: "Index comparison" })).getAllByRole("article")).toHaveLength(3);

  fireEvent.click(within(layouts).getByRole("button", { name: "Rows" }));
  const byIndex = screen.getByRole("table", { name: "Index comparison by index" });
  const rows = within(byIndex).getAllByRole("row");
  expect(rows).toHaveLength(4);
  expect(within(rows[0]).getByRole("columnheader", { name: "Away from VWAP (pts)" })).toBeInTheDocument();
  expect(within(rows[2]).getByRole("button", { name: "Chart banknifty" })).toBeInTheDocument();
  expect(rows[1].querySelector('[data-column="difference"]')).toHaveTextContent("+56.6");
  fireEvent.click(within(rows[3]).getByRole("button", { name: "Chart sensex" }));
  expect(screen.getByLabelText("chart index")).toHaveValue("sensex");
  expect(within(rows[3]).getByRole("button", { name: "Chart sensex" })).toHaveAttribute("aria-pressed", "true");

  fireEvent.click(within(layouts).getByRole("button", { name: "Columns" }));
  const byMetric = screen.getByRole("table", { name: "Index comparison by metric" });
  expect(within(byMetric).getAllByRole("columnheader")).toHaveLength(4);
  const vwap = within(byMetric).getByRole("rowheader", { name: "Away from VWAP (pts)" }).closest("tr");
  expect(within(vwap).getAllByRole("cell")).toHaveLength(3);
  expect(within(byMetric).getByRole("button", { name: "Chart sensex" })).toHaveAttribute("aria-pressed", "true");
  expect(localStorage.getItem("samatryx-market-layout")).toBe("columns");

  unmount();
  render(<Dashboard {...props} />);
  expect(screen.getByRole("table", { name: "Index comparison by metric" })).toBeInTheDocument();
});

