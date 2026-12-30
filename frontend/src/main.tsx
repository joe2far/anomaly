import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import React, { Suspense, lazy } from "react";
import ReactDOM from "react-dom/client";
import "./index.css";
import { registerServiceWorker } from "./static/pwa";

// Two builds from one code base:
// - local full-stack app (`npm run dev` / `npm run build`): talks to the FastAPI backend;
// - static GitHub Pages site (`npm run build:static`, VITE_STATIC=1): reads committed
//   data files only. VITE_STATIC is a build-time constant, so each build drops the other app.
const Root =
  import.meta.env.VITE_STATIC === "1"
    ? lazy(() => import("./static/StaticApp").then((m) => ({ default: m.StaticApp })))
    : lazy(() => import("./App").then((m) => ({ default: m.App })));

// Static site only: installable app (manifest + service worker, see scripts/pwa.mjs).
if (import.meta.env.VITE_STATIC === "1") registerServiceWorker();

const queryClient = new QueryClient({
  defaultOptions: { queries: { staleTime: 5_000 } },
});

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <Suspense fallback={null}>
        <Root />
      </Suspense>
    </QueryClientProvider>
  </React.StrictMode>
);
