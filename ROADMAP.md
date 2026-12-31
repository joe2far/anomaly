# Anomaly · Ireland — Roadmap

_Owner: oo-anomaly (handed over by Devsy on 30 Dec 2026). Created 14 Oct 2026. Updated 31 Dec 2026. Update after every PR._

## Inclusive re-review deployment (31 Dec 2026)
Joe explicitly approved merging and deploying PR #16. Merged locally into main as `29cef49ec3127971e25c683dc6d2a54d9d026b98`, plus the MapLibre candidate radius fix. Deployed from main `42220febb4054610138840a7242448bd1157b69b` to https://anomalymap.org/ as gh-pages `d3f4e2abd26f896334d46da37e9eda67566c379c`, keeping the CNAME for anomalymap.org and HTTPS enforcement. Before and after deployment, Chrome at desktop (1440 px) and mobile (390 px) widths rendered all 204 candidates with no console errors; low-confidence points were visibly smaller and fainter. All 28 published files matched the build byte for byte, and all six batch GeoJSON files loaded. PR #16 shows as merged.

## Candidate radius style fix (31 Dec 2026)
Before publishing PR #16, MapLibre's style validator rejected the new candidate radius expression: zoom must be the input to a top-level interpolate/step expression. `frontend/src/static/candidateStyle.ts` now uses a top-level zoom interpolation, and `frontend/scripts/style.test.mjs` checks the result with MapLibre's validator. Included in main and deployed on 31 Dec 2026.

