// Instructions v1.0, B12: one date format everywhere, "28 Sep 2027" (day without a leading zero, three-letter month).
// Month names are fixed here because some browsers write "Sept" for en-GB.
export const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

/** "2027-09-28" (or a Date) -> "28 Sep 2027"; withYear false -> "28 Sep". Anything unreadable -> "". */
export function formatDate(value, withYear = true) {
  const match = typeof value === "string" ? /^(\d{4})-(\d{2})-(\d{2})/.exec(value) : null;
  const parts = match ? [Number(match[1]), Number(match[2]) - 1, Number(match[3])]
    : value instanceof Date && !Number.isNaN(value.getTime()) ? [value.getFullYear(), value.getMonth(), value.getDate()] : null;
  if (!parts) return "";
  const [year, month, day] = parts;
  return withYear ? `${day} ${MONTHS[month]} ${year}` : `${day} ${MONTHS[month]}`;
}

/** The same format for a moment in IST (epoch seconds). */
export function formatDateIst(seconds, withYear = true) {
  const iso = new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Kolkata" }).format(new Date(seconds * 1000));
  return formatDate(iso, withYear);
}

const WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
/** "2026-11-03" -> "Tue 3 Nov 2026" (withYear false -> "Tue 3 Nov"). */
export function formatWeekdayDate(iso, withYear = true) {
  const text = formatDate(iso, withYear);
  if (!text) return "";
  const [year, month, day] = iso.slice(0, 10).split("-").map(Number);
  return `${WEEKDAYS[new Date(Date.UTC(year, month - 1, day)).getUTCDay()]} ${text}`;
}
