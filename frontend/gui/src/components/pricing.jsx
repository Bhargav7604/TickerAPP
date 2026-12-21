import React, { useEffect, useRef, useState } from "react";
import { Alert, Button, Paper, Stack, TextField, Typography, useTheme as useMuiTheme } from "@mui/material";
import { Activity, ArrowRight, BadgePercent, Check, Sparkles, Ticket } from "lucide-react";
import "./pricing.css";

// Pricing cards (21 Dec 2026, second style asked for the same day): price per month excluding GST, the months per
// payment, what a longer plan saves against the monthly one, the plan's features and one button. Names, prices and
// features come from admin. The card tilts in 3D under the pointer and the price counts up as it comes into view.

const rupees = (value, places = 0) => `₹${Number(value).toLocaleString("en-IN", { minimumFractionDigits: places, maximumFractionDigits: places })}`;
const wholeOrPaise = value => rupees(value, Number.isInteger(Number(value)) ? 0 : 2);
export const monthsText = months => `For ${months} Month${months === 1 ? "" : "s"}`;
const ORANGE = "#E8590C";
const reducedMotion = () => typeof window.matchMedia === "function" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Counts from 0 up to the value once the element is on screen (straight to the value without motion or in tests). */
function useCountUp(value, ref) {
  const [shown, setShown] = useState(value);
  useEffect(() => {
    const node = ref.current;
    if (!node || typeof IntersectionObserver !== "function" || reducedMotion()) { setShown(value); return undefined; }
    let frame = 0;
    setShown(0);
    const observer = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) return;
      observer.disconnect();
      const start = performance.now();
      const step = time => {
        const progress = Math.min(1, (time - start) / 1100);
        setShown(Math.round(value * (1 - (1 - progress) ** 3)));
        if (progress < 1) frame = requestAnimationFrame(step);
      };
      frame = requestAnimationFrame(step);
    }, { threshold: 0.4 });
    observer.observe(node);
    return () => { observer.disconnect(); cancelAnimationFrame(frame); };
  }, [value, ref]);
  return shown;
}

/** What a plan of several months saves against the monthly price over its whole period (excluding GST). */
export function savingOf(plan, baseMonthly) {
  if (!baseMonthly || plan.monthlyPrice === null || plan.monthlyPrice === undefined || plan.months < 2) return 0;
  return Math.max(0, Math.round((Number(baseMonthly) - Number(plan.monthlyPrice)) * plan.months));
}

function PlanButton({ label, href, onClick, disabled, primary }) {
  const className = `pc-btn${primary ? " pc-btn-primary" : ""}`;
  const content = <>{label}{!disabled && <ArrowRight size={17} aria-hidden="true" />}</>;
  return href && !disabled
    ? <a className={className} href={href}>{content}</a>
    : <button type="button" className={className} onClick={onClick} disabled={disabled}>{content}</button>;
}