## Inclusive re-review of the Dublin mountain batches (31 Dec 2026)
PR #16 (`data/inclusive-review`), merged locally and deployed on 31 Dec 2026 (see the inclusive re-review deployment above).
The five Dublin mountain batches were re-reviewed under the inclusive policy (see CLAUDE.md): previously rejected hollows, pits, depressions, faint rings, mounds and ridges were restored at low confidence (0.10-0.20). Counts: Featherbed 23 -> 29, Kilakee north 4 -> 30, Saggart / Lugg 8 -> 31, Kilakee west / Glenasmole 4 -> 51, Tibradden east 5 -> 30 (44 -> 171; 204 including Rathcroghan's 33). Three rejected Tibradden east findings in ITM_715_724 went to Kilakee north, as did 5 restored Kilakee west findings in ITM_708_724 / ITM_709_724; 3 more Kilakee west findings there duplicated restored Kilakee north candidates and were not added twice. Existing candidate IDs are unchanged and restored candidates are appended. SMR recall within 60 m: Featherbed 4 -> 6 of 27, Kilakee north 0 of 14, Saggart / Lugg 7 -> 8 of 28, Kilakee west 1 -> 4 of 17, Tibradden east 2 -> 3 of 48. The map now draws low-confidence candidates smaller and fainter. The About page already says not to dig, so no line was added.

## About page category legend and credits (31 Dec 2026)
Merged locally and deployed on 31 Dec 2026 (PR #14; main `5501cf9`, gh-pages `783928a`).
Added a table to the About page explaining all 15 main candidate categories, with the public map's marker colours and an explanation of confidence. The sidebar's Layers & legend section links to it. The About page's OPW NASC credit now covers the Dublin Mountains generally (Featherbed, Kilakee, Glenasmole and Lugg), and the map's attribution bar wraps so all credits remain readable without covering the scale.

## Deployment and handover (30 Dec 2026)
Joe approved the merge and redeploy on 30 Dec 2026 at 17:56 Dublin time. PR #9 was merged into main as `7f4ff88f4f7d85fdfa8e881ab3c95f8002158fa2` and deployed to GitHub Pages as `450ec1780773efdafc5dc8b257968d76c7ab6e4d`, including the Google Maps links from PR #8. The live site was verified: all 33 candidates load, Google Maps links work, and the manifest and service worker are available under `/anomaly/`.

Anomaly is handed to its operating bot **oo-anomaly** as of 30 Dec 2026. Merges, deploys and paid services still need Joe's approval.

## About page legend and Tibradden east deployment (31 Dec 2026)
Joe explicitly approved merging and deploying PRs #14 (About page category legend and credits) and #15 (Tibradden east batch) on 31 Dec 2026. Both were merged locally into main `5501cf94ff7f45f51fe9a055eb9cd5deb290526e` and deployed to https://anomalymap.org/ as gh-pages `783928ae7961db5553587073a3bdd89fc7b0a155`, keeping the `CNAME` for anomalymap.org. Verified live: all published files matched the build, and the map showed 77 candidates (the previous 72 plus 5 Tibradden east) with no console errors. The About page showed the category legend and the full OPW credit at desktop (1440 px) and mobile (390 px) widths. Both PRs show as merged.

## Kilakee north, Saggart / Lugg and Kilakee west / Glenasmole deployment (31 Dec 2026)
Joe explicitly approved merging and deploying all three batches (PRs #11, #12 and #13) on 31 Dec 2026. The stack was merged locally into main `bd16df1d196db99fd2af5b2f9aeaae089c7d8949` and deployed to https://anomalymap.org/ as gh-pages `4bd187bfb2aef3a6819365a3249e3a1da5dc092b`, keeping the `CNAME` for anomalymap.org. Verified live: all published files matched the build, and the map showed 72 candidates (33 Rathcroghan, 23 Featherbed, 4 Kilakee north, 8 Saggart / Lugg, 4 Kilakee west / Glenasmole) with no console errors. PR #11 shows as merged; PRs #12 and #13 still show as open because they target the stacked branches, although their commits are in main. Tibradden east is left for a later run.

## Kilakee west / Glenasmole batch (31 Dec 2026)
- **Batch `kilakee-west-itm706-723-2026-12-31`** (run `3c76e9166b55`, blind): 10 cells, E 706000-710000, N 723000-726000, minus ITM_708_724 and ITM_709_724, which were already in the Kilakee north batch. All 48 tiles have real LiDAR. Claude Code reported 59 candidates; operator review rejected 55, leaving **4 candidates** (3 ringforts, 1 barrow). **SMR recall: 1/17** within 50 m and 60 m. Merged locally into main `bd16df1` (PR #13) and deployed to https://anomalymap.org/ on 31 Dec 2026 as gh-pages `4bd187b`, with Joe's explicit approval. Later: Tibradden east.

## Saggart / Lugg batch (31 Dec 2026)
- **Batch `saggart-lugg-itm702-722-2026-12-31`** (run `6cbcc8cbff05`, blind): 12 cells, E 702000-705000, N 722000-726000. 2 of 48 tiles have no LiDAR and 6 are partly covered. Claude Code reported 34 candidates; operator review rejected 26, leaving **8 candidates** (3 barrows, 3 enclosures, 1 ringfort, 1 cluster of small mounds). **SMR recall: 7/28** within 50 m and 60 m. Merged locally into main `bd16df1` (PR #12) and deployed to https://anomalymap.org/ on 31 Dec 2026 as gh-pages `4bd187b`, with Joe's explicit approval. Next: Kilakee west / Glenasmole; later, Tibradden east.
- **Saggart Hill / Slievethoul itself has no open LiDAR**, so it stays unanalysed.

## Kilakee north batch and LiDAR notes (31 Dec 2026)
- **Batch `kilakee-itm708-724-2026-12-31`** (run `1a65ef82e9fa`, blind): 8 cells, ITM_708_724 to ITM_715_724, north of the published Featherbed block. Claude Code reported 23 candidates; operator review rejected 19 and downgraded 2, leaving **4 candidates**, all `combined`. **SMR recall: 0/14** within 50 m and 60 m. Merged locally into main `bd16df1` (PR #11) and deployed to https://anomalymap.org/ on 31 Dec 2026 as gh-pages `4bd187b`, with Joe's explicit approval. Next in this series: Saggart / Lugg (E 702000-705000, N 722000-725000); later, Kilakee west / Glenasmole and Tibradden east.
- **Southern Featherbeds re-check (31 Dec 2026):** still no open LiDAR south of about N 722000 between about E 706000 and E 715000 (Featherbed Bog, southern Featherbed Forest, Glencree, Lough Bray, Kippure, Seahan, Corrig). Stays parked. Saggart Hill / Slievethoul itself also has no LiDAR.
- **TII -99 no-data issue:** some TII tiles are almost all -99 but don't tag it as nodata, and TII is preferred over an appended OPW NASC layer, giving flat grey tiles. Workaround: put OPW NASC first in `ANOMALY_GSI_LIDAR_COVERAGE_LAYERS` and clear stale cached renders (OPS.md).

## Featherbed batch and LiDAR coverage (30 Dec 2026)
- **Batch `featherbed-itm710-722-2026-12-30`** (run `b31fbd4f5ac9`, blind): 10 cells, ITM_710_722 to ITM_714_722 and ITM_710_723 to ITM_714_723, on the northern fringe of Featherbed Forest / Glenasmole. Claude Code reported 38 candidates; after reviewing all of them against hillshade and LRM, 15 were rejected (quarries, landslips, forestry, modern features or indistinct traces) and 4 downgraded, leaving **23 candidates**. 19 of the 23 are marked `combined` because they show in both hillshade and LRM. **SMR recall: 4/27** within both 50 m and 60 m (14.8%). 3 of the 40 tiles had no LiDAR at all and others were only partly covered; the export marks all 10 cells analysed. Merged locally into main `72b150ca4cb521d2b9b74c724c2255fe4ed46596` (PR #10) and deployed to https://anomalymap.org/ on 30 Dec 2026 as gh-pages `f2d6c108e4e5f9fac2026eff636add8ebe1e61b8`, with Joe's explicit approval. Verified live: all published files matched, and the map showed 56 candidates (33 Rathcroghan + 23 Featherbed) with no console errors.

- **Parked: southern Featherbeds.** The southern Featherbeds (The Featherbeds locality, Featherbed Bog, southern Featherbed Forest, Glencree, Lough Bray, Kippure) has no open GSI LiDAR as of 30 Dec 2026. It is **parked until open coverage appears**.
- **OPW NASC 2 m coverage layer:** not in the default coverage layers; this batch enabled it with `ANOMALY_GSI_LIDAR_COVERAGE_LAYERS` (see OPS.md). **Recommendation:** add it later as the last default layer, because it is open (CC BY 4.0) and was the only open LiDAR found for this block. First test overlapping areas and make the exporter credit the Office of Public Works automatically. Default coverage layers are unchanged.

## Custom domain and analytics (30 Dec 2026): done
- [x] **Custom domain https://anomalymap.org/** (live 30 Dec 2026). Cloudflare DNS (zone `anomalymap.org`, DNS-only) points the apex at GitHub Pages and `www` at `joe2far.github.io`. The static build now uses base `/` (`BASE_PATH` still overrides it), and `frontend/public/CNAME` (`anomalymap.org`) is in the root of every static build, so deploys keep the domain. Manifest `scope`/`start_url` and the service worker scope are `/`. GitHub redirects `joe2far.github.io/anomaly/<path>` directly to `anomalymap.org/<path>`, keeping `#/c/<id>` candidate links; a generated `404.html` also forwards `anomalymap.org/anomaly/<path>` to `/<path>`.
- [x] **Cloudflare Web Analytics** (free, cookieless; site for host `anomalymap.org`, manual snippet because the zone is not proxied). The beacon is in `frontend/index.html` and kept only in `npm run build:static`; the local app and dev servers strip it. The service worker never intercepts it (test in `frontend/scripts/pwa.test.mjs`). One sentence on the About page mentions it.
- **Deployed 30 Dec 2026:** main `19d7483aacf50737f94043819c3b61f65ac5699e` → gh-pages `5f43bdbfe2f412a506b2905c483d80978ed04f0b`, following Joe's request to set up the newly registered domain. HTTPS certificate issued and enforced. Runbook: OPS.md.

## Path (decided 15 Oct 2026): local-first, then hosted
- **v1 = local.** Joe runs anomaly on his own machine: draws a box (AOI) on the map UI, the app pulls down the data for that area, a local Claude Code instance (`/analyse`) analyses the tiles, and Joe reviews the anomalies it finds and publishes them. Goal: prove the solution end to end on one machine. Covers M1, M2 and M3 below.
- **v2 = hosted.** Same map UI, but analysis runs as backend jobs on a job queue, with Claude Code (or an equivalent) as the backend worker. Starts only after v1 is proven; reuses the same GUI. Not started; milestone M4 below.
- **Map UI, as built:** MapLibre GL with an OpenStreetMap raster base layer (`frontend/src/components/Map.tsx`), not Google Maps. **Open item:** if Joe expects Google Maps as the base map, that needs a decision. CLAUDE.md rule 2 forbids Google/Bing/Esri imagery for analysis (ToS), so analysis imagery stays Tailte/GSI regardless; Google would only ever be a display base layer, and its terms would need checking first.
- **Google Maps link (PR #8, merged into main 30 Dec 2026 12:22 UTC as 129efc2; deployed 30 Dec 2026, gh-pages 450ec17):** candidate lat/lon (WGS84, 6 dp) in the static detail panel and the local Findings detail is now an outbound "Open in Google Maps" link (new tab). Link only: no Google imagery, base layer or analysis. Unit test `frontend/scripts/gmaps.test.mjs` runs in CI via `npm test`.
- **Lighter disclaimer + installable app (PR #9, merged into main 30 Dec 2026 as 7f4ff88; deployed, gh-pages 450ec17):** from Joe's phone feedback. The disclaimer stays in full in the first-visit dialog (once, localStorage) and on the About page, with the header "About & disclaimer" link; the map overlay banner and the yellow footer bar are gone, and the candidate detail shows one muted line ("Unverified AI candidate. Don't enter land without permission; never dig."). Map credits (GSI, NMS SMR, OSM, MapLibre) moved into MapLibre's attribution control (compact ⓘ on phones). The static site is now a PWA: `manifest.webmanifest` ("Anomaly · Ireland" / "Anomaly", standalone, scope and start_url = the base), icons 192/512 + maskable + apple-touch-icon, iOS meta tags, and a small custom service worker (`frontend/scripts/pwa.mjs`, `pwa-sw.js`; no new dependencies) that precaches the shell, serves data network-first with offline fallback, never touches cross-origin requests (no OSM tile caching), and only deletes its own caches. Optional dismissible "Install" hint when Chrome offers it. The local full-stack app had no shared disclaimer UI, so it is unchanged apart from the shared head tags. Verified in headless Chrome (manifest, no installability errors, SW registration, offline reload, update takeover).
- **"Publish" (defined 29 Dec 2026): a static GitHub Pages map.** It needs no AI token and no hosted API. Claude Code analyses 1 km ITM grid cells in batches offline (`anomaly run-cell`, then `claude -p "/analyse <run_id>"`). `anomaly export-batch` turns each completed run into `data/batches/<id>.geojson` plus `data/manifest.json` and `data/queue.csv`. These files are committed to git and the static site (`npm run build:static`) reads them. Others contribute the same way on their own Claude plan, through PRs that CI validates (`anomaly validate-data`, with an SMR recall score). **Joe decided (29 Dec 2026) to publish exact points for all candidates, including unrecorded ones.** The site has been live at https://joe2far.github.io/anomaly/ since 29 Dec 2026 and the repo is public; it moved to https://anomalymap.org/ on 30 Dec 2026 (see above). Every further deploy needs Joe's approval (runbook in OPS.md).

## Launch (29 Dec 2026)
_Historical record of the launch. Since 30 Dec 2026 the site is at https://anomalymap.org/ with base `/` (see "Custom domain and analytics" above and OPS.md for the current redeploy steps)._
- **Live URL:** https://joe2far.github.io/anomaly/ — launched **29 Dec 2026**, approved by Joe. The repo is public.
- **Releases:** PR #7 merged into main as 88f2f27, including the M3 work from PR #6. First deploy: gh-pages commit e28381a, built from main 88f2f27. First batch: 33 Rathcroghan candidates.
- **Hosting:** free GitHub Pages from the `gh-pages` branch, root `/`. No custom domain. Code is MIT; `data/` is CC BY 4.0.
- **Redeploy:** get Joe's approval, pull main, run `BASE_PATH=/anomaly/ npm run build:static` in `frontend/`, copy `frontend/dist-static/` (including `.nojekyll`) into a `gh-pages` worktree, commit as Joe Farrell with the noreply address, push normally, wait for the Pages build and verify the live site. Merging to main does not redeploy. Full runbook: OPS.md.
- **Privacy:** Joe accepted that his Gmail address is on 10 old commits and chose to make the repo public as it is, without rewriting history. GitHub also recorded the same address on the PR #7 merge commit (88f2f27). New commits made locally use Joe Farrell <1777210+joe2far@users.noreply.github.com>.

## Current state (29 Dec 2026)
CI (GitHub Actions: ruff + pytest, frontend tsc + build) and the clean-install fix were merged to main in PR #4. **M2 real data was merged to main on 1 Nov 2026 (PR #5, merge commit 4c7d4cc).** **M3 definitive trial run 29 Dec 2026** with Claude Code as the worker (run `de25818d3db9`, blind, LiDAR-only) on branch `feat/m3-trial`, draft PR #6 (see `docs/m3/M3_TRIAL.md`): 4 tiles, 33 candidate anomalies, **12 of 13 SMR records have a candidate within 50 m (13 of 13 within 60 m); 7 of 8 distinct monuments within 50 m (8 of 8 within 60 m).** 8 candidates lie within 50 m of a record; the other 25 need labels, so precision is unknown. This supersedes the 16 Nov interim (9 of 13, worker not Claude Code). Joe approved finishing v1 privately on 28 Dec 2026, then approved making the repo public on 29 Dec 2026.

**LiDAR is real** and **SMR is real**:
- GSI LiDAR (open, CC BY 4.0): raw DTM tiles are downloaded on demand and cached, and multi-azimuth hillshade and LRM are computed locally. GSI's pre-rendered hillshade services are a fallback.
- NMS SMR (open, CC BY 4.0): `make smr` downloads located records (`--bbox` for just an AOI; 13 in the trial AOI).

**RGB orthophoto is still a stub**, because Tailte orthophotography is licensed (see Blocked on Joe). The analyser is effectively LiDAR-only until Tailte is licensed.

## Static site (merged in PR #7, 29 Dec 2026)
Built, merged and deployed:
- Data format: `data/manifest.json` and `data/batches/*.geojson` (schemas in `data/schema/`), plus `data/queue.csv` (19 starter cells around Rathcroghan, Brú na Bóinne, Tara, Carrowmore, Loughcrew and Dún Ailinne). The national 1 km ITM batch grid (`ITM_<E km>_<N km>`) is documented in `data/README.md`.
- First batch: `rathcroghan-itm578-782-2026-12-29` (run `de25818d3db9`, contributor joe2far). 33 candidates; 12 of 13 SMR records within 50 m, 13 of 13 within 60 m (reproduces M3).
- Tools: `anomaly run-cell`, `export-batch` (DB or `--from-csv`), `validate-data` and `build-smr-index`. `data/reference/smr_index.csv.gz` (about 1.4 MB, 140,429 records) makes the CI SMR score offline and deterministic.
- CI: a new `data` job validates `data/` and writes the recall table to the job summary. The frontend job also runs `build:static`. All jobs are read-only.
- Static UI: map, category/confidence/SMR filters, detail panel, coverage layers, first-visit disclaimer and About page. CONTRIBUTING.md and issue/PR templates are in place. LICENSE (MIT) and data/LICENSE (CC BY 4.0) are added.
- Deploys log: 29 Dec 2026 — main 88f2f27 → gh-pages e28381a, approved by Joe.
  - 30 Dec 2026 — main 7f4ff88 → gh-pages 450ec17 (PRs #8 and #9), approved by Joe.
  - 30 Dec 2026 — main 72b150c → gh-pages f2d6c10 (Featherbed / Glenasmole fringe batch, PR #10), with Joe's explicit approval.
  - 30 Dec 2026 — main 19d7483 → gh-pages 5f43bdb (custom domain anomalymap.org and Cloudflare Web Analytics), at Joe's request to set up the domain.
  - 31 Dec 2026 — main bd16df1 → gh-pages 4bd187b (Kilakee north, Saggart / Lugg and Kilakee west / Glenasmole batches, PRs #11–#13), with Joe's explicit approval.
  - 31 Dec 2026 — main 5501cf9 → gh-pages 783928a (About page category legend and Tibradden east batch, PRs #14 and #15), with Joe's explicit approval.

## Blocked on Joe
- **Tailte orthophoto licence.** No open Tailte ortho endpoint exists: the GeoHive INSPIRE view is access-limited, MapGenie needs credentials, and the GSI Tailte/Imagery folders need a token. A MapGenie/Tailte licence or credentials are needed to turn on real RGB. The client (WMS or ArcGIS export, basic auth or token) is built and tested; it only needs `ANOMALY_TAILTE_ORTHO_*` values in `.env`. Any cost needs Joe's approval.
- **Label the 33 M3 candidates** (hit / miss / unknown) in the `label` column of `candidates.csv` in Drive App Portfolio > anomaly > `m3_claude_2026-12-29/` (image-card PDFs alongside; repo copy `docs/m3/candidates_claude_2026-12-29.csv`). The 16 Nov set was never labelled and is superseded.

## Done
- v1 scaffold (merged 22 Sep 2026, PR #1): FastAPI + SQLModel/SQLite backend (uv), React/Vite/MapLibre frontend, AOI tiling in EPSG:2157, cheap pre-filter, aggregation and ranking, Claude Code `/analyse` analyser (Anthropic API / Ollama optional), feedback (interesting / noise / maybe), source adapters for Tailte orthophoto, GSI LiDAR, OSi historic maps, LPS aerial, NI HER and SMR/NMS.
- CI and clean install (merged to main, PR #4).
- M3 trial and static site launched 29 Dec 2026 (PRs #6 and #7, main 88f2f27).
- M2 real data (merged 1 Nov 2026, PR #5, 4c7d4cc): GSI LiDAR DTM, hillshade and LRM; NMS SMR download and real-schema loader; configurable Tailte client; network-free tests for all of it.

## Known gaps
- RGB orthophoto is a stub until Tailte is licensed (Blocked on Joe).
- GSI open LiDAR coverage is patchy. The Rathcroghan mound itself and Tara have no open DTM; outside coverage the LiDAR layers fall back to stubs.
- OSi historic, LPS aerial (NI) and NI HER are still stubs or fixtures; there is no NI LiDAR.
- `richdem` can't be used: it pins numpy<2. The `lidar` extra uses scipy instead, with an OpenCV fallback.
- Publishing is the static site (live since 29 Dec 2026); map UI is MapLibre/OSM, not Google Maps (see Path).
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
- Shareable outputs: now the static site (see above), live since 29 Dec 2026; redeploys need Joe's approval. Joe decided on 29 Dec 2026 to publish exact points.

## Tibradden east batch (31 Dec 2026)
- **Batch `tibradden-east-itm715-722-2026-12-31`** (run `0b5d4297586f`, blind): 15 cells, ITM E 715000-719000 x N 722000-726000, excluding ITM_715_724 (already published in Kilakee north). All 64 tiles have real LiDAR. Claude Code reported 35 candidates; 3 were in the already published cell, and operator review rejected 27 of the rest, leaving **5 candidates**: 2 enclosures, 2 barrows and 1 structure (confidences 0.40 x2, 0.25 x3). **SMR recall: 2/48** within 50 m and 60 m (4.2%). Merged locally into main `5501cf9` (PR #15) and deployed to https://anomalymap.org/ on 31 Dec 2026 as gh-pages `783928a`, with Joe's explicit approval.
