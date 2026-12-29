"""National batch grid: 1 km × 1 km cells aligned to whole kilometres in ITM.

The pipeline tiles each AOI from the AOI's own south-west corner, so on its own
there is no shared tile grid between runs. For published batches we fix one:

- A **cell** is the square [E, E+1000) × [N, N+1000) in EPSG:2157 (Irish
  Transverse Mercator) where E and N are multiples of 1000 m.
- Its id is ``ITM_<E/1000>_<N/1000>``, e.g. ``ITM_578_782`` is
  578000,782000 to 579000,783000.
- A run whose AOI is exactly one cell is tiled by the pipeline into four
  analysis tiles (512 px at 1 m/px): two 512 m columns/rows from the cell's
  SW corner, the second clamped to the cell edge (488 m). See `cell_tiles`.
- A batch covers one or more whole cells.

Runs are created from a WGS84 polygon, and reprojecting it back to ITM grows
the bbox by a few metres (the Rathcroghan run bbox is
[577996.68, 781995.13, 579002.82, 783001.26] for cell ITM_578_782). Snapping
therefore accepts edges within `GRID_TOLERANCE_M` of a kilometre line.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

from shapely.geometry import Polygon, box

from anomaly.geo.crs import itm_to_wgs84
from anomaly.geo.ireland import _IRELAND_HULL

CELL_SIZE_M = 1000
TILE_SIZE_M = 512           # settings.rgb_tile_px (512) * lidar_target_m_per_px (1.0)
GRID_TOLERANCE_M = 10.0     # max distance of a bbox edge from a kilometre line

# Rough ITM extent of the island (metres); anything outside is not Irish.
ITM_ISLAND_EXTENT = (400_000.0, 500_000.0, 800_000.0, 1_000_000.0)

_CELL_RE = re.compile(r"^ITM_(\d{3})_(\d{3})$")


@dataclass(frozen=True, order=True)
class Cell:
    e_km: int
    n_km: int

    @property
    def id(self) -> str:
        return f"ITM_{self.e_km:03d}_{self.n_km:03d}"

    @property
    def bbox_itm(self) -> tuple[float, float, float, float]:
        e, n = self.e_km * CELL_SIZE_M, self.n_km * CELL_SIZE_M
        return (float(e), float(n), float(e + CELL_SIZE_M), float(n + CELL_SIZE_M))

    def polygon_wgs84(self, steps: int = 4) -> list[list[float]]:
        """Closed ring of [lng, lat] with `steps` points per side (ITM edges are
        not straight lines in lon/lat, so we densify a little)."""
        minx, miny, maxx, maxy = self.bbox_itm
        pts: list[tuple[float, float]] = []
        for i in range(steps):
            pts.append((minx + (maxx - minx) * i / steps, miny))
        for i in range(steps):
            pts.append((maxx, miny + (maxy - miny) * i / steps))
        for i in range(steps):
            pts.append((maxx - (maxx - minx) * i / steps, maxy))
        for i in range(steps):
            pts.append((minx, maxy - (maxy - miny) * i / steps))
        ring = [list(itm_to_wgs84(x, y)) for x, y in pts]
        ring.append(ring[0])
        return ring

    def contains_itm(self, e: float, n: float, tolerance_m: float = 0.0) -> bool:
        minx, miny, maxx, maxy = self.bbox_itm
        t = tolerance_m
        return minx - t <= e <= maxx + t and miny - t <= n <= maxy + t


def parse_cell_id(cell_id: str) -> Cell:
    m = _CELL_RE.match(cell_id.strip())
    if not m:
        raise ValueError(f"bad cell id {cell_id!r}; expected ITM_<east km>_<north km>, e.g. ITM_578_782")
    return Cell(int(m.group(1)), int(m.group(2)))


def cell_for_point(e: float, n: float) -> Cell:
    return Cell(math.floor(e / CELL_SIZE_M), math.floor(n / CELL_SIZE_M))


def _snap(v: float, tolerance_m: float) -> int:
    k = round(v / CELL_SIZE_M)
    if abs(v - k * CELL_SIZE_M) > tolerance_m:
        raise ValueError(
            f"{v:.2f} is {abs(v - k * CELL_SIZE_M):.2f} m from the nearest kilometre line "
            f"(tolerance {tolerance_m} m); the bbox is not aligned to the 1 km grid"
        )
    return int(k)


def snap_bbox_to_grid(
    bbox: tuple[float, float, float, float] | list[float],
    tolerance_m: float = GRID_TOLERANCE_M,
) -> tuple[float, float, float, float]:
    """Snap an ITM bbox to whole kilometres. Raises ValueError if any edge is
    further than `tolerance_m` from a kilometre line."""
    minx, miny, maxx, maxy = (float(v) for v in bbox)
    sx0, sy0, sx1, sy1 = (_snap(v, tolerance_m) for v in (minx, miny, maxx, maxy))
    if sx1 <= sx0 or sy1 <= sy0:
        raise ValueError(f"bbox {bbox} snaps to an empty grid area")
    return (sx0 * 1000.0, sy0 * 1000.0, sx1 * 1000.0, sy1 * 1000.0)


def cells_for_bbox(
    bbox: tuple[float, float, float, float] | list[float],
    tolerance_m: float = GRID_TOLERANCE_M,
) -> list[Cell]:
    """All grid cells covered by an (approximately) grid-aligned ITM bbox."""
    minx, miny, maxx, maxy = snap_bbox_to_grid(bbox, tolerance_m)
    return [
        Cell(e, n)
        for n in range(int(miny) // 1000, int(maxy) // 1000)
        for e in range(int(minx) // 1000, int(maxx) // 1000)
    ]


def cells_envelope(cells: list[Cell]) -> tuple[float, float, float, float]:
    if not cells:
        raise ValueError("no cells")
    return (
        min(c.bbox_itm[0] for c in cells),
        min(c.bbox_itm[1] for c in cells),
        max(c.bbox_itm[2] for c in cells),
        max(c.bbox_itm[3] for c in cells),
    )


def bbox_itm_to_wgs84(bbox: tuple[float, float, float, float] | list[float]) -> list[float]:
    """[min_lng, min_lat, max_lng, max_lat] enclosing the ITM bbox (densified
    edges, so the lon/lat box really contains the ITM square)."""
    minx, miny, maxx, maxy = (float(v) for v in bbox)
    pts = []
    for i in range(9):
        f = i / 8
        pts += [
            itm_to_wgs84(minx + (maxx - minx) * f, miny),
            itm_to_wgs84(minx + (maxx - minx) * f, maxy),
            itm_to_wgs84(minx, miny + (maxy - miny) * f),
            itm_to_wgs84(maxx, miny + (maxy - miny) * f),
        ]
    lngs = [p[0] for p in pts]
    lats = [p[1] for p in pts]
    return [min(lngs), min(lats), max(lngs), max(lats)]


def cell_tiles(cell: Cell) -> list[dict]:
    """The nominal analysis tiles the pipeline makes for a one-cell AOI
    (mirrors `anomaly.pipeline.tiling.tile_aoi`): row/col from the SW corner."""
    minx, miny, maxx, maxy = cell.bbox_itm
    out = []
    for r in range(2):
        for c in range(2):
            out.append({
                "id": f"{cell.id}_r{r}c{c}",
                "row": r,
                "col": c,
                "bbox_itm": [
                    minx + c * TILE_SIZE_M,
                    miny + r * TILE_SIZE_M,
                    min(minx + (c + 1) * TILE_SIZE_M, maxx),
                    min(miny + (r + 1) * TILE_SIZE_M, maxy),
                ],
            })
    return out


def cell_island_status(cell: Cell) -> str:
    """'inside' (whole cell within the island hull), 'coastal' (intersects it)
    or 'outside'. Uses the same coarse hull as `anomaly.geo.ireland`."""
    minx, miny, maxx, maxy = cell.bbox_itm
    ex0, ny0, ex1, ny1 = ITM_ISLAND_EXTENT
    if not (ex0 <= minx and maxx <= ex1 and ny0 <= miny and maxy <= ny1):
        return "outside"
    poly = Polygon(cell.polygon_wgs84())
    if _IRELAND_HULL.contains(poly):
        return "inside"
    if _IRELAND_HULL.intersects(poly):
        return "coastal"
    return "outside"


def itm_box(bbox: tuple[float, float, float, float] | list[float]):
    return box(*bbox)
