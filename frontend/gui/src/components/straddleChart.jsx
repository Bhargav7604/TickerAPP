import React, { useEffect, useMemo, useRef, useState } from "react";
import { Box, Button, Checkbox, Collapse, FormControlLabel, IconButton, MenuItem, TextField, Tooltip, Typography } from "@mui/material";
import { alpha } from "@mui/material/styles";
import { BellRing, Download, Maximize2, Minimize2, RotateCcw, X, ZoomIn, ZoomOut } from "lucide-react";
import { CandlestickSeries, ColorType, createChart, createSeriesMarkers, createTextWatermark, LineSeries } from "lightweight-charts";
import { timeLabel } from "../oiData";
import {
  aggregate, alertHit, changeSinceOpen, compactOi, DEFAULT_SERIES, indicativeClose, INDICES, INTERVALS, LINES, runningAverage,
  SERIES, shiftPoints, STRANGLES, TABLE_ORDER,
} from "../straddleData";
import { withArrow } from "../trend";
import { useTheme } from "../theme";
import { Panel, Tag, toneColor } from "./boardUi";
import { PageShell, Segmented, StickyHead, mono } from "../ui/Glass";

const LIVE_MS = 5000;
const IDLE_MS = 60000;
const RETRY_MS = 15000;
const WATCH_LIVE_MS = 30000;
const WATCH_IDLE_MS = 300000;
const PREFS_KEY = "utraders-straddle-chart";
const DEFAULT_PANELS = ["nifty", "banknifty", "sensex", "finnifty"];
const DEFAULTS = { panels: DEFAULT_PANELS, interval: 1, chartType: "line", view: "both", charts: 1, series: DEFAULT_SERIES, strangles: [] };
const CHART_COLORS = {
  light: { background: "#ffffff", text: "#5b6579", grid: "#eef1f6", border: "#e1e7f0", alert: "#3653d4", mark: "rgba(17, 24, 39, 0.06)" },
  dark: { background: "#0e1320", text: "#95a1b7", grid: "#1a2232", border: "#212b40", alert: "#86abf4", mark: "rgba(255, 255, 255, 0.06)" },
};
const SERIES_COLOR = Object.fromEntries(SERIES.map(([key, , color]) => [key, color]));
const LINE_COLOR = Object.fromEntries(LINES.map(([key, , color]) => [key, color]));
const LINE_LABEL = Object.fromEntries(LINES.map(([key, label]) => [key, label]));
const INDEX_LABEL = Object.fromEntries(INDICES);

const money = value => Number.isFinite(value) ? value.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : "--";
const strikeText = value => Number.isFinite(value) ? value.toLocaleString("en-IN", { maximumFractionDigits: 2 }) : "--";
const signed = value => `${value > 0 ? "+" : value < 0 ? "−" : ""}${money(Math.abs(value))}`;
const pct = value => Number.isFinite(value) ? `${value > 0 ? "+" : value < 0 ? "−" : ""}${Math.abs(value).toFixed(2)}%` : "--";
const dateText = iso => iso ? new Date(`${iso}T00:00:00`).toLocaleDateString("en-GB", { weekday: "short", day: "2-digit", month: "short", year: "numeric" }) : "";
const shortDate = iso => iso ? new Date(`${iso}T00:00:00`).toLocaleDateString("en-GB", { day: "2-digit", month: "short" }) : "";
const last = values => { for (let i = (values || []).length - 1; i >= 0; i -= 1) if (Number.isFinite(values[i])) return values[i]; return null; };

function readPrefs() {
  try {
    const saved = JSON.parse(localStorage.getItem(PREFS_KEY)) || {};
    const known = key => INDICES.some(([index]) => index === key);
    const panels = Array.isArray(saved.panels) && saved.panels.length === 4 && saved.panels.every(known) ? saved.panels : DEFAULT_PANELS;
    return {
      panels,
      interval: INTERVALS.includes(saved.interval) ? saved.interval : DEFAULTS.interval,
      chartType: ["line", "candle"].includes(saved.chartType) ? saved.chartType : DEFAULTS.chartType,
      view: ["both", "chart", "table"].includes(saved.view) ? saved.view : DEFAULTS.view,
      charts: [1, 2, 4].includes(saved.charts) ? saved.charts : DEFAULTS.charts,
      series: Array.isArray(saved.series) && saved.series.every(key => SERIES_COLOR[key]) ? saved.series : DEFAULTS.series,
      strangles: Array.isArray(saved.strangles) && saved.strangles.every(key => LINE_COLOR[key] && key !== "ATM") ? saved.strangles : DEFAULTS.strangles,
    };
  } catch { return DEFAULTS; }
}

/** A short rising tone; browsers without audio stay silent. */
function beep() {
  try {
    const context = new (window.AudioContext || window.webkitAudioContext)();
    const tone = context.createOscillator(), volume = context.createGain();
    tone.frequency.value = 880; volume.gain.value = 0.15;
    tone.connect(volume); volume.connect(context.destination);
    tone.start(); tone.stop(context.currentTime + 0.6);
    tone.onended = () => context.close();
  } catch { /* no audio */ }
}

/** Calls load() now and again after the delay it returns, while the tab is visible; a tab coming back into view
 * loads at once. Stops on unmount or a deps change. */
