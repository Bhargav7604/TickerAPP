/* C4: lets Samatryx Terminal be installed on a phone. Pages load from the network first; the saved copy is used only
   when the phone is offline. Prices and account data (/api/), the admin site, the internal pages (/backend/) and the
   Index desk frame are never stored here. */
const CACHE = "samatryx-shell-v3";
const SHELL = ["/", "/index.html", "/site.webmanifest", "/favicon.svg", "/android-chrome-192x192.png", "/android-chrome-512x512.png", "/static/theme-init.js"];
const SKIP = ["/api/", "/admin", "/backend/", "/index-desk.html", "/ws", "/media/"];
const MAX_FILES = 80;

self.addEventListener("install", event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", event => {
  event.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(key => key !== CACHE).map(key => caches.delete(key))))
    .then(() => self.clients.claim()));
});

async function remember(request, response) {
  if (!response || !response.ok || response.type !== "basic") return response;
  const cache = await caches.open(CACHE);
  await cache.put(request, response.clone());
  const keys = await cache.keys();
  if (keys.length > MAX_FILES) await Promise.all(keys.slice(0, keys.length - MAX_FILES).map(key => cache.delete(key)));
  return response;
}

self.addEventListener("fetch", event => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.method !== "GET" || url.origin !== self.location.origin || SKIP.some(path => url.pathname.startsWith(path))) return;
  if (request.mode === "navigate") {
    event.respondWith(fetch(request).then(response => remember("/index.html", response))
      .catch(() => caches.match("/index.html")));
    return;
  }
  // Built files have the content hash in their name, so a stored copy is always the right one.
  if (url.pathname.startsWith("/static/")) {
    event.respondWith(caches.match(request).then(saved => saved || fetch(request).then(response => remember(request, response))));
  }
});
