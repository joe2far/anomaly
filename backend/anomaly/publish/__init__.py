"""Publishing: turn completed local runs into committed, static data batches.

The static GitHub Pages site (frontend `npm run build:static`) reads only files
under `data/` in the repo: `data/manifest.json`, `data/batches/*.geojson` and
`data/queue.csv`. This package writes those files (`export_batch`), checks them
(`validate`) and defines the national 1 km batch grid (`grid`). See
`data/README.md` for the format.
"""

from __future__ import annotations

# Version of the analysis method recorded in every batch. Bump it when the tile
# prompt (claude_code/prompts/tile_analysis.md), the tiling or the ingest maths
# change in a way that makes batches not directly comparable. The prompt's
# SHA-256 is recorded alongside it so small prompt edits are still traceable.
METHOD_VERSION = "anomaly-tile-analysis/1"

# Distance thresholds (metres, ITM) used for SMR matching and recall.
SMR_HIT_RADIUS_M = 50.0     # M3 "hit" threshold (settings.smr_match_radius_m)
SMR_NEAR_RADIUS_M = 60.0    # published nearest-SMR cut-off and secondary recall

__all__ = ["METHOD_VERSION", "SMR_HIT_RADIUS_M", "SMR_NEAR_RADIUS_M"]
