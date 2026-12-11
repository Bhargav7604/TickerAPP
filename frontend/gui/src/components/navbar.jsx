import React from "react";
import { AppBar, Box, IconButton, Toolbar, Tooltip } from "@mui/material";
import { Activity, CalendarDays, ChartNoAxesColumn, ChartScatter, ChartSpline, Gauge, House, Layers, LayoutDashboard, Moon, Newspaper, RefreshCw, Settings, Sun, WalletCards, Waves, Wrench, Zap } from "lucide-react";
import logo from "../assets/brand/utraders-logo-dark.png";
import logoOnDark from "../assets/brand/utraders-logo-light.png";
import brandMark from "../assets/brand/utraders-mark.png";
import { useTheme } from "../theme";

// Home is the Market page in the Indian market and the commodity Home in the Commodity market.
export const NAV_ITEMS = [
  ["dashboard", "Home", "Home", House],
  ["index-analysis", "Index Analysis", "Signals", Gauge],
  ["money-flow", "Money Flow", "Flow", Waves],
  ["intraday", "Intraday", "Intraday", Zap],
  ["index-stocks", "Index Stocks", "Stocks", ChartScatter],
  ["charts", "Live Charts", "Charts", LayoutDashboard],
  ["straddles", "Straddle Chart", "Straddle", ChartSpline],
  ["equity", "Equity", "Equity", ChartNoAxesColumn],
  ["index-options", "Index Options", "Options", Layers],
  ["oi-analysis", "OI Analysis", "OI", Activity],
  ["tools", "Tools", "Tools", Wrench],
  ["holidays", "Market Holidays", "Holidays", CalendarDays],
  ["news", "News", "News", Newspaper],
  ["trading", "My Trading", "Trading", WalletCards],
  ["settings", "Settings", "Settings", Settings],
];
// The menu shows the pages in these sections, in this order.
export const NAV_GROUPS = [
  ["Overview", ["dashboard"]],
  ["Analysis", ["index-analysis", "money-flow", "intraday", "index-stocks", "charts"]],
  ["F&O", ["straddles", "equity", "index-options", "oi-analysis"]],
  ["Planning", ["tools", "holidays", "news"]],
  ["Account", ["trading", "settings"]],
];
// Splits menu rows into their sections, keeping only sections that still have a row.
export const groupNavItems = items => {
  const grouped = NAV_GROUPS.map(([title, pages]) => [title, pages.map(page => items.find(([id]) => id === page)).filter(Boolean)]);
  const rest = items.filter(([id]) => !NAV_GROUPS.some(([, pages]) => pages.includes(id)));
  return [...grouped, ["More", rest]].filter(([, rows]) => rows.length);
};
// Pages that poll their own data; the refresh button only applies to Index Analysis's market tables.
export const OWN_REFRESH = ["dashboard", "straddles", "news", "money-flow", "intraday", "charts", "index-stocks", "equity", "index-options", "oi-analysis", "tools", "holidays", "trading", "settings"];
// The phone's bottom bar keeps the busiest pages; the rest are under More (the full menu).
export const MOBILE_ITEMS = ["dashboard", "money-flow", "intraday", "oi-analysis", "straddles"];
// Pages about NSE/BSE stocks and index options; the Commodity market hides them.
export const INDIA_ONLY = ["index-analysis", "money-flow", "intraday", "index-stocks", "straddles", "equity", "index-options", "oi-analysis"];
const COMMODITY_MOBILE_ITEMS = ["dashboard", "charts", "tools", "trading"];
export const navItemsFor = market => market === "commodity" ? NAV_ITEMS.filter(([id]) => !INDIA_ONLY.includes(id)) : NAV_ITEMS;
export const mobileItemsFor = market => market === "commodity" ? COMMODITY_MOBILE_ITEMS : MOBILE_ITEMS;

// Three uneven lines that even out on hover.
export function BurgerIcon() {
  return <Box aria-hidden="true" sx={{
    display: "grid", gap: "4px", width: 18, justifyItems: "start",
    "& span": { display: "block", height: 2, borderRadius: 2, bgcolor: "currentColor", transition: "width 200ms ease" },
    "& span:nth-of-type(1)": { width: "100%" }, "& span:nth-of-type(2)": { width: "60%" }, "& span:nth-of-type(3)": { width: "80%" },
    "button:hover & span": { width: "100%" },
  }}><span /><span /><span /></Box>;
}

// Phones and small tablets only; from 900px wide the sidebar holds all of this.
export default function Navbar({ changePage = () => {}, currentPage, handleDashboardRefresh, onMenu = () => {}, menuOpen = false }) {
  const { theme, toggleTheme } = useTheme();
  const dark = theme === "dark";
  const themeLabel = dark ? "Switch to light mode" : "Switch to dark mode";
  return <AppBar position="sticky" sx={{ top: 0, zIndex: theme => theme.zIndex.appBar, display: { xs: "flex", md: "none" } }}>
    <Toolbar sx={{ gap: 1, minHeight: { xs: 60 }, px: { xs: 1, sm: 2 } }}>
      <Tooltip title="Menu">
        <IconButton aria-label="Open menu" aria-haspopup="dialog" aria-expanded={menuOpen} onClick={onMenu} sx={{ width: 40, height: 40, borderRadius: 3 }}><BurgerIcon /></IconButton>
      </Tooltip>
      <Box component="button" type="button" onClick={() => changePage("dashboard")} aria-label="Utraders dashboard"
        sx={{ display: "flex", alignItems: "center", border: 0, background: "none", p: 0.5, cursor: "pointer", borderRadius: 2, flex: "none" }}>
        <Box component="img" src={dark ? logoOnDark : logo} alt="" sx={{ height: 38, display: { xs: "none", sm: "block" } }} />
        <Box component="img" src={brandMark} alt="" sx={{ height: 34, display: { xs: "block", sm: "none" } }} />
      </Box>
      <Box sx={{ flex: 1 }} />
      {!OWN_REFRESH.includes(currentPage) && handleDashboardRefresh && <Tooltip title="Refresh market data">
        <IconButton aria-label="Refresh market data" onClick={handleDashboardRefresh}><RefreshCw size={20} /></IconButton>
      </Tooltip>}
      <Tooltip title={themeLabel}>
        <IconButton aria-label={themeLabel} onClick={toggleTheme}>{dark ? <Sun size={20} /> : <Moon size={20} />}</IconButton>
      </Tooltip>
    </Toolbar>
  </AppBar>;
}
