# Anomaly · Ireland — Operations

_Owner: Devsy (until breakout; future operating officer: oo-anomaly). Updated 1 Nov 2026. Names only — never put secrets in this file or in git._

## Launch (29 Dec 2026)
- **Live URL:** https://joe2far.github.io/anomaly/ — launched **29 Dec 2026**, approved by Joe. The repo is public.
- **Releases:** PR #7 merged into main as 88f2f27, including the M3 work from PR #6. First deploy: gh-pages commit e28381a, built from main 88f2f27. First batch: 33 Rathcroghan candidates.
- **Hosting:** free GitHub Pages from the `gh-pages` branch, root `/`. No custom domain. Code is MIT; `data/` is CC BY 4.0.
- **Redeploy:** get Joe's approval, pull main, run `BASE_PATH=/anomaly/ npm run build:static` in `frontend/`, copy `frontend/dist-static/` (including `.nojekyll`) into a `gh-pages` worktree, commit as Joe Farrell with the noreply address, push normally, wait for the Pages build and verify the live site. Merging to main does not redeploy. Full runbook: OPS.md.
- **Privacy:** Joe accepted that his Gmail address is on 10 old commits and chose to make the repo public as it is, without rewriting history. GitHub also recorded the same address on the PR #7 merge commit (88f2f27). New commits made locally use Joe Farrell <1777210+joe2far@users.noreply.github.com>.

## Status
Analysis tools still run locally (v1 is local-first by decision; v2 hosted backend jobs comes after v1 is proven, see ROADMAP.md). The static map is public on GitHub Pages since 29 Dec 2026; there is no hosted backend. CI (GitHub Actions: backend ruff + pytest, frontend tsc + build) is on main since PR #4 was merged. M2 real data (GSI LiDAR, NMS SMR, configurable Tailte client) was merged to main on 1 Nov 2026 (PR #5, 4c7d4cc). M3 definitive trial (29 Dec 2026, Claude Code worker, run `de25818d3db9`: 12 of 13 SMR records within 50 m) was merged to main via PR #7 (including PR #6); results and candidates to label are in `docs/m3/`.

