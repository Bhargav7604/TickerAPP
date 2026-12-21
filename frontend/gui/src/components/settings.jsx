import React, { useState } from "react";
import { Box, Button, Divider, FormControlLabel, Stack, Switch, TextField, Typography } from "@mui/material";
import { BellRing, Save, UserRound } from "lucide-react";
import { ALERT_INDEXES, alertLotThreshold } from "../alertThresholds";
import { GlassCard, PageHeader, PageShell } from "../ui/Glass";
import { useSwitches } from "../switches";
import PriceAlertSettings from "./priceAlerts";

// C8: Download my data and Delete my account (the password is asked for first). C6: open the guide again. C2: plans.
function Account({ accountApi, onOpenGuide, onOpenPlans, onDeleted }) {
  const [password, setPassword] = useState("");
  const [deleting, setDeleting] = useState(false);
  const [message, setMessage] = useState("");
  const remove = async event => {
    event.preventDefault();
    try { await accountApi.deleteAccount(password); onDeleted?.(); } catch (exc) { setMessage(exc.message); }
  };
  return <GlassCard padding={{ xs: 2.5, sm: 3.5 }} sx={{ mb: 2 }} aria-label="My account">
    <Stack direction="row" spacing={1.5} alignItems="center" sx={{ mb: 2 }}>
      <Box sx={{ width: 40, height: 40, borderRadius: "10px", display: "grid", placeItems: "center", bgcolor: "background.tint", color: "primary.main" }}>
        <UserRound size={20} />
      </Box>
      <Typography variant="h2">My account</Typography>
    </Stack>
    <Stack direction="row" spacing={1} useFlexGap flexWrap="wrap">
      {onOpenPlans && <Button variant="outlined" onClick={onOpenPlans}>Plans</Button>}
      {onOpenGuide && <Button variant="outlined" onClick={onOpenGuide}>Open the guide again</Button>}
      {accountApi && <Button variant="outlined" onClick={() => accountApi.exportData().catch(exc => setMessage(exc.message))}>Download my data</Button>}
      {accountApi && !deleting && <Button color="error" variant="outlined" onClick={() => setDeleting(true)}>Delete my account</Button>}
    </Stack>
    {deleting && <Box component="form" onSubmit={remove} sx={{ mt: 2 }} aria-label="Delete my account">
      <Typography variant="body2" sx={{ mb: 1.5 }}>This deletes your account, trades, check-ins, alerts and saved settings. It cannot be undone. Enter your password to confirm.</Typography>
      <Stack direction={{ xs: "column", sm: "row" }} spacing={1}>
        <TextField required size="small" type="password" label="Password" value={password} onChange={event => setPassword(event.target.value)} autoComplete="current-password" />
        <Button type="submit" color="error" variant="contained" disabled={!password}>Delete my account</Button>
        <Button onClick={() => { setDeleting(false); setPassword(""); setMessage(""); }}>Keep my account</Button>
      </Stack>
    </Box>}
    {message && <Typography role="alert" color="error.main" variant="body2" sx={{ mt: 1.5 }}>{message}</Typography>}
  </GlassCard>;
}

export default function Settings({ api, settings = {}, handleSettingsSave, handleSettingsChange, accountApi, onOpenGuide, onOpenPlans, onDeleted }) {
  const alertsEnabled = Boolean(settings.alertsEnabled);
  const { swingAlerts } = useSwitches();   // A6: swing alerts are off unless an admin turns them on
  const save = async event => { event.preventDefault(); await handleSettingsSave(); };
  return <PageShell maxWidth={860}>
    <PageHeader title="Settings" subtitle="Choose which price alerts Samatryx sends you." />
    {(accountApi || onOpenGuide) && <Account accountApi={accountApi} onOpenGuide={onOpenGuide} onOpenPlans={onOpenPlans} onDeleted={onDeleted} />}
    <GlassCard padding={{ xs: 2.5, sm: 3.5 }} sx={{ mb: 2 }}>
      <Stack direction="row" spacing={1.5} alignItems="center" sx={{ mb: 2 }}>
        <Box sx={{ width: 40, height: 40, borderRadius: "10px", display: "grid", placeItems: "center", bgcolor: "background.tint", color: "primary.main" }}>
          <BellRing size={20} />
        </Box>
        <Typography variant="h2">Price alerts</Typography>
      </Stack>
      <PriceAlertSettings api={api} />
    </GlassCard>
    <GlassCard padding={{ xs: 2.5, sm: 3.5 }} component="form" id="settings-form" onSubmit={save}>
      {swingAlerts && <>
      <Stack direction="row" spacing={1.5} alignItems="center" sx={{ mb: 2 }}>
        <Box sx={{ width: 40, height: 40, borderRadius: "10px", display: "grid", placeItems: "center", bgcolor: "background.tint", color: "primary.main" }}>
          <BellRing size={20} />
        </Box>
        <Box>
          <Typography variant="h2">Swing alerts</Typography>
          <Typography variant="body2" color="text.secondary">A sound plays and the swing is highlighted in Swing alerts.</Typography>
        </Box>
      </Stack>

      <FormControlLabel control={<Switch name="alertsEnabled" checked={alertsEnabled} onChange={handleSettingsChange} />}
        label={<Typography fontWeight={700}>Enable alerts</Typography>} />

      <Divider sx={{ my: 2.5 }} />
      <Typography component="legend" variant="subtitle1" sx={{ mb: 1.5 }}>Alert swing lots</Typography>
      <Box component="fieldset" sx={{ border: 0, p: 0, m: 0, display: "grid", gap: 2, gridTemplateColumns: { xs: "1fr", sm: "repeat(3, minmax(0, 1fr))" } }}>
        {ALERT_INDEXES.map(([key, label]) => <TextField key={key} id={`alert-lot-threshold-${key}`} label={label} type="number"
          name={`alertLotThresholds.${key}`} inputProps={{ min: 1, step: 1 }}
          value={settings.alertLotThresholds?.[key] ?? alertLotThreshold(settings, key)} onChange={handleSettingsChange} />)}
      </Box>
      <Typography variant="body2" color="text.secondary" sx={{ mt: 1.5 }}>
        Swing alerts trigger when net lots move by at least this many lots in five minutes. SENSEX trades far fewer lots, so it needs a smaller number. AC/DD alerts trigger on option volume surges above 250%.
      </Typography>

      <Divider sx={{ my: 2.5 }} />
      </>}
      <TextField id="alert-email" type="email" name="alertEmail" label="Alert email" placeholder="Optional email for alert delivery"
        value={settings.alertEmail || ""} onChange={handleSettingsChange} fullWidth
        helperText="Email is optional. Without email, alerts still show in the app under My trading." />

      <Stack direction="row" justifyContent="flex-end" sx={{ mt: 3 }}>
        <Button type="submit" variant="contained" startIcon={<Save size={17} />} size="large">Save settings</Button>
      </Stack>
    </GlassCard>
  </PageShell>;
}
