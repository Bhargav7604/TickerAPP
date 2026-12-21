import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import Plans from "./plans";

const page = (payments, subscription = null) => ({ type: "success", payments, message: payments ? "" : "Payments are not open yet.",
  plans: [{ id: 1, name: "Monthly", price: 499, periodDays: 30, description: "" }], subscription,
  invoices: subscription ? [{ number: "SAM-2026-000001", plan: "Monthly", periodStart: "2026-12-21", periodEnd: "2027-01-19", amount: 499, status: "paid" }] : [] });

test("C2: with payments off the plans show and the pay button stays off", async () => {
  render(<Plans api={{ plans: jest.fn(async () => page(false)) }} />);
  expect(await screen.findByText("Payments are not open yet.")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Pay ₹499.00" })).toBeDisabled();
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
  fireEvent.click(await screen.findByRole("button", { name: "Pay ₹499.00" }));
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
