import React from "react";
import { AppBar, Box, IconButton, Toolbar, Tooltip } from "@mui/material";
import { Gauge, House, Layers, LayoutDashboard, Moon, Newspaper, RefreshCw, Sun, WalletCards, Wrench, Zap } from "lucide-react";
import logo from "../assets/brand/samatryx_horizontal_colour-on-dark.svg";
import { NavyArea, useTheme } from "../theme";
import { getSwitches } from "../switches";

// C5: eight menu pages. Each holds the old pages as tabs; old links open the new place.
export const NAV_ITEMS = [
  ["dashboard", "Dashboard", "Dashboard", House],
  ["indices", "Indices", "Indices", Gauge],
  ["scanner", "Scanner", "Scanner", Zap],
  ["options", "Options", "Options", Layers],
  ["charts", "Charts", "Charts", LayoutDashboard],
  ["trading", "My Trading", "My Trading", WalletCards],
  ["tools", "Tools", "Tools", Wrench],
  ["news", "News", "News", Newspaper],
];
// Tabs of each menu page: [page id, tab name, address after the page name]. Settings opens from the profile button.
export const SECTIONS = {
  dashboard: [["dashboard", "Dashboard", ""]],
  indices: [["index-analysis", "Index Analysis", "analysis"], ["index-desk", "Index desk", "desk"], ["index-stocks", "Index Stocks", "stocks"], ["levels", "Levels and session phases", "levels"]],
  scanner: [["money-flow", "Money Flow", "money-flow"], ["intraday", "Intraday scanner", "intraday"]],
  options: [["option-chain", "Option chain", "chain"], ["oi-analysis", "OI Analysis", "oi"], ["straddles", "Straddle Chart", "straddle"],
    ["index-options", "Index Options", "index-options"], ["equity", "Equity futures and options", "equity"]],
  charts: [["charts", "Live Charts", ""], ["footprint", "Footprint candles", "footprint"]],
  trading: [["trading", "My Trading", ""]],
  tools: [["tools", "Calculators and watchlist", "calculators"], ["holidays", "Market Holidays", "holidays"]],
  news: [["news", "News and company filings", ""]],
  settings: [["settings", "Settings", ""], ["plans", "Plans", "plans"]],
};
// Pages that show only while their admin switch is on.
const SWITCHED_PAGES = { "index-desk": "indexDesk" };
export const pageOn = (page, switches = getSwitches()) => !SWITCHED_PAGES[page] || Boolean(switches[SWITCHED_PAGES[page]]);
export const PAGES = Object.values(SECTIONS).flat().map(([id]) => id);
export const sectionOf = page => SECTIONS[page] ? page : Object.keys(SECTIONS).find(section => SECTIONS[section].some(([id]) => id === page)) || "dashboard";
export const firstPage = section => (SECTIONS[section] || SECTIONS.dashboard)[0][0];
export const pagePath = page => {
  const section = sectionOf(page);
  const slug = (SECTIONS[section].find(([id]) => id === page) || [])[2];
  return slug ? `${section}/${slug}` : section;
};
// Old addresses: the old page names, plus #market and #index for Home.
const OLD_LINKS = { market: "dashboard", index: "dashboard" };
export const pageFromPath = hash => {
  const [section, slug = ""] = hash.split("/");
  if (SECTIONS[section]) return (SECTIONS[section].find(([, , path]) => path === slug) || SECTIONS[section][0])[0];
  if (PAGES.includes(hash)) return hash;
  return OLD_LINKS[hash] || "dashboard";
};
// One menu group; the sidebar shows no group title for it.
export const NAV_GROUPS = [["Pages", NAV_ITEMS.map(([id]) => id)]];
export const groupNavItems = items => {
  const grouped = NAV_GROUPS.map(([title, pages]) => [title, pages.map(page => items.find(([id]) => id === page)).filter(Boolean)]);
  const rest = items.filter(([id]) => !NAV_GROUPS.some(([, pages]) => pages.includes(id)));
  return [...grouped, ["Pages found", rest]].filter(([, rows]) => rows.length);
};
// Pages that poll their own data; the refresh button only applies to Index Analysis's market tables.
export const OWN_REFRESH = PAGES.filter(page => page !== "index-analysis");
// C4: the phone's bottom menu. The other pages open from the menu button at the top.
export const MOBILE_ITEMS = ["dashboard", "options", "scanner", "charts", "trading"];
// Pages about NSE/BSE stocks and index options; the Commodity market hides them.
export const INDIA_ONLY_SECTIONS = ["indices", "scanner", "options"];
// Footprint candles are index futures, so that tab leaves with them.
export const INDIA_ONLY = [...INDIA_ONLY_SECTIONS.flatMap(section => SECTIONS[section].map(([id]) => id)), "footprint"];
export const tabsFor = (section, market) => (SECTIONS[section] || []).filter(([id]) => pageOn(id) && (market !== "commodity" || !INDIA_ONLY.includes(id)));
const COMMODITY_MOBILE_ITEMS = ["dashboard", "charts", "trading", "tools"];
export const navItemsFor = market => market === "commodity" ? NAV_ITEMS.filter(([id]) => !INDIA_ONLY_SECTIONS.includes(id)) : NAV_ITEMS;
export const mobileItemsFor = market => market === "commodity" ? COMMODITY_MOBILE_ITEMS : MOBILE_ITEMS;
// Search in the menu also finds the tabs by their old page names.
export const searchTabs = (items, words) => !words ? [] : items.flatMap(([section, , , Icon]) => (SECTIONS[section] || [])
  .filter(([id, label]) => pageOn(id) && SECTIONS[section].length > 1 && label.toLowerCase().includes(words) && id !== section).map(([id, label]) => [id, label, label, Icon]));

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
  return <NavyArea><AppBar position="sticky" sx={{ top: 0, zIndex: theme => theme.zIndex.appBar, display: { xs: "flex", md: "none" } }}>
    <Toolbar sx={{ gap: 1, minHeight: { xs: 60 }, px: { xs: 1, sm: 2 } }}>
      <Tooltip title="Menu">
        <IconButton aria-label="Open menu" aria-haspopup="dialog" aria-expanded={menuOpen} onClick={onMenu} sx={{ width: 40, height: 40, borderRadius: 3 }}><BurgerIcon /></IconButton>
      </Tooltip>
      <Box component="button" type="button" onClick={() => changePage("dashboard")} aria-label="Samatryx Terminal home"
        sx={{ display: "flex", alignItems: "center", border: 0, background: "none", p: 0.5, cursor: "pointer", borderRadius: 2, flex: "none" }}>
        <Box component="img" src={logo} alt="" sx={{ height: 36, display: "block" }} />
      </Box>
      <Box sx={{ flex: 1 }} />
      {!OWN_REFRESH.includes(currentPage) && handleDashboardRefresh && <Tooltip title="Refresh market data">
        <IconButton aria-label="Refresh market data" onClick={handleDashboardRefresh}><RefreshCw size={20} /></IconButton>
      </Tooltip>}
      <Tooltip title={themeLabel}>
        <IconButton aria-label={themeLabel} onClick={toggleTheme}>{dark ? <Sun size={20} /> : <Moon size={20} />}</IconButton>
      </Tooltip>
    </Toolbar>
  </AppBar></NavyArea>;
}
