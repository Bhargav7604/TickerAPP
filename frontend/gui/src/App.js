import { Component, lazy, Suspense } from "react";
import { Box, Button, Dialog, DialogActions, DialogContent, DialogTitle, IconButton, Typography } from "@mui/material";
import { BellRing, X } from "lucide-react";
import { toast } from "react-toastify";
import "react-toastify/dist/ReactToastify.css";

// Components
import MainPage from "./components/mainPage.jsx";
import LoginForm from "./components/loginForm.jsx";
import { pullAccountData, startAccountSync } from "./accountSync";
import { alertLotThreshold, describeAlertThresholds, DEFAULT_ALERT_LOT_THRESHOLDS } from "./alertThresholds";
import MentorView from "./components/mentorView";
import LegalPage, { legalPageFromHash } from "./components/legal";
import { makeAccountApi } from "./accountData";
import { getSwitches, setSwitches } from "./switches";

// 21 Dec 2026: visitors who are not signed in see the landing page first; the plan and WhatsApp community steps follow
// sign-up. Loaded only when needed, so the terminal itself stays as light as before.
const Landing = lazy(() => import("./components/landing"));
const ChoosePlan = lazy(() => import("./components/onboarding").then(module => ({ default: module.ChoosePlan })));
const CommunityStep = lazy(() => import("./components/onboarding").then(module => ({ default: module.CommunityStep })));
const NO_COMMUNITY = { required: false, link: "" };
/** Which page a visitor who is not signed in sees: the landing page, sign-up or sign-in. */
export const visitorPage = (hash = window.location.hash) => (!hash || hash === "#" || hash === "#home" ? "landing" : hash === "#signup" ? "signup" : "signin");

toast.configure();

const isDevelopment = process.env.NODE_ENV === "development";
const debugLog = (...args) => {
  if (isDevelopment) {
    console.log(...args);
  }
};
const requestFrame = callback => (
  window.requestAnimationFrame ? window.requestAnimationFrame(callback) : window.setTimeout(callback, 16)
);
const cancelFrame = frameId => {
  if (window.cancelAnimationFrame) {
    window.cancelAnimationFrame(frameId);
  } else {
    window.clearTimeout(frameId);
  }
};

const options = {
  position: "bottom-right",
  pauseOnHover: true,
  closeOnClick: true,
  theme: "light",
  autoClose: 2500
}

const HISTORY_STORAGE_KEY = "ticker-five-minute-history";
const ALERT_SETUP_DISMISSED_KEY = "ticker-alert-setup-dismissed";
const ACDD_ALERT_STORAGE_KEY = "ticker-acdd-alert-keys";
const HISTORY_INTERVAL_MINUTES = 5;
const AUTH_CHECK_INTERVAL_MS = 15000;
const SNAPSHOT_REFRESH_INTERVAL_MS = 60000;
const HEARTBEAT_REFRESH_INTERVAL_MS = 30000;
const MARKET_OPEN_MINUTES = 9 * 60;
const MARKET_CLOSE_MINUTES = (15 * 60) + 45; // index futures trade to 15:45 (from 7 Dec 2026)
const MARKET_TIME_ZONE = "Asia/Kolkata";
const CONTRACT_MONTH_COUNT = 3;
const SNAPSHOT_INSTRUMENTS_PER_CONTRACT = 3;
const MARKET_SESSION_SAMPLES = Math.floor((MARKET_CLOSE_MINUTES - MARKET_OPEN_MINUTES) / HISTORY_INTERVAL_MINUTES) + 1;
const HISTORY_MAX_POINTS = MARKET_SESSION_SAMPLES * CONTRACT_MONTH_COUNT * SNAPSHOT_INSTRUMENTS_PER_CONTRACT;
// Used only for the alert-setup prompt copy. The actual signal thresholds
// live on the backend now (see backend/acdd_analyzer.py and the response of
// /api/acdd/signals/).
const AC_DD_VOLUME_ALERT_THRESHOLD_PCT = 250;
const MAX_SWING_ALERTS = 50;
const AC_DD_ALERT_TIMEFRAMES = [
  ["5 min", 5],
  ["15 min", 15]
];
const INDEX_KEYS = ["nifty", "banknifty", "sensex"];
const INDEX_DATA_KEYS = {
  nifty: "niftyData",
  banknifty: "bankniftyData",
  sensex: "sensexData"
};
const MONTH_CODES = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];
const MARKET_DATE_FORMATTER = new Intl.DateTimeFormat("en-GB", {
  timeZone: MARKET_TIME_ZONE,
  year: "numeric",
  month: "2-digit",
  day: "2-digit"
});
const MARKET_TIME_PART_FORMATTER = new Intl.DateTimeFormat("en-GB", {
  timeZone: MARKET_TIME_ZONE,
  hour: "2-digit",
  minute: "2-digit",
  hourCycle: "h23"
});
const INDEX_LABELS = {
  nifty: "NIFTY",
  banknifty: "BANKNIFTY",
  sensex: "SENSEX"
};
const emptyChartHistory = () => ({
  nifty: [],
  banknifty: [],
  sensex: []
});
const emptySnapshotHeartbeat = () => ({
  status: "checking",
  label: "Checking",
  marketOpen: false,
  serverTime: null,
  latestSnapshotTime: null,
  ageSeconds: null,
  delayedAfterSeconds: 420,
  staleAfterSeconds: 720,
  intervalMinutes: 5
});
const emptySpotPrices = () => ({
  nifty: null,
  banknifty: null,
  sensex: null
});
// No price yet shows as a dash, never as 0 (21 Dec 2026).
const emptyTickData = () => ({
  symbol: null,
  cmp: null,
  netChange: null,
  pctChange: null,
  vwap: null,
  oi: null,
  oiDayHigh: null,
  oiDayLow: null,
  netDemand: null,
  ratio: null,
  lotSize: null,
  lot: null,
  open: null,
  high: null,
  low: null,
  volumeTraded: null,
  avgTradedPrice: null,
  lastUpdated: null
});
const formatterParts = (formatter, timestamp) => {
  const date = new Date(timestamp);

  if (Number.isNaN(date.getTime())) {
    return {};
  }

  return formatter.formatToParts(date).reduce((parts, part) => {
    parts[part.type] = part.value;
    return parts;
  }, {});
};
const getMarketDateKey = timestamp => {
  const parts = formatterParts(MARKET_DATE_FORMATTER, timestamp);

  if (!parts.year || !parts.month || !parts.day) {
    return null;
  }

  return `${parts.year}-${parts.month}-${parts.day}`;
};
const getMarketMinutesOfDay = timestamp => {
  const parts = formatterParts(MARKET_TIME_PART_FORMATTER, timestamp);
  const hour = Number(parts.hour);
  const minute = Number(parts.minute);

  if (!Number.isFinite(hour) || !Number.isFinite(minute)) {
    return null;
  }

  return (hour * 60) + minute;
};
const getContractMonthCode = value => {
  const match = String(value || "").match(/^(\d{4})-(\d{2})-\d{2}$/);

  if (!match) {
    return "";
  }

  const monthIndex = Number(match[2]) - 1;
  if (monthIndex < 0 || monthIndex >= MONTH_CODES.length) {
    return "";
  }

  return `${match[1].slice(-2)}${MONTH_CODES[monthIndex]}`;
};
// const Buffer = require("buffer");

