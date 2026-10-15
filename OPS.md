# Anomaly · Ireland — Operations

_Owner: Devsy (until breakout; future operating officer: oo-anomaly). Updated 14 Oct 2026. Names only — never put secrets in this file or in git._

## Status
Local tool only. Not deployed, no CI yet.

## Services
| Service | Purpose | Status |
|---|---|---|
| Claude Code (Joe's subscription) | Default analyser via `/analyse` | Default; no API key needed |
| Anthropic API | Optional analyser | Not configured |
| Ollama (local) | Optional analyser | Not configured |
| SQLite | Local run/finding store under `./data` | Local only |

## Accounts and config (names only)
No keys required by default. Optional: an Anthropic API key or an Ollama endpoint, plus local data paths. Keys are specific to this app and not shared with other portfolio apps.

## Costs
- Default: covered by Joe's Claude Code subscription. Watch usage on large AOIs.
- Anthropic API, if enabled: pay per use; needs Joe's approval and a budget cap.
- Data sources: expected free/open; confirm per source before use.

## Data sources and refresh
| Source | Use | Status |
|---|---|---|
| Tailte Éireann orthophoto | Aerial imagery | Adapter exists, stub data |
| GSI LiDAR | Terrain, hillshade, LRM | Adapter exists, stub data; needs `lidar` extra |
| OSi historic maps | Historic context | Adapter exists |
| LPS aerial / NI HER | Northern Ireland coverage | Adapter exists |
| NMS SMR (monument records) | Ground truth, known-site masking | 5-site fixture; real dump goes in `data/sources/smr.geojson` |
Licences are tracked in LICENCES.md. Refresh SMR when NMS publishes updates (check quarterly once in use).

## Approval rules
Joe approves: merges to main, any deploy or public sharing of findings, paid APIs or spend, and outreach (e.g. to archaeologists or NMS). Don't publish locations of possible unrecorded sites without Joe's sign-off.
