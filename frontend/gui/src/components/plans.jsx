import React, { useCallback, useEffect, useState } from "react";
import { Alert, Box, Button, Chip, Stack, Typography } from "@mui/material";
import { GlassCard, PageHeader, PageShell, mono } from "../ui/Glass";
import { formatDate } from "../dates";

const inr = value => `₹${Number(value).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

// C2: plans page. Names and prices come from admin; payment stays off until a payment company is chosen.
export default function Plans({ api, planRequired, onPaid }) {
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
    <PageHeader title="Plans" subtitle="Your plan, payments and invoices." />
    {planRequired && <Alert severity="warning" sx={{ mb: 2 }}>Your plan has ended. Choose a plan to continue.</Alert>}
    {error && <Alert severity="error" role="alert" sx={{ mb: 2 }}>{error}</Alert>}
    {message && <Alert severity="success" role="status" sx={{ mb: 2 }}>{message}</Alert>}
    {data && !data.payments && <Alert severity="info" sx={{ mb: 2 }}>{data.message}</Alert>}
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
    <Box sx={{ display: "grid", gap: 2, gridTemplateColumns: { xs: "1fr", sm: "repeat(auto-fill, minmax(240px, 1fr))" }, mb: 2 }}>
      {(data?.plans || []).map(plan => <GlassCard key={plan.id} padding={{ xs: 2.5, sm: 3 }} aria-label={`${plan.name} plan`}>
        <Typography variant="h2">{plan.name}</Typography>
        <Typography sx={{ ...mono, fontSize: 24, fontWeight: 800, mt: 1 }}>{inr(plan.price)}</Typography>
        <Typography variant="body2" color="text.secondary">for {plan.periodDays} days, including GST</Typography>
        {plan.description && <Typography variant="body2" sx={{ mt: 1 }}>{plan.description}</Typography>}
        <Button fullWidth variant="contained" sx={{ mt: 2 }} disabled={!data.payments}
          onClick={async () => { const reply = await act(() => api.subscribe(plan.id)); if (reply) onPaid?.(); }}>Pay {inr(plan.price)}</Button>
      </GlassCard>)}
      {data && !data.plans.length && <Typography color="text.secondary">No plans are set up yet.</Typography>}
    </Box>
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
