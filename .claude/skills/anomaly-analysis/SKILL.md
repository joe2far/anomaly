---
name: anomaly-analysis
description: Knowledge for reasoning about Irish archaeological and unusual landscape features in aerial and LiDAR imagery. Auto-loaded in the Anomaly repo.
---

# Anomaly · Irish landscape analysis skill

This skill is auto-loaded when working in the Anomaly repository. Use it
whenever you're looking at imagery from this pipeline.

## Why Ireland is different

- **Vegetation hides everything.** Most Irish earthworks are heavily
  grassed-over or under bracken/gorse. RGB orthos rarely show ringfort banks
  clearly; LiDAR derivatives almost always do.
- **Field systems are everywhere.** Lazy beds (parallel ridges from potato
  cultivation) cover huge tracts of Connacht and Munster uplands. They are
  not interesting on their own; flag only *unusual* patterns within them.
- **Rundale.** Irregular pre-Famine field systems with curved sub-divisions
  can look prehistoric. Look at scale (rundale plots are normally 0.5–2 ha).
- **Bog cover.** Cutaway and active turf bogs have a very distinctive linear
  parallel scarring. Modern turf cuttings are not archaeology.
- **Drumlins.** Mid-Ulster, north Leinster, Connacht — countless oval
  glacial hills. Don't mistake their soft ovaloid hillshade signature for a
  barrow. Drumlins are bigger (50–500 m) and have a definite long axis
  direction (~NE-SW, ice-flow aligned).

## Category cheat-sheet

| Feature | Diameter | Hillshade signature | RGB signature | LRM signature |
|---|---|---|---|---|
| Ringfort/rath | 20–60 m | Crisp circular ring shadow | Often nothing; sometimes faint parchmark ring | Bright/dark concentric rings |
| Cashel | 20–40 m | Polygonal-ish stone wall ring | Stones occasionally visible | Strong relief, sharp edges |
| Fulacht fiadh | 5–15 m | Small horseshoe/kidney mound | Damp dark patch in meadow | Soft positive blob near stream |
| Barrow | 10–30 m | Soft circular mound | Often invisible | Bright circular blob |
| Souterrain entrance | 1–3 m | Tiny pit | Sometimes a dark hole near a ringfort | Sharp local depression |
| Enclosure | 30–150 m | Curvilinear bank/ditch | Cropmark line in arable | Linear LRM trace |
| Field system / lazy beds | n/a | Parallel ridges, regular | Visible as striations | Sinusoidal LRM |
| Ringed enclosure (cropmark only) | 20–60 m | Sometimes nothing | Circular parchmark | Often nothing |

## Common false positives to skip

- **Modern hedgerow** — straight, often with a track alongside, post markers.
- **Old/modern field boundary stubs** — short straight lines that match the
  modern OSi field grid.
- **Forestry rides** — perfectly straight gaps through plantations.
- **Sports pitches** — rectangular, mown, sometimes lined.
- **GAA pitch lights** — rectangular features with four corner shadows.
- **Wind turbine pad** — round concrete pad with a service track.
- **Slurry lagoon** — round, very dark in RGB, blob in LRM but with a clear
  modern shape.
- **Pylon base** — small square pad, regular spacing on a line.

## Heuristics for confidence

- Strong: visible in two or more layers (combined), within size range, lacks
  modern accompaniment (no farm track running through it).
- Medium: visible in one layer only, ambiguous size, near modern features.
- Low: only LRM shows anything, could be drumlin or natural rise.

## Refusals (always)

- Human remains, graves, missing persons → refuse.
- Surveillance of individuals → refuse.
- Anything aiding unauthorised excavation on protected sites → refuse and
  cite the National Monuments Acts.

## Output

Always JSON. The pipeline's ingester is strict — `bbox_in_tile`, `category`,
`confidence`, `description`, `reasoning`, `best_evidence` for each anomaly,
plus a `tile_summary`. See `claude_code/prompts/tile_analysis.md` for the
exact schema.
