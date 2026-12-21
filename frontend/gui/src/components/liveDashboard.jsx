import React, { useEffect, useRef, useState } from "react";
import { Alert, Box, Button, IconButton, Paper, Stack, Tooltip, Typography } from "@mui/material";
import { GripVertical, Maximize2, RotateCcw } from "lucide-react";
import { closestCenter, DndContext, KeyboardSensor, PointerSensor, useSensor, useSensors } from "@dnd-kit/core";
import { arrayMove, rectSortingStrategy, SortableContext, sortableKeyboardCoordinates, useSortable } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import ChartDetail, { CardToolbar, ChartLegend, DetailChart, savePicture, shownIndicators, useChartBars } from "./chartDetail";
import { DASHBOARD_CHARTS, DEFAULT_ORDER, chartOn, dowSrc, readOrder, readSizes, readViews, saveOrder, saveSizes, saveViews, viewOf, withView } from "../dashboardData";
import { mono, PageShell, StickyHead } from "../ui/Glass";
import { useTheme } from "../theme";
import { withArrow } from "../trend";
import { useSwitches } from "../switches";
import { DataBadge } from "./dataBadge";

const QUOTES_MS = 3000;
const BY_ID = Object.fromEntries(DASHBOARD_CHARTS.map(chart => [chart.id, chart]));
// Six charts fit one screen: three across and two down on a laptop, two across on a tablet.
const CARD_HEIGHT = { xs: 380, md: "max(300px, calc((100vh - 170px) / 3))", lg: "max(300px, calc((100vh - 150px) / 2))" };

const fixed = (value, places) => Number.isFinite(value) ? value.toLocaleString("en-IN", { minimumFractionDigits: places, maximumFractionDigits: places }) : "--";
const signedBare = (value, places) => Number.isFinite(value) ? `${value > 0 ? "+" : ""}${fixed(value, places)}` : "--";
const signed = (value, places) => Number.isFinite(value) ? withArrow(value, signedBare(value, places), places) : "--";
const tone = value => value > 0 ? "success.main" : value < 0 ? "error.main" : "text.secondary";

/** The new order after dropping one chart onto another's place. */
export function moveChart(order, activeId, overId) {
  if (!overId || activeId === overId) return order;
  return arrayMove(order, order.indexOf(activeId), order.indexOf(overId));
}