function usePoll(load, deps) {
  useEffect(() => {
    let stopped = false, timer, busy = false, missed = false;
    const abort = new AbortController();
    const run = async () => {
      clearTimeout(timer);
      if (busy) return;
      let wait = RETRY_MS;
      missed = document.visibilityState === "hidden";
      if (!missed) {
        busy = true;
        try { wait = await load(abort.signal, () => stopped); } finally { busy = false; }
      }
      if (!stopped && wait) timer = setTimeout(run, wait);
    };
    const shown = () => { if (missed && document.visibilityState !== "hidden") run(); };
    document.addEventListener("visibilitychange", shown);
    run();
    return () => { stopped = true; abort.abort(); clearTimeout(timer); document.removeEventListener("visibilitychange", shown); };
  }, deps); // eslint-disable-line react-hooks/exhaustive-deps
}

// ---- watch strip ------------------------------------------------------------------------------------------------
function WatchStrip({ watch, active, onPick }) {
  const rows = watch?.indices || [];
  if (!rows.length) return null;
  return <Box role="group" aria-label="Straddle watch" sx={{ display: "grid", gap: 1, mb: 1.5, overflowX: "auto", pb: 0.5,
    gridAutoFlow: { xs: "column", md: "row" }, gridAutoColumns: { xs: "minmax(186px, 1fr)", md: "auto" },
    gridTemplateColumns: { md: `repeat(${Math.min(rows.length, 6)}, minmax(0, 1fr))` } }}>
    {rows.map(row => {
      const on = row.index === active;
      return <Box key={row.index} component="button" type="button" onClick={() => onPick(row.index)} aria-pressed={on}
        aria-label={`${row.label}: straddle ${money(row.straddle)}, ${pct(row.pctOfSpot).replace("+", "")} of spot`}
        sx={{ all: "unset", boxSizing: "border-box", cursor: "pointer", p: 1.25, borderRadius: 2, border: 1, minWidth: 0,
          borderColor: on ? "primary.main" : "divider", bgcolor: theme => on ? alpha(theme.palette.primary.main, 0.08) : theme.palette.background.paper,
          "&:hover, &:focus-visible": { borderColor: "primary.main" } }}>
        <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: 1 }}>
          <Typography sx={{ fontWeight: 800, fontSize: 13 }}>{row.label}</Typography>
          <Typography variant="caption" color="text.secondary" sx={{ ...mono, whiteSpace: "nowrap" }}>{row.dte}d · {shortDate(row.expiry)}</Typography>
        </Box>
        <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: 1, mt: 0.25 }}>
          <Box sx={{ ...mono, fontSize: 13 }}>{money(row.spot)}</Box>
          <Box sx={{ ...mono, fontSize: 12, color: toneColor(row.changePct) }}>{withArrow(row.changePct, pct(row.changePct))}</Box>
        </Box>
        <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: 1, mt: 0.5 }}>
          <Typography variant="caption" color="text.secondary">ATM {strikeText(row.atm)}</Typography>
          <Box sx={{ ...mono, fontWeight: 800, fontSize: 15, color: "error.main" }}>{money(row.straddle)}</Box>
        </Box>
        <Typography variant="caption" color="text.secondary" sx={{ display: "block", textAlign: "right", ...mono }}>{pct(row.pctOfSpot).replace("+", "")} of spot</Typography>
      </Box>;
    })}
  </Box>;
}

