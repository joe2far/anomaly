// Unit tests for the installable-app build helpers (scripts/pwa.mjs) and the
// service worker template's fetch routing (scripts/pwa-sw.js), with no browser.
// Run with `npm test`.
import assert from "node:assert/strict";
import { test } from "node:test";
import vm from "node:vm";
import { buildManifest, buildServiceWorker } from "./pwa.mjs";

test("manifest is installable and scoped to the base path", () => {
  for (const base of ["/anomaly/", "/other/path/"]) {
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
  const a = buildServiceWorker("/anomaly/", { "": "<html>1", "assets/a.js": "x" });
  const b = buildServiceWorker("/anomaly/", { "": "<html>2", "assets/a.js": "x" });
  const c = buildServiceWorker("/anomaly/", { "": "<html>1", "assets/a.js": "x" });
  assert.notEqual(a.version, b.version);
  assert.equal(a.version, c.version);
  assert.deepEqual(a.precache, ["", "assets/a.js"]);
});

// Load the generated worker in a sandbox and record which requests it answers.
function loadWorker(base) {
  const { source } = buildServiceWorker(base, { "": "<html>", "assets/a.js": "x", "manifest.webmanifest": "{}" });
  const listeners = {};
  const self = {
    location: { origin: "https://joe2far.github.io" },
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
  const { handled } = loadWorker("/anomaly/");
  const o = "https://joe2far.github.io";
  assert.ok(handled(`${o}/anomaly/`, "navigate"));
  assert.ok(handled(`${o}/anomaly/assets/a.js`));
  assert.ok(handled(`${o}/anomaly/data/manifest.json`));
  assert.ok(handled(`${o}/anomaly/data/batches/x.geojson`));
  assert.ok(handled(`${o}/anomaly/data/queue.csv`));
  assert.ok(handled(`${o}/anomaly/manifest.webmanifest`));
  // OpenStreetMap tiles and any other cross-origin request: untouched.
  assert.ok(!handled("https://tile.openstreetmap.org/6/30/20.png"));
  assert.ok(!handled("https://www.google.com/maps/search/?api=1&query=1,2", "navigate"));
  // Other GitHub Pages sites on the same origin, and non-GET requests: untouched.
  assert.ok(!handled(`${o}/other-project/`, "navigate"));
  assert.ok(!handled(`${o}/anomaly-other/x.js`));
  assert.ok(!handled(`${o}/anomaly/data/manifest.json`, "cors", "POST"));
  // Data files that are not app data (README, licence) go straight to the network.
  assert.ok(!handled(`${o}/anomaly/data/README.md`));
});

test("worker honours a BASE_PATH override", () => {
  const { handled } = loadWorker("/preview/");
  assert.ok(handled("https://joe2far.github.io/preview/data/manifest.json"));
  assert.ok(!handled("https://joe2far.github.io/anomaly/data/manifest.json"));
});
