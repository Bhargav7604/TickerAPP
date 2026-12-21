// C9: browser storage keys carry the Samatryx name. Settings saved under the keys of the old name are copied across once,
// so nobody loses a watchlist or layout, and the old keys are removed.
export const RENAMED_KEYS = ["board-filter", "board-watch", "breadth-chart", "chart-type", "dashboard-intervals", "dashboard-order",
  "index-stocks", "index-stocks-view", "language", "market", "market-layout", "oi-change-window", "oi-strike-range", "scanner",
  "straddle-chart"];
const OLD_PREFIX = ["u", "traders-"].join("");

export function migrateStorageKeys(storage = window.localStorage) {
  try {
    RENAMED_KEYS.forEach(name => {
      const old = storage.getItem(OLD_PREFIX + name);
      if (old === null) return;
      if (storage.getItem(`samatryx-${name}`) === null) storage.setItem(`samatryx-${name}`, old);
      storage.removeItem(OLD_PREFIX + name);
    });
  } catch { /* storage unavailable */ }
}