class App extends Component {
  constructor(props) {
    super(props);
    this.connectionVersion = 0;
    this.settingsVersion = 0;
    this.columnPreferencesVersion = 0;

    // this.MarketData = struct`
    //   char exchange;
    //   uint32 token;
    //   uint32 ltp;
    //   uint32 ltt;
    //   uint32 ltq;
    //   uint32 volume;
    //   uint32 best_bid_price;
    //   uint32 best_bid_quantity;
    //   float32 total_buy_quantity;
    //   float32 total_sell_quantity;
    //   uint32 atp;
    //   uint32 exchange_time_stamp;
    //   uint32 open;
    //   uint32 high;
    //   uint32 low;
    //   uint32 close;
    //   uint32 yearly_high;
    //   uint32 yearly_low;
    // `

    this.URL = process.env.NODE_ENV === "production" ? "" : "http://localhost:8000";
    this.accountApi = makeAccountApi(this.request, this.URL);
    debugLog(process.env.NODE_ENV, this.URL);

    this.state = {
      loggedIn: localStorage.getItem("jwt-token") ? true : false,
      username: "",
      accountReady: false,   // C3: screens open once the account's watchlists and settings are in this browser
      planRequired: false,   // C2: after the paid date only the plans and account pages open
      community: NO_COMMUNITY,   // after a coupon with a WhatsApp community: the Join step
      accessUntilText: "",
      accountView: false,   // the plan step's Account button: the terminal's settings and plans pages
      email: "",
      feedStatus: "checking",
      lots: {},
      spotPrices: emptySpotPrices(),
      chartHistory: emptyChartHistory(),
      settings: {
        contractMonth: "current",
        niftyExpiry: "2000-01-01",
        bankniftyExpiry: "2000-01-01",
        sensexExpiry: "2000-01-01",
        alertsEnabled: false,
        alertEmail: "",
        alertLotThreshold: 400,
        alertLotThresholds: { ...DEFAULT_ALERT_LOT_THRESHOLDS },
        symbols: {}
      },
      niftyData: emptyTickData(),
      bankniftyData: emptyTickData(),
      sensexData: emptyTickData(),
      snapshotHeartbeat: emptySnapshotHeartbeat(),
      acDdSignals: { byTimeframe: {}, thresholds: {}, timeframes: [], contractMonth: null },
      swingAlerts: [],
      showAlertSetupPrompt: false,
    }
    try {
      this.acDdAlertKeys = new Set(JSON.parse(localStorage.getItem(ACDD_ALERT_STORAGE_KEY) || "[]"));
    } catch (e) {
      this.acDdAlertKeys = new Set();
      localStorage.removeItem(ACDD_ALERT_STORAGE_KEY);
    }
    this.acDdAlertsInitialized = false;
    this.realtimeLotAlertKeys = new Set();
    this.pendingTickState = {};
    this.tickStateFrame = null;
  }

