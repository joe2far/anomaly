// Tests for the custom-domain site pieces: the Cloudflare Web Analytics beacon
// (scripts/analytics.mjs), the CNAME file and the old-link 404 redirect
// (scripts/legacy-redirect.mjs). Run with `npm test`.
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import vm from "node:vm";
import { stripBeacon } from "./analytics.mjs";
import { buildNotFoundPage, legacyTarget } from "./legacy-redirect.mjs";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const INDEX = fs.readFileSync(path.join(ROOT, "index.html"), "utf8");

test("public/CNAME names the custom domain", () => {
  assert.equal(fs.readFileSync(path.join(ROOT, "public", "CNAME"), "utf8").trim(), "anomalymap.org");
});

test("index.html carries the Cloudflare beacon, and stripBeacon removes only it", () => {
  assert.match(INDEX, /<script defer src='https:\/\/static\.cloudflareinsights\.com\/beacon\.min\.js'/);
  assert.match(INDEX, /"token": "f3a1af094b424ac8a864fcd14ce6817f"/);
  const stripped = stripBeacon(INDEX);
  assert.doesNotMatch(stripped, /cloudflareinsights/);
  assert.equal(INDEX.split("\n").length - stripped.split("\n").length, 1);
  assert.match(stripped, /<script type="module" src="\/src\/main\.tsx"><\/script>/);
});

test("legacyTarget maps old /anomaly/ paths to the root", () => {
  assert.equal(legacyTarget("/anomaly/"), "/");
  assert.equal(legacyTarget("/anomaly"), "/");
  assert.equal(legacyTarget("/anomaly/index.html"), "/index.html");
  assert.equal(legacyTarget("/anomaly/data/manifest.json"), "/data/manifest.json");
  assert.equal(legacyTarget("/missing"), null);
  assert.equal(legacyTarget("/anomaly-other/"), null);
  assert.equal(legacyTarget("/"), null);
});

// Run the 404 page's inline script with a fake location and return where it went.
function redirectFrom(href) {
  const html = buildNotFoundPage("/");
  const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
  const u = new URL(href);
  let went = null;
  const location = {
    pathname: u.pathname,
    search: u.search,
    hash: u.hash,
    replace: (to) => (went = to),
  };
  vm.runInNewContext(script, { window: { location } });
  return went;
}

test("404.html sends old links on, keeping query and hash", () => {
  const o = "https://anomalymap.org";
  assert.equal(redirectFrom(`${o}/anomaly/`), "/");
  assert.equal(redirectFrom(`${o}/anomaly`), "/");
  assert.equal(redirectFrom(`${o}/anomaly/#/c/abc%20123`), "/#/c/abc%20123");
  assert.equal(redirectFrom(`${o}/anomaly/#/about`), "/#/about");
  assert.equal(redirectFrom(`${o}/anomaly/data/queue.csv?x=1`), "/data/queue.csv?x=1");
  // Real misses stay on the not-found page.
  assert.equal(redirectFrom(`${o}/nope`), null);
  assert.equal(redirectFrom(`${o}/anomalyx/`), null);
});

test("404.html links back to the map and is not indexed", () => {
  const html = buildNotFoundPage("/");
  assert.match(html, /<a href="\/">Go to the Anomaly · Ireland map<\/a>/);
  assert.match(html, /<meta name="robots" content="noindex" \/>/);
});

test("legacy redirects always stay on this site", () => {
  for (const path of ["/anomaly//example.com", "/anomaly/\\example.com", "/anomaly///example.com/x"]) {
    const target = legacyTarget(new URL("https://anomalymap.org" + path).pathname);
    assert.equal(new URL(target, "https://anomalymap.org").origin, "https://anomalymap.org");
    const went = redirectFrom("https://anomalymap.org" + path);
    assert.equal(new URL(went, "https://anomalymap.org").origin, "https://anomalymap.org");
  }
});
