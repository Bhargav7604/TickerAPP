import React, { useEffect, useMemo, useRef, useState } from "react";
import { Box, Button, Checkbox, Dialog, IconButton, ListItemText, Menu, MenuItem, Stack, Tooltip, Typography } from "@mui/material";
import { Camera, ChevronDown, Maximize, Minus, Trash2, X } from "lucide-react";
import { AreaSeries, BarSeries, CandlestickSeries, ColorType, HistogramSeries, LineSeries, createChart } from "lightweight-charts";
import { useTheme } from "../theme";
import { CHART, LINE_COLORS, MONO } from "../ui/brand";
import { mono, Segmented } from "../ui/Glass";
import { applyTick, tickText, timeText, useCandles } from "./liveChart";
import { bollinger, ema, hasVolume, rsi, sma, vwap } from "../chartIndicators";
import { CHART_TYPES, DETAIL_SIZES, INDICATORS, dowSrc, readDetail, readLines, saveDetail, saveLines } from "../dashboardData";

// Every chart on the Live Charts page opens here, full screen, with the tools traders expect: more candle sizes,
// chart types, indicators, horizontal lines, the candle under the cursor, zoom with the mouse wheel and a screenshot.
// The Dow chart is TradingView's own and opens with TradingView's tools.

const VISIBLE_BARS = 160;
const DASHED = 2;   // lightweight-charts LineStyle.Dashed
const DOTTED = 1;   // LineStyle.Dotted
const SERIES = { candles: CandlestickSeries, bars: BarSeries, line: LineSeries, area: AreaSeries };
const QUIET = { priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false };
const LINE_OF = { sma20: LINE_COLORS.orange, ema50: LINE_COLORS.violet, vwap: LINE_COLORS.blue, bb: LINE_COLORS.teal, rsi: LINE_COLORS.magenta };
const SHORT_NAME = { sma20: "SMA 20", ema50: "EMA 50", vwap: "VWAP", bb: "BB 20, 2", rsi: "RSI 14" };

const fixed = (value, places) => Number.isFinite(value) ? value.toLocaleString("en-IN", { minimumFractionDigits: places, maximumFractionDigits: places }) : "--";
const asType = (bar, type) => (type === "line" || type === "area" ? { time: bar.time, value: bar.close }
  : { time: bar.time, open: bar.open, high: bar.high, low: bar.low, close: bar.close });

/** Candles with every price present, one per time, oldest first. */
export const cleanBars = candles => [...new Map((candles || []).filter(bar => [bar.open, bar.high, bar.low, bar.close].every(Number.isFinite))
  .map(bar => [bar.time, { time: bar.time, open: bar.open, high: bar.high, low: bar.low, close: bar.close, volume: bar.volume }])).values()]
  .sort((a, b) => a.time - b.time);

/** Why an indicator cannot be shown on these candles, or "" when it can. */
export function indicatorBlocked(id, bars, interval) {
  const item = INDICATORS.find(entry => entry.id === id);
  if (!item) return "Unknown";
  if (item.needsVolume && !hasVolume(bars)) return "no traded volume for an index";
  if (item.intraday && interval === "day") return "intraday candles only";
  return "";
}

function mainStyle(type, colors, precision) {
  const priceFormat = { type: "price", precision, minMove: 1 / 10 ** precision };
  if (type === "line") return { color: colors.price, lineWidth: 2, priceFormat };
  if (type === "area") return { lineColor: colors.price, topColor: `rgba(${colors.area}, 0.28)`, bottomColor: `rgba(${colors.area}, 0.02)`, lineWidth: 2, priceFormat };
  if (type === "bars") return { upColor: colors.up, downColor: colors.down, thinBars: false, priceFormat };
  return { upColor: colors.up, downColor: colors.down, wickUpColor: colors.up, wickDownColor: colors.down, borderVisible: false, priceFormat };
}

