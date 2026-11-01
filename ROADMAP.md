# Anomaly · Ireland — Roadmap

_Owner: Devsy. Created 14 Oct 2026. Updated 1 Nov 2026. Update after every PR._

## Path (decided 15 Oct 2026): local-first, then hosted
- **v1 = local.** Joe runs anomaly on his own machine: draws a box (AOI) on the map UI, the app pulls down the data for that area, a local Claude Code instance (`/analyse`) analyses the tiles, and Joe reviews the anomalies it finds and publishes them. Goal: prove the solution end to end on one machine. Covers M1, M2 and M3 below.
- **v2 = hosted.** Same map UI, but analysis runs as backend jobs on a job queue, with Claude Code (or an equivalent) as the backend worker. Starts only after v1 is proven; reuses the same GUI. Not started; milestone M4 below.
- **Map UI, as built:** MapLibre GL with an OpenStreetMap raster base layer (`frontend/src/components/Map.tsx`), not Google Maps. **Open item:** if Joe expects Google Maps as the base map, that needs a decision. CLAUDE.md rule 2 forbids Google/Bing/Esri imagery for analysis (ToS), so analysis imagery stays Tailte/GSI regardless; Google would only ever be a display base layer, and its terms would need checking first.
- **"Publish":** no publish step exists in the code yet (findings are reviewed in the UI with interesting/noise/maybe labels). Needs defining in v1; remains subject to Joe's sign-off on sharing locations.

## Current state (1 Nov 2026)
CI (GitHub Actions: ruff + pytest, frontend tsc + build) and the clean-install fix were merged to main in PR #4. M2 real data is on branch `feat/m2-real-data`, awaiting Joe's review and merge. 77 tests pass (all network-free) and ruff is clean.

On the M2 branch, **LiDAR is real** and **SMR is real**:
- GSI LiDAR (open, CC BY 4.0): raw DTM tiles are downloaded on demand and cached, and multi-azimuth hillshade and LRM are computed locally. GSI's pre-rendered hillshade services are a fallback.
- NMS SMR (open, CC BY 4.0): `make smr` downloads all 140,429 located records.

**RGB orthophoto is still a stub**, because Tailte orthophotography is licensed (see Blocked on Joe). Verified live on the M3 trial AOI (Rathcroghan/Glenballythomas, ITM 578000,782000 to 579000,783000): 4 of 4 tiles got real hillshade and LRM from a single 2 km GSI tile, with 13 SMR records in the AOI. The analyser is effectively LiDAR-only until Tailte is licensed.

## Blocked on Joe
- **Tailte orthophoto licence.** No open Tailte ortho endpoint exists: the GeoHive INSPIRE view is access-limited, MapGenie needs credentials, and the GSI Tailte/Imagery folders need a token. A MapGenie/Tailte licence or credentials are needed to turn on real RGB. The client (WMS or ArcGIS export, basic auth or token) is built and tested; it only needs `ANOMALY_TAILTE_ORTHO_*` values in `.env`. Any cost needs Joe's approval.
- Merge `feat/m2-real-data` to main.
- Run the M3 trial: `/analyse` on the trial AOI in Joe's own Claude Code session, then review.

## Done
- v1 scaffold (merged 22 Sep 2026, PR #1): FastAPI + SQLModel/SQLite backend (uv), React/Vite/MapLibre frontend, AOI tiling in EPSG:2157, cheap pre-filter, aggregation and ranking, Claude Code `/analyse` analyser (Anthropic API / Ollama optional), feedback (interesting / noise / maybe), source adapters for Tailte orthophoto, GSI LiDAR, OSi historic maps, LPS aerial, NI HER and SMR/NMS.
- CI and clean install (merged to main, PR #4).
- M2 real data (1 Nov 2026, branch `feat/m2-real-data`, not yet merged): GSI LiDAR DTM, hillshade and LRM; NMS SMR download and real-schema loader; configurable Tailte client; network-free tests for all of it.

## Known gaps
- RGB orthophoto is a stub until Tailte is licensed (Blocked on Joe).
- GSI open LiDAR coverage is patchy. The Rathcroghan mound itself and Tara have no open DTM; outside coverage the LiDAR layers fall back to stubs.
- OSi historic, LPS aerial (NI) and NI HER are still stubs or fixtures; there is no NI LiDAR.
- `richdem` can't be used: it pins numpy<2. The `lidar` extra uses scipy instead, with an OpenCV fallback.
- No publish step; map UI is MapLibre/OSM, not Google Maps (see Path).
- `make` isn't installed on the agent machine; the Makefile recipes were verified by running their commands directly.

## M1: Quality baseline (v1-local) — done
1. ~~`make install` on a clean checkout and full test suite~~ (PR #4).
2. ~~GitHub Actions: Python lint + tests, frontend type-check + build~~ (PR #4, merged).
3. ~~`make init` check; define the local end-to-end run~~ done 1 Nov 2026: install, init, pytest, ruff, tsc and build all pass. The run (draw box, pull data, `/analyse`, review) is documented in USAGE.md §3.

## M2: Real data (v1-local) — done except Tailte (1 Nov 2026, branch `feat/m2-real-data`)
1. ~~Load the real NMS SMR dataset at `data/sources/smr.geojson`~~: `make smr`, CC BY 4.0, noted in LICENCES.md and OPS.md.
2. ~~Wire GSI LiDAR terrain for one small AOI~~: real DTM, hillshade and LRM, verified live on the trial AOI.
3. Tailte Éireann orthophoto: client wired and tested, **blocked on a licence** (see Blocked on Joe). LICENCES.md was corrected: Tailte ortho is not open data.

## M3: Known-area trial (v1-local; proves the solution end to end)
1. Run a small area with many recorded SMR sites; measure recall (share of recorded sites found) and ranking quality. Default AOI: Rathcroghan/Glenballythomas, ITM 578000,782000 to 579000,783000 (WGS84 -8.3339,53.7871 to -8.3187,53.7961), 13 SMR records, real GSI LiDAR. See USAGE.md §3.
2. Tune pre-filter and ranking using Joe's feedback labels.

## M4: Hosted (v2) — after M3 proves v1
1. Backend job queue: map UI submits an AOI, workers run the pipeline, with Claude Code or an equivalent as the analyser worker.
2. Reuse the same map UI; add auth, per-user limits and cost controls (needs Joe's approval before any deploy or spend).
3. Shareable outputs (see Later) gate on Joe's approval and data licences.

## Later
- More areas and sources (OSi historic maps, LPS aerial, NI HER).
- Shareable outputs for others interested in Irish archaeology (needs Joe's approval; mind data licences and sensitive-site locations).
