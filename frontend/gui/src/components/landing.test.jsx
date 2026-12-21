import { fireEvent, render, screen, within } from "@testing-library/react";
import Landing, { TOUR, priceHint } from "./landing";
import LANDING_FAQ from "../content/landingFaq.json";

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

test("SXO: price guidance near the buttons comes from the plans in admin", async () => {
  expect(priceHint([{ monthlyPrice: 1999, months: 1 }, { monthlyPrice: 1500, months: 12 }])).toBe("Plans from ₹1,500 a month plus GST");
  expect(priceHint([])).toBe("");
  render(<Landing request={jest.fn(async () => ({ type: "success", plans: [plan] }))} />);
  expect(await screen.findByText("Plans from ₹999 a month plus GST")).toBeInTheDocument();
  expect(screen.getAllByText(/Cancel any time; access runs to the end of the period you paid for/).length).toBeGreaterThan(0);
});

test("AEO: the ten questions are visible on the page with their answers", async () => {
  render(<Landing request={jest.fn(async () => ({ type: "success", plans: [] }))} />);
  await screen.findByText("Plans coming soon");
  const faq = screen.getByRole("region", { name: "Frequently asked questions" });
  expect(within(faq).getAllByRole("heading", { level: 3 })).toHaveLength(10);
  LANDING_FAQ.forEach(item => expect(faq).toHaveTextContent(item.a));
  expect(screen.getByRole("link", { name: "full FAQ page" })).toHaveAttribute("href", "/faq/");
});

test("the call-back form needs consent and sends name, mobile and what they trade", async () => {
  const fetchMock = jest.fn(async () => ({ json: async () => ({ type: "success", thankYou: "/thank-you/?type=callback" }) }));
  const original = { fetch: window.fetch, location: window.location };
  window.fetch = fetchMock;
  delete window.location;
  window.location = { assign: jest.fn() };
  window.samatryxTrack = jest.fn();
  try {
    render(<Landing request={jest.fn(async () => ({ type: "success", plans: [] }))} />);
    await screen.findByText("Plans coming soon");
    const form = screen.getByRole("form", { name: "Talk to us or book a walkthrough" });
    fireEvent.change(within(form).getByLabelText("Name"), { target: { value: "Asha" } });
    fireEvent.change(within(form).getByLabelText("Mobile / WhatsApp"), { target: { value: "+91 98765 43210" } });
    fireEvent.click(within(form).getByRole("checkbox"));
    fireEvent.click(within(form).getByRole("button", { name: "Send" }));
    await screen.findByRole("form", { name: "Talk to us or book a walkthrough" });
    await new Promise(resolve => setTimeout(resolve, 0));
    expect(fetchMock).toHaveBeenCalledWith("/api/leads/", expect.objectContaining({ method: "POST" }));
    const body = JSON.parse(fetchMock.mock.calls[0][1].body);
    expect(body).toMatchObject({ name: "Asha", phone: "+91 98765 43210", trades: "Index options", kind: "callback", consent: true, page: "/" });
    expect(window.samatryxTrack).toHaveBeenCalledWith("generate_lead", { form: "callback", page: "/" });
    expect(window.location.assign).toHaveBeenCalledWith("/thank-you/?type=callback");
  } finally {
    window.fetch = original.fetch;
    window.location = original.location;
    delete window.samatryxTrack;
  }
});

test("phones get a sticky WhatsApp and call bar, and the nav links to the tools", async () => {
  render(<Landing request={jest.fn(async () => ({ type: "success", plans: [] }))} />);
  await screen.findByText("Plans coming soon");
  const bar = screen.getByRole("group", { name: "Contact us" });
  expect(within(bar).getByRole("link", { name: /WhatsApp us/ }).getAttribute("href")).toMatch(/^https:\/\/wa\.me\/919606568676\?text=/);
  expect(within(bar).getByRole("link", { name: /Call/ })).toHaveAttribute("href", "tel:+919606568676");
  const nav = screen.getByRole("navigation", { name: "Main" });
  expect(within(nav).getByRole("link", { name: "Tools" })).toHaveAttribute("href", "/tools/");
  expect(within(nav).queryByRole("link", { name: "Guides" })).toBeNull();   // shown once the server says guides are published
});