function addIndicator(chart, id, colors) {
  if (id === "volume") {
    const series = chart.addSeries(HistogramSeries, { ...QUIET, priceScaleId: "volume", priceFormat: { type: "volume" } }, 0);
    chart.priceScale("volume", 0)?.applyOptions({ scaleMargins: { top: 0.82, bottom: 0 } });
    return [series];
  }
  if (id === "bb") {
    return [chart.addSeries(LineSeries, { ...QUIET, color: LINE_OF.bb, lineWidth: 1 }, 0),
      chart.addSeries(LineSeries, { ...QUIET, color: LINE_OF.bb, lineWidth: 1, lineStyle: DOTTED }, 0),
      chart.addSeries(LineSeries, { ...QUIET, color: LINE_OF.bb, lineWidth: 1 }, 0)];
  }
  if (id === "rsi") {
    const series = chart.addSeries(LineSeries, { ...QUIET, lastValueVisible: true, color: LINE_OF.rsi, lineWidth: 2, priceFormat: { type: "price", precision: 1, minMove: 0.1 } }, 1);
    [70, 30].forEach(price => series.createPriceLine({ price, color: colors.text, lineWidth: 1, lineStyle: DASHED, axisLabelVisible: true, title: "" }));
    chart.panes?.()[1]?.setHeight?.(130);
    return [series];
  }
  return [chart.addSeries(LineSeries, { ...QUIET, color: LINE_OF[id], lineWidth: 2 }, 0)];
}

/** Draws one indicator and returns its values by candle time, for the readout (volume is read from the candle). */
function fillIndicator(series, id, bars, colors) {
  if (id === "volume") {
    series[0].setData(bars.map(bar => ({ time: bar.time, value: Number.isFinite(bar.volume) ? bar.volume : 0, color: bar.close >= bar.open ? colors.upSoft : colors.downSoft })));
    return null;
  }
  if (id === "bb") {
    const bands = bollinger(bars, 20, 2);
    ["upper", "middle", "lower"].forEach((key, i) => series[i].setData(bands.map(point => ({ time: point.time, value: point[key] }))));
    return new Map(bands.map(point => [point.time, [point.upper, point.middle, point.lower]]));
  }
  const points = { sma20: () => sma(bars, 20), ema50: () => ema(bars, 50), vwap: () => vwap(bars), rsi: () => rsi(bars, 14) }[id]();
  series[0].setData(points);
  return new Map(points.map(point => [point.time, [point.value]]));
}

