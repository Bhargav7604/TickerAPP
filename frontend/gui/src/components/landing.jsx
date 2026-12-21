import React, { useCallback, useEffect, useRef, useState } from "react";
import { Button } from "@mui/material";
import { ArrowRight, Bell, ChartCandlestick, ChevronLeft, ChevronRight, Gauge, Layers, MessageCircle, ShieldCheck, Sparkles, Users } from "lucide-react";
import logoOnDark from "../assets/brand/samatryx_horizontal_colour-on-dark.svg";
import { NavyArea } from "../theme";
import { LegalFooter } from "./legal";
import { PlanGrid, pillButton } from "./pricing";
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

export default function Landing({ request }) {
  const [plans, setPlans] = useState(null);
  useReveal();
  useEffect(() => {
    let alive = true;
    Promise.resolve(request?.("plans/public/", "GET", null, false, false, true)).then(reply => {
      if (alive) setPlans(reply?.type === "success" ? reply.plans || [] : []);
    }).catch(() => alive && setPlans([]));
    return () => { alive = false; };
  }, [request]);

  return <div className="lp">
    <nav className="lp-nav" aria-label="Main">
      <a href="#home" aria-label="Samatryx Terminal home"><img src={logoOnDark} alt="Samatryx Terminal" /></a>
      <div className="lp-nav-links">
        {[["features", "Features"], ["posters", "Highlights"], ["how", "How it works"], ["pricing", "Pricing"]].map(([id, label]) =>
          <button type="button" key={id} onClick={() => scrollToId(id)}>{label}</button>)}
      </div>
      <div className="lp-nav-end">
        <a className="lp-btn lp-btn-sm lp-btn-ghost" href="#signin">Sign in</a>
        <a className="lp-btn lp-btn-sm lp-btn-primary" href="#signup">Get started</a>
      </div>
    </nav>

    <header className="lp-hero">
      <div>
        <span className="lp-eyebrow"><span className="lp-live" aria-hidden="true" />Live Indian market data, explained</span>
        <h1 className="lp-h1">{words("See the market.", "lp-w")}<br /><span className="lp-orange">{words("Clearly.", "lp-w", 3)}</span></h1>
        <p className="lp-lead">Samatryx Terminal brings NIFTY, BANKNIFTY and SENSEX prices, open interest, straddles, money flow and live charts into one calm screen, and describes what the market is doing in plain words.</p>
        <div className="lp-cta">
          <a className="lp-btn lp-btn-primary" href="#signup">Get started <ArrowRight size={18} aria-hidden="true" /></a>
          <button type="button" className="lp-btn lp-btn-ghost" onClick={() => scrollToId("pricing")}>See pricing</button>
        </div>
        <p className="lp-note"><ShieldCheck size={16} aria-hidden="true" />A market-data and analytics tool. Not investment advice.</p>
      </div>
      <HeroStage />
    </header>

    <div className="lp-marquee" aria-hidden="true">
      <div className="lp-marquee-track">{[...MARQUEE, ...MARQUEE].map((item, index) => <span key={`${item}${index}`}>{item}</span>)}</div>
    </div>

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
        {FEATURES.map(([Icon, title, text]) => <article className="lp-card" key={title}>
          <div className="lp-ic"><Icon size={22} aria-hidden="true" /></div><h3>{title}</h3><p>{text}</p>
        </article>)}
      </div>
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
      <p className="lp-sub">Prices are per month and exclude GST. Have a coupon? You can enter it after you sign up.</p>
      <div className="lp-pricing">
        {plans === null ? <p className="lp-sub" role="status">Loading plans…</p>
          : <NavyArea><PlanGrid plans={plans}
            empty={<div className="lp-empty"><strong>Plans coming soon</strong>Sign up now and you will see the plans, or use a coupon, as soon as you confirm your email.</div>}
            action={() => <Button href="#signup" variant="contained" sx={pillButton}>Get started</Button>} /></NavyArea>}
      </div>
    </section>

    <section className="lp-section lp-reveal" aria-labelledby="final-title">
      <div className="lp-final">
        <Users size={34} color="#E8590C" aria-hidden="true" />
        <h2 id="final-title" className="lp-h2">See the market clearly, starting today</h2>
        <p className="lp-sub" style={{ margin: "0 auto" }}>Create your account in a minute. Questions? WhatsApp us on +91 96065 68676.</p>
        <div className="lp-cta">
          <a className="lp-btn lp-btn-primary" href="#signup">Create my account <ArrowRight size={18} aria-hidden="true" /></a>
          <a className="lp-btn lp-btn-ghost" href="#signin"><MessageCircle size={17} aria-hidden="true" />I already have an account</a>
        </div>
      </div>
    </section>

    <NavyArea><LegalFooter sx={{ pb: 4, bgcolor: "transparent", borderColor: "rgba(242, 245, 250, 0.10)" }} /></NavyArea>
  </div>;
}
