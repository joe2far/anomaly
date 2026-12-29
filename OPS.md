# Anomaly · Ireland — Operations

_Owner: Devsy (until breakout; future operating officer: oo-anomaly). Updated 1 Nov 2026. Names only — never put secrets in this file or in git._

## Status
Local tool only (v1 is local-first by decision; v2 hosted backend jobs comes after v1 is proven, see ROADMAP.md). Not deployed. CI (GitHub Actions: backend ruff + pytest, frontend tsc + build) is on main since PR #4 was merged. M2 real data (GSI LiDAR, NMS SMR, configurable Tailte client) was merged to main on 1 Nov 2026 (PR #5, 4c7d4cc). M3 definitive trial (29 Dec 2026, Claude Code worker, run `de25818d3db9`: 12 of 13 SMR records within 50 m) is on draft PR #6; results and candidates to label are in `docs/m3/`.

## Services
| Service | Purpose | Status |
|---|---|---|
| Claude Code (Joe's subscription) | Default analyser via `/analyse` | Default; no API key needed |
| Anthropic API | Optional analyser | Not configured |
| Ollama (local) | Optional analyser | Not configured |
| SQLite | Local run/finding store under `./data` | Local only |
| GSI LiDAR (gsi.geodata.gov.ie) | Raw DTM tiles + hillshade ImageServers | Open, no account; used by default |
| NMS SMR FeatureServer (services-eu1.arcgis.com, published by NMS) | Monument records download | Open, no account; `make smr` |
| Tailte Éireann / MapGenie | Orthophoto (RGB layer) | **Not configured. Needs a licence/credentials from Joe** |

## Accounts and config (names only)
No keys required by default. Optional: an Anthropic API key or an Ollama endpoint, plus local data paths. Keys are specific to this app and not shared with other portfolio apps. All settings are `ANOMALY_*` env vars read from `.env` (gitignored); `.env.example` lists them.

Data-source env var names (M2):
- General: `ANOMALY_OFFLINE` (force stubs, no network), `ANOMALY_HTTP_TIMEOUT_S`.
- GSI LiDAR (open, no credentials): `ANOMALY_GSI_LIDAR_ENABLED`, `ANOMALY_GSI_LIDAR_COVERAGE_LAYERS`, `ANOMALY_GSI_LIDAR_HILLSHADE_SERVICES`, `ANOMALY_GSI_LIDAR_HILLSHADE_FROM`, `ANOMALY_GSI_LIDAR_MIN_COVERAGE`, `ANOMALY_GSI_LIDAR_MAX_TILE_MB`, `ANOMALY_GSI_LIDAR_DOWNLOAD_HOSTS`, `ANOMALY_LRM_SIGMA_M`.
- NMS SMR (open): `ANOMALY_SMR_FEATURE_URL`.
- Tailte orthophoto (licensed; secrets go in `.env` only): `ANOMALY_TAILTE_ORTHO_URL`, `ANOMALY_TAILTE_ORTHO_PROTOCOL` (wms or arcgis), `ANOMALY_TAILTE_ORTHO_LAYER`, `ANOMALY_TAILTE_ORTHO_CRS`, `ANOMALY_TAILTE_ORTHO_FORMAT`, `ANOMALY_TAILTE_ORTHO_USERNAME`, `ANOMALY_TAILTE_ORTHO_PASSWORD`, `ANOMALY_TAILTE_ORTHO_TOKEN`.

## Costs
- Default: covered by Joe's Claude Code subscription. Watch usage on large AOIs.
- Anthropic API, if enabled: pay per use; needs Joe's approval and a budget cap.
- Data sources: GSI LiDAR and NMS SMR are free and open (CC BY 4.0), confirmed 1 Nov 2026. Tailte orthophoto is licensed; any cost or terms need Joe's approval before signing up.
- Disk: GSI DTM tiles cache at about 1 to 7 MB per 2 km tile (compressed GeoTIFF; the ~6 MB zip download is deleted after conversion) under `data/cache/gsi_lidar_tiles/`; the full SMR file is about 81 MB. Delete `data/cache/` to reclaim space (it refills on demand).

## Data sources and refresh
| Source | Use | Status (1 Nov 2026) |
|---|---|---|
| GSI LiDAR raw DTM tiles (CC BY 4.0) | Hillshade, LRM, DTM, computed locally | **Real.** Found via GSI coverage FeatureServers, downloaded on demand, cached as GeoTIFF in `data/cache/gsi_lidar_tiles/`. Coverage is patchy; outside it you get a stub. `lidar` extra (scipy) optional. |
| GSI LiDAR hillshade ImageServers (CC BY 4.0) | Hillshade fallback | **Real.** Used where no raw tile is downloadable (e.g. GSI Phase 2 midlands block, whose coverage index needs a token). |
| NMS SMR (CC BY 4.0) | Ground truth, known-site masking | **Real, on demand.** `make smr` writes `data/sources/smr.geojson` (140,429 located records, about 81 MB, gitignored). Without it a 5-site fixture is used. |
| Tailte Éireann orthophoto | RGB aerial imagery | **Blocked: licensed.** WMS / ArcGIS client is built and tested, but off until Joe provides a Tailte/MapGenie licence and endpoint. Stub RGB meanwhile. |
| OSi historic maps | Historic context | Adapter exists, stub data |
| LPS aerial / NI HER | Northern Ireland coverage | Adapter exists, stub/fixture data |
Every real source falls back to a watermarked stub with a logged warning when offline, unconfigured or outside coverage.
Licences are tracked in LICENCES.md. Refresh SMR when NMS publishes updates (check quarterly once in use): rerun `make smr`. GSI tiles don't change often; delete `data/cache/gsi_lidar_tiles/` to force a re-download.

## Approval rules
Joe approves: merges to main, any deploy or public sharing of findings, paid APIs or spend, and outreach (e.g. to archaeologists or NMS). Don't publish locations of possible unrecorded sites without Joe's sign-off.
