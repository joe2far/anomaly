# Anomaly · Ireland — Roadmap

_Owner: Devsy. Created 14 Oct 2026. Updated 29 Dec 2026. Update after every PR._

## Path (decided 15 Oct 2026): local-first, then hosted
- **v1 = local.** Joe runs anomaly on his own machine: draws a box (AOI) on the map UI, the app pulls down the data for that area, a local Claude Code instance (`/analyse`) analyses the tiles, and Joe reviews the anomalies it finds and publishes them. Goal: prove the solution end to end on one machine. Covers M1, M2 and M3 below.
- **v2 = hosted.** Same map UI, but analysis runs as backend jobs on a job queue, with Claude Code (or an equivalent) as the backend worker. Starts only after v1 is proven; reuses the same GUI. Not started; milestone M4 below.
- **Map UI, as built:** MapLibre GL with an OpenStreetMap raster base layer (`frontend/src/components/Map.tsx`), not Google Maps. **Open item:** if Joe expects Google Maps as the base map, that needs a decision. CLAUDE.md rule 2 forbids Google/Bing/Esri imagery for analysis (ToS), so analysis imagery stays Tailte/GSI regardless; Google would only ever be a display base layer, and its terms would need checking first.
- **"Publish" (defined 29 Dec 2026): a static GitHub Pages map.** It needs no AI token and no hosted API. Claude Code analyses 1 km ITM grid cells in batches offline (`anomaly run-cell`, then `claude -p "/analyse <run_id>"`). `anomaly export-batch` turns each completed run into `data/batches/<id>.geojson` plus `data/manifest.json` and `data/queue.csv`. These files are committed to git and the static site (`npm run build:static`) reads them. Others contribute the same way on their own Claude plan, through PRs that CI validates (`anomaly validate-data`, with an SMR recall score). **Joe decided (29 Dec 2026) to publish exact points for all candidates, including unrecorded ones.** The site is not deployed and the repo is private. Deploying or going public needs Joe's approval (runbook in OPS.md).

## Current state (29 Dec 2026)
CI (GitHub Actions: ruff + pytest, frontend tsc + build) and the clean-install fix were merged to main in PR #4. **M2 real data was merged to main on 1 Nov 2026 (PR #5, merge commit 4c7d4cc).** **M3 definitive trial run 29 Dec 2026** with Claude Code as the worker (run `de25818d3db9`, blind, LiDAR-only) on branch `feat/m3-trial`, draft PR #6 (see `docs/m3/M3_TRIAL.md`): 4 tiles, 33 candidate anomalies, **12 of 13 SMR records have a candidate within 50 m (13 of 13 within 60 m); 7 of 8 distinct monuments within 50 m (8 of 8 within 60 m).** 8 candidates lie within 50 m of a record; the other 25 need labels, so precision is unknown. This supersedes the 16 Nov interim (9 of 13, worker not Claude Code). Joe approved finishing v1 privately on 28 Dec 2026; the repo stays private.

**LiDAR is real** and **SMR is real**:
- GSI LiDAR (open, CC BY 4.0): raw DTM tiles are downloaded on demand and cached, and multi-azimuth hillshade and LRM are computed locally. GSI's pre-rendered hillshade services are a fallback.
- NMS SMR (open, CC BY 4.0): `make smr` downloads located records (`--bbox` for just an AOI; 13 in the trial AOI).

**RGB orthophoto is still a stub**, because Tailte orthophotography is licensed (see Blocked on Joe). The analyser is effectively LiDAR-only until Tailte is licensed.

## Static site (branch `feat/static-site`, 29 Dec 2026)
Built, not deployed:
- Data format: `data/manifest.json` and `data/batches/*.geojson` (schemas in `data/schema/`), plus `data/queue.csv` (19 starter cells around Rathcroghan, Brú na Bóinne, Tara, Carrowmore, Loughcrew and Dún Ailinne). The national 1 km ITM batch grid (`ITM_<E km>_<N km>`) is documented in `data/README.md`.
- First batch: `rathcroghan-itm578-782-2026-12-29` (run `de25818d3db9`, contributor joe2far). 33 candidates; 12 of 13 SMR records within 50 m, 13 of 13 within 60 m (reproduces M3).
- Tools: `anomaly run-cell`, `export-batch` (DB or `--from-csv`), `validate-data` and `build-smr-index`. `data/reference/smr_index.csv.gz` (about 1.4 MB, 140,429 records) makes the CI SMR score offline and deterministic.
- CI: a new `data` job validates `data/` and writes the recall table to the job summary. The frontend job also runs `build:static`. All jobs are read-only.
- Static UI: map, category/confidence/SMR filters, detail panel, coverage layers, first-visit disclaimer and About page. CONTRIBUTING.md and issue/PR templates are in place. LICENSE (MIT) and data/LICENSE (CC BY 4.0) are added.
- Next (Joe): review the branch; decide when to go public and approve the first Pages deploy (OPS.md runbook). Deploys log: none yet.

