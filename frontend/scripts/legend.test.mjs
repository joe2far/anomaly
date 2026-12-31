// Keeps the About page legend in sync with the published data, pipeline and map.
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { test } from "node:test";
import ts from "typescript";

const root = new URL("../", import.meta.url);
const repo = new URL("../", root);
const read = (path, base = repo) => readFileSync(new URL(path, base), "utf8");

async function load(name) {
  const src = read("src/static/" + name + ".ts", root);
  const { outputText } = ts.transpileModule(src, {
    compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 },
  });
  return import("data:text/javascript;base64," + Buffer.from(outputText).toString("base64"));
}

const { LEGEND, CATEGORY_ALIASES } = await load("legend");
const { CATEGORY_COLOURS, categoryColour, FALLBACK_COLOUR } = await load("categories");

test("the legend explains every pipeline, data and map category", () => {
  const ids = LEGEND.map((e) => e.id);
  assert.equal(new Set(ids).size, ids.length, "duplicate legend categories");
  const aliases = Object.values(CATEGORY_ALIASES).flat();
  const known = new Set([...ids, ...aliases]);

  const expected = new Set(Object.keys(CATEGORY_COLOURS));
  const files = readdirSync(new URL("data/batches/", repo)).filter((f) => f.endsWith(".geojson"));
  for (const f of files) {
    for (const feature of JSON.parse(read("data/batches/" + f)).features) {
      expected.add(feature.properties.category);
    }
  }

  const weights = read("backend/anomaly/pipeline/aggregator.py").match(/CATEGORY_WEIGHTS[^=]*=\s*\{([^}]+)\}/);
  assert.ok(weights);
  for (const m of weights[1].matchAll(/"([a-z][a-z0-9_]*)"\s*:/g)) expected.add(m[1]);

  const prompt = read("claude_code/prompts/tile_analysis.md").split("## Categories")[1].split("\n## ")[0];
  const tick = String.fromCharCode(96);
  const prompted = [...prompt.matchAll(new RegExp("^- " + tick + "([a-z][a-z0-9_]*)" + tick, "gm"))];
  assert.ok(prompted.length > 0);
  for (const m of prompted) expected.add(m[1]);

  for (const c of expected) assert.ok(known.has(c), "missing legend entry for " + c);
  for (const e of LEGEND) {
    assert.ok(e.name.trim() && e.explanation.trim(), "incomplete legend entry " + e.id);
    assert.ok(!e.explanation.includes("\n"), "explanation should be one line: " + e.id);
    assert.equal(categoryColour(e.id), CATEGORY_COLOURS[e.id] ?? FALLBACK_COLOUR);
  }
  for (const key of Object.keys(CATEGORY_ALIASES)) assert.ok(ids.includes(key));
});
