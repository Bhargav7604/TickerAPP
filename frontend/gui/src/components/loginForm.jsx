import React, { useEffect, useState } from "react";
import { Box, Button, Fade, FormHelperText, InputAdornment, Link, Paper, Stack, TextField, ToggleButton, Typography } from "@mui/material";
import { ArrowLeft, ArrowRight, LockKeyhole, ShieldCheck, TrendingUp, TriangleAlert, UserRound } from "lucide-react";
import logo from "../assets/brand/samatryx_horizontal_colour-on-light.svg";
import logoOnDark from "../assets/brand/samatryx_horizontal_colour-on-dark.svg";
import { NavyArea, useTheme } from "../theme";
import { LegalFooter } from "./legal";

const PILLARS = [
  [TrendingUp, "Know the trend", "Market direction, big players and the likely range, in plain words."],
  [TriangleAlert, "Spot the trap", "Support and resistance, money flow and open interest on one screen."],
  [ShieldCheck, "Protect your money", "A check-in before each trade and loss limits."],
];

// The kit's background pattern: a steady grid where one orange cell holds the centre and one green cell breaks out.
const CELL = 46, GAP = 8, COLUMNS = 10, ROWS = 12;
function CellGrid() {
  const step = CELL + GAP;
  const cell = (column, row, fill, dx = 0, dy = 0) => <rect key={`${column}-${row}-${fill}`} x={column * step + dx} y={row * step + dy} width={CELL} height={CELL} rx={12.5} fill={fill} />;
  return <Box component="svg" aria-hidden="true" viewBox={`0 0 ${COLUMNS * step - GAP} ${ROWS * step - GAP}`} preserveAspectRatio="xMaxYMin slice"
    sx={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}>
    {Array.from({ length: COLUMNS * ROWS }, (_, index) => cell(index % COLUMNS, Math.floor(index / COLUMNS), "rgba(255, 255, 255, 0.035)"))}
    {cell(8, 1, "#2BD99B", 10, -12)}
    {cell(6, 2, "#E8590C")}
  </Box>;
}

// Sign-up asks what the person trades (21 Dec 2026); the keys match the server's list.
export const TRADES = [["index_options", "Index options"], ["stock_fno", "Stock F&O"], ["shares", "Shares"], ["commodities", "Commodities"], ["currency", "Currency"]];

// C1: sign-in, sign-up with an email code, and forgot password. `request` sends the anonymous calls.
function useForm(initial) {
  const [form, setForm] = useState(initial);
  // Read the field now: the state update may run later, after React has put the old value back on the input.
  const change = event => { const { name, value } = event.target; setForm(previous => ({ ...previous, [name]: value })); };
  return [form, change, setForm];
}

function Field({ label, name, form, change, ...props }) {
  return <TextField required label={label} name={name} id={`${name}-input`} value={form[name] || ""} onChange={change} fullWidth {...props} />;
}