**Static site (merged in PR #7, 29 Dec 2026):** Anomaly can also be published as a static GitHub Pages map (`frontend/`, `npm run build:static`), with no backend, API or AI token. Its data is the committed files in `data/` (`manifest.json`, `batches/*.geojson`, `queue.csv`). Batches are produced offline with `anomaly export-batch` and checked by `anomaly validate-data`, which CI runs. Contributors follow CONTRIBUTING.md. **The site is live at https://joe2far.github.io/anomaly/ and the repo is public.** Every redeploy needs Joe's approval.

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
Joe approves: merges to main, any deploy or public sharing of findings, paid APIs or spend, and outreach (e.g. to archaeologists or NMS). Joe decided on 29 Dec 2026 to publish exact points for all candidates, including unrecorded ones, on the static site. Coordinates are not blurred, rounded or withheld. Joe approved making the repo and site public on 29 Dec 2026; every push to `gh-pages` still needs his approval.

**Commit identity rule:** every commit in this repo (main, branches and `gh-pages`) uses **Joe Farrell <1777210+joe2far@users.noreply.github.com>** as both author and committer. Never write a personal email address into the repo, in files or commit metadata. Contributors use their own GitHub `noreply` address.

## Static site: GitHub Pages deploy runbook

Live URL: https://joe2far.github.io/anomaly/ from repo `joe2far/anomaly`. **Launched 29 Dec 2026; the repo is public.** Every redeploy needs Joe's explicit approval.

**Setup (completed 29 Dec 2026).** Settings → Pages → Build and deployment → *Deploy from a branch*, branch `gh-pages`, path `/`. `gh-pages` is an orphan branch. It contains only the static build output (the contents of `frontend/dist-static/`, including `.nojekyll` and `data/`). Merging to main does **not** redeploy. There is no deploy workflow, and CI stays read-only (`permissions: contents: read`). **Every push to `gh-pages` needs Joe's approval.**

**Deploy steps**
1. Get Joe's approval for this specific deploy (what commit of main, what changed).
2. Start from a clean, up-to-date main: `git checkout main && git pull --ff-only && git status` (must be clean).
3. `cd frontend && npm ci`.
4. Checks: `cd backend && uv sync --extra dev && uv run ruff check anomaly tests && uv run pytest -q && uv run anomaly validate-data`. Then `cd frontend && npx tsc -b --noEmit && npm run build`.
5. Build: `cd frontend && npm run build:static` (output `frontend/dist-static/`, base `/anomaly/`; override with `BASE_PATH=/other/`). Check that `dist-static/index.html` references `/anomaly/assets/...` and `/anomaly/manifest.webmanifest`, and that `dist-static/.nojekyll`, `dist-static/data/manifest.json`, `dist-static/manifest.webmanifest`, `dist-static/sw.js` and `dist-static/icons/` exist (the build includes the installable-app manifest, icons and service worker; `sw.js` starts with `self.__ANOMALY_SW__ = {"base":"/anomaly/"`).
6. Prepare `gh-pages` in a temporary worktree and replace its contents:
   ```bash
   git fetch origin gh-pages || true
   git worktree add /tmp/anomaly-gh-pages gh-pages \
     || git worktree add --orphan -b gh-pages /tmp/anomaly-gh-pages   # first deploy only
   cd /tmp/anomaly-gh-pages
   git rm -rq --ignore-unmatch . && git clean -fdxq
   cp -a <repo>/frontend/dist-static/. .
   ```
7. Secret scan of exactly what will be published: `gitleaks dir /tmp/anomaly-gh-pages --redact` (must report no leaks). Also `grep -rIl '@gmail\|@yahoo\|@outlook\|@hotmail' .` must find nothing.
8. Commit with the project identity:
   ```bash
   git add -A
   git -c user.name="Joe Farrell" -c user.email="1777210+joe2far@users.noreply.github.com" \
     commit -m "Deploy static site from main <short-sha>"
   ```
9. Push: `git push origin gh-pages` (never `--force`).
10. Wait for the Pages build: `gh api repos/joe2far/anomaly/pages/builds/latest --jq '.status,.commit'` until `built` with the new commit (`errored` means stop and investigate).
11. Verify every published file byte for byte. For each file `f` in the worktree, run `curl -fsSL "https://joe2far.github.io/anomaly/$f" | cmp - "$f"`. Every file must match.
12. Browser checks: the first-visit disclaimer shows and stays dismissed after a reload; the map loads OSM tiles and the candidates; filters (category, minimum confidence, SMR-matched/new) work; clicking a candidate opens the detail panel; the coverage layers toggle; the About page shows the disclaimer and attributions; the map's attribution control credits GSI, NMS, OpenStreetMap and MapLibre; there are no console errors. Installable app: in Chrome DevTools → Application, the manifest shows no errors and `sw.js` is activated with scope `/anomaly/`; after one visit, an offline reload still shows the shell and the candidates. Phones that already have the app pick up the new deploy on the next launch (navigations are network-first and a new `sw.js` takes over and reloads the page).
13. Record the deploy in ROADMAP.md (date, main commit, gh-pages commit, who approved), then remove the worktree: `git worktree remove /tmp/anomaly-gh-pages`.

**Rollback.** In a `gh-pages` worktree, `git revert <bad commit>` (a new commit, same identity as step 8), push normally, then repeat steps 10–12. Never force-push `gh-pages`. A rollback is just another deploy for the service worker: the reverted build has a different `sw.js` version, so installed apps switch back on their next launch (to retire the worker completely, deploy a `sw.js` that calls `self.registration.unregister()`). Rollbacks also need Joe's approval, unless the deploy published something that must come down at once; in that case revert first and tell Joe immediately.
