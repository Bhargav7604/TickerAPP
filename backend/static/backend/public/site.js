/* Samatryx Terminal public website (21 Dec 2026): cookie choice, tracking tags loaded only after consent,
   conversion events (WhatsApp, calls, forms, sign-ups, purchases) and the short forms. Used by the server-rendered
   pages and by the landing page of the app, so it builds its own cookie bar when the page has none. */
(function () {
  "use strict";
  var KEY = "samatryx.cookieConsent.v1";
  var UTM = "samatryx.utm.v1";
  var loaded = false;
  var config = null;
  window.dataLayer = window.dataLayer || [];
  function gtag() { window.dataLayer.push(arguments); }
  window.gtag = window.gtag || gtag;
  // Google consent mode: everything denied until the visitor accepts.
  window.gtag("consent", "default", { ad_storage: "denied", analytics_storage: "denied", ad_user_data: "denied", ad_personalization: "denied", wait_for_update: 500 });

  function choice() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  function remember(value) { try { localStorage.setItem(KEY, value); } catch (e) { /* private mode */ } }

  function addScript(src) {
    var s = document.createElement("script");
    s.async = true;
    s.src = src;
    document.head.appendChild(s);
  }

  function loadTags() {
    if (loaded || !config) return;
    loaded = true;
    window.gtag("consent", "update", { ad_storage: "granted", analytics_storage: "granted", ad_user_data: "granted", ad_personalization: "granted" });
    if (config.gtm) {
      window.dataLayer.push({ "gtm.start": Date.now(), event: "gtm.js" });
      addScript("https://www.googletagmanager.com/gtm.js?id=" + encodeURIComponent(config.gtm));
    }
    if (config.ga4) {
      addScript("https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(config.ga4));
      window.gtag("js", new Date());
      window.gtag("config", config.ga4, { anonymize_ip: true });
    }
    if (config.pixel && !window.fbq) {
      var fbq = window.fbq = function () { fbq.callMethod ? fbq.callMethod.apply(fbq, arguments) : fbq.queue.push(arguments); };
      fbq.push = fbq; fbq.loaded = true; fbq.version = "2.0"; fbq.queue = [];
      addScript("https://connect.facebook.net/en_US/fbevents.js");
      window.fbq("init", config.pixel);
      window.fbq("track", "PageView");
    }
  }

  var PIXEL = { generate_lead: "Lead", sign_up: "CompleteRegistration", purchase: "Purchase", whatsapp_click: "Contact", phone_click: "Contact" };
  /* One call for every conversion. Nothing leaves the browser unless the visitor accepted cookies. */
  window.samatryxTrack = function (name, params) {
    params = params || {};
    window.dataLayer.push(Object.assign({ event: name }, params));
    if (!loaded) return;
    if (config && config.ga4) window.gtag("event", name, params);
    if (config && config.pixel && window.fbq && PIXEL[name]) window.fbq("track", PIXEL[name], params.value ? { value: params.value, currency: params.currency || "INR" } : {});
  };

  function banner() {
    var bar = document.querySelector(".consent");
    if (bar) return bar;
    bar = document.createElement("div");
    bar.className = "consent samatryx-consent";
    bar.setAttribute("role", "region");
    bar.setAttribute("aria-label", "Cookie choice");
    bar.hidden = true;
    bar.innerHTML = '<p>We use cookies for analytics and ads only if you agree. Necessary storage keeps you signed in. <a href="/#legal/privacy">Privacy</a></p>' +
      '<div><button type="button" class="btn btn-ghost-dark" data-consent="denied">Only necessary</button><button type="button" class="btn btn-primary" data-consent="granted">Accept analytics</button></div>';
    document.body.appendChild(bar);
    return bar;
  }

  function setChoice(value) {
    remember(value);
    banner().hidden = true;
    if (value === "granted") loadTags();
    else if (loaded) window.location.reload();   // switching off: start again without the tags
  }

  function captureUtm() {
    var params = new URLSearchParams(window.location.search);
    var found = {};
    ["source", "medium", "campaign", "term", "content"].forEach(function (k) { if (params.get("utm_" + k)) found[k] = params.get("utm_" + k); });
    ["gclid", "fbclid"].forEach(function (k) { if (params.get(k)) found[k] = params.get(k); });
    try {
      if (Object.keys(found).length) sessionStorage.setItem(UTM, JSON.stringify(found));
      return JSON.parse(sessionStorage.getItem(UTM) || "{}");
    } catch (e) { return found; }
  }

  function trackName(link) {
    if (link.dataset.track) return link.dataset.track;
    var href = link.getAttribute("href") || "";
    if (/^tel:/.test(href)) return "phone_click";
    if (/wa\.me|whatsapp\.com/.test(href)) return "whatsapp_click";
    return "";
  }

  function submit(form, event) {
    event.preventDefault();
    var kind = form.dataset.form;
    var error = form.querySelector(".form-error");
    var data = {};
    new FormData(form).forEach(function (value, key) { data[key] = value; });
    data.consent = !!form.querySelector('input[name="consent"]:checked');
    data.page = window.location.pathname;
    data.utm = captureUtm();
    var button = form.querySelector('button[type="submit"]');
    if (button) button.disabled = true;
    fetch(kind === "lead" ? "/api/leads/" : "/api/newsletter/", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) })
      .then(function (r) { return r.json().catch(function () { return { type: "error" }; }); })
      .then(function (body) {
        if (body.type !== "success") throw new Error(body.message || "Something went wrong. Please message us on WhatsApp.");
        window.samatryxTrack("generate_lead", { form: kind === "lead" ? (data.kind || "callback") : "newsletter", page: data.page });
        window.location.href = body.thankYou || "/thank-you/";
      })
      .catch(function (e) {
        if (button) button.disabled = false;
        if (error) { error.textContent = e.message || "Something went wrong. Please message us on WhatsApp."; error.hidden = false; }
      });
  }

  function start() {
    captureUtm();
    var body = document.body;
    var ready = body.hasAttribute("data-ga4") ? Promise.resolve({ ga4: body.dataset.ga4, gtm: body.dataset.gtm, pixel: body.dataset.pixel })
      : fetch("/api/site-config/").then(function (r) { return r.json(); }).catch(function () { return {}; });
    ready.then(function (values) {
      config = values || {};
      var anyTag = config.ga4 || config.gtm || config.pixel;
      var saved = choice();
      if (saved === "granted") loadTags();
      else if (!saved && anyTag) banner().hidden = false;   // no tags configured: nothing to ask about
    });
    document.addEventListener("click", function (event) {
      var consent = event.target.closest("[data-consent]");
      if (consent) { setChoice(consent.dataset.consent); return; }
      if (event.target.closest("[data-consent-open]")) { banner().hidden = false; return; }
      if (event.target.closest("[data-print]")) { window.print(); return; }
      var link = event.target.closest("a[href]");
      var name = link && trackName(link);
      if (name) window.samatryxTrack(name, { link_url: link.href, page: window.location.pathname });
    });
    document.addEventListener("submit", function (event) {
      if (event.target.matches("form[data-form]")) submit(event.target, event);
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
