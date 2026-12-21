import React from "react";
import { act, fireEvent, render, screen, within } from "@testing-library/react";
import TraderDesk from "./traderDesk";

const overview = (overrides = {}) => ({
  practice: true,
  profile: { capital: 200000, riskPct: 1, monthlyLossLimit: 10000, practiceMode: true, practiceBalance: 100000, language: "en", telegramLinked: false, mentorLink: null },
  licence: { level: 0, name: "Learner", text: "3 of 20 practice trades done.", realAllowed: false, maxLots: null },
  coolingOff: { active: false }, checkin: { done: true, ok: true, text: "You are calm and rested." },
  dangerTimes: { times: [], now: null }, emotionCost: { text: "This month no losses were tagged." }, lessons: { lessons: [], totalSaved: 0 },
  monthPnl: 0, openTrades: [], recentTrades: [], optionCost: null, expiryLevels: {}, cards: [],
  calendar: { nifty: [{ date: "2026-11-03", label: "Tue 3 Nov" }], banknifty: [], sensex: [] },
  disclaimer: "Samatryx Terminal describes the market. It does not give buy or sell advice.", ...overrides,
});

const plan = {
  trade: { entry: 120, symbol: "NIFTY26N0322600CE" },
  checklist: { withinLimits: false, checks: [
    { name: "Risk per trade", ok: false, text: "At your stop this trade could lose ₹7,020 (3.5% of your money). Your limit is 1% (₹2,000)." },
    { name: "Monthly loss limit", ok: true, text: "Lost this month: ₹0 of your ₹10,000 limit." }] },
  sizing: { lots: 1, text: "Up to 1 lot. If the stop is hit you lose about ₹2,340 (1% of your money).", warning: "3 lots could lose ₹7,020, which is 3.5% of your money.", stop: 84 },
  breakEven: { text: "NIFTY must rise 120 points (0.5%) before expiry on 3 Nov 2026 to make money. Chance about 22%." },
  timeLoss: "This option loses about ₹117 every hour for your 3 lots, even if the market doesn't move.",
  whatIf: [{ label: "If the market falls 1%", pnl: -5000 }, { label: "If option prices drop after the news", pnl: -1200 }],
  cost: { quantity: 65, plannedLoss: 1300, charges: 65, total: 1365, points: 1, premiumAtRisk: 6500, estimate: "Estimate. Price may jump past your stop." },
};

function makeApi(data = overview()) {
  return {
    overview: jest.fn(async () => data), plan: jest.fn(async () => plan), addTrade: jest.fn(async () => ({ trade: {}, warnings: [] })),
    checkin: jest.fn(async () => ({ ok: true })), closeTrade: jest.fn(async () => ({ trade: {}, lesson: { text: "The light was red. Waiting would have saved ₹500." } })),
    saveProfile: jest.fn(async () => ({})), mentorLink: jest.fn(async () => ({})),
    alerts: jest.fn(async () => ({ type: "success", rules: [], email: "", telegram: false, indexes: [["nifty", "NIFTY"]],
      alerts: [{ id: 1, time: 1792650000, day: "2026-10-23", message: "NIFTY spot crossed yesterday's high of 26,100. Price 26,104 at 10:42 IST.", price: 26104 }] })),
    replay: jest.fn(async () => ({ date: "2026-10-23", days: ["2026-10-23"], alerts: [], indexes: { nifty: { prices: [{ time: 1, price: 100, netLots: 5 }, { time: 2, price: 101, netLots: 6 }], oi: [] }, banknifty: { prices: [], oi: [] }, sensex: { prices: [], oi: [] } } })),
    expiryReport: jest.fn(async () => ({ market: { text: "Opened at 22,600." }, alerts: { text: "2 alerts." }, you: { text: "You did not trade." } })),
  };
}

async function renderDesk(api = makeApi()) {
  await act(async () => { render(<TraderDesk api={api} />); });
  return api;
}

