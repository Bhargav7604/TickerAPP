import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { AlertTriangle, CheckCircle2, Copy, Pause, Play, ShieldAlert } from "lucide-react";
import "../traderDesk.css";
import { clockOf, dateOf, price, rupees } from "../traderData";
import { ENGLISH_ONLY, LANGUAGES, readLanguage, saveLanguage, translate } from "../i18n";
import { withArrow } from "../trend";
import { indexOn, useSwitches } from "../switches";
import { SentAlerts } from "./priceAlerts";
import { formatDate } from "../dates";

const TABS = [["plan", "Plan a trade"], ["trades", "My trades"], ["coach", "Coach"], ["alerts", "Alerts"], ["replay", "Replay"], ["expiry", "Expiry report"], ["money", "My limits"]];
const INDEXES = [["nifty", "NIFTY"], ["banknifty", "BANKNIFTY"], ["sensex", "SENSEX"], ["stock", "Stock F&O"]];
const EMOTIONS = [["calm", "Calm"], ["fear", "Fear"], ["greed", "Greed"], ["anger", "Angry"], ["revenge", "Winning back a loss"]];
const today = () => new Date().toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" });

function Note({ tone = "info", children }) {
  const Icon = tone === "danger" ? ShieldAlert : tone === "warning" ? AlertTriangle : CheckCircle2;
  return <p className={`desk-note is-${tone}`}><Icon size={17} aria-hidden="true" /><span>{children}</span></p>;
}

function CheckIn({ api, onDone }) {
  const [answers, setAnswers] = useState({ sleptWell: null, upset: null, chasingLoss: null });
  const questions = [["sleptWell", "Did you sleep well?"], ["upset", "Are you upset about anything?"], ["chasingLoss", "Are you trying to win back a loss?"]];
  const ready = Object.values(answers).every(value => value !== null);
  return <section className="desk-card desk-checkin" aria-label="Morning check-in">
    <h2>Before your first trade: three quick questions</h2>
    {questions.map(([key, text]) => <div key={key} className="desk-question"><span>{text}</span>
      <div role="group" aria-label={text}>{[[true, "Yes"], [false, "No"]].map(([value, label]) =>
        <button key={label} type="button" aria-pressed={answers[key] === value} className={answers[key] === value ? "active" : ""} onClick={() => setAnswers(old => ({ ...old, [key]: value }))}>{label}</button>)}</div>
    </div>)}
    <button type="button" className="desk-primary" disabled={!ready} onClick={async () => onDone(await api.checkin(answers))}>Save answers</button>
  </section>;
}

// D1: the true cost before the trade, in the order of the instructions. Save stays off until this is shown.
const points = value => `${Number(value.toFixed(2)).toLocaleString("en-IN")} point${value === 1 ? "" : "s"}`;
function TrueCost({ cost }) {
  return <section className="desk-card desk-cost" aria-label="True cost before the trade"><h2>True cost before the trade</h2>
    <ul className="desk-whatif">
      <li><span>Planned loss at stop</span><b className="desk-down">{rupees(cost.plannedLoss)}</b></li>
      <li><span>Estimated charges</span><b>{cost.charges == null ? "Not available" : rupees(cost.charges)}</b></li>
      <li><span>Total</span><b className="desk-down">{cost.total == null ? "Not available" : rupees(cost.total)}</b></li>
      <li><span>Points needed to cover charges</span><b>{cost.points == null ? "Not available" : points(cost.points)}</b></li>
      {cost.premiumAtRisk != null && <li><span>Full premium at risk</span><b className="desk-down">{rupees(cost.premiumAtRisk)} plus charges</b></li>}
    </ul>
    {cost.chargesNote && <p className="desk-muted">{cost.chargesNote}</p>}
    {cost.sellerNote && <Note tone="danger">{cost.sellerNote}</Note>}
    <p className="desk-muted desk-estimate">{cost.estimate}</p>
  </section>;
}

