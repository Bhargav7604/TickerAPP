import React, { useCallback, useEffect, useRef, useState } from "react";
import { ArrowRight, Bell, ChartCandlestick, ChevronLeft, ChevronRight, Gauge, Layers, MessageCircle, Phone, ShieldCheck, Sparkles, Users } from "lucide-react";
import logoOnDark from "../assets/brand/samatryx_horizontal_colour-on-dark.svg";
import { NavyArea } from "../theme";
import { LegalFooter } from "./legal";
import { PlanGrid } from "./pricing";
import { CONTACT_PHONE } from "../legalText";
import LANDING_FAQ from "../content/landingFaq.json";
import "./landing.css";

// 21 Dec 2026: the page visitors see before signing in. A 3D hero with a live-looking (drawn, not real) chart, motion
// posters, what the terminal does, how joining works and the plans from admin. Wording follows A5: it describes the
// market and never tells anyone to buy or sell.

const reducedMotion = () => typeof window.matchMedia === "function" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const isTestBrowser = () => typeof navigator !== "undefined" && /jsdom/i.test(navigator.userAgent);
const scrollToId = id => document.getElementById(id)?.scrollIntoView({ behavior: reducedMotion() ? "auto" : "smooth", block: "start" });

const words = (text, className, start = 0) => text.split(" ").map((word, index) => <React.Fragment key={`${word}${index}`}>
  <span className={className} style={{ "--i": start + index }}>{word}</span>{" "}
</React.Fragment>);

/** Seeded so the drawing looks the same on every visit. */
function seeded(seed) {
  let value = seed;
  return () => { value = (value * 16807) % 2147483647; return (value - 1) / 2147483646; };
}

function makeCandle(random, open) {
  const close = open + (random() - 0.47) * 36;
  return { open, close, high: Math.max(open, close) + random() * 16, low: Math.min(open, close) - random() * 16 };
}

/** The hero chart: candles drawn on a canvas, a new one every second, the last one moving like a live candle. */
function HeroChart() {
  const ref = useRef(null);
  useEffect(() => {
    const canvas = ref.current;
    if (!canvas || isTestBrowser()) return undefined;
    const context = canvas.getContext("2d");
    if (!context) return undefined;
    const random = seeded(26105);
    let candles = [];
    let price = 26050;
    for (let index = 0; index < 46; index += 1) { const candle = makeCandle(random, price); candles.push(candle); price = candle.close; }
    let frame = 0;
    let last = 0;
    let width = 0;
    let height = 0;
    const fit = () => {
      const ratio = window.devicePixelRatio || 1;
      width = canvas.clientWidth; height = canvas.clientHeight;
      canvas.width = Math.round(width * ratio); canvas.height = Math.round(height * ratio);
      context.setTransform(ratio, 0, 0, ratio, 0, 0);
    };
    const draw = () => {
      if (!width || !height) return;
      context.clearRect(0, 0, width, height);
      const low = Math.min(...candles.map(candle => candle.low));
      const high = Math.max(...candles.map(candle => candle.high));
      const pad = (high - low) * 0.12;
      const y = value => height - 10 - ((value - (low - pad)) / ((high + pad) - (low - pad))) * (height - 20);
      context.strokeStyle = "rgba(242, 245, 250, 0.06)";
      context.lineWidth = 1;
      for (let row = 1; row < 5; row += 1) { context.beginPath(); context.moveTo(0, (height / 5) * row); context.lineTo(width, (height / 5) * row); context.stroke(); }
      const step = width / candles.length;
      const body = Math.max(3, step * 0.56);
      let average = candles[0].close;
      const line = [];
      candles.forEach((candle, index) => {
        const x = index * step + step / 2;
        const rising = candle.close >= candle.open;
        context.strokeStyle = rising ? "#2BD99B" : "#E5526B";
        context.fillStyle = rising ? "#2BD99B" : "#E5526B";
        context.beginPath(); context.moveTo(x, y(candle.high)); context.lineTo(x, y(candle.low)); context.stroke();
        const top = y(Math.max(candle.open, candle.close));
        context.fillRect(x - body / 2, top, body, Math.max(1.5, y(Math.min(candle.open, candle.close)) - top));
        average = average + (candle.close - average) * 0.16;
        line.push([x, y(average)]);
      });
      context.strokeStyle = "#E8590C";
      context.lineWidth = 2;
      context.beginPath();
      line.forEach(([x, value], index) => (index ? context.lineTo(x, value) : context.moveTo(x, value)));
      context.stroke();
      const lastCandle = candles[candles.length - 1];
      const lastY = y(lastCandle.close);
      context.setLineDash([4, 4]);
      context.strokeStyle = "rgba(242, 245, 250, 0.35)";
      context.lineWidth = 1;
      context.beginPath(); context.moveTo(0, lastY); context.lineTo(width, lastY); context.stroke();
      context.setLineDash([]);
    };
    const tick = time => {
      frame = requestAnimationFrame(tick);
      const current = candles[candles.length - 1];
      const next = current.close + (Math.sin(time / 260) + (Math.sin(time / 97) * 0.6)) * 0.9;
      candles[candles.length - 1] = { ...current, close: next, high: Math.max(current.high, next), low: Math.min(current.low, next) };
      if (time - last > 1000) {
        last = time;
        candles = [...candles.slice(1), makeCandle(random, candles[candles.length - 1].close)];
      }
      draw();
    };
    fit();
    draw();
    const resize = () => { fit(); draw(); };
    window.addEventListener("resize", resize);
    if (!reducedMotion()) frame = requestAnimationFrame(tick);
    return () => { cancelAnimationFrame(frame); window.removeEventListener("resize", resize); };
  }, []);
  return <canvas ref={ref} className="lp-canvas" aria-hidden="true" />;
}

const CELLS = Array.from({ length: 14 * 10 }, (_, index) => index);
const GLOWING = new Set([3, 17, 22, 38, 41, 56, 63, 77, 85, 96, 104, 112, 123, 131]);

function Cube({ tone, small }) {
  return <div className={`lp-cube lp-cube-${tone}${small ? " lp-cube-sm" : ""}`} aria-hidden="true">
    <span /><span /><span /><span /><span /><span />
  </div>;
}

