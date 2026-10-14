# Anomaly · Ireland — Roadmap

_Owner: Devsy. Created 14 Oct 2026. Update after every PR._

## Done
- v1 scaffold (merged 22 Sep 2026, PR #1): FastAPI + SQLModel/SQLite backend (uv), React/Vite/MapLibre frontend, AOI tiling in EPSG:2157, cheap pre-filter, aggregation and ranking, Claude Code `/analyse` analyser (Anthropic API / Ollama optional), feedback (interesting / noise / maybe), source adapters for Tailte orthophoto, GSI LiDAR, OSi historic maps, LPS aerial, NI HER and SMR/NMS.
- Unit tests and one end-to-end test exist.

## Known gaps
- Imagery is stub placeholders (watermarked STUB), so nothing real can be detected yet.
- SMR data is a 5-site fixture.
- Hillshade/LRM are noise until the optional richdem `lidar` extra and real terrain are wired in.
- No CI.

## Next — M1: Quality baseline
1. `make install && make init`, run the full test suite on a clean machine, fix failures.
2. GitHub Actions: Python lint + tests, frontend type-check + build.

## Next — M2: Real data
1. Load the real NMS SMR dataset at `data/sources/smr.geojson` (check licence, note in LICENCES.md and OPS.md).
2. Wire Tailte Éireann orthophoto and GSI LiDAR terrain (with the `lidar` extra) for one small AOI.

## Next — M3: Known-area trial
1. Run a small area with many recorded SMR sites; measure recall (share of recorded sites found) and ranking quality.
2. Tune pre-filter and ranking using Joe's feedback labels.

## Later
- More areas and sources (OSi historic maps, LPS aerial, NI HER).
- Shareable outputs for others interested in Irish archaeology (needs Joe's approval; mind data licences and sensitive-site locations).
