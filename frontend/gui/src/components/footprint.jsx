import React, { memo, useMemo, useRef, useState } from "react";
import { Alert, Box, Button, MenuItem, Paper, Stack, TextField, Typography } from "@mui/material";
import { ChevronLeft, ChevronRight, ChevronsRight } from "lucide-react";
import "../footprint.css";
import { usePoll } from "../commodityData";
import { formatDate } from "../dates";
import {
  FOOTPRINT_INDICES, FOOTPRINT_SIZES, busiestCell, candleClock, candleWindow, footprintOn, priceText, readFootprintPrefs, rowSpan, rowsDown,
  saveFootprintPrefs, signedVolume, strength, volumeText,
} from "../footprintData";
import { futuresLabel } from "../spot";
import { useSwitches } from "../switches";
import { withArrow } from "../trend";
import { PageShell, Segmented, StickyHead, mono, upDown } from "../ui/Glass";
import useWidth from "../useWidth";
import { DataBadge } from "./dataBadge";

const LIVE_MS = 2000;
const IDLE_MS = 30000;
const AXIS = 54;      // width of the price axis beside the recent candles
const COLUMN = [92, 132];   // narrowest and widest recent candle
const BLOCK_GAP = 7;  // room between two blocks of the big candle for the top face

const points = size => `${size} ${size === 1 ? "pt" : "pts"}`;
const isUp = candle => candle.close >= candle.open;
const deltaText = (value, places) => withArrow(value, signedVolume(value, places), 0);
const Sum = ({ label, value, color, children }) => <Box sx={{ textAlign: "center", minWidth: 0 }}>
  <Typography variant="caption" color="text.secondary" sx={{ display: "block", fontWeight: 700 }}>{label}</Typography>
  <Typography component="p" sx={{ ...mono, fontSize: { xs: 17, sm: 19 }, fontWeight: 800, color, whiteSpace: "nowrap" }}>{children || value}</Typography>
</Box>;

/** One candle, large: sell volume on the left, buy volume on the right, the candle between them, high price on top. */
export function BigCandle({ candle, row }) {
  const busiest = busiestCell(candle);
  const count = candle.rows.length;
  const block = Math.round(Math.min(30, Math.max(17, 420 / count - BLOCK_GAP)));
  const pitch = block + BLOCK_GAP;
  const top = candle.rows[0][0];
  const y = price => rowsDown(price, top, row) * pitch;
  const high = Math.max(candle.open, candle.close), low = Math.min(candle.open, candle.close);
  const columns = { display: "grid", gridTemplateColumns: "50px minmax(0, 1fr) 34px minmax(0, 1fr) 6px", columnGap: "6px" };
  return <Box>
    <Box sx={{ ...columns, mb: 1.5 }}>
      <span />
      <Sum label="Delta" color={upDown(candle.delta)}>{deltaText(candle.delta, 2)}</Sum>
      <span />
      <Sum label="Cum Δ" color={upDown(candle.cum)}>{deltaText(candle.cum, 2)}</Sum>
    </Box>
    <Box role="table" aria-label="Sell and buy volume at each price" sx={{ position: "relative" }}>
      <Box role="row" className="sr-only"><span role="columnheader">Price</span><span role="columnheader">Sell volume</span><span role="columnheader">Buy volume</span></Box>
      {candle.rows.map(([price, sell, buy]) => <Box role="row" className="fp-row" key={price} sx={columns} style={{ height: pitch, paddingTop: BLOCK_GAP }}
        title={`${priceText(price)} to ${priceText(price + row)}: sell ${priceText(sell)}, buy ${priceText(buy)}`}>
        <span role="cell" className={`fp-price${price === candle.most ? " fp-most" : ""}`} style={{ ...mono, fontSize: 11, lineHeight: `${block}px`, color: price === candle.most ? undefined : "var(--ui-muted)" }}>{priceText(price)}</span>
        <span role="cell" className={`fp-cell fp-block fp-s${strength(sell, busiest)}`} style={{ height: block }}>{volumeText(sell)}</span>
        <span />
        <span role="cell" className={`fp-cell fp-block fp-b${strength(buy, busiest)}`} style={{ height: block }}>{volumeText(buy)}</span>
      </Box>)}
      <Box aria-hidden="true" sx={{ position: "absolute", inset: 0, pointerEvents: "none", ...columns }}>
        <span /><span />
        <Box sx={{ position: "relative" }}>
          <span className={`fp-body ${isUp(candle) ? "fp-up" : "fp-down"}`} style={{ left: 18, width: 2, top: y(candle.high), height: Math.max(2, y(candle.low) - y(candle.high)) }} />
          <span className={`fp-body fp-block ${isUp(candle) ? "fp-up" : "fp-down"}`} style={{ position: "absolute", left: 10, width: 18, top: y(high), height: Math.max(3, y(low) - y(high)) }} />
        </Box>
      </Box>
    </Box>
    <Box sx={{ ...columns, mt: 1.5 }}>
      <span />
      <Sum label="Total Sell" color="error.main" value={volumeText(candle.sell, 2)} />
      <span />
      <Sum label="Total Buy" color="success.main" value={volumeText(candle.buy, 2)} />
    </Box>
  </Box>;
}

