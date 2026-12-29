# Contributing a batch

Anomaly's published map is a static site built from files in `data/`. Nobody
runs an AI service for it. Each contributor analyses one or more 1 km grid
cells **on their own machine, with their own Claude plan** (Claude Code; no
API key), and opens a pull request that adds one batch file. CI validates the
batch and scores it against the Sites and Monuments Record (SMR) so a reviewer
can judge quality.

Please read the disclaimer in [data/README.md](data/README.md) first. Candidates
are unverified, machine-generated features. Never visit, dig or metal-detect at
a candidate, and never enter land without the landowner's permission.

**Privacy:** never put an email address in a batch, issue or PR. Use your
GitHub handle. Commit with your GitHub `noreply` address
(`git config user.email <id>+<handle>@users.noreply.github.com`).

## 1. Pick and claim an area

1. Open [data/queue.csv](data/queue.csv) and pick a cell with
   `status=available` (the grid is explained in [data/README.md](data/README.md)).
   Adjacent cells can go in one batch. You can also propose a cell that isn't
   listed; it must be in the Republic of Ireland, on the 1 km ITM grid, and
   inside open GSI LiDAR coverage.
2. Check the open issues labelled `claim` to make sure nobody else has it.
3. Open an issue with the **Claim an area** template, listing the cell ids. A
   claim lapses after 30 days without a PR.

## 2. Set up locally

You need Python 3.11+ with [uv](https://docs.astral.sh/uv/), Node 20+ and
[Claude Code](https://claude.com/claude-code) signed in to your own Claude
plan.

```bash
git clone https://github.com/joe2far/anomaly && cd anomaly
cd backend && uv sync --extra dev --extra lidar
uv run anomaly init
# optional, for the local UI and nearby-SMR context: the SMR for your county
uv run anomaly fetch-smr --county Roscommon
```

## 3. Create a run for the cell

```bash
cd backend
uv run anomaly run-cell ITM_578_782            # several adjacent cells: list them all
```

This fetches GSI LiDAR for the cell, computes the hillshade and local relief
model, tiles the cell into 4 analysis tiles per cell, and writes task files to
`data/runs/<run_id>/pending/`. Note the printed run id.

Before you continue, look at the hillshade images under `data/cache/` (or start
the local UI with `make dev`). If the LiDAR layers are watermarked **STUB**
images, the cell has no open LiDAR coverage. Don't publish it; comment on your
claim issue instead.

**Blind runs (recommended):** to keep the SMR score honest, delete the
`nearby_smr` entries from the pending task JSON files before analysis, and
export with `--blind`.

## 4. Analyse with Claude Code

From the **repo root**:

```bash
claude -p "/analyse <run_id>"
```

Claude Code reads each tile with `claude_code/prompts/tile_analysis.md` and
writes results to `data/runs/<run_id>/completed/`. This uses your Claude plan;
there is no API key and the backend never calls the Anthropic API.

## 5. Ingest

With the backend running (`cd backend && uv run uvicorn anomaly.api.app:app --port 8000`):

```bash
curl -X POST http://localhost:8000/api/runs/<run_id>/ingest
```

Or press refresh on the run in the local UI. Repeat until the run status is
`complete` (`uv run anomaly runs`).

## 6. Export the batch

```bash
cd backend
uv run anomaly export-batch <run_id> \
  --batch-id <area>-itm<E>-<N>-<YYYY-MM-DD> \
  --contributor <your-github-handle> \
  --area-name "Townland / area, Co. County" \
  --model <model, if you know it> --analyser-version "Claude Code <version>" \
  --blind --notes "anything a reviewer should know (stub layers, no-data gaps)"
```

This writes `data/batches/<batch-id>.geojson`, adds the batch to
`data/manifest.json`, and marks the cells `analysed` in `data/queue.csv`. Points
are published exactly as computed.

## 7. Validate

```bash
cd backend && uv run anomaly validate-data
```

Fix every error. Warnings are for the reviewer: mention them in the PR. The
report includes the SMR recall for your cells.

To preview the static site with your batch: `cd frontend && npm install && npm run dev:static`.

## 8. Open a pull request

Commit only `data/batches/<batch-id>.geojson`, `data/manifest.json` and
`data/queue.csv`. Never commit `data/anomaly.sqlite`, `data/runs/` or
`data/cache/`; they are gitignored. Open a PR using the template, link your claim
issue, and paste the validator's recall table. CI re-runs the validator and
writes the score to the job summary.

Joe (the maintainer) reviews and merges data PRs. Merging does not redeploy the
site: deploys are a separate manual step (OPS.md).

## Code contributions

Run `cd backend && uv run ruff check anomaly tests && uv run pytest -q` and
`cd frontend && npx tsc -b --noEmit && npm run build && npm run build:static`
before opening a PR. Code is MIT, data is CC BY 4.0 (see LICENCES.md).