// D2: the lock message and the notice, as the instructions give them.
function LimitLock({ limit }) {
  if (!limit?.locked) return null;
  return <div className="desk-card is-danger" role="alert"><p><b>{limit.message}</b></p><p className="desk-muted">{limit.notice}</p></div>;
}

// A5: "Check against my rules" tests only the user's own limits. No verdict on the trade.
function Checklist({ checklist }) {
  return <div className="desk-checklist" aria-label="Check against my rules">
    <ul>{checklist.checks.map(check => <li key={check.name} className={check.ok === false ? "is-bad" : check.ok ? "is-ok" : ""}>
      <span className="desk-lamp" aria-hidden="true" /><b>{check.name}</b>
      <span>{check.text}{check.ok != null && ` ${check.ok ? "Within your limit." : "Over your limit."}`}</span></li>)}</ul>
  </div>;
}

function PlanTab({ api, overview, onSaved }) {
  // B12: the strike box starts at the current ATM strike of the chosen index.
  const atmOf = index => (overview.atmStrikes?.[index] ?? "") === "" ? "" : String(overview.atmStrikes[index]);
  const [form, setForm] = useState({ index: "nifty", instrument: "CE", side: "buy", lots: 1, expiry: "", strike: atmOf("nifty"), entry: "", stop: "", emotion: "calm", symbol: "", lotSize: "" });
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [saved, setSaved] = useState(null);
  const expiries = form.index === "stock" ? [] : overview.calendar[form.index] || [];
  const update = (key, value) => { setForm(old => ({ ...old, [key]: value })); setResult(null); setSaved(null); };
  const payload = () => ({
    ...(form.index === "stock" ? { symbol: form.symbol, lotSize: form.lotSize } : { index: form.index, expiry: form.expiry || expiries[0]?.date }),
    instrument: form.instrument, side: form.side, lots: form.lots, strike: form.instrument === "FUT" ? null : form.strike,
    entry: form.entry, stop: form.stop, emotion: form.emotion,
  });
  const check = async event => {
    event.preventDefault();
    try { setResult(await api.plan(payload())); setError(""); } catch (exc) { setError(exc.message); setResult(null); }
  };
  const save = async () => {
    try { setSaved(await api.addTrade(payload())); setError(""); onSaved(); } catch (exc) { setError(exc.message); }
  };
  // A2: practice money exists only while the server's practice switch is on.
  const practice = overview.practice && overview.profile.practiceMode;
  // A4: no suggested stop. Checking and saving wait for a stop the user typed.
  const ownStop = Number(form.stop) > 0;
  const switches = useSwitches();  // A1: SENSEX leaves the list while BSE is switched off
  const money = overview.practice ? (practice ? "practice money" : "real money") : "";
  const locked = Boolean(overview.dailyLimit?.locked);
  return <div className="desk-plan">
    <LimitLock limit={overview.dailyLimit} />
    <form className="desk-card desk-form" onSubmit={check} aria-label="Plan a trade">
      <label>Market<select value={form.index} onChange={event => { const index = event.target.value; update("index", index); update("strike", atmOf(index)); }}>{INDEXES.filter(([key]) => key === "stock" || key === form.index || indexOn(key, switches)).map(([key, label]) => <option key={key} value={key}>{label}</option>)}</select></label>
      {form.index === "stock" ? <>
        <label>Contract symbol<input value={form.symbol} onChange={event => update("symbol", event.target.value)} placeholder="e.g. RELIANCE26NOVFUT" /></label>
        <label>Lot size<input type="number" min="1" value={form.lotSize} onChange={event => update("lotSize", event.target.value)} placeholder="from your broker" /></label>
      </> : <label>Expiry<select value={form.expiry || expiries[0]?.date || ""} onChange={event => update("expiry", event.target.value)}>{expiries.map(item => <option key={item.date} value={item.date}>{item.label}</option>)}</select></label>}
      <label>Type<select value={form.instrument} onChange={event => update("instrument", event.target.value)}><option value="CE">Call option</option><option value="PE">Put option</option><option value="FUT">Futures</option></select></label>
      {form.instrument !== "FUT" && <label>Strike<input type="number" value={form.strike} onChange={event => update("strike", event.target.value)} placeholder="e.g. 22600" /></label>}
      <label>Buy or sell<select value={form.side} onChange={event => update("side", event.target.value)}><option value="buy">Buy</option><option value="sell">Sell</option></select></label>
      <label>Lots<input type="number" min="1" value={form.lots} onChange={event => update("lots", event.target.value)} /></label>
      <label>Price<input type="number" step="0.05" value={form.entry} onChange={event => update("entry", event.target.value)} placeholder="blank = latest price" /></label>
      <label>Exit if wrong (stop)<input type="number" step="0.05" min="0.05" required aria-label="Exit if wrong (stop)" value={form.stop} onChange={event => update("stop", event.target.value)}
        aria-describedby={ownStop ? undefined : "desk-own-stop"} />
        {!ownStop && <span id="desk-own-stop" className="desk-field-note">Enter your own stop price</span>}</label>
      <label>How do you feel?<select value={form.emotion} onChange={event => update("emotion", event.target.value)}>{EMOTIONS.map(([key, label]) => <option key={key} value={key}>{label}</option>)}</select></label>
      <button type="submit" className="desk-primary" disabled={!ownStop || locked}>Check against my rules</button>
    </form>
    {error && <p className="desk-error" role="alert">{error}</p>}
    {result && <div className="desk-result">
      {result.cost && <TrueCost cost={result.cost} />}
      <Checklist checklist={result.checklist} />
      <section className="desk-card"><h2>Money guard</h2>
        <p>{result.sizing.text}</p>
        {result.sizing.warning && <Note tone="danger">{result.sizing.warning}</Note>}
        <p className="desk-muted">Exit if wrong at <b>{price(result.sizing.stop)}</b> · price {price(result.trade.entry)}{money && ` · ${money}`}</p>
      </section>
      {result.breakEven && <section className="desk-card"><h2>Will this option make money?</h2><p>{result.breakEven.text}</p></section>}
      {result.sellerAlarm && <section className="desk-card is-danger"><h2>Option seller safety alarm</h2><p>{result.sellerAlarm.text}</p></section>}
      {result.timeLoss && <Note tone="warning">{result.timeLoss}</Note>}
      {result.stockExpiry && <Note tone="danger">{result.stockExpiry.text}</Note>}
      {result.whatIf.length > 0 && <section className="desk-card"><h2>What if</h2><ul className="desk-whatif">{result.whatIf.map(item =>
        <li key={item.label}><span>{item.label}</span><b className={item.pnl >= 0 ? "desk-up" : "desk-down"}>{withArrow(item.pnl, `${item.pnl >= 0 ? "+" : ""}${rupees(item.pnl)}`, 0)}</b></li>)}</ul></section>}
      <button type="button" className="desk-primary" onClick={save} disabled={!ownStop || !result.cost || locked}>Add to my trade list{money && ` (${money})`}</button>
      {saved && <Note>Saved to your trade list.{saved.warnings.length ? " The coach noted: " + saved.warnings.join(" ") : ""}</Note>}
    </div>}
  </div>;
}

