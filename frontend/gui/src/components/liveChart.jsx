import React, { useEffect, useRef, useState } from "react";
import { Box } from "@mui/material";
import { CandlestickSeries, ColorType, createChart } from "lightweight-charts";
import { useTheme } from "../theme";
import { CHART, MONO } from "../ui/brand";
import { formatDateIst } from "../dates";

export const STEP_SECONDS = { minute: 60, "3minute": 180, "5minute": 300, "10minute": 600, "15minute": 900, "30minute": 1800, "60minute": 3600, day: 86400 };
const VISIBLE_BARS = 120;
const CANDLES_REFRESH_MS = 60000;

const clock = time => new Date(Number(time) * 1000).toLocaleString("en-GB", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit" });
/** The crosshair's time: "22 Dec 2026" for daily candles, "22 Dec 14:35" otherwise (charts span several days). */
export const timeText = (time, interval) => interval === "day" ? formatDateIst(Number(time)) : `${formatDateIst(Number(time), false)} ${clock(time)}`;
/** Time-axis labels: the date where a new day (month, year) starts, the clock time within a day. lightweight-charts
    passes the mark type: 0 year, 1 month, 2 day of month, 3 time, 4 time with seconds. */
export const tickText = (time, type, interval) => interval === "day" || type < 3 ? formatDateIst(Number(time), false) : clock(time);

/** A live price folded into the candles: the current candle grows, or the next one starts. null when it does not apply. */
export function applyTick(candles, price, tradedAt, interval) {
  const last = candles[candles.length - 1];
  if (!last || !Number.isFinite(price) || !Number.isFinite(tradedAt) || tradedAt < last.time) return null;
  const step = STEP_SECONDS[interval];
  if (tradedAt < last.time + step) {
    return { ...last, high: Math.max(last.high, price), low: Math.min(last.low, price), close: price };
  }
  return { time: last.time + Math.floor((tradedAt - last.time) / step) * step, open: price, high: price, low: price, close: price };
}

/** Candles for one dashboard chart and candle size, refreshed every minute (or when the server says). `interval` in the
    result says which candle size the candles are: for one render after a change they are still the previous size's. */
export function useCandles(api, id, interval, enabled) {
  const [state, setState] = useState({ candles: [], message: "", loading: true, interval: null });
  useEffect(() => {
    if (!enabled) return undefined;
    let stopped = false;
    let timer = null;
    const abort = new AbortController();
    setState({ candles: [], message: "", loading: true, interval });
    const run = async () => {
      let delay = CANDLES_REFRESH_MS;
      try {
        const result = await api.candles(id, interval, abort.signal);
        if (stopped) return;
        setState({ candles: result.candles || [], message: result.message || "", loading: false, interval });
        if (result.retryAfterMs) delay = Math.max(1000, result.retryAfterMs);
      } catch (exc) {
        if (stopped) return;
        setState(previous => ({ ...previous, message: exc.message, loading: false }));
      }
      if (!stopped) timer = setTimeout(run, delay);
    };
    run();
    return () => { stopped = true; abort.abort(); clearTimeout(timer); };
  }, [api, id, interval, enabled]);
  return state;
}

export default function LiveChart({ candles, live, interval, precision = 2, label }) {
  const box = useRef(null);
  const chart = useRef(null);
  const series = useRef(null);
  const bars = useRef([]);
  const shown = useRef(null);
  const { theme } = useTheme();

  useEffect(() => {
    chart.current = createChart(box.current, {
      autoSize: true,
      layout: { background: { type: ColorType.Solid, color: CHART.light.background }, textColor: CHART.light.text, fontFamily: MONO, attributionLogo: true },
      timeScale: { timeVisible: true, secondsVisible: false, rightOffset: 3 },
      rightPriceScale: { scaleMargins: { top: 0.1, bottom: 0.08 } },
      // The page scrolls with the mouse wheel; drag and pinch move and zoom the chart.
      handleScroll: { mouseWheel: false, pressedMouseMove: true, horzTouchDrag: true, vertTouchDrag: false },
      handleScale: { mouseWheel: false, pinch: true, axisPressedMouseMove: true },
    });
    series.current = chart.current.addSeries(CandlestickSeries, {
      upColor: CHART.light.up, downColor: CHART.light.down, wickUpColor: CHART.light.up, wickDownColor: CHART.light.down, borderVisible: false, priceLineVisible: true,
    });
    return () => { chart.current.remove(); chart.current = null; series.current = null; };
  }, []);

  useEffect(() => {
    const colors = CHART[theme] || CHART.light;
    chart.current.applyOptions({
      layout: { background: { type: ColorType.Solid, color: colors.background }, textColor: colors.text },
      grid: { vertLines: { color: colors.grid }, horzLines: { color: colors.grid } },
      rightPriceScale: { borderColor: colors.border }, timeScale: { borderColor: colors.border },
    });
    series.current.applyOptions({ upColor: colors.up, downColor: colors.down, wickUpColor: colors.up, wickDownColor: colors.down });
  }, [theme]);

  useEffect(() => {
    chart.current.applyOptions({ localization: { timeFormatter: time => timeText(time, interval) }, timeScale: { tickMarkFormatter: (time, type) => tickText(time, type, interval) } });
    series.current.applyOptions({ priceFormat: { type: "price", precision, minMove: 1 / 10 ** precision } });
  }, [interval, precision]);

  useEffect(() => {
    const data = [...new Map(candles.filter(bar => [bar.open, bar.high, bar.low, bar.close].every(Number.isFinite))
      .map(bar => [bar.time, { time: bar.time, open: bar.open, high: bar.high, low: bar.low, close: bar.close }])).values()]
      .sort((a, b) => a.time - b.time);
    series.current.setData(data);
    bars.current = data;
    // Frame the latest candles once per candle size; later refreshes keep the trader's own zoom.
    if (data.length && shown.current !== interval) {
      chart.current.timeScale().setVisibleLogicalRange({ from: Math.max(0, data.length - VISIBLE_BARS), to: data.length + 3 });
      shown.current = interval;
    }
  }, [candles, interval]);

  useEffect(() => {
    const bar = applyTick(bars.current, live?.ltp, live?.tradedAt, interval);
    if (!bar) return;
    series.current.update(bar);
    const last = bars.current[bars.current.length - 1];
    bars.current = bar.time === last.time ? [...bars.current.slice(0, -1), bar] : [...bars.current, bar];
  }, [live?.ltp, live?.tradedAt, interval]);

  return <Box ref={box} role="img" aria-label={`${label} candlestick chart`} sx={{ position: "absolute", inset: 0 }} />;
}
