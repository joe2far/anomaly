# CLAUDE.md — Anomaly

Instructions for Claude Code working inside this repository.

**Operating owner:** Anomaly is handed to its operating bot **oo-anomaly** as of 30 Dec 2026. Merges to main, deploys and paid services still need Joe's approval (OPS.md).

## What this project is

A locally-runnable application (v1 is local-first: one machine, local Claude Code as the analyser; v2 is a hosted backend job queue behind the same UI, see ROADMAP.md) that uses AI vision models to surface
potentially interesting features over user-defined areas in Ireland —
archaeological earthworks, ringforts, fulachta fiadh, cropmarks, abandoned
structures, dumping, unusual geology. Most outputs are noise by design; the
UX is optimised for sifting findings fast.

## Hard rules

1. **Ireland only (v1).** AOIs outside the island must be rejected. CRS is
   **EPSG:2157 (Irish Transverse Mercator)** natively; we only reproject to
   EPSG:3857 for tile display.
2. **Never integrate Google/Bing/Esri aerial.** Their ToS forbids programmatic
   analysis. Tailte Éireann + GSI LiDAR are better data anyway.
3. **Default analyser is `claude_code`.** The backend does NOT call the
   Anthropic API in that mode. It writes task files to
   `./data/runs/<run_id>/pending/`; you read them via the `/analyse` slash
   command and write results to `completed/`. See
   `.claude/commands/analyse.md` for the contract.
4. **Refuse** the categories spelled out in
   `backend/anomaly/refusal/__init__.py` (remains, surveillance, evidence of
   crimes, biometric/plate ID, private-residence targeting, unauthorised
   excavation).

## Inclusive review policy for candidate batches (from 31 Dec 2026)

Joe asked on 31 Dec 2026 that small depressions, hollows and faint traces that could show something buried be kept, even at low confidence. When reviewing raw analyser output before export:

- **Keep, at honest low confidence (about 0.10-0.20), with the doubt stated in the description** (for example "could be an extraction pit"): hollows, pits (including pits with small spoil aprons, unless clearly a large or modern quarry), ground impressions, faint rings or mounds, faint traces, small mounds, ambiguous natural-looking features that could plausibly be archaeological, and ambiguous ridges or lazy beds.
- **Reject only clearly modern or non-archaeological features:** buildings, yards and clearly modern farm platforms, roads, tracks and turning areas, forestry ploughing and compartment edges, clearly modern reservoirs and ponds, large or obvious quarry faces and gravel workings, ravines and stream gullies, clear landslip scars, and modern service lines or pipelines.
- Publish exact points for all candidates. Keep the disclaimer that candidates are unverified AI analysis of public data.
- When re-exporting a published batch, keep existing candidate IDs stable (match by `source_finding_id`) and append new candidates after them.
- Put each candidate in the batch whose grid cells contain its point; skip it if the same feature is already published there.

## How to run

```bash
# Install Python deps
cd backend && uv sync --extra dev

# Start the API
uv run uvicorn anomaly.api.app:app --reload --port 8000

# In another shell, start the UI
cd frontend && npm install && npm run dev
# Or use `make dev` from the repo root, which runs both concurrently.
```

The first time you start, run `uv run anomaly init` from `backend/` to create
the SQLite DB and data dirs. `make smr` (or `uv run anomaly fetch-smr`)
downloads the real NMS SMR to `data/sources/smr.geojson`.

## Layout

- `backend/anomaly/geo/` — CRS conversions, Ireland boundary, bbox math
- `backend/anomaly/datasources/` — Irish data source abstraction + concrete
  sources (Tailte, GSI, NMS SMR, OSi historic, LPS NI, HER NI)
- `backend/anomaly/analyser/` — three pluggable vision analysers
- `backend/anomaly/pipeline/` — tile, prefilter, dispatch, ingest, aggregate,
  rank
- `backend/anomaly/api/` — FastAPI routes
- `backend/anomaly/refusal/` — out-of-scope content checks
- `frontend/src/` — Vite + React + MapLibre + Tailwind UI
- `claude_code/prompts/` — system prompts used by both Claude Code worker and
  API analyser
- `.claude/commands/analyse.md` — the slash command that turns Claude Code
  into the inference worker
- `.claude/skills/anomaly-analysis/SKILL.md` — domain knowledge auto-loaded
  in this repo
- `data/` — SQLite db, cached imagery, run task/result files (gitignored)

## ITM convention

The pipeline works in metres (ITM). Most code paths take/return ITM bboxes.
Only `geo.crs.project_*` reprojects to WGS84 or Web Mercator, and only at the
edges (UI, GeoJSON export, geocoder calls).

Why: Irish open datasets publish in ITM. Reprojecting everything to Web
Mercator loses precision at Irish latitudes and complicates distance maths
(we want metres for distance thresholds like dedup and SMR match).

## Static site and published data (29 Dec 2026)