function TradesTab({ api, overview, onChanged }) {
  const [exits, setExits] = useState({});
  const [lesson, setLesson] = useState(null);
  const [error, setError] = useState("");
  const close = async trade => {
    try {
      const result = await api.closeTrade(trade.id, exits[trade.id]);
      setLesson(result.lesson);
      setError("");
      onChanged();
    } catch (exc) { setError(exc.message); }
  };
  return <div>
    {error && <p className="desk-error" role="alert">{error}</p>}
    {lesson && <Note tone="warning">If you had followed the plan: {lesson.text}</Note>}
    <section className="desk-card"><h2>Open trades</h2>
      {!overview.openTrades.length && <p className="desk-muted">No open trades.</p>}
      {overview.openTrades.map(trade => <article key={trade.id} className="desk-trade">
        <header><b>{trade.symbol}</b><span>{trade.side} {trade.lots} lot{trade.lots !== 1 ? "s" : ""} at {price(trade.entry)}{trade.practice ? " · practice" : ""}</span></header>
        <p className="desk-muted">Stop {price(trade.stop)} · now {price(trade.current)}</p>
        {trade.protect && <Note>{trade.protect.text}</Note>}
        {trade.stockExpiry && <Note tone="danger">{trade.stockExpiry.text}</Note>}
        <div className="desk-close"><input type="number" step="0.05" aria-label={`Exit price for ${trade.symbol}`} placeholder="Exit price" value={exits[trade.id] || ""} onChange={event => setExits(old => ({ ...old, [trade.id]: event.target.value }))} />
          <button type="button" className="desk-secondary" disabled={!exits[trade.id]} onClick={() => close(trade)}>Close trade</button></div>
      </article>)}
    </section>
    <section className="desk-card"><h2>Closed trades</h2>
      <div className="desk-table-scroll"><table className="desk-table"><thead><tr><th>Date</th><th>Contract</th><th>Side</th><th>Lots</th><th>Entry</th><th>Exit</th><th>P&amp;L</th><th>Followed plan</th><th>Mood</th></tr></thead>
        <tbody>{overview.recentTrades.map(trade => <tr key={trade.id}><td>{dateOf(trade.openedAt)}</td><td>{trade.symbol}{trade.practice ? " (practice)" : ""}</td><td>{trade.side}</td><td>{trade.lots}</td>
          <td>{price(trade.entry)}</td><td>{price(trade.exit)}</td><td className={trade.pnl > 0 ? "desk-up" : trade.pnl < 0 ? "desk-down" : ""}>{rupees(trade.pnl)}</td>
          <td>{trade.followedPlan ? "✓" : "✗"}</td><td>{trade.emotion}</td></tr>)}</tbody></table></div>
      {!overview.recentTrades.length && <p className="desk-muted">Closed trades appear here.</p>}
    </section>
  </div>;
}

