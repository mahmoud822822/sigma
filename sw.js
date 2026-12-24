const CACHE = "sigma-v261";
const PRECACHE_URLS = [
  "./",
  "./index.html",
  "./style.css",
  "./sigma_ai.css?v=261",
  "./app.js?v=261",
  "./sigma_ai_config.js?v=261",
  "./sigma_ai.js?v=261",
  "./manifest.json",
  "./predictions.json",
  "./data/ai_context.json",
  "./data/accuracy_card.json",
  "./data/health.json",
  "./data/sigma_site.json"
];

function cacheKey(request) {
  try {
    const url = new URL(request.url);
    if (url.origin !== self.location.origin) return request;
    return url.origin + url.pathname;
  } catch (e) {
    return request;
  }
}

self.addEventListener("install", e => {
  self.skipWaiting();
  e.waitUntil(
    caches.open(CACHE).then(cache =>
      Promise.allSettled(
        PRECACHE_URLS.map(url =>
          fetch(url, { cache: "no-cache" })
            .then(res => (res && res.ok ? cache.put(cacheKey(new Request(new URL(url, self.location.href).href)), res) : null))
            .catch(() => null)
        )
      )
    )
  );
});

self.addEventListener("activate", e => {
  e.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", e => {
  if (e.request.method !== "GET") return;
  const reqUrl = new URL(e.request.url);
  if (reqUrl.origin !== self.location.origin) return;

  e.respondWith(
    fetch(e.request)
      .then(res => {
        if (res && res.ok) {
          const copy = res.clone();
          caches.open(CACHE).then(cache => cache.put(cacheKey(e.request), copy)).catch(() => {});
        }
        return res;
      })
      .catch(async () => {
        const direct = await caches.match(cacheKey(e.request));
        if (direct) return direct;
        const loose = await caches.match(e.request, { ignoreSearch: true });
        if (loose) return loose;
        if (e.request.mode === "navigate") {
          return (
            (await caches.match("./index.html", { ignoreSearch: true })) ||
            (await caches.match("./", { ignoreSearch: true })) ||
            new Response(
              '<!DOCTYPE html><html lang="ar" dir="rtl"><meta charset="utf-8"><body style="background:#07111f;color:#e5e7eb;font-family:sans-serif;padding:24px;text-align:center"><h1>سيجما · وضع عدم الاتصال</h1><p>النسخة غير محفوظة بعد. اتصل بالإنترنت أول مرة لتحميل البيانات.</p><p dir="ltr">🧠 Mahmoud Emad</p></body></html>',
              { status: 200, headers: { "Content-Type": "text/html; charset=utf-8" } }
            )
          );
        }
        return new Response("", { status: 503, statusText: "Offline" });
      })
  );
});