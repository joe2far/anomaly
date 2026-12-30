// Cloudflare Web Analytics (free, cookieless) for the published static site only.
//
// index.html carries the beacon snippet for https://anomalymap.org/ (site token is
// public by design; see OPS.md). This plugin removes it everywhere else: the local
// full-stack app (local-first, no third-party calls) and both dev servers, so
// localhost visits are never sent to Cloudflare. Only `npm run build:static` keeps it.
//
// The service worker never intercepts or caches the beacon: it ignores every
// cross-origin request (scripts/pwa-sw.js; tested in scripts/pwa.test.mjs).

export const BEACON_HOST = "static.cloudflareinsights.com";

// The whole <script ...beacon.min.js...></script> element, plus its line break.
const BEACON_RE = /[ \t]*<script\b[^>]*static\.cloudflareinsights\.com[^>]*><\/script>[ \t]*\r?\n?/g;

/** index.html without the analytics beacon. */
export function stripBeacon(html) {
  return html.replace(BEACON_RE, "");
}

/** Vite plugin: keep the beacon only when `keep` is true (static production build). */
export function analyticsPlugin({ keep }) {
  return {
    name: "anomaly-analytics",
    transformIndexHtml: {
      order: "pre",
      handler: (html) => (keep ? html : stripBeacon(html)),
    },
  };
}
