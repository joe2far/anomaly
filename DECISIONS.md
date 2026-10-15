# Anomaly · Ireland — Decisions

_Dated log, newest first. Owner: Devsy._

- **2026-10-15 — Local-first path; long-term architecture is backend jobs.** Joe's decided path: v1 runs locally on one machine (select a box area in the map UI, pull data, analyse with a local Claude Code instance, find anomalies, publish) to prove the solution end to end. The long-term architecture is NOT local-only: v2 is a hosted backend job queue with Claude Code (or equivalent) as the worker, behind the same map UI. Local-first is the proving step. Map UI is MapLibre/OSM, not Google Maps; whether Joe wants Google Maps is an open item (and Google imagery stays banned for analysis per CLAUDE.md rule 2).
- **2026-10-15 — State recorded and CI/install fixed.** About 4,700 lines run end to end on stub data; detection can't find real anomalies yet (placeholder STUB imagery, 5-site SMR fixture, thin LiDAR/orthophoto/aerial adapters). There was no CI and the install was broken (readme path in backend/pyproject.toml). Fixed on branch fix/ci-local-first with GitHub Actions, 11 ruff errors cleared and datetime.utcnow replaced.
- **2026-10-14 — Handover pack added.** OPS.md, ROADMAP.md and this log added per the portfolio process; the repo is the memory for this app.
- **2026-10-14 — anomaly is a focus project.** Joe chose claimit and anomaly as the two active builds. Order: tests + CI, then real data, then a small known-area trial.
- **2026-10-14 — anomaly brought into scope.** Joe's own project, never picked up by Farris; Joe confirmed it is in Devsy's scope as a full project.
- **2026-09-22 — v1 scaffold merged (PR #1).** Built by Joe with Claude Code. Ireland only, EPSG:2157 native; optimise for recall with good ranking, accepting most findings are noise; default analyser is Claude Code `/analyse` so no API key is needed.