test("Check against my rules shows only the user's own limits, the money guard and option facts", async () => {
  const api = await renderDesk();
  expect(screen.getByText(/Practice money/)).toBeInTheDocument();
  fireEvent.change(screen.getByLabelText("Strike"), { target: { value: "22600" } });
  fireEvent.change(screen.getByLabelText("Lots"), { target: { value: "3" } });
  fireEvent.change(screen.getByLabelText("Exit if wrong (stop)"), { target: { value: "84" } });
  await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Check against my rules" })); });
  expect(api.plan).toHaveBeenCalledWith(expect.objectContaining({ index: "nifty", expiry: "2026-11-03", instrument: "CE", strike: "22600", lots: "3", stop: "84" }));
  const rules = within(screen.getByLabelText("Check against my rules")).getAllByRole("listitem");
  expect(rules).toHaveLength(2);
  expect(rules[0]).toHaveTextContent("Risk per trade");
  expect(rules[0]).toHaveTextContent("Over your limit.");
  expect(rules[1]).toHaveTextContent("Within your limit.");
  expect(screen.getByText("3 lots could lose ₹7,020, which is 3.5% of your money.")).toBeInTheDocument();
  expect(screen.getByText(/Chance about 22%/)).toBeInTheDocument();
  expect(screen.queryByText(/Ready|Not ready|Lottery|too much risk|unlikely/)).not.toBeInTheDocument();
  await act(async () => { fireEvent.click(screen.getByRole("button", { name: /Add to my trade list \(practice money\)/ })); });
  expect(api.addTrade).toHaveBeenCalled();
});

test("morning check-in appears until answered", async () => {
  const api = await renderDesk(makeApi(overview({ checkin: { done: false, ok: false, text: "Answer the three quick questions first." } })));
  const box = screen.getByRole("region", { name: "Morning check-in" });
  const save = within(box).getByRole("button", { name: "Save answers" });
  expect(save).toBeDisabled();
  ["Did you sleep well?", "Are you upset about anything?", "Are you trying to win back a loss?"].forEach((question, index) =>
    fireEvent.click(within(within(box).getByRole("group", { name: question })).getByRole("button", { name: index === 0 ? "Yes" : "No" })));
  await act(async () => { fireEvent.click(save); });
  expect(api.checkin).toHaveBeenCalledWith({ sleptWell: true, upset: false, chasingLoss: false });
});

test("open trades show protect-your-profit and closing shows the plan lesson", async () => {
  const api = await renderDesk(makeApi(overview({ openTrades: [{ id: 7, symbol: "NIFTY26NOVFUT", side: "buy", lots: 1, entry: 22500, stop: 22400, current: 22600, practice: true,
    protect: { text: "You are up ₹6,500. An exit at 22,566.67 would keep at least ₹4,333." }, stockExpiry: null }] })));
  fireEvent.click(screen.getByRole("tab", { name: "My trades" }));
  expect(screen.getByText(/would keep at least/)).toBeInTheDocument();
  fireEvent.change(screen.getByLabelText("Exit price for NIFTY26NOVFUT"), { target: { value: "22450" } });
  await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Close trade" })); });
  expect(api.closeTrade).toHaveBeenCalledWith(7, "22450");
  expect(screen.getByText(/Waiting would have saved ₹500/)).toBeInTheDocument();
});

test("A6: the alerts tab lists the plain-fact alerts sent, with no report card, accuracy or right/wrong marks", async () => {
  await renderDesk();
  await act(async () => { fireEvent.click(screen.getByRole("tab", { name: "Alerts" })); });
  expect(screen.getByText("NIFTY spot crossed yesterday's high of 26,100. Price 26,104 at 10:42 IST.")).toBeInTheDocument();
  ["Report card", "Locked record", "right", "wrong", "Share"].forEach(text => expect(screen.queryByText(text)).not.toBeInTheDocument());
  expect(screen.queryByText(/%/)).not.toBeInTheDocument();
});

