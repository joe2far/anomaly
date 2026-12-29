// Copy the published data (repo data/) into a static site build, and serve it
// in `npm run dev:static`. Only the public files are copied: the manifest,
// batch GeoJSONs, the queue, the schemas, the README and the data licence.
// The local run DB, caches, run folders and SMR sources (gitignored) never are.
//
// Usage as a script:  node scripts/static-data.mjs [outDir]   (default dist-static)

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
export const REPO_DATA_DIR = path.resolve(HERE, "..", "..", "data");

const TOP_FILES = ["manifest.json", "queue.csv", "LICENSE", "README.md"];
const DIRS = { batches: ".geojson", schema: ".json" };

/** Relative paths (posix) of every data file published with the site. */
export function listStaticDataFiles(dataDir = REPO_DATA_DIR) {
  const out = [];
  for (const f of TOP_FILES) if (fs.existsSync(path.join(dataDir, f))) out.push(f);
  for (const [dir, ext] of Object.entries(DIRS)) {
    const d = path.join(dataDir, dir);
    if (!fs.existsSync(d)) continue;
    for (const f of fs.readdirSync(d).sort()) if (f.endsWith(ext)) out.push(`${dir}/${f}`);
  }
  if (!out.includes("manifest.json")) throw new Error(`no manifest.json in ${dataDir}`);
  return out;
}

/** Copy data files to <outDir>/data/ and add .nojekyll. Returns the copied paths. */
export function copyStaticData(outDir, dataDir = REPO_DATA_DIR) {
  const files = listStaticDataFiles(dataDir);
  const target = path.join(outDir, "data");
  fs.rmSync(target, { recursive: true, force: true });
  for (const rel of files) {
    const dest = path.join(target, rel);
    fs.mkdirSync(path.dirname(dest), { recursive: true });
    fs.copyFileSync(path.join(dataDir, rel), dest);
  }
  fs.writeFileSync(path.join(outDir, ".nojekyll"), "");
  return files;
}

const TYPES = {
  ".json": "application/json",
  ".geojson": "application/geo+json",
  ".csv": "text/csv; charset=utf-8",
  ".md": "text/markdown; charset=utf-8",
  "": "text/plain; charset=utf-8",
};

/** Vite plugin: dev-server middleware for <base>data/* and a post-build copy. */
export function staticDataPlugin({ outDir, dataDir = REPO_DATA_DIR }) {
  let base = "/";
  return {
    name: "anomaly-static-data",
    configResolved(cfg) {
      base = cfg.base;
    },
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        const url = (req.url ?? "").split("?")[0];
        const prefix = `${base}data/`;
        if (!url.startsWith(prefix)) return next();
        const rel = decodeURIComponent(url.slice(prefix.length));
        if (!listStaticDataFiles(dataDir).includes(rel)) {
          res.statusCode = 404;
          return res.end("not found");
        }
        res.setHeader("content-type", TYPES[path.extname(rel)] ?? "application/octet-stream");
        fs.createReadStream(path.join(dataDir, rel)).pipe(res);
      });
    },
    closeBundle() {
      const files = copyStaticData(outDir, dataDir);
      console.log(`anomaly-static-data: copied ${files.length} data files to ${path.join(outDir, "data")}`);
    },
  };
}

if (process.argv[1] && fileURLToPath(import.meta.url) === path.resolve(process.argv[1])) {
  const outDir = path.resolve(process.argv[2] ?? path.join(HERE, "..", "dist-static"));
  const files = copyStaticData(outDir);
  console.log(`copied ${files.length} data files to ${path.join(outDir, "data")}`);
}
