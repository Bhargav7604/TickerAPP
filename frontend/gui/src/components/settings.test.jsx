import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import Settings from "./settings";
import { DEFAULT_SWITCHES, setSwitches } from "../switches";

afterEach(() => act(() => setSwitches(DEFAULT_SWITCHES)));

test("each index has its own swing threshold, defaulting SENSEX lower (only while swing alerts are switched on)", () => {
  act(() => setSwitches({ swingAlerts: true }));
  const handleSettingsChange = jest.fn();
  render(<Settings settings={{ alertLotThresholds: { nifty: 400, banknifty: 300 } }} handleSettingsChange={handleSettingsChange} />);
  expect(screen.getByLabelText("NIFTY")).toHaveValue(400);
  expect(screen.getByLabelText("BANKNIFTY")).toHaveValue(300);
  expect(screen.getByLabelText("SENSEX")).toHaveValue(40);
  fireEvent.change(screen.getByLabelText("SENSEX"), { target: { value: "25" } });
  expect(handleSettingsChange).toHaveBeenCalledWith(expect.objectContaining({ target: expect.objectContaining({ name: "alertLotThresholds.sensex" }) }));
});

test("A6: with swing alerts off, only the three plain price alerts can be set", async () => {
  const reply = rules => ({ type: "success", rules, alerts: [], email: "", telegram: false, indexes: [["nifty", "NIFTY"], ["banknifty", "BANKNIFTY"]] });
  const api = { alerts: jest.fn(async () => reply([])), saveAlert: jest.fn(async body => reply(body.kind === "prev_high_low"
    ? [{ id: 1, kind: "prev_high_low", index: "nifty", label: "NIFTY", level: null }]
    : [{ id: 2, kind: body.kind, index: body.index, label: "NIFTY", level: Number(body.level) }])) };
  render(<Settings api={api} settings={{}} handleSettingsChange={jest.fn()} />);
  expect(screen.queryByText("Swing alerts")).not.toBeInTheDocument();
  expect(screen.queryByText("Alert swing lots")).not.toBeInTheDocument();
  fireEvent.click(await screen.findByRole("checkbox", { name: "NIFTY" }));
  await waitFor(() => expect(api.saveAlert).toHaveBeenCalledWith({ kind: "prev_high_low", index: "nifty" }));
  fireEvent.change(screen.getByLabelText("My price levels level"), { target: { value: "26000" } });
  fireEvent.click(screen.getAllByRole("button", { name: "Add" })[0]);
  await waitFor(() => expect(api.saveAlert).toHaveBeenCalledWith({ kind: "price_level", index: "nifty", level: "26000" }));
  expect(await screen.findByText("NIFTY 26,000")).toBeInTheDocument();
  expect(screen.getByLabelText("My straddle levels level")).toBeInTheDocument();
});

test("C8: download my data, and delete my account only with the password; C6: open the guide again", async () => {
  const accountApi = { exportData: jest.fn(async () => {}), deleteAccount: jest.fn().mockRejectedValueOnce(new Error("Wrong password.")).mockResolvedValue({ type: "success" }) };
  const onDeleted = jest.fn();
  const onOpenGuide = jest.fn();
  render(<Settings settings={{}} handleSettingsChange={jest.fn()} accountApi={accountApi} onDeleted={onDeleted} onOpenGuide={onOpenGuide} />);
  fireEvent.click(screen.getByRole("button", { name: "Open the guide again" }));
  expect(onOpenGuide).toHaveBeenCalled();
  fireEvent.click(screen.getByRole("button", { name: "Download my data" }));
  expect(accountApi.exportData).toHaveBeenCalled();
  fireEvent.click(screen.getByRole("button", { name: "Delete my account" }));
  const form = screen.getByRole("form", { name: "Delete my account" });
  const confirm = within(form).getByRole("button", { name: "Delete my account" });
  expect(confirm).toBeDisabled();
  fireEvent.change(within(form).getByLabelText(/Password/), { target: { value: "wrong" } });
  fireEvent.click(confirm);
  expect(await screen.findByRole("alert")).toHaveTextContent("Wrong password.");
  expect(onDeleted).not.toHaveBeenCalled();
  fireEvent.click(confirm);
  await waitFor(() => expect(onDeleted).toHaveBeenCalled());
});
