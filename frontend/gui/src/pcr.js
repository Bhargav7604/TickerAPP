// Instructions v1.0, B7: every PCR carries its exact name, the expiry it is for and the time it was measured.
// The server works all three out from one saved whole-chain record, so each page shows the same numbers.
export const PCR_NOT_AVAILABLE = "Not available";
export const PCR_LABELS = { all: "PCR (all strikes)", atm: "PCR (ATM ±2)", change: "PCR (change in OI)" };

export const pcrText = (set, key) => set?.items?.find(item => item.key === key)?.text ?? PCR_NOT_AVAILABLE;
export const pcrValue = (set, key) => set?.items?.find(item => item.key === key)?.value ?? null;
export const pcrNote = set => (set?.expiryText ? `${set.expiryText} expiry${set.clock ? ` · ${set.clock} IST` : ""}` : "");
export const ratioText = value => (Number.isFinite(value) ? value.toFixed(2) : PCR_NOT_AVAILABLE);
