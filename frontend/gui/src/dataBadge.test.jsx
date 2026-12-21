import React from "react";
import { act, render, screen } from "@testing-library/react";
import { badgeLabel, badgeState } from "./dataBadge";
import { DataBadge, DataStatusProvider, StoppedGrey } from "./components/dataBadge";

const NOW = 1800000000;

test("D3: Live, Late, Stopped, Delayed and Closed follow the server limits", () => {
  const base = { now: NOW, open: true, liveSeconds: 10, stoppedSeconds: 60 };
  expect(badgeState({ ...base, updated: NOW - 10 })).toBe("live");
  expect(badgeState({ ...base, updated: NOW - 11 })).toBe("late");
  expect(badgeState({ ...base, updated: NOW - 60 })).toBe("late");
  expect(badgeState({ ...base, updated: NOW - 61 })).toBe("stopped");
  expect(badgeState({ ...base, updated: NOW - 61, open: false })).toBe("closed");
  expect(badgeState({ ...base, updated: NOW - 1, delayedMinutes: 15 })).toBe("delayed");
  expect(badgeLabel("delayed", 15)).toBe("Delayed 15 min");
});

test("D3: a 3-minute card is Late after one missed update and Stopped after two", () => {
  const base = { now: NOW, open: true, interval: 3, grace: 30 };
  expect(badgeState({ ...base, updated: NOW - 180 })).toBe("live");
  expect(badgeState({ ...base, updated: NOW - 211 })).toBe("late");
  expect(badgeState({ ...base, updated: NOW - 391 })).toBe("stopped");
});

function statusWith(streamAge) {
  return { serverNow: NOW, liveSeconds: 10, stoppedSeconds: 60, delayedMinutes: 0, graceSeconds: 30, open: { equity: true, mcx: false },
    feeds: { stream: NOW - streamAge, board: NOW - 1 }, sources: { stream: "Zerodha Kite Connect (stream)" } };
}

test("D3: the badge shows its state, the last update time and the source; Stopped turns the card grey", async () => {
  jest.useFakeTimers();
  jest.spyOn(Date, "now").mockReturnValue(NOW * 1000);
  const load = jest.fn(async () => statusWith(2));
  await act(async () => {
    render(<DataStatusProvider load={load}><DataBadge feed="stream" /><StoppedGrey feed="stream"><p>NIFTY 26,105.90</p></StoppedGrey></DataStatusProvider>);
  });
  expect(screen.getByRole("status")).toHaveTextContent("Live");
  expect(screen.getByRole("status")).toHaveTextContent("IST · Zerodha Kite Connect (stream)");
  expect(screen.getByText("NIFTY 26,105.90").parentElement).not.toHaveAttribute("data-stopped");
  // The feed disconnects: 30 seconds later Late, after 60 seconds Stopped; the last value stays with its time.
  Date.now.mockReturnValue((NOW + 30) * 1000);
  await act(async () => { jest.advanceTimersByTime(1000); });
  expect(screen.getByRole("status")).toHaveTextContent("Late");
  Date.now.mockReturnValue((NOW + 70) * 1000);
  await act(async () => { jest.advanceTimersByTime(1000); });
  expect(screen.getByRole("status")).toHaveTextContent("Stopped");
  expect(screen.getByText("NIFTY 26,105.90").parentElement).toHaveAttribute("data-stopped", "true");
  // It recovers when the feed returns.
  load.mockImplementation(async () => ({ ...statusWith(1), serverNow: NOW + 75, feeds: { stream: NOW + 74, board: NOW + 74 } }));
  Date.now.mockReturnValue((NOW + 75) * 1000);
  await act(async () => { jest.advanceTimersByTime(5000); });
  expect(screen.getByRole("status")).toHaveTextContent("Live");
  Date.now.mockRestore();
  jest.useRealTimers();
});

test("D3: closed exchanges show Closed", async () => {
  await act(async () => {
    render(<DataStatusProvider load={async () => statusWith(2)}><DataBadge time={NOW - 5} segment="mcx" /></DataStatusProvider>);
  });
  expect(screen.getByRole("status")).toHaveTextContent("Closed");
});
