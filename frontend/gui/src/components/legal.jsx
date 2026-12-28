import React from "react";
import { Box, Link, Paper, Stack, Typography } from "@mui/material";
import { ArrowLeft } from "lucide-react";
import logo from "../assets/brand/samatryx_horizontal_colour-on-light.svg";
import logoOnDark from "../assets/brand/samatryx_horizontal_colour-on-dark.svg";
import { useTheme } from "../theme";
import { LEGAL_TEXT, LEGAL_UPDATED } from "../legalText";

// Instructions v1.0, A7: six legal pages anyone can open without signing in, linked from the footer (landing, sign-in,
// sign-up, plan and signed-in pages). 21 Dec 2026: general terms until the lawyer-reviewed text replaces them.
export const LEGAL_PAGES = [
  ["terms", "Terms"], ["privacy", "Privacy"], ["refund", "Refund"],
  ["risk-notice", "Risk Notice"], ["methodology", "Methodology"], ["complaints", "Complaint Contact"],
];
export const FOOTER_TEXT = "Samatryx Terminal is a market-data and analytics tool. It does not give investment advice or buy or sell recommendations. "
  + "F&O trading is high risk.";
export const POWERED_BY = "Powered by Kirtan Advisory Pvt Ltd.";   // 24 Dec 2026: the last line of every page
const PREFIX = "#legal/";

export const legalHref = key => `${PREFIX}${key}`;
export const legalPageFromHash = (hash = window.location.hash) => {
  const key = hash.startsWith(PREFIX) ? hash.slice(PREFIX.length) : null;
  return LEGAL_PAGES.some(([page]) => page === key) ? key : null;
};

function Section({ heading, paragraphs = [], bullets = [] }) {
  return <Box component="section" aria-label={heading}>
    <Typography variant="h2" component="h2" sx={{ fontSize: "1.05rem", mb: 0.75 }}>{heading}</Typography>
    {paragraphs.map(text => <Typography key={text} variant="body2" sx={{ mb: 1, lineHeight: 1.65 }}>{text}</Typography>)}
    {bullets.length > 0 && <Box component="ul" sx={{ m: 0, pl: 2.5, "& li": { mb: 0.6, fontSize: 14, lineHeight: 1.6 } }}>
      {bullets.map(text => <li key={text}>{text}</li>)}
    </Box>}
  </Box>;
}

export function LegalFooter({ sx }) {
  return <Box component="footer" aria-label="Legal" sx={{ px: { xs: 1.5, sm: 2.5 }, pt: 2, pb: { xs: "calc(72px + env(safe-area-inset-bottom, 0px))", md: 3 },
    borderTop: 1, borderColor: "divider", textAlign: "center", ...sx }}>
    <Typography variant="caption" component="p" color="text.secondary" sx={{ maxWidth: 760, mx: "auto" }}>{FOOTER_TEXT}</Typography>
    <Stack component="nav" aria-label="Legal pages" direction="row" useFlexGap flexWrap="wrap" justifyContent="center" gap="4px 16px" sx={{ mt: 1 }}>
      {LEGAL_PAGES.map(([key, label]) => <Link key={key} href={legalHref(key)} underline="hover" sx={{ fontSize: 12.5, fontWeight: 700 }}>{label}</Link>)}
      {/* Reopens the cookie bar (site.js); it matters only once a tracking tag is set in admin. */}
      <Link component="button" type="button" data-consent-open underline="hover" sx={{ fontSize: 12.5, fontWeight: 700, verticalAlign: "baseline" }}>Cookie settings</Link>
    </Stack>
    <Typography variant="caption" component="p" color="text.secondary" sx={{ mt: 1.25, fontWeight: 700 }}>{POWERED_BY}</Typography>
  </Box>;
}

export default function LegalPage({ page }) {
  const { theme } = useTheme();
  const [key, title] = LEGAL_PAGES.find(([name]) => name === page) || LEGAL_PAGES[0];
  const text = LEGAL_TEXT[key];
  return <Box sx={{ minHeight: "100vh", display: "flex", flexDirection: "column" }}>
    <Box component="main" sx={{ flex: 1, width: "100%", maxWidth: 820, mx: "auto", px: 2, py: 4 }}>
      <Link href="#" underline="hover" sx={{ display: "inline-flex", alignItems: "center", gap: 0.5, fontSize: 13, fontWeight: 700, mb: 2 }}>
        <ArrowLeft size={15} aria-hidden="true" />Back to Samatryx Terminal
      </Link>
      <Paper component="article" aria-label={title} sx={{ p: { xs: 2.5, sm: 4 }, borderRadius: "16px" }}>
        <Box component="img" src={theme === "dark" ? logoOnDark : logo} alt="Samatryx Terminal" sx={{ height: 40, mb: 2.5 }} />
        <Typography variant="h1" component="h1" sx={{ mb: 0.5 }}>{title}</Typography>
        <Typography variant="caption" color="text.secondary" component="p" sx={{ mb: 2 }}>Last updated {LEGAL_UPDATED}</Typography>
        <Typography sx={{ mb: 2.5, lineHeight: 1.65 }}>{text.intro}</Typography>
        <Stack spacing={2.25}>
          {text.sections.map(section => <Section key={section.heading} {...section} />)}
        </Stack>
      </Paper>
    </Box>
    <LegalFooter sx={{ pb: 3 }} />
  </Box>;
}