/** action: { label, href } or { label, onClick, disabled } for the card's one button. */
export function PlanCard({ plan, action, baseMonthly }) {
  const dark = useMuiTheme().palette.mode === "dark";
  const card = useRef(null);
  const priceRef = useRef(null);
  const monthly = plan.monthlyPrice !== null && plan.monthlyPrice !== undefined;
  const featured = Boolean(plan.ribbon);
  const shown = useCountUp(Math.round(Number(monthly ? plan.monthlyPrice : plan.price)), priceRef);
  const saving = savingOf(plan, baseMonthly);
  const tilt = event => {
    if (reducedMotion() || !card.current) return;
    const box = card.current.getBoundingClientRect();
    const x = (event.clientX - box.left) / box.width;
    const y = (event.clientY - box.top) / box.height;
    card.current.style.setProperty("--pc-ry", `${(x - 0.5) * 10}deg`);
    card.current.style.setProperty("--pc-rx", `${(0.5 - y) * 8}deg`);
    card.current.style.setProperty("--pc-mx", `${x * 100}%`);
    card.current.style.setProperty("--pc-my", `${y * 100}%`);
  };
  const untilt = () => ["--pc-ry", "--pc-rx"].forEach(name => card.current?.style.removeProperty(name));
  const exact = monthly ? wholeOrPaise(plan.monthlyPrice) : rupees(plan.price, 2);
  return <article ref={card} aria-label={`${plan.name} plan`} className={`pc${dark ? " pc-dark" : ""}${featured ? " pc-featured" : ""}`}
    onPointerMove={tilt} onPointerLeave={untilt}>
    <div className="pc-inner">
      {featured && <span className="pc-badge"><Sparkles size={13} aria-hidden="true" />{plan.ribbon}</span>}
      <h3 className="pc-name"><span className="pc-icon"><Activity size={20} strokeWidth={2.4} aria-hidden="true" /></span>{plan.name}</h3>
      {plan.description && <p className="pc-desc">{plan.description}</p>}
      <div className="pc-price" ref={priceRef}>
        <span className="pc-amount" aria-hidden="true">{monthly || Number.isInteger(Number(plan.price)) ? rupees(shown) : exact}</span>
        <span className="pc-sr">{exact}</span>
        <span className="pc-per">{monthly ? "/ month" : `for ${plan.periodDays} days`}</span>
      </div>
      <p className="pc-gst">{monthly ? "Excluding GST" : "Including GST"}</p>
      {monthly && <div className="pc-tags">
        <span className="pc-pill">{monthsText(plan.months)}</span>
        {saving > 0 && <span className="pc-save"><BadgePercent size={14} aria-hidden="true" />Save {rupees(saving)}{plan.months === 12 ? " a year" : ` over ${plan.months} months`}</span>}
      </div>}
      <div className="pc-divider" />
      <ul className="pc-features">
        {(plan.features || []).map(feature => <li key={feature}><span className="pc-check"><Check size={13} strokeWidth={3} aria-hidden="true" /></span>{feature}</li>)}
      </ul>
      <div className="pc-action"><PlanButton {...action} primary={featured || action.primary} /></div>
      {monthly && <p className="pc-billed">{rupees(plan.price, 2)} charged every {plan.months === 1 ? "month" : `${plan.months} months`}, including GST.</p>}
    </div>
  </article>;
}

export function PlanGrid({ plans, action, empty }) {
  if (!plans.length) return empty || null;
  const monthlyPrices = plans.filter(plan => plan.months === 1 && plan.monthlyPrice !== null && plan.monthlyPrice !== undefined).map(plan => Number(plan.monthlyPrice));
  const baseMonthly = monthlyPrices.length ? Math.max(...monthlyPrices) : 0;
  return <div className="pc-grid">
    {plans.map(plan => <PlanCard key={plan.id} plan={plan} action={action(plan)} baseMonthly={baseMonthly} />)}
  </div>;
}

export const pillButton = { borderRadius: 99, px: 4, py: 1.1, fontWeight: 700, fontSize: 15, bgcolor: ORANGE, color: "#fff", "&:hover": { bgcolor: "#C94B08" } };

/** "Have a coupon?" A code works once per account. */
export function CouponBox({ api, onApplied }) {
  const [code, setCode] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const apply = async event => {
    event.preventDefault();
    if (!code.trim()) { setError("Enter a coupon code."); return; }
    setBusy(true); setError("");
    try { onApplied?.(await api.coupon(code)); } catch (exc) { setError(exc.message); }
    setBusy(false);
  };
  return <Paper component="form" onSubmit={apply} aria-label="Coupon" sx={{ p: { xs: 2.5, sm: 3 }, borderRadius: "16px", maxWidth: 560, mx: "auto", width: "100%" }}>
    <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 1.5 }}>
      <Ticket size={20} color={ORANGE} aria-hidden="true" />
      <Typography variant="h2" component="h2" sx={{ fontSize: "1.1rem" }}>Have a coupon?</Typography>
    </Stack>
    <Stack direction={{ xs: "column", sm: "row" }} spacing={1.25}>
      <TextField label="Coupon code" value={code} onChange={event => setCode(event.target.value)} fullWidth inputProps={{ autoCapitalize: "characters", spellCheck: false }} />
      <Button type="submit" variant="contained" disabled={busy} sx={{ ...pillButton, flex: "none", minHeight: 52 }}>{busy ? "Applying…" : "Apply"}</Button>
    </Stack>
    {error && <Alert severity="error" role="alert" sx={{ mt: 1.5 }}>{error}</Alert>}
  </Paper>;
}
