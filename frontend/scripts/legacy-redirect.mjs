// Old links: until 30 Dec 2026 the site lived at https://joe2far.github.io/anomaly/.
// With the custom domain, GitHub redirects joe2far.github.io/anomaly/<path> directly
// to https://anomalymap.org/<path>. As a fallback for requests to
// https://anomalymap.org/anomaly/<path>, GitHub Pages serves the root 404.html, which sends /anomaly/<path>?<query>#<hash>
// on to /<path>?<query>#<hash> (shared candidate links are #/c/<id>, so they survive).
// Any other missing path shows a short "not found" page linking to the map.
//
// Only emitted when the static build is served from the root (base "/"). The page
// is not precached by the service worker (scripts/pwa.mjs), and the worker never
// answers navigations other than the app shell, so it cannot interfere.

export const LEGACY_PREFIX = "/anomaly/";

/** Map an old /anomaly/... path to its new root path, or null if it is not one. */
export function legacyTarget(pathname, base = "/") {
  const p = pathname === LEGACY_PREFIX.slice(0, -1) ? LEGACY_PREFIX : pathname;
  if (!p.startsWith(LEGACY_PREFIX)) return null;
  // Only ever redirect within this site, even for paths like /anomaly//example.com.
  return base + p.slice(LEGACY_PREFIX.length).replace(/^[/\\]+/, "");
}

/** The 404.html source for a site served under `base`. */
export function buildNotFoundPage(base = "/") {
  const fn = legacyTarget.toString();
  return `<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="robots" content="noindex" />
    <title>Anomaly · Ireland</title>
    <script>
      (function () {
        var LEGACY_PREFIX = ${JSON.stringify(LEGACY_PREFIX)};
        ${fn.replace(/\n/g, "\n        ")}
        var t = legacyTarget(window.location.pathname, ${JSON.stringify(base)});
        if (t !== null) window.location.replace(t + window.location.search + window.location.hash);
      })();
    </script>
    <style>
      body { margin: 0; min-height: 100vh; display: grid; place-items: center;
             background: #0f172a; color: #e2e8f0; font: 16px/1.5 system-ui, sans-serif; }
      a { color: #67e8f9; }
    </style>
  </head>
  <body>
    <p>Page not found. <a href="${base}">Go to the Anomaly · Ireland map</a>.</p>
  </body>
</html>
`;
}

/** Vite plugin (static mode): emit 404.html when the site is served from the root. */
export function legacyRedirectPlugin() {
  let base = "/";
  return {
    name: "anomaly-legacy-redirect",
    apply: "build",
    configResolved(cfg) {
      base = cfg.base;
    },
    generateBundle() {
      if (base !== "/") return;
      this.emitFile({ type: "asset", fileName: "404.html", source: buildNotFoundPage(base) });
    },
  };
}
