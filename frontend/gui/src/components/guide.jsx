import React, { useState } from "react";
import { Box, Button, Dialog, DialogActions, DialogContent, DialogTitle, Stack, Typography } from "@mui/material";

// C6: the first-time guide, five steps. It appears once (saved to the account through C3) and opens again from Settings.
export const GUIDE_KEY = "samatryx-guide-seen";
export const GUIDE_STEPS = [
  ["Traffic light", "Each index card has a light that sums up the signals on the card: Signals mostly agree, Mixed signals, or High-risk conditions. It describes the market; it is not advice."],
  ["Data badge", "Every card shows Live, Late, Stopped, Delayed or Closed, with the time of the last update and the source. A grey card has stopped updating and keeps its last value with its time."],
  ["Options", "Options holds the option chain, OI Analysis, the straddle chart, Index Options and Equity futures and options. Option lists open at the strikes around the at-the-money strike (ATM ±15)."],
  ["My limits", "In My Trading, My limits, set the most you are ready to lose and the number of trades for one day. When a limit is reached, planning locks until 09:00 on the next trading day. It does not stop trades at your broker."],
  ["Risk notice", "Samatryx Terminal describes the market. It does not give buy or sell advice. F&O trading is high risk, and most individual traders lose money."],
];

export const guideSeen = () => { try { return localStorage.getItem(GUIDE_KEY) === "yes"; } catch { return true; } };
const markSeen = () => { try { localStorage.setItem(GUIDE_KEY, "yes"); } catch { /* storage unavailable */ } };

export default function Guide({ open, onClose }) {
  const [step, setStep] = useState(0);
  if (!open) return null;
  const close = () => { markSeen(); setStep(0); onClose(); };
  const [title, text] = GUIDE_STEPS[step];
  const last = step === GUIDE_STEPS.length - 1;
  return <Dialog open onClose={close} aria-labelledby="guide-title" maxWidth="xs" fullWidth>
    <DialogTitle id="guide-title">{title}</DialogTitle>
    <DialogContent>
      <Typography>{text}</Typography>
      <Stack direction="row" spacing={0.75} sx={{ mt: 2 }} aria-label={`Step ${step + 1} of ${GUIDE_STEPS.length}`}>
        {GUIDE_STEPS.map(([name], index) => <Box key={name} sx={{ width: 22, height: 4, borderRadius: 2, bgcolor: index <= step ? "primary.main" : "divider" }} />)}
      </Stack>
    </DialogContent>
    <DialogActions>
      <Button onClick={close}>Skip</Button>
      <Box sx={{ flex: 1 }} />
      {step > 0 && <Button onClick={() => setStep(step - 1)}>Back</Button>}
      <Button variant="contained" onClick={() => last ? close() : setStep(step + 1)}>{last ? "Done" : "Next"}</Button>
    </DialogActions>
  </Dialog>;
}
