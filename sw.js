self.__ANOMALY_SW__ = {"base":"/","version":"a6987aaed2c1","precache":["","assets/StaticApp-CGjupK_x.js","assets/StaticApp-CuCRB34y.css","assets/index-C8A9TP0w.js","assets/index-CvNK-ZGL.css","favicon.svg","icons/apple-touch-icon.png","icons/icon-192.png","icons/icon-512.png","icons/icon-maskable-192.png","icons/icon-maskable-512.png","manifest.webmanifest"]};
/* Anomaly · Ireland service worker (static GitHub Pages site only).
 *
 * Source template: frontend/scripts/pwa-sw.js. The build (scripts/pwa.mjs)
 * prepends `self.__ANOMALY_SW__ = { base, version, precache }` and writes it
 * to <outDir>/sw.js, so the worker is scoped to the Vite base (default /, the
 * root of https://anomalymap.org/; BASE_PATH overrides it).
 *
 * - App shell (index.html, hashed JS/CSS, manifest, icons) is precached per build.
 * - Navigations are network-first, so a new deploy is picked up on the next load;
 *   offline they fall back to the cached shell.
 * - data/*.json, data/*.geojson and data/queue.csv are network-first with a cached
 *   fallback, so new batches show up as soon as they are deployed.
 * - Cross-origin requests (OpenStreetMap tiles, Google Maps links, the Cloudflare
 *   Web Analytics beacon on static.cloudflareinsights.com and its reports to
 *   cloudflareinsights.com, ...) are never intercepted or cached here: the OSM tile
 *   usage policy forbids bulk caching or prefetching, so tiles get only the
 *   browser's normal HTTP caching.
 * - The site may share its origin with other apps (it used to live on the shared
 *   joe2far.github.io origin; a BASE_PATH build still could), so every cache name
 *   carries this app's scope and only those caches are ever deleted.
 */
/* global self, caches, URL, Response */
const CFG = self.__ANOMALY_SW__;
const BASE = new URL(CFG.base, self.location.origin).href; // e.g. https://host/anomaly/
const PREFIX = `anomaly-pwa:${new URL(BASE).pathname}:`;
const SHELL = `${PREFIX}shell-${CFG.version}`;
const DATA = `${PREFIX}data`;
const SHELL_URL = BASE; // index.html is cached under the scope URL itself

const DATA_RE = /^data\/(?:[^?#]+\.(?:json|geojson)|queue\.csv)$/;

self.addEventListener("install", (event) => {
  event.waitUntil(
    (async () => {
      const cache = await caches.open(SHELL);
      // `reload` bypasses the HTTP cache so a fresh deploy never precaches stale files.
      await cache.addAll(CFG.precache.map((p) => new Request(new URL(p, BASE).href, { cache: "reload" })));
      await self.skipWaiting();
    })(),
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    (async () => {
      const names = await caches.keys();
      // Only this app's own old shell caches; never other apps on the same origin.
      await Promise.all(
        names.filter((n) => n.startsWith(PREFIX) && n !== SHELL && n !== DATA).map((n) => caches.delete(n)),
      );
      await self.clients.claim();
    })(),
  );
});

// Try the network (revalidating with the server, not the HTTP cache), store a good
// response under `key`, and fall back to the cached copy when offline.
async function networkFirst(request, cacheName, key) {
  const cache = await caches.open(cacheName);
  try {
    // By URL: a navigate-mode Request cannot be re-wrapped with options.
    const res = await fetch(request.url, { cache: "no-cache", credentials: "same-origin" });
    if (res.ok) await cache.put(key, res.clone());
    return res;
  } catch (err) {
    const hit = await cache.match(key);
    if (hit) return hit;
    throw err;
  }
}

async function cacheFirst(request) {
  const hit = await caches.match(request, { ignoreSearch: true });
  if (hit) return hit;
  const res = await fetch(request);
  if (res.ok) (await caches.open(SHELL)).put(request, res.clone());
  return res;
}

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  // Leave cross-origin requests (map tiles, external links) and anything outside
  // this app's scope (other Pages sites on the same origin) completely alone.
  if (url.origin !== self.location.origin || !url.href.startsWith(BASE)) return;
  const rel = url.pathname.slice(new URL(BASE).pathname.length);

  if (req.mode === "navigate") {
    if (rel === "" || rel === "index.html") {
      event.respondWith(networkFirst(req, SHELL, SHELL_URL));
    }
    return;
  }
  if (DATA_RE.test(rel)) {
    event.respondWith(networkFirst(req, DATA, url.origin + url.pathname));
    return;
  }
  if (rel.startsWith("assets/") || rel.startsWith("icons/") || CFG.precache.includes(rel)) {
    event.respondWith(cacheFirst(req));
  }
});