function CoachTab({ overview }) {
  const { licence, dangerTimes, emotionCost, lessons, coolingOff } = overview;
  return <div className="desk-grid">
    {licence && <section className="desk-card"><h2>Learner's licence</h2><p className="desk-big">{licence.name}</p><p>{licence.text}</p>
      <ol className="desk-levels">{["Learner", "Small", "Standard"].map((name, level) => <li key={name} className={level <= licence.level ? "is-done" : ""}>{name}</li>)}</ol></section>}
    <section className="desk-card"><h2>Your danger times</h2>
      {dangerTimes.now && <Note tone="danger">{dangerTimes.now}</Note>}
      {dangerTimes.times.length ? <ul>{dangerTimes.times.map(item => <li key={item.label}>{item.label}: lost {item.lossRate}% of {item.trades} trades ({rupees(item.lost)})</li>)}</ul>
        : <p className="desk-muted">Samatryx learns these from your trade list (needs at least 3 trades at the same time).</p>}</section>
    <section className="desk-card"><h2>What feelings cost you</h2><p>{emotionCost.text}</p></section>
    <section className="desk-card"><h2>If you had followed the plan</h2>
      <p className="desk-big">{rupees(lessons.totalSaved)}</p><p className="desk-muted">could have been saved on recent losing trades.</p>
      <ul>{lessons.lessons.map(item => <li key={item.tradeId}>{item.date} {item.symbol}: {item.text}</li>)}</ul></section>
    {coolingOff.active && <section className="desk-card is-danger"><h2>Cooling-off</h2><p>{coolingOff.text}</p><p className="desk-muted">{coolingOff.lesson}</p></section>}
    <section className="desk-card"><h2>This month (real money)</h2><p className={`desk-big ${overview.monthPnl >= 0 ? "desk-up" : "desk-down"}`}>{rupees(overview.monthPnl)}</p></section>
  </div>;
}