## Blocked on Joe
- **Tailte orthophoto licence.** No open Tailte ortho endpoint exists: the GeoHive INSPIRE view is access-limited, MapGenie needs credentials, and the GSI Tailte/Imagery folders need a token. A MapGenie/Tailte licence or credentials are needed to turn on real RGB. The client (WMS or ArcGIS export, basic auth or token) is built and tested; it only needs `ANOMALY_TAILTE_ORTHO_*` values in `.env`. Any cost needs Joe's approval.
- **Label the 33 M3 candidates** (hit / miss / unknown) in the `label` column of `candidates.csv` in Drive App Portfolio > anomaly > `m3_claude_2026-12-29/` (image-card PDFs alongside; repo copy `docs/m3/candidates_claude_2026-12-29.csv`). The 16 Nov set was never labelled and is superseded.
- **Review draft PR #6.** Merge only with Joe's explicit OK.

## Done
- v1 scaffold (merged 22 Sep 2026, PR #1): FastAPI + SQLModel/SQLite backend (uv), React/Vite/MapLibre frontend, AOI tiling in EPSG:2157, cheap pre-filter, aggregation and ranking, Claude Code `/analyse` analyser (Anthropic API / Ollama optional), feedback (interesting / noise / maybe), source adapters for Tailte orthophoto, GSI LiDAR, OSi historic maps, LPS aerial, NI HER and SMR/NMS.
- CI and clean install (merged to main, PR #4).
- M2 real data (merged 1 Nov 2026, PR #5, 4c7d4cc): GSI LiDAR DTM, hillshade and LRM; NMS SMR download and real-schema loader; configurable Tailte client; network-free tests for all of it.

## Known gaps
- RGB orthophoto is a stub until Tailte is licensed (Blocked on Joe).
- GSI open LiDAR coverage is patchy. The Rathcroghan mound itself and Tara have no open DTM; outside coverage the LiDAR layers fall back to stubs.
- OSi historic, LPS aerial (NI) and NI HER are still stubs or fixtures; there is no NI LiDAR.
- `richdem` can't be used: it pins numpy<2. The `lidar` extra uses scipy instead, with an OpenCV fallback.
- Publishing is the static site (not deployed yet); map UI is MapLibre/OSM, not Google Maps (see Path).
- `make` isn't installed on the agent machine; the Makefile recipes were verified by running their commands directly.

## M1: Quality baseline (v1-local) — done
1. ~~`make install` on a clean checkout and full test suite~~ (PR #4).
2. ~~GitHub Actions: Python lint + tests, frontend type-check + build~~ (PR #4, merged).
3. ~~`make init` check; define the local end-to-end run~~ done 1 Nov 2026: install, init, pytest, ruff, tsc and build all pass. The run (draw box, pull data, `/analyse`, review) is documented in USAGE.md §3.

## M2: Real data (v1-local) — done except Tailte (merged 1 Nov 2026, PR #5, 4c7d4cc)
1. ~~Load the real NMS SMR dataset at `data/sources/smr.geojson`~~: `make smr`, CC BY 4.0, noted in LICENCES.md and OPS.md.
2. ~~Wire GSI LiDAR terrain for one small AOI~~: real DTM, hillshade and LRM, verified live on the trial AOI.
3. Tailte Éireann orthophoto: client wired and tested, **blocked on a licence** (see Blocked on Joe). LICENCES.md was corrected: Tailte ortho is not open data.

## M3: Known-area trial (v1-local; proves the solution end to end)
1. Run a small area with many recorded SMR sites; measure recall (share of recorded sites found) and ranking quality. Default AOI: Rathcroghan/Glenballythomas, ITM 578000,782000 to 579000,783000 (WGS84 -8.3339,53.7871 to -8.3187,53.7961), 13 SMR records, real GSI LiDAR. See USAGE.md §3.
   - **29 Dec 2026, definitive run done (recall measured):** run `de25818d3db9` via the API, worker Claude Code (`claude -p "/analyse de25818d3db9"`, headless), `nearby_smr` stripped (blind), LiDAR-only. 33 candidates. 12 of 13 SMR records have a candidate within 50 m (13 of 13 within 60 m; the miss is the ditch barrow at 52 m). Grouping records within ~100 m gives 8 distinct monuments: 7 of 8 within 50 m, 8 of 8 within 60 m. Caveats: proximity is not category correctness, co-located records inflate record-level recall, RGB stub, NE tile no-data gap, single AOI. Ranking quality and precision need labels (item 2).
   - 16 Nov 2026, interim first pass (superseded): run `65d0c055b1a2`, worker not Claude Code (login expired), 24 candidates, 9 of 13 within 50 m (11 of 13 within 60 m).
2. Tune pre-filter and ranking using Joe's labels on the 33 Claude Code candidates (labels pending: Drive `m3_claude_2026-12-29/candidates.csv`; repo copy `docs/m3/candidates_claude_2026-12-29.csv`); then re-score precision and ranking. Not started: the 16 Nov set was never labelled.

## M4: Hosted (v2) — after M3 proves v1
1. Backend job queue: map UI submits an AOI, workers run the pipeline, with Claude Code or an equivalent as the analyser worker.
2. Reuse the same map UI; add auth, per-user limits and cost controls (needs Joe's approval before any deploy or spend).
3. Shareable outputs (see Later) gate on Joe's approval and data licences.

## Later
- More areas and sources (OSi historic maps, LPS aerial, NI HER).
- Shareable outputs: now the static site (see above); going public needs Joe's approval. Joe decided on 29 Dec 2026 to publish exact points.
