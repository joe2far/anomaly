import react from "@vitejs/plugin-react";
import path from "node:path";
import { defineConfig } from "vite";
// @ts-ignore -- plain ESM helper shared with the CLI (node scripts/static-data.mjs)
import { staticDataPlugin } from "./scripts/static-data.mjs";
// @ts-ignore -- plain ESM helper (manifest + service worker for the installable static site)
import { pwaPlugin } from "./scripts/pwa.mjs";
// @ts-ignore -- plain ESM helper (analytics beacon only in the published static build)
import { analyticsPlugin } from "./scripts/analytics.mjs";
// @ts-ignore -- plain ESM helper (404.html: old /anomaly/ links redirect to the root)
import { legacyRedirectPlugin } from "./scripts/legacy-redirect.mjs";

// Two modes:
// - default (dev/build): local full-stack app, API proxied to the FastAPI backend.
// - "static" (`npm run dev:static` / `npm run build:static`): GitHub Pages site with
//   no backend, published at https://anomalymap.org/. VITE_STATIC=1 comes from
//   .env.static; the site is served under BASE_PATH (default /) and data/ is copied
//   into the build. It is also an installable PWA: manifest.webmanifest + sw.js
//   scoped to the base (scripts/pwa.mjs). The Cloudflare Web Analytics beacon in
//   index.html is kept only in `npm run build:static` (scripts/analytics.mjs); the
//   local app and the dev servers never load it.
export default defineConfig(({ command, mode }) => {
  if (mode === "static") {
    const outDir = path.resolve(__dirname, "dist-static");
    const raw = process.env.BASE_PATH || "/";
    const base = raw.endsWith("/") ? raw : `${raw}/`;
    return {
      base,
      plugins: [
        react(),
        staticDataPlugin({ outDir }),
        pwaPlugin(),
        legacyRedirectPlugin(),
        analyticsPlugin({ keep: command === "build" }),
      ],
      build: { outDir, emptyOutDir: true },
      server: { port: 5174 },
    };
  }
  return {
    plugins: [react(), analyticsPlugin({ keep: false })],
    server: {
      port: 5173,
      proxy: {
        "/api": "http://localhost:8000",
        "/cache": "http://localhost:8000",
      },
    },
  };
});