/** The 3D scene: the terminal tilted in space, cards and cubes floating at different depths, following the pointer. */
function HeroStage() {
  const scene = useRef(null);
  const move = event => {
    if (reducedMotion() || !scene.current) return;
    const box = event.currentTarget.getBoundingClientRect();
    const x = (event.clientX - box.left) / box.width - 0.5;
    const y = (event.clientY - box.top) / box.height - 0.5;
    scene.current.style.setProperty("--ry", `${-16 + x * 16}deg`);
    scene.current.style.setProperty("--rx", `${9 - y * 10}deg`);
  };
  const leave = () => { scene.current?.style.removeProperty("--ry"); scene.current?.style.removeProperty("--rx"); };
  return <div className="lp-stage" onPointerMove={move} onPointerLeave={leave} role="img"
    aria-label="Samatryx Terminal: a live chart with the market summary, NIFTY price and put–call ratio">
    <svg className="lp-cells" viewBox="0 0 700 500" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
      {CELLS.map(index => <rect key={index} x={(index % 14) * 50 + 4} y={Math.floor(index / 14) * 50 + 4} width="42" height="42" rx="9"
        className={GLOWING.has(index) ? "lp-glow" : undefined} style={GLOWING.has(index) ? { animationDelay: `${(index % 7) * 0.7}s` } : undefined} />)}
    </svg>
    <div className="lp-scene" ref={scene}>
      <div className="lp-terminal">
        <div className="lp-term-head"><i /><i /><i /><strong>NIFTY · 1 minute</strong><span className="lp-tag">Illustration</span></div>
        <HeroChart />
        <div className="lp-term-foot">
          <div>NIFTY<b>26,105.90</b></div>
          <div>PCR (all strikes)<b>1.08</b></div>
          <div>Session<b>Main</b></div>
        </div>
      </div>
      <div className="lp-z lp-z-a"><div className="lp-float"><small>Market lights</small><span className="lp-chip">Signals mostly agree</span></div></div>
      <div className="lp-z lp-z-b"><div className="lp-float"><small>Price alert</small><span className="lp-mono">NIFTY crossed yesterday's high</span></div></div>
      <div className="lp-z lp-z-c"><div className="lp-float"><small>Index stocks</small><span className="lp-mono"><span className="lp-green">32 up</span> · 17 down · 1 unchanged</span></div></div>
      <div className="lp-z lp-z-cube1"><Cube tone="orange" /></div>
      <div className="lp-z lp-z-cube2"><Cube tone="green" small /></div>
    </div>
  </div>;
}

const POSTERS = [
  { pill: "Market lights", title: "The whole market in one glance.", text: "Thirteen checks on price, open interest and breadth, shown as one picture you can read in seconds.",
    visual: <div className="lp-lights"><i className="on-g" /><i className="on-g" /><i className="on-g" /><i /><b>Signals mostly agree</b></div> },
  { pill: "Session phases", title: "Know which part of the day it is.", text: "Every screen keeps the session in view, so the time of day is never a surprise.",
    visual: <div className="lp-times"><div><b>09:15</b>Market opens</div><div><b>09:30</b>Main session</div><div><b>14:45</b>Last 45 minutes: fast price moves are common</div></div> },
  { pill: "One price", title: "The same spot price on every page.", text: "One shared price store feeds the option chain, straddles and index pages, each with its time.",
    visual: <div><div className="lp-strike">NIFTY FUT DEC 26,180.00</div><div className="lp-hl lp-mono">NIFTY 26,105.90 · 10:42:05 IST</div><p>Spot is the index. Futures are labelled as futures.</p></div> },
  { pill: "Risk notice", title: "Trading is risky. We say it plainly.", text: "SEBI's studies found that about nine in ten individual F&O traders lost money. Samatryx describes the market; it gives no tips.",
    visual: <div className="lp-dots" aria-label="Nine in ten dots coloured to show traders who lost money">{Array.from({ length: 20 }, (_, index) => <i key={index} className={index % 10 === 9 ? "keep" : undefined} />)}</div> },
  { pill: "Community", title: "Learn alongside other traders.", text: "Join the Samatryx WhatsApp community for product updates, new features and help when you need it.",
    visual: <div className="lp-quote">Updates, help and new features, first.<cite>Samatryx community on WhatsApp</cite></div> },
];

/** Motion posters as a 3D cover flow: the front poster plays its animation, the others wait to the sides. */
function Posters() {
  const [active, setActive] = useState(0);
  const [paused, setPaused] = useState(false);
  const count = POSTERS.length;
  const go = useCallback(step => setActive(old => (old + step + count) % count), [count]);
  useEffect(() => {
    if (paused || reducedMotion() || isTestBrowser()) return undefined;
    const timer = setInterval(() => go(1), 5200);
    return () => clearInterval(timer);
  }, [paused, go]);
  return <div onMouseEnter={() => setPaused(true)} onMouseLeave={() => setPaused(false)} onFocus={() => setPaused(true)} onBlur={() => setPaused(false)}>
    <div className="lp-cover" role="group" aria-roledescription="carousel" aria-label="Samatryx posters">
      {POSTERS.map((poster, index) => {
        let offset = index - active;
        if (offset > count / 2) offset -= count;
        if (offset < -count / 2) offset += count;
        const distance = Math.abs(offset);
        const style = {
          transform: `translateX(${offset * 62}%) translateZ(${-distance * 170}px) rotateY(${offset * -28}deg)`,
          zIndex: 10 - distance, opacity: distance > 2 ? 0 : 1, filter: distance ? `brightness(${1 - distance * 0.22})` : "none",
          pointerEvents: distance > 2 ? "none" : "auto",
        };
        return <button type="button" key={poster.title} className={`lp-poster${offset === 0 ? " is-active" : ""}`} style={style}
          aria-label={`${poster.pill}: ${poster.title}`} aria-current={offset === 0 ? "true" : undefined} tabIndex={distance > 2 ? -1 : 0}
          onClick={() => setActive(index)}>
          <span className="lp-poster-top"><img src={logoOnDark} alt="" /><span className="lp-pill">{poster.pill}</span></span>
          <h3 key={offset === 0 ? `on-${active}` : "off"}>{words(poster.title, "lp-pw")}</h3>
          <p>{poster.text}</p>
          <span className="lp-poster-visual" key={offset === 0 ? `v-${active}` : "v-off"}>{poster.visual}</span>
          <span className="lp-poster-foot"><span>samatryx.trade</span><span>Market data · not advice</span></span>
        </button>;
      })}
    </div>
    <div className="lp-cover-nav">
      <button type="button" className="lp-round" aria-label="Previous poster" onClick={() => go(-1)}><ChevronLeft size={20} /></button>
      {POSTERS.map((poster, index) => <button type="button" key={poster.title} className="lp-cover-dot" aria-label={`Show poster ${index + 1}: ${poster.pill}`}
        aria-current={index === active ? "true" : undefined} onClick={() => setActive(index)} />)}
      <button type="button" className="lp-round" aria-label="Next poster" onClick={() => go(1)}><ChevronRight size={20} /></button>
    </div>
  </div>;
}

