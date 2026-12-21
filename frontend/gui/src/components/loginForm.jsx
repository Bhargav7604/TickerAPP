import React, { useState } from "react";
import { Box, Button, Fade, InputAdornment, Paper, Stack, TextField, Typography } from "@mui/material";
import { ArrowRight, LockKeyhole, ShieldCheck, TrendingUp, TriangleAlert, UserRound } from "lucide-react";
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

export default function LoginForm({ handleLogin }) {
  const [form, setForm] = useState({ username: "", password: "" });
  const { theme } = useTheme();
  const change = event => setForm(previous => ({ ...previous, [event.target.name]: event.target.value }));
  const submit = event => { event.preventDefault(); handleLogin(form); };

  return <Box sx={{ minHeight: "100vh", display: "flex", flexDirection: "column" }}>
  <Box component="main" sx={{ flex: 1, display: "grid", placeItems: "center", px: 2, py: 4 }}>
    <Fade in appear timeout={320}>
      <Paper component="section" aria-label="Samatryx Terminal sign-in" sx={{ width: "100%", maxWidth: 1000, display: "grid", gridTemplateColumns: { xs: "minmax(0, 1fr)", md: "minmax(0, 1fr) minmax(0, 1fr)" }, overflow: "hidden", borderRadius: "16px" }}>
        <Box sx={{ p: { xs: 3, sm: 5 }, display: "flex", flexDirection: "column" }}>
          <Box component="img" src={theme === "dark" ? logoOnDark : logo} alt="Samatryx Terminal" sx={{ alignSelf: "flex-start", height: 64, ml: "-11px", mb: 3.5 }} />
          <Typography variant="h1" component="h1" sx={{ mb: 1 }}>Sign in to Samatryx Terminal</Typography>
          <Typography color="text.secondary" sx={{ mb: 4 }}>Use the username and password from your administrator.</Typography>
          <Stack component="form" id="login-form" spacing={2.25} onSubmit={submit}>
            <TextField required autoFocus label="Username" name="username" id="username-input" placeholder="Enter username"
              autoComplete="username" value={form.username} onChange={change} fullWidth
              InputProps={{ startAdornment: <InputAdornment position="start"><UserRound size={18} /></InputAdornment> }} />
            <TextField required type="password" label="Password" name="password" id="password-input" placeholder="Enter password"
              autoComplete="current-password" value={form.password} onChange={change} fullWidth
              InputProps={{ startAdornment: <InputAdornment position="start"><LockKeyhole size={18} /></InputAdornment> }} />
            <Button type="submit" variant="contained" size="large" endIcon={<ArrowRight size={18} />} sx={{ height: 50, fontSize: "1rem" }}>
              Sign in
            </Button>
          </Stack>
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