// A6: the alerts sent to this user (plain facts). No report card, accuracy or right/wrong marks.
function AlertsTab({ api }) {
  return <SentAlerts api={api} />;
}

function ReplayChart({ prices, cursor, alerts }) {
  if (prices.length < 2) return <p className="desk-muted">No price data for this day.</p>;
  const width = 640, height = 180, values = prices.map(point => point.price);
  const low = Math.min(...values), high = Math.max(...values), span = high - low || 1;
  const x = index => index / (prices.length - 1) * width;
  const y = value => height - (value - low) / span * (height - 16) - 8;
  const path = prices.map((point, index) => `${index ? "L" : "M"}${x(index).toFixed(1)},${y(point.price).toFixed(1)}`).join(" ");
  const at = Math.min(cursor, prices.length - 1);
  return <svg viewBox={`0 0 ${width} ${height}`} className="desk-replay-chart" role="img" aria-label="Price through the day">
    <path d={path} className="desk-replay-line" />
    {alerts.map(alert => {
      const index = prices.findIndex(point => point.time >= alert.time);
      return index >= 0 && index <= at ? <circle key={alert.id} cx={x(index)} cy={y(prices[index].price)} r="5" className={`desk-replay-alert is-${alert.outcome || "pending"}`} /> : null;
    })}
    <line x1={x(at)} x2={x(at)} y1="0" y2={height} className="desk-replay-cursor" />
    <circle cx={x(at)} cy={y(prices[at].price)} r="5" className="desk-replay-dot" />
  </svg>;
}

function ReplayTab({ api }) {
  const [data, setData] = useState(null);
  const [date, setDate] = useState("");
  const [index, setIndex] = useState("nifty");
  const [cursor, setCursor] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => {
    const abort = new AbortController();
    api.replay(date, abort.signal).then(result => { setData(result); setCursor(0); setPlaying(false); }).catch(exc => { if (!abort.signal.aborted) setError(exc.message); });
    return () => abort.abort();
  }, [api, date]);
  const prices = data?.indexes[index]?.prices || [];
  useEffect(() => {
    if (!playing) return undefined;
    const timer = setInterval(() => setCursor(value => { if (value >= prices.length - 1) { setPlaying(false); return value; } return value + 1; }), 400);
    return () => clearInterval(timer);
  }, [playing, prices.length]);
  if (error) return <p className="desk-error" role="alert">{error}</p>;
  if (!data) return <p role="status">Loading replay…</p>;
  const point = prices[Math.min(cursor, prices.length - 1)];
  const alerts = data.alerts.filter(alert => alert.index === index);
  const oi = data.indexes[index].oi.filter(item => point && item.time <= point.time).slice(-1)[0];
  return <section className="desk-card">
    <div className="desk-replay-controls">
      <label className="desk-inline">Day<select value={data.date} onChange={event => setDate(event.target.value)}>{data.days.map(day => <option key={day} value={day}>{day}</option>)}</select></label>
      <div role="group" aria-label="Index" className="desk-segments">{[["nifty", "NIFTY"], ["banknifty", "BANKNIFTY"], ["sensex", "SENSEX"]].map(([key, label]) =>
        <button key={key} type="button" aria-pressed={index === key} className={index === key ? "active" : ""} onClick={() => { setIndex(key); setCursor(0); }}>{label}</button>)}</div>
      <button type="button" className="desk-secondary" onClick={() => setPlaying(value => !value)} disabled={prices.length < 2}>{playing ? <Pause size={16} /> : <Play size={16} />}{playing ? "Pause" : "Play"}</button>
    </div>
    <ReplayChart prices={prices} cursor={cursor} alerts={alerts} />
    <input type="range" min="0" max={Math.max(prices.length - 1, 0)} value={cursor} onChange={event => { setCursor(Number(event.target.value)); setPlaying(false); }} aria-label="Replay time" className="desk-slider" />
    {point && <p className="desk-replay-now"><b>{clockOf(point.time)} IST</b> · futures {price(point.price)} · net lots {Math.round(point.netLots).toLocaleString("en-IN")}
      {oi && <> · put − call OI {withArrow(oi.diff, `${oi.diff > 0 ? "+" : ""}${Math.round(oi.diff).toLocaleString("en-IN")}`, 0)}</>}</p>}
    <ul className="desk-alerts">{alerts.filter(alert => point && alert.time <= point.time).map(alert => <li key={alert.id}>
      <span className="desk-time">{clockOf(alert.time)}</span><span className={`desk-chip is-${alert.strength}`}>{alert.strength}</span>
      <span className="desk-alert-text">{alert.message}</span><span className={`desk-chip is-${alert.outcome || "pending"}`}>{alert.outcome || "checking"}</span></li>)}</ul>
  </section>;
}