const FEATURES = [
  [Gauge, "Market lights", "Index trend, breadth, futures positions and session phase, combined into one plain-words summary."],
  [Layers, "Option chain and open interest", "Live open interest by strike, recorded every 3 minutes, with the put–call ratio for the expiry you pick."],
  [ChartCandlestick, "Live charts with tools", "Candles from 1 minute to 1 day, moving averages, Bollinger Bands, RSI and VWAP, full screen on any chart."],
  [Sparkles, "Money flow", "See which sectors and stocks are rising or falling together, with every member shown by name."],
  [Bell, "Price alerts", "Your own price and straddle levels, sent the same way to the app, Telegram and email."],
  [ShieldCheck, "Your rules, your stop", "Plan a trade against your own limits. You always type your own stop; nothing is suggested to you."],
];

const STEPS = [
  ["01", "Sign up", "Your name, email, mobile and what you trade. We send a six-digit code to confirm your email."],
  ["02", "Choose a plan", "Pick a monthly plan, or enter a coupon code if you have one."],
  ["03", "Join the community", "Coupon members join the Samatryx WhatsApp community in one tap."],
  ["04", "Open the terminal", "Everything is ready: live data, charts and alerts on the web and your phone."],
];

const MARQUEE = ["NIFTY", "BANKNIFTY", "SENSEX", "Option chain", "Straddles", "Money flow", "Index stocks", "Live charts", "Price alerts", "Session phases", "Put–call ratio", "VWAP"];


/* ---------- animated counters ---------- */
function CountUp({ to, suffix = "" }) {
  const ref = useRef(null);
  const [shown, setShown] = useState(to);
  useEffect(() => {
    const node = ref.current;
    if (!node || typeof IntersectionObserver !== "function" || reducedMotion()) return undefined;
    let frame = 0;
    setShown(0);
    const observer = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) return;
      observer.disconnect();
      const start = performance.now();
      const step = time => {
        const progress = Math.min(1, (time - start) / 1300);
        setShown(Math.round(to * (1 - (1 - progress) ** 3)));
        if (progress < 1) frame = requestAnimationFrame(step);
      };
      frame = requestAnimationFrame(step);
    }, { threshold: 0.5 });
    observer.observe(node);
    return () => { observer.disconnect(); cancelAnimationFrame(frame); };
  }, [to]);
  return <span ref={ref}><span aria-hidden="true">{shown}{suffix}</span><span className="lp-sr">{to}{suffix}</span></span>;
}

const STATS = [[3, "", "indices: NIFTY, BANKNIFTY, SENSEX"], [13, "", "checks on every stock in the scanner"], [8, "", "candle sizes, 1 minute to 1 day"], [3, " min", "between open interest updates"]];

/** Cards that lean towards the pointer, with a soft light where it points. */
const tilt = (strength = 8) => ({
  onPointerMove: event => {
    if (reducedMotion()) return;
    const box = event.currentTarget.getBoundingClientRect();
    const x = (event.clientX - box.left) / box.width;
    const y = (event.clientY - box.top) / box.height;
    event.currentTarget.style.setProperty("--ry", `${(x - 0.5) * strength}deg`);
    event.currentTarget.style.setProperty("--rx", `${(0.5 - y) * strength}deg`);
    event.currentTarget.style.setProperty("--mx", `${x * 100}%`);
    event.currentTarget.style.setProperty("--my", `${y * 100}%`);
  },
  onPointerLeave: event => { event.currentTarget.style.removeProperty("--ry"); event.currentTarget.style.removeProperty("--rx"); },
});

/* ---------- "How to use Samatryx": a 3D presentation, one slide per tool ---------- */
function MockDashboard() {
  return <div className="mk mk-dash">
    <div className="mk-panel mk-gauge-box">
      <small>Market mood</small>
      <svg viewBox="0 0 120 70" className="mk-gauge" aria-hidden="true">
        <path d="M10 62 A50 50 0 0 1 110 62" className="mk-arc" />
        <path d="M10 62 A50 50 0 0 1 110 62" className="mk-arc-fill" />
        <line x1="60" y1="62" x2="60" y2="22" className="mk-needle" />
        <circle cx="60" cy="62" r="5" fill="#F2F5FA" />
      </svg>
      <b>Neutral / range</b>
    </div>
    <div className="mk-panel">
      <small>Sector heatmap</small>
      <div className="mk-heat">{["+1.2", "+0.8", "−0.4", "+2.1", "−1.1", "+0.3", "+0.9", "−0.2", "+1.6"].map((value, index) =>
        <i key={index} className={value.startsWith("−") ? "dn" : "up"} style={{ "--i": index }}>{value}%</i>)}</div>
    </div>
  </div>;
}