export function DetailChart({ bars, live, interval, precision, label, type, indicators, lines, drawing, onAddLine, onLegend, apiRef }) {
  const box = useRef(null);
  const chart = useRef(null);
  const main = useRef(null);         // { type, series }
  const extra = useRef({});          // indicator id -> its series
  const values = useRef({});         // indicator id -> Map(time -> values), for the readout
  const drawn = useRef({ series: null, lines: [] });
  const data = useRef([]);
  const index = useRef(new Map());
  const framed = useRef(null);
  const latest = useRef({ drawing, onAddLine, onLegend, precision });
  latest.current = { drawing, onAddLine, onLegend, precision };
  const { theme } = useTheme();
  const colors = CHART[theme] || CHART.light;
  const wanted = indicators.join();

  const legendAt = time => {
    const i = time === undefined || time === null ? data.current.length - 1 : index.current.get(time);
    if (i === undefined || i < 0) { latest.current.onLegend?.(null); return; }
    const bar = data.current[i];
    const lines = Object.entries(values.current).filter(([, byTime]) => byTime).map(([id, byTime]) => ({ id, values: byTime.get(bar.time) || null }));
    latest.current.onLegend?.({ bar, prev: data.current[i - 1] || null, lines });
  };

  useEffect(() => {
    const c = createChart(box.current, {
      autoSize: true,
      layout: { fontFamily: MONO, attributionLogo: true },
      timeScale: { timeVisible: true, secondsVisible: false, rightOffset: 5 },
      rightPriceScale: { scaleMargins: { top: 0.08, bottom: 0.08 } },
      crosshair: { mode: 0 },
      // Full screen: the mouse wheel zooms and drag moves, as in TradingView.
      handleScroll: { mouseWheel: true, pressedMouseMove: true, horzTouchDrag: true, vertTouchDrag: false },
      handleScale: { mouseWheel: true, pinch: true, axisPressedMouseMove: true },
    });
    chart.current = c;
    if (apiRef) apiRef.current = c;
    const click = param => {
      const { drawing: on, onAddLine: add, precision: places } = latest.current;
      if (!on || !param?.point || !main.current) return;
      const price = main.current.series.coordinateToPrice(param.point.y);
      if (Number.isFinite(price)) add(Number(price.toFixed(places)));
    };
    const move = param => legendAt(param?.time);
    c.subscribeClick(click);
    c.subscribeCrosshairMove(move);
    return () => {
      c.unsubscribeClick(click);
      c.unsubscribeCrosshairMove(move);
      c.remove();
      chart.current = null; main.current = null; extra.current = {}; values.current = {}; drawn.current = { series: null, lines: [] };
      if (apiRef) apiRef.current = null;
    };
  }, []);   // eslint-disable-line react-hooks/exhaustive-deps

  // Series: the price in the chosen type, then each indicator that is switched on.
  useEffect(() => {
    const c = chart.current;
    if (!c) return;
    c.applyOptions({
      layout: { background: { type: ColorType.Solid, color: colors.background }, textColor: colors.text, panes: { separatorColor: colors.border } },
      grid: { vertLines: { color: colors.grid }, horzLines: { color: colors.grid } },
      // Room under the price for the volume bars when they are on.
      rightPriceScale: { borderColor: colors.border, scaleMargins: { top: 0.08, bottom: indicators.includes("volume") ? 0.24 : 0.08 } },
      timeScale: { borderColor: colors.border, tickMarkFormatter: (time, mark) => tickText(time, mark, interval) },
      localization: { timeFormatter: time => timeText(time, interval) },
    });
    if (main.current?.type !== type) {
      if (main.current) c.removeSeries(main.current.series);
      main.current = { type, series: c.addSeries(SERIES[type], {}, 0) };
    }
    main.current.series.applyOptions(mainStyle(type, colors, precision));
    main.current.series.setData(bars.map(bar => asType(bar, type)));
    data.current = bars;
    index.current = new Map(bars.map((bar, i) => [bar.time, i]));
    const on = new Set(indicators);
    Object.keys(extra.current).forEach(id => {
      if (on.has(id)) return;
      extra.current[id].forEach(series => c.removeSeries(series));
      delete extra.current[id];
      delete values.current[id];
      if (id === "rsi") { try { if (c.panes?.().length > 1) c.removePane?.(1); } catch { /* already gone */ } }
    });
    on.forEach(id => {
      if (!extra.current[id]) extra.current[id] = addIndicator(c, id, colors);
      values.current[id] = fillIndicator(extra.current[id], id, bars, colors);
    });
    if (!bars.length) framed.current = null;   // the next candles shown start at the latest ones again
    else if (framed.current !== interval) {
      c.timeScale().setVisibleLogicalRange({ from: Math.max(0, bars.length - VISIBLE_BARS), to: bars.length + 5 });
      framed.current = interval;
    }
    legendAt(null);
  }, [bars, type, wanted, theme, precision, interval]);   // eslint-disable-line react-hooks/exhaustive-deps

  // The trader's horizontal lines.
  useEffect(() => {
    const series = main.current?.series;
    if (!series) return;
    if (drawn.current.series === series) drawn.current.lines.forEach(line => series.removePriceLine(line));
    drawn.current = { series, lines: lines.map(price => series.createPriceLine({ price, color: colors.alert, lineWidth: 1, lineStyle: DASHED, axisLabelVisible: true, title: "" })) };
  }, [lines, type, theme]);   // eslint-disable-line react-hooks/exhaustive-deps

  // A live price grows the last candle, or starts the next one.
  useEffect(() => {
    const bar = applyTick(data.current, live?.ltp, live?.tradedAt, interval);
    if (!bar || !main.current) return;
    main.current.series.update(asType({ ...data.current[data.current.length - 1], ...bar }, type));
    const last = data.current[data.current.length - 1];
    data.current = bar.time === last.time ? [...data.current.slice(0, -1), { ...last, ...bar }] : [...data.current, bar];
    index.current.set(bar.time, data.current.length - 1);
  }, [live?.ltp, live?.tradedAt, interval, type]);

  return <Box ref={box} role="img" aria-label={`${label} chart`} sx={{ position: "absolute", inset: 0, cursor: drawing ? "crosshair" : "default" }} />;
}

