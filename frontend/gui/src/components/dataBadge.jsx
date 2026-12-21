import React, { createContext, useContext, useEffect, useRef, useState } from "react";
import { Box, Chip } from "@mui/material";
import { BADGE_COLORS, badgeLabel, badgeState, istClock, serverNow } from "../dataBadge";

// D3: one status for the whole app, from GET /api/data-status/ every 5 seconds; badges count the seconds in between.
const DataStatusContext = createContext(null);
const POLL_MS = 5000;

export function DataStatusProvider({ load, children }) {
  const [status, setStatus] = useState(null);
  const [tick, setTick] = useState(0);
  const received = useRef(0);
  useEffect(() => {
    if (!load) return undefined;
    let alive = true;
    const controller = new AbortController();
    const fetchStatus = () => load(controller.signal).then(data => {
      if (!alive || !data) return;
      received.current = Date.now();
      setStatus(data);
    }).catch(() => {});
    fetchStatus();
    const poll = setInterval(fetchStatus, POLL_MS);
    const clock = setInterval(() => setTick(value => value + 1), 1000);
    return () => { alive = false; controller.abort(); clearInterval(poll); clearInterval(clock); };
  }, [load]);
  const value = status ? { status, now: serverNow(status, Date.now() - received.current), tick } : null;
  return <DataStatusContext.Provider value={value}>{children}</DataStatusContext.Provider>;
}

/**
 * The badge for a card. feed "stream" or "board": a streaming card, judged by that feed's last message (a quiet contract
 * is not a stopped feed). Otherwise pass `time` (epoch seconds of the card's last update) and, for a 3 or 5-minute card,
 * `interval` in minutes. Returns null outside the provider.
 */
export function useBadge({ feed, time, interval, segment = "equity", source }) {
  const context = useContext(DataStatusContext);
  if (!context) return null;
  const { status, now } = context;
  const updated = feed ? status.feeds?.[feed] : time;
  const state = badgeState({ updated, now, open: status.open?.[segment], interval, liveSeconds: status.liveSeconds,
    stoppedSeconds: status.stoppedSeconds, delayedMinutes: status.delayedMinutes, grace: status.graceSeconds });
  return { state, label: badgeLabel(state, status.delayedMinutes), updated, stopped: state === "stopped",
    source: source || status.sources?.[feed || "quote"] || "" };
}

export function DataBadge(props) {
  const badge = useBadge(props);
  if (!badge) return null;
  return <Box component="span" role="status" aria-label={`Data ${badge.label}`} data-badge={badge.state}
    sx={{ display: "inline-flex", alignItems: "center", gap: 0.75, flexWrap: "wrap", fontSize: 12, color: "text.secondary" }}>
    <Chip size="small" color={BADGE_COLORS[badge.state]} variant={badge.state === "live" ? "filled" : "outlined"} label={badge.label}
      sx={{ fontWeight: 800, letterSpacing: 0.3, height: 22 }} />
    <span>{istClock(badge.updated)} IST · {badge.source}</span>
  </Box>;
}

/** Stopped: the card turns grey and keeps its last value with its time. */
export const stoppedSx = stopped => stopped ? { filter: "grayscale(1)", opacity: 0.7, transition: "filter .3s, opacity .3s" } : {};

export function StoppedGrey({ children, sx, ...props }) {
  const badge = useBadge(props);
  return <Box data-stopped={badge?.stopped ? "true" : undefined} sx={{ ...stoppedSx(badge?.stopped), ...sx }}>{children}</Box>;
}