function MockIndices() {
  const levels = [["R3", 26310], ["R2", 26220], ["R1", 26140], ["P", 26017], ["S1", 25935], ["S2", 25860], ["S3", 25770]];
  return <div className="mk mk-idx">
    <div className="mk-panel mk-light-box">
      <small>NIFTY · market light</small>
      <div className="mk-light"><i /><i /><i className="on" /></div>
      <b className="lp-green">Signals mostly agree</b>
      <span className="mk-spot lp-mono">NIFTY 26,105.90</span>
      <span className="mk-fut lp-mono">NIFTY FUT DEC 26,180.00</span>
    </div>
    <div className="mk-panel mk-ladder">
      <small>Daily levels</small>
      {levels.map(([name, value], index) => <div key={name} className={`mk-lvl${name === "P" ? " p" : ""}`} style={{ "--i": index }}><span>{name}</span><span className="lp-mono">{value.toLocaleString("en-IN")}</span></div>)}
      <div className="mk-marker"><span>Between S1 and R1</span></div>
    </div>
  </div>;
}

function MockOptions() {
  const rows = [[25900, 38, 82], [25950, 46, 64], [26000, 72, 95], [26050, 58, 51], [26100, 88, 40], [26150, 64, 28], [26200, 96, 22]];
  return <div className="mk mk-oi">
    <div className="mk-panel">
      <small>Open interest by strike · NIFTY 29 Dec</small>
      <div className="mk-oi-rows">{rows.map(([strike, call, put], index) => <div key={strike} className="mk-oi-row" style={{ "--i": index }}>
        <span className="mk-bar call" style={{ "--w": `${call}%` }} /><b className="lp-mono">{strike}</b><span className="mk-bar put" style={{ "--w": `${put}%` }} />
      </div>)}</div>
      <div className="mk-legend"><span><i className="call" />Call OI</span><span><i className="put" />Put OI</span><span className="lp-mono">PCR 1.08 · 10:42 IST</span></div>
    </div>
  </div>;
}

function MockStraddle() {
  return <div className="mk mk-str">
    <div className="mk-panel">
      <small>NIFTY 26100 straddle · call + put premium</small>
      <svg viewBox="0 0 300 140" className="mk-line-chart" aria-hidden="true">
        {[28, 56, 84, 112].map(y => <line key={y} x1="0" x2="300" y1={y} y2={y} className="mk-grid" />)}
        <line x1="0" x2="300" y1="58" y2="58" className="mk-alert-line" />
        <polyline className="mk-draw" points="0,30 25,36 50,44 75,40 100,52 125,57 150,66 175,62 200,74 225,80 250,77 275,88 300,94" />
      </svg>
      <div className="mk-chip-row"><span className="mk-chip on">Alert at 182.50</span><span className="mk-chip">Crossed 11:05 IST</span></div>
    </div>
  </div>;
}

function MockScanner() {
  const stocks = [["RELIANCE", 12, "Energy"], ["HDFCBANK", 11, "Financial services"], ["INFY", 12, "IT"], ["LT", 10, "Construction"]];
  return <div className="mk mk-scan">
    <div className="mk-panel">
      <small>Scanner · Up</small>
      {stocks.map(([name, count, sector], row) => <div key={name} className="mk-scan-row">
        <b>{name}</b>
        <span className="mk-dots">{Array.from({ length: 13 }, (_, index) => <i key={index} className={index < count ? "on" : undefined} style={{ "--i": row * 3 + index }} />)}</span>
        <span className="mk-count">{count} of 13 checks up</span>
        <span className="mk-sector">{sector}</span>
      </div>)}
    </div>
  </div>;
}

function MockCharts() {
  const candles = [[60, 78, 52, 84], [78, 70, 64, 86], [70, 88, 66, 92], [88, 84, 78, 96], [84, 100, 80, 104], [100, 94, 88, 106], [94, 110, 90, 114], [110, 104, 98, 116], [104, 120, 100, 124], [120, 126, 114, 132]];
  const y = value => 140 - value;
  return <div className="mk mk-chart">
    <div className="mk-panel">
      <div className="mk-toolbar">{["1m", "5m", "15m", "1h", "1D"].map(size => <span key={size} className={size === "15m" ? "on" : undefined}>{size}</span>)}<span className="mk-tool">SMA 20</span><span className="mk-tool">RSI</span><span className="mk-tool">VWAP</span></div>
      <svg viewBox="0 0 300 130" className="mk-candles" aria-hidden="true">
        <line x1="0" x2="300" y1={y(92)} y2={y(92)} className="mk-hline" />
        {candles.map(([open, close, low, high], index) => {
          const x = 18 + index * 28;
          const rising = close >= open;
          return <g key={index} className={rising ? "up" : "dn"} style={{ "--i": index }}>
            <line x1={x} x2={x} y1={y(high)} y2={y(low)} />
            <rect x={x - 7} width="14" y={y(Math.max(open, close))} height={Math.max(3, Math.abs(close - open))} rx="2" />
          </g>;
        })}
        <polyline className="mk-draw mk-sma" points={candles.map(([, close], index) => `${18 + index * 28},${y(close - 6)}`).join(" ")} />
      </svg>
    </div>
  </div>;
}

function MockAlerts() {
  return <div className="mk mk-alerts">
    <div className="mk-panel">
      <small>My rules</small>
      <div className="mk-rule"><span>Risk per trade</span><b className="lp-mono">1%</b><i style={{ "--w": "34%" }} /></div>
      <div className="mk-rule"><span>Monthly loss limit</span><b className="lp-mono">₹15,000</b><i style={{ "--w": "58%" }} /></div>
    </div>
    <div className="mk-notes">
      <div className="mk-note" style={{ "--i": 0 }}><b>Price alert · App · Telegram · Email</b>NIFTY spot crossed yesterday's high of 26,100. Price 26,104 at 10:42 IST.</div>
      <div className="mk-note" style={{ "--i": 1 }}><b>Price alert</b>BANKNIFTY spot crossed your level of 59,500. Price 59,512 at 11:18 IST.</div>
    </div>
  </div>;
}