/** One of the recent candles. Redrawn only when its own numbers or the shared price rows change. */
const Column = memo(function Column({ candle, row, top, width, height, pitch, selected, onSelect }) {
  const busiest = busiestCell(candle);
  const y = price => rowsDown(price, top, row) * pitch;
  const tone = isUp(candle) ? "fp-up" : "fp-down";
  const high = Math.max(candle.open, candle.close), low = Math.min(candle.open, candle.close);
  const clock = candleClock(candle.time);
  return <button type="button" className="fp-column" aria-pressed={selected} onClick={() => onSelect(candle.time)} data-time={candle.time} style={{ width }}
    aria-label={`${clock} candle: delta ${signedVolume(candle.delta)}, sell ${volumeText(candle.sell)}, buy ${volumeText(candle.buy)}`}>
    <span style={{ display: "block", position: "relative", height }}>
      <span className={`fp-stick ${tone}`} style={{ width: 1.5, top: y(candle.high), height: Math.max(2, y(candle.low) - y(candle.high)) }} />
      <span className={`fp-stick ${tone}`} style={{ width: 7, top: y(high), height: Math.max(2, y(low) - y(high)) }} />
      {candle.rows.map(([price, sell, buy]) => {
        const at = { top: rowsDown(price + row, top, row) * pitch + 1, height: pitch - 2 };
        return <React.Fragment key={price}>
          <span className={`fp-cell fp-s${strength(sell, busiest)}`} style={{ ...at, left: 3, width: width / 2 - 10 }}>{volumeText(sell)}</span>
          <span className={`fp-cell fp-b${strength(buy, busiest)}`} style={{ ...at, right: 3, width: width / 2 - 10 }}>{volumeText(buy)}</span>
        </React.Fragment>;
      })}
    </span>
    <span className="fp-foot" style={{ marginTop: 6, fontWeight: 700 }}>{clock}</span>
    <Box component="span" className="fp-foot" sx={{ color: upDown(candle.delta), fontWeight: 700 }}>{deltaText(candle.delta)}</Box>
    <Box component="span" className="fp-foot" sx={{ color: upDown(candle.cum) }}>{deltaText(candle.cum)}</Box>
  </button>;
}, (before, after) => before.candle === after.candle && before.row === after.row && before.top === after.top && before.width === after.width && before.height === after.height
  && before.pitch === after.pitch && before.selected === after.selected && before.onSelect === after.onSelect);

// The server sends every candle again on each update; candles whose numbers did not change keep their old object, so they are not redrawn.
function useSteadyCandles(candles) {
  const kept = useRef(new Map());
  return useMemo(() => {
    const next = new Map();
    const steady = (candles || []).map(candle => {
      const mark = JSON.stringify(candle);
      const old = kept.current.get(candle.time);
      const entry = old?.mark === mark ? old : { mark, candle };
      next.set(candle.time, entry);
      return entry.candle;
    });
    kept.current = next;
    return steady;
  }, [candles]);
}

