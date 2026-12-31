# Anomaly · Ireland — Operations

_Owner: Devsy (until breakout; future operating officer: oo-anomaly). Updated 31 Dec 2026. Names only — never put secrets in this file or in git._

## Inclusive re-review deployment (31 Dec 2026)
Joe explicitly approved merging and deploying PR #16. Merged locally into main as `29cef49ec3127971e25c683dc6d2a54d9d026b98`, plus the MapLibre candidate radius fix. Deployed from main `42220febb4054610138840a7242448bd1157b69b` to https://anomalymap.org/ as gh-pages `d3f4e2abd26f896334d46da37e9eda67566c379c`, keeping the CNAME for anomalymap.org and HTTPS enforcement. Before and after deployment, Chrome at desktop (1440 px) and mobile (390 px) widths rendered all 204 candidates with no console errors; low-confidence points were visibly smaller and fainter. All 28 published files matched the build byte for byte, and all six batch GeoJSON files loaded. PR #16 shows as merged.

## Candidate radius style fix (31 Dec 2026)
Before publishing PR #16, MapLibre's style validator rejected the new candidate radius expression: zoom must be the input to a top-level interpolate/step expression. `frontend/src/static/candidateStyle.ts` now uses a top-level zoom interpolation, and `frontend/scripts/style.test.mjs` checks the result with MapLibre's validator. Included in main and deployed on 31 Dec 2026.