function Legend({ legend, interval, precision }) {
  if (!legend?.bar) return null;
  const { bar, prev } = legend;
  const change = prev ? (bar.close - prev.close) / prev.close * 100 : NaN;
  const tone = bar.close >= bar.open ? "success.main" : "error.main";
  const item = (name, value) => <span key={name}><Box component="span" sx={{ color: "text.secondary" }}>{name}</Box> <Box component="span" sx={{ color: tone }}>{value}</Box></span>;
  const parts = [
    <Box component="span" key="time" sx={{ color: "text.secondary" }}>{timeText(bar.time, interval)}</Box>,
    item("O", fixed(bar.open, precision)), item("H", fixed(bar.high, precision)), item("L", fixed(bar.low, precision)), item("C", fixed(bar.close, precision)),
    Number.isFinite(change) && item("Chg", `${change >= 0 ? "+" : ""}${change.toFixed(2)}%`),
    Number.isFinite(bar.volume) && bar.volume > 0 && item("Vol", bar.volume.toLocaleString("en-IN")),
    // Each indicator: its colour (which line it is), its name and its value at this candle.
    ...(legend.lines || []).map(line => <span key={line.id}>
      <Box component="span" aria-hidden sx={{ display: "inline-block", width: 12, height: 3, borderRadius: 2, bgcolor: LINE_OF[line.id], verticalAlign: "middle", mr: 0.75 }} />
      <Box component="span" sx={{ color: "text.secondary" }}>{SHORT_NAME[line.id]}</Box>{" "}
      <Box component="span" sx={{ color: "text.primary" }}>{line.values ? line.values.map(v => fixed(v, line.id === "rsi" ? 1 : precision)).join(" / ") : "--"}</Box>
    </span>),
  ].filter(Boolean);
  // The spaces between parts are for screen readers and copying; the flex gap does the spacing on screen.
  return <Stack direction="row" spacing={1.5} useFlexGap flexWrap="wrap" data-testid="chart-legend" sx={{ ...mono, fontSize: 12.5, px: 2, py: 0.5 }}>
    {parts.flatMap((part, i) => (i ? [" ", part] : [part]))}
  </Stack>;
}