export const TOUR = [
  { page: "Dashboard", title: "Start with the whole market", shows: "Market mood, global cues and sector heatmaps on one screen.", Mock: MockDashboard,
    steps: ["Open Dashboard once the market opens at 09:15 IST.", "Read Market mood: breadth, VIX, put–call ratio and sector money in one score.", "Click a sector in the heatmap to see which stocks are moving it."] },
  { page: "Indices", title: "One light for each index", shows: "NIFTY, BANKNIFTY and SENSEX with the spot price, the futures, the day's levels and the market light.", Mock: MockIndices,
    steps: ["Open Indices and pick an index.", "Read the light: Signals mostly agree, Mixed signals or High-risk conditions.", "See where the price sits against the day's levels, such as “Between S1 and R1”."] },
  { page: "Options", title: "See where the open interest is", shows: "The option chain with open interest by strike, recorded every 3 minutes, and the put–call ratio for one expiry.", Mock: MockOptions,
    steps: ["Open Options and choose the index and the expiry.", "Find the strikes with the most call and put open interest.", "Watch how open interest and the put–call ratio change through the day."] },
  { page: "Straddles", title: "Follow the combined premium", shows: "A strike's call plus put premium through the day, with your own level marked on the chart.", Mock: MockStraddle,
    steps: ["Open Options, then Straddles.", "Pick a strike to see its call plus put premium over the day.", "Save a straddle level to get an alert when it is crossed."] },
  { page: "Scanner", title: "13 checks on every stock", shows: "Stocks where most of the 13 checks point the same way, up or down, with their sector and update time.", Mock: MockScanner,
    steps: ["Open Scanner and choose Up or Down.", "Read the count: “12 of 13 checks up” means most checks agree.", "Open a stock to see its card, levels and chart."] },
  { page: "Charts", title: "Live charts with real tools", shows: "Candles from 1 minute to 1 day with moving averages, Bollinger Bands, RSI and VWAP, on any chart and full screen.", Mock: MockCharts,
    steps: ["Open Charts and pick a chart, or open it full screen.", "Choose the candle size and add the indicators you use.", "Draw your own horizontal lines and save a picture of the chart."] },
  { page: "My Trading & alerts", title: "Your rules, your alerts", shows: "Plan trades against your own limits, and get plain-fact price alerts in the app, on Telegram and by email.", Mock: MockAlerts,
    steps: ["In My Trading, set your risk per trade and your monthly loss limit.", "Plan a trade against those limits: you always type your own stop.", "In Settings, switch on alerts for yesterday's high and low, or your own levels."] },
];
const TOUR_SECONDS = 7;

function Tour() {
  const [active, setActive] = useState(0);
  const [paused, setPaused] = useState(false);
  const stage = useRef(null);
  useEffect(() => {
    if (paused || reducedMotion() || isTestBrowser()) return undefined;
    const timer = setTimeout(() => setActive(old => (old + 1) % TOUR.length), TOUR_SECONDS * 1000);
    return () => clearTimeout(timer);
  }, [active, paused]);
  const slide = TOUR[active];
  const { Mock } = slide;
  return <div className="lp-tour" onMouseEnter={() => setPaused(true)} onMouseLeave={() => setPaused(false)}
    onFocus={() => setPaused(true)} onBlur={() => setPaused(false)}>
    <div className="lp-tour-tabs" role="tablist" aria-label="Samatryx tools">
      {TOUR.map((item, index) => <button type="button" role="tab" key={item.page} id={`tour-tab-${index}`} aria-selected={index === active}
        aria-controls="tour-panel" className={`lp-tour-tab${index === active ? " is-on" : ""}`} onClick={() => setActive(index)}>
        <span className="lp-mono">{String(index + 1).padStart(2, "0")}</span>{item.page}
        {index === active && !paused && <i key={active} className="lp-tour-bar" style={{ animationDuration: `${TOUR_SECONDS}s` }} />}
      </button>)}
    </div>
    <div className="lp-tour-body" id="tour-panel" role="tabpanel" aria-labelledby={`tour-tab-${active}`}>
      <div className="lp-tour-text" key={`t-${active}`}>
        <span className="lp-kicker">{slide.page}</span>
        <h3>{slide.title}</h3>
        <p className="lp-tour-shows">{slide.shows}</p>
        <ol className="lp-tour-steps">{slide.steps.map((step, index) => <li key={step} style={{ "--i": index }}><b>{index + 1}</b>{step}</li>)}</ol>
      </div>
      <div className="lp-tour-stage" ref={stage} {...tilt(10)}>
        <div className="lp-tour-screen" key={`s-${active}`}>
          <div className="lp-tour-chrome"><i /><i /><i /><span>Samatryx Terminal · {slide.page}</span><span className="lp-tag">Illustration</span></div>
          <Mock />
        </div>
        <div className="lp-tour-shadow" aria-hidden="true" />
      </div>
    </div>
  </div>;
}

/* ---------- 3D phone that turns as the page scrolls ---------- */
function PhoneShowcase() {
  const ref = useRef(null);
  useEffect(() => {
    const node = ref.current;
    if (!node || reducedMotion() || isTestBrowser()) return undefined;
    let frame = 0;
    const update = () => {
      frame = 0;
      const box = node.getBoundingClientRect();
      const progress = Math.max(0, Math.min(1, 1 - (box.top + box.height / 2) / (window.innerHeight + box.height / 2)));
      node.style.setProperty("--turn", `${-32 + progress * 64}deg`);
      node.style.setProperty("--lift", `${(0.5 - Math.abs(progress - 0.5)) * 30}px`);
    };
    const onScroll = () => { if (!frame) frame = requestAnimationFrame(update); };
    update();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => { window.removeEventListener("scroll", onScroll); cancelAnimationFrame(frame); };
  }, []);
  return <div className="lp-phone-wrap" ref={ref} aria-hidden="true">
    <div className="lp-phone">
      <div className="lp-phone-screen">
        <div className="lp-phone-notch" />
        <div className="lp-phone-head"><img src={logoOnDark} alt="" /><span className="lp-live" /></div>
        {[["NIFTY", "26,105.90", "+0.42%", true], ["BANKNIFTY", "59,512.35", "+0.18%", true], ["SENSEX", "85,640.12", "−0.07%", false]].map(([name, price, change, up]) =>
          <div className="lp-phone-card" key={name}><span>{name}</span><b className="lp-mono">{price}</b><em className={up ? "lp-green" : "lp-red"}>{change}</em></div>)}
        <div className="lp-phone-light"><i className="on-g" /><span>Signals mostly agree</span></div>
        <div className="lp-phone-chart">NIFTY · 5 minutes
          <svg viewBox="0 0 200 60" className="lp-phone-spark">
            <defs><linearGradient id="lp-spark-fill" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#E8590C" stopOpacity="0.35" /><stop offset="1" stopColor="#E8590C" stopOpacity="0" /></linearGradient></defs>
            <polygon className="lp-phone-area" points="0,44 20,40 40,46 60,34 80,36 100,26 120,30 140,20 160,24 180,14 200,16 200,60 0,60" />
            <polyline points="0,44 20,40 40,46 60,34 80,36 100,26 120,30 140,20 160,24 180,14 200,16" />
          </svg>
        </div>
        <div className="lp-phone-chart">Open interest · calls and puts
          <div className="lp-phone-oi">{[[62, "c"], [80, ""], [45, "c"], [92, ""]].map(([width, kind], index) => <span key={index} className={kind} style={{ "--w": `${width}%`, "--i": index }} />)}</div>
        </div>
      </div>
    </div>
    <div className="lp-phone-pop lp-phone-pop-a"><b>Price alert</b>NIFTY crossed yesterday's high</div>
    <div className="lp-phone-pop lp-phone-pop-b"><b>Session</b>Last 45 minutes: fast price moves are common</div>
  </div>;
}

