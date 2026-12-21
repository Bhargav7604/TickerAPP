// Instructions v1.0, A6: the only alerts a user can set. Each is sent once per level per day, with the same text in the app
// (My trading > Alerts), on Telegram when linked, and by email when an alert email is saved.
import React, { useEffect, useState } from "react";
import { Box, Button, Divider, FormControlLabel, MenuItem, Stack, Switch, TextField, Typography } from "@mui/material";
import { X } from "lucide-react";
import { formatDateIst } from "../dates";

const LEVEL_KINDS = [
  ["price_level", "My price levels", "Alert when the index spot crosses this level."],
  ["straddle_level", "My straddle levels", "Alert when the index's nearest-expiry ATM straddle crosses this level."],
];
const number = value => Number(value).toLocaleString("en-IN", { maximumFractionDigits: 2 });

/** Loads and changes the signed-in user's alert rules through the trader API. */
export function useAlertRules(api) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => {
    if (!api?.alerts) return undefined;
    const abort = new AbortController();
    api.alerts(abort.signal).then(setData).catch(exc => { if (!abort.signal.aborted) setError(exc.message); });
    return () => abort.abort();
  }, [api]);
  const change = async body => {
    try { setData(await api.saveAlert(body)); setError(""); return true; } catch (exc) { setError(exc.message); return false; }
  };
  return { data, error, change };
}

function LevelList({ kind, title, note, data, change }) {
  const indexes = data.indexes || [];
  const [form, setForm] = useState({ index: indexes[0]?.[0] || "nifty", level: "" });
  const rules = data.rules.filter(rule => rule.kind === kind);
  const add = async event => {
    event.preventDefault();
    if (await change({ kind, index: form.index, level: form.level })) setForm(previous => ({ ...previous, level: "" }));
  };
  return <Box component="section" aria-label={title} sx={{ mt: 2 }}>
    <Typography variant="subtitle1">{title}</Typography>
    <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>{note}</Typography>
    <Stack component="ul" spacing={0.5} sx={{ listStyle: "none", p: 0, m: 0, mb: 1 }}>
      {rules.map(rule => <Box component="li" key={rule.id} sx={{ display: "flex", alignItems: "center", gap: 1 }}>
        <Typography sx={{ fontWeight: 700 }}>{rule.label} {number(rule.level)}</Typography>
        <Button size="small" startIcon={<X size={14} />} onClick={() => change({ remove: rule.id })} aria-label={`Remove ${rule.label} ${number(rule.level)}`}>Remove</Button>
      </Box>)}
    </Stack>
    <Box component="form" onSubmit={add} sx={{ display: "flex", flexWrap: "wrap", gap: 1, alignItems: "center" }}>
      <TextField select size="small" label="Index" value={form.index} onChange={event => setForm(previous => ({ ...previous, index: event.target.value }))}
        SelectProps={{ inputProps: { "aria-label": `${title} index` } }} sx={{ minWidth: 140 }}>
        {indexes.map(([key, label]) => <MenuItem key={key} value={key}>{label}</MenuItem>)}
      </TextField>
      <TextField size="small" label="Level" value={form.level} inputProps={{ inputMode: "decimal", "aria-label": `${title} level` }}
        onChange={event => setForm(previous => ({ ...previous, level: event.target.value.replace(/[^0-9.]/g, "") }))} sx={{ width: 140 }} />
      <Button type="submit" variant="outlined" disabled={!form.level}>Add</Button>
    </Box>
  </Box>;
}

/** Settings: yesterday's high or low per index, the user's price levels and straddle levels. */
export default function PriceAlertSettings({ api }) {
  const { data, error, change } = useAlertRules(api);
  if (!api?.alerts) return null;
  if (!data) return error ? <Typography role="alert" color="error">{error}</Typography> : <Typography role="status">Loading alerts…</Typography>;
  const daily = key => data.rules.find(rule => rule.kind === "prev_high_low" && rule.index === key);
  return <Box>
    {error && <Typography role="alert" color="error" sx={{ mb: 1 }}>{error}</Typography>}
    <Box component="section" aria-label="Yesterday's high or low">
      <Typography variant="subtitle1">Yesterday's high or low</Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>Alert when the index spot crosses the last trading day's high or low.</Typography>
      <Box sx={{ display: "flex", flexWrap: "wrap", gap: 2 }}>
        {(data.indexes || []).map(([key, label]) => {
          const rule = daily(key);
          return <FormControlLabel key={key} label={label}
            control={<Switch checked={Boolean(rule)} onChange={() => change(rule ? { remove: rule.id } : { kind: "prev_high_low", index: key })} />} />;
        })}
      </Box>
    </Box>
    <Divider sx={{ my: 2 }} />
    {LEVEL_KINDS.map(([kind, title, note]) => <LevelList key={kind} kind={kind} title={title} note={note} data={data} change={change} />)}
    <Typography variant="body2" color="text.secondary" sx={{ mt: 2 }}>
      Each alert is sent once a day per level: in the app under My trading, on Telegram {data.telegram ? "(linked)" : "when you link it in My trading"}, and by email when an alert email is saved below.
    </Typography>
  </Box>;
}

/** My trading > Alerts: what was sent, newest first. */
export function SentAlerts({ api }) {
  const { data, error } = useAlertRules(api);
  if (error) return <p className="desk-error" role="alert">{error}</p>;
  if (!data) return <p role="status">Loading alerts…</p>;
  const time = seconds => `${formatDateIst(seconds)}, ${new Date(seconds * 1000).toLocaleTimeString("en-GB", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit" })}`;
  return <section className="desk-card"><h2>Alerts</h2>
    {!data.alerts.length && <p className="desk-muted">No alerts sent yet. Set yesterday's high or low, price levels or straddle levels in Settings.</p>}
    <ul className="desk-alerts">{data.alerts.map(alert => <li key={alert.id}>
      <span className="desk-time">{time(alert.time)}</span>
      <span className="desk-alert-text">{alert.message}</span>
    </li>)}</ul>
  </section>;
}