function ExpiryTab({ api, overview }) {
  const [index, setIndex] = useState("nifty");
  const [date, setDate] = useState(today);
  const [report, setReport] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => {
    api.expiryReport(index, date).then(result => { setReport(result); setError(""); }).catch(exc => setError(exc.message));
  }, [api, index, date]);
  return <section className="desk-card">
    <div className="desk-replay-controls">
      <div role="group" aria-label="Index" className="desk-segments">{[["nifty", "NIFTY"], ["banknifty", "BANKNIFTY"], ["sensex", "SENSEX"]].map(([key, label]) =>
        <button key={key} type="button" aria-pressed={index === key} className={index === key ? "active" : ""} onClick={() => setIndex(key)}>{label}</button>)}</div>
      <label className="desk-inline">Expiry day<input type="date" value={date} onChange={event => setDate(event.target.value)} /></label>
    </div>
    {error && <p className="desk-error">{error}</p>}
    {/* B6: before the official close the report is locked; no closing price is shown. */}
    {report?.locked && <p className="desk-muted" role="status">{report.text}</p>}
    {report && !report.locked && <div className="desk-grid">
      <div className="desk-card"><h2>What happened</h2><p>{report.market?.text || "No market data recorded for this day."}</p></div>
      <div className="desk-card"><h2>Alerts</h2><p>{report.alerts.text}</p></div>
      <div className="desk-card"><h2>You</h2><p>{report.you.text}</p></div>
    </div>}
    <p className="desk-muted">Next expiries: {(overview.calendar[index] || []).map(item => item.label).join(", ")}</p>
  </section>;
}

