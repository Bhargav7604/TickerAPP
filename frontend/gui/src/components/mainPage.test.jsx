import React from "react";
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import MainPage from "./mainPage";

jest.mock("./dashboard", () => ({ __esModule: true, default: () => <h1>Index dashboard</h1> }));
jest.mock("./home", () => ({ __esModule: true, default: ({ api, details, onOpenStocks, market }) => <div>
  <p>Market: {market}</p>
  <button onClick={() => api.decision()}>Load cards</button>
  {details}{onOpenStocks && <button onClick={() => onOpenStocks("sensex")}>See SENSEX stocks</button>}</div> }));
jest.mock("./straddleChart", () => ({ __esModule: true, default: ({ api }) => <h1>Straddle Chart / {api.name}</h1> }));
jest.mock("./commodityDetails", () => ({ __esModule: true, default: ({ api }) => <h2>Commodity details / {api.name}</h2> }));
jest.mock("./indexStocks", () => ({ __esModule: true, default: ({ api }) => <h1>Index Stocks / {api.name}</h1> }));
jest.mock("./settings", () => ({ __esModule: true, default: () => <h1>Settings</h1> }));
jest.mock("./equity", () => ({ __esModule: true, default: ({ indexOptions, api, straddleApi }) => <><h1>{indexOptions ? "Index Options" : "Equity"} / {api.name}</h1>{straddleApi && <p>Straddles tab</p>}</> }));
jest.mock("./oiAnalysis", () => ({ __esModule: true, default: ({ api, initialTab }) => <h1>OI Analysis / {api.name} / {initialTab}</h1> }));
jest.mock("./liveDashboard", () => ({ __esModule: true, default: ({ api }) => <h1>Live Charts / {api.name}</h1> }));
jest.mock("./footprint", () => ({ __esModule: true, default: ({ api }) => <h1>Footprint / {api.name}</h1> }));
jest.mock("./marketPage", () => ({ __esModule: true, default: ({ api }) => <h1>Market / {api.name}</h1> }));
jest.mock("./moneyFlow", () => ({ __esModule: true, default: ({ api }) => <h1>Money Flow / {api.name}</h1> }));
jest.mock("./intraday", () => ({ __esModule: true, default: ({ api, part }) => <h1>Intraday / {api.name} / {part}</h1> }));
jest.mock("./tools", () => ({ __esModule: true, default: ({ api }) => <h1>Tools / {api.name}</h1> }));
jest.mock("./marketHolidays", () => ({ __esModule: true, default: () => <h1>Market Holidays page</h1> }));
jest.mock("./news", () => ({ __esModule: true, default: ({ api, boardApi }) => <h1>News / {api.name} / {boardApi.name}</h1> }));

afterEach(() => { window.history.replaceState(null, "", "/"); localStorage.removeItem("samatryx-market"); });

const openMenu = async () => {
  fireEvent.click(await screen.findByRole("button", { name: "Open menu" }));
  return within(await screen.findByRole("navigation", { name: "Main navigation" }));
};

const ALL = { equityApi: { name: "stocks" }, indexOptionsApi: { name: "indices" }, boardApi: { name: "board" }, oiApi: { name: "oi" },
  straddleApi: { name: "straddles" }, dashboardApi: { name: "charts" }, indexStocksApi: { name: "constituents" }, newsApi: { name: "feeds" }, footprintApi: { name: "volume" } };
const tabsOf = name => within(screen.getByRole("tablist", { name: `${name} tabs` })).getAllByRole("tab").map(tab => tab.textContent);
const openTab = name => fireEvent.click(screen.getByRole("tab", { name }));

test("C5: the menu has the eight pages of the table, and Settings sits under the profile button", async () => {
  render(<MainPage username="demo" {...ALL} />);
  expect(screen.queryByRole("navigation", { name: "Main navigation" })).not.toBeInTheDocument();
  const nav = await openMenu();
  expect(nav.getAllByRole("button").map(item => item.getAttribute("aria-label"))).toEqual(["Dashboard", "Indices", "Scanner", "Options", "Charts", "My Trading", "Tools", "News"]);
  expect(within(screen.getByRole("dialog", { name: "Menu" })).getByText("demo")).toBeInTheDocument();
  fireEvent.keyDown(screen.getByRole("dialog", { name: "Menu" }), { key: "Escape" });
  await waitFor(() => expect(screen.queryByRole("navigation", { name: "Main navigation" })).not.toBeInTheDocument());
  await openMenu();
  fireEvent.click(within(screen.getByRole("dialog", { name: "Menu" })).getByRole("button", { name: "Account menu" }));
  fireEvent.click(await screen.findByRole("menuitem", { name: "Settings" }));
  expect(await screen.findByRole("heading", { name: "Settings" })).toBeInTheDocument();
  expect(window.location.hash).toBe("#settings");
  expect(tabsOf("Settings")).toEqual(["Settings", "Plans"]);
});