test("replay, expiry report and coach tabs render", async () => {
  await renderDesk();
  await act(async () => { fireEvent.click(screen.getByRole("tab", { name: "Replay" })); });
  expect(screen.getByRole("img", { name: "Price through the day" })).toBeInTheDocument();
  await act(async () => { fireEvent.click(screen.getByRole("tab", { name: "Expiry report" })); });
  expect(screen.getByText("Opened at 22,600.")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("tab", { name: "Coach" }));
  expect(screen.getByText("Learner's licence")).toBeInTheDocument();
});

test("my limits tab saves the money guard and creates a mentor link", async () => {
  const api = await renderDesk();
  fireEvent.click(screen.getByRole("tab", { name: "My limits" }));
  fireEvent.change(screen.getByLabelText("Trading money (₹)"), { target: { value: "300000" } });
  await act(async () => { fireEvent.click(screen.getAllByRole("button", { name: "Save" })[0]); });
  expect(api.saveProfile).toHaveBeenCalledWith(expect.objectContaining({ capital: "300000" }));
  await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Create mentor link" })); });
  expect(api.mentorLink).toHaveBeenCalledWith(false);
});

test("with the practice switch off there is no practice money, licence or replay", async () => {
  const api = await renderDesk(makeApi(overview({ practice: false, licence: null,
    profile: { capital: 200000, riskPct: 1, monthlyLossLimit: 10000, language: "en", telegramLinked: false, mentorLink: null } })));
  expect(screen.queryByText(/Practice money/)).not.toBeInTheDocument();
  expect(screen.queryByText(/Licence:/)).not.toBeInTheDocument();
  expect(screen.queryByRole("tab", { name: "Replay" })).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("tab", { name: "Coach" }));
  expect(screen.queryByText("Learner's licence")).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("tab", { name: "My limits" }));
  expect(screen.queryByText(/Reset to/)).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("tab", { name: "Plan a trade" }));
  fireEvent.change(screen.getByLabelText("Exit if wrong (stop)"), { target: { value: "84" } });
  await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Check against my rules" })); });
  expect(screen.getByRole("button", { name: "Add to my trade list" })).toBeInTheDocument();
  expect(api.replay).not.toHaveBeenCalled();
});

test("the plan waits for the user's own stop and never suggests one", async () => {
  const api = await renderDesk();
  const check = screen.getByRole("button", { name: "Check against my rules" });
  expect(check).toBeDisabled();
  expect(screen.getByText("Enter your own stop price")).toBeInTheDocument();
  expect(screen.queryByPlaceholderText(/suggested/)).not.toBeInTheDocument();
  fireEvent.change(screen.getByLabelText("Exit if wrong (stop)"), { target: { value: "84" } });
  expect(screen.queryByText("Enter your own stop price")).not.toBeInTheDocument();
  await act(async () => { fireEvent.click(check); });
  expect(screen.queryByText(/\(suggested\)/)).not.toBeInTheDocument();
  fireEvent.change(screen.getByLabelText("Exit if wrong (stop)"), { target: { value: "" } });
  expect(api.plan).toHaveBeenCalledTimes(1);
});

test("B6: before the official close the expiry report says so and shows no closing price", async () => {
  const api = makeApi();
  api.expiryReport = jest.fn(async () => ({ type: "success", date: "2026-12-29", index: "nifty", locked: true, text: "Live: report comes after market close" }));
  await renderDesk(api);
  await act(async () => { fireEvent.click(screen.getByRole("tab", { name: "Expiry report" })); });
  expect(screen.getByRole("status")).toHaveTextContent("Live: report comes after market close");
  expect(screen.queryByText("What happened")).not.toBeInTheDocument();
});

