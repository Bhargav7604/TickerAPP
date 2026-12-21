import { fireEvent, render, screen, within } from "@testing-library/react";
import Landing, { TOUR } from "./landing";

const plan = { id: 1, name: "Pro", price: 1178.82, periodDays: 30, description: "", monthlyPrice: 999, months: 1, features: ["Live option chain"], ribbon: "" };

test("the landing page shows the plans from admin, each leading to sign-up", async () => {
  const request = jest.fn(async () => ({ type: "success", plans: [plan] }));
  render(<Landing request={request} />);
  expect(request).toHaveBeenCalledWith("plans/public/", "GET", null, false, false, true);
  const card = await screen.findByRole("article", { name: "Pro plan" });
  expect(card).toHaveTextContent("₹999");
  expect(card).toHaveTextContent("/ month");
  expect(card).toHaveTextContent("For 1 Month");
  expect(within(card).getByRole("link", { name: "Get started" })).toHaveAttribute("href", "#signup");
});

test("with no plans set up it says plans are coming, and the posters can be stepped through", async () => {
  render(<Landing request={jest.fn(async () => ({ type: "success", plans: [] }))} />);
  expect(await screen.findByText("Plans coming soon")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: /Market lights: The whole market in one glance/ })).toHaveAttribute("aria-current", "true");
  screen.getByRole("button", { name: "Next poster" }).click();
  expect(await screen.findByRole("button", { name: /Session phases: Know which part of the day it is/ })).toHaveAttribute("aria-current", "true");
});

test("How to use: each tool has a slide with what it shows and three steps", async () => {
  render(<Landing request={jest.fn(async () => ({ type: "success", plans: [] }))} />);
  await screen.findByText("Plans coming soon");
  expect(screen.getAllByRole("tab")).toHaveLength(TOUR.length);
  expect(screen.getByRole("tab", { name: /Dashboard/ })).toHaveAttribute("aria-selected", "true");
  fireEvent.click(screen.getByRole("tab", { name: /Charts/ }));
  const panel = screen.getByRole("tabpanel");
  expect(within(panel).getByRole("heading", { name: "Live charts with real tools" })).toBeInTheDocument();
  expect(within(panel).getAllByRole("listitem")).toHaveLength(3);
  expect(panel).toHaveTextContent("Choose the candle size and add the indicators you use.");
});

test("A5: the landing page describes the market and never tells anyone to buy or sell", async () => {
  const { container } = render(<Landing request={jest.fn(async () => ({ type: "success", plans: [] }))} />);
  await screen.findByText("Plans coming soon");
  const text = container.textContent;
  expect(text).toContain("Not investment advice");
  expect(text).not.toMatch(/\b(buy now|sell now|target|stop-loss|sure[- ]shot|guaranteed)\b/i);
  expect(text).not.toMatch(/TIDI/);   // coupon codes are not printed on the public page
});
