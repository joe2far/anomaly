"""FastAPI application factory.

Exposes:
- /api/health
- /api/runs (POST create, GET list, GET detail, GET stream SSE)
- /api/findings (GET by run, GET detail)
- /api/feedback (POST verdict)
- /api/attribution (GET licence + attribution per source)
- /tiles/{name}/{path} (static-ish serving of cached imagery)

CORS is wide open by design — this is a local-only tool. If you ever expose
this to a network, tighten it.
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from anomaly.api.routes import feedback, findings, meta, runs
from anomaly.db import init_db
from anomaly.settings import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.ensure_dirs()
    init_db()
    yield


_ROOT_HTML = """<!doctype html>
<html><head><title>Anomaly · backend</title>
<style>
 body{font-family:ui-sans-serif,system-ui,-apple-system,Segoe UI,Roboto,sans-serif;
      background:#0f172a;color:#f1f5f9;padding:48px;max-width:680px;margin:0 auto;}
 h1{color:#22d3ee;margin-bottom:8px;} code{background:#1e293b;padding:2px 6px;border-radius:4px;}
 a{color:#22d3ee;} ul{line-height:1.8;}
</style></head>
<body>
<h1>Anomaly · backend</h1>
<p>This is the FastAPI backend on port 8000. The UI lives on a separate port.</p>
<ul>
  <li>Open the app: <a href="http://localhost:5173">http://localhost:5173</a> — make sure the
      frontend dev server is running (<code>make dev</code> starts both).</li>
  <li>API docs: <a href="/docs">/docs</a></li>
  <li>Health: <a href="/api/health">/api/health</a></li>
  <li>Attribution: <a href="/api/attribution">/api/attribution</a></li>
  <li>Settings: <a href="/api/settings">/api/settings</a></li>
  <li>Runs: <a href="/api/runs">/api/runs</a></li>
</ul>
<p style="color:#64748b;margin-top:32px;font-size:13px;">If you only ran the backend, start the
   frontend in a second terminal with <code>cd frontend &amp;&amp; npm run dev</code>.</p>
</body></html>
"""


def create_app() -> FastAPI:
    app = FastAPI(title="Anomaly", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/", include_in_schema=False, response_class=HTMLResponse)
    async def root() -> str:
        return _ROOT_HTML

    app.include_router(meta.router, prefix="/api", tags=["meta"])
    app.include_router(runs.router, prefix="/api", tags=["runs"])
    app.include_router(findings.router, prefix="/api", tags=["findings"])
    app.include_router(feedback.router, prefix="/api", tags=["feedback"])

    # Serve cached imagery so the UI can display tile pictures by URL.
    if settings.cache_dir.exists():
        app.mount("/cache", StaticFiles(directory=str(settings.cache_dir)), name="cache")

    return app


app = create_app()