test("C5: each page holds the old pages that moved into it", async () => {
  window.history.replaceState(null, "", "/#indices");
  render(<MainPage username="demo" {...ALL} />);
  expect(await screen.findByRole("heading", { name: "Index dashboard" })).toBeInTheDocument();
  expect(tabsOf("Indices")).toEqual(["Index Analysis", "Index Stocks", "Levels and session phases"]);
  openTab("Levels and session phases");
  expect(await screen.findByRole("heading", { name: "Intraday / board / levels" })).toBeInTheDocument();
  expect(window.location.hash).toBe("#indices/levels");
  fireEvent.click((await openMenu()).getByRole("button", { name: "Scanner" }));
  expect(await screen.findByRole("heading", { name: "Money Flow / board" })).toBeInTheDocument();
  expect(tabsOf("Scanner")).toEqual(["Money Flow", "Intraday scanner"]);
  openTab("Intraday scanner");
  expect(await screen.findByRole("heading", { name: "Intraday / board / scanner" })).toBeInTheDocument();
  fireEvent.click((await openMenu()).getByRole("button", { name: "Options" }));
  expect(await screen.findByRole("heading", { name: "OI Analysis / oi / chain" })).toBeInTheDocument();
  expect(tabsOf("Options")).toEqual(["Option chain", "OI Analysis", "Straddle Chart", "Index Options", "Equity futures and options"]);
  openTab("OI Analysis");
  expect(await screen.findByRole("heading", { name: "OI Analysis / oi / trend" })).toBeInTheDocument();
  openTab("Straddle Chart");
  expect(await screen.findByRole("heading", { name: "Straddle Chart / straddles" })).toBeInTheDocument();
  openTab("Index Options");
  expect(await screen.findByRole("heading", { name: "Index Options / indices" })).toBeInTheDocument();
  openTab("Equity futures and options");
  expect(await screen.findByRole("heading", { name: "Equity / stocks" })).toBeInTheDocument();
  expect(screen.queryByText("Straddles tab")).not.toBeInTheDocument();
  fireEvent.click((await openMenu()).getByRole("button", { name: "Tools" }));
  expect(await screen.findByRole("heading", { name: "Tools / board" })).toBeInTheDocument();
  expect(tabsOf("Tools")).toEqual(["Calculators and watchlist", "Market Holidays"]);
  openTab("Market Holidays");
  expect(await screen.findByRole("heading", { name: "Market Holidays page" })).toBeInTheDocument();
  fireEvent.click((await openMenu()).getByRole("button", { name: "Charts" }));
  expect(await screen.findByRole("heading", { name: "Live Charts / charts" })).toBeInTheDocument();
  fireEvent.click((await openMenu()).getByRole("button", { name: "News" }));
  expect(await screen.findByRole("heading", { name: "News / feeds / board" })).toBeInTheDocument();
  fireEvent.click((await openMenu()).getByRole("button", { name: "Dashboard" }));
  expect(await screen.findByRole("heading", { name: "Market / board" })).toBeInTheDocument();
});

test.each([
  ["#index-options", "Index Options / indices", "#options/index-options", "Options"],
  ["#equity", "Equity / stocks", "#options/equity", "Options"],
  ["#straddles", "Straddle Chart / straddles", "#options/straddle", "Options"],
  ["#oi-analysis", "OI Analysis / oi / trend", "#options/oi", "Options"],
  ["#money-flow", "Money Flow / board", "#scanner/money-flow", "Scanner"],
  ["#intraday", "Intraday / board / scanner", "#scanner/intraday", "Scanner"],
  ["#index-analysis", "Index dashboard", "#indices/analysis", "Indices"],
  ["#index-stocks", "Index Stocks / constituents", "#indices/stocks", "Indices"],
  ["#holidays", "Market Holidays page", "#tools/holidays", "Tools"],
  ["#tools", "Tools / board", "#tools/calculators", "Tools"],
  ["#charts", "Live Charts / charts", "#charts", "Charts"],
  ["#news", "News / feeds / board", "#news", "News"],
  ["#market", "Market / board", "#dashboard", "Dashboard"],
  ["#index", "Market / board", "#dashboard", "Dashboard"],
])("C5: the old link %s opens the new page", async (old, heading, address, section) => {
  window.history.replaceState(null, "", `/${old}`);
  render(<MainPage username="demo" {...ALL} />);
  expect(await screen.findByRole("heading", { name: heading })).toBeInTheDocument();
  expect(window.location.hash).toBe(address);
  expect((await openMenu()).getByRole("button", { name: section })).toHaveAttribute("aria-current", "page");
});

