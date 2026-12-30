// Installable-app (PWA) support for the static GitHub Pages build only.
//
// - Emits <base>manifest.webmanifest (start_url and scope = the Vite base, so a
//   BASE_PATH override just works) and links it from index.html.
// - Emits <base>sw.js from scripts/pwa-sw.js with the precache list (index.html,
//   hashed JS/CSS, public files such as icons) and a content hash as its version,
//   so every deploy that changes the shell installs a fresh worker.
// - In `npm run dev:static` the manifest is served but no worker is built or
//   registered (src/static/pwa.ts only registers in production builds).
// The local full-stack build does not use this plugin.
//
// No dependencies: plain Node + the Vite plugin API.

import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
export const SW_TEMPLATE = path.join(HERE, "pwa-sw.js");

// Matches the dark UI (Tailwind slate-900, the page and header background).
export const THEME_COLOUR = "#0f172a";

// Build outputs that are not part of the app shell: the GitHub Pages custom-domain
// file (public/CNAME) and the not-found/old-link redirect page (legacy-redirect.mjs).
export const NOT_PRECACHED = new Set(["CNAME", "404.html"]);

/** The web app manifest for a site served under `base` (e.g. "/" or "/preview/"). */
export function buildManifest(base) {
  return {
    id: base,
    name: "Anomaly · Ireland",
    short_name: "Anomaly",
    description:
      "AI-flagged landscape candidates from open Irish LiDAR. Unverified; not confirmed monuments.",
    lang: "en-IE",
    start_url: base,
    scope: base,
    display: "standalone",
    orientation: "any",
    theme_color: THEME_COLOUR,
    background_color: THEME_COLOUR,
    icons: [
      { src: `${base}icons/icon-192.png`, sizes: "192x192", type: "image/png", purpose: "any" },
      { src: `${base}icons/icon-512.png`, sizes: "512x512", type: "image/png", purpose: "any" },
      { src: `${base}icons/icon-maskable-192.png`, sizes: "192x192", type: "image/png", purpose: "maskable" },
      { src: `${base}icons/icon-maskable-512.png`, sizes: "512x512", type: "image/png", purpose: "maskable" },
    ],
  };
}

/**
 * sw.js source: the template with its config prepended. `files` maps each
 * precached path (relative to base; "" is index.html) to its contents, which
 * feed the version hash.
 */
export function buildServiceWorker(base, files) {
  const precache = Object.keys(files).sort();
  const h = crypto.createHash("sha256");
  for (const p of precache) h.update(p).update("\0").update(files[p]).update("\0");
  const template = fs.readFileSync(SW_TEMPLATE, "utf8");
  h.update(template);
  const version = h.digest("hex").slice(0, 12);
  const cfg = JSON.stringify({ base, version, precache });
  return { version, precache, source: `self.__ANOMALY_SW__ = ${cfg};\n${template}` };
}

function listFiles(dir, prefix = "") {
  if (!fs.existsSync(dir)) return [];
  const out = [];
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const rel = prefix ? `${prefix}/${e.name}` : e.name;
    if (e.isDirectory()) out.push(...listFiles(path.join(dir, e.name), rel));
    else out.push(rel);
  }
  return out;
}

/** Vite plugin (static mode only). */
export function pwaPlugin() {
  let base = "/";
  let publicDir = "";
  return {
    name: "anomaly-pwa",
    enforce: "post",
    configResolved(cfg) {
      base = cfg.base;
      publicDir = cfg.publicDir;
    },
    transformIndexHtml() {
      return [
        { tag: "link", attrs: { rel: "manifest", href: `${base}manifest.webmanifest` }, injectTo: "head" },
      ];
    },
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        if ((req.url ?? "").split("?")[0] !== `${base}manifest.webmanifest`) return next();
        res.setHeader("content-type", "application/manifest+json");
        res.end(JSON.stringify(buildManifest(base), null, 2));
      });
    },
    generateBundle(_opts, bundle) {
      const manifest = JSON.stringify(buildManifest(base), null, 2);
      this.emitFile({ type: "asset", fileName: "manifest.webmanifest", source: manifest });

      const files = { "manifest.webmanifest": manifest };
      for (const [name, item] of Object.entries(bundle)) {
        if (name.endsWith(".map")) continue;
        const key = name === "index.html" ? "" : name;
        files[key] = item.type === "chunk" ? item.code : item.source;
      }
      for (const rel of listFiles(publicDir)) {
        files[rel] = fs.readFileSync(path.join(publicDir, rel));
      }
      for (const rel of NOT_PRECACHED) delete files[rel];
      const sw = buildServiceWorker(base, files);
      this.emitFile({ type: "asset", fileName: "sw.js", source: sw.source });
    },
  };
}
