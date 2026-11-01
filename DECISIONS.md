# Anomaly · Ireland — Decisions

_Dated log, newest first. Owner: Devsy._

- **2026-11-01 — M2 data sources.** The CI/install fix branch was merged to main as PR #4. Decisions for real data:
  - **GSI LiDAR**: derive hillshade and LRM ourselves from GSI's open raw DTM tiles (CC BY 4.0, zips listed in the coverage FeatureServers), not just the pre-rendered `*_DTM_HS_*` services. The services are 8-bit hillshade only (no elevations, so no LRM), and they return blank at fine scales in places. The services stay as a hillshade-only fallback.
  - **richdem dropped** (it pins numpy<2). The `lidar` extra is scipy, with an OpenCV fallback.
  - **NMS SMR**: download from the NMS FeatureServer on demand (`make smr`) rather than vendoring it (about 81 MB). WEB_NOTES and REFERENCES_ are dropped, as are unlocated (ITM 0,0) records.
  - **Tailte orthophoto is licensed, not open.** LICENCES.md was wrong and is corrected. The client is configurable by env and off by default; Joe needs a MapGenie/Tailte licence to enable it.
  - Every network source degrades to the watermarked stub with a logged warning, and tests are network-free (`ANOMALY_OFFLINE`, mocked HTTP).
  - **M3 trial AOI**: Rathcroghan/Glenballythomas, ITM 578000,782000 to 579000,783000 (real LiDAR, 13 SMR records). The Rathcroghan mound and Tara lack open DTM coverage.

- **2026-10-15 — Local-first path; long-term architecture is backend jobs.** Joe's decided path: v1 runs locally on one machine (select a box area in the map UI, pull data, analyse with a local Claude Code instance, find anomalies, publish) to prove the solution end to end. The long-term architecture is NOT local-only: v2 is a hosted backend job queue with Claude Code (or equivalent) as the worker, behind the same map UI. Local-first is the proving step. Map UI is MapLibre/OSM, not Google Maps; whether Joe wants Google Maps is an open item (and Google imagery stays banned for analysis per CLAUDE.md rule 2).
- **2026-10-15 — State recorded and CI/install fixed.** About 4,700 lines run end to end on stub data; detection can't find real anomalies yet (placeholder STUB imagery, 5-site SMR fixture, thin LiDAR/orthophoto/aerial adapters). There was no CI and the install was broken (readme path in backend/pyproject.toml). Fixed on branch fix/ci-local-first with GitHub Actions, 11 ruff errors cleared and datetime.utcnow replaced.
- **2026-10-14 — Handover pack added.** OPS.md, ROADMAP.md and this log added per the portfolio process; the repo is the memory for this app.
- **2026-10-14 — anomaly is a focus project.** Joe chose claimit and anomaly as the two active builds. Order: tests + CI, then real data, then a small known-area trial.
- **2026-10-14 — anomaly brought into scope.** Joe's own project, never picked up by Farris; Joe confirmed it is in Devsy's scope as a full project.
- **2026-09-22 — v1 scaffold merged (PR #1).** Built by Joe with Claude Code. Ireland only, EPSG:2157 native; optimise for recall with good ranking, accepting most findings are noise; default analyser is Claude Code `/analyse` so no API key is needed.