The published product is a static GitHub Pages map (`cd frontend && npm run build:static`; it outputs `frontend/dist-static/` with base `/`, which `BASE_PATH` overrides). It has no backend, no API and no AI token. Its only data is the committed `data/manifest.json`, `data/batches/*.geojson` and `data/queue.csv` (format, and the 1 km ITM batch grid `ITM_<E km>_<N km>`, in `data/README.md`). The workflow: `uv run anomaly run-cell <cell>`, then `claude -p "/analyse <run_id>"`, then ingest, then `uv run anomaly export-batch <run_id> --batch-id ... --contributor <handle>`, then `uv run anomaly validate-data` (CI runs it too), then a PR (CONTRIBUTING.md). The code is in `backend/anomaly/publish/`, and the static UI is in `frontend/src/static/`. Joe decided on 29 Dec 2026 to **publish exact points for all candidates**, including unrecorded ones: don't blur, round or withhold them. Never put email addresses in data, docs or commits (identity: OPS.md). The site has been live at https://joe2far.github.io/anomaly/ since 29 Dec 2026 (gh-pages e28381a, built from main 88f2f27) and the repo is public; every `gh-pages` push needs Joe's approval (runbook in OPS.md). Later merges (e.g. PR #8, 129efc2) are not deployed until such a push.

## Custom domain and analytics (30 Dec 2026)

The site is live at **https://anomalymap.org/** (Cloudflare DNS, DNS only, pointing at GitHub Pages; records in OPS.md). The static base is `/`. `frontend/public/CNAME` (`anomalymap.org`) must stay in every static build so deploys keep the domain. GitHub redirects old `joe2far.github.io/anomaly/<path>` links directly to `anomalymap.org/<path>`. The generated `404.html` (`scripts/legacy-redirect.mjs`) also forwards any request to `anomalymap.org/anomaly/<path>` to `/<path>`. Cloudflare Web Analytics (free, cookieless) runs from the beacon snippet in `frontend/index.html`, whose site token is public by design; `scripts/analytics.mjs` strips it from everything except `npm run build:static`, so the local app never calls Cloudflare. Don't add cookies, other trackers or a consent banner, and keep the service worker away from `cloudflareinsights.com` (it ignores all cross-origin requests).

## Map UI

The UI uses MapLibre GL with an OpenStreetMap raster base layer, not Google
Maps. Do not add Google/Bing/Esri imagery for analysis (rule 2).

**Allowed exception (30 Dec 2026):** candidate coordinates (WGS84, 6 dp) in
the static detail panel and the local Findings detail link out to
`https://www.google.com/maps/search/?api=1&query=<lat>,<lon>` in a new tab
(`frontend/src/lib/gmaps.ts`, `components/GoogleMapsLink.tsx`). This is only
an outbound link the user clicks. It loads no Google tiles or imagery into
the app, and nothing from Google is fetched or analysed, so rule 2 is not
affected. Don't extend it into an embedded map, base layer or data source.

## Disclaimer and installable app (30 Dec 2026, PR #9, live)

Joe asked (from his phone) for less disclaimer repetition and an installable app.
The full disclaimer lives in the first-visit dialog (`static/Disclaimer.tsx`,
shown once, remembered in localStorage) and the About page; the header keeps a
small "About & disclaimer" link and the candidate detail has one muted line.
Don't bring back the map overlay banner or a persistent warning footer. Map
credits (GSI, NMS SMR, OSM, MapLibre) are in MapLibre's attribution control;
keep them there. The static build is a PWA: `scripts/pwa.mjs` (Vite plugin,
static mode only) emits `manifest.webmanifest` and `sw.js` (from
`scripts/pwa-sw.js`) for the Vite base, icons are in `public/icons/`, and
`src/static/pwa.ts` registers the worker in production builds only. The worker
must never intercept cross-origin requests or cache OSM tiles (OSM tile usage
policy), and may only delete caches named `anomaly-pwa:<base>:*` (the origin may
be shared, as joe2far.github.io was). No PWA dependencies. `CNAME` and
`404.html` are never precached.

Deployed 30 Dec 2026 with Joe's approval: PR #9 merged into main as `7f4ff88f4f7d85fdfa8e881ab3c95f8002158fa2`, published as gh-pages `450ec1780773efdafc5dc8b257968d76c7ab6e4d`. This deploy also published the Google Maps links from PR #8.

## Tests

`cd backend && uv run pytest` runs the suite; `uv run ruff check anomaly tests` is the lint. CI (`.github/workflows/ci.yml`, on main since PR #4) runs both, plus frontend `tsc`, `npm test` (node:test, no extra deps; `scripts/gmaps.test.mjs` runs the real `src/lib/gmaps.ts`, `scripts/pwa.test.mjs` checks the manifest and the service worker's routing), `npm run build` and `npm run build:static`, and the `data` job (`anomaly validate-data`, with the SMR recall table in the job summary). Tests use small fixture AOIs;
no network required. `tests/conftest.py` sets `settings.offline` and installs
an httpx transport that refuses every request. Tests for real sources mock HTTP
via `anomaly.datasources._http._transport`; never let a test hit the network.

## Data sources (M2)

GSI LiDAR (open DTM tiles to hillshade/LRM) and NMS SMR are real; Tailte
orthophoto is licensed and off unless `ANOMALY_TAILTE_ORTHO_URL` is set. Any
unavailable source falls back to the watermarked STUB image with a warning.
Config lives in `backend/anomaly/settings.py`; names are listed in OPS.md.

## M3 trial progress (29 Dec 2026)

M2 is merged (PR #5, 4c7d4cc). The definitive M3 run on the Rathcroghan AOI (ITM 578000,782000 to 579000,783000), run `de25818d3db9`, used Claude Code as the worker (`claude -p "/analyse de25818d3db9"`, headless, blind, LiDAR-only): 4 tiles, 33 candidates; 12 of 13 SMR records have a candidate within 50 m (13 of 13 within 60 m), and 7 of 8 distinct monuments (records grouped within ~100 m). It supersedes the 16 Nov interim (9 of 13, worker not Claude Code). Details, grouping and caveats: `docs/m3/M3_TRIAL.md`; candidates to label: `docs/m3/candidates_claude_2026-12-29.csv` (Drive App Portfolio > anomaly > `m3_claude_2026-12-29/`). When running `/analyse` for measurement, strip `nearby_smr` from pending task files so recall is not inflated. Next: Joe labels the 33 candidates, then tune pre-filter and ranking and re-score precision; Joe reviews draft PR #6 (merge only with his explicit OK). The repo stays private (Joe approved finishing v1 privately on 28 Dec 2026).
