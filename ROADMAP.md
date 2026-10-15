# Anomaly · Ireland — Roadmap

_Owner: Devsy. Created 14 Oct 2026. Updated 15 Oct 2026. Update after every PR._

## Path (decided 15 Oct 2026): local-first, then hosted
- **v1 = local.** Joe runs anomaly on his own machine: draws a box (AOI) on the map UI, the app pulls down the data for that area, a local Claude Code instance (`/analyse`) analyses the tiles, and Joe reviews the anomalies it finds and publishes them. Goal: prove the solution end to end on one machine. Covers M1, M2 and M3 below.
- **v2 = hosted.** Same map UI, but analysis runs as backend jobs on a job queue, with Claude Code (or an equivalent) as the backend worker. Starts only after v1 is proven; reuses the same GUI. Not started; milestone M4 below.
- **Map UI, as built:** MapLibre GL with an OpenStreetMap raster base layer (`frontend/src/components/Map.tsx`), not Google Maps. **Open item:** if Joe expects Google Maps as the base map, that needs a decision. CLAUDE.md rule 2 forbids Google/Bing/Esri imagery for analysis (ToS), so analysis imagery stays Tailte/GSI regardless; Google would only ever be a display base layer, and its terms would need checking first.
- **"Publish":** no publish step exists in the code yet (findings are reviewed in the UI with interesting/noise/maybe labels). Needs defining in v1; remains subject to Joe's sign-off on sharing locations.

## Current state (15 Oct 2026)
About 4,700 lines (about 3,400 Python backend, about 1,200 React/TS frontend) run end to end on stub data, with 40 passing tests. Detection cannot find real anomalies yet: imagery is placeholder (watermarked STUB images), monument data is a 5-site SMR fixture, and the LiDAR, orthophoto and aerial adapters are thin (24 to 54 lines each). Before this change there was no CI and `make install` failed on a clean checkout (readme path); both are fixed on branch `fix/ci-local-first`.

## Done
- v1 scaffold (merged 22 Sep 2026, PR #1): FastAPI + SQLModel/SQLite backend (uv), React/Vite/MapLibre frontend, AOI tiling in EPSG:2157, cheap pre-filter, aggregation and ranking, Claude Code `/analyse` analyser (Anthropic API / Ollama optional), feedback (interesting / noise / maybe), source adapters for Tailte orthophoto, GSI LiDAR, OSi historic maps, LPS aerial, NI HER and SMR/NMS.
- Unit tests and one end-to-end test exist.

## Known gaps
- Imagery is stub placeholders (watermarked STUB), so nothing real can be detected yet.
- SMR data is a 5-site fixture.
- Hillshade/LRM are noise until the optional richdem `lidar` extra and real terrain are wired in.
- ~~No CI~~ and ~~broken clean install~~: fixed on `fix/ci-local-first` (GitHub Actions: ruff + pytest, frontend tsc + build). Pending merge to main.
- No publish step; map UI is MapLibre/OSM, not Google Maps (see Path).

## M1: Quality baseline (v1-local) — about 80% done
1. ~~`make install` on a clean checkout and full test suite~~ done on `fix/ci-local-first` (40 pass, ruff clean).
2. ~~GitHub Actions: Python lint + tests, frontend type-check + build~~ done on the same branch; confirm green on GitHub after push.
3. Remaining: `make init` check on a clean machine; define the local end-to-end run (draw box, pull data, `/analyse`, review).

## M2: Real data (v1-local)
1. Load the real NMS SMR dataset at `data/sources/smr.geojson` (check licence, note in LICENCES.md and OPS.md).
2. Wire Tailte Éireann orthophoto and GSI LiDAR terrain (with the `lidar` extra) for one small AOI.

## M3: Known-area trial (v1-local; proves the solution end to end)
1. Run a small area with many recorded SMR sites; measure recall (share of recorded sites found) and ranking quality.
2. Tune pre-filter and ranking using Joe's feedback labels.

## M4: Hosted (v2) — after M3 proves v1
1. Backend job queue: map UI submits an AOI, workers run the pipeline, with Claude Code or an equivalent as the analyser worker.
2. Reuse the same map UI; add auth, per-user limits and cost controls (needs Joe's approval before any deploy or spend).
3. Shareable outputs (see Later) gate on Joe's approval and data licences.

## Later
- More areas and sources (OSi historic maps, LPS aerial, NI HER).
- Shareable outputs for others interested in Irish archaeology (needs Joe's approval; mind data licences and sensitive-site locations).