## Inclusive re-review of the Dublin mountain batches (31 Dec 2026)
PR #16 (`data/inclusive-review`), merged locally and deployed on 31 Dec 2026 (see the inclusive re-review deployment above).
The five Dublin mountain batches were re-reviewed under the inclusive policy (see CLAUDE.md): previously rejected hollows, pits, depressions, faint rings, mounds and ridges were restored at low confidence (0.10-0.20). Counts: Featherbed 23 -> 29, Kilakee north 4 -> 30, Saggart / Lugg 8 -> 31, Kilakee west / Glenasmole 4 -> 51, Tibradden east 5 -> 30 (44 -> 171; 204 including Rathcroghan's 33). Three rejected Tibradden east findings in ITM_715_724 went to Kilakee north, as did 5 restored Kilakee west findings in ITM_708_724 / ITM_709_724; 3 more Kilakee west findings there duplicated restored Kilakee north candidates and were not added twice. Existing candidate IDs are unchanged and restored candidates are appended. SMR recall within 60 m: Featherbed 4 -> 6 of 27, Kilakee north 0 of 14, Saggart / Lugg 7 -> 8 of 28, Kilakee west 1 -> 4 of 17, Tibradden east 2 -> 3 of 48. The map now draws low-confidence candidates smaller and fainter. The About page already says not to dig, so no line was added.

## About page category legend and credits (31 Dec 2026)
Merged locally and deployed on 31 Dec 2026 (PR #14; main `5501cf9`, gh-pages `783928a`).
The About legend (frontend/src/static/legend.ts) explains the candidate categories and uses the same colours as the public map. When adding a category, add its explanation there too; frontend/scripts/legend.test.mjs checks coverage. The OPW NASC credit text and map attribution wrapping were also updated.

## About page legend and Tibradden east deployment (31 Dec 2026)
Joe explicitly approved merging and deploying PRs #14 (About page category legend and credits) and #15 (Tibradden east batch) on 31 Dec 2026. Both were merged locally into main `5501cf94ff7f45f51fe9a055eb9cd5deb290526e` and deployed to https://anomalymap.org/ as gh-pages `783928ae7961db5553587073a3bdd89fc7b0a155`, keeping the `CNAME` for anomalymap.org. Verified live: all published files matched the build, and the map showed 77 candidates (the previous 72 plus 5 Tibradden east) with no console errors. The About page showed the category legend and the full OPW credit at desktop (1440 px) and mobile (390 px) widths. Both PRs show as merged.

## Kilakee north, Saggart / Lugg and Kilakee west / Glenasmole deployment (31 Dec 2026)
Joe explicitly approved merging and deploying all three batches (PRs #11, #12 and #13) on 31 Dec 2026. The stack was merged locally into main `bd16df1d196db99fd2af5b2f9aeaae089c7d8949` and deployed to https://anomalymap.org/ as gh-pages `4bd187bfb2aef3a6819365a3249e3a1da5dc092b`, keeping the `CNAME` for anomalymap.org. Verified live: all published files matched the build, and the map showed 72 candidates (33 Rathcroghan, 23 Featherbed, 4 Kilakee north, 8 Saggart / Lugg, 4 Kilakee west / Glenasmole) with no console errors. PR #11 shows as merged; PRs #12 and #13 still show as open because they target the stacked branches, although their commits are in main. Tibradden east is left for a later run.

## Kilakee west / Glenasmole batch (31 Dec 2026)
- **Batch `kilakee-west-itm706-723-2026-12-31`** (run `3c76e9166b55`, blind): 10 cells, ITM_706_723 to ITM_709_723, ITM_706_724, ITM_707_724, and ITM_706_725 to ITM_709_725 (ITM E 706000-710000, N 723000-726000), Kilakee west and the east side of Glenasmole. `anomaly run-cell` needs a filled rectangle, so the run covered all 12 cells of that block; ITM_708_724 and ITM_709_724 were already in the Kilakee north batch and were left out of this batch with `--cells`, so they stay credited to `kilakee-itm708-724-2026-12-31`. Run with OPW NASC first in `ANOMALY_GSI_LIDAR_COVERAGE_LAYERS`; stale cached renders were cleared before the run, and a contact sheet was checked. All 48 tiles have real LiDAR. Claude Code reported 59 candidates; after reviewing all of them against hillshade and LRM, 55 were rejected (quarries and pits, spoil, natural gullies and knolls, field boundaries and strip fields, modern features, ponds or hollows, faint or indistinct traces), leaving **4 candidates**: 3 ringforts and 1 barrow; confidences 0.35 x1, 0.30 x1, 0.25 x2. **SMR recall: 1/17** within both 50 m and 60 m (5.9%); C02 is 1.5 m from DU024-031 (barrow, unclassified). OPW NASC credit added to the batch `data_sources`. Merged locally into main `bd16df1` (PR #13) and deployed to https://anomalymap.org/ on 31 Dec 2026 as gh-pages `4bd187b`, with Joe's explicit approval. Tibradden east is left for a later run.

## Saggart / Lugg batch (31 Dec 2026)
- **Batch `saggart-lugg-itm702-722-2026-12-31`** (run `6cbcc8cbff05`, blind): 12 cells, ITM_702_722 to ITM_704_722, ITM_702_723 to ITM_704_723, ITM_702_724 to ITM_704_724 and ITM_702_725 to ITM_704_725 (ITM E 702000-705000, N 722000-726000), Lugg and the ground east of Saggart Hill. Run with OPW NASC first in `ANOMALY_GSI_LIDAR_COVERAGE_LAYERS`; a contact sheet was checked before Claude ran. Of 48 tiles, 2 in the south-west have no LiDAR and 6 are partly covered; features were only reported on real LiDAR terrain. The column E 705000-706000 was left out because its N 722 cell is only about 25% covered. Claude Code reported 34 candidates; after reviewing all of them against hillshade and LRM, 26 were rejected (quarries, gravel workings and spoil, pits with spoil aprons, modern buildings, yards and roadside platforms, straight removed boundaries or service lines, reservoir edges, field boundaries, faint or indistinct rings and mounds), leaving **8 candidates**: 3 barrows, 3 enclosures, 1 ringfort and 1 cluster of small mounds (other); confidences 0.55 x1, 0.45 x2, 0.40 x1, 0.30 x4. **SMR recall: 7/28** within both 50 m and 60 m (25%). OPW NASC credit added to the batch `data_sources`. Merged locally into main `bd16df1` (PR #12) and deployed to https://anomalymap.org/ on 31 Dec 2026 as gh-pages `4bd187b`, with Joe's explicit approval.
- **Saggart Hill / Slievethoul has no open LiDAR** (about E 701600-701900, N 722900-723100; cells ITM_700_722, ITM_701_722, ITM_700_723, ITM_701_723 are empty), so it cannot be analysed for now. The Saggart / Lugg batch only covers the ground to its east.

## Kilakee north batch and LiDAR notes (31 Dec 2026)
- **Batch `kilakee-itm708-724-2026-12-31`** (run `1a65ef82e9fa`, blind): 8 cells, ITM_708_724 to ITM_715_724 (ITM E 708000-716000, N 724000-725000), the northern slopes of Montpelier Hill / Kilakee and the ground north of Tibradden. All 32 tiles have real 2 m LiDAR. Claude Code reported 23 candidates; after reviewing all of them against hillshade and LRM, 19 were rejected (quarry pits and spoil, natural gullies and knolls, removed field boundaries or pipelines, modern square platforms and tanks, hummocky woodland or interpolation noise, indistinct traces) and 2 downgraded, leaving **4 candidates**, all marked `combined`. **SMR recall: 0/14** within both 50 m and 60 m; the nearest recorded monument to any kept candidate is about 394 m away. Merged locally into main `bd16df1` (PR #11) and deployed to https://anomalymap.org/ on 31 Dec 2026 as gh-pages `4bd187b`, with Joe's explicit approval.
- **Southern Featherbeds re-check (31 Dec 2026):** still no open LiDAR. The valid pixels of the downloaded OPW NASC and TII DTM tiles, and the alpha channel of every GSI hillshade ImageServer (including NYU Dublin, OPW NASC DSM and GSI photogrammetry), are empty south of about N 722000 between about E 706000 and E 715000. That covers Featherbed Bog, southern Featherbed Forest, Glencree, Lough Bray, Kippure, and also Seahan and Corrig. It stays **parked**. Saggart Hill / Slievethoul / Saggart Woods (about E 701600-701900, N 722900-723100) also has no LiDAR (cells ITM_700_722, ITM_701_722, ITM_700_723, ITM_701_723 are empty), while Lugg (about E 703100, N 724500) is covered.
- **TII -99 no-data issue.** Some TII tiles in the Dublin Mountains (e.g. TII_2435, E 710000-712000, N 724000-726000) are almost entirely -99, but the file tags 0 as nodata, so the pipeline treats -99 as real elevation and renders flat grey. Tiles are preferred by resolution, then by layer order, and TII comes before an appended OPW NASC layer, so the first Kilakee run (`bb3b1be23981`, E 708000-716000, N 724000-726000) had flat grey tiles over much of the block. A second run (`dafe3fecd703`) with NASC first still showed the same flat tiles because the rendered hillshade/LRM PNGs are cached by source and bbox, and the bad renders were reused.
- **Workaround:** put the OPW NASC layer **first** in `ANOMALY_GSI_LIDAR_COVERAGE_LAYERS`, and move stale `data/cache/gsi_lidar_hillshade-*.png` and `gsi_lidar_lrm-*.png` files aside before re-running an area. Then check a contact sheet of the tiles before running Claude. With NASC first and the stale cache moved aside, run `1a65ef82e9fa` had real terrain on all 32 tiles. Longer term, treat -99 as nodata for TII tiles in the loader.

```bash
ANOMALY_GSI_LIDAR_COVERAGE_LAYERS='["https://gsi.geodata.gov.ie/server/rest/services/Lidar/IE_GSI_LiDAR_Coverage_OPW_NASC_IE26_ITM/FeatureServer/3","https://gsi.geodata.gov.ie/server/rest/services/Lidar/IE_GSI_LiDAR_Coverage_GSI_DCHG_DP_IE26_ITM/FeatureServer/0","https://gsi.geodata.gov.ie/server/rest/services/Lidar/IE_GSI_LiDAR_Coverage_OPW_IE26_ITM/FeatureServer/3","https://gsi.geodata.gov.ie/server/rest/services/Lidar/IE_GSI_LiDAR_Coverage_TII_IE26_ITM/FeatureServer/0","https://gsi.geodata.gov.ie/server/rest/services/Lidar/IE_GSI_LiDAR_Coverage_WH_CoCo_IE26_ITM/FeatureServer/0"]' uv run anomaly run-cell <cell ids...>
```

## Featherbed batch and LiDAR coverage (30 Dec 2026)
- **Batch `featherbed-itm710-722-2026-12-30`** (run `b31fbd4f5ac9`, blind): 10 cells, ITM_710_722 to ITM_714_722 and ITM_710_723 to ITM_714_723, on the northern fringe of Featherbed Forest / Glenasmole. Claude Code reported 38 candidates; after reviewing all of them against hillshade and LRM, 15 were rejected (quarries, landslips, forestry, modern features or indistinct traces) and 4 downgraded, leaving **23 candidates**. 19 of the 23 are marked `combined` because they show in both hillshade and LRM. **SMR recall: 4/27** within both 50 m and 60 m (14.8%). 3 of the 40 tiles had no LiDAR at all and others were only partly covered; the export marks all 10 cells analysed. Merged locally into main `72b150ca4cb521d2b9b74c724c2255fe4ed46596` (PR #10) and deployed to https://anomalymap.org/ on 30 Dec 2026 as gh-pages `f2d6c108e4e5f9fac2026eff636add8ebe1e61b8`, with Joe's explicit approval. Verified live: all published files matched, and the map showed 56 candidates (33 Rathcroghan + 23 Featherbed) with no console errors.

- **Parked: southern Featherbeds.** The southern Featherbeds (The Featherbeds locality, Featherbed Bog, southern Featherbed Forest, Glencree, Lough Bray, Kippure) has no open GSI LiDAR as of 30 Dec 2026. It is **parked until open coverage appears**.

**OPW NASC 2 m coverage layer.** `https://gsi.geodata.gov.ie/server/rest/services/Lidar/IE_GSI_LiDAR_Coverage_OPW_NASC_IE26_ITM/FeatureServer/3` indexes the Office of Public Works 2 m DTM tiles distributed by GSI (`https://gsi.geodata.gov.ie/downloads/LiDAR/OPW_NASC/`). The downloaded tiles are licensed CC BY 4.0 and must also credit the Office of Public Works (LICENCES.md). It is not among the four defaults in `backend/anomaly/settings.py`. With the defaults the northern Featherbed / Glenasmole fringe had no downloadable LiDAR; adding this layer supplied 2 m data for part of the 10 cells. It does not cover the southern Featherbeds. The 2 m data is coarser than 1 m surveys, individual tiles can be only partly covered, and the tile outline can extend beyond the valid pixels.

**Override.** Set `ANOMALY_GSI_LIDAR_COVERAGE_LAYERS` to a JSON list of layer URLs before creating the run with `anomaly run-cell`. The override **replaces** the default list, so repeat the four defaults and append the extra layer:

```bash
ANOMALY_GSI_LIDAR_COVERAGE_LAYERS='["https://gsi.geodata.gov.ie/server/rest/services/Lidar/IE_GSI_LiDAR_Coverage_GSI_DCHG_DP_IE26_ITM/FeatureServer/0","https://gsi.geodata.gov.ie/server/rest/services/Lidar/IE_GSI_LiDAR_Coverage_OPW_IE26_ITM/FeatureServer/3","https://gsi.geodata.gov.ie/server/rest/services/Lidar/IE_GSI_LiDAR_Coverage_TII_IE26_ITM/FeatureServer/0","https://gsi.geodata.gov.ie/server/rest/services/Lidar/IE_GSI_LiDAR_Coverage_WH_CoCo_IE26_ITM/FeatureServer/0","https://gsi.geodata.gov.ie/server/rest/services/Lidar/IE_GSI_LiDAR_Coverage_OPW_NASC_IE26_ITM/FeatureServer/3"]' uv run anomaly run-cell <cell ids...>
```

Run that from the usual working directory (`backend/`). Tiles are preferred by the resolution closest to the output cell size, then by layer order. The current exporter does not add the OPW credit by itself: for batches using this layer, add the Office of Public Works attribution to the batch's `data_sources` and run `uv run anomaly validate-data`.

**Recommendation:** keep OPW NASC as an opt-in layer for now. It should become a default later, appended last, once overlap with existing layers is tested and OPW attribution is added automatically. No default was changed for this batch.

## Tibradden east batch (31 Dec 2026)
- **Batch `tibradden-east-itm715-722-2026-12-31`** (run `0b5d4297586f`, blind): 15 cells, ITM E 715000-719000 x N 722000-726000, excluding ITM_715_724 (already published in Kilakee north). All 64 tiles have real LiDAR. Claude Code reported 35 candidates; 3 were in the already published cell, and operator review rejected 27 of the rest, leaving **5 candidates**: 2 enclosures, 2 barrows and 1 structure (confidences 0.40 x2, 0.25 x3). **SMR recall: 2/48** within 50 m and 60 m (4.2%). Run with OPW NASC first after clearing stale cached renders; OPW NASC credit added to the batch `data_sources`. Merged locally into main `5501cf9` (PR #15) and deployed to https://anomalymap.org/ on 31 Dec 2026 as gh-pages `783928a`, with Joe's explicit approval.

## Domain and analytics (30 Dec 2026)
- **Domain:** https://anomalymap.org/ (live since 30 Dec 2026; Let's Encrypt certificate issued and HTTPS enforced; deploy recorded in ROADMAP.md). Registrar/DNS: Cloudflare, zone `anomalymap.org`. Every record is **DNS only (not proxied)**, so GitHub Pages serves TLS itself:
  - apex `A`: 185.199.108.153, 185.199.109.153, 185.199.110.153, 185.199.111.153
  - apex `AAAA`: 2606:50c0:8000::153, 2606:50c0:8001::153, 2606:50c0:8002::153, 2606:50c0:8003::153
  - `www` `CNAME`: joe2far.github.io (GitHub redirects www to the apex)
- **Base path:** the static build is served from the root, base `/` (`npm run build:static`; `BASE_PATH=/other/` still overrides it, e.g. for a preview). `frontend/public/CNAME` contains `anomalymap.org` and lands in the root of every static build, so each `gh-pages` deploy keeps the custom domain (the deploy replaces the whole branch, so a CNAME that GitHub's settings page commits would otherwise be wiped).
- **Old links:** GitHub redirects `https://joe2far.github.io/anomaly/<path>` directly to `https://anomalymap.org/<path>`. As a fallback, the build's `404.html` (generated by `frontend/scripts/legacy-redirect.mjs` when the base is `/`) sends requests for `https://anomalymap.org/anomaly/<path>` on to `/<path>` with the query and `#/c/<id>` hash kept. The service worker never handles those paths.
- **Old installed app:** the PWA installed from `joe2far.github.io/anomaly/` (live since 30 Dec 2026) has a service worker on that old origin. After the move its `sw.js` URL redirects, so browsers cannot update it, and the installed app will most likely fail or show a stale shell. People who installed it should remove it and install from https://anomalymap.org/. (Optional, Joe's call: before the switch, deploy a one-off `sw.js` to the old base that calls `self.registration.unregister()` and give it a few days.)
- **Analytics:** Cloudflare Web Analytics, free plan, cookieless. Site for host `anomalymap.org`, site tag `e6c22fa703854e9e92d03bef15bd1cfc`, `auto_install` off (the zone is not proxied, so Cloudflare cannot inject it). The public beacon token `f3a1af094b424ac8a864fcd14ce6817f` is not a secret: it is in the snippet in `frontend/index.html`. `frontend/scripts/analytics.mjs` removes the snippet from the local app and the dev servers, so only `npm run build:static` output loads `https://static.cloudflareinsights.com/beacon.min.js` (it reports to `cloudflareinsights.com`). The service worker never intercepts or caches either host (it ignores all cross-origin requests; tested in `frontend/scripts/pwa.test.mjs`). The About page has one sentence about it. Dashboard: Cloudflare → Analytics & Logs → Web Analytics. No paid Cloudflare features are used.

## Launch (29 Dec 2026)
_Historical record of the launch. The current domain, base path and redeploy steps are in "Domain and analytics" above and the runbook below._
- **Live URL:** https://joe2far.github.io/anomaly/ — launched **29 Dec 2026**, approved by Joe. The repo is public.
- **Releases:** PR #7 merged into main as 88f2f27, including the M3 work from PR #6. First deploy: gh-pages commit e28381a, built from main 88f2f27. First batch: 33 Rathcroghan candidates.
- **Hosting:** free GitHub Pages from the `gh-pages` branch, root `/`. No custom domain. Code is MIT; `data/` is CC BY 4.0.
- **Redeploy:** get Joe's approval, pull main, run `BASE_PATH=/anomaly/ npm run build:static` in `frontend/`, copy `frontend/dist-static/` (including `.nojekyll`) into a `gh-pages` worktree, commit as Joe Farrell with the noreply address, push normally, wait for the Pages build and verify the live site. Merging to main does not redeploy. Full runbook: OPS.md.
- **Privacy:** Joe accepted that his Gmail address is on 10 old commits and chose to make the repo public as it is, without rewriting history. GitHub also recorded the same address on the PR #7 merge commit (88f2f27). New commits made locally use Joe Farrell <1777210+joe2far@users.noreply.github.com>.

## Status
Analysis tools still run locally (v1 is local-first by decision; v2 hosted backend jobs comes after v1 is proven, see ROADMAP.md). The static map is public on GitHub Pages since 29 Dec 2026; there is no hosted backend. CI (GitHub Actions: backend ruff + pytest, frontend tsc + build) is on main since PR #4 was merged. M2 real data (GSI LiDAR, NMS SMR, configurable Tailte client) was merged to main on 1 Nov 2026 (PR #5, 4c7d4cc). M3 definitive trial (29 Dec 2026, Claude Code worker, run `de25818d3db9`: 12 of 13 SMR records within 50 m) was merged to main via PR #7 (including PR #6); results and candidates to label are in `docs/m3/`.

**Static site (merged in PR #7, 29 Dec 2026):** Anomaly can also be published as a static GitHub Pages map (`frontend/`, `npm run build:static`), with no backend, API or AI token. Its data is the committed files in `data/` (`manifest.json`, `batches/*.geojson`, `queue.csv`). Batches are produced offline with `anomaly export-batch` and checked by `anomaly validate-data`, which CI runs. Contributors follow CONTRIBUTING.md. **The site is live at https://anomalymap.org/ (since 30 Dec 2026) and the repo is public.** Every redeploy needs Joe's approval.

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
| GitHub Pages | Static site hosting (`gh-pages`), custom domain anomalymap.org | Free; live |
| Cloudflare DNS (zone anomalymap.org) | Apex A/AAAA to GitHub Pages, `www` CNAME; DNS only, not proxied | Free; configured 30 Dec 2026 |
| Cloudflare Web Analytics | Cookieless visit counts for anomalymap.org | Free; snippet in `frontend/index.html` |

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
Joe approves: merges to main, any deploy or public sharing of findings, paid APIs or spend, and outreach (e.g. to archaeologists or NMS). Joe decided on 29 Dec 2026 to publish exact points for all candidates, including unrecorded ones, on the static site. Coordinates are not blurred, rounded or withheld. Joe approved making the repo and site public on 29 Dec 2026; every push to `gh-pages` still needs his approval.

**Commit identity rule:** every commit in this repo (main, branches and `gh-pages`) uses **Joe Farrell <1777210+joe2far@users.noreply.github.com>** as both author and committer. Never write a personal email address into the repo, in files or commit metadata. Contributors use their own GitHub `noreply` address.

## Static site: GitHub Pages deploy runbook

Live URL: https://anomalymap.org/ (custom domain since 30 Dec 2026; launched 29 Dec 2026) from repo `joe2far/anomaly`. The old https://joe2far.github.io/anomaly/ redirects here. The repo is public. Every redeploy needs Joe's explicit approval.

**Setup (completed 29 Dec 2026).** Settings → Pages → Build and deployment → *Deploy from a branch*, branch `gh-pages`, path `/`. `gh-pages` is an orphan branch. It contains only the static build output (the contents of `frontend/dist-static/`, including `.nojekyll`, `CNAME`, `404.html` and `data/`). Merging to main does **not** redeploy. There is no deploy workflow, and CI stays read-only (`permissions: contents: read`). **Every push to `gh-pages` needs Joe's approval.**

**Custom domain, one-time (completed 30 Dec 2026, including Enforce HTTPS).** DNS is already in Cloudflare (see "Domain and analytics"). After the first deploy that contains `CNAME`, Settings → Pages → *Custom domain* should show `anomalymap.org` (enter it and save if it does not; if GitHub commits its own `CNAME` to `gh-pages`, it has the same content as ours). Wait for the DNS check and the certificate, then tick *Enforce HTTPS*. Not yet done (account settings UI only): verify `anomalymap.org` under the account's Settings → Pages → *Verified domains* (a TXT record in Cloudflare) to prevent domain takeover. Keep the Cloudflare records DNS only; proxying them would break GitHub's certificate.

**Deploy steps**
1. Get Joe's approval for this specific deploy (what commit of main, what changed).
2. Start from a clean, up-to-date main: `git checkout main && git pull --ff-only && git status` (must be clean).
3. `cd frontend && npm ci`.
4. Checks: `cd backend && uv sync --extra dev && uv run ruff check anomaly tests && uv run pytest -q && uv run anomaly validate-data`. Then `cd frontend && npx tsc -b --noEmit && npm test && npm run build`.
5. Build: `cd frontend && npm run build:static` (output `frontend/dist-static/`, base `/`; do not set `BASE_PATH` for the live site, it is only for builds served under another path). Check that `dist-static/index.html` references `/assets/...` and `/manifest.webmanifest` and contains the `static.cloudflareinsights.com/beacon.min.js` snippet; that `dist-static/CNAME` contains exactly `anomalymap.org`; and that `dist-static/.nojekyll`, `dist-static/404.html`, `dist-static/data/manifest.json`, `dist-static/manifest.webmanifest`, `dist-static/sw.js` and `dist-static/icons/` exist (`sw.js` starts with `self.__ANOMALY_SW__ = {"base":"/"`, and its precache list has no `CNAME` or `404.html`).
6. Prepare `gh-pages` in a temporary worktree and replace its contents:
   ```bash
   git fetch origin gh-pages || true
   git worktree add /tmp/anomaly-gh-pages gh-pages \
     || git worktree add --orphan -b gh-pages /tmp/anomaly-gh-pages   # first deploy only
   cd /tmp/anomaly-gh-pages
   git rm -rq --ignore-unmatch . && git clean -fdxq
   cp -a <repo>/frontend/dist-static/. .
   test "$(cat CNAME)" = anomalymap.org   # the custom domain must survive every deploy
   ```
7. Secret scan of exactly what will be published: `gitleaks dir /tmp/anomaly-gh-pages -c <repo>/.gitleaks.toml --redact` (must report no leaks; `.gitleaks.toml` allows only the exact public Cloudflare beacon token in `index.html`, which is not a secret). Also `grep -rIl '@gmail\|@yahoo\|@outlook\|@hotmail' .` must find nothing.
8. Commit with the project identity:
   ```bash
   git add -A
   git -c user.name="Joe Farrell" -c user.email="1777210+joe2far@users.noreply.github.com" \
     commit -m "Deploy static site from main <short-sha>"
   ```
   `git show --stat HEAD` must not show `CNAME` deleted.
9. Push: `git push origin gh-pages` (never `--force`).
10. Wait for the Pages build: `gh api repos/joe2far/anomaly/pages/builds/latest --jq '.status,.commit'` until `built` with the new commit (`errored` means stop and investigate). Then `gh api repos/joe2far/anomaly/pages --jq '.cname,.https_enforced'` must print `anomalymap.org` and (once enabled) `true`.
11. Verify every published file byte for byte. For each file `f` in the worktree except `404.html`, run `curl -fsSL "https://anomalymap.org/$f" | cmp - "$f"`. Every file must match. `404.html` is served (status 404) for missing paths: `curl -sS https://anomalymap.org/nope | cmp - 404.html`. Old links: `curl -sI https://joe2far.github.io/anomaly/` must redirect to `https://anomalymap.org/`. In a browser `https://joe2far.github.io/anomaly/#/about` must end on `https://anomalymap.org/#/about`. `https://www.anomalymap.org/` must redirect to the apex.
12. Browser checks: the first-visit disclaimer shows and stays dismissed after a reload; the map loads OSM tiles and the candidates; filters (category, minimum confidence, SMR-matched/new) work; clicking a candidate opens the detail panel; the coverage layers toggle; the About page shows the disclaimer and attributions; the map's attribution control credits GSI, NMS, OpenStreetMap and MapLibre; there are no console errors. Analytics: the Network tab shows `beacon.min.js` from `static.cloudflareinsights.com` and a report to `cloudflareinsights.com`, neither served by the service worker, and the visit shows up in the Cloudflare Web Analytics dashboard for `anomalymap.org`. Installable app: in Chrome DevTools → Application, the manifest shows no errors and `sw.js` is activated with scope `https://anomalymap.org/`; after one visit, an offline reload still shows the shell and the candidates. Phones that already have the app from anomalymap.org pick up the new deploy on the next launch (navigations are network-first and a new `sw.js` takes over and reloads the page). Apps installed from the old `joe2far.github.io/anomaly/` need reinstalling (see "Domain and analytics").
13. Record the deploy in ROADMAP.md (date, main commit, gh-pages commit, who approved), then remove the worktree: `git worktree remove /tmp/anomaly-gh-pages`.

**Rollback.** In a `gh-pages` worktree, `git revert <bad commit>` (a new commit, same identity as step 8), push normally, then repeat steps 10–12. Never force-push `gh-pages`. A rollback is just another deploy for the service worker: the reverted build has a different `sw.js` version, so installed apps switch back on their next launch (to retire the worker completely, deploy a `sw.js` that calls `self.registration.unregister()`). Do not revert past the first anomalymap.org deploy without also removing the custom domain in Settings → Pages: older builds use base `/anomaly/` and have no `CNAME`. Rollbacks also need Joe's approval, unless the deploy published something that must come down at once; in that case revert first and tell Joe immediately.