function ChartCard({ chart, quote, interval, onInterval, view, onView, onOpen, api }) {
  const { theme } = useTheme();
  const tradingView = chart.source === "tradingview";
  const { bars, message, loading } = useChartBars(api, chart.id, interval, !tradingView);
  const [legend, setLegend] = useState(null);
  const chartApi = useRef(null);
  const { attributes, listeners, setNodeRef, setActivatorNodeRef, transform, transition, isDragging } = useSortable({ id: chart.id });
  const places = chart.precision || 2;
  return <Paper ref={setNodeRef} component="section" aria-label={chart.label} style={{ transform: CSS.Transform.toString(transform), transition }}
    sx={{ position: "relative", zIndex: isDragging ? 3 : "auto", display: "flex", flexDirection: "column", overflow: "hidden", height: CARD_HEIGHT, minWidth: 0,
      boxShadow: isDragging ? "0 18px 48px rgba(15, 27, 51, 0.28)" : undefined }}>
    <Stack direction="row" alignItems="center" spacing={0.75} sx={{ px: 1, pt: 1, pb: 0.5, flex: "none" }}>
      <Tooltip title="Drag to move">
        <IconButton ref={setActivatorNodeRef} {...attributes} {...listeners} aria-label={`Move ${chart.label}`} size="small"
          sx={{ cursor: isDragging ? "grabbing" : "grab", touchAction: "none", color: "text.secondary" }}>
          <GripVertical size={18} />
        </IconButton>
      </Tooltip>
      <Box sx={{ minWidth: 0, flex: 1 }}>
        <Typography component="h2" sx={{ fontSize: 14.5, fontWeight: 800, lineHeight: 1.25 }}>{chart.label}</Typography>
        <Typography variant="caption" color="text.secondary" sx={{ display: "block", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
          {tradingView ? "US30 · live from TradingView" : quote?.symbol ? `${quote.exchange}:${quote.symbol}` : "Loading…"}
        </Typography>
      </Box>
      {!tradingView && <Box sx={{ textAlign: "right", flex: "none" }}>
        <Typography sx={{ ...mono, fontSize: 16, fontWeight: 800, lineHeight: 1.2 }}>{fixed(quote?.ltp, places)}</Typography>
        <Typography sx={{ ...mono, fontSize: 12, fontWeight: 700, color: tone(quote?.change) }}>
          {signed(quote?.change, places)} ({signedBare(quote?.changePct, 2)}%)
        </Typography>
      </Box>}
      <Tooltip describeChild title="Open full screen: bigger, with horizontal lines and zoom with the mouse wheel">
        <IconButton aria-label={`Open ${chart.label} chart`} size="small" onClick={() => onOpen(chart.id)} sx={{ color: "text.secondary", flex: "none" }}>
          <Maximize2 size={17} />
        </IconButton>
      </Tooltip>
    </Stack>
    {!tradingView && <CardToolbar chart={chart} interval={interval} onInterval={value => onInterval(chart.id, value)} view={view}
      onView={patch => onView(chart.id, patch)} bars={bars} onPicture={() => savePicture(chartApi.current, chart.label, interval)} />}
    <Box sx={{ position: "relative", flex: 1, minHeight: 0 }}>
      {tradingView
        ? <Box component="iframe" key={theme} src={dowSrc(theme)} title="Dow futures chart (US30) from TradingView" loading="lazy"
          sx={{ position: "absolute", inset: 0, width: "100%", height: "100%", border: 0 }} />
        : <>
          <DetailChart compact bars={bars} live={quote} interval={interval} precision={places} label={chart.label} type={view.type}
            indicators={shownIndicators(view, bars, interval)} lines={view.lines} onLegend={setLegend} apiRef={chartApi} />
          <ChartLegend overlay legend={legend} interval={interval} precision={places} />
          {!bars.length && <Typography role="status" color="text.secondary" sx={{ position: "absolute", inset: 0, display: "grid", placeItems: "center", fontSize: 13, px: 2, textAlign: "center", pointerEvents: "none" }}>
            {loading ? "Loading chart…" : message || "No candles for this period."}
          </Typography>}
        </>}
    </Box>
  </Paper>;
}

export default function LiveDashboard({ api }) {
  const switches = useSwitches();
  const [order, setOrder] = useState(readOrder);
  const [sizes, setSizes] = useState(readSizes);
  const [views, setViews] = useState(readViews);
  const [quotes, setQuotes] = useState({});
  const [message, setMessage] = useState("");
  const [open, setOpen] = useState(null);
  const delay = useRef(QUOTES_MS);
  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 4 } }),
    useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates }),
  );

  useEffect(() => {
    let stopped = false;
    let timer = null;
    let first = true;
    const abort = new AbortController();
    const run = async () => {
      if (first || document.visibilityState !== "hidden") {
        first = false;
        try {
          const result = await api.quotes(abort.signal);
          if (stopped) return;
          setQuotes(Object.fromEntries((result.charts || []).map(chart => [chart.id, chart])));
          setMessage(result.message || "");
          delay.current = result.retryAfterMs ? Math.max(1000, result.retryAfterMs) : QUOTES_MS;
        } catch (exc) {
          if (stopped) return;
          setMessage(exc.message);
          delay.current = QUOTES_MS * 3;
        }
      }
      if (!stopped) timer = setTimeout(run, delay.current);
    };
    run();
    return () => { stopped = true; abort.abort(); clearTimeout(timer); };
  }, [api]);

  const changeOrder = next => { setOrder(next); saveOrder(next); };
  const changeSize = (id, size) => setSizes(previous => { const next = { ...previous, [id]: size }; saveSizes(next); return next; });
  const changeView = (id, patch) => setViews(previous => { const next = withView(previous, id, patch); saveViews(next); return next; });
  const label = id => BY_ID[id]?.label || id;
  const announcements = {
    onDragStart: ({ active }) => `Picked up ${label(active.id)}.`,
    onDragOver: ({ active, over }) => over ? `${label(active.id)} is over the place of ${label(over.id)}.` : `${label(active.id)} is no longer over a chart.`,
    onDragEnd: ({ active, over }) => over ? `${label(active.id)} moved to the place of ${label(over.id)}.` : `${label(active.id)} was put back.`,
    onDragCancel: ({ active }) => `Moving ${label(active.id)} was cancelled.`,
  };

  return <PageShell className="live-dashboard" maxWidth={1680}>
    <StickyHead sx={{ mb: 1.5 }}>
    <Stack direction={{ xs: "column", sm: "row" }} spacing={1} justifyContent="space-between" alignItems={{ sm: "center" }}>
      <Box>
        <Typography variant="h1" component="h1" sx={{ fontSize: { xs: "1.4rem", md: "1.55rem" } }}>Live Charts</Typography>
        <Typography variant="body2" color="text.secondary">Live charts on one screen. Drag a chart by its handle to put them in your order.</Typography>
        <DataBadge feed="stream" />
      </Box>
      <Button size="small" variant="outlined" startIcon={<RotateCcw size={15} />} onClick={() => changeOrder(DEFAULT_ORDER)}
        disabled={order.join() === DEFAULT_ORDER.join()}>Reset order</Button>
    </Stack>
    </StickyHead>
    {message && <Alert severity="warning" sx={{ mb: 1.5 }}>{message}</Alert>}
    <DndContext sensors={sensors} collisionDetection={closestCenter} accessibility={{ announcements }}
      onDragEnd={({ active, over }) => changeOrder(moveChart(order, active.id, over?.id))}>
      <SortableContext items={order} strategy={rectSortingStrategy}>
        <Box sx={{ display: "grid", gap: 2, gridTemplateColumns: { xs: "minmax(0, 1fr)", md: "repeat(2, minmax(0, 1fr))", lg: "repeat(3, minmax(0, 1fr))" } }}>
          {order.filter(id => chartOn(id, switches)).map(id => <ChartCard key={id} chart={BY_ID[id]} quote={quotes[id]} interval={sizes[id] || "5minute"} onInterval={changeSize}
            view={viewOf(views, id)} onView={changeView} onOpen={setOpen} api={api} />)}
        </Box>
      </SortableContext>
    </DndContext>
    {open && BY_ID[open] && <ChartDetail chart={BY_ID[open]} quote={quotes[open]} api={api} interval={sizes[open] || "5minute"}
      onInterval={size => changeSize(open, size)} view={viewOf(views, open)} onView={patch => changeView(open, patch)} onClose={() => setOpen(null)} />}
  </PageShell>;
}
