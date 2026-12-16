import { alpha, createTheme } from "@mui/material/styles";
import { NAVY, SANS, TOKENS } from "./brand";

export { MONO } from "./brand";

// Samatryx look: flat navy and white cells with rounded-square corners and hairline edges, in light or dark.
// No gradients, glows or blinking colour: the market is loud, the screen is not.
const BAR = { backgroundColor: NAVY, backgroundImage: "none", border: 0 };

export function makeTheme(mode = "light") {
  const t = TOKENS[mode] || TOKENS.light;
  const edge = `0 0 0 1px ${t.edge}`;  // a hairline drawn as a shadow, so it never shifts the layout
  const surface = { backgroundColor: t.surface, backgroundImage: "none", border: 0, boxShadow: edge };
  const popped = { backgroundColor: t.surface, boxShadow: `${edge}, ${t.pop}` };
  return createTheme({
    palette: {
      mode,
      primary: { main: t.fill, dark: t.fillHover, contrastText: t.onFill },
      secondary: { main: t.mark, contrastText: "#ffffff" },
      success: { main: t.success },
      error: { main: t.error },
      warning: { main: t.warning },
      info: { main: t.accent },
      // Links and selected text: a lighter navy on white, a pale navy in dark mode.
      accent: { main: t.accent },
      // The small "you are here" line under tabs and beside the menu row.
      mark: { main: t.mark },
      text: { primary: t.ink, secondary: t.muted },
      background: { default: t.page, paper: t.surface, subtle: t.subtle, tint: t.tint },
      divider: t.line,
      action: { hover: t.hover },
    },
    shape: { borderRadius: 4 }, // one step of an sx borderRadius: 2 is a small cell, 3 a panel
    typography: {
      fontFamily: SANS,
      h1: { fontSize: "1.65rem", fontWeight: 800, letterSpacing: "-0.01em" },
      h2: { fontSize: "1.15rem", fontWeight: 800 },
      h3: { fontSize: "0.95rem", fontWeight: 800 },
      subtitle1: { fontWeight: 700 },
      overline: { fontSize: "0.7rem", fontWeight: 800, letterSpacing: "0.08em", lineHeight: 1.6 },
      button: { textTransform: "none", fontWeight: 700 },
    },
    transitions: { duration: { shortest: 120, shorter: 160, short: 200, standard: 240, enteringScreen: 220, leavingScreen: 160 } },
    components: {
      MuiCssBaseline: {
        styleOverrides: {
          body: {
            color: t.ink,
            minHeight: "100vh",
            backgroundColor: t.page,
            fontVariantNumeric: "tabular-nums",
            transition: "background-color 200ms ease, color 200ms ease",
          },
          "::selection": { background: alpha(t.accent, 0.24) },
          "@media (prefers-reduced-motion: reduce)": {
            "*, *::before, *::after": { animationDuration: "0.01ms !important", transitionDuration: "0.01ms !important" },
          },
        },
      },
      MuiPaper: { defaultProps: { elevation: 0 }, styleOverrides: { root: surface, rounded: { borderRadius: 12 } } },
      MuiCard: { styleOverrides: { root: { borderRadius: 12, transition: "box-shadow 200ms ease" } } },
      MuiAppBar: {
        defaultProps: { elevation: 0, color: "transparent" },
        styleOverrides: { root: { ...BAR, color: "#ffffff", borderRadius: 0, boxShadow: "none" } },
      },
      MuiButton: {
        defaultProps: { disableElevation: true },
        styleOverrides: {
          root: { borderRadius: 10, paddingInline: 16 },
          containedPrimary: { backgroundColor: t.fill, color: t.onFill, "&:hover": { backgroundColor: t.fillHover } },
          // "Outlined" buttons are drawn as soft tonal fills: no border lines anywhere.
          outlined: { border: 0, backgroundColor: t.tint, color: t.accent, "&:hover": { border: 0, backgroundColor: alpha(t.accent, 0.2) }, "&.Mui-disabled": { border: 0 } },
          text: { color: t.accent, "&:hover": { backgroundColor: t.hover } },
        },
      },
      MuiIconButton: { styleOverrides: { root: { color: t.ink } } },
      MuiToggleButtonGroup: {
        styleOverrides: {
          root: { backgroundColor: t.track, border: 0, borderRadius: 10, padding: 3, gap: 2 },
          grouped: { border: 0, borderRadius: "7px !important", margin: 0 },
        },
      },
      MuiToggleButton: {
        styleOverrides: {
          root: {
            textTransform: "none", fontWeight: 700, fontSize: "0.82rem", color: t.muted, paddingBlock: 5, paddingInline: 14, border: 0,
            "&:hover": { backgroundColor: alpha(t.trackSelected, 0.6) },
            "&.Mui-selected, &.Mui-selected:hover": { backgroundColor: t.trackSelected, color: t.ink, boxShadow: "0 1px 2px rgba(15, 27, 51, 0.16)" },
          },
        },
      },
      MuiTabs: { styleOverrides: { root: { minHeight: 42 }, indicator: { height: 3, borderRadius: 2, backgroundColor: t.mark } } },
      MuiTab: { styleOverrides: { root: { textTransform: "none", fontWeight: 700, minHeight: 42, color: t.muted, "&.Mui-selected": { color: t.ink } } } },
      MuiChip: {
        styleOverrides: {
          root: { fontWeight: 700, borderRadius: 8 },
          sizeSmall: { height: 22, fontSize: "0.72rem", borderRadius: 6 },
          // Outlined chips become tonal so no outlines appear.
          outlined: { border: 0, backgroundColor: t.chip },
          outlinedSuccess: { backgroundColor: alpha(t.success, 0.12) },
          outlinedError: { backgroundColor: alpha(t.error, 0.12) },
          outlinedPrimary: { backgroundColor: t.tint },
        },
      },
      MuiTableCell: {
        styleOverrides: {
          root: { borderBottomColor: t.line, paddingBlock: 8 },
          head: { fontWeight: 800, color: t.muted, fontSize: "0.68rem", letterSpacing: "0.06em", textTransform: "uppercase", backgroundColor: t.subtle, borderBottom: 0 },
        },
      },
      MuiTableRow: { styleOverrides: { root: { transition: "background-color 160ms ease", "&:last-child td": { borderBottom: 0 } } } },
      MuiDialog: { styleOverrides: { paper: { borderRadius: 16, ...popped } } },
      MuiPopover: { styleOverrides: { paper: popped } },
      MuiOutlinedInput: {
        styleOverrides: {
          root: {
            backgroundColor: t.input, borderRadius: 10, "& fieldset": { borderColor: t.edge },
            "&:hover fieldset": { borderColor: alpha(t.ink, 0.24) }, "&.Mui-focused": { backgroundColor: t.inputFocus },
          },
        },
      },
      MuiNativeSelect: { styleOverrides: { select: { "& option": { backgroundColor: t.surface, color: t.ink } } } },
      MuiTooltip: { styleOverrides: { tooltip: { backgroundColor: mode === "dark" ? t.trackSelected : NAVY, fontSize: "0.75rem", borderRadius: 8 } } },
      MuiBottomNavigation: { styleOverrides: { root: { backgroundColor: t.surface, borderRadius: 0, height: 64, boxShadow: `0 -1px 0 ${t.edge}` } } },
      MuiBottomNavigationAction: {
        styleOverrides: {
          root: { color: t.muted, minWidth: 0, "&.Mui-selected": { color: t.ink, boxShadow: `inset 0 3px 0 ${t.mark}` } },
          label: { fontWeight: 700, fontSize: "0.7rem", "&.Mui-selected": { fontSize: "0.7rem" } },
        },
      },
      MuiAlert: { styleOverrides: { root: { borderRadius: 10, boxShadow: "none" } } },
      MuiDivider: { styleOverrides: { root: { borderColor: t.line } } },
      MuiLinearProgress: { styleOverrides: { root: { borderRadius: 3 }, bar: { backgroundColor: t.fill } } },
      MuiSwitch: { styleOverrides: { switchBase: { "&.Mui-checked": { color: mode === "dark" ? "#ffffff" : t.fill }, "&.Mui-checked + .MuiSwitch-track": { backgroundColor: t.success, opacity: 1 } } } },
    },
  });
}

export default makeTheme("light");
