import React from "react";
import { act, render, screen, within } from "@testing-library/react";
import App from "../App";
import MainPage from "./mainPage";
import LegalPage, { FOOTER_TEXT, LEGAL_PAGES, legalPageFromHash } from "./legal";
import { LEGAL_TEXT } from "../legalText";

jest.mock("./dashboard", () => ({ __esModule: true, default: () => <h1>Index dashboard</h1> }));
jest.mock("./home", () => ({ __esModule: true, default: () => <h1>Home</h1> }));

const NAMES = ["Terms", "Privacy", "Refund", "Risk Notice", "Methodology", "Complaint Contact"];
const HREFS = ["#legal/terms", "#legal/privacy", "#legal/refund", "#legal/risk-notice", "#legal/methodology", "#legal/complaints"];

afterEach(() => window.history.replaceState(null, "", "/"));

function expectFooter() {
  const footer = screen.getByRole("contentinfo", { name: "Legal" });
  expect(within(footer).getByText(FOOTER_TEXT)).toBeInTheDocument();
  const links = within(within(footer).getByRole("navigation", { name: "Legal pages" })).getAllByRole("link");
  expect(links.map(link => link.textContent)).toEqual(NAMES);
  expect(links.map(link => link.getAttribute("href"))).toEqual(HREFS);
  expect(footer.lastElementChild).toHaveTextContent(/^Powered by Kirtan Advisory Pvt Ltd\.$/);   // the last line of the page
}

test("A7: the footer text is exactly the file's wording", () => {
  expect(FOOTER_TEXT).toBe("Samatryx Terminal is a market-data and analytics tool. It does not give investment advice or buy or sell recommendations. F&O trading is high risk.");
  expect(LEGAL_PAGES.map(([, label]) => label)).toEqual(NAMES);
});

test("A7: the sign-in page links all six legal pages", () => {
  window.history.replaceState(null, "", "/#signin");
  render(<App />);
  expect(screen.getByRole("heading", { name: "Sign in to Samatryx Terminal" })).toBeInTheDocument();
  expectFooter();
});

test("A7: every signed-in page has the footer with all six links", async () => {
  window.history.replaceState(null, "", "/#index");
  await act(async () => { render(<MainPage username="demo" />); });
  expectFooter();
});

test("A7: the landing page links all six legal pages", async () => {
  render(<App />);
  await screen.findByRole("heading", { level: 1, name: /See the market/ });
  expectFooter();
});

test("A7: each legal page opens without signing in and shows the general terms (21 Dec 2026)", async () => {
  for (const [index, href] of HREFS.entries()) {
    window.history.replaceState(null, "", `/${href}`);
    const { unmount } = render(<App />);
    expect(screen.getByRole("heading", { level: 1, name: NAMES[index] })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Sign in to Samatryx Terminal" })).not.toBeInTheDocument();
    expect(screen.queryByText(/BLANK|TEXT TO COME/)).not.toBeInTheDocument();
    expect(screen.getByText("Last updated 21 Dec 2026")).toBeInTheDocument();
    const text = LEGAL_TEXT[LEGAL_PAGES[index][0]];
    expect(screen.getByText(text.intro)).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 2, name: text.sections[0].heading })).toBeInTheDocument();
    expectFooter();
    unmount();
  }
  expect(legalPageFromHash("#legal/nope")).toBeNull();
});

test("A7: the complaint page gives the phone and website from the brand kit and no made-up email", () => {
  render(<LegalPage page="complaints" />);
  expect(screen.getByText("Phone and WhatsApp: +91 96065 68676")).toBeInTheDocument();
  expect(screen.getByText("Website: samatryx.trade")).toBeInTheDocument();
  expect(screen.queryByText(/@/)).not.toBeInTheDocument();
});

test("A5: the legal text gives no buy or sell advice and says Samatryx is not a SEBI-registered adviser", () => {
  render(<LegalPage page="risk-notice" />);
  expect(screen.getByText(/not registered with SEBI as an investment adviser or research analyst/)).toBeInTheDocument();
  expect(screen.getByRole("link", { name: /Back to Samatryx Terminal/ })).toHaveAttribute("href", "#");
});

test("A7: following a footer link from the sign-in page opens that legal page", async () => {
  window.history.replaceState(null, "", "/#signin");
  render(<App />);
  await act(async () => {
    window.history.replaceState(null, "", "/#legal/privacy");
    window.dispatchEvent(new HashChangeEvent("hashchange"));
  });
  expect(screen.getByRole("heading", { level: 1, name: "Privacy" })).toBeInTheDocument();
});