test("the burger menu can log out", async () => {
  const handleLogout = jest.fn();
  render(<MainPage username="demo" handleLogout={handleLogout} {...ALL} />);
  await openMenu();
  fireEvent.click(within(screen.getByRole("dialog", { name: "Menu" })).getByRole("button", { name: "Account menu" }));
  fireEvent.click(await screen.findByRole("menuitem", { name: "Log out" }));
  expect(handleLogout).toHaveBeenCalledTimes(1);
});

test("C5: the menu search also finds the old page names, and Enter opens the first match", async () => {
  render(<MainPage username="demo" {...ALL} />);
  const nav = await openMenu();
  const search = within(screen.getByRole("dialog", { name: "Menu" })).getByRole("textbox", { name: "Search pages" });
  fireEvent.change(search, { target: { value: "analysis" } });
  expect(nav.getAllByRole("button").map(item => item.getAttribute("aria-label"))).toEqual(["Index Analysis", "OI Analysis"]);
  fireEvent.change(search, { target: { value: "zzz" } });
  expect(nav.getByText("No page found")).toBeInTheDocument();
  fireEvent.change(search, { target: { value: "straddle" } });
  fireEvent.keyDown(search, { key: "Enter" });
  expect(await screen.findByRole("heading", { name: "Straddle Chart / straddles" })).toBeInTheDocument();
});

test("C4: the phone's bottom menu is Dashboard, Options, Scanner, Charts and My Trading", async () => {
  render(<MainPage username="demo" {...ALL} />);
  const nav = within(screen.getByRole("navigation", { name: "Mobile section navigation" }));
  expect(nav.getAllByRole("button").map(item => item.textContent)).toEqual(["Dashboard", "Options", "Scanner", "Charts", "My Trading"]);
  fireEvent.click(nav.getByRole("button", { name: "Scanner" }));
  expect(await screen.findByRole("heading", { name: "Money Flow / board" })).toBeInTheDocument();
  expect(window.location.hash).toBe("#scanner/money-flow");
  openTab("Intraday scanner");
  expect(nav.getByRole("button", { name: "Scanner" })).toHaveAttribute("aria-current", "page");
  fireEvent.click(nav.getByRole("button", { name: "Options" }));
  expect(await screen.findByRole("heading", { name: "OI Analysis / oi / chain" })).toBeInTheDocument();
});

test("Index Stocks opens from an Index Analysis card with that index chosen", async () => {
  window.history.replaceState(null, "", "/#indices/analysis");
  render(<MainPage username="demo" {...ALL} />);
  fireEvent.click(screen.getByRole("button", { name: "See SENSEX stocks" }));
  expect(await screen.findByRole("heading", { name: "Index Stocks / constituents" })).toBeInTheDocument();
  expect(window.location.hash).toBe("#indices/stocks");
  expect(localStorage.getItem("samatryx-index-stocks")).toBe("sensex");
  expect(screen.getByRole("tab", { name: "Index Stocks" })).toHaveAttribute("aria-selected", "true");
});

test("Dashboard refreshes itself, and Index Analysis keeps the refresh button", async () => {
  render(<MainPage username="demo" {...ALL} handleDashboardRefresh={jest.fn()} />);
  expect(await screen.findByRole("heading", { name: "Market / board" })).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Refresh market data" })).not.toBeInTheDocument();
  act(() => {
    window.history.replaceState(null, "", "/#indices/analysis");
    window.dispatchEvent(new HashChangeEvent("hashchange"));
  });
  expect(await screen.findByRole("heading", { name: "Index dashboard" })).toBeInTheDocument();
  expect(screen.getByText("Market: india")).toBeInTheDocument();
  expect(screen.getAllByRole("button", { name: "Refresh market data" }).length).toBeGreaterThan(0);
});

const chooseMarket = name => fireEvent.click(within(screen.getByRole("navigation", { name: "Market" })).getByRole("button", { name }));

