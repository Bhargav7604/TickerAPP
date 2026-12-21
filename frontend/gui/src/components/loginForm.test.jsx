import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import LoginForm from "./loginForm";

const type = (label, value) => fireEvent.change(screen.getByLabelText(label, { exact: false }), { target: { value } });

test("C1: sign-in takes an email or username and no longer mentions an administrator", async () => {
  const handleLogin = jest.fn(async () => ({ type: "error", message: "Invalid Credentials" }));
  const request = jest.fn(async () => ({ type: "success", open: false }));
  render(<LoginForm handleLogin={handleLogin} request={request} />);
  expect(screen.queryByText(/administrator/)).not.toBeInTheDocument();
  await waitFor(() => expect(request).toHaveBeenCalledWith("signup/status/", "GET", null, false, false, true));
  expect(screen.getByText(/have an account\?/)).toBeInTheDocument();   // offered even while sign-up is switched off
  type("Email or username", "asha@example.test");
  type("Password", "secret-words");
  fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Invalid Credentials");
  expect(handleLogin).toHaveBeenCalledWith({ username: "asha@example.test", password: "secret-words" });
});

test("C1: a new person creates an account, enters the emailed code and is signed in", async () => {
  const onToken = jest.fn();
  const request = jest.fn(async route => ({
    "signup/status/": { type: "success", open: true },
    "signup/": { type: "success", message: "We sent a 6-digit code to asha@example.test." },
    "signup/verify/": { type: "success", jwtToken: "token" },
  }[route]));
  render(<LoginForm handleLogin={jest.fn()} request={request} onToken={onToken} />);
  fireEvent.click(await screen.findByRole("button", { name: "Create an account" }));
  type("Name", "Asha Rao");
  type("Email", "asha@example.test");
  type("Mobile", "9845012345");
  type("Password", "river-maple-4821");
  fireEvent.click(screen.getByRole("button", { name: "Create account" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Choose what you trade.");   // 21 Dec 2026: required
  fireEvent.click(screen.getByRole("button", { name: "Index options" }));
  fireEvent.click(screen.getByRole("button", { name: "Commodities" }));
  fireEvent.click(screen.getByRole("button", { name: "Create account" }));
  expect(await screen.findByRole("heading", { name: "Check your email" })).toBeInTheDocument();
  expect(screen.getByRole("status")).toHaveTextContent("We sent a 6-digit code");
  type("Six-digit code", "123456");
  fireEvent.click(screen.getByRole("button", { name: "Verify" }));
  await waitFor(() => expect(onToken).toHaveBeenCalledWith({ type: "success", jwtToken: "token" }));
  expect(request).toHaveBeenCalledWith("signup/", "POST", { name: "Asha Rao", email: "asha@example.test", mobile: "9845012345", password: "river-maple-4821",
    trades: ["index_options", "commodities"] }, false, false, true);
});

test("Get started opens straight on sign-up, which says so when sign-up is not open yet", async () => {
  const request = jest.fn(async () => ({ type: "success", open: false }));
  render(<LoginForm handleLogin={jest.fn()} request={request} initialView="signup" />);
  expect(screen.getByRole("heading", { name: "Create your Samatryx Terminal account" })).toBeInTheDocument();
  expect(await screen.findByText("Sign-up is not open yet. Please check back soon.")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Create account" })).toBeDisabled();
  expect(screen.getByRole("link", { name: "Home" })).toHaveAttribute("href", "#");
});

test("C1: forgot password sends a code and sets a new password without help", async () => {
  const request = jest.fn(async route => ({
    "signup/status/": { type: "success", open: false },
    "password/forgot/": { type: "success", message: "If an account uses this email, we sent a code to it." },
    "password/reset/": { type: "success", message: "Password changed. Sign in with the new password." },
  }[route]));
  render(<LoginForm handleLogin={jest.fn()} request={request} />);
  fireEvent.click(screen.getByRole("button", { name: "Forgot password?" }));
  type("Email", "asha@example.test");
  fireEvent.click(screen.getByRole("button", { name: "Send code" }));
  expect(await screen.findByRole("heading", { name: "Choose a new password" })).toBeInTheDocument();
  type("Six-digit code", "654321");
  type("New password", "harbour-lantern-7395");
  fireEvent.click(screen.getByRole("button", { name: "Change password" }));
  expect(await screen.findByRole("heading", { name: "Sign in to Samatryx Terminal" })).toBeInTheDocument();
  expect(screen.getByRole("status")).toHaveTextContent("Password changed");
  expect(request).toHaveBeenCalledWith("password/reset/", "POST", { email: "asha@example.test", code: "654321", password: "harbour-lantern-7395" }, false, false, true);
});

test("C1: an account that has not entered its code is asked for it at sign-in", async () => {
  const handleLogin = jest.fn(async () => ({ type: "VerifyEmail", email: "asha@example.test", message: "Enter the code we sent to your email." }));
  render(<LoginForm handleLogin={handleLogin} request={jest.fn(async () => ({ open: false }))} />);
  type("Email or username", "asha@example.test");
  type("Password", "river-maple-4821");
  fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
  expect(await screen.findByRole("heading", { name: "Check your email" })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Send a new code" })).toBeInTheDocument();
});

test("The sign-in page always offers Create one; while sign-up is closed the form says it is not open yet", async () => {
  const request = jest.fn(async () => ({ type: "success", open: false }));
  render(<LoginForm handleLogin={jest.fn()} request={request} />);
  await waitFor(() => expect(request).toHaveBeenCalledWith("signup/status/", "GET", null, false, false, true));
  fireEvent.click(screen.getByRole("button", { name: "Create an account" }));
  expect(screen.getByRole("heading", { name: "Create your Samatryx Terminal account" })).toBeInTheDocument();
  expect(screen.getByText("Sign-up is not open yet. Please check back soon.")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Create account" })).toBeDisabled();
});
