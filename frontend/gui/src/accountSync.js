// C3: watchlists and settings are saved to the user's account, so the same data appears on phone and laptop.
// Screens keep reading and writing the browser storage they use today; this module copies those values to the account
// (every few seconds and when the tab is hidden) and, after sign-in, writes the account's values back before screens open.
// Limits and trades are already kept on the server.
const STATIC_KEYS = {
  watchlist: "samatryx-board-watch", theme: "index-tool-theme-v1", market: "samatryx-market", "index-stocks": "samatryx-index-stocks",
  "index-stocks-view": "samatryx-index-stocks-view", "dashboard-order": "samatryx-dashboard-order",
  "dashboard-intervals": "samatryx-dashboard-intervals", "oi-change-window": "samatryx-oi-change-window",
  "oi-strike-range": "samatryx-oi-strike-range", "board-filter": "samatryx-board-filter", "breadth-chart": "samatryx-breadth-chart",
  "chart-type": "samatryx-chart-type", scanner: "samatryx-scanner", "market-layout": "samatryx-market-layout",
  "straddle-chart": "samatryx-straddle-chart", "guide-seen": "samatryx-guide-seen",
};
// The Equity and Index Options watchlists are stored per user name in this browser.
const USER_KEYS = { "equity-lists": user => `index-tool-equity-v1:${user}`, "index-options-lists": user => `index-tool-index-options-v1:${user}` };
const WATCHLISTS = ["watchlist", "equity-lists", "index-options-lists"];
const SYNC_MS = 5000;

export function storageKeys(username) {
  return { ...STATIC_KEYS, ...Object.fromEntries(Object.entries(USER_KEYS).map(([name, key]) => [name, key(username)])) };
}

const read = key => { try { return localStorage.getItem(key); } catch { return null; } };
const write = (key, value) => { try { localStorage.setItem(key, value); } catch { /* storage unavailable */ } };

/**
 * After sign-in: the account's saved values replace this browser's. On the first sign-in after this change, the old
 * browser watchlists (and settings) are copied to the account once. Returns the snapshot the sync loop starts from.
 */
export async function pullAccountData(request, username) {
  const keys = storageKeys(username);
  const reply = await request("me/data/", "GET", null, false, false, true);
  if (reply?.type !== "success") return null;
  const saved = reply.data || {};
  Object.entries(keys).forEach(([name, key]) => { if (typeof saved[name] === "string") write(key, saved[name]); });
  if (!reply.migrated) {
    const upload = { migrated: true };
    Object.entries(keys).forEach(([name, key]) => {
      const value = read(key);
      if (value !== null && saved[name] === undefined) upload[name] = value;
    });
    await request("me/data/", "POST", upload, false, false, true);
  }
  return Object.fromEntries(Object.entries(keys).map(([name, key]) => [name, read(key)]));
}

/** Sends changed values to the account until the returned stop function is called. */
export function startAccountSync(request, username, snapshot) {
  const keys = storageKeys(username);
  let last = { ...(snapshot || {}) };
  const push = () => {
    const changed = {};
    Object.entries(keys).forEach(([name, key]) => {
      const value = read(key);
      if (value !== null && value !== last[name]) changed[name] = value;
    });
    if (!Object.keys(changed).length) return;
    last = { ...last, ...changed };
    request("me/data/", "POST", changed, false, false, true);
  };
  const timer = setInterval(push, SYNC_MS);
  const onHide = () => { if (document.visibilityState === "hidden") push(); };
  document.addEventListener("visibilitychange", onHide);
  return () => { push(); clearInterval(timer); document.removeEventListener("visibilitychange", onHide); };
}

export { WATCHLISTS };