  request = async (route, method, body=null, logoutOnElse=true, msgOnSuccess=true, quiet=false, signal) => {
    const requestOptions = {
      signal,
      method: method,
      headers: {
        "Authorization": `jwt-token ${localStorage.getItem("jwt-token")}`,
        "X-CSRFToken": this.getCsrfCookie(),
        "Content-Type": "application/json"
      }
    };

    if (method !== "GET" && body !== null) {
      requestOptions.body = JSON.stringify(body);
    }

    let res;
    try {
      res = await fetch(`${this.URL}/api/${route}`, requestOptions);
    } catch (e) {
      debugLog(e);
      if (!quiet) toast.error("Network error. Please try again.", options);
      return { type: "NetworkError", message: "Network error" };
    }

    let json;
    try {
      json = await res.json();
    } catch (e) {
      debugLog(e);
      if (!quiet) toast.error("Server returned an invalid response.", options);
      return { type: "ServerError", message: "Invalid server response" };
    }
    debugLog(json);

    if (json.type === "success") {
      if (msgOnSuccess) {
        toast.success(`Success: ${json.message}`, options);
      }

      return json

    } else if (json.type === "info") {
      if (msgOnSuccess) {
        toast.info(`Success: ${json.message}`, options);
      }

      return json

    } else if (json.type === "error") {
      if (!quiet) toast.error(`Error: ${json.message}`, options);

      return json

    } else if (json.type === "generateToken") {
      // Defensive: the server should never send this to app users anymore.
      // The broker OAuth flow is admin-only. Show a generic outage message.
      toast.warn("Live market data is temporarily unavailable. It will resume automatically.", options);

      return json

    } else if (json.type === "KiteOffline") {
      toast.warn(json.message, options);

      return json

    } else if (json.type === "PlanRequired") {
      // C2: the plan has ended. Stay signed in and open the plans page instead of signing out.
      if (!this.state.planRequired) { this.stopMarketData(); this.setState({ planRequired: true }); }
      return json

    } else {
      if (!quiet) toast.error(`${json.type}: ${json.message}`, options);
      if (logoutOnElse) {
        toast.error("Logged out !", options);
        this.handleLogout();
      }

      return json
    }
  }

  componentDidMount = async () => {
    this.loadChartHistory();
    this.snapshotHistoryTimer = setInterval(() => {
      if (this.state.loggedIn && localStorage.getItem("jwt-token")) {
        this.loadSnapshotHistory();
      }
    }, SNAPSHOT_REFRESH_INTERVAL_MS);
    this.snapshotHeartbeatTimer = setInterval(() => {
      if (this.state.loggedIn && localStorage.getItem("jwt-token")) {
        this.loadSnapshotHeartbeat();
      }
    }, HEARTBEAT_REFRESH_INTERVAL_MS);
    document.addEventListener("visibilitychange", this.handleVisibilityChange);
    // A7: the legal pages open from links in the app and on the sign-in page, so a hash change re-renders.
    window.addEventListener("hashchange", this.handleHashChange);

    if (this.state.loggedIn) {
      this.startAuthCheck();
      const json = await this.request("current-user/", "GET", null, true, false);

      if (json.type === "success") await this.startSession(json);
    }
  }

  // C1/C3: after a sign-in (password, or the email code for a new account) or a page load with a saved sign-in.
  startSession = async user => {
    setSwitches(user.switches);
    this.setState({ username: user.username, email: user.email || "", planRequired: Boolean(user.planRequired), community: user.community || NO_COMMUNITY });
    const ready = pullAccountData(this.request, user.username).catch(() => null);
    const snapshot = await Promise.race([ready, new Promise(resolve => setTimeout(() => resolve(null), 3000))]);
    this.stopAccountSync?.();
    this.stopAccountSync = startAccountSync(this.request, user.username, snapshot);
    this.setState({ accountReady: true });
    // Live data starts once the terminal opens: on the plan and WhatsApp steps the server would refuse it (402).
    if (!user.planRequired && !user.community?.required) this.startDashboardData();
  }

  // The plan step or the WhatsApp step has finished: the terminal opens and its live data starts.
  openTerminal = () => {
    this.setState({ planRequired: false, accountView: false, community: NO_COMMUNITY });
    this.startDashboardData();
  }

  completeLogin = async json => {
    localStorage.setItem("jwt-token", json.jwtToken);
    this.setState({ loggedIn: true });
    this.startAuthCheck();
    const user = await this.request("current-user/", "GET", null, true, false);
    if (user.type === "success") await this.startSession(user);
  }

  handleHashChange = () => this.setState({ legalPage: legalPageFromHash() });

  // A coupon was applied (plan step, or Plans in the terminal): the terminal opens, after the WhatsApp step if it has one.
  handleCoupon = reply => {
    const community = reply?.community || NO_COMMUNITY;
    this.setState({ planRequired: false, accountView: false, community, accessUntilText: reply?.accessUntilText || "" });
    if (!community.required) this.startDashboardData();
  }

  handleCommunityDone = () => this.openTerminal();

  componentWillUnmount = () => {
    window.removeEventListener("hashchange", this.handleHashChange);
    this.stopMarketData();

    if (this.snapshotHistoryTimer) {
      clearInterval(this.snapshotHistoryTimer);
    }

    if (this.snapshotHeartbeatTimer) {
      clearInterval(this.snapshotHeartbeatTimer);
    }

    this.clearPendingTickState();

    document.removeEventListener("visibilitychange", this.handleVisibilityChange);

    this.stopAuthCheck();

  }

  handleVisibilityChange = () => {
    if (document.visibilityState !== "visible" || !this.state.loggedIn || !localStorage.getItem("jwt-token")) {
      return;
    }

    this.loadSnapshotHeartbeat();
    this.loadSnapshotHistory();
    this.startMarketData();
  }

  loadChartHistory = () => {
    try {
      const stored = JSON.parse(localStorage.getItem(HISTORY_STORAGE_KEY) || "{}");
      const chartHistory = this.normalizeChartHistory(stored);

      this.setState({ chartHistory });
      this.saveChartHistory(chartHistory);

    } catch (e) {
      localStorage.removeItem(HISTORY_STORAGE_KEY);
    }
  }

  saveChartHistory = chartHistory => {
    localStorage.setItem(HISTORY_STORAGE_KEY, JSON.stringify(this.normalizeChartHistory(chartHistory)));
  }