function MoneyTab({ api, overview, onSaved, lang, setLang }) {
  const profile = overview.profile;
  const limit = overview.dailyLimit || {};
  const [form, setForm] = useState({ capital: profile.capital || "", riskPct: profile.riskPct, monthlyLossLimit: profile.monthlyLossLimit || "",
    brokerage: profile.brokerage ?? 20, telegramChatId: "" });
  const [limits, setLimits] = useState({ dailyLossLimit: limit.lossLimit || "", dailyTradeLimit: limit.tradeLimit || "" });
  const [limitMessage, setLimitMessage] = useState("");
  const saveLimits = async () => {
    try {
      const reply = await api.saveProfile({ dailyLossLimit: limits.dailyLossLimit || 0, dailyTradeLimit: limits.dailyTradeLimit || 0 });
      setLimitMessage(reply.looserLater ? `Saved. A looser limit starts on ${formatDate(reply.dailyLimit.pending.from)}.` : "Saved.");
      onSaved();
    } catch (exc) { setLimitMessage(exc.message); }
  };
  const [message, setMessage] = useState("");
  const save = async extra => {
    try { await api.saveProfile({ ...form, ...extra }); setMessage("Saved."); onSaved(); } catch (exc) { setMessage(exc.message); }
  };
  const link = profile.mentorLink ? `${window.location.origin}/#mentor/${profile.mentorLink}` : "";
  return <div className="desk-grid">
    <section className="desk-card"><h2>Money guard</h2>
      <label>Trading money (₹)<input type="number" min="0" value={form.capital} onChange={event => setForm(old => ({ ...old, capital: event.target.value }))} /></label>
      <label>Risk per trade (% of money, max 5)<input type="number" min="0.1" max="5" step="0.1" value={form.riskPct} onChange={event => setForm(old => ({ ...old, riskPct: event.target.value }))} /></label>
      <label>Monthly loss limit (₹)<input type="number" min="0" value={form.monthlyLossLimit} onChange={event => setForm(old => ({ ...old, monthlyLossLimit: event.target.value }))} /></label>
      <label>Brokerage per order (₹)<input type="number" min="0" step="0.01" value={form.brokerage} onChange={event => setForm(old => ({ ...old, brokerage: event.target.value }))} /></label>
      <button type="button" className="desk-primary" onClick={() => save({})}>Save</button>
      {message && <p className="desk-muted" role="status">{message}</p>}
    </section>
    <section className="desk-card" aria-label="My daily limit"><h2>My daily limit</h2>
      <label>Maximum loss in one day (₹)<input type="number" min="0" value={limits.dailyLossLimit} onChange={event => setLimits(old => ({ ...old, dailyLossLimit: event.target.value }))} /></label>
      <label>Maximum trades in one day<input type="number" min="0" step="1" value={limits.dailyTradeLimit} onChange={event => setLimits(old => ({ ...old, dailyTradeLimit: event.target.value }))} /></label>
      <p className="desk-muted">Today: {rupees(limit.lossToday ?? 0)} lost after charges{limit.lossLimit ? ` of ${rupees(limit.lossLimit)}` : ""} · {limit.tradesToday ?? 0}{limit.tradeLimit ? ` of ${limit.tradeLimit}` : ""} trades</p>
      {limit.pending && <p className="desk-muted">From {formatDate(limit.pending.from)}: {[limit.pending.lossLimit != null && `maximum loss ${limit.pending.lossLimit ? rupees(limit.pending.lossLimit) : "none"}`, limit.pending.tradeLimit != null && `maximum trades ${limit.pending.tradeLimit || "none"}`].filter(Boolean).join(", ")}.</p>}
      <button type="button" className="desk-primary" onClick={saveLimits}>Save</button>
      {limitMessage && <p className="desk-muted" role="status">{limitMessage}</p>}
      <LimitLock limit={limit} />
      <p className="desk-muted">{limit.notice}</p>
    </section>
    {overview.practice && <section className="desk-card"><h2>Practice money</h2>
      <p className="desk-big">{rupees(profile.practiceBalance)}</p>
      <p className="desk-muted">Same screens and alerts, with pretend money. {profile.practiceMode ? "You are using practice money." : "You are using real money."}</p>
      <div className="desk-row">
        <button type="button" className="desk-secondary" onClick={() => save({ practiceMode: !profile.practiceMode })}>{profile.practiceMode ? "Switch to real money" : "Switch to practice money"}</button>
        <button type="button" className="desk-secondary" onClick={() => save({ resetPractice: true })}>Reset to ₹1,00,000</button>
      </div>
    </section>}
    {!ENGLISH_ONLY && <section className="desk-card"><h2>Language</h2>
      <div role="group" aria-label="Language" className="desk-segments">{LANGUAGES.map(([key, label]) =>
        <button key={key} type="button" aria-pressed={lang === key} className={lang === key ? "active" : ""} onClick={() => { setLang(key); saveLanguage(key); save({ language: key }); }}>{label}</button>)}</div>
    </section>}
    <section className="desk-card"><h2>Alerts on Telegram</h2>
      <p className="desk-muted">{profile.telegramLinked ? "Telegram is linked." : "Open our alert bot in Telegram, send /start, then paste your chat ID here."}</p>
      <label>Telegram chat ID<input value={form.telegramChatId} onChange={event => setForm(old => ({ ...old, telegramChatId: event.target.value }))} placeholder="e.g. 123456789" /></label>
      <button type="button" className="desk-secondary" onClick={() => save({ telegramChatId: form.telegramChatId })}>Link Telegram</button>
    </section>
    <section className="desk-card"><h2>Share with your mentor</h2>
      <p className="desk-muted">Your mentor sees your trade list, discipline and lessons (read-only). Turn the link off any time.</p>
      {link ? <>
        <div className="desk-row"><input readOnly value={link} aria-label="Mentor link" /><button type="button" className="desk-secondary" onClick={() => navigator.clipboard?.writeText(link)}><Copy size={15} />Copy</button></div>
        <button type="button" className="desk-secondary" onClick={async () => { await api.mentorLink(true); onSaved(); }}>Turn off link</button>
      </> : <button type="button" className="desk-primary" onClick={async () => { await api.mentorLink(false); onSaved(); }}>Create mentor link</button>}
    </section>
  </div>;
}

