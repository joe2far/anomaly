"""AOI → tile-stack manifest.

We tile in ITM (metres). A tile is fixed at `settings.rgb_tile_px` pixels square.
The ground side of a tile in metres equals tile_px × m_per_px for the source
product (RGB ~0.25 m/px, LiDAR ~1 m/px).

Because the analyser wants co-located layers per tile-stack, we tile at the
*coarsest* product's footprint (LiDAR's larger m/px) so a single tile-stack
covers a square ground area that all layers can render into the same target_px
canvas. We pass `target_px=settings.rgb_tile_px` to every source — they each
resample to that resolution.

ITM bounds of Ireland are roughly:
    minx ~ 414_000, miny ~ 519_000, maxx ~ 770_000, maxy ~ 980_000
"""

from __future__ import annotations

from dataclasses import dataclass

from anomaly.geo import BBox
from anomaly.settings import settings


@dataclass(frozen=True)
class TileFootprint:
    bbox_itm: BBox
    row: int
    col: int


def _tile_size_m() -> float:
    """Ground size of one tile in metres. LiDAR drives the grid resolution."""
    return settings.rgb_tile_px * settings.lidar_target_m_per_px


def tile_aoi(aoi_itm: BBox) -> list[TileFootprint]:
    """Split an ITM bbox into square tiles. Returns row/col-indexed footprints.

    The grid origin is aligned to the AOI's south-west corner rather than to a
    global Irish grid, which keeps tile counts tight on small AOIs at the cost
    of being unable to dedupe identical tiles across runs. For v1 that's fine.
    """
    if aoi_itm.crs != "EPSG:2157":
        raise ValueError(f"tile_aoi expects ITM bbox; got {aoi_itm.crs}")

    side = _tile_size_m()
    cols = max(1, int((aoi_itm.width + side - 1) // side))
    rows = max(1, int((aoi_itm.height + side - 1) // side))

    out: list[TileFootprint] = []
    for r in range(rows):
        for c in range(cols):
            tile_bbox = BBox(
                minx=aoi_itm.minx + c * side,
                miny=aoi_itm.miny + r * side,
                maxx=min(aoi_itm.minx + (c + 1) * side, aoi_itm.maxx),
                maxy=min(aoi_itm.miny + (r + 1) * side, aoi_itm.maxy),
                crs="EPSG:2157",
            )
            out.append(TileFootprint(bbox_itm=tile_bbox, row=r, col=c))
    return out
