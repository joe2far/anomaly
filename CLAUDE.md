# CLAUDE.md — Anomaly

Instructions for Claude Code working inside this repository.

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

## Map UI

The UI uses MapLibre GL with an OpenStreetMap raster base layer, not Google
Maps. Do not add Google/Bing/Esri imagery for analysis (rule 2).

## Tests

`cd backend && uv run pytest` runs the suite; `uv run ruff check anomaly tests` is the lint. CI (`.github/workflows/ci.yml`, on main since PR #4) runs both, plus frontend `tsc` and `npm run build`. Tests use small fixture AOIs;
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
