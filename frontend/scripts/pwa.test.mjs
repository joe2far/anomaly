// Unit tests for the installable-app build helpers (scripts/pwa.mjs) and the
// service worker template's fetch routing (scripts/pwa-sw.js), with no browser.
// Run with `npm test`.
import assert from "node:assert/strict";
import { test } from "node:test";
import vm from "node:vm";
import { NOT_PRECACHED, buildManifest, buildServiceWorker } from "./pwa.mjs";

const ORIGIN = "https://anomalymap.org";

test("manifest is installable and scoped to the base path", () => {
  for (const base of ["/", "/other/path/"]) {
    const m = buildManifest(base);
    assert.equal(m.name, "Anomaly · Ireland");
    assert.equal(m.short_name, "Anomaly");
    assert.equal(m.start_url, base);
    assert.equal(m.scope, base);
    assert.equal(m.display, "standalone");
    assert.match(m.theme_color, /^#[0-9a-f]{6}$/);
    const sizes = (purpose) => m.icons.filter((i) => i.purpose === purpose).map((i) => i.sizes);
    assert.deepEqual(sizes("any"), ["192x192", "512x512"]);
    assert.deepEqual(sizes("maskable"), ["192x192", "512x512"]);
    for (const i of m.icons) assert.ok(i.src.startsWith(`${base}icons/`), i.src);
  }
});

test("service worker version changes when any shell file changes", () => {
  const a = buildServiceWorker("/", { "": "<html>1", "assets/a.js": "x" });
  const b = buildServiceWorker("/", { "": "<html>2", "assets/a.js": "x" });
  const c = buildServiceWorker("/", { "": "<html>1", "assets/a.js": "x" });
  assert.notEqual(a.version, b.version);
  assert.equal(a.version, c.version);
  assert.deepEqual(a.precache, ["", "assets/a.js"]);
});

test("CNAME and 404.html are never precached", () => {
  assert.deepEqual([...NOT_PRECACHED].sort(), ["404.html", "CNAME"]);
});

// Load the generated worker in a sandbox and record which requests it answers.
function loadWorker(base) {
  const { source } = buildServiceWorker(base, { "": "<html>", "assets/a.js": "x", "manifest.webmanifest": "{}" });
  const listeners = {};
  const self = {
    location: { origin: ORIGIN },
    addEventListener: (type, fn) => (listeners[type] = fn),
  };
  vm.runInNewContext(source, { self, URL, caches: {}, Request: class {}, Response: class {} });
  const handled = (url, mode = "cors", method = "GET") => {
    let responded = false;
    listeners.fetch({
      request: { url, mode, method },
      respondWith: (p) => {
        responded = true;
        p.catch(() => {}); // the sandbox has no Cache API; only routing is under test
      },
    });
    return responded;
  };
  return { handled, listeners };
}

test("worker only intercepts this app's own same-origin requests", () => {
  const { handled } = loadWorker("/");
  const o = ORIGIN;
  assert.ok(handled(`${o}/`, "navigate"));
  assert.ok(handled(`${o}/index.html`, "navigate"));
  assert.ok(handled(`${o}/assets/a.js`));
  assert.ok(handled(`${o}/data/manifest.json`));
  assert.ok(handled(`${o}/data/batches/x.geojson`));
  assert.ok(handled(`${o}/data/queue.csv`));
  assert.ok(handled(`${o}/manifest.webmanifest`));
  // OpenStreetMap tiles and any other cross-origin request: untouched.
  assert.ok(!handled("https://tile.openstreetmap.org/6/30/20.png"));
  assert.ok(!handled("https://www.google.com/maps/search/?api=1&query=1,2", "navigate"));
  // The old GitHub Pages origin is a different origin now: untouched.
  assert.ok(!handled("https://joe2far.github.io/anomaly/data/manifest.json"));
  // Non-GET requests: untouched.
  assert.ok(!handled(`${o}/data/manifest.json`, "cors", "POST"));
  // Data files that are not app data (README, licence) go straight to the network.
  assert.ok(!handled(`${o}/data/README.md`));
  // Old /anomaly/ links (answered by 404.html), the 404 page and CNAME: network only.
  assert.ok(!handled(`${o}/anomaly/`, "navigate"));
  assert.ok(!handled(`${o}/anomaly/index.html`, "navigate"));
  assert.ok(!handled(`${o}/404.html`, "navigate"));
  assert.ok(!handled(`${o}/CNAME`));
});

test("worker never intercepts or caches the Cloudflare Web Analytics beacon", () => {
  const { handled } = loadWorker("/");
  for (const mode of ["cors", "no-cors"]) {
    assert.ok(!handled("https://static.cloudflareinsights.com/beacon.min.js", mode));
    assert.ok(!handled("https://static.cloudflareinsights.com/beacon.min.js?token=x", mode));
  }
  assert.ok(!handled("https://cloudflareinsights.com/cdn-cgi/rum", "cors", "POST"));
  assert.ok(!handled("https://cloudflareinsights.com/cdn-cgi/rum"));
});

test("worker honours a BASE_PATH override", () => {
  const { handled } = loadWorker("/preview/");
  assert.ok(handled(`${ORIGIN}/preview/data/manifest.json`));
  assert.ok(!handled(`${ORIGIN}/data/manifest.json`));
  // Other apps on the same origin (sibling paths) are left alone.
  assert.ok(!handled(`${ORIGIN}/other-project/`, "navigate"));
  assert.ok(!handled(`${ORIGIN}/preview-other/x.js`));
});
