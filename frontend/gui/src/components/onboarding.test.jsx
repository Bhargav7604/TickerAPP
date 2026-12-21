import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { ChoosePlan, CommunityStep } from "./onboarding";

const LINK = "https://chat.whatsapp.com/Bwmyk1jddPi7ol6tDvRueY";

test("after a coupon, Continue opens only once Join WhatsApp community has been tapped", async () => {
  const api = { communityJoined: jest.fn(async () => ({ type: "success" })) };
  const onDone = jest.fn();
  render(<CommunityStep api={api} link={LINK} accessUntilText="19 Jan 2027" onDone={onDone} onLogout={jest.fn()} />);
  expect(screen.getByText("Coupon applied: free until 19 Jan 2027")).toBeInTheDocument();
  const join = screen.getByRole("link", { name: "Join WhatsApp community" });
  expect(join).toHaveAttribute("href", LINK);
  expect(join).toHaveAttribute("target", "_blank");
  expect(join).toHaveAttribute("rel", "noopener noreferrer");
  const go = screen.getByRole("button", { name: "Continue to Samatryx Terminal" });
  expect(go).toBeDisabled();
  join.addEventListener("click", event => event.preventDefault());   // jsdom cannot open the new tab
  fireEvent.click(join);
  expect(api.communityJoined).toHaveBeenCalled();
  expect(go).toBeEnabled();
  fireEvent.click(go);
  expect(onDone).toHaveBeenCalled();
});

test("the plan step shows the plans and the coupon box, with Account and Sign out", async () => {
  const api = { plans: jest.fn(async () => ({ type: "success", payments: false, plans: [], subscription: null, invoices: [] })), coupon: jest.fn() };
  const onAccount = jest.fn();
  const onLogout = jest.fn();
  render(<ChoosePlan api={api} email="asha@example.test" onAccount={onAccount} onLogout={onLogout} />);
  expect(await screen.findByRole("heading", { name: "Choose your plan" })).toBeInTheDocument();
  expect(await screen.findByText("Plans will be announced soon.")).toBeInTheDocument();
  expect(screen.getByRole("form", { name: "Coupon" })).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Account" }));
  fireEvent.click(screen.getByRole("button", { name: "Sign out" }));
  await waitFor(() => expect(onAccount).toHaveBeenCalled());
  expect(onLogout).toHaveBeenCalled();
});
