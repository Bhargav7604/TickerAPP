import React, { useState } from "react";
import { Alert, Box, Button, Paper, Stack, TextField, Typography } from "@mui/material";
import { Activity, Check, Ticket } from "lucide-react";
import { mono } from "../ui/Glass";

// Pricing cards (21 Dec 2026, laid out like the reference the user shared): price per month excluding GST, the
// months per payment, the plan's features and one button. Names, prices and features come from admin.

const rupees = (value, places = 0) => `₹${Number(value).toLocaleString("en-IN", { minimumFractionDigits: places, maximumFractionDigits: places })}`;
const wholeOrPaise = value => rupees(value, Number.isInteger(Number(value)) ? 0 : 2);
export const monthsText = months => `For ${months} Month${months === 1 ? "" : "s"}`;
const ORANGE = "#E8590C";

export function PlanCard({ plan, action }) {
  const monthly = plan.monthlyPrice !== null && plan.monthlyPrice !== undefined;
  return <Paper component="article" aria-label={`${plan.name} plan`} sx={{
    position: "relative", overflow: "hidden", borderRadius: "18px", textAlign: "center", display: "flex", flexDirection: "column",
    borderTop: `4px solid ${ORANGE}`, pb: 3, transition: "transform 200ms ease, box-shadow 200ms ease",
    "&:hover": { transform: "translateY(-4px)", boxShadow: "0 22px 48px rgba(15, 27, 51, 0.22)" },
  }}>
    {plan.ribbon && <Box aria-label={plan.ribbon} sx={{
      position: "absolute", top: 26, left: -46, width: 190, transform: "rotate(-45deg)", bgcolor: ORANGE, color: "#fff",
      fontSize: 11, fontWeight: 800, letterSpacing: "0.06em", textTransform: "uppercase", py: 0.6, boxShadow: "0 4px 10px rgba(0,0,0,0.18)",
    }}>{plan.ribbon}</Box>}
    <Box sx={{ pt: 4, pb: 3, px: 2, bgcolor: "background.tint", borderBottomLeftRadius: "50% 28px", borderBottomRightRadius: "50% 28px" }}>
      <Activity size={46} color={ORANGE} strokeWidth={2.4} aria-hidden="true" />
      {monthly ? <>
        <Typography component="p" sx={{ mt: 1.5, display: "flex", alignItems: "baseline", justifyContent: "center", gap: 0.75 }}>
          <Box component="span" sx={{ ...mono, fontSize: 38, fontWeight: 800, color: ORANGE, lineHeight: 1 }}>{wholeOrPaise(plan.monthlyPrice)}</Box>
          <Box component="span" sx={{ fontSize: 15, fontWeight: 700, color: ORANGE }}>/ Month</Box>
        </Typography>
        <Typography variant="body2" sx={{ mt: 0.75, color: ORANGE }}>(Excluding GST)</Typography>
        <Box component="span" sx={{ display: "inline-block", mt: 1.25, px: 1.75, py: 0.6, borderRadius: 99, bgcolor: "#0F1B33", color: "#fff", fontSize: 14, fontWeight: 700 }}>
          {monthsText(plan.months)}
        </Box>
      </> : <>
        <Typography sx={{ ...mono, mt: 1.5, fontSize: 34, fontWeight: 800, color: ORANGE }}>{rupees(plan.price, 2)}</Typography>
        <Typography variant="body2" color="text.secondary">for {plan.periodDays} days, including GST</Typography>
      </>}
    </Box>
    <Typography variant="h2" component="h3" sx={{ mt: 2.5, mb: 1.5, px: 2, fontSize: "1.5rem", color: ORANGE }}>{plan.name}</Typography>
    {plan.description && <Typography variant="body2" color="text.secondary" sx={{ px: 3, mb: 1 }}>{plan.description}</Typography>}
    <Stack component="ul" spacing={1.1} sx={{ listStyle: "none", m: 0, px: 3, flex: 1 }}>
      {(plan.features || []).map(feature => <Typography component="li" key={feature} variant="body2" sx={{ display: "flex", gap: 0.75, justifyContent: "center", alignItems: "baseline" }}>
        <Check size={14} color={ORANGE} aria-hidden="true" style={{ flex: "none", position: "relative", top: 2 }} />{feature}
      </Typography>)}
    </Stack>
    <Box sx={{ mt: 3, px: 3 }}>{action}</Box>
    {monthly && <Typography variant="caption" color="text.secondary" component="p" sx={{ mt: 1.25, px: 2 }}>
      {rupees(plan.price, 2)} charged every {plan.months === 1 ? "month" : `${plan.months} months`}, including GST.
    </Typography>}
  </Paper>;
}

export function PlanGrid({ plans, action, empty }) {
  if (!plans.length) return empty || null;
  return <Box sx={{ display: "grid", gap: 3, gridTemplateColumns: { xs: "minmax(0, 1fr)", sm: "repeat(auto-fit, minmax(280px, 360px))" }, justifyContent: "center" }}>
    {plans.map(plan => <PlanCard key={plan.id} plan={plan} action={action(plan)} />)}
  </Box>;
}

export const pillButton = { borderRadius: 99, px: 4, py: 1.1, fontWeight: 700, fontSize: 15, bgcolor: ORANGE, color: "#fff", "&:hover": { bgcolor: "#C94B08" } };

/** "Have a coupon?" A code works once per account. */
export function CouponBox({ api, onApplied }) {
  const [code, setCode] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const apply = async event => {
    event.preventDefault();
    if (!code.trim()) { setError("Enter a coupon code."); return; }
    setBusy(true); setError("");
    try { onApplied?.(await api.coupon(code)); } catch (exc) { setError(exc.message); }
    setBusy(false);
  };
  return <Paper component="form" onSubmit={apply} aria-label="Coupon" sx={{ p: { xs: 2.5, sm: 3 }, borderRadius: "16px", maxWidth: 560, mx: "auto", width: "100%" }}>
    <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 1.5 }}>
      <Ticket size={20} color={ORANGE} aria-hidden="true" />
      <Typography variant="h2" component="h2" sx={{ fontSize: "1.1rem" }}>Have a coupon?</Typography>
    </Stack>
    <Stack direction={{ xs: "column", sm: "row" }} spacing={1.25}>
      <TextField label="Coupon code" value={code} onChange={event => setCode(event.target.value)} fullWidth inputProps={{ autoCapitalize: "characters", spellCheck: false }} />
      <Button type="submit" variant="contained" disabled={busy} sx={{ ...pillButton, flex: "none", minHeight: 52 }}>{busy ? "Applying…" : "Apply"}</Button>
    </Stack>
    {error && <Alert severity="error" role="alert" sx={{ mt: 1.5 }}>{error}</Alert>}
  </Paper>;
}