function TraderDesk({ api }) {
  const [tab, setTab] = useState("plan");
  const [overview, setOverview] = useState(null);
  const [error, setError] = useState("");
  const [lang, setLang] = useState(readLanguage);
  const abort = useRef(null);
  const load = useCallback(async () => {
    abort.current?.abort();
    abort.current = new AbortController();
    try { setOverview(await api.overview(abort.current.signal)); setError(""); } catch (exc) { if (!abort.current.signal.aborted) setError(exc.message); }
  }, [api]);
  useEffect(() => { load(); const timer = setInterval(load, 60000); return () => { clearInterval(timer); abort.current?.abort(); }; }, [load]);
  const body = useMemo(() => {
    if (!overview) return null;
    if (tab === "plan") return <PlanTab api={api} overview={overview} onSaved={load} />;
    if (tab === "trades") return <TradesTab api={api} overview={overview} onChanged={load} />;
    if (tab === "coach") return <CoachTab overview={overview} />;
    if (tab === "alerts") return <AlertsTab api={api} />;
    if (tab === "replay" && overview.practice) return <ReplayTab api={api} />;
    if (tab === "expiry") return <ExpiryTab api={api} overview={overview} />;
    return <MoneyTab api={api} overview={overview} onSaved={load} lang={lang} setLang={setLang} />;
  }, [api, overview, tab, load, lang]);
  return <main className="desk-page">
    <header className="desk-head page-sticky-head">
      <div><h1>My trading</h1><span>Protect your money first.</span></div>
      {overview?.practice && <div className="desk-badges">
        <span className={`desk-mode ${overview.profile.practiceMode ? "is-practice" : "is-real"}`}>{overview.profile.practiceMode ? `Practice money · ${rupees(overview.profile.practiceBalance)}` : "Real money"}</span>
        {overview.licence && <span className="desk-mode">Licence: {overview.licence.name}</span>}
      </div>}
    </header>
    {error && <p className="desk-error" role="alert">{error}</p>}
    {overview?.coolingOff.active && <Note tone="danger">{overview.coolingOff.text}</Note>}
    {overview?.dangerTimes.now && <Note tone="danger">{overview.dangerTimes.now}</Note>}
    {overview && !overview.checkin.done && <CheckIn api={api} onDone={load} />}
    {overview && overview.checkin.done && !overview.checkin.ok && <Note tone="warning">{overview.checkin.text}</Note>}
    <nav className="desk-tabs" aria-label="My trading sections" role="tablist">
      {TABS.filter(([key]) => key !== "replay" || overview?.practice).map(([key, label]) => <button key={key} type="button" role="tab" aria-selected={tab === key} className={tab === key ? "active" : ""} onClick={() => setTab(key)}>{label}</button>)}
    </nav>
    {!overview && !error && <p role="status">Loading your trading desk…</p>}
    {body}
    {overview && <p className="desk-disclaimer">{translate(overview.disclaimer, lang)}</p>}
  </main>;
}

// Live index prices re-render the app every second; this page only changes with its own props.
export default React.memo(TraderDesk);