  normalizeHistoryPoints = points => {
    const uniquePoints = new Map();
    const todayMarketDate = getMarketDateKey(Date.now());

    if (!Array.isArray(points)) {
      return [];
    }

    points.forEach(point => {
      const time = Number(point?.time);
      const pointMarketDate = getMarketDateKey(time);

      if (!point?.symbol || !Number.isFinite(time) || pointMarketDate !== todayMarketDate) {
        return;
      }

      uniquePoints.set(`${point.symbol}-${time}`, {
        ...point,
        time
      });
    });

    return Array.from(uniquePoints.values())
      .sort((a, b) => a.time - b.time)
      .slice(-HISTORY_MAX_POINTS);
  }

  normalizeChartHistory = chartHistory => {
    const normalized = emptyChartHistory();

    INDEX_KEYS.forEach(key => {
      normalized[key] = this.normalizeHistoryPoints(chartHistory?.[key]);
    });

    return normalized;
  }

  getCsrfCookie = () => {
    const match = document.cookie.split("; ").find(row => row.startsWith("csrftoken="));
    return match ? decodeURIComponent(match.slice("csrftoken=".length)) : undefined;
  }

  formatAlertNumber = value => {
    const numericValue = Number(value);

    if (!Number.isFinite(numericValue)) {
      return value;
    }

    return numericValue.toLocaleString("en-IN", {
      maximumFractionDigits: 2
    });
  }

  getAlertAudioContext = () => {
    try {
      const AudioContext = window.AudioContext || window.webkitAudioContext;

      if (!AudioContext) {
        return null;
      }

      if (!this.alertAudioContext || this.alertAudioContext.state === "closed") {
        this.alertAudioContext = new AudioContext();
      }

      if (this.alertAudioContext.state === "suspended") {
        this.alertAudioContext.resume();
      }

      return this.alertAudioContext;

    } catch (e) {
      debugLog(e);
      return null;
    }
  }

  unlockAlertSound = () => {
    const audioContext = this.getAlertAudioContext();

    if (!audioContext) {
      return;
    }

    try {
      const gain = audioContext.createGain();
      const oscillator = audioContext.createOscillator();
      const now = audioContext.currentTime;

      gain.gain.setValueAtTime(0.0001, now);
      oscillator.frequency.setValueAtTime(440, now);
      oscillator.connect(gain);
      gain.connect(audioContext.destination);
      oscillator.start(now);
      oscillator.stop(now + 0.03);

    } catch (e) {
      debugLog(e);
    }
  }

