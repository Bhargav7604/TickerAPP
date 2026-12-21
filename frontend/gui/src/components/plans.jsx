import React, { useCallback, useEffect, useState } from "react";
import { Alert, Box, Button, Chip, Stack, Typography } from "@mui/material";
import { GlassCard, PageHeader, PageShell } from "../ui/Glass";
import { formatDate } from "../dates";
import { CouponBox, PlanGrid, pillButton } from "./pricing";

const inr = value => `₹${Number(value).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

// C2: plans page. Names and prices come from admin; payment stays off until a payment company is chosen.
// 21 Dec 2026: pricing cards per month excluding GST, and a coupon box (the step after sign-up).
export default function Plans({ api, planRequired, onPaid, onCoupon, newAccount = false }) {
  const [data, setData] = useState(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [confirmCancel, setConfirmCancel] = useState(false);
  const load = useCallback(signal => api ? api.plans(signal).then(setData).catch(exc => setError(exc.message)) : Promise.resolve(), [api]);
  useEffect(() => { const controller = new AbortController(); load(controller.signal); return () => controller.abort(); }, [load]);
  const act = async work => {
    setError(""); setMessage("");
    try { const reply = await work(); setMessage(reply?.message || ""); await load(); return reply; } catch (exc) { setError(exc.message); return null; }
  };
  const subscription = data?.subscription;
  return <PageShell maxWidth={960}>
    {newAccount
      ? <PageHeader title="Choose your plan" subtitle="Prices are per month and exclude GST. Have a coupon? Enter it below the plans." />
      : <PageHeader title="Plans" subtitle="Your plan, payments and invoices." />}
    {planRequired && !newAccount && <Alert severity="warning" sx={{ mb: 2 }}>Your plan has ended. Choose a plan to continue.</Alert>}
    {error && <Alert severity="error" role="alert" sx={{ mb: 2 }}>{error}</Alert>}
    {message && <Alert severity="success" role="status" sx={{ mb: 2 }}>{message}</Alert>}
    {data && !data.payments && <Alert severity="info" sx={{ mb: 2 }}>Online payment opens soon. If you have a coupon, you can start now.</Alert>}
    {subscription && <GlassCard padding={{ xs: 2.5, sm: 3 }} sx={{ mb: 2 }} aria-label="My plan">
      <Stack direction="row" spacing={1} alignItems="center" useFlexGap flexWrap="wrap">
        <Typography variant="h2">{subscription.plan.name}</Typography>
        <Chip size="small" label={subscription.statusText} color={subscription.status === "active" ? "success" : "default"} />
      </Stack>
      <Typography sx={{ mt: 1 }}>Access until {subscription.paidUntilText}.{subscription.autoRenew ? " It renews automatically." : " There will be no next payment."}</Typography>
      {subscription.autoRenew && (confirmCancel
        ? <Stack direction="row" spacing={1} alignItems="center" useFlexGap flexWrap="wrap" sx={{ mt: 1.5 }}>
          <Typography variant="body2">Cancel? There will be no next payment; your access continues until {subscription.paidUntilText}.</Typography>
          <Button color="error" variant="contained" onClick={async () => { await act(api.cancel); setConfirmCancel(false); }}>Yes, cancel</Button>
          <Button onClick={() => setConfirmCancel(false)}>Keep my plan</Button>
        </Stack>
        : <Button sx={{ mt: 1.5 }} variant="outlined" onClick={() => setConfirmCancel(true)}>Cancel plan</Button>)}
    </GlassCard>}
    <Box sx={{ mb: 3 }}>
      <PlanGrid plans={data?.plans || []}
        empty={data ? <Typography color="text.secondary" sx={{ textAlign: "center", py: 2 }}>Plans will be announced soon.</Typography> : null}
        action={plan => <Button variant="contained" sx={pillButton} disabled={!data.payments}
          onClick={async () => { const reply = await act(() => api.subscribe(plan.id)); if (reply) onPaid?.(); }}>
          {data.payments ? "Subscribe" : "Payment opens soon"}
        </Button>} />
    </Box>
    {api?.coupon && <Box sx={{ mb: 3 }}>
      <CouponBox api={api} onApplied={reply => { setMessage(reply.message); onCoupon?.(reply); }} />
    </Box>}
    {data?.invoices?.length > 0 && <GlassCard padding={{ xs: 2, sm: 3 }} aria-label="Invoices">
      <Typography variant="h2" sx={{ mb: 1 }}>Invoices</Typography>
      <Box component="table" sx={{ width: "100%", borderCollapse: "collapse", fontSize: 13, "& td, & th": { p: 0.75, textAlign: "left", borderBottom: 1, borderColor: "divider" } }}>
        <thead><tr><th>Invoice</th><th>Plan</th><th>Period</th><th>Amount</th><th>Status</th><th /></tr></thead>
        <tbody>{data.invoices.map(invoice => <tr key={invoice.number}>
          <td>{invoice.number}</td><td>{invoice.plan}</td><td>{formatDate(invoice.periodStart)} to {formatDate(invoice.periodEnd)}</td>
          <td>{inr(invoice.amount)}</td><td>{invoice.status === "paid" ? "Paid" : "Failed"}</td>
          <td><Button size="small" onClick={() => api.invoice(invoice.number).catch(exc => setError(exc.message))}>Download</Button></td>
        </tr>)}</tbody>
      </Box>
    </GlassCard>}
  </PageShell>;
}
