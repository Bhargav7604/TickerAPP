// Feature switches from the server (instructions v1.0, A1, A2, A6), delivered with every sign-in check (current-user/).
// Screens hide what is switched off; the server refuses it as well.
import { useEffect, useState } from "react";

export const DEFAULT_SWITCHES = { nseShares: true, nseFno: true, bse: true, mcx: true, globalPrices: true, practice: false, swingAlerts: false, indexDesk: false };
const BSE_INDEXES = ["sensex", "bankex"];
let current = { ...DEFAULT_SWITCHES };
const listeners = new Set();

export const getSwitches = () => current;

export function setSwitches(values) {
  if (!values || typeof values !== "object") return;
  const next = { ...current, ...values };
  if (Object.keys(next).every(key => next[key] === current[key])) return;
  current = next;
  listeners.forEach(listener => listener(current));
}

export function subscribeSwitches(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function useSwitches() {
  const [values, setValues] = useState(current);
  useEffect(() => {
    setValues(current);
    return subscribeSwitches(setValues);
  }, []);
  return values;
}

export const indexOn = (key, values = current) => (BSE_INDEXES.includes(String(key).toLowerCase()) ? values.bse : values.nseShares || values.nseFno);
