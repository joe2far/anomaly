// Low-confidence candidates are drawn smaller and fainter on the static map.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import ts from "typescript";
import { validateStyleMin } from "@maplibre/maplibre-gl-style-spec";

const root = new URL("../", import.meta.url);

async function load() {
  const src = readFileSync(new URL("src/static/candidateStyle.ts", root), "utf8");
  const { outputText } = ts.transpileModule(src, {
    compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 },
  });
  return import("data:text/javascript," + encodeURIComponent(outputText));
}

// Minimal evaluator for the expression subset used here.
function evaluate(expr, props, zoom) {
  if (!Array.isArray(expr)) return expr;
  const [op, ...args] = expr;
  if (op === "get") return props[args[0]];
  if (op === "zoom") return zoom;
  if (op === "coalesce") {
    for (const a of args) {
      const v = evaluate(a, props, zoom);
      if (v !== undefined && v !== null) return v;
    }
    return undefined;
  }
  if (op === "*") return args.map((a) => evaluate(a, props, zoom)).reduce((x, y) => x * y, 1);
  if (op === "interpolate") {
    const x = evaluate(args[1], props, zoom);
    const stops = args.slice(2);
    const v = (i) => evaluate(stops[i], props, zoom);
    if (x <= stops[0]) return v(1);
    for (let i = 2; i < stops.length; i += 2) {
      if (x <= stops[i]) {
        const t = (x - stops[i - 2]) / (stops[i] - stops[i - 2]);
        return v(i - 1) + t * (v(i + 1) - v(i - 1));
      }
    }
    return v(stops.length - 1);
  }
  throw new Error("unsupported op " + op);
}

test("low-confidence candidates are smaller and fainter", async () => {
  const s = await load();
  const radius = s.candidateRadius([[6, 3], [13, 6], [17, 10]]);
  const low = evaluate(radius, { confidence: 0.15 }, 13);
  const high = evaluate(radius, { confidence: 0.4 }, 13);
  assert.ok(low < high, `low ${low} should be smaller than high ${high}`);
  assert.equal(high, 6);
  assert.ok(evaluate(s.CONFIDENCE_OPACITY, { confidence: 0.15 }, 13) < evaluate(s.CONFIDENCE_OPACITY, { confidence: 0.4 }, 13));
  assert.equal(evaluate(s.CONFIDENCE_OPACITY, { confidence: 0.6 }, 13), 0.95);
  assert.ok(evaluate(radius, {}, 13) > 0, "missing confidence still draws a point");
});

test("static map uses the confidence styling on both candidate layers", () => {
  const src = readFileSync(new URL("src/static/StaticMap.tsx", root), "utf8");
  assert.equal((src.match(/candidateRadius\(\[\[6, 3\]/g) || []).length, 2);
  assert.equal((src.match(/"circle-opacity": CONFIDENCE_OPACITY/g) || []).length, 2);
});

test("candidate styling is valid MapLibre style", async () => {
  const s = await load();
  const style = {
    version: 8,
    sources: { candidates: { type: "geojson", data: { type: "FeatureCollection", features: [] } } },
    layers: [{
      id: "candidates-new",
      type: "circle",
      source: "candidates",
      paint: {
        "circle-radius": s.candidateRadius([[6, 3], [13, 6], [17, 10]]),
        "circle-opacity": s.CONFIDENCE_OPACITY,
        "circle-stroke-opacity": s.CONFIDENCE_OPACITY,
      },
    }],
  };
  assert.deepEqual(validateStyleMin(style).map((e) => e.message), []);
});