export function RecentCandles({ candles, row, back, onBack, selected, onSelect }) {
  const box = useRef(null);
  const width = useWidth(box, 900) - AXIS;
  const count = Math.max(1, Math.floor(width / COLUMN[0]));
  const column = Math.min(COLUMN[1], Math.floor(width / count));
  const shown = candleWindow(candles, count, back);
  const { top, count: rows } = rowSpan(shown, row);
  const pitch = rows > 34 ? 15 : 19;
  const height = rows * pitch;
  const latest = candles[candles.length - 1];
  const every = Math.max(1, Math.ceil(rows / 14));
  const furthest = Math.max(0, candles.length - count);
  const step = Math.max(1, count - 1);
  // Left and right arrows walk through the candles and turn the page when needed.
  const onKeyDown = event => {
    const move = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (!move) return;
    const from = candles.findIndex(candle => String(candle.time) === event.target.dataset?.time);
    const to = from + move;
    if (from < 0 || !candles[to]) return;
    event.preventDefault();
    onSelect(candles[to].time);
    const first = candles.indexOf(shown[0]);
    if (to < first) onBack(Math.min(furthest, back + 1));
    else if (to >= first + shown.length) onBack(Math.max(0, back - 1));
    const list = event.currentTarget;
    setTimeout(() => list.querySelector(`[data-time="${candles[to].time}"]`)?.focus(), 0);
  };
  return <Box ref={box}>
    <Stack direction="row" spacing={1} alignItems="center" justifyContent="space-between" sx={{ mb: 1 }}>
      <Typography variant="overline" component="h2" color="text.secondary">Recent candles</Typography>
      <Stack direction="row" spacing={0.75}>
        {back > 0 && <Button size="small" variant="text" endIcon={<ChevronsRight size={15} />} onClick={() => onBack(0)}>Latest</Button>}
        <Button size="small" variant="outlined" startIcon={<ChevronLeft size={15} />} disabled={back >= furthest} onClick={() => onBack(Math.min(furthest, back + step))}>Earlier</Button>
        <Button size="small" variant="outlined" endIcon={<ChevronRight size={15} />} disabled={!back} onClick={() => onBack(Math.max(0, back - step))}>Later</Button>
      </Stack>
    </Stack>
    <Box sx={{ position: "relative", display: "flex", justifyContent: "flex-start" }}>
      <Box aria-hidden="true" sx={{ position: "relative", width: AXIS, flex: "none", ...mono, fontSize: 10.5, color: "text.secondary" }}>
        {Array.from({ length: rows }, (_, i) => i).filter(i => i % every === 0).map(i => <span key={i} style={{ position: "absolute", top: i * pitch, lineHeight: `${pitch}px` }}>{priceText(top - i * row)}</span>)}
        {!back && latest && <Box component="span" data-testid="last-price" sx={{ position: "absolute", left: -3, px: "3px", borderRadius: "4px", bgcolor: "primary.main", color: "primary.contrastText", fontWeight: 800, zIndex: 1 }}
          style={{ top: Math.floor(rowsDown(latest.close, top, row)) * pitch + 1, lineHeight: `${pitch - 2}px` }}>{priceText(latest.close)}</Box>}
        <span style={{ position: "absolute", top: height + 24, lineHeight: "18px", fontSize: 11 }}>Delta</span>
        <span style={{ position: "absolute", top: height + 42, lineHeight: "18px", fontSize: 11 }}>Cum Δ</span>
      </Box>
      <Box role="group" aria-label="Recent footprint candles" onKeyDown={onKeyDown} sx={{ position: "relative", display: "flex" }}>
        {Array.from({ length: rows }, (_, i) => i).filter(i => i % every === 0).map(i => <span key={i} className="fp-gridline" style={{ top: i * pitch }} />)}
        {shown.map(candle => <Column key={candle.time} candle={candle} row={row} top={top} width={column} height={height} pitch={pitch} selected={candle.time === selected} onSelect={onSelect} />)}
      </Box>
    </Box>
  </Box>;
}