export default function ChartDetail({ chart, quote, api, interval: startInterval, onClose }) {
  const { theme } = useTheme();
  const tradingView = chart.source === "tradingview";
  const places = chart.precision || 2;
  const [interval, setInterval] = useState(DETAIL_SIZES.some(([value]) => value === startInterval) ? startInterval : "5minute");
  const [detail, setDetail] = useState(readDetail);
  const [lines, setLines] = useState(() => readLines(chart.id));
  const [drawing, setDrawing] = useState(false);
  const [legend, setLegend] = useState(null);
  const [menu, setMenu] = useState(null);
  const chartApi = useRef(null);
  const loaded = useCandles(api, chart.id, interval, !tradingView);
  const { message, loading } = loaded;
  const bars = useMemo(() => (loaded.interval === interval ? cleanBars(loaded.candles) : []), [loaded.candles, loaded.interval, interval]);
  const shown = detail.indicators.filter(id => !indicatorBlocked(id, bars, interval));

  const changeDetail = next => { setDetail(next); saveDetail(next); };
  const toggle = id => changeDetail({ ...detail, indicators: detail.indicators.includes(id) ? detail.indicators.filter(x => x !== id) : [...detail.indicators, id] });
  const changeLines = next => { setLines(next); saveLines(chart.id, next); };
  const addLine = price => { changeLines([...lines, price]); setDrawing(false); };
  const screenshot = () => {
    const canvas = chartApi.current?.takeScreenshot?.();
    if (!canvas) return;
    const link = document.createElement("a");
    link.href = canvas.toDataURL("image/png");
    link.download = `${chart.label.replace(/[^A-Za-z0-9]+/g, "-")}-${interval}.png`;
    link.click();
  };

  return <Dialog open fullScreen onClose={onClose} PaperProps={{ "aria-label": `${chart.label} chart`, sx: { display: "flex", flexDirection: "column", bgcolor: "background.default" } }}>
    <Stack direction="row" alignItems="center" spacing={1.5} sx={{ px: 2, pt: 1.5, pb: 1, flex: "none" }}>
      <Box sx={{ minWidth: 0, flex: 1 }}>
        <Typography component="h2" sx={{ fontSize: 18, fontWeight: 800, lineHeight: 1.2 }}>{chart.label}</Typography>
        <Typography variant="caption" color="text.secondary">
          {tradingView ? "US30 · live from TradingView, with TradingView's tools" : quote?.symbol ? `${quote.exchange}:${quote.symbol} · Zerodha prices` : "Loading…"}
        </Typography>
      </Box>
      {!tradingView && <Box sx={{ textAlign: "right" }}>
        <Typography sx={{ ...mono, fontSize: 20, fontWeight: 800, lineHeight: 1.2 }}>{fixed(quote?.ltp, places)}</Typography>
        <Typography sx={{ ...mono, fontSize: 13, fontWeight: 700, color: quote?.change > 0 ? "success.main" : quote?.change < 0 ? "error.main" : "text.secondary" }}>
          {Number.isFinite(quote?.change) ? `${quote.change > 0 ? "+" : ""}${fixed(quote.change, places)} (${quote.changePct > 0 ? "+" : ""}${fixed(quote.changePct, 2)}%)` : "--"}
        </Typography>
      </Box>}
      <Tooltip title="Close (Esc)"><IconButton aria-label="Close chart" onClick={onClose}><X size={20} /></IconButton></Tooltip>
    </Stack>

    {!tradingView && <Stack direction="row" alignItems="center" spacing={1} useFlexGap flexWrap="wrap" sx={{ px: 2, pb: 0.5, flex: "none" }}>
      <Segmented label="Candle size" value={interval} options={DETAIL_SIZES} onChange={setInterval} />
      <Segmented label="Chart type" value={detail.type} options={CHART_TYPES} onChange={type => changeDetail({ ...detail, type })} />
      <Button size="small" variant="outlined" endIcon={<ChevronDown size={15} />} onClick={event => setMenu(event.currentTarget)} aria-haspopup="menu"
        aria-expanded={Boolean(menu)}>Indicators{shown.length ? ` (${shown.length})` : ""}</Button>
      <Menu anchorEl={menu} open={Boolean(menu)} onClose={() => setMenu(null)}>
        {INDICATORS.map(item => {
          const blocked = indicatorBlocked(item.id, bars, interval);
          return <MenuItem key={item.id} dense disabled={Boolean(blocked)} onClick={() => toggle(item.id)}>
            <Checkbox size="small" edge="start" checked={detail.indicators.includes(item.id) && !blocked} tabIndex={-1} inputProps={{ "aria-label": item.label }} />
            <ListItemText primary={item.label} secondary={blocked ? `Not available: ${blocked}` : null} />
          </MenuItem>;
        })}
      </Menu>
      <Tooltip describeChild title="Click this, then click the chart to place a horizontal line at that price">
        <Button size="small" variant={drawing ? "contained" : "outlined"} startIcon={<Minus size={15} />} onClick={() => setDrawing(on => !on)} aria-pressed={drawing}>
          Horizontal line
        </Button>
      </Tooltip>
      {lines.length > 0 && <Button size="small" startIcon={<Trash2 size={15} />} onClick={() => changeLines([])}>Clear lines ({lines.length})</Button>}
      <Box sx={{ flex: 1 }} />
      <Tooltip title="Fit all candles"><IconButton aria-label="Fit all candles" onClick={() => chartApi.current?.timeScale().fitContent()}><Maximize size={18} /></IconButton></Tooltip>
      <Tooltip title="Save a picture of the chart"><IconButton aria-label="Save a picture of the chart" onClick={screenshot}><Camera size={18} /></IconButton></Tooltip>
    </Stack>}
    {!tradingView && (drawing
      ? <Typography role="status" variant="body2" sx={{ px: 2, py: 0.5, color: "warning.main", fontWeight: 700 }}>Click on the chart to place a horizontal line.</Typography>
      : <Legend legend={legend} interval={interval} precision={places} />)}

    <Box sx={{ position: "relative", flex: 1, minHeight: 0, mx: 1, mb: 1, borderRadius: 2, overflow: "hidden", border: 1, borderColor: "divider" }}>
      {tradingView
        ? <Box component="iframe" key={theme} src={dowSrc(theme, true)} title="Dow futures chart (US30) from TradingView, full screen"
          sx={{ position: "absolute", inset: 0, width: "100%", height: "100%", border: 0 }} />
        : <>
          <DetailChart bars={bars} live={quote} interval={interval} precision={places} label={chart.label} type={detail.type} indicators={shown}
            lines={lines} drawing={drawing} onAddLine={addLine} onLegend={setLegend} apiRef={chartApi} />
          {!bars.length && <Typography role="status" color="text.secondary" sx={{ position: "absolute", inset: 0, display: "grid", placeItems: "center", fontSize: 14, pointerEvents: "none" }}>
            {loading ? "Loading chart…" : message || "No candles for this period."}
          </Typography>}
        </>}
    </Box>
  </Dialog>;
}
