# Anomaly · Ireland

A locally-runnable tool that uses AI vision models to surface potentially
interesting features over user-defined areas in Ireland — archaeological
earthworks, ringforts, fulachta fiadh, cropmarks, abandoned structures,
dumping, unusual geology.

> **Most outputs will be noise.** That's the point. Anomaly is optimised for
> recall with good ranking; the UX is designed for sifting findings fast.

## v1 scope

- **Ireland only.** AOIs outside the island are rejected.
- **CRS:** EPSG:2157 (Irish Transverse Mercator) natively; EPSG:3857 only for
  tile display.
- **Default analyser:** the user's Claude Code subscription runs the inference
  via a `/analyse` slash command in this repo. No API keys needed.

## Static published map

The results are also published as a static GitHub Pages map at
<https://anomalymap.org/>, which has no backend and no AI token (it counts
visits with cookieless Cloudflare Web Analytics). Claude Code analyses 1 km grid cells offline. Each
result becomes a batch file committed to `data/`, and anyone can contribute a
batch from their own Claude plan through a PR (see
[CONTRIBUTING.md](CONTRIBUTING.md), [data/README.md](data/README.md)). Build
it with `cd frontend && npm run build:static`. Candidates are unverified,
machine-generated features, not confirmed monuments. Code is MIT
([LICENSE](LICENSE)) and data is CC BY 4.0 ([data/LICENSE](data/LICENSE)).

## Quick start

```bash
# One-time
brew install uv               # macOS; or see https://docs.astral.sh/uv/
make install                  # installs Python and Node deps
make init                     # creates SQLite db + data dirs
make smr                      # optional: real NMS SMR monument records (~81 MB)

# Run
make dev                      # backend on :8000, frontend on :5173
```

Open <http://localhost:5173>, **Shift-click** two corners on the map to draw
an AOI bbox over Ireland, set a label, and click *Start run*.

The backend tiles your AOI, runs the cheap pre-filter, and writes one task
file per surviving tile-stack to `./data/runs/<run_id>/pending/`.

Now open Claude Code in this repository and run:

```
/analyse
```

It will pick up the pending tasks, look at the three image layers per tile
(RGB orthophoto, multi-azimuth hillshade, LRM), apply the prompt at
`claude_code/prompts/tile_analysis.md`, and write results to
`./data/runs/<run_id>/completed/`. The web UI ingests them live.

When the run finishes, switch to the **Findings** tab to review pins on the
map and verdict each one with 👍 interesting / 👎 noise / 🤔 maybe.

## Architecture

```
   ┌────────────────────┐                ┌─────────────────────┐
   │ React UI (5173)    │  HTTP / SSE    │ FastAPI backend     │
   │  Map · AOI · List  │ ──────────────►│ Runs / Findings     │
   │  Detail · Feedback │ ◄──────────────│ Tiling · Prefilter  │
   └────────────────────┘                │ Aggregator · Ranker │
                                         └────────┬────────────┘
                                                  │ writes
                                                  ▼
                                     ./data/runs/<id>/pending/*.json
                                                  ▲ reads
                                                  │ writes
                                     ./data/runs/<id>/completed/*.json
                                                  ▲
   ┌───────────────────────────┐                  │
   │ Claude Code worker        │ ─────────────────┘
   │ (`/analyse` slash command)│
   └───────────────────────────┘
```

Three pluggable analysers, picked via `ANOMALY_ANALYSER`:

| Mode | Pays | Speed | When to use |
|---|---|---|---|
| `claude_code` (default) | Claude Max/Pro subscription | minutes/tile | Default; nothing to set up |
| `api` | Anthropic API (per-call) | seconds/tile | Larger runs; needs API key |
| `local` | Local Ollama VLM | seconds/tile | Offline / private; quality varies |

## Data sources

Republic of Ireland (built in):
- **Tailte Éireann** national orthophotography (RGB)
- **Geological Survey Ireland** national LiDAR DTM with derived hillshade & LRM
- **National Monuments Service** SMR (vector overlay + cross-check)
- **OSi historic 6-inch maps** (detail panel comparison)

Northern Ireland:
- **OpenDataNI / LPS** aerial photography
- **DAERA / OSNI** LiDAR (TODO)
- **Historic Environment Record (HER) NI**

Real data status (1 Nov 2026, M2):
- **GSI LiDAR — real.** Open (CC BY 4.0) raw DTM tiles are downloaded on demand
  and cached; multi-azimuth hillshade and LRM are computed locally. Where GSI has
  no coverage you get a stub.
- **NMS SMR — real.** `make smr` downloads the open SMR (CC BY 4.0) to
  `data/sources/smr.geojson`.
- **Tailte orthophoto — licensed, off by default.** Needs a Tailte/MapGenie
  licence; configure it via `ANOMALY_TAILTE_ORTHO_*` (see OPS.md). Until then the
  RGB layer is a stub.
- OSi historic, LPS aerial, NI HER: still stubs/fixtures.

Anything unavailable falls back to **placeholder imagery** (deterministic stub
PNGs watermarked "STUB · <source>") with a logged warning, so the pipeline
always runs end to end. See USAGE.md §8.

## Refusals

Anomaly will refuse to:
- conduct surveillance of identifiable individuals or vehicles
- target private residences
- search for evidence of crimes
- perform face, plate or identity recognition
- aid unauthorised excavation or metal-detecting on protected sites (regulated
  under Ireland's National Monuments Acts — requires a licence from the NMS)

These checks live in `backend/anomaly/refusal/` and are mirrored in the
analyser prompt.

## What's not in v1

- Real endpoint wiring for OSi historic / LPS / HER (GSI LiDAR and NMS SMR are
  wired; Tailte is wired but needs a licence)
- Northern Ireland LiDAR
- Validation flow against a hold-out SMR set
- Active-learning loop
- Extension beyond Ireland

These are documented as future-work items in the spec.

## See also

- [USAGE.md](USAGE.md) — step-by-step day-to-day operator guide
- [LICENCES.md](LICENCES.md) — per-source licence terms and attribution
- [LIMITATIONS.md](LIMITATIONS.md) — honest false-positive rates, what it can't do
- [CLAUDE.md](CLAUDE.md) — instructions for Claude Code working in this repo
- [`claude_code/prompts/tile_analysis.md`](claude_code/prompts/tile_analysis.md) —
  the vision system prompt
- [`.claude/commands/analyse.md`](.claude/commands/analyse.md) — the worker
  slash command
- [`.claude/skills/anomaly-analysis/SKILL.md`](.claude/skills/anomaly-analysis/SKILL.md) —
  Irish landscape analysis knowledge
