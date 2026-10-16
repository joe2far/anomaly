"""Tiling: AOI bbox → list of tile footprints."""

import pytest

from anomaly.geo import BBox
from anomaly.pipeline.tiling import tile_aoi


def test_small_aoi_makes_one_tile():
    # 200m x 200m AOI — smaller than a single tile.
    bbox = BBox(minx=600_000, miny=750_000, maxx=600_200, maxy=750_200)
    tiles = tile_aoi(bbox)
    assert len(tiles) == 1


def test_aoi_two_tiles_wide():
    # A 1200m x 600m AOI — should be 3x2 tiles at 512m default side (default tile side
    # = 512px x 1m/px LiDAR = 512m).
    bbox = BBox(minx=600_000, miny=750_000, maxx=601_200, maxy=750_600)
    tiles = tile_aoi(bbox)
    rows = max(t.row for t in tiles) + 1
    cols = max(t.col for t in tiles) + 1
    assert cols >= 2
    assert rows == 2


def test_tile_footprints_cover_aoi():
    bbox = BBox(minx=600_000, miny=750_000, maxx=601_200, maxy=750_600)
    tiles = tile_aoi(bbox)
    minx = min(t.bbox_itm.minx for t in tiles)
    miny = min(t.bbox_itm.miny for t in tiles)
    maxx = max(t.bbox_itm.maxx for t in tiles)
    maxy = max(t.bbox_itm.maxy for t in tiles)
    assert minx == 600_000
    assert miny == 750_000
    assert maxx == 601_200
    assert maxy == 750_600


def test_tile_aoi_requires_itm():
    bbox = BBox(minx=-8.30, miny=53.77, maxx=-8.28, maxy=53.78, crs="EPSG:4326")
    with pytest.raises(ValueError):
        tile_aoi(bbox)