  playAlertSound = () => {
    try {
      const audioContext = this.getAlertAudioContext();

      if (!audioContext) {
        return;
      }

      const oscillator = audioContext.createOscillator();
      const gain = audioContext.createGain();
      const now = audioContext.currentTime;

      oscillator.type = "sine";
      oscillator.frequency.setValueAtTime(880, now);
      oscillator.frequency.setValueAtTime(660, now + 0.18);
      gain.gain.setValueAtTime(0.0001, now);
      gain.gain.exponentialRampToValueAtTime(0.18, now + 0.02);
      gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.55);
      oscillator.connect(gain);
      gain.connect(audioContext.destination);
      oscillator.start(now);
      oscillator.stop(now + 0.6);

    } catch (e) {
      debugLog(e);
    }
  }

  // Alerts are shown inside the page (Swing alerts list, AC/DD panel) with a sound,
  // never as a popup over the live market.
  showLotSwingAlert = alert => {
    this.setState(state => ({ swingAlerts: [...state.swingAlerts, alert].slice(-MAX_SWING_ALERTS) }));
    this.playAlertSound();
  }

  startAuthCheck = () => {
    this.stopAuthCheck();

    this.authCheckTimer = setInterval(() => {
      if (!this.state.loggedIn || !localStorage.getItem("jwt-token")) {
        this.stopAuthCheck();
        return;
      }

      // The same check carries the feature switches (A1), so a switch change reaches open screens within seconds.
      Promise.resolve(this.request("current-user/", "GET", null, true, false)).then(json => {
        setSwitches(json?.switches);
        if (json?.type === "success" && Boolean(json.planRequired) !== this.state.planRequired) {
          if (json.planRequired) { this.stopMarketData(); this.setState({ planRequired: true }); }
          else if (!this.state.community.required) this.openTerminal();   // paid or renewed from another device
          else this.setState({ planRequired: false });
        }
      }).catch(() => {});
    }, AUTH_CHECK_INTERVAL_MS);
  }

  stopAuthCheck = () => {
    if (this.authCheckTimer) {
      clearInterval(this.authCheckTimer);
      this.authCheckTimer = null;
    }
  }

  handleLogin = async data => {
    debugLog(data);
    this.unlockAlertSound();
    const json = await this.request("login/", "POST", data, false, true, true);

    if (json.type === "success") await this.completeLogin(json);
    return json;
  }

  handleLogout = () => {
    // End the session on the server as well, so the old token cannot be reused.
    if (localStorage.getItem("jwt-token")) this.request("logout/", "POST", null, false, false, true);
    this.stopAccountSync?.();
    this.stopAccountSync = null;
    localStorage.removeItem("jwt-token");
    this.stopMarketData();
    this.settingsVersion += 1;
    this.columnPreferencesVersion += 1;
    this.stopAuthCheck();

    this.setState({
      loggedIn: false,
      accountReady: false,
      planRequired: false,
      community: NO_COMMUNITY,
      accessUntilText: "",
      accountView: false,
      feedStatus: "offline",
      spotPrices: emptySpotPrices(),
      snapshotHeartbeat: emptySnapshotHeartbeat(),
      acDdSignals: { byTimeframe: {}, thresholds: {}, timeframes: [], contractMonth: null },
      swingAlerts: []
    });
    this.realtimeLotAlertKeys.clear();
  }

  startDashboardData = async () => {
    await this.getSettings();
    if (this.state.loggedIn) this.startMarketData();
  }

  getSettings = async () => {
    const version = this.settingsVersion;
    const columnVersion = this.columnPreferencesVersion;
    const json = await this.request("settings/", "GET", null, true, false);

    if (json.type === "success" && this.state.loggedIn && version === this.settingsVersion) {
      await new Promise(resolve => this.setState(previous => ({ settings: {
        ...json.settings,
        marketColumns: columnVersion === this.columnPreferencesVersion ? json.settings.marketColumns : previous.settings.marketColumns
      } }), resolve));
      this.loadSnapshotHistory();
      this.loadSnapshotHeartbeat();
      this.maybeShowAlertSetupPrompt();
    }
  }

  loadSnapshotHistory = async () => {
    const json = await this.request("snapshots/", "GET", null, true, false);

    if (json.type === "success") {
      const chartHistory = this.normalizeChartHistory(json.chartHistory || {});
      this.setState({ chartHistory }, () => {
        this.saveChartHistory(chartHistory);
        this.loadAcDdSignals();
      });
    }
  }

  loadSnapshotHeartbeat = async () => {
    const json = await this.request("snapshots/heartbeat/", "GET", null, true, false);

    if (json.type === "success") {
      this.setState({
        snapshotHeartbeat: {
          ...emptySnapshotHeartbeat(),
          ...(json.heartbeat || {})
        }
      });
    }
  }

  saveAcDdAlertKeys = () => {
    localStorage.setItem(ACDD_ALERT_STORAGE_KEY, JSON.stringify(Array.from(this.acDdAlertKeys).slice(-300)));
  }

  loadAcDdSignals = async () => {
    const timeframes = AC_DD_ALERT_TIMEFRAMES.map(([, minutes]) => minutes).join(",");
    const json = await this.request(`acdd/signals/?timeframes=${timeframes}`, "GET", null, true, false);

    if (json.type === "success") {
      const acDdSignals = {
        byTimeframe: json.byTimeframe || {},
        thresholds: json.thresholds || {},
        timeframes: json.timeframes || [],
        contractMonth: json.contractMonth || null
      };

      this.setState({ acDdSignals }, () => {
        this.processAcDdSignalAlerts(acDdSignals);
      });
    }
  }

  processAcDdSignalAlerts = acDdSignals => {
    const settings = this.state.settings || {};

    // A6: AC/DD and lot-swing sound alerts run only while an admin has swing alerts switched on.
    if (!settings.alertsEnabled || !getSwitches().swingAlerts) {
      return;
    }

    const byTimeframe = acDdSignals.byTimeframe || {};
    let alertKeysChanged = false;
    let newAcDdSignal = false;

    AC_DD_ALERT_TIMEFRAMES.forEach(([timeframeLabel, timeframeMinutes]) => {
      const indexResults = byTimeframe[String(timeframeMinutes)] || {};

      INDEX_KEYS.forEach(key => {
        const result = indexResults[key];
        if (!result) {
          return;
        }

        ["ce", "pe"].forEach(side => {
          const sideRows = (result[side] && result[side].rows) || [];

          sideRows.forEach(row => {
            const alertKey = `${timeframeLabel}-${key}-${row.symbol}-${row.time}-${row.signal}`;
            if (this.acDdAlertKeys.has(alertKey)) {
              return;
            }

            this.acDdAlertKeys.add(alertKey);
            alertKeysChanged = true;

            if (!this.acDdAlertsInitialized) {
              return;
            }

            newAcDdSignal = true;
          });
        });
      });
    });

    if (alertKeysChanged) {
      this.saveAcDdAlertKeys();
    }

    if (newAcDdSignal) {
      this.playAlertSound();
    }

    this.acDdAlertsInitialized = true;
  }

  maybeShowAlertSetupPrompt = () => {
    if (
      this.state.loggedIn &&
      getSwitches().swingAlerts &&
      !this.state.settings.alertsEnabled &&
      sessionStorage.getItem(ALERT_SETUP_DISMISSED_KEY) !== "true"
    ) {
      this.setState({ showAlertSetupPrompt: true });
    }
  }

  enableAlertsFromPrompt = async () => {
    this.unlockAlertSound();
    const nextSettings = {
      ...this.state.settings,
      alertsEnabled: true,
      alertLotThresholds: { ...DEFAULT_ALERT_LOT_THRESHOLDS, ...this.state.settings.alertLotThresholds }
    };

    this.setState({
      settings: nextSettings,
      showAlertSetupPrompt: false
    });
    await this.request("settings/save/", "POST", nextSettings);
    await this.getSettings();
  }

  dismissAlertSetupPrompt = () => {
    this.unlockAlertSound();
    sessionStorage.setItem(ALERT_SETUP_DISMISSED_KEY, "true");
    this.setState({ showAlertSetupPrompt: false });
  }

  handleSettingsChange = e => {
    const name = e.target.name;
    const val = e.target.type === "checkbox" ? e.target.checked : e.target.value;

    this.setState(prevState => {
      const newState = { ...prevState };
      const newSettings = { ...newState.settings };

      if (name.startsWith("alertLotThresholds.")) {
        newSettings.alertLotThresholds = { ...newSettings.alertLotThresholds, [name.split(".")[1]]: val };
      } else {
        newSettings[name] = val;
      }
      newState.settings = newSettings;

      return newState;
    });
  }

  handleSettingsSave = () => {
    const version = ++this.settingsVersion;
    const columnVersion = this.columnPreferencesVersion;
    const settings = { ...this.state.settings };
    this.stopMarketData();
    if (settings.alertsEnabled) this.unlockAlertSound();
    this.settingsSaveQueue = (this.settingsSaveQueue || Promise.resolve()).then(async () => {
      if (version !== this.settingsVersion || !this.state.loggedIn) return;
      const json = await this.request("settings/save/", "POST", settings);
      if (version !== this.settingsVersion || !this.state.loggedIn) return;
      if (json.type === "success") {
        await new Promise(resolve => this.setState(previous => ({ settings: {
          ...json.settings,
          marketColumns: columnVersion === this.columnPreferencesVersion ? json.settings.marketColumns : previous.settings.marketColumns
        } }), resolve));
        this.loadSnapshotHistory();
      }
      this.startMarketData();
    });
    return this.settingsSaveQueue;
  }

  handleMarketColumnsSave = async marketColumns => {
    const version = ++this.columnPreferencesVersion;
    const username = this.state.username;
    const json = await this.request("settings/columns/", "POST", { marketColumns }, false, false, true);
    if (json.type === "TokenException" || json.type === "UserException") this.handleLogout();
    if (json.type !== "success" || !this.state.loggedIn || this.state.username !== username || version !== this.columnPreferencesVersion) {
      throw new Error("Unable to save market columns");
    }
    await new Promise(resolve => this.setState(previous => ({
      settings: { ...previous.settings, marketColumns: json.marketColumns }
    }), resolve));
  }

  handleContractMonthChange = contractMonth => {
    if (!contractMonth || contractMonth === this.state.settings.contractMonth) {
      return;
    }

    this.stopMarketData();
    this.setState(prevState => ({
      settings: {
        ...prevState.settings,
        contractMonth
      },
      spotPrices: emptySpotPrices(),
      niftyData: emptyTickData(),
      bankniftyData: emptyTickData(),
      sensexData: emptyTickData()
    }), this.handleSettingsSave);
  }

  handleDashboardRefresh = async () => {
    this.stopMarketData();
    await this.getSettings();
    if (this.state.loggedIn) this.startMarketData();
  }

  getInstrumentSymbols = () => {
    const symbols = this.state.settings.symbols || {};

    return {
      nifty: symbols.nifty?.symbol || `NIFTY${getContractMonthCode(this.state.settings.niftyExpiry)}FUT`,
      banknifty: symbols.banknifty?.symbol || `BANKNIFTY${getContractMonthCode(this.state.settings.bankniftyExpiry)}FUT`,
      sensex: symbols.sensex?.symbol || `SENSEX${getContractMonthCode(this.state.settings.sensexExpiry)}FUT`
    };
  }

  getMinutesOfDay = timestamp => {
    return getMarketMinutesOfDay(timestamp);
  }

  isMarketTime = timestamp => {
    const minutes = this.getMinutesOfDay(timestamp);
    return minutes >= MARKET_OPEN_MINUTES && minutes <= MARKET_CLOSE_MINUTES;
  }

  getLatestSnapshotPoint = (key, symbol) => {
    const points = this.normalizeHistoryPoints(this.state.chartHistory[key] || []);

    return points
      .filter(point => (
        point.symbol === symbol &&
        getMarketDateKey(point.time) === getMarketDateKey(Date.now()) &&
        this.isMarketTime(point.time)
      ))
      .sort((a, b) => a.time - b.time)
      .slice(-1)[0];
  }

  processRealtimeLotSwingAlerts = updatedState => {
    const settings = this.state.settings || {};

    if (!settings.alertsEnabled || !getSwitches().swingAlerts) {
      return;
    }

    const symbols = this.getInstrumentSymbols();

    INDEX_KEYS.forEach(key => {
      const dataKey = INDEX_DATA_KEYS[key];
      if (!updatedState[dataKey]) {
        return;
      }

      const symbol = symbols[key];
      const currentData = this.state[dataKey];
      const currentNetLots = Number(currentData.lot);
      const indexLevel = Number(currentData.cmp);
      const alertTime = Number(currentData.lastUpdated) || Date.now();

      if (
        !symbol ||
        currentData.symbol !== symbol ||
        !Number.isFinite(currentNetLots) ||
        !Number.isFinite(indexLevel) ||
        !this.isMarketTime(alertTime)
      ) {
        return;
      }

      const previous = this.getLatestSnapshotPoint(key, symbol);
      if (!previous) {
        return;
      }

      const threshold = alertLotThreshold(settings, key);
      const swingLots = Number((currentNetLots - Number(previous.netLots)).toFixed(2));
      const absSwingLots = Math.abs(swingLots);
      if (absSwingLots < threshold) {
        return;
      }

      const direction = swingLots < 0 ? "down" : "up";
      const alertKey = `${key}-${symbol}-${previous.time}-${direction}-${threshold}`;
      if (this.realtimeLotAlertKeys.has(alertKey)) {
        return;
      }

      this.realtimeLotAlertKeys.add(alertKey);
      this.sendLotSwingAlert(key, previous, {
        symbol,
        indexLevel,
        netLots: currentNetLots,
        time: alertTime
      });
    });
  }

  sendLotSwingAlert = async (key, previous, current) => {
    const settings = this.state.settings || {};
    const threshold = alertLotThreshold(settings, key);
    const swingLots = Number((current.netLots - previous.netLots).toFixed(2));
    const absSwingLots = Math.abs(swingLots);

    if (!settings.alertsEnabled || absSwingLots < threshold) {
      return;
    }

    this.showLotSwingAlert({
      indexKey: key,
      previousTime: previous.time,
      indexName: INDEX_LABELS[key],
      symbol: current.symbol,
      indexLevel: current.indexLevel,
      previousNetLots: previous.netLots,
      currentNetLots: current.netLots,
      swingLots: swingLots,
      threshold: threshold,
      time: current.time
    });

    if (!settings.alertEmail) {
      return;
    }

    const json = await this.request("alerts/send/", "POST", {
      indexKey: key,
      indexName: INDEX_LABELS[key],
      symbol: current.symbol,
      indexLevel: current.indexLevel,
      previousNetLots: previous.netLots,
      currentNetLots: current.netLots,
      swingLots: swingLots,
      threshold: threshold
    }, false, false);

    if (json.type === "success") {
      toast.warning(`${INDEX_LABELS[key]} lot swing alert sent (${absSwingLots.toFixed(2)} lots).`, options);
    }
  }

  getLotSize = (key, symbol) => {
    const symbols = this.state.settings.symbols || {};
    const lotSize = Number(this.state.lots[symbol] || symbols[key]?.lotSize || 0);

    return Number.isFinite(lotSize) && lotSize > 0 ? lotSize : null;
  }

  formatTickData = (tick, lotSize, symbol) => {
    const avgTradedPrice = Number(tick.average_traded_price);
    const volumeTraded = Number(tick.volume_traded);
    const ratio = Number(tick.total_buy_quantity) / Number(tick.total_sell_quantity);

    return {
      symbol: symbol,
      cmp: tick.last_price,
      netChange: ((tick.change / 100) * tick.ohlc.close).toFixed(2),
      pctChange: tick.change.toFixed(2),
      vwap: Number.isFinite(avgTradedPrice) ? (tick.last_price - avgTradedPrice).toFixed(2) : "N/A",
      oi: tick.oi,
      oiDayHigh: tick.oi_day_high,
      oiDayLow: tick.oi_day_low,
      netDemand: (tick.total_buy_quantity - tick.total_sell_quantity).toFixed(2),
      ratio: Number.isFinite(ratio) ? ratio.toFixed(2) : "N/A",
      lotSize: lotSize || "N/A",
      lot: lotSize ? ((tick.total_buy_quantity - tick.total_sell_quantity) / lotSize).toFixed(2) : "N/A",
      open: tick.ohlc.open,
      high: tick.ohlc.high,
      low: tick.ohlc.low,
      volumeTraded: Number.isFinite(volumeTraded) ? volumeTraded : null,
      avgTradedPrice: Number.isFinite(avgTradedPrice) ? avgTradedPrice : null,
      lastUpdated: tick.receivedAt
    };
  }

  clearPendingTickState = () => {
    if (this.tickStateFrame !== null) {
      cancelFrame(this.tickStateFrame);
    }
    this.tickStateFrame = null;
    this.pendingTickState = {};
  }

  queueTickState = nextState => {
    const spotPrices = nextState.spotPrices ? {
      ...this.pendingTickState.spotPrices,
      ...nextState.spotPrices
    } : this.pendingTickState.spotPrices;
    this.pendingTickState = {
      ...this.pendingTickState,
      ...nextState,
      ...(spotPrices ? { spotPrices } : {})
    };

    if (this.tickStateFrame) {
      return;
    }

    this.tickStateFrame = requestFrame(() => {
      const pendingState = this.pendingTickState;
      this.pendingTickState = {};
      this.tickStateFrame = null;

      if (Object.keys(pendingState).length > 0) {
        this.setState(previous => ({
          ...pendingState,
          spotPrices: { ...previous.spotPrices, ...pendingState.spotPrices }
        }), () => {
          this.processRealtimeLotSwingAlerts(pendingState);
        });
      }
    });
  }

  stopMarketData = () => {
    this.connectionVersion += 1;
    clearTimeout(this.marketDataTimer);
    this.marketDataTimer = null;
    this.marketDataRequest?.abort();
    this.clearPendingTickState();
  }

  startMarketData = () => {
    this.stopMarketData();
    return this.pollMarketData(this.connectionVersion);
  }

  clearLiveData = () => {
    this.clearPendingTickState();
    this.setState({
      feedStatus: "offline",
      spotPrices: emptySpotPrices(),
      niftyData: emptyTickData(),
      bankniftyData: emptyTickData(),
      sensexData: emptyTickData()
    });
  }

  applyMarketData = json => {
    const nextState = { feedStatus: json.feedStatus, spotPrices: emptySpotPrices() };
    const symbols = json.symbols || {};
    INDEX_KEYS.forEach(key => {
      const contract = symbols[key];
      // Not live (market closed, feed stopped): the server sends the last ticks, so cards keep the last price.
      const tick = json.quotes?.[key];
      nextState[INDEX_DATA_KEYS[key]] = tick && contract
        ? this.formatTickData(tick, Number(contract.lotSize), contract.symbol)
        : emptyTickData();
      const price = Number(json.spotPrices?.[key]);
      nextState.spotPrices[key] = Number.isFinite(price) && price > 0 ? price : null;
    });
    // Contracts change a few times a month; replacing settings every second re-rendered the whole app.
    if (Object.keys(symbols).length && JSON.stringify(symbols) !== JSON.stringify(this.state.settings.symbols || {})) {
      this.setState(previous => ({ settings: { ...previous.settings, symbols } }));
    }
    this.queueTickState(nextState);
  }

  pollMarketData = async version => {
    if (version !== this.connectionVersion || !this.state.loggedIn) return;
    const month = this.state.settings.contractMonth || "current";
    const controller = new AbortController();
    this.marketDataRequest = controller;
    const timeout = setTimeout(() => controller.abort(), 8000);
    try {
      const json = await this.request(
        `market-data/?contractMonth=${month}`, "GET", null, false, false, true, controller.signal
      );
      if (version !== this.connectionVersion || !this.state.loggedIn) return;
      if (json.type === "TokenException" || json.type === "UserException") {
        this.handleLogout();
        return;
      }
      if (json.type === "success" && json.contractMonth === this.state.settings.contractMonth) {
        this.applyMarketData(json);
      } else if (json.type === "success") {
        this.clearLiveData();  // another contract month's prices never show under this one
      } else {
        this.setState({ feedStatus: "offline" });  // a failed request keeps the last prices on screen
      }
    } finally {
      clearTimeout(timeout);
      if (this.marketDataRequest === controller) this.marketDataRequest = null;
      if (version === this.connectionVersion && this.state.loggedIn) {
        this.marketDataTimer = setTimeout(() => this.pollMarketData(version), 1000);
      }
    }
  }

  renderAlertSetupPrompt = () => {
    if (!this.state.showAlertSetupPrompt) {
      return null;
    }

    return (
      <Dialog open onClose={this.dismissAlertSetupPrompt} aria-labelledby="alert-setup-title" maxWidth="xs" fullWidth>
        <DialogTitle id="alert-setup-title" sx={{ display: "flex", alignItems: "center", gap: 1.5, pr: 6 }}>
          <Box sx={{ width: 40, height: 40, flex: "none", borderRadius: "10px", display: "grid", placeItems: "center", bgcolor: "background.tint", color: "primary.main" }}>
            <BellRing size={20} aria-hidden="true" />
          </Box>
          Enable sound alerts?
          <IconButton onClick={this.dismissAlertSetupPrompt} aria-label="Close alert setup" sx={{ position: "absolute", right: 10, top: 10 }}><X size={18} /></IconButton>
        </DialogTitle>
        <DialogContent>
          <Typography variant="body2" sx={{ mb: 1.5 }}>
            A sound plays and the swing is highlighted in Swing alerts when a five-minute lot swing reaches {describeAlertThresholds(this.state.settings, this.formatAlertNumber)} lots, and for AC/DD option volume surges above {this.formatAlertNumber(AC_DD_VOLUME_ALERT_THRESHOLD_PCT)}%.
          </Typography>
          <Typography variant="body2" color="text.secondary">Email is optional and can be added later from Settings.</Typography>
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2.5 }}>
          <Button onClick={this.dismissAlertSetupPrompt}>Not now</Button>
          <Button variant="contained" onClick={this.enableAlertsFromPrompt}>Enable alerts</Button>
        </DialogActions>
      </Dialog>
    );
  }

  render() {
    let page = null;

    if (window.location.hash.startsWith("#mentor/")) {
      return <MentorView token={window.location.hash.slice("#mentor/".length)} />;
    }
    const legalPage = legalPageFromHash();
    if (legalPage) {
      return <LegalPage page={legalPage} />;
    }

    if (!this.state.loggedIn) {
      const visitor = visitorPage();
      page = visitor === "landing"
        ? <Suspense fallback={<div className="eq-empty" role="status">Loading…</div>}><Landing request={this.request} /></Suspense>
        : <LoginForm
          key={visitor}
          initialView={visitor}
          handleLogin={this.handleLogin}
          request={this.request}
          onToken={this.completeLogin}
        />

    } else if (!this.state.accountReady) {
      page = <div className="eq-empty" role="status">Loading your account…</div>;

    } else if (this.state.community.required) {
      page = <Suspense fallback={<div className="eq-empty" role="status">Loading…</div>}>
        <CommunityStep api={this.accountApi} link={this.state.community.link} accessUntilText={this.state.accessUntilText}
          onDone={this.handleCommunityDone} onLogout={this.handleLogout} />
      </Suspense>;

    } else if (this.state.planRequired && !this.state.accountView) {
      page = <Suspense fallback={<div className="eq-empty" role="status">Loading…</div>}>
        <ChoosePlan api={this.accountApi} email={this.state.email} onPaid={this.openTerminal} onCoupon={this.handleCoupon}
          onAccount={() => { window.location.hash = "settings"; this.setState({ accountView: true }); }} onLogout={this.handleLogout} />
      </Suspense>;

    } else {
      page = <MainPage
        showGuide
        planRequired={this.state.planRequired}
        onPlanChange={this.openTerminal}
        onCoupon={this.handleCoupon}
        request={this.request}
        URL={this.URL}
        username={this.state.username}
        handleLogout={this.handleLogout}

        settings={this.state.settings}
        handleSettingsSave={this.handleSettingsSave}
        handleSettingsChange={this.handleSettingsChange}
        handleContractMonthChange={this.handleContractMonthChange}
        handleMarketColumnsSave={this.handleMarketColumnsSave}
        handleDashboardRefresh={this.handleDashboardRefresh}

        niftyData={this.state.niftyData}
        bankniftyData={this.state.bankniftyData}
        sensexData={this.state.sensexData}
        spotPrices={this.state.spotPrices}
        feedStatus={this.state.feedStatus}
        chartHistory={this.state.chartHistory}
        snapshotHeartbeat={this.state.snapshotHeartbeat}
        acDdSignals={this.state.acDdSignals}
        swingAlerts={this.state.swingAlerts}
      />
    }

    return (
      <>
        {page}
        {this.renderAlertSetupPrompt()}
      </>
    );
  }
}

export default App;