test("B12: the plan's strike box starts at the current ATM strike of the chosen index", async () => {
  await renderDesk(makeApi(overview({ atmStrikes: { nifty: 22600, banknifty: 48500 } })));
  expect(screen.getByLabelText("Strike")).toHaveValue(22600);
  fireEvent.change(screen.getByLabelText("Market"), { target: { value: "banknifty" } });
  expect(screen.getByLabelText("Strike")).toHaveValue(48500);
});

test("D1: the true cost shows in order before Save, with the premium at risk and the estimate line", async () => {
  await renderDesk();
  fireEvent.change(screen.getByLabelText("Exit if wrong (stop)"), { target: { value: "80" } });
  expect(screen.queryByRole("button", { name: /Add to my trade list/ })).not.toBeInTheDocument();
  await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Check against my rules" })); });
  const rows = within(screen.getByRole("region", { name: "True cost before the trade" })).getAllByRole("listitem").map(row => row.textContent);
  expect(rows).toEqual(["Planned loss at stop₹1,300", "Estimated charges₹65", "Total₹1,365", "Points needed to cover charges1 point",
    "Full premium at risk₹6,500 plus charges"]);
  expect(screen.getByText("Estimate. Price may jump past your stop.")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: /Add to my trade list/ })).toBeEnabled();
});

test("D1: option sellers see that the loss can be much larger than planned", async () => {
  const api = makeApi();
  api.plan = jest.fn(async () => ({ ...plan, cost: { ...plan.cost, premiumAtRisk: undefined, sellerNote: "Loss can be much larger than planned." } }));
  await renderDesk(api);
  fireEvent.change(screen.getByLabelText("Exit if wrong (stop)"), { target: { value: "130" } });
  await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Check against my rules" })); });
  expect(screen.getByText("Loss can be much larger than planned.")).toBeInTheDocument();
  expect(screen.queryByText(/Full premium at risk/)).not.toBeInTheDocument();
});

test("D2: a reached daily limit locks planning with the message and the notice", async () => {
  const dailyLimit = { lossLimit: 2000, tradeLimit: 0, lossToday: 2000, tradesToday: 2, locked: true, until: "2026-12-22T09:00", pending: null,
    message: "You have reached the limit you set. Planning opens again at 09:00 on the next trading day.",
    notice: "This locks planning in Samatryx only. It does not stop trades at your broker." };
  await renderDesk(makeApi(overview({ dailyLimit })));
  expect(screen.getByRole("alert")).toHaveTextContent(dailyLimit.message);
  expect(screen.getByRole("alert")).toHaveTextContent(dailyLimit.notice);
  fireEvent.change(screen.getByLabelText("Exit if wrong (stop)"), { target: { value: "80" } });
  expect(screen.getByRole("button", { name: "Check against my rules" })).toBeDisabled();
});

test("D2: my limits saves the daily loss and trade limits and says when a looser one starts", async () => {
  const api = makeApi(overview({ dailyLimit: { lossLimit: 3000, tradeLimit: 4, lossToday: 0, tradesToday: 1, locked: false, pending: null, notice: "This locks planning in Samatryx only. It does not stop trades at your broker." } }));
  api.saveProfile = jest.fn(async () => ({ looserLater: true, dailyLimit: { pending: { from: "2026-12-22", lossLimit: 5000, tradeLimit: null } } }));
  await renderDesk(api);
  fireEvent.click(screen.getByRole("tab", { name: "My limits" }));
  const card = screen.getByRole("region", { name: "My daily limit" });
  fireEvent.change(within(card).getByLabelText("Maximum loss in one day (₹)"), { target: { value: "5000" } });
  await act(async () => { fireEvent.click(within(card).getByRole("button", { name: "Save" })); });
  expect(api.saveProfile).toHaveBeenCalledWith({ dailyLossLimit: "5000", dailyTradeLimit: 4 });
  expect(within(card).getByRole("status")).toHaveTextContent("Saved. A looser limit starts on 22 Dec 2026.");
  expect(within(card).getByText("This locks planning in Samatryx only. It does not stop trades at your broker.")).toBeInTheDocument();
});
