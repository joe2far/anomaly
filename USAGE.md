# USAGE — Anomaly

A practical, step-by-step guide. Read [README.md](README.md) first for the
2-minute orientation; this is the day-to-day operator manual.

- [1. Before you start](#1-before-you-start)
- [2. The 60-second mental model](#2-the-60-second-mental-model)
- [3. First run: a worked example](#3-first-run-a-worked-example)
- [4. Reading the Findings tab](#4-reading-the-findings-tab)
- [5. Giving feedback (and why it matters)](#5-giving-feedback-and-why-it-matters)
- [6. Switching analyser modes](#6-switching-analyser-modes)
- [7. Iterating: more runs, different AOIs](#7-iterating-more-runs-different-aois)
- [8. Wiring real data sources](#8-wiring-real-data-sources)
- [9. CLI tools](#9-cli-tools)
- [10. Where files live](#10-where-files-live)
- [11. Troubleshooting](#11-troubleshooting)

---

## 1. Before you start

You need:

- macOS or Linux. Windows works under WSL.
- Python 3.11+ (uv brings its own).
- Node 20+.
- A Claude Code installation, ideally already logged in with a Max/Pro
  subscription — Anomaly's default analyser uses your subscription, not
  the API.

One-time install:

```bash
brew install uv                       # macOS; or see https://docs.astral.sh/uv/
cd /path/to/anomaly
make install                          # installs Python + Node deps
make init                             # creates SQLite DB + data dirs
```

A `.env` is not required for v1, but if you want to tweak anything, copy
`.env.example` and edit:

```bash
cp .env.example .env
# Edit ANOMALY_ANALYSER, ANOMALY_MAX_AOI_KM2, etc.
```

---

## 2. The 60-second mental model

Anomaly is **three processes that talk through files on disk**:

```
1. FastAPI backend (port 8000)
   - takes your AOI, tiles it, runs the cheap prefilter
   - writes one task JSON per surviving tile to
     ./data/runs/<run_id>/pending/<task_id>.json

2. Claude Code worker (you, running /analyse in a Claude Code session)
   - reads pending task files
   - opens the three image layers (RGB, hillshade, LRM) for each task
   - writes results to ./data/runs/<run_id>/completed/<task_id>.json

3. React UI (port 5173)
   - lets you draw AOIs, see runs, review findings, click 👍/👎/🤔
   - polls the backend; the backend ingests result files into SQLite as
     they appear
```

The directory-based handoff is the **public contract** between the
pipeline and any worker. Claude Code is one worker; you could swap it for
a script or service that writes the same JSON shape.

---

## 3. First run: a worked example

We'll run over a small AOI near **Rathcroghan, Co. Roscommon** — a real
Iron Age royal complex with many earthworks. It's the canonical demo
because the bundled SMR fixture has Rathcroghan monuments, so the SMR
cross-check has something to match.

### Step 1 — start both servers

```bash
make dev
```

Wait until you see lines like:

```
Uvicorn running on http://0.0.0.0:8000
VITE v5.x ready in xxx ms — Local: http://localhost:5173
```

Open the UI: <http://localhost:5173>.

> If you only see `{"detail":"Not Found"}` at <http://127.0.0.1:8000/>,
> that's the backend, not the UI. The UI is on **port 5173**. Visiting
> port 8000 directly now serves a small landing page that points you to
> the UI.

### Step 2 — draw an AOI

On the map:

1. The starting view is centred on Ireland.
2. Zoom in to roughly Co. Roscommon. Normal trackpad gestures pan and
   zoom; Shift-drag still does MapLibre's box-zoom.
3. Click the **✏ Draw AOI** button (top-left of the map, or in the
   right panel). The cursor becomes a crosshair.
4. **Click and drag** a rectangle on the map. A dashed amber preview
   follows your cursor. Release the mouse to confirm — it becomes a
   solid cyan AOI. Press **Esc** before releasing to cancel.
5. The right panel shows the approximate area. "Redraw" or "Clear"
   buttons let you change your mind.

For Rathcroghan, drag a small rectangle around roughly
`53.770–53.778°N, -8.295 to -8.285°W` (about 1 km square).

> **Don't want to draw?** Expand **"Or enter coordinates"** in the
> right-hand panel. It accepts a bounding box (`-8.295, 53.770, -8.285,
> 53.778`), a centre point with size (`53.774, -8.290 @1km`), or a
> GeoJSON polygon pasted as text. There's a one-click *Use Rathcroghan
> example* button. Lat/lng or lng/lat order is detected from value
> ranges; cardinal letters (N/S/E/W) are accepted.

> AOIs must be inside Ireland (the island). London or Glasgow will be
> rejected with a 400. The hard cap is `ANOMALY_MAX_AOI_KM2` (default
> 25 km²) — keep first runs small (≤2 km²) until you've calibrated.

### Step 3 — fill in label and notes

The right-hand "draw" panel asks for:

- **Label** — anything descriptive, e.g. `rathcroghan smoke test`.
- **Notes** — optional. Anomaly scans this for out-of-scope content; see
  the refusal categories in `backend/anomaly/refusal/__init__.py`. Plain
  notes about the AOI are fine.
- **Include urban tiles** — leave off for first runs. (Urban-skip is
  partially stubbed in v1; townland/built-up polygons aren't wired yet.)

Click **Start run**.

### Step 4 — see the run get scheduled

The UI flips to the **Runs** tab. The new run shows:

```
rathcroghan smoke test                   status: pending
0.08 km² · ROI · claude_code             tiles 0/1 · findings 0
                                         ingest results now
```

Behind the scenes the backend has:

- tiled the AOI into one or more 512×512 px tile-stacks (ground area
  depends on `ANOMALY_LIDAR_TARGET_M_PER_PX`, default 1 m/px ⇒ tiles are
  512 m square)
- fetched the three layer images per tile (RGB orthophoto / hillshade /
  LRM — currently watermarked placeholders, see §8)
- run the cheap prefilter (colour variance, edge density, Hough circles
  on hillshade, LRM stddev)
- written a task file to `./data/runs/<run_id>/pending/<task_id>.json`
  for every tile that survived the prefilter

> **Tip:** open the run folder in your file manager to see this happen
> live: `data/runs/<run_id>/`. The `pending/` dir fills up immediately.

### Step 5 — run the worker

Open Claude Code in the *same repo*. In the prompt, run:

```
/analyse
```

The slash command (defined in `.claude/commands/analyse.md`):

1. Lists every pending task across runs (or for one run if you pass an
   id: `/analyse <run_id>`).
2. For each task, reads the three image files referenced in the task
   JSON.
3. Applies the system prompt at `claude_code/prompts/tile_analysis.md`
   plus the auto-loaded skill at
   `.claude/skills/anomaly-analysis/SKILL.md` (this is where the
   Ireland-specific category cheatsheet lives).
4. Reasons across the three layers and emits a JSON result for each
   task.
5. Writes results into `./data/runs/<run_id>/completed/<task_id>.json`
   and moves the source task into `processed/`.
6. Reports a per-batch summary every 10 tiles.

Expect ~20 seconds to several minutes per tile depending on tile content
and how chatty the reasoning is. The UI updates as results land.

### Step 6 — watch findings appear

Back in the UI, the **Runs** tab now shows progress climbing:

```
tiles 1/1 · findings 1
status: aggregating  →  complete
```

When you see `complete`, switch to the **Findings** tab. Pins appear on
the map, coloured by category. The right pane lists every finding ranked
by score.

---

## 4. Reading the Findings tab

### Filters

Three quick filters at the top:

- **all** — every finding
- **novel (no SMR)** — findings NOT within `ANOMALY_SMR_MATCH_RADIUS_M`
  (default 50 m) of a known SMR/HER record. These are the candidates for
  "unknown unknowns" — what you actually came for.
- **matched SMR** — findings near a known recorded monument. Useful for
  validating that the analyser is *seeing* things correctly; these
  shouldn't excite you, but they shouldn't be empty either.

Plus an "**unreviewed only**" toggle so you can chip through findings
without seeing ones you've already verdicted.

### The list

Each row shows:

| | |
|---|---|
| **Category** | `ringfort`, `fulacht_fiadh`, `earthwork`, `enclosure`, `barrow`, `vegetation_mark`, `geometric_anomaly`, `structure`, `dumping`, `geological`, `other` |
| **Score** (cyan) | The ranked score — see below |
| **Description** | Short factual summary from the analyser |
| **conf** | The analyser's own 0–1 confidence |
| **novel / SMR n m** | Whether a known SMR record is within range |
| **reviewed** | Set after you give feedback |

### What "score" means

```
score = confidence × category_weight × rarity × novelty × modal_bonus
```

- **confidence** — analyser's own 0–1.
- **category_weight** — ringforts/cashels = 1.0, earthworks = 0.9, field
  systems = 0.5, dumping = 0.4, etc. Tunable in
  `backend/anomaly/pipeline/aggregator.py` (`CATEGORY_WEIGHTS`).
- **rarity** — 1/√N for cluster size N. Findings in busy tiles rank
  lower individually.
- **novelty** — 1.0 if no SMR match within radius, 0.6 if matched. This
  is the "unknowns boost".
- **modal_bonus** — 1.1 if the finding was visible in more than one
  layer (`best_evidence: "combined"`), 1.0 otherwise.

You can see the breakdown in the detail pane.

### Pin colours on the map

- 🟠 `ringfort`
- 🔵 `fulacht_fiadh`
- 🟣 `earthwork`
- 🟤 `barrow`
- 🟡 `enclosure`
- 🔷 `geometric_anomaly`
- ⚪ `structure`
- 🟢 `dumping`
- 🟤 `geological`
- 🔴 everything else

Click a pin OR a row in the list — they're linked, the selected finding
gets a white outline on the map.

### The detail pane

Bottom half of the Findings tab when something is selected:

- Title (pretty category) + score
- Description
- A collapsible "reasoning" block — what the analyser *thought*
- Centroid in WGS84
- "best evidence" (rgb / hillshade / lrm / combined)
- If matched to SMR: the classid, classification, distance in metres
- Three feedback buttons: 👍 interesting · 👎 noise · 🤔 maybe

---

## 5. Giving feedback (and why it matters)

Every verdict goes into the `feedback` table with the finding id and an
optional note. Two things happen with it:

1. The finding is marked `reviewed=true`, so the "unreviewed only"
   filter hides it next time.
2. `anomaly tune` (the CLI) summarises feedback and suggests category
   weight adjustments. You drive the tuning loop yourself — it's not
   automatic, but the data is captured for you.

**Be honest in your verdicts, including on matched-SMR findings.** A
"👎 noise" on a known ringfort tells you the analyser hallucinated
something near a real one, which is a real bug to chase.

A typical review pace is 1–3 seconds per finding once you've calibrated
your eye. With the "unreviewed only" filter on, you can keyboard down
the list.

---

## 6. Switching analyser modes

Set `ANOMALY_ANALYSER` in `.env` and restart the backend:

```bash
# Default: your Claude Code subscription does the work via /analyse
ANOMALY_ANALYSER=claude_code

# Direct API calls (faster, costs per-call money, needs key)
ANOMALY_ANALYSER=api
ANOMALY_ANTHROPIC_API_KEY=sk-ant-...
ANOMALY_ANTHROPIC_MODEL=claude-sonnet-4-5

# Local Ollama VLM (offline, private, quality varies)
ANOMALY_ANALYSER=local
ANOMALY_OLLAMA_URL=http://localhost:11434
ANOMALY_OLLAMA_MODEL=qwen2-vl:7b
```

In `api` and `local` modes the backend does the inference inline, so you
don't need to run `/analyse`. Results flow through the same SQLite path.

You can also override per-run by passing `analyser` in the
`POST /api/runs` body (the UI doesn't expose this in v1; use `curl` or
add a Settings tab field).

---

## 7. Iterating: more runs, different AOIs

Anomaly is happy to have many runs side by side. Each run is independent
— its own AOI, its own task and result files, its own findings table
slice.

Suggested workflow:

1. Pick three AOIs:
   - A **known-positive** (e.g. Rathcroghan or Tara) to ensure the
     pipeline still rediscovers known things.
   - A **known-low-yield** (e.g. a square of Connemara blanket bog) to
     measure false-positive rate.
   - A **target** AOI you actually care about — somewhere you want to
     look hard.
2. Run all three. With the Claude Code analyser this is sequential, so
   smaller AOIs finish sooner.
3. Review findings, give feedback.
4. Run `make tune` (or `cd backend && uv run anomaly tune`) to see the
   per-category verdict breakdown.
5. Adjust `CATEGORY_WEIGHTS` in
   `backend/anomaly/pipeline/aggregator.py` if a category is mostly noise
   for you. Re-rank existing runs by calling
   `POST /api/runs/<run_id>/ingest` (it re-aggregates).

---

## 8. Wiring real data sources

v1 ships **watermarked placeholder imagery** ("STUB · tailte_orthophoto"
etc.) so the pipeline can run end-to-end without external dependencies.
Until you wire real endpoints, **no real detection is happening** — the
analyser is reasoning over noise textures.

To replace a stub:

1. Open the source class, e.g.
   `backend/anomaly/datasources/tailte_orthophoto.py`.
2. Add a `_fetch_real(bbox_itm, target_px) -> Path` method that:
   - reprojects the ITM bbox to whatever CRS the service uses
   - calls the service (via `httpx.AsyncClient`)
   - writes the response body to `data/cache/<source>-<key>.png`
   - returns the path
3. Replace the `fetch_bbox_image` body to call `_fetch_real` instead of
   `_fetch_stub`.

The pipeline contract doesn't change — every other module is happy. Run
`make test` and you should still pass.

Per-source landing pages and licence terms are in
[LICENCES.md](LICENCES.md). The **highest leverage** source to wire
first is **Tailte Éireann orthophoto** (real RGB unlocks a lot), then
**GSI LiDAR** (this is the actual differentiator — install `richdem`
manually, ingest the DTM, derive hillshade + LRM, see comments in
`gsi_lidar.py`).

For SMR, drop the official NMS dump as GeoJSON into
`data/sources/smr.geojson` and the source will use it instead of the
five-record fixture.

---

## 9. CLI tools

All from `cd backend && uv run anomaly <cmd>`:

| Command | What it does |
|---|---|
| `anomaly init` | Create the SQLite DB + data dirs (same as `make init`). |
| `anomaly runs` | List all runs in a table. |
| `anomaly export <run_id>` | Export findings to CSV (default `findings.csv`). |
| `anomaly validate <run_id>` | Compare findings to known SMR records inside the AOI. Crude until real SMR data is loaded. |
| `anomaly tune` | Summarise feedback by category. |

You can also drive everything via the HTTP API. Hit
<http://localhost:8000/docs> for the Swagger explorer.

---

## 10. Where files live

```
anomaly/
├── backend/
│   └── anomaly/
│       ├── api/             # FastAPI routes
│       ├── analyser/        # claude_code | api | local
│       ├── datasources/     # Irish data sources + registry
│       ├── pipeline/        # tiling, prefilter, runner, ingest, aggregator
│       ├── refusal/         # out-of-scope checks
│       ├── geo/             # CRS, Ireland boundary, bbox math
│       ├── db/              # SQLModel + session
│       └── cli.py           # Typer CLI
├── frontend/src/            # React UI
├── claude_code/prompts/     # the vision system prompt
├── .claude/
│   ├── commands/analyse.md  # the /analyse slash command
│   └── skills/anomaly-analysis/SKILL.md
└── data/
    ├── anomaly.sqlite       # everything persistent
    ├── cache/               # cached imagery (placeholder PNGs in v1)
    ├── sources/             # drop real SMR/HER geojson dumps here
    └── runs/<run_id>/
        ├── pending/         # task JSONs the worker reads
        ├── completed/       # result JSONs the ingester drains
        └── processed/       # archived task files after handling
```

---

## 11. Troubleshooting

### "Not Found" at <http://127.0.0.1:8000/>

That's the backend — the UI is on **port 5173**. Visiting `:8000/` now
serves a landing page with links, but the real UI is `make dev` followed
by <http://localhost:5173>.

### `make dev` only starts one server

Look at the `Makefile` — `make dev` runs both with a `trap` so Ctrl-C
kills both. If one fails fast (e.g. uvicorn can't bind), the trap pulls
the other down too. Check both processes' logs in the same terminal.

### `/analyse` says "no pending tasks found"

Possible causes:

1. **The run hasn't created any task files yet** — start_run logs the
   tile count; if it's 0 the AOI was too small or the prefilter rejected
   everything. Check `data/runs/<run_id>/` exists.
2. **The run was refused** — check the Runs tab; "refused" runs don't
   schedule tasks. Refusal reason is in the run detail.
3. **You're in the wrong Claude Code session** — `/analyse` reads
   relative paths; you must be in the Anomaly repo root.

### "0 findings" after `/analyse` completes

- Result files exist but ingestion hasn't run: click "ingest results
  now" in the Runs tab, or hit `POST /api/runs/<id>/ingest`.
- The analyser genuinely found nothing notable in the stub imagery,
  which is normal: real findings come from real data sources.

### Frontend doesn't update live

The UI polls every few seconds. If you've left it open overnight and
TanStack Query has paused, just refresh.

### Pre-filter skipped every tile

Check the run detail (`GET /api/runs/<id>`) for `tile_stacks[*].skipped`
and `skip_reason`. With stub imagery this shouldn't happen; if it does,
the prefilter threshold lives at the bottom of
`backend/anomaly/pipeline/prefilter.py` (currently `score < 0.1`).

### "Table already defined" errors in tests

You're running with a stale Python process that imported the SQLModel
metadata twice. Run `uv run pytest` (a fresh subprocess) — the
`conftest.py` handles isolation properly.

### Want to delete a run

For now, manually:

```bash
rm -rf data/runs/<run_id>
sqlite3 data/anomaly.sqlite "DELETE FROM finding WHERE run_id='<id>';
                              DELETE FROM tilestack WHERE run_id='<id>';
                              DELETE FROM run WHERE id='<id>';"
```

A `DELETE /api/runs/<id>` endpoint would be a small follow-up
contribution.
