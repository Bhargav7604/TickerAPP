import { migrateStorageKeys } from "./storageKeys";

test("C9: old storage keys are copied to the Samatryx names once and removed", () => {
  localStorage.clear();
  localStorage.setItem(["u", "traders-board-watch"].join(""), '["INFY"]');
  localStorage.setItem(["u", "traders-market"].join(""), "commodity");
  localStorage.setItem("samatryx-market", "india");
  migrateStorageKeys();
  expect(localStorage.getItem("samatryx-board-watch")).toBe('["INFY"]');
  expect(localStorage.getItem("samatryx-market")).toBe("india");   // a newer value is kept
  expect(Object.keys(localStorage).some(key => key.includes("traders-"))).toBe(false);
});
