// Instructions v1.0, D3 (B11): the data trust badge. The rules mirror backend/data_badge.py; the server sends its clock,
// the limits from admin and the time of each feed's last message, and the browser only counts the seconds since.
export const BADGE_COLORS = { live: "success", late: "warning", stopped: "error", delayed: "info", closed: "default" };

export function badgeState({ updated, now, open, interval, liveSeconds = 10, stoppedSeconds = 60, delayedMinutes = 0, grace = 30 }) {
  if (!open) return "closed";
  if (delayedMinutes) return "delayed";
  if (!updated) return "stopped";
  const age = now - updated;
  if (interval) {
    const step = interval * 60;
    return age <= step + grace ? "live" : age <= 2 * step + grace ? "late" : "stopped";
  }
  return age <= liveSeconds ? "live" : age <= stoppedSeconds ? "late" : "stopped";
}

export function badgeLabel(state, delayedMinutes = 15) {
  return { live: "Live", late: "Late", stopped: "Stopped", closed: "Closed", delayed: `Delayed ${delayedMinutes} min` }[state] || "";
}

/** The server's clock now: its time at the last reply plus the seconds counted since on this device. */
export function serverNow(status, elapsedMs) {
  return status ? status.serverNow + elapsedMs / 1000 : null;
}

export const istClock = seconds => seconds ? new Date(seconds * 1000).toLocaleTimeString("en-GB", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit", second: "2-digit" }) : "--:--:--";
