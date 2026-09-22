"""Geo primitives: CRS, Ireland boundary, bbox math."""

import pytest

from anomaly.geo import BBox, bbox_area_km2, itm_to_wgs84, wgs84_to_itm
from anomaly.geo.crs import project_bbox
from anomaly.geo.ireland import (
    is_in_ireland,
    jurisdiction_of,
    jurisdictions_for_bbox_wgs84,
)


def test_wgs84_to_itm_dublin():
    # Dublin city centre ≈ (-6.26, 53.35). ITM Dublin ≈ (715,000, 734,000)
    x, y = wgs84_to_itm(-6.26, 53.35)
    assert 714_000 < x < 716_000
    assert 733_000 < y < 735_000


def test_round_trip_itm_wgs84():
    # Rathcroghan ≈ (-8.29, 53.77)
    x, y = wgs84_to_itm(-8.29, 53.77)
    lng, lat = itm_to_wgs84(x, y)
    assert lng == pytest.approx(-8.29, abs=1e-4)
    assert lat == pytest.approx(53.77, abs=1e-4)


def test_bbox_orders_corners():
    with pytest.raises(ValueError):
        BBox(minx=10, miny=10, maxx=5, maxy=20)


def test_bbox_area_in_itm():
    # 1km square in ITM is 1 km².
    bbox = BBox(minx=500_000, miny=700_000, maxx=501_000, maxy=701_000, crs="EPSG:2157")
    assert bbox_area_km2(bbox) == pytest.approx(1.0)


def test_bbox_area_from_wgs84_reprojects():
    # Tiny bbox near Galway: ~0.05° × 0.05° ≈ ~3 km × ~5.5 km ≈ ~16-18 km²
    bbox = BBox(minx=-9.10, miny=53.25, maxx=-9.05, maxy=53.30, crs="EPSG:4326")
    area = bbox_area_km2(bbox)
    assert 10 < area < 30


def test_is_in_ireland_dublin():
    assert is_in_ireland(-6.26, 53.35)


def test_is_in_ireland_london_false():
    assert not is_in_ireland(-0.13, 51.51)


def test_is_in_ireland_belfast():
    assert is_in_ireland(-5.93, 54.60)


def test_jurisdiction_dublin_is_roi():
    assert jurisdiction_of(-6.26, 53.35) == "ROI"


def test_jurisdiction_belfast_is_ni():
    assert jurisdiction_of(-5.93, 54.60) == "NI"


def test_bbox_straddling_border_is_all_ireland():
    # Wide bbox that spans south Leitrim (ROI, <53.95 lat) and Fermanagh (NI, >53.95 lat).
    assert jurisdictions_for_bbox_wgs84(-7.95, 53.70, -7.60, 54.30) == "all_ireland"


def test_bbox_fully_in_ni_returns_ni():
    assert jurisdictions_for_bbox_wgs84(-7.65, 54.20, -7.30, 54.50) == "NI"


def test_jurisdiction_outside_island_raises():
    with pytest.raises(ValueError):
        jurisdiction_of(-0.13, 51.51)
