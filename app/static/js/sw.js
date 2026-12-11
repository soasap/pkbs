/* PKBS app on the phone (D62). Keeps a copy of the look (CSS, icons) for when there is no internet;
   with internet it always takes the newest from the server, so changes show at once.
   Pages always come fresh from the server, so private data is never stored on the phone.
   When there is no internet, a small "You are offline" page shows instead. */
const CACHE = "pkbs-v2";
const KEEP = ["/static/css/pkbs.css", "/static/img/favicon.svg", "/static/img/app-192.png"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(KEEP)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin === location.origin && url.pathname.startsWith("/static/")) {
    e.respondWith(fetch(req).then((res) => {
      const copy = res.clone();
      caches.open(CACHE).then((c) => c.put(req, copy));
      return res;
    }).catch(() => caches.match(req)));
    return;
  }
  if (req.mode === "navigate") {
    e.respondWith(fetch(req).catch(() => new Response(
      '<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1"><title>PKBS</title>' +
      '<body style="font-family:sans-serif;background:#fff8ef;color:#3a2a20;text-align:center;padding:60px 20px">' +
      '<h1 style="color:#8a1c2b">You are offline</h1><p>Please check your internet and try again.</p>' +
      '<button onclick="location.reload()" style="padding:10px 18px;border-radius:20px;border:0;background:#8a1c2b;color:#fff">Try again</button>',
      { headers: { "Content-Type": "text/html" } })));
  }
});
