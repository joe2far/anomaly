import react from "@vitejs/plugin-react";
import path from "node:path";
import { defineConfig } from "vite";
// @ts-ignore -- plain ESM helper shared with the CLI (node scripts/static-data.mjs)
import { staticDataPlugin } from "./scripts/static-data.mjs";
// @ts-ignore -- plain ESM helper (manifest + service worker for the installable static site)
import { pwaPlugin } from "./scripts/pwa.mjs";

// Two modes:
// - default (dev/build): local full-stack app, API proxied to the FastAPI backend.
// - "static" (`npm run dev:static` / `npm run build:static`): GitHub Pages site with
//   no backend. VITE_STATIC=1 comes from .env.static; the site is served under
//   BASE_PATH (default /anomaly/) and data/ is copied into the build. It is also an
//   installable PWA: manifest.webmanifest + sw.js scoped to the base (scripts/pwa.mjs).
export default defineConfig(({ mode }) => {
  if (mode === "static") {
    const outDir = path.resolve(__dirname, "dist-static");
    const base = process.env.BASE_PATH ?? "/anomaly/";
    return {
      base: base.endsWith("/") ? base : `${base}/`,
      plugins: [react(), staticDataPlugin({ outDir }), pwaPlugin()],
      build: { outDir, emptyOutDir: true },
      server: { port: 5174 },
    };
  }
  return {
    plugins: [react()],
    server: {
      port: 5173,
      proxy: {
        "/api": "http://localhost:8000",
        "/cache": "http://localhost:8000",
      },
    },
  };
});