// ---- chart ------------------------------------------------------------------------------------------------------
function ChartCanvas({ data, average, shifts, prefs, alertLevel, label, fitKey, compact }) {
  const wrap = useRef(null);
  const box = useRef(null);
  const chart = useRef(null);
  const series = useRef({});
  const markers = useRef(null);
  const watermark = useRef(null);
  const alertLine = useRef(null);
  const fitted = useRef("");
  const dataRef = useRef(data); dataRef.current = data;
  const [hover, setHover] = useState(null);
  const [full, setFull] = useState(false);
  const { theme } = useTheme();
  const colors = CHART_COLORS[theme] || CHART_COLORS.light;

  useEffect(() => {
    if (!box.current) return undefined;
    const made = createChart(box.current, {
      autoSize: true,
      layout: { background: { type: ColorType.Solid, color: colors.background }, textColor: colors.text, attributionLogo: true,
        fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif' },
      grid: { vertLines: { color: colors.grid }, horzLines: { color: colors.grid } },
      rightPriceScale: { borderColor: colors.border },
      leftPriceScale: { borderColor: colors.border, visible: false },
      timeScale: { timeVisible: true, secondsVisible: false, borderColor: colors.border, tickMarkFormatter: timeLabel },
      localization: { timeFormatter: timeLabel, priceFormatter: money },
    });
    const line = (color, options = {}) => made.addSeries(LineSeries, { color, lineWidth: 2, priceLineVisible: false, lastValueVisible: false,
      crosshairMarkerRadius: 3, ...options });
    const straddle = prefs.chartType === "candle"
      ? made.addSeries(CandlestickSeries, { upColor: "#2f9e44", downColor: "#e5484d", wickUpColor: "#2f9e44", wickDownColor: "#e5484d", borderVisible: false })
      : line(SERIES_COLOR.straddle, { lineWidth: 3, lastValueVisible: true });
    series.current = {
      straddle,
      avg: line(SERIES_COLOR.avg, { lineStyle: 2 }),
      vwap: line(SERIES_COLOR.vwap, { lineStyle: 1 }),
      spot: line(SERIES_COLOR.spot, { priceScaleId: "left" }),
      synthetic: line(SERIES_COLOR.synthetic, { priceScaleId: "left", lineStyle: 2 }),
      vix: line(SERIES_COLOR.vix, { priceScaleId: "vix", lineWidth: 1 }),
      ...Object.fromEntries(STRANGLES.map(([key, , color]) => [key, line(color, { lineWidth: 1.5 })])),
    };
    made.priceScale("vix").applyOptions({ scaleMargins: { top: 0.78, bottom: 0.02 } });
    markers.current = createSeriesMarkers(straddle, []);
    watermark.current = createTextWatermark(made.panes()[0], { horzAlign: "center", vertAlign: "center",
      lines: [{ text: label, color: colors.mark, fontSize: compact ? 34 : 56, fontStyle: "bold" }] });
    made.subscribeCrosshairMove(event => {
      const index = event.time ? dataRef.current?.times.indexOf(event.time) : -1;
      setHover(index >= 0 ? index : null);
    });
    chart.current = made;
    fitted.current = "";
    alertLine.current = null;
    return () => { chart.current = null; series.current = {}; made.remove(); };
  }, [theme, prefs.chartType]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => { watermark.current?.applyOptions({ lines: [{ text: label, color: colors.mark, fontSize: compact ? 34 : 56, fontStyle: "bold" }] }); },
    [label, compact, colors.mark]);

  useEffect(() => {
    const made = chart.current;
    if (!made || !data) return;
    const points = values => data.times.map((time, i) => (Number.isFinite(values?.[i]) ? { time, value: values[i] } : { time }));
    const s = series.current;
    s.straddle.setData(prefs.chartType === "candle"
      ? data.times.map((time, i) => (data.candles[i] ? { time, ...data.candles[i] } : { time }))
      : points(data.lines.ATM));
    s.avg.setData(points(average));
    s.vwap.setData(points(data.vwap));
    s.spot.setData(points(data.spot));
    s.synthetic.setData(points(data.synthetic));
    s.vix.setData(points(data.vix));
    STRANGLES.forEach(([key]) => s[key].setData(points(data.lines[key])));
    const on = key => prefs.series.includes(key);
    s.straddle.applyOptions({ visible: on("straddle") });
    ["avg", "vwap", "spot", "synthetic", "vix"].forEach(key => s[key].applyOptions({ visible: on(key) }));
    STRANGLES.forEach(([key]) => s[key].applyOptions({ visible: prefs.strangles.includes(key) }));
    made.applyOptions({ leftPriceScale: { visible: on("spot") || on("synthetic") } });
    markers.current?.setMarkers(on("shift") && on("straddle") ? shifts.map(shift => ({ time: shift.time, position: "aboveBar", shape: "circle",
      color: SERIES_COLOR.shift, size: 0.6, text: compact || shifts.length > 8 ? "" : strikeText(shift.to) })) : []);
    if (fitted.current !== fitKey) { made.timeScale().fitContent(); fitted.current = fitKey; }
  }, [data, average, shifts, prefs.series, prefs.strangles, prefs.chartType, fitKey, compact, theme]);

  useEffect(() => {
    const straddle = series.current.straddle;
    if (!straddle) return;
    if (alertLine.current) { straddle.removePriceLine(alertLine.current); alertLine.current = null; }
    if (Number.isFinite(alertLevel)) {
      alertLine.current = straddle.createPriceLine({ price: alertLevel, color: colors.alert, lineWidth: 1, lineStyle: 2, axisLabelVisible: true, title: "Alert" });
    }
  }, [alertLevel, theme, prefs.chartType, colors.alert]);

  useEffect(() => {
    const changed = () => setFull(document.fullscreenElement === wrap.current);
    document.addEventListener("fullscreenchange", changed);
    return () => document.removeEventListener("fullscreenchange", changed);
  }, []);

  const zoom = factor => {
    const scale = chart.current?.timeScale();
    const range = scale?.getVisibleLogicalRange();
    if (!range) return;
    const middle = (range.from + range.to) / 2, half = Math.max(5, (range.to - range.from) / 2 * factor);
    scale.setVisibleLogicalRange({ from: middle - half, to: middle + half });
  };
  const download = () => {
    const canvas = chart.current?.takeScreenshot();
    if (!canvas) return;
    const link = document.createElement("a");
    link.href = canvas.toDataURL("image/png");
    link.download = `${label.replace(/\s+/g, "-").toLowerCase()}-straddle.png`;
    link.click();
  };
  const toggleFull = () => {
    if (document.fullscreenElement) document.exitFullscreen?.();
    else wrap.current?.requestFullscreen?.();
  };

  const at = hover ?? (data?.times.length ? data.times.length - 1 : null);
  const tools = [["Zoom in", ZoomIn, () => zoom(0.7)], ["Zoom out", ZoomOut, () => zoom(1.4)], ["Reset zoom", RotateCcw, () => chart.current?.timeScale().fitContent()],
    ["Download chart", Download, download], [full ? "Exit full screen" : "Full screen", full ? Minimize2 : Maximize2, toggleFull]];
  return <Box ref={wrap} sx={{ position: "relative", bgcolor: "background.paper", display: "flex", flexDirection: "column",
    "&:fullscreen": { p: 2, height: "100vh", boxSizing: "border-box" } }}>
    <Box sx={{ display: "flex", alignItems: "flex-start", gap: 1, mb: 0.75 }}>
      <Box aria-live="polite" sx={{ display: "flex", flexWrap: "wrap", gap: "2px 12px", fontSize: 12.5, minHeight: 20, flex: 1, minWidth: 0 }}>
        {at !== null && data && <>
          <Box component="span" sx={{ ...mono, color: "text.secondary" }}>{timeLabel(data.times[at])} IST</Box>
          {prefs.series.includes("straddle") && <Box component="span" sx={{ ...mono, color: SERIES_COLOR.straddle }}>Straddle <b>{money(data.lines.ATM?.[at])}</b></Box>}
          {prefs.series.includes("avg") && <Box component="span" sx={{ ...mono, color: SERIES_COLOR.avg }}>Avg <b>{money(average[at])}</b></Box>}
          {prefs.series.includes("vwap") && <Box component="span" sx={{ ...mono, color: SERIES_COLOR.vwap }}>VWAP <b>{money(data.vwap[at])}</b></Box>}
          {prefs.series.includes("spot") && <Box component="span" sx={{ ...mono, color: SERIES_COLOR.spot }}>Spot <b>{money(data.spot[at])}</b></Box>}
          {prefs.series.includes("synthetic") && <Box component="span" sx={{ ...mono, color: SERIES_COLOR.synthetic }}>Synthetic <b>{money(data.synthetic[at])}</b></Box>}
          {prefs.series.includes("vix") && <Box component="span" sx={{ ...mono, color: SERIES_COLOR.vix }}>VIX <b>{money(data.vix[at])}</b></Box>}
          {!compact && <Box component="span" sx={{ ...mono, color: "text.secondary" }}>ATM <b>{strikeText(data.atm[at])}</b></Box>}
          {STRANGLES.filter(([key]) => prefs.strangles.includes(key)).map(([key, name, color]) => <Box component="span" key={key} sx={{ ...mono, color }}>
            {name} <b>{money(data.lines[key]?.[at])}</b></Box>)}
        </>}
      </Box>
      <Box role="toolbar" aria-label="Chart tools" sx={{ display: "flex", gap: 0.25, flexShrink: 0 }}>
        {tools.map(([name, Icon, onClick]) => <Tooltip key={name} title={name}>
          <IconButton size="small" aria-label={name} onClick={onClick}><Icon size={16} /></IconButton>
        </Tooltip>)}
      </Box>
    </Box>
    <Box ref={box} role="img" aria-label={`${label} straddle chart, ${data?.times.length || 0} points`}
      sx={{ height: full ? "auto" : compact ? { xs: 280, md: 320 } : { xs: 320, md: 440 }, flex: full ? 1 : "none" }} />
  </Box>;
}

// ---- tables -----------------------------------------------------------------------------------------------------
const tableSx = {
  width: "100%", borderCollapse: "collapse", fontSize: 13,
  "& th": { textAlign: "right", fontSize: 11, fontWeight: 800, color: "text.secondary", textTransform: "uppercase", letterSpacing: 0.4, px: 0.75, py: 0.75, borderBottom: 1, borderColor: "divider", whiteSpace: "nowrap" },
  "& td": { ...mono, textAlign: "right", px: 0.75, py: 0.65, borderBottom: 1, borderColor: "divider", whiteSpace: "nowrap" },
};

function StrikeTable({ rows, label }) {
  if (!rows?.length) return <Typography variant="body2" color="text.secondary">The strike table appears once prices are recorded.</Typography>;
  return <Box sx={{ overflowX: "auto" }}>
    <Box component="table" aria-label={`${label} strikes`} sx={{ ...tableSx, "& th:nth-of-type(3), & td:nth-of-type(3)": { textAlign: "center" } }}>
      <thead><tr>{["CE OI", "CE", "Strike", "PE", "PE OI", "Straddle"].map(head => <th key={head} scope="col">{head}</th>)}</tr></thead>
      <tbody>{rows.map(row => <Box component="tr" key={row.strike} data-strike={row.strike} aria-current={row.atm ? "true" : undefined}
        sx={{ bgcolor: theme => row.atm ? alpha(theme.palette.warning.main, 0.16) : row.lowest ? alpha(theme.palette.success.main, 0.1) : "transparent",
          "& td": { fontWeight: row.atm ? 800 : 500 } }}>
        <td>{compactOi(row.ceOi)}</td>
        <Box component="td" sx={{ color: "success.main" }}>{money(row.ce)}</Box>
        <Box component="td" sx={{ fontWeight: "800 !important" }}>{strikeText(row.strike)}{row.atm && <Tag color="warning" sx={{ ml: 0.75 }}>ATM</Tag>}</Box>
        <Box component="td" sx={{ color: "error.main" }}>{money(row.pe)}</Box>
        <td>{compactOi(row.peOi)}</td>
        <Box component="td" sx={{ fontWeight: "800 !important" }}>{money(row.straddle)}{row.lowest && <Tag color="success" sx={{ ml: 0.75 }}>Lowest</Tag>}</Box>
      </Box>)}</tbody>
    </Box>
  </Box>;
}

function Ladder({ rows }) {
  const byKey = Object.fromEntries((rows || []).map(row => [row.key, row]));
  return <Box sx={{ overflowX: "auto" }}>
    <Box component="table" aria-label="Straddle and strangle prices" sx={{ ...tableSx, "& th:first-of-type, & td:first-of-type": { textAlign: "left" } }}>
      <thead><tr>{["Strikes out", "CE strike", "CE", "PE strike", "PE", "Total"].map(head => <th key={head} scope="col">{head}</th>)}</tr></thead>
      <tbody>{TABLE_ORDER.map(key => {
        const row = byKey[key] || {};
        return <Box component="tr" key={key} data-line={key} sx={{ bgcolor: theme => key === "ATM" ? alpha(theme.palette.warning.main, 0.16) : "transparent" }}>
          <Box component="td" sx={{ fontFamily: "inherit !important" }}>
            <Box component="span" sx={{ display: "inline-block", width: 8, height: 8, borderRadius: "50%", bgcolor: LINE_COLOR[key], mr: 0.75 }} />{LINE_LABEL[key]}
          </Box>
          <td>{strikeText(row.ceStrike)}</td><td>{money(row.ce)}</td><td>{strikeText(row.peStrike)}</td><td>{money(row.pe)}</td>
          <Box component="td" sx={{ fontWeight: "800 !important" }}>{money(row.total)}</Box>
        </Box>;
      })}</tbody>
    </Box>
  </Box>;
}

function Stat({ label, children, note, sx }) {
  return <Box sx={{ minWidth: 0, ...sx }}>
    <Typography variant="caption" color="text.secondary" sx={{ display: "block", fontWeight: 700, letterSpacing: 0.4, textTransform: "uppercase", fontSize: 10.5 }}>{label}</Typography>
    <Box sx={{ ...mono, fontWeight: 800, fontSize: 15, mt: 0.25, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{children}</Box>
    {note && <Typography variant="caption" color="text.secondary" sx={{ display: "block", ...mono, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{note}</Typography>}
  </Box>;
}

const CLOSE_STATUS = { waiting: "starts", forming: "forming", final: "final" };

// ---- one chart panel ------------------------------------------------------------------------------------------
function StraddlePanel({ api, index, onIndex, prefs, compact, showChart, showTable, alert, onAlert, now }) {
  const [expiries, setExpiries] = useState([]);
  const [expiry, setExpiry] = useState("");
  const [day, setDay] = useState("");
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [details, setDetails] = useState(false);
  const [fetchedAt, setFetchedAt] = useState(0);

  useEffect(() => {
    const abort = new AbortController();
    setExpiries([]); setExpiry(""); setDay(""); setData(null); setError("");
    api.expiries(index, abort.signal).then(result => {
      const listed = (result.expiries || []).slice(0, 3);
      setExpiries(listed);
      setExpiry(listed[0] || "");
      if (!listed.length) setError("No expiries are listed for this index.");
    }).catch(exc => { if (exc.name !== "AbortError") setError(exc.message); });
    return () => abort.abort();
  }, [api, index]);

  usePoll(async (signal, stopped) => {
    if (!expiry) return 0;
    try {
      const result = await api.load(index, expiry, day, signal);
      if (stopped()) return 0;
      setData(result); setError(""); setFetchedAt(Date.now());
      return result.live ? LIVE_MS : IDLE_MS;
    } catch (exc) {
      if (stopped() || exc.name === "AbortError") return 0;
      setError(exc.message);
      return RETRY_MS;
    }
  }, [api, index, expiry, day]);

  const current = data?.current;
  const atmRow = current?.rows?.find(row => row.key === "ATM");
  const straddle = atmRow?.total ?? (Number.isFinite(current?.ce) && Number.isFinite(current?.pe) ? current.ce + current.pe : null);
  const shown = useMemo(() => aggregate(data?.series, prefs.interval), [data, prefs.interval]);
  const average = useMemo(() => runningAverage(shown?.lines.ATM), [shown]);
  const shifts = useMemo(() => shiftPoints(shown?.times, shown?.atm), [shown]);
  const move = changeSinceOpen(data?.series, current);
  const close = indicativeClose(data?.series, data?.closeWindow, now / 1000);
  const label = INDEX_LABEL[index] || index.toUpperCase();

  useEffect(() => {
    if (!alert || !alertHit(alert, straddle) || !data?.live) return;
    onAlert(`${label} straddle ${money(straddle)} went ${alert.direction} ${money(alert.level)} at ${timeLabel(current.at)} IST.`);
  }, [data]); // eslint-disable-line react-hooks/exhaustive-deps

  const select = (name, value, onChange, options, minWidth) => <TextField select size="small" value={value} onChange={event => onChange(event.target.value)}
    SelectProps={{ inputProps: { "aria-label": name } }} sx={{ minWidth, "& .MuiInputBase-root": { fontSize: 13 } }}>
    {options.map(([key, text]) => <MenuItem key={key} value={key}>{text}</MenuItem>)}
  </TextField>;
  const age = data?.live ? Math.max(0, Math.round((now - fetchedAt) / 1000)) : null;
  const status = data && <Tag color={data.live ? "success" : "default"}>{data.live ? "LIVE" : "RECORDED"}</Tag>;

  return <Panel aria-label={`${label} straddle`} sx={{ p: { xs: 1.25, md: 1.5 } }}>
    <Box sx={{ display: "flex", flexWrap: "wrap", gap: 1, alignItems: "center", mb: 1.25 }}>
      {select(`Index for chart`, index, onIndex, INDICES, 130)}
      {select(`${label} expiry`, expiry, value => { setExpiry(value); setDay(""); }, expiries.map(item => [item, compact ? shortDate(item) : dateText(item)]), compact ? 100 : 160)}
      {data?.days?.length > 1 && select(`${label} day`, day || data.day, value => setDay(value === data.days[0] ? "" : value),
        data.days.map((item, i) => [item, i === 0 ? `${compact ? shortDate(item) : dateText(item)} (latest)` : compact ? shortDate(item) : dateText(item)]), compact ? 120 : 180)}
      <Box sx={{ flex: 1 }} />
      {status}
    </Box>

    {error && <Typography role="alert" variant="body2" sx={{ mb: 1.25, px: 1.5, py: 1, borderRadius: 2, bgcolor: "action.hover", color: "text.secondary" }}>{error}</Typography>}
    {!data && !error && <Typography role="status" variant="body2" color="text.secondary">Loading {label} straddle…</Typography>}
    {data?.message && <Typography role="status" variant="body2" color="text.secondary" sx={{ mb: 1.25 }}>{data.message}</Typography>}

    {current && <Box data-testid="straddle-stats" sx={{ display: "grid", gap: 1.25, mb: 1.25, alignItems: "start",
      gridTemplateColumns: compact ? "repeat(auto-fill, minmax(104px, 1fr))" : { xs: "repeat(2, minmax(0, 1fr))", sm: "repeat(4, minmax(0, 1fr))", lg: "repeat(7, minmax(0, 1fr))" } }}>
      <Box sx={{ gridColumn: compact ? "span 2" : { xs: "1 / -1", sm: "span 2" }, px: 1.25, py: 0.75, borderRadius: 2, bgcolor: theme => alpha(theme.palette.error.main, 0.07) }}>
        <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 700, letterSpacing: 0.4, textTransform: "uppercase", fontSize: 10.5 }}>Straddle · ATM {strikeText(current.atm)}</Typography>
        <Box data-testid="straddle-price" sx={{ ...mono, fontSize: compact ? 20 : 26, fontWeight: 800, lineHeight: 1.2, color: "error.main" }}>{money(straddle)}</Box>
        {move && <Box sx={{ ...mono, fontSize: 12, color: toneColor(move.change) }}>
          {withArrow(move.change, `${signed(move.change)}${Number.isFinite(move.pct) ? ` (${move.pct > 0 ? "+" : move.pct < 0 ? "−" : ""}${Math.abs(move.pct).toFixed(1)}%)` : ""}`)} since {timeLabel(move.since)}
        </Box>}
      </Box>
      <Stat label="Spot" note={Number.isFinite(straddle) && current.spot ? `${(straddle / current.spot * 100).toFixed(2)}% of spot` : null}>{money(current.spot)}</Stat>
      <Stat label="Synthetic">{money(current.synthetic)}</Stat>
      {!compact && <Stat label="CE · PE"><Box component="span" sx={{ color: "success.main" }}>{money(current.ce ?? atmRow?.ce)}</Box> · <Box component="span" sx={{ color: "error.main" }}>{money(current.pe ?? atmRow?.pe)}</Box></Stat>}
      <Stat label="Avg straddle">{money(last(average))}</Stat>
      <Stat label="VWAP">{money(last(data.series.vwap))}</Stat>
      {!compact && <Stat label="ATM OI" note="CE · PE">{compactOi(current.ceOi)} · {compactOi(current.peOi)}</Stat>}
      <Stat label="DTE">{data.dte}</Stat>
      {!compact && <Stat label="Indicative close" note={close ? `${close.status === "final" && close.value === null ? "no prices" : CLOSE_STATUS[close.status]} ${timeLabel(close.from)}–${timeLabel(close.to)}` : null}>
        {close?.value !== null && close?.value !== undefined ? money(close.value) : close?.status === "final" ? "--" : "Waiting"}
      </Stat>}
      {!compact && <Stat label={data.live ? "Last updated" : "Recorded at"}>{data.live ? `${age}s ago` : timeLabel(current.at)}</Stat>}
      {!compact && <Box sx={{ alignSelf: "center" }}>
        <Button size="small" variant={details ? "contained" : "outlined"} onClick={() => setDetails(open => !open)} aria-expanded={details}>Details</Button>
      </Box>}
    </Box>}
    {!compact && current && <Collapse in={details} unmountOnExit>
      <Box sx={{ mb: 1.25 }}><Typography variant="overline" color="text.secondary">Straddle and strangles</Typography><Ladder rows={current.rows} /></Box>
    </Collapse>}

    {current && <Box sx={{ display: "grid", gap: 1.5, alignItems: "start",
      gridTemplateColumns: { xs: "minmax(0, 1fr)", lg: showChart && showTable ? "minmax(0, 1.7fr) minmax(480px, 1fr)" : "minmax(0, 1fr)" } }}>
      {showChart && <ChartCanvas data={shown} average={average} shifts={shifts} prefs={prefs} compact={compact} label={label}
        alertLevel={alert?.armed ? alert.level : NaN} fitKey={`${index}|${data.expiry}|${data.day}|${prefs.interval}|${prefs.chartType}`} />}
      {showTable && <Box><Typography variant="overline" color="text.secondary">Strikes around ATM</Typography><StrikeTable rows={data.table} label={label} /></Box>}
    </Box>}
    {data?.source === "3min" && <Typography variant="caption" color="text.secondary" sx={{ display: "block", mt: 1 }}>
      This day was recorded every 3 minutes; minute-by-minute recording covers later sessions.
    </Typography>}
  </Panel>;
}

// ---- the page ---------------------------------------------------------------------------------------------------
export default function StraddleChart({ api }) {
  const [prefs, setPrefs] = useState(readPrefs);
  const [watch, setWatch] = useState(null);
  const [now, setNow] = useState(() => Date.now());
  const [alert, setAlert] = useState({ direction: "above", level: "", sound: true, armed: false });
  const [fired, setFired] = useState("");
  const update = change => setPrefs(previous => {
    const next = { ...previous, ...change };
    try { localStorage.setItem(PREFS_KEY, JSON.stringify(next)); } catch { /* storage unavailable */ }
    return next;
  });
  const setPanel = (position, index) => update({ panels: prefs.panels.map((value, i) => (i === position ? index : value)) });

  usePoll(async (signal, stopped) => {
    if (!api.watch) return 0;
    try {
      const result = await api.watch(signal);
      if (!stopped()) setWatch(result);
      return result.marketOpen ? WATCH_LIVE_MS : WATCH_IDLE_MS;
    } catch (exc) {
      return exc.name === "AbortError" ? 0 : WATCH_IDLE_MS;
    }
  }, [api]);

  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, []);

  const level = alert.level === "" ? NaN : Number(alert.level);
  const fire = message => {
    setFired(message);
    setAlert(previous => ({ ...previous, armed: false }));
    if (alert.sound) beep();
  };
  const toggle = (list, key) => (list.includes(key) ? list.filter(item => item !== key) : [...list, key]);
  const panels = prefs.panels.slice(0, prefs.charts);
  const showChart = prefs.view !== "table";
  const showTable = prefs.view === "table" || (prefs.view === "both" && prefs.charts === 1);
  const allStrangles = prefs.strangles.length === STRANGLES.length;

  return <PageShell className="straddle-page" maxWidth={1760}>
    <StickyHead sx={{ mb: 1 }}>
      <Box sx={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 1, justifyContent: "space-between" }}>
        <Box sx={{ display: "flex", alignItems: "baseline", gap: 1, flexWrap: "wrap" }}>
          <Typography variant="h1" component="h1" sx={{ fontSize: { xs: "1.4rem", md: "1.55rem" } }}>Straddle Chart</Typography>
          {watch && <Tag color={watch.marketOpen ? "success" : "default"}>{watch.marketOpen ? "MARKET OPEN" : "MARKET CLOSED"}</Tag>}
          {Number.isFinite(watch?.vix) && <Typography variant="caption" color="text.secondary" sx={mono}>India VIX {money(watch.vix)}</Typography>}
        </Box>
        {/* On phones the settings stay one row that scrolls sideways, so the frozen header stays short. */}
        <Box role="group" aria-label="Chart settings" sx={{ display: "flex", flexWrap: { xs: "nowrap", md: "wrap" }, gap: 1, alignItems: "center",
          overflowX: { xs: "auto", md: "visible" }, width: { xs: "100%", md: "auto" }, pb: { xs: 0.5, md: 0 }, "& > *": { flexShrink: 0 },
          scrollbarWidth: "none", "&::-webkit-scrollbar": { display: "none" } }}>
          <Segmented label="Interval" value={prefs.interval} onChange={value => update({ interval: value })} options={INTERVALS.map(minutes => [minutes, `${minutes}m`])} />
          <Segmented label="Chart type" value={prefs.chartType} onChange={value => update({ chartType: value })} options={[["line", "Line"], ["candle", "Candle"]]} />
          <Segmented label="View" value={prefs.view} onChange={value => update({ view: value })} options={[["both", "Chart + Table"], ["chart", "Chart"], ["table", "Table"]]} />
          <Segmented label="Charts" value={prefs.charts} onChange={value => update({ charts: value })} options={[[1, "1"], [2, "2"], [4, "4"]]}
            titles={{ 1: "One chart", 2: "Two charts", 4: "Four charts" }} />
        </Box>
      </Box>
    </StickyHead>

    <WatchStrip watch={watch} active={prefs.panels[0]} onPick={index => setPanel(0, index)} />

    <Box sx={{ display: "flex", flexWrap: "wrap", gap: { xs: 1, md: 2 }, alignItems: "center", mb: 1.25 }}>
      <Box role="group" aria-label="Series shown" sx={{ display: "flex", flexWrap: "wrap", gap: "0 2px", alignItems: "center" }}>
        <FormControlLabel label="All" sx={{ mr: 0.5, "& .MuiFormControlLabel-label": { fontSize: 13, fontWeight: 700 } }}
          control={<Checkbox size="small" checked={prefs.series.length === SERIES.length} indeterminate={prefs.series.length > 0 && prefs.series.length < SERIES.length}
            onChange={() => update({ series: prefs.series.length === SERIES.length ? ["straddle"] : SERIES.map(([key]) => key) })} />} />
        {SERIES.map(([key, name, color]) => <FormControlLabel key={key} label={name} sx={{ mr: 0.5, "& .MuiFormControlLabel-label": { fontSize: 13, fontWeight: 700, color } }}
          control={<Checkbox size="small" checked={prefs.series.includes(key)} onChange={() => update({ series: toggle(prefs.series, key) })} sx={{ color, "&.Mui-checked": { color } }} />} />)}
      </Box>
      <Box role="group" aria-label="Strangles shown" sx={{ display: "flex", flexWrap: "wrap", gap: "0 2px", alignItems: "center" }}>
        <FormControlLabel label="Strangles" sx={{ mr: 0.5, "& .MuiFormControlLabel-label": { fontSize: 13, fontWeight: 700 } }}
          control={<Checkbox size="small" checked={allStrangles} indeterminate={prefs.strangles.length > 0 && !allStrangles}
            onChange={() => update({ strangles: allStrangles ? [] : STRANGLES.map(([key]) => key) })} />} />
        {STRANGLES.map(([key, name, color]) => <FormControlLabel key={key} label={name} sx={{ mr: 0.25, "& .MuiFormControlLabel-label": { fontSize: 12.5, fontWeight: 700, color } }}
          control={<Checkbox size="small" checked={prefs.strangles.includes(key)} onChange={() => update({ strangles: toggle(prefs.strangles, key) })} sx={{ p: 0.5, color, "&.Mui-checked": { color } }} />} />)}
      </Box>
    </Box>

    <Box component="form" aria-label="Straddle alert" onSubmit={event => { event.preventDefault(); if (Number.isFinite(level)) { setAlert(previous => ({ ...previous, armed: true })); setFired(""); } }}
      sx={{ display: "flex", flexWrap: "wrap", gap: 1, alignItems: "center", mb: 1.5 }}>
      <BellRing size={16} aria-hidden="true" />
      <Typography variant="body2" sx={{ fontWeight: 700 }}>Alert when the {INDEX_LABEL[prefs.panels[0]]} straddle goes</Typography>
      <TextField select size="small" value={alert.direction} onChange={event => setAlert(previous => ({ ...previous, direction: event.target.value, armed: false }))}
        SelectProps={{ inputProps: { "aria-label": "Alert direction" } }} sx={{ minWidth: 100, "& .MuiInputBase-root": { fontSize: 13 } }}>
        <MenuItem value="above">above</MenuItem><MenuItem value="below">below</MenuItem>
      </TextField>
      <TextField size="small" value={alert.level} onChange={event => setAlert(previous => ({ ...previous, level: event.target.value.replace(/[^0-9.]/g, ""), armed: false }))}
        placeholder="Level" inputProps={{ "aria-label": "Alert level", inputMode: "decimal" }} sx={{ width: 110, "& input": { ...mono } }} />
      <FormControlLabel control={<Checkbox size="small" checked={alert.sound} onChange={event => setAlert(previous => ({ ...previous, sound: event.target.checked }))} />}
        label="Sound" sx={{ mr: 0, "& .MuiFormControlLabel-label": { fontSize: 13 } }} />
      {alert.armed
        ? <Button size="small" variant="outlined" onClick={() => setAlert(previous => ({ ...previous, armed: false }))}>Cancel alert</Button>
        : <Button size="small" variant="contained" type="submit" disabled={!Number.isFinite(level)}>Set alert</Button>}
      {alert.armed && <Tag color="primary">Watching for {alert.direction} {money(level)}</Tag>}
    </Box>
    {fired && <Box role="alert" sx={{ display: "flex", alignItems: "center", gap: 1, mb: 1.5, px: 1.5, py: 1, borderRadius: 2, bgcolor: theme => alpha(theme.palette.warning.main, 0.16) }}>
      <BellRing size={16} aria-hidden="true" /><Typography variant="body2" sx={{ fontWeight: 700, flex: 1 }}>{fired}</Typography>
      <Button size="small" onClick={() => setFired("")} startIcon={<X size={14} />}>Dismiss</Button>
    </Box>}

    <Box sx={{ display: "grid", gap: 1.5, gridTemplateColumns: { xs: "minmax(0, 1fr)", lg: prefs.charts > 1 ? "repeat(2, minmax(0, 1fr))" : "minmax(0, 1fr)" } }}>
      {panels.map((index, position) => <StraddlePanel key={position} api={api} index={index} onIndex={value => setPanel(position, value)}
        prefs={prefs} compact={prefs.charts > 1} showChart={showChart} showTable={showTable} now={now}
        alert={position === 0 ? { ...alert, level } : null} onAlert={fire} />)}
    </Box>

    <Typography variant="caption" color="text.secondary" component="p" sx={{ mt: 1.5, lineHeight: 1.6 }}>
      ATM is the strike nearest the synthetic future (strike + call − put); circles on the line mark where ATM shifted. Avg straddle is the
      day's running average; VWAP adds the ATM call's and put's average traded prices. The indicative close averages the straddle over the last
      half hour (15:15–15:45, or 15:00–15:30 for expiring contracts). Straddles are recorded every minute for NIFTY, BANKNIFTY, FINNIFTY,
      MIDCPNIFTY, SENSEX and BANKEX, three expiries each, with live quotes added while the market is open and Zerodha is connected.
    </Typography>
  </PageShell>;
}
