import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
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