const HOW_TO_READ = [
  ["Red, on the left", "quantity sold at that price: trades made at the price buyers were offering."],
  ["Green, on the right", "quantity bought at that price: trades made at the price sellers were asking."],
  ["Brighter blocks", "more traded there than at the other prices of the same candle."],
  ["Delta", "buy volume minus sell volume in this candle."],
  ["Cum Δ", "all the deltas of the day added up."],
];

export default function Footprint({ api }) {
  const switches = useSwitches();
  const [prefs, setPrefs] = useState(readFootprintPrefs);
  const [row, setRow] = useState("");
  const [day, setDay] = useState("");
  const [picked, setPicked] = useState(null);   // the candle opened large; null follows the latest one
  const [back, setBack] = useState(0);
  const indices = FOOTPRINT_INDICES.filter(([key]) => footprintOn(key, switches));
  const index = indices.some(([key]) => key === prefs.index) ? prefs.index : indices[0]?.[0];
  const { interval } = prefs;
  const change = patch => {
    const next = { index, interval, ...patch };
    setPrefs(next); saveFootprintPrefs(next); setPicked(null); setBack(0);
    if (patch.index) { setRow(""); setDay(""); }
  };
  const { data: loaded, error } = usePoll(async signal => {
    if (!index) return null;
    const result = await api.load({ index, interval, row, day }, signal);
    return { ...result, retryAfterMs: result.live || (result.marketOpen && !day) ? LIVE_MS : IDLE_MS };
  }, IDLE_MS, [api, index, interval, row, day]);
  const data = loaded?.index === index ? loaded : null;
  const candles = useSteadyCandles(data?.candles);
  const latest = candles[candles.length - 1];
  const candle = candles.find(item => item.time === picked) || latest;
  const pick = useMemo(() => time => setPicked(time), []);
  const goBack = value => { setBack(value); if (!value) setPicked(null); };

  const select = (label, value, onChange, options, minWidth) => <TextField select size="small" value={value} onChange={event => onChange(event.target.value)}
    SelectProps={{ displayEmpty: true, inputProps: { "aria-label": label } }} sx={{ minWidth, "& .MuiInputBase-root": { fontSize: 13 } }}>
    {options.map(([key, text]) => <MenuItem key={key} value={key}>{text}</MenuItem>)}
  </TextField>;

  return <PageShell className="footprint" maxWidth={1680}>
    <StickyHead sx={{ mb: 1.5 }}>
      <Typography variant="h1" component="h1" sx={{ fontSize: { xs: "1.4rem", md: "1.55rem" } }}>Footprint candles</Typography>
      <Typography variant="body2" color="text.secondary">Volume bought and sold at each price inside a candle.</Typography>
      <DataBadge feed="stream" />
    </StickyHead>
    {!index && <Alert severity="info">Index futures data is switched off.</Alert>}
    {index && <Stack direction="row" spacing={1} useFlexGap flexWrap="wrap" alignItems="center" sx={{ mb: 1.5 }}>
      <Segmented label="Index" value={index} onChange={value => change({ index: value })} options={indices} highlight />
      <Segmented label="Candle size" value={interval} onChange={value => change({ interval: value })} options={FOOTPRINT_SIZES} />
      {data && select("Price row", row, value => { setRow(value); }, [["", `Row: auto (${points(data.row)})`], ...data.rows.map(size => [size, `Row: ${points(size)}`])], 148)}
      {data?.days.length > 1 && select("Day", day || data.day, value => { setDay(value === data.days[0] ? "" : value); setPicked(null); setBack(0); },
        data.days.map((item, i) => [item, `${formatDate(item)}${i ? "" : " (latest)"}`]), 170)}
      {data?.symbol && <Typography variant="body2" sx={{ fontWeight: 700 }}>{futuresLabel(data.symbol)} <Box component="span" sx={mono}>{priceText(latest?.close, 2)}</Box></Typography>}
    </Stack>}
    {error && <Alert severity="warning" sx={{ mb: 1.5 }}>{error}</Alert>}
    {index && !data && !error && <Typography role="status" color="text.secondary">Loading footprint candles…</Typography>}
    {data?.message && <Paper sx={{ p: 3 }}><Typography role="status" color="text.secondary">{data.message}</Typography></Paper>}
    {data?.startedLate && <Alert severity="info" sx={{ mb: 1.5 }}>Recording began at {candleClock(data.startedAt)} IST on this day, so earlier candles are missing and Cum Δ counts from then.</Alert>}
    {candle && <Box sx={{ display: "grid", gap: 2, alignItems: "start", gridTemplateColumns: { xs: "minmax(0, 1fr)", md: "minmax(300px, 340px) minmax(0, 1fr)" } }}>
      <Paper component="section" aria-label="Selected candle" sx={{ p: { xs: 1.5, sm: 2 }, minWidth: 0 }}>
        <Stack direction="row" alignItems="center" justifyContent="space-between" spacing={1} sx={{ mb: 1.25, minHeight: 32 }}>
          <Typography component="h2" sx={{ fontWeight: 800, fontSize: 15 }}>{candleClock(candle.time)}–{candleClock(candle.time + data.interval * 60)}
            <Box component="span" sx={{ ml: 1, fontSize: 12, fontWeight: 700, color: "text.secondary" }}>{candle === latest ? (data.live ? "Building now" : "Last candle") : ""}</Box></Typography>
          {candle !== latest && <Button size="small" endIcon={<ChevronsRight size={15} />} onClick={() => goBack(0)}>Latest</Button>}
        </Stack>
        <BigCandle candle={candle} row={data.row} />
      </Paper>
      <Stack spacing={2} sx={{ minWidth: 0 }}>
        <Paper component="section" aria-label="Recent candles" sx={{ p: { xs: 1.25, sm: 2 }, minWidth: 0, overflow: "hidden" }}>
          <RecentCandles candles={candles} row={data.row} back={back} onBack={goBack} selected={candle.time} onSelect={pick} />
          {data.totals && <Typography variant="body2" color="text.secondary" sx={{ mt: 1.5 }}>
            Whole day: sell <Box component="span" sx={{ ...mono, color: "error.main", fontWeight: 700 }}>{volumeText(data.totals.sell, 2)}</Box> · buy <Box component="span" sx={{ ...mono, color: "success.main", fontWeight: 700 }}>{volumeText(data.totals.buy, 2)}</Box> · delta <Box component="span" sx={{ ...mono, color: upDown(data.totals.delta), fontWeight: 700 }}>{deltaText(data.totals.delta, 2)}</Box>
          </Typography>}
        </Paper>
        <Paper component="section" aria-label="How to read" sx={{ p: 2 }}>
          <Typography variant="overline" component="h2" color="text.secondary">How to read</Typography>
          <Box component="dl" sx={{ m: 0, display: "grid", gap: "4px 12px", gridTemplateColumns: { xs: "1fr", sm: "max-content 1fr" }, fontSize: 13.5, "& dt": { fontWeight: 700 }, "& dd": { m: 0, color: "text.secondary", mb: { xs: 0.75, sm: 0 } } }}>
            {HOW_TO_READ.map(([term, text]) => <React.Fragment key={term}><dt>{term}</dt><dd>{text}</dd></React.Fragment>)}
          </Box>
          <Typography variant="body2" sx={{ mt: 1.5, p: 1.25, borderRadius: 2, bgcolor: "var(--ui-warning-bg)" }}>
            <b>These numbers are estimates.</b> The exchange feed sends about one update a second, not every trade, so each update's volume is placed at its last price and marked buy or sell from the best bid and ask. Numbers are quantity, not lots. The index has no volume of its own, so its current-month future is shown.
          </Typography>
        </Paper>
      </Stack>
    </Box>}
  </PageShell>;
}
