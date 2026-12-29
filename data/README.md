# Published data

This directory holds the data behind the static Anomaly site (GitHub Pages).
Everything here is committed to git and licensed **CC BY 4.0** (see
[LICENSE](LICENSE)). Local working files (`anomaly.sqlite`, `cache/`, `runs/`,
`sources/*.geojson`) are gitignored and never published.

**Candidates are unverified, machine-generated features, not confirmed
monuments.** Never enter land without the landowner's permission. Never dig or
metal-detect at any site. Interfering with monuments is an offence under the
National Monuments Acts.

Joe decided on 29 Dec 2026 to publish exact points for all candidates,
including ones that are not near any recorded monument. Coordinates are not
blurred, rounded or withheld.

| Path | What |
|---|---|
| `manifest.json` | Index of batches ([schema](schema/manifest.schema.json)) |
| `batches/<batch-id>.geojson` | One batch of candidates ([schema](schema/batch.schema.json)) |
| `queue.csv` | 1 km grid cells to analyse, and their status |
| `reference/smr_index.csv.gz` | Compact SMR index for scoring (not copied to the site) |
| `schema/` | JSON Schemas (draft 2020-12) |

## The national batch grid

The pipeline tiles each run from its AOI's own south-west corner, so there is
no shared tile grid between runs. Published batches use a fixed national grid:

- A **cell** is 1 km × 1 km in **ITM (EPSG:2157)**, with its south-west corner
  on whole kilometres: `[E, E+1000) × [N, N+1000)`, where E and N are multiples
  of 1000 m.
- **Cell id** `ITM_<E/1000>_<N/1000>`, zero-padded to 3 digits. For example,
  `ITM_578_782` is 578000,782000 to 579000,783000 (Rathcroghan /
  Glenballythomas).
- A run made for exactly one cell (`uv run anomaly run-cell ITM_578_782`) is
  split by the pipeline into **four analysis tiles** of 512 px at 1 m/px. These
  are two columns and two rows from the cell's SW corner: 512 m, then 488 m
  (the second is clamped to the cell edge).
- A batch covers **one or more whole cells** (listed in `batch.cells`). Its
  `bbox_itm` is the envelope of those cells. A cell belongs to at most one
  batch. To re-analyse a cell, replace its batch file in the same PR.
- **Tolerance.** Runs are created from a WGS84 polygon. Reprojecting it back
  to ITM grows the bbox by a few metres: the Rathcroghan run bbox is
  `[577996.68, 781995.13, 579002.82, 783001.26]` for cell `ITM_578_782`. The
  exporter therefore snaps run bboxes to the grid when every edge is within
  **10 m** of a kilometre line. Candidates may lie up to 10 m outside their
  cells for the same reason; the validator allows that.

## Batch file

A GeoJSON `FeatureCollection` with batch metadata in the foreign member
`batch`:

| Field | Meaning |
|---|---|
| `id` | Batch id, `^[a-z0-9][a-z0-9-]{2,79}$`, e.g. `rathcroghan-itm578-782-2026-12-29` |
| `area_name` | Human-readable area |
| `bbox_itm`, `bbox_wgs84` | Envelope of the cells: ITM metres, and the lon/lat box containing it |
| `cells` | Grid cell ids covered |
| `tiles` | Pipeline tile stacks analysed: id, ITM bbox, status, candidate count |
| `analyser`, `model`, `analyser_version` | e.g. `claude_code`. `model` is null when not recorded |
| `analysis_date` | `YYYY-MM-DD` |
| `contributor` | GitHub handle or name. **Never an email address** |
| `method_version`, `prompt_sha256` | Method constant (`anomaly.publish.METHOD_VERSION`) and the SHA-256 of `claude_code/prompts/tile_analysis.md` |
| `source_run` | Local run id, label and AOI bbox it came from |
| `data_sources` | Sources used, with licence and attribution |
| `blind` | true if `nearby_smr` was stripped from the task files before `/analyse` |
| `candidate_count`, `smr_recall` | Count, and SMR recall for the cells (see below) |

Each candidate is a `Feature` with a `Point` geometry in WGS84 `[lng, lat]`
(exact) and these properties:

| Property | Meaning |
|---|---|
| `id` | `<batch-id>-C01`… unique across the repo, numbered by score (highest first) |
| `itm_e`, `itm_n` | Candidate centre in ITM metres |
| `bbox_itm` | Footprint box in ITM drawn by the model (null if unknown) |
| `category`, `confidence` (0–1), `score` | From the analyser and the ranking |
| `description`, `rationale` | What it looks like, and the model's reasoning |
| `tile_stack_id`, `source_finding_id` | Provenance in the local run |
| `nearest_smr` | `{smrs, monument_class, distance_m}` of the nearest SMR record **only if within 60 m**, else null |
| `smr_matched` | true exactly when `nearest_smr` is set (within 60 m) |

## SMR recall

For each batch, the score is the share of SMR records inside the batch cells
(half-open cell bounds) that have a candidate centre within **50 m** (the M3
hit threshold) and within **60 m**. It measures proximity only. It does not
show the category was right, co-located records inflate it, and it says
nothing about how many of the unrecorded candidates are real.

Scoring uses `reference/smr_index.csv.gz`: 140,429 located records (`smrs`,
`class`, `itm_e`, `itm_n`), about 1.4 MB. It is derived from the NMS Sites and
Monuments Record, © National Monuments Service, Government of Ireland, CC BY
4.0. Rebuild it after `anomaly fetch-smr` with
`uv run anomaly build-smr-index ../data/sources/smr.geojson`.

## queue.csv

`cell_id,min_e,min_n,max_e,max_n,county,area,smr_records,status,batch_id,notes`

- `status` is `available` or `analysed`. `export-batch` marks the batch's cells
  `analysed` and fills `batch_id`, adding rows for cells that weren't listed.
- `smr_records` is the number of SMR records in the cell.
- The starter set covers cells around Rathcroghan and a few well-known monument
  landscapes (Brú na Bóinne, Tara, Carrowmore, Loughcrew, Dún Ailinne). Open
  GSI LiDAR coverage has **not** been checked for these cells, except where a
  note says so. Outside coverage the LiDAR layers fall back to stubs, and that
  run should not be published.
- Claims are made with a GitHub issue ("Claim an area"), not in this file.

## Tools

```bash
cd backend
uv run anomaly run-cell ITM_578_782            # create a run for a cell
claude -p "/analyse <run_id>"                  # from the repo root, on your own Claude plan
uv run anomaly export-batch <run_id> --batch-id <id> --contributor <github-handle>
uv run anomaly validate-data                   # what CI runs
```