test("the market switch at the top shows only commodity pages and remembers the choice", async () => {
  const commodityApi = { name: "mcx", decision: jest.fn(async () => ({})) };
  const { unmount } = render(<MainPage username="demo" {...ALL} commodityApi={commodityApi} />);
  expect(await screen.findByRole("heading", { name: "Market / board" })).toBeInTheDocument();
  chooseMarket("Commodity");
  expect(screen.getByText("Market: commodity")).toBeInTheDocument();
  expect(await screen.findByRole("heading", { name: "Commodity details / mcx" })).toBeInTheDocument();
  expect(screen.queryByRole("heading", { name: "Market / board" })).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "See SENSEX stocks" })).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Load cards" }));
  expect(commodityApi.decision).toHaveBeenCalled();
  expect(localStorage.getItem("samatryx-market")).toBe("commodity");
  // Only the pages that apply to commodities stay in the menu and on the phone bar.
  const commodityMenu = await openMenu();
  expect(commodityMenu.getAllByRole("button").map(item => item.getAttribute("aria-label"))).toEqual(["Dashboard", "Charts", "My Trading", "Tools", "News"]);
  fireEvent.keyDown(screen.getByRole("dialog", { name: "Menu" }), { key: "Escape" });
  const phone = within(screen.getByRole("navigation", { name: "Mobile section navigation" }));
  expect(phone.getAllByRole("button").map(item => item.textContent)).toEqual(["Dashboard", "Charts", "My Trading", "Tools"]);
  unmount();
  render(<MainPage username="demo" {...ALL} commodityApi={commodityApi} />);
  expect(screen.getByText("Market: commodity")).toBeInTheDocument();
  chooseMarket("Indian market");
  expect(await screen.findByRole("heading", { name: "Market / board" })).toBeInTheDocument();
  expect(localStorage.getItem("samatryx-market")).toBe("india");
});

test("choosing Commodity on an Indian page goes to the Dashboard, and an Indian link brings the Indian market back", async () => {
  window.history.replaceState(null, "", "/#options/oi");
  render(<MainPage username="demo" {...ALL} commodityApi={{ name: "mcx", decision: jest.fn() }} />);
  expect(await screen.findByRole("heading", { name: "OI Analysis / oi / trend" })).toBeInTheDocument();
  chooseMarket("Commodity");
  expect(await screen.findByRole("heading", { name: "Commodity details / mcx" })).toBeInTheDocument();
  expect(window.location.hash).toBe("#dashboard");
  act(() => {
    window.history.replaceState(null, "", "/#equity");
    window.dispatchEvent(new HashChangeEvent("hashchange"));
  });
  expect(await screen.findByRole("heading", { name: "Equity / stocks" })).toBeInTheDocument();
  expect(within(screen.getByRole("navigation", { name: "Market" })).getByRole("button", { name: "Indian market" })).toHaveAttribute("aria-pressed", "true");
  expect(localStorage.getItem("samatryx-market")).toBe("india");
});

test("C6: the first-time guide has five steps, Skip, and appears once", async () => {
  localStorage.removeItem("samatryx-guide-seen");
  const { unmount } = render(<MainPage username="demo" {...ALL} showGuide />);
  const guide = await screen.findByRole("dialog", { name: "Traffic light" });
  expect(within(guide).getByLabelText("Step 1 of 5")).toBeInTheDocument();
  ["Data badge", "Options", "My limits", "Risk notice"].forEach(step => {
    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    expect(screen.getByRole("dialog", { name: step })).toBeInTheDocument();
  });
  fireEvent.click(screen.getByRole("button", { name: "Skip" }));
  await waitFor(() => expect(screen.queryByRole("dialog", { name: /Risk notice/ })).not.toBeInTheDocument());
  expect(localStorage.getItem("samatryx-guide-seen")).toBe("yes");
  unmount();
  render(<MainPage username="demo" {...ALL} showGuide />);
  expect(await screen.findByRole("heading", { name: "Market / board" })).toBeInTheDocument();
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  localStorage.removeItem("samatryx-guide-seen");
});

test("Footprint candles is a tab of Charts and leaves with the Indian market", async () => {
  window.history.replaceState(null, "", "/#charts");
  render(<MainPage username="demo" {...ALL} />);
  expect(await screen.findByRole("heading", { name: "Live Charts / charts" })).toBeInTheDocument();
  expect(tabsOf("Charts")).toEqual(["Live Charts", "Footprint candles"]);
  openTab("Footprint candles");
  expect(await screen.findByRole("heading", { name: "Footprint / volume" })).toBeInTheDocument();
  expect(window.location.hash).toBe("#charts/footprint");
  openTab("Live Charts");
  fireEvent.click(screen.getByRole("button", { name: "Commodity" }));
  expect(await screen.findByRole("heading", { name: "Live Charts / charts" })).toBeInTheDocument();
  expect(screen.queryByRole("tablist", { name: "Charts tabs" })).not.toBeInTheDocument();
});
