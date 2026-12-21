import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import Plans from "./plans";

const page = (payments, subscription = null) => ({ type: "success", payments, message: payments ? "" : "Payments are not open yet.",
  plans: [{ id: 1, name: "Monthly", price: 499, periodDays: 30, description: "" }], subscription,
  invoices: subscription ? [{ number: "SAM-2026-000001", plan: "Monthly", periodStart: "2026-12-21", periodEnd: "2027-01-19", amount: 499, status: "paid" }] : [] });

test("C2: with payments off the plans show and the pay button stays off", async () => {
  render(<Plans api={{ plans: jest.fn(async () => page(false)) }} />);
  expect(await screen.findByText("Online payment opens soon. If you have a coupon, you can start now.")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Payment opens soon" })).toBeDisabled();
  const card = screen.getByRole("article", { name: "Monthly plan" });
  expect(card).toHaveTextContent("₹499.00");
  expect(card).toHaveTextContent("for 30 days");
  expect(card).toHaveTextContent("Including GST");
});

test("pricing cards show the monthly price excluding GST, the months, the features and the ribbon", async () => {
  const plan = { id: 2, name: "Annual", price: 14145.84, periodDays: 365, description: "", monthlyPrice: 999, months: 12,
    features: ["Live option chain", "Price alerts"], ribbon: "Best value" };
  render(<Plans api={{ plans: jest.fn(async () => ({ ...page(true), plans: [plan] })) }} />);
  const card = await screen.findByRole("article", { name: "Annual plan" });
  expect(card).toHaveTextContent("₹999");
  expect(card).toHaveTextContent("/ month");
  expect(card).toHaveTextContent("Excluding GST");
  expect(card).toHaveTextContent("For 12 Months");
  expect(card).toHaveTextContent("Live option chain");
  expect(card).toHaveTextContent("Best value");
  expect(card).toHaveTextContent("₹14,145.84 charged every 12 months, including GST.");
  expect(screen.getByRole("button", { name: "Subscribe" })).toBeEnabled();
});

test("the 12-month card says what it saves against the monthly price (₹1,999 against ₹1,500 a month)", async () => {
  const plans = [
    { id: 1, name: "Monthly", price: 2358.82, periodDays: 30, description: "", monthlyPrice: 1999, months: 1, features: [], ribbon: "" },
    { id: 2, name: "12 months", price: 21240, periodDays: 365, description: "", monthlyPrice: 1500, months: 12, features: [], ribbon: "Best value" },
  ];
  render(<Plans api={{ plans: jest.fn(async () => ({ ...page(false), plans })) }} />);
  const yearly = await screen.findByRole("article", { name: "12 months plan" });
  expect(yearly).toHaveTextContent("₹1,500");
  expect(yearly).toHaveTextContent("Save ₹5,988 a year");
  expect(yearly).toHaveTextContent("₹21,240.00 charged every 12 months, including GST.");
  const monthly = screen.getByRole("article", { name: "Monthly plan" });
  expect(monthly).toHaveTextContent("₹1,999");
  expect(monthly).not.toHaveTextContent("Save");
  expect(monthly).toHaveTextContent("₹2,358.82 charged every month, including GST.");
});

test("a coupon code is sent once and its reply reaches the app", async () => {
  const reply = { type: "success", message: "Coupon applied. Samatryx Terminal is free for you until 19 Jan 2027.", accessUntilText: "19 Jan 2027",
    community: { required: true, link: "https://chat.whatsapp.com/example" } };
  const api = { plans: jest.fn(async () => page(false)), coupon: jest.fn().mockRejectedValueOnce(new Error("This coupon code is not valid.")).mockResolvedValue(reply) };
  const onCoupon = jest.fn();
  render(<Plans api={api} planRequired newAccount onCoupon={onCoupon} />);
  expect(screen.getByRole("heading", { name: "Choose your plan" })).toBeInTheDocument();
  fireEvent.click(await screen.findByRole("button", { name: "Apply" }));
  expect(await screen.findByText("Enter a coupon code.")).toBeInTheDocument();
  fireEvent.change(screen.getByLabelText("Coupon code"), { target: { value: "WRONG" } });
  fireEvent.click(screen.getByRole("button", { name: "Apply" }));
  expect(await screen.findByText("This coupon code is not valid.")).toBeInTheDocument();
  fireEvent.change(screen.getByLabelText("Coupon code"), { target: { value: "tidi academy" } });
  fireEvent.click(screen.getByRole("button", { name: "Apply" }));
  await waitFor(() => expect(onCoupon).toHaveBeenCalledWith(reply));
  expect(api.coupon).toHaveBeenLastCalledWith("tidi academy");
});

test("C2: pay, see the invoice, and cancel with access until the paid date", async () => {
  const active = { plan: { name: "Monthly" }, status: "active", statusText: "Active", paidUntilText: "19 Jan 2027", autoRenew: true };
  const api = {
    plans: jest.fn().mockResolvedValueOnce(page(true)).mockResolvedValueOnce(page(true, active)).mockResolvedValue(page(true, { ...active, autoRenew: false })),
    subscribe: jest.fn(async () => ({ type: "success", message: "Payment received." })),
    cancel: jest.fn(async () => ({ type: "success", message: "Cancelled." })),
    invoice: jest.fn(async () => {}),
  };
  const onPaid = jest.fn();
  render(<Plans api={api} planRequired onPaid={onPaid} />);
  expect(screen.getByText("Your plan has ended. Choose a plan to continue.")).toBeInTheDocument();
  fireEvent.click(await screen.findByRole("button", { name: "Subscribe" }));
  expect(await screen.findByText("Payment received.")).toBeInTheDocument();
  expect(api.subscribe).toHaveBeenCalledWith(1);
  expect(onPaid).toHaveBeenCalled();
  expect(await screen.findByText(/Access until 19 Jan 2027/)).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Download" }));
  expect(api.invoice).toHaveBeenCalledWith("SAM-2026-000001");
  fireEvent.click(screen.getByRole("button", { name: "Cancel plan" }));
  fireEvent.click(screen.getByRole("button", { name: "Yes, cancel" }));
  await waitFor(() => expect(screen.getByText(/There will be no next payment/)).toBeInTheDocument());
});
