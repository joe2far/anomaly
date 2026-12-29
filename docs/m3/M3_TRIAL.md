# M3 trial: Rathcroghan

AOI: Rathcroghan/Glenballythomas, ITM 578000,782000 to 579000,783000 (WGS84 -8.3339,53.7871 to -8.3187,53.7961; 1.012 km2). Branch `feat/m3-trial`, draft PR #6. Repo stays private (Joe approved finishing v1 privately on 28 Dec 2026).

## Definitive run: Claude Code (29 Dec 2026)

Run id `de25818d3db9`, created 28 Dec 2026 23:58 (Dublin) via `POST /api/runs` with the AOI polygon.

### What was run
- Data: 4 tiles, real GSI LiDAR hillshade and LRM. RGB is the watermarked STUB (no Tailte licence), so analysis was LiDAR-only. The east side of the NE tile is a LiDAR no-data gap.
- Blind run: `nearby_smr` was stripped from the 4 pending task files before analysis (originals backed up outside the repo).
- Worker: **Claude Code itself**, `claude -p "/analyse de25818d3db9"` run headless from the repo root (Claude Code 2.1.347). The stream-json transcript shows it read the tile images and wrote all 4 `completed/*.json` files (`"analyser": "claude_code"`); no permission denials. Ingest: 33 new findings, run status complete.
- Scoring: distance from each SMR record point to the nearest candidate centre, in ITM. The hit threshold is 50 m (`settings.smr_match_radius_m`).

### Result
- 33 candidate anomalies (`candidates_claude_2026-12-29.csv`); 8 lie within 50 m of an SMR record, 25 are unmatched.
- **12 of 13 SMR records have a candidate within 50 m; 13 of 13 within 60 m.**

| SMR | Class | Nearest candidate | Distance | Hit (<=50 m) |
|---|---|---|---|---|
| RO021-042017 | Ringfort - cashel | ringfort | 3 m | yes |
| RO021-042018 | Enclosure | same ringfort | 33 m | yes |
| RO021-042019 | Field system | enclosure | 11 m | yes |
| RO021-042020 | Barrow - ring-barrow | earthwork | 11 m | yes (candidate is a ~250 m linear bank with a mound at its north end; proximity hit, category differs) |
| RO021-042021 | Barrow - mound barrow | barrow | 6 m | yes |
| RO021-042022 | Fulacht fia | barrow | 1 m | yes (category differs) |
| RO021-042023 | Field system | same barrow | 41 m | yes (proximity only) |
| RO021-042024 | Ringfort - rath | barrow | 3 m | yes (described as a circular mound ~30 m) |
| RO021-042025 | Souterrain | same candidate | 7 m | yes (co-located with the rath) |
| RO021-042026 | Ringfort - rath | ringfort | 3 m | yes |
| RO021-042031 | Barrow - ditch barrow | enclosure | 52 m | no (borderline; yes at 60 m; the SMR point is 9 m from the candidate's bbox edge) |
| RO021-042044 | Souterrain | ringfort | 17 m | yes |
| RO021-042045 | House - indeterminate date | same candidate as the rath | 13 m | yes (co-located) |

**Distinct monuments.** Grouping records that lie within ~100 m of each other gives 8 locations: (017 + 018 + 019, cashel/enclosure/field system), (024 + 025 + 045, rath/souterrain/house), (022 + 023, fulacht fia/field system), 020 ring-barrow, 021 mound barrow, 026 rath, 031 ditch barrow, 044 souterrain. **7 of 8 have a candidate within 50 m; 8 of 8 within 60 m.** (Earlier notes said "roughly 6"; this grouping replaces that.)

### Caveats
- Recall by proximity does not mean the category was right (e.g. 020, 022, 024 above).
- Co-located records inflate record-level recall; the distinct-monument figure is the fairer one.
- RGB is a stub, so this is LiDAR-only; the NE tile has a no-data gap on its east side.
- 33 candidates (vs 24 on 16 Nov) means more unmatched candidates to review; precision is unknown until they are labelled.
- A single AOI.

### Labels
- Joe has not labelled the 16 Nov `candidates.csv` (Drive App Portfolio > anomaly); its `label` column is blank, so pre-filter and ranking tuning has **not** run.
- New set for labelling: Drive App Portfolio > anomaly > `m3_claude_2026-12-29/` (`candidates.csv` with a blank `label` column, plus image-card PDFs). The 16 Nov files remain in the parent folder.

### Next
1. Joe labels the 33 candidates (hit / miss / unknown) in the `label` column of the new `candidates.csv`.
2. Tune pre-filter and ranking from the labels; re-score precision and ranking.
3. Joe reviews draft PR #6. Merge only with Joe's explicit OK.
4. Tailte licence remains an open decision.

## Superseded: first pass, interim (16 Nov 2026)

_Kept as history. Superseded by the Claude Code re-run above._

Run id `65d0c055b1a2`.

### What was run
- `make` is not installed, so the Makefile recipes were run directly: `uv sync --extra dev --extra lidar`, `npm install`, `anomaly init`, `anomaly fetch-smr --bbox 578000,782000,579000,783000` (13 records), backend `uvicorn` on :8000, then `POST /api/runs` with the AOI polygon.
- Data: real GSI LiDAR hillshade and LRM (4 tiles of 512 px, ~1 m/px). RGB orthophoto is the watermarked placeholder (no Tailte licence). The east side of the NE tile (e0bddbbd0113) is a LiDAR no-data gap.
- Analysis worker: **not Claude Code.** `claude -p "/analyse ..."` failed with "OAuth session expired and could not be refreshed". The agent (Devsy) therefore read the hillshade and LRM images and wrote the completed JSON files under the same file contract, then ingested them.
- To avoid inflating recall, `nearby_smr` was removed from the pending task files before analysis (blind run). Caveat: the agent had seen the coordinates of two SMR records in one tile before stripping them.

### Result
- 4 tiles, 24 candidate anomalies (`candidates.csv`); 5 lie within 50 m of an SMR record.
- 9 of 13 SMR records have a candidate within 50 m; 11 of 13 within 60 m.

| SMR | Class | Nearest candidate | Distance | Hit (<=50 m) |
|---|---|---|---|---|
| RO021-042017 | Ringfort - cashel | ringfort | 24 m | yes |
| RO021-042018 | Enclosure | same ringfort | 51 m | no (borderline) |
| RO021-042019 | Field system | same ringfort | 35 m | yes (by proximity only) |
| RO021-042020 | Barrow - ring-barrow | ground_impression | 190 m | no |
| RO021-042021 | Barrow - mound barrow | barrow | 7 m | yes |
| RO021-042022 | Fulacht fia | earthwork | 107 m | no |
| RO021-042023 | Field system | barrow | 108 m | no |
| RO021-042024 | Ringfort - rath | ringfort | 4 m | yes |
| RO021-042025 | Souterrain | same ringfort | 6 m | yes (co-located with the rath) |
| RO021-042026 | Ringfort - rath | ringfort | 5 m | yes |
| RO021-042031 | Barrow - ditch barrow | structure | 54 m | no (borderline) |
| RO021-042044 | Souterrain | ringfort (conf 0.4) | 16 m | yes |
| RO021-042045 | House - indeterminate date | same ringfort | 11 m | yes (co-located with the rath) |

Caveats: co-located records overstate distinct sites found; 19 of the 24 candidates are unmatched and were to be labelled in the `label` column of `candidates.csv` (still blank). Image cards (hillshade left, LRM right, candidate boxed) are in `candidates_to_label.pdf` and `tiles/` (not in git; copy in Drive App Portfolio > anomaly).