export default function LoginForm({ handleLogin, request, onToken, initialView = "signin" }) {
  const { theme } = useTheme();
  const [view, setView] = useState(initialView);
  const [trades, setTrades] = useState([]);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [signupStatus, setSignupStatus] = useState(null);   // null until the server answers; then true or false
  const [form, change, setForm] = useForm({ username: "", password: "", name: "", email: "", mobile: "", code: "", newPassword: "" });
  useEffect(() => {
    let alive = true;
    request?.("signup/status/", "GET", null, false, false, true).then(reply => { if (alive) setSignupStatus(Boolean(reply?.open)); });
    return () => { alive = false; };
  }, [request]);
  const go = (next, message = "") => { setView(next); setNotice(message); setError(""); };
  const call = async (route, body) => {
    const reply = await request(route, "POST", body, false, false, true);
    if (reply?.type !== "success") setError(reply?.message || "Something went wrong. Try again.");
    return reply?.type === "success" ? reply : null;
  };
  const submit = async event => {
    event.preventDefault();
    setError("");
    if (view === "signin") {
      const reply = await handleLogin({ username: form.username, password: form.password });
      if (reply?.type === "VerifyEmail") { setForm(old => ({ ...old, email: reply.email })); go("verify", reply.message); }
      else if (reply && reply.type !== "success") setError(reply.message || "Invalid Credentials");
    } else if (view === "signup") {
      if (!trades.length) { setError("Choose what you trade."); return; }
      const reply = await call("signup/", { name: form.name, email: form.email, mobile: form.mobile, password: form.password, trades });
      if (reply) go("verify", reply.message);
    } else if (view === "verify") {
      const reply = await call("signup/verify/", { email: form.email, code: form.code });
      if (reply) { window.samatryxTrack?.("sign_up", { method: "email" }); onToken?.(reply); }
    } else if (view === "forgot") {
      const reply = await call("password/forgot/", { email: form.email });
      if (reply) go("reset", reply.message);
    } else if (view === "reset") {
      const reply = await call("password/reset/", { email: form.email, code: form.code, password: form.newPassword });
      if (reply) { setForm(old => ({ ...old, username: old.email, password: "" })); go("signin", reply.message); }
    }
  };
  const titles = { signin: "Sign in to Samatryx Terminal", signup: "Create your Samatryx Terminal account", verify: "Check your email",
    forgot: "Forgot password", reset: "Choose a new password" };
  const buttons = { signin: "Sign in", signup: "Create account", verify: "Verify", forgot: "Send code", reset: "Change password" };
  const link = (label, onClick) => <Button variant="text" size="small" onClick={onClick} sx={{ px: 0.5, minWidth: 0 }}>{label}</Button>;
  const icon = Icon => ({ startAdornment: <InputAdornment position="start"><Icon size={18} /></InputAdornment> });
  const signupClosed = view === "signup" && signupStatus === false;
  const toggleTrade = key => setTrades(old => (old.includes(key) ? old.filter(item => item !== key) : [...old, key]));

  return <Box sx={{ minHeight: "100vh", display: "flex", flexDirection: "column" }}>
  <Box component="main" sx={{ flex: 1, display: "grid", placeItems: "center", px: 2, py: 4 }}>
    <Fade in appear timeout={320}>
      <Paper component="section" aria-label="Samatryx Terminal sign-in" sx={{ width: "100%", maxWidth: 1000, display: "grid", gridTemplateColumns: { xs: "minmax(0, 1fr)", md: "minmax(0, 1fr) minmax(0, 1fr)" }, overflow: "hidden", borderRadius: "16px" }}>
        <Box sx={{ p: { xs: 3, sm: 5 }, display: "flex", flexDirection: "column" }}>
          <Link href="#" underline="hover" sx={{ alignSelf: "flex-start", display: "inline-flex", alignItems: "center", gap: 0.5, fontSize: 13, fontWeight: 700, mb: 2 }}>
            <ArrowLeft size={15} aria-hidden="true" />Home
          </Link>
          <Box component="img" src={theme === "dark" ? logoOnDark : logo} alt="Samatryx Terminal" sx={{ alignSelf: "flex-start", height: 52, mb: 3.5 }} />
          <Typography variant="h1" component="h1" sx={{ mb: 3 }}>{titles[view]}</Typography>
          {notice && <Typography role="status" color="text.secondary" sx={{ mb: 2 }}>{notice}</Typography>}
          {signupClosed && <Typography role="status" color="warning.main" sx={{ mb: 2, fontWeight: 600 }}>Sign-up is not open yet. Please check back soon.</Typography>}
          {error && <Typography role="alert" color="error.main" sx={{ mb: 2, fontWeight: 600 }}>{error}</Typography>}
          <Stack component="form" id="login-form" spacing={2.25} onSubmit={submit}>
            {view === "signin" && <>
              <Field autoFocus label="Email or username" name="username" form={form} change={change} autoComplete="username" InputProps={icon(UserRound)} />
              <Field type="password" label="Password" name="password" form={form} change={change} autoComplete="current-password" InputProps={icon(LockKeyhole)} />
            </>}
            {view === "signup" && <>
              <Field autoFocus label="Name" name="name" form={form} change={change} autoComplete="name" />
              <Field type="email" label="Email" name="email" form={form} change={change} autoComplete="email" />
              <Field type="tel" label="Mobile" name="mobile" form={form} change={change} autoComplete="tel" inputProps={{ inputMode: "tel" }} />
              <Field type="password" label="Password" name="password" form={form} change={change} autoComplete="new-password" helperText="At least 8 characters; not a common password or only numbers." />
              <Box role="group" aria-labelledby="trades-label">
                <Typography id="trades-label" variant="body2" sx={{ fontWeight: 700, mb: 1 }}>What do you trade? <Box component="span" sx={{ color: "text.secondary", fontWeight: 500 }}>(choose all that apply)</Box></Typography>
                <Stack direction="row" useFlexGap flexWrap="wrap" gap={1}>
                  {TRADES.map(([key, label]) => <ToggleButton key={key} value={key} size="small" selected={trades.includes(key)} aria-pressed={trades.includes(key)}
                    onChange={() => toggleTrade(key)} sx={{ borderRadius: 99, px: 1.75, textTransform: "none", fontWeight: 600, border: "1px solid", borderColor: "divider",
                    color: "text.primary", "&.Mui-selected, &.Mui-selected:hover": { bgcolor: "primary.main", color: "primary.contrastText", borderColor: "primary.main" } }}>{label}</ToggleButton>)}
                </Stack>
                <FormHelperText>Helps us show you the right markets first.</FormHelperText>
              </Box>
            </>}
            {(view === "forgot") && <Field autoFocus type="email" label="Email" name="email" form={form} change={change} autoComplete="email" />}
            {(view === "verify" || view === "reset") && <Field autoFocus label="Six-digit code" name="code" form={form} change={change}
              autoComplete="one-time-code" inputProps={{ inputMode: "numeric", maxLength: 6 }} />}
            {view === "reset" && <Field type="password" label="New password" name="newPassword" form={form} change={change} autoComplete="new-password" />}
            <Button type="submit" variant="contained" size="large" endIcon={<ArrowRight size={18} />} disabled={signupClosed} sx={{ height: 50, fontSize: "1rem" }}>
              {buttons[view]}
            </Button>
          </Stack>
          <Stack direction="row" spacing={1} useFlexGap flexWrap="wrap" sx={{ mt: 1.5 }}>
            {view === "signin" && link("Forgot password?", () => { setForm(old => ({ ...old, email: old.username.includes("@") ? old.username : "" })); go("forgot"); })}
            {view === "verify" && link("Send a new code", async () => { const reply = await call("signup/resend/", { email: form.email }); if (reply) setNotice(reply.message); })}
            {view !== "signin" && link("Back to sign in", () => go("signin"))}
          </Stack>
          {/* 21 Dec 2026: always offered on the sign-in page; while sign-up is closed the form says it is not open yet */}
          {view === "signin" && <Typography variant="body2" color="text.secondary" sx={{ mt: 1.5, display: "flex", alignItems: "center", gap: 0.5, flexWrap: "wrap" }}>
            Don&rsquo;t have an account?
            <Button variant="text" size="small" aria-label="Create an account" onClick={() => go("signup")} sx={{ px: 0.5, minWidth: 0, fontWeight: 700 }}>Create one</Button>
          </Typography>}
          <Typography variant="body2" color="text.secondary" sx={{ mt: "auto", pt: 4, fontSize: 13 }}>
            Samatryx Terminal describes the market. It does not give buy or sell advice. F&amp;O trading is high risk, and most individual traders lose money.
          </Typography>
        </Box>

        <NavyArea>
          <Box sx={{
            display: { xs: "none", md: "flex" }, flexDirection: "column", justifyContent: "flex-end", gap: 4, p: 5, pt: 26, position: "relative", overflow: "hidden",
            bgcolor: "background.paper", color: "text.primary",
          }}>
            <CellGrid />
            <Typography variant="h2" component="p" sx={{ position: "relative", fontSize: "1.9rem", lineHeight: 1.2, letterSpacing: "-0.015em" }}>Know the trend. Spot the trap. Protect your money.</Typography>
            <Stack spacing={2.25} sx={{ position: "relative" }}>
              {PILLARS.map(([Icon, title, text]) => <Stack key={title} direction="row" spacing={1.75} alignItems="flex-start">
                <Box aria-hidden="true" sx={{ flex: "none", width: 38, height: 38, borderRadius: "10px", display: "grid", placeItems: "center", bgcolor: "background.tint" }}>
                  <Icon size={18} />
                </Box>
                <Box>
                  <Typography variant="subtitle1" component="p">{title}</Typography>
                  <Typography variant="body2" color="text.secondary">{text}</Typography>
                </Box>
              </Stack>)}
            </Stack>
          </Box>
        </NavyArea>
      </Paper>
    </Fade>
  </Box>
  <LegalFooter sx={{ pb: 3 }} />
  </Box>;
}
