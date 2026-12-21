import { pullAccountData, startAccountSync } from "./accountSync";

beforeEach(() => localStorage.clear());

test("C3: the account's watchlist replaces this browser's, so phone and laptop match", async () => {
  localStorage.setItem("samatryx-board-watch", '["OLD"]');
  const request = jest.fn(async (route, method) => method === "GET" ? { type: "success", migrated: true, data: { watchlist: '["INFY","TCS"]', theme: "dark" } } : { type: "success" });
  await pullAccountData(request, "asha");
  expect(localStorage.getItem("samatryx-board-watch")).toBe('["INFY","TCS"]');
  expect(localStorage.getItem("index-tool-theme-v1")).toBe("dark");
  expect(request).toHaveBeenCalledTimes(1);
});

test("C3: the old browser watchlist is copied to the account once after sign-in", async () => {
  localStorage.setItem("samatryx-board-watch", '["RELIANCE"]');
  localStorage.setItem("index-tool-equity-v1:asha", '{"lists":[]}');
  const request = jest.fn(async (route, method) => method === "GET" ? { type: "success", migrated: false, data: {} } : { type: "success" });
  await pullAccountData(request, "asha");
  expect(request).toHaveBeenLastCalledWith("me/data/", "POST", { migrated: true, watchlist: '["RELIANCE"]', "equity-lists": '{"lists":[]}' }, false, false, true);
});

test("C3: later changes are sent to the account", () => {
  jest.useFakeTimers();
  const request = jest.fn(async () => ({ type: "success" }));
  const stop = startAccountSync(request, "asha", { watchlist: '["INFY"]' });
  localStorage.setItem("samatryx-board-watch", '["INFY","SBIN"]');
  jest.advanceTimersByTime(5000);
  expect(request).toHaveBeenCalledWith("me/data/", "POST", { watchlist: '["INFY","SBIN"]' }, false, false, true);
  stop();
  jest.useRealTimers();
});
