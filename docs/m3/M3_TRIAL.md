# M3 trial, first pass (16 Nov 2026)

AOI: Rathcroghan/Glenballythomas, ITM 578000,782000 to 579000,783000 (1.012 km2). Run id `65d0c055b1a2`, branch `feat/m3-trial`.

## What was run
- `make` is not installed, so the Makefile recipes were run directly: `uv sync --extra dev --extra lidar`, `npm install`, `anomaly init`, `anomaly fetch-smr --bbox 578000,782000,579000,783000` (13 records), backend `uvicorn` on :8000, then `POST /api/runs` with the AOI polygon.
- Data: real GSI LiDAR hillshade and LRM (4 tiles of 512 px, ~1 m/px). RGB orthophoto is the watermarked placeholder (no Tailte licence). The east side of the NE tile (e0bddbbd0113) is a LiDAR no-data gap.
- Analysis worker: **not Claude Code.** `claude -p "/analyse ..."` failed with "OAuth session expired and could not be refreshed". The agent (Devsy) therefore read the hillshade and LRM images and wrote the completed JSON files under the same file contract, then ingested them. Treat the score as interim.
- To avoid inflating recall, `nearby_smr` was removed from the pending task files before analysis (blind run). Caveat: the agent had seen the coordinates of two SMR records in one tile before stripping them.

## Result
- 4 tiles, 24 candidate anomalies (`candidates.csv`).
- Recorded sites detected: **9 of 13** have a candidate whose centre is within 50 m (the pipeline's `smr_match_radius_m`). 11 of 13 within 60 m.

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

Caveats: several records are co-located (rath + souterrain + house; cashel + enclosure + field system), so 9 of 13 overstates the number of distinct sites found. Only 5 of the 24 candidates lie within 50 m of an SMR record; the other 19 are unmatched and need Joe's labels (hit, miss, unknown) in the `label` column of `candidates.csv`. Image cards (hillshade left, LRM right, candidate boxed) are in `candidates_to_label.pdf` and `tiles/` (not in git; copy in Drive App Portfolio > anomaly if uploaded).

## Next
Log in to Claude Code on the agent machine and re-run `/analyse` (blind) for the definitive score; then tune pre-filter and ranking from Joe's labels.
