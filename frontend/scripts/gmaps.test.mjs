// Unit test for src/lib/gmaps.ts (the "Open in Google Maps" link).
// Runs the real TypeScript module: it is transpiled in memory with the
// project's own `typescript` dev dependency, so no test framework is needed.
// Run with `npm test` (CI runs it in the frontend job).
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import ts from "typescript";

const root = new URL("../", import.meta.url);

async function loadGmaps() {
  const src = readFileSync(new URL("src/lib/gmaps.ts", root), "utf8");
  const { outputText } = ts.transpileModule(src, {
    compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 },
  });
  return import("data:text/javascript;base64," + Buffer.from(outputText).toString("base64"));
}

const { googleMapsUrl, formatLatLon } = await loadGmaps();

test("URL for a known published candidate (Rathcroghan C01)", () => {
  // Read the committed batch so the test uses the real candidate geometry,
  // exactly as the static site does (GeoJSON Point is [lon, lat]).
  const fc = JSON.parse(
    readFileSync(new URL("../data/batches/rathcroghan-itm578-782-2026-12-29.geojson", root), "utf8"),
  );
  const f = fc.features.find((x) => x.properties.id === "rathcroghan-itm578-782-2026-12-29-C01");
  assert.ok(f, "candidate C01 is in the committed batch");
  const [lon, lat] = f.geometry.coordinates;
  assert.equal(
    googleMapsUrl(lat, lon),
    "https://www.google.com/maps/search/?api=1&query=53.787766,-8.328177",
  );
  assert.equal(formatLatLon(lat, lon), "53.787766, -8.328177");
});

test("rounds to 6 decimal places, lat before lon", () => {
  assert.equal(
    googleMapsUrl(53.1, -8),
    "https://www.google.com/maps/search/?api=1&query=53.100000,-8.000000",
  );
});

test("invalid coordinates give no link", () => {
  assert.equal(googleMapsUrl(NaN, -8), null);
  assert.equal(googleMapsUrl(53, Infinity), null);
  assert.equal(googleMapsUrl(91, 0), null);
});