/** The thin bar at the top that fills as the page scrolls, and the hero scene leaning back as it scrolls away. */
function useScrollMotion(root) {
  useEffect(() => {
    const node = root.current;
    if (!node || isTestBrowser()) return undefined;
    let frame = 0;
    const update = () => {
      frame = 0;
      const max = document.documentElement.scrollHeight - window.innerHeight;
      node.style.setProperty("--progress", max > 0 ? String(window.scrollY / max) : "0");
      if (!reducedMotion()) node.style.setProperty("--hero", String(Math.min(1, window.scrollY / 700)));
    };
    const onScroll = () => { if (!frame) frame = requestAnimationFrame(update); };
    update();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => { window.removeEventListener("scroll", onScroll); cancelAnimationFrame(frame); };
  }, [root]);
}

/** Sections fade up as they scroll into view. */
function useReveal() {
  useEffect(() => {
    const nodes = Array.from(document.querySelectorAll(".lp-reveal"));
    if (typeof IntersectionObserver !== "function" || reducedMotion()) { nodes.forEach(node => node.classList.add("is-in")); return undefined; }
    const observer = new IntersectionObserver(entries => entries.forEach(entry => {
      if (entry.isIntersecting) { entry.target.classList.add("is-in"); observer.unobserve(entry.target); }
    }), { threshold: 0.12 });
    nodes.forEach(node => observer.observe(node));
    return () => observer.disconnect();
  }, []);
}

const digits = text => String(text || "").replace(/\D/g, "");
export const WHATSAPP_TEXT = "Hi Samatryx, I have a question about the terminal.";
const whatsappLink = number => `https://wa.me/${digits(number)}?text=${encodeURIComponent(WHATSAPP_TEXT)}`;
const track = (name, params) => window.samatryxTrack?.(name, params);
// Guides and comparisons are added from /api/site-config/ once those pages are published on the server.
const PAGES = [["/tools/", "All tools"], ["/tools/option-chain/", "Option chain"], ["/tools/straddle-chart/", "Straddle chart"],
  ["/free/expiry-day-checklist/", "Expiry-day checklist"], ["/faq/", "All questions"]];

/** "Plans from ₹1,500 a month plus GST" from the plans in admin, or nothing while they load. */
export function priceHint(plans) {
  const monthly = (plans || []).map(plan => plan.monthlyPrice ?? (plan.months > 1 ? plan.price / plan.months : plan.price)).filter(value => value > 0);
  return monthly.length ? `Plans from ₹${Math.min(...monthly).toLocaleString("en-IN", { maximumFractionDigits: 0 })} a month plus GST` : "";
}

function utm() {
  try { return JSON.parse(sessionStorage.getItem("samatryx.utm.v1") || "{}"); } catch (e) { return {}; }
}

/** A short form (name, mobile, what you trade, consent) or the newsletter (email, consent); both go to the thank-you page. */
export function ContactForm({ kind }) {
  const [state, setState] = useState({ sending: false, error: "" });
  const submit = async event => {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(event.currentTarget).entries());
    data.consent = Boolean(data.consent);
    data.page = "/";
    data.utm = utm();
    setState({ sending: true, error: "" });
    try {
      const response = await fetch(kind === "lead" ? "/api/leads/" : "/api/newsletter/", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data),
      });
      const reply = await response.json();
      if (reply.type !== "success") throw new Error(reply.message);
      track("generate_lead", { form: kind === "lead" ? data.kind : "newsletter", page: "/" });
      window.location.assign(reply.thankYou || "/thank-you/");
    } catch (error) {
      setState({ sending: false, error: error.message || "Something went wrong. Please message us on WhatsApp." });
    }
  };
  const honeypot = <label className="lp-hp" aria-hidden="true">Website<input name="website" tabIndex={-1} autoComplete="off" /></label>;
  if (kind === "newsletter") return <form className="lp-form" onSubmit={submit} noValidate aria-labelledby="news-title">
    <h3 id="news-title">Free: the expiry-day checklist</h3>
    <p className="lp-form-note">A printable checklist now, then four short emails on reading the option chain, straddles and your own limits. Unsubscribe any time.</p>
    <label>Email<input name="email" type="email" autoComplete="email" required maxLength={120} /></label>
    {honeypot}
    <label className="lp-check"><input type="checkbox" name="consent" required /><span>Email me the checklist and the newsletter. I can unsubscribe at any time.</span></label>
    <button className="lp-btn lp-btn-primary" type="submit" disabled={state.sending}>Send me the checklist</button>
    {state.error && <p className="lp-form-error" role="alert">{state.error}</p>}
  </form>;
  return <form className="lp-form" onSubmit={submit} noValidate aria-labelledby="lead-title">
    <h3 id="lead-title">Talk to us or book a walkthrough</h3>
    <p className="lp-form-note">Four fields. We reply on WhatsApp or by phone, usually within one working day.</p>
    <label>Name<input name="name" autoComplete="name" required maxLength={80} /></label>
    <label>Mobile / WhatsApp<input name="phone" type="tel" inputMode="tel" autoComplete="tel" required maxLength={20} placeholder="+91 98765 43210" /></label>
    <label>What do you trade?<select name="trades" defaultValue="Index options">
      {["Index options", "Stock F&O", "Shares (cash)", "Commodities", "Just learning"].map(item => <option key={item}>{item}</option>)}
    </select></label>
    <fieldset className="lp-kind"><legend>I would like</legend>
      <label><input type="radio" name="kind" value="callback" defaultChecked /> A call back</label>
      <label><input type="radio" name="kind" value="demo" /> A 15-minute walkthrough</label>
    </fieldset>
    {honeypot}
    <label className="lp-check"><input type="checkbox" name="consent" required /><span>I agree that Samatryx Terminal may contact me about my request by phone, WhatsApp or email. See the <a href="#legal/privacy">privacy policy</a>.</span></label>
    <button className="lp-btn lp-btn-primary" type="submit" disabled={state.sending}>Send</button>
    {state.error && <p className="lp-form-error" role="alert">{state.error}</p>}
  </form>;
}

