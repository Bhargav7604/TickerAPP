import React, { useEffect, useMemo, useRef, useState } from "react";
import { createChart, CandlestickSeries, LineSeries, HistogramSeries, ColorType } from "lightweight-charts";
import { X } from "lucide-react";
import { CHART_INTERVALS, formatPrice, formatLots } from "../equityData";
import { useTheme } from "../theme";

const IST = { timeZone: "Asia/Kolkata" };
const timeLabel = time => new Date(Number(time) * 1000).toLocaleTimeString("en-GB", { ...IST, hour: "2-digit", minute: "2-digit" });
const dayLabel = time => new Date(Number(time) * 1000).toLocaleDateString("en-GB", { ...IST, day: "2-digit", month: "short" });
const sessionLabel = iso => new Date(`${iso}T12:00:00`).toLocaleDateString("en-GB", { weekday: "short", day: "2-digit", month: "short" });
const todayIso = () => new Intl.DateTimeFormat("en-CA", IST).format(new Date());
const chartColors = {
  light: { background: "#ffffff", text: "#5b6579", grid: "#e9edf4", border: "#e1e7f0", price: "#3653d4", volume: "#bfe9ec" },
  dark: { background: "#0e1320", text: "#95a1b7", grid: "#1a2232", border: "#212b40", price: "#86abf4", volume: "#1f4f5e" },
};

/** One contract's candles. The chart is built once per contract, interval and series type; refreshed candles update
 * it in place, so a zoom or scroll the user made survives the minute refresh. */
export default function EquityChart({ contract, candles, message, loading, terminal = false, interval = "5", onInterval, session, onClose }) {
  const container = useRef(null);
  const instance = useRef(null);
  const fitted = useRef(false);
  const { theme } = useTheme();
  const [hover, setHover] = useState(null);
  const daily = interval === "day";
  const name = (CHART_INTERVALS.find(([id]) => id === interval) || CHART_INTERVALS[1])[2];
  const points = useMemo(() => [...new Map(candles.filter(point => Number.isFinite(point.close)).map(point => [point.time, point])).values()]
    .sort((a, b) => a.time - b.time), [candles]);
  const pointsRef = useRef(points); pointsRef.current = points;
  const ready = points.length > 0;
  const hasOhlc = terminal && ready && points.every(point => [point.open, point.high, point.low].every(Number.isFinite));

  useEffect(() => {
    setHover(null);
    if (!container.current || !ready) return undefined;
    const label = daily ? dayLabel : timeLabel;
    const chart = createChart(container.current, {
      autoSize: true,
      layout: { background: { type: ColorType.Solid, color: "#ffffff" }, textColor: "#607087", fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif', attributionLogo: true },
      grid: { vertLines: { color: "#edf1f6" }, horzLines: { color: "#edf1f6" } },
      rightPriceScale: { borderColor: "#e3e9f1", scaleMargins: { top: .12, bottom: .28 } },
      timeScale: { timeVisible: !daily, secondsVisible: false, borderColor: "#e3e9f1", tickMarkFormatter: label },
      localization: { timeFormatter: label, priceFormatter: formatPrice },
      handleScroll: { mouseWheel: false, pressedMouseMove: true, horzTouchDrag: true, vertTouchDrag: false },
      handleScale: { mouseWheel: false, pinch: true, axisPressedMouseMove: true },
    });
    const price = chart.addSeries(hasOhlc ? CandlestickSeries : LineSeries, hasOhlc ? {
      upColor: "#1fb88a", downColor: "#e5484d", wickUpColor: "#1fb88a", wickDownColor: "#e5484d", borderVisible: false, priceLineVisible: false,
    } : { color: "#1763f5", lineWidth: 2, priceLineVisible: false, lastValueVisible: true });
    const volume = chart.addSeries(HistogramSeries, { color: "#c9dafe", priceFormat: { type: "volume" }, priceScaleId: "volume", lastValueVisible: false, priceLineVisible: false });
    volume.priceScale().applyOptions({ scaleMargins: { top: .82, bottom: 0 } });
    chart.subscribeCrosshairMove(event => setHover(event.time ? pointsRef.current.find(point => point.time === event.time) || null : null));
    instance.current = { chart, price, volume, hasOhlc };
    fitted.current = false;
    return () => { instance.current = null; chart.remove(); };
  }, [ready, contract.id, terminal, hasOhlc, daily]);

  useEffect(() => {
    const current = instance.current;
    if (!current) return;
    current.price.setData(points.map(point => current.hasOhlc
      ? { time: point.time, open: point.open, high: point.high, low: point.low, close: point.close } : { time: point.time, value: point.close }));
    current.volume.setData(points.filter(point => Number.isFinite(point.volume)).map(point => ({ time: point.time, value: point.volume })));
    if (!fitted.current) { current.chart.timeScale().fitContent(); fitted.current = true; }
  }, [points, ready, contract.id, terminal, hasOhlc, daily]);

  useEffect(() => {
    if (!instance.current) return;
    const colors = chartColors[theme] || chartColors.light;
    const { chart, price, volume, hasOhlc: candlesticks } = instance.current;
    chart.applyOptions({
      layout: { background: { type: ColorType.Solid, color: colors.background }, textColor: colors.text },
      grid: { vertLines: { color: colors.grid }, horzLines: { color: colors.grid } },
      rightPriceScale: { borderColor: colors.border }, timeScale: { borderColor: colors.border },
    });
    if (!candlesticks) price.applyOptions({ color: colors.price });
    volume.applyOptions({ color: colors.volume });
  }, [theme, ready, contract.id, terminal, hasOhlc, daily]);

  const shown = hover ?? points[points.length - 1];
  const earlier = !daily && session && session !== todayIso();
  return <section className="eq-chart" aria-label={`${contract.symbol} chart`}>
    <header><div><strong>{contract.underlying}</strong><span>{contract.symbol} / {name}{earlier ? ` / ${sessionLabel(session)} session` : ""}</span></div>
      <div className="eq-chart-controls">
        {onInterval && <div className="eq-segments eq-intervals" role="group" aria-label="Chart interval">
          {CHART_INTERVALS.map(([id, short, long]) => <button key={id} type="button" className={interval === id ? "active" : ""} aria-pressed={interval === id}
            title={`${long} candles`} onClick={() => onInterval(id)}>{short}</button>)}
        </div>}
        {terminal && onClose && <button className="eq-icon" title="Close chart" aria-label="Collapse chart panel" onClick={onClose}><X size={16} /></button>}
      </div>
    </header>
    {ready ? <div className="eq-chart-canvas" ref={container} /> :
      <div className="eq-chart-empty" role="status">{loading ? "Loading chart..." : message || "No candles for this contract yet."}</div>}
    <footer><span>{hover ? `${(daily ? dayLabel : timeLabel)(hover.time)}${daily ? "" : " IST"}` : `${name} candles`}</span>
      <span>Price <b>{formatPrice(shown?.close)}</b></span>
      {(terminal || daily) && ["open", "high", "low"].map(key => <span key={key}>{key.toUpperCase()} <b>{formatPrice(shown?.[key])}</b></span>)}
      <span>Volume <b>{formatLots(shown?.volume)} lots</b></span>
    </footer>
  </section>;
}
