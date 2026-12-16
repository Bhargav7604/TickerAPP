// Samatryx Terminal brand values, the one place colours and fonts are defined for JavaScript.
// theme.css holds the same values as CSS variables; keep the two in step (brand.test.js checks them).
// Source: Samatryx logo kit v1.0. Navy carries the interface, green marks a rise, orange marks "wait" and the current
// place. Crimson is for falling prices only: the kit has no colour for a fall.
export const NAVY = "#0F1B33";
export const SANS = '"Plus Jakarta Sans Variable", "Segoe UI", system-ui, -apple-system, sans-serif';
export const MONO = '"JetBrains Mono Variable", "SF Mono", Menlo, Consolas, monospace';

export const TOKENS = {
  light: {
    page: "#F4F6FA", surface: "#FFFFFF", subtle: "#F4F6FA", tint: "#E9EDF5",
    track: "#E6EBF3", trackSelected: "#FFFFFF", chip: "#E9EDF5", input: "#F4F6FA", inputFocus: "#FFFFFF",
    ink: NAVY, muted: "#4B5773", line: "rgba(15, 27, 51, 0.08)", edge: "rgba(15, 27, 51, 0.10)", hover: "rgba(15, 27, 51, 0.05)",
    // fill: buttons and selected switches. accent: links and selected text. mark: the small "you are here" line.
    fill: NAVY, onFill: "#FFFFFF", fillHover: "#22345A", accent: "#2B4878", mark: "#F26B0F",
    success: "#097A57", error: "#C4284B", warning: "#C2410C",
    pop: "0 12px 32px rgba(15, 27, 51, 0.18)",
  },
  dark: {
    page: "#0A1222", surface: NAVY, subtle: "#16243F", tint: "#1B2C4D",
    track: "#1A2946", trackSelected: "#31476F", chip: "#1E2F50", input: "#16243F", inputFocus: "#1B2C4D",
    ink: "#F2F5FA", muted: "#A3B0C9", line: "rgba(242, 245, 250, 0.09)", edge: "rgba(242, 245, 250, 0.10)", hover: "rgba(242, 245, 250, 0.06)",
    fill: "#FFFFFF", onFill: NAVY, fillHover: "#DCE4F2", accent: "#B9C8E6", mark: "#E8590C",
    success: "#2BD99B", error: "#FF8092", warning: "#FF9656",
    pop: "0 14px 40px rgba(0, 0, 0, 0.55)",
  },
};

// Canvas and SVG charts cannot read CSS variables, so they take their colours from here.
export const CHART = {
  light: {
    background: "#FFFFFF", text: "#4B5773", grid: "#EDF0F6", border: "#DDE3EE", price: "#2B4878", area: "43, 72, 120",
    volume: "#CBD5E6", up: "#0B8A62", down: "#D93A5B", upSoft: "rgba(11, 138, 98, 0.35)", downSoft: "rgba(217, 58, 91, 0.35)",
    alert: "#C2410C", mark: "rgba(15, 27, 51, 0.06)",
  },
  dark: {
    background: NAVY, text: "#A3B0C9", grid: "#182644", border: "#26375B", price: "#B9C8E6", area: "185, 200, 230",
    volume: "#2C4167", up: "#2BD99B", down: "#E5526B", upSoft: "rgba(43, 217, 155, 0.35)", downSoft: "rgba(229, 82, 107, 0.35)",
    alert: "#FF9656", mark: "rgba(255, 255, 255, 0.06)",
  },
};

// Line colours for charts with several series. Each reads on white and on navy, and neighbours in this order stay
// apart for colour-blind readers (checked with the dataviz palette validator).
export const LINE_COLORS = {
  orange: "#E8590C", violet: "#8B62DB", magenta: "#D0559B", blue: "#3B7FE0", green: "#0F8F66", teal: "#1593B4",
  olive: "#A38200", leaf: "#5E8F1F", slate: "#7A88A3",
};