export default function Landing({ request }) {
  const [plans, setPlans] = useState(null);
  const root = useRef(null);
  const [contact, setContact] = useState({ whatsapp: whatsappLink(CONTACT_PHONE), tel: `tel:+${digits(CONTACT_PHONE)}`, phone: CONTACT_PHONE, guides: false, learn: [] });
  const hint = priceHint(plans);
  useReveal();
  useScrollMotion(root);
  useEffect(() => {
    let alive = true;
    Promise.resolve(request?.("plans/public/", "GET", null, false, false, true)).then(reply => {
      if (alive) setPlans(reply?.type === "success" ? reply.plans || [] : []);
    }).catch(() => alive && setPlans([]));
    return () => { alive = false; };
  }, [request]);
  useEffect(() => {
    // WhatsApp number and phone can be changed in admin (Marketing settings); the built-in ones are used until then.
    let alive = true;
    if (typeof fetch !== "function" || isTestBrowser()) return undefined;
    fetch("/api/site-config/").then(reply => reply.json()).then(values => {
      if (alive && values?.whatsapp) setContact({ whatsapp: values.whatsapp, tel: values.tel || "", phone: values.phone || "",
        guides: Boolean(values.guides), learn: Array.isArray(values.learn) ? values.learn : [] });
    }).catch(() => {});
    return () => { alive = false; };
  }, []);

  return <div className="lp" ref={root}>
    <div className="lp-progress" aria-hidden="true" />
    <nav className="lp-nav" aria-label="Main">
      <a href="#home" aria-label="Samatryx Terminal home"><img src={logoOnDark} alt="Samatryx Terminal" /></a>
      <div className="lp-nav-links">
        {[["tour", "How to use"], ["pricing", "Pricing"], ["faq", "FAQ"]].map(([id, label]) =>
          <button type="button" key={id} onClick={() => scrollToId(id)}>{label}</button>)}
        <a href="/tools/">Tools</a>
        {contact.guides && <a href="/guides/">Guides</a>}
      </div>
      <div className="lp-nav-end">
        <a className="lp-btn lp-btn-sm lp-btn-ghost" href="#signin">Sign in</a>
        <a className="lp-btn lp-btn-sm lp-btn-primary" href="#signup">Get started</a>
      </div>
    </nav>

    <header className="lp-hero">
      <div>
        <span className="lp-eyebrow"><span className="lp-live" aria-hidden="true" />NIFTY, BANKNIFTY and SENSEX analytics, explained</span>
        <h1 className="lp-h1">{words("See the market.", "lp-w")}<br /><span className="lp-orange">{words("Clearly.", "lp-w", 3)}</span></h1>
        <p className="lp-lead">Samatryx Terminal brings NIFTY, BANKNIFTY and SENSEX prices, open interest, straddles, money flow and live charts into one calm screen, and describes what the market is doing in plain words.</p>
        <div className="lp-cta">
          <a className="lp-btn lp-btn-primary" href="#signup">Get started <ArrowRight size={18} aria-hidden="true" /></a>
          <button type="button" className="lp-btn lp-btn-ghost" onClick={() => scrollToId("pricing")}>See pricing</button>
        </div>
        <p className="lp-price-hint">{hint ? <><b>{hint}</b> · </> : null}Cancel any time; access runs to the end of the period you paid for.</p>
        <p className="lp-note"><ShieldCheck size={16} aria-hidden="true" />A market-data and analytics tool. Not investment advice.</p>
        <dl className="lp-stats">
          {STATS.map(([value, suffix, label]) => <div key={label}><dt><CountUp to={value} suffix={suffix} /></dt><dd>{label}</dd></div>)}
        </dl>
      </div>
      <HeroStage />
    </header>

    <div className="lp-marquee" aria-hidden="true">
      <div className="lp-marquee-track">{[...MARQUEE, ...MARQUEE].map((item, index) => <span key={`${item}${index}`}>{item}</span>)}</div>
    </div>

    <section id="tour" className="lp-section lp-reveal" aria-labelledby="tour-title">
      <div className="lp-center">
        <span className="lp-kicker">How to use Samatryx</span>
        <h2 id="tour-title" className="lp-h2">Every tool, explained in three steps</h2>
        <p className="lp-sub">Pick a tool to see what it shows and how to use it. The tour moves on by itself; hover to stop it.</p>
      </div>
      <Tour />
    </section>

    <section id="posters" className="lp-section lp-center lp-reveal" aria-labelledby="posters-title">
      <span className="lp-kicker">Highlights</span>
      <h2 id="posters-title" className="lp-h2">Built for clarity, not for tips</h2>
      <p className="lp-sub">What makes Samatryx different, one poster at a time.</p>
      <Posters />
    </section>

    <section id="features" className="lp-section lp-reveal" aria-labelledby="features-title">
      <span className="lp-kicker">Features</span>
      <h2 id="features-title" className="lp-h2">Everything on one screen</h2>
      <p className="lp-sub">Live data from the exchanges, worked out the same way on every page, on the web and on your phone.</p>
      <div className="lp-grid">
        {FEATURES.map(([Icon, title, text]) => <article className="lp-card" key={title} {...tilt(9)}>
          <div className="lp-ic"><Icon size={22} aria-hidden="true" /></div><h3>{title}</h3><p>{text}</p>
        </article>)}
      </div>
    </section>

    <section className="lp-section lp-reveal lp-phone-section" aria-labelledby="phone-title">
      <div>
        <span className="lp-kicker">Web and phone</span>
        <h2 id="phone-title" className="lp-h2">The same terminal in your pocket</h2>
        <p className="lp-sub">Open Samatryx in your phone's browser and add it to your home screen. Your watchlists, settings and alerts follow you from one device to the other.</p>
        <ul className="lp-ticks">
          <li>Index cards, market lights and the option chain sized for a phone</li>
          <li>Price alerts in the app, on Telegram and by email</li>
          <li>Light and dark themes</li>
        </ul>
      </div>
      <PhoneShowcase />
    </section>

    <section id="how" className="lp-section lp-reveal" aria-labelledby="how-title">
      <span className="lp-kicker">How it works</span>
      <h2 id="how-title" className="lp-h2">Ready in four steps</h2>
      <div className="lp-steps">
        {STEPS.map(([number, title, text]) => <article className="lp-step" key={number}><b>{number}</b><h3>{title}</h3><p>{text}</p></article>)}
      </div>
    </section>

    <section id="pricing" className="lp-section lp-center lp-reveal" aria-labelledby="pricing-title">
      <span className="lp-kicker">Pricing</span>
      <h2 id="pricing-title" className="lp-h2">Simple monthly plans</h2>
      <p className="lp-sub">Prices are per month and exclude GST (18%). Have a coupon? You can enter it after you sign up. Cancel any time; access runs to the end of the period you paid for. <a href="/pricing/">Pricing in detail</a></p>
      <div className="lp-pricing">
        {plans === null ? <p className="lp-sub" role="status">Loading plans…</p>
          : <NavyArea><PlanGrid plans={plans}
            empty={<div className="lp-empty"><strong>Plans coming soon</strong>Sign up now and you will see the plans, or use a coupon, as soon as you confirm your email.</div>}
            action={() => ({ label: "Get started", href: "#signup" })} /></NavyArea>}
      </div>
    </section>

    <section id="faq" className="lp-section lp-reveal" aria-labelledby="faq-title">
      <div className="lp-center">
        <span className="lp-kicker">Questions</span>
        <h2 id="faq-title" className="lp-h2">Frequently asked questions</h2>
        <p className="lp-sub">Straight answers before you sign up. More on the <a href="/faq/">full FAQ page</a>.</p>
        <p className="lp-byline">Answers by the <a href="/about/">Samatryx Terminal team</a> · Last updated <time dateTime="2026-12-21">21 Dec 2026</time></p>
      </div>
      <div className="lp-faq">
        {LANDING_FAQ.map((item, index) => <details key={item.q} open={index === 0}>
          <summary><h3>{item.q}</h3></summary><p>{item.a}</p>
        </details>)}
      </div>
    </section>

    <section id="contact" className="lp-section lp-reveal" aria-labelledby="contact-title">
      <span className="lp-kicker">Talk to us</span>
      <h2 id="contact-title" className="lp-h2">Questions first? We are on WhatsApp</h2>
      <p className="lp-sub">Ask on WhatsApp, request a call back, or book a free 15-minute walkthrough of the terminal.</p>
      <div className="lp-contact">
        <ContactForm kind="lead" />
        <div className="lp-contact-side">
          <a className="lp-btn lp-btn-wa" href={contact.whatsapp} target="_blank" rel="noopener noreferrer" onClick={() => track("whatsapp_click", { page: "/" })}>
            <MessageCircle size={18} aria-hidden="true" />WhatsApp us</a>
          {contact.tel && <a className="lp-btn lp-btn-ghost" href={contact.tel} onClick={() => track("phone_click", { page: "/" })}>
            <Phone size={17} aria-hidden="true" />Call {contact.phone}</a>}
          <ContactForm kind="newsletter" />
          <nav className="lp-learn" aria-label="Learn more">
            <b>Learn before you sign up</b>
            {[...PAGES, ...contact.learn].map(([href, label]) => <a key={href} href={href}>{label} <ArrowRight size={14} aria-hidden="true" /></a>)}
          </nav>
        </div>
      </div>
    </section>

    <section className="lp-section lp-reveal" aria-labelledby="final-title">
      <div className="lp-final">
        <Users size={34} color="#E8590C" aria-hidden="true" />
        <h2 id="final-title" className="lp-h2">See the market clearly, starting today</h2>
        <p className="lp-sub" style={{ margin: "0 auto" }}>Create your account in a minute. Questions? WhatsApp us on {contact.phone || CONTACT_PHONE}.</p>
        <div className="lp-cta">
          <a className="lp-btn lp-btn-primary" href="#signup">Create my account <ArrowRight size={18} aria-hidden="true" /></a>
          <a className="lp-btn lp-btn-ghost" href="#signin"><MessageCircle size={17} aria-hidden="true" />I already have an account</a>
        </div>
      </div>
    </section>

    <NavyArea><LegalFooter sx={{ pb: { xs: 11, md: 4 }, bgcolor: "transparent", borderColor: "rgba(242, 245, 250, 0.10)" }} /></NavyArea>

    <div className="lp-mobile-bar" role="group" aria-label="Contact us">
      {contact.tel && <a href={contact.tel} onClick={() => track("phone_click", { page: "/" })}><Phone size={17} aria-hidden="true" />Call</a>}
      <a className="wa" href={contact.whatsapp} target="_blank" rel="noopener noreferrer" onClick={() => track("whatsapp_click", { page: "/" })}>
        <MessageCircle size={17} aria-hidden="true" />WhatsApp us</a>
    </div>
  </div>;
}
