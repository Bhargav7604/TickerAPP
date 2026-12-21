import React, { lazy, Suspense, useState } from "react";
import { Box, Button, Paper, Stack, Typography } from "@mui/material";
import { ArrowRight, CircleCheck, LogOut, MessageCircle, Settings } from "lucide-react";
import logo from "../assets/brand/samatryx_horizontal_colour-on-light.svg";
import logoOnDark from "../assets/brand/samatryx_horizontal_colour-on-dark.svg";
import { useTheme } from "../theme";
import { LegalFooter } from "./legal";

// 21 Dec 2026: after sign-up, before the terminal. First the plan step (plans or a coupon), then, for a coupon with a
// WhatsApp community, the community step. Both are full pages, outside the terminal.

const Plans = lazy(() => import("./plans"));
const WHATSAPP = "#25D366";

function Header({ email, actions }) {
  const { theme } = useTheme();
  return <Stack component="header" direction="row" alignItems="center" spacing={1.5} sx={{ px: { xs: 2, sm: 4 }, py: 2, borderBottom: 1, borderColor: "divider" }}>
    <Box component="img" src={theme === "dark" ? logoOnDark : logo} alt="Samatryx Terminal" sx={{ height: 34 }} />
    <Box sx={{ flex: 1 }} />
    {email && <Typography variant="body2" color="text.secondary" sx={{ display: { xs: "none", sm: "block" } }}>{email}</Typography>}
    {actions}
  </Stack>;
}

/** The plan step: the pricing cards and the coupon box. Account settings stay reachable (download or delete my data). */
export function ChoosePlan({ api, email, onPaid, onCoupon, onAccount, onLogout }) {
  return <Box sx={{ minHeight: "100vh", display: "flex", flexDirection: "column" }}>
    <Header email={email} actions={<>
      <Button size="small" startIcon={<Settings size={16} />} onClick={onAccount}>Account</Button>
      <Button size="small" startIcon={<LogOut size={16} />} onClick={onLogout}>Sign out</Button>
    </>} />
    <Box component="main" sx={{ flex: 1, py: 2 }}>
      <Suspense fallback={<div className="eq-empty" role="status">Loading plans…</div>}>
        <Plans api={api} planRequired newAccount onPaid={onPaid} onCoupon={onCoupon} />
      </Suspense>
    </Box>
    <LegalFooter sx={{ pb: 3 }} />
  </Box>;
}

/** The community step: Join opens the WhatsApp link; Continue opens once Join has been tapped. */
export function CommunityStep({ api, link, accessUntilText, onDone, onLogout }) {
  const [tapped, setTapped] = useState(false);
  const join = () => {
    setTapped(true);
    api?.communityJoined?.().catch(() => {});   // recorded for admin; the step still opens if the call fails
  };
  return <Box sx={{ minHeight: "100vh", display: "flex", flexDirection: "column" }}>
    <Header actions={<Button size="small" startIcon={<LogOut size={16} />} onClick={onLogout}>Sign out</Button>} />
    <Box component="main" sx={{ flex: 1, display: "grid", placeItems: "center", px: 2, py: 4 }}>
      <Paper component="section" aria-label="Join the WhatsApp community" sx={{ width: "100%", maxWidth: 560, p: { xs: 3, sm: 5 }, borderRadius: "20px", textAlign: "center" }}>
        <Box aria-hidden="true" sx={{ width: 72, height: 72, mx: "auto", mb: 2.5, borderRadius: "22px", display: "grid", placeItems: "center", bgcolor: "rgba(37, 211, 102, 0.14)" }}>
          <MessageCircle size={38} color={WHATSAPP} strokeWidth={2.2} />
        </Box>
        <Stack direction="row" spacing={0.75} justifyContent="center" alignItems="center" sx={{ mb: 1.5, color: "success.main" }}>
          <CircleCheck size={18} aria-hidden="true" />
          <Typography sx={{ fontWeight: 700 }}>{accessUntilText ? `Coupon applied: free until ${accessUntilText}` : "Coupon applied"}</Typography>
        </Stack>
        <Typography variant="h1" component="h1" sx={{ fontSize: { xs: "1.5rem", sm: "1.85rem" }, mb: 1.5 }}>Join the Samatryx community on WhatsApp</Typography>
        <Typography color="text.secondary" sx={{ mb: 3 }}>
          One more step: join our WhatsApp community for updates and help. Tap Join, then come back here to continue.
        </Typography>
        <Stack spacing={1.5}>
          <Button component="a" href={link} target="_blank" rel="noopener noreferrer" onClick={join} size="large" startIcon={<MessageCircle size={20} />}
            sx={{ height: 52, borderRadius: 99, fontWeight: 700, fontSize: 16, bgcolor: "#0E7F43", color: "#fff", "&:hover": { bgcolor: "#0A6634" } }}>
            Join WhatsApp community
          </Button>
          <Button variant="contained" size="large" endIcon={<ArrowRight size={18} />} disabled={!tapped} onClick={onDone} sx={{ height: 52, borderRadius: 99, fontWeight: 700 }}>
            Continue to Samatryx Terminal
          </Button>
          {!tapped && <Typography variant="caption" color="text.secondary">Continue opens after you tap Join. WhatsApp opens in a new tab.</Typography>}
        </Stack>
      </Paper>
    </Box>
    <LegalFooter sx={{ pb: 3 }} />
  </Box>;
}
