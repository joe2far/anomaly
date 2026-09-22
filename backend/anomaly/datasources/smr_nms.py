"""National Monuments Service — Sites & Monuments Record (SMR).

The NMS publishes the SMR as both a WMS overlay and a downloadable vector dataset
covering ~150,000 recorded archaeological monuments. https://www.archaeology.ie/

This source is the heart of two flows:
- **Validation:** rediscovery rate of hidden SMR sites is the killer metric.
- **Novelty boost:** findings *not* matching any SMR record are ranked higher.

For v1 we load from a local GeoJSON dump (path configured via env) when present,
otherwise we return a small built-in fixture so tests still exercise the matching
logic. The download script for fetching the real dump lives in `scripts/`.
"""

from __future__ import annotations

import json
from functools import lru_cache

from shapely.geometry import Point, shape

from anomaly.datasources.base import BaseVectorSource
from anomaly.geo import BBox, project_geom
from anomaly.geo.crs import ITM, WGS84
from anomaly.settings import settings

# Tiny built-in fixture so the cross-check has something to match against in tests
# and demos. Five real monument types with approximate WGS84 coordinates. Not
# authoritative — for production use you must load the official NMS dump.
_FIXTURE_FEATURES = [
    {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [-8.2920, 53.7740]},
        "properties": {
            "classid": "RO022-053",
            "classification": "Ringfort - rath",
            "townland": "Rathcroghan",
            "county": "Roscommon",
        },
    },
    {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [-6.6112, 53.5797]},
        "properties": {
            "classid": "ME031-021",
            "classification": "Hillfort",
            "townland": "Tara",
            "county": "Meath",
        },
    },
    {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [-8.2900, 53.7758]},
        "properties": {
            "classid": "RO022-054",
            "classification": "Mound",
            "townland": "Rathcroghan",
            "county": "Roscommon",
        },
    },
    {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [-9.1023, 53.0498]},
        "properties": {
            "classid": "GA088-001",
            "classification": "Fulacht fia",
            "townland": "Cloosh",
            "county": "Galway",
        },
    },
    {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [-6.6125, 53.5780]},
        "properties": {
            "classid": "ME031-022",
            "classification": "Ringfort - rath",
            "townland": "Tara",
            "county": "Meath",
        },
    },
]


@lru_cache(maxsize=1)
def _load_features() -> list[dict]:
    """Loads the configured SMR dump if present, else returns the built-in fixture."""
    candidate = settings.sources_dir / "smr.geojson"
    if candidate.exists():
        try:
            data = json.loads(candidate.read_text())
            return list(data.get("features", []))
        except Exception:
            # Bad file: fall through to fixture rather than crash the pipeline.
            return list(_FIXTURE_FEATURES)
    return list(_FIXTURE_FEATURES)


class SMRMonuments(BaseVectorSource):
    name = "smr_nms"
    licence = "National Monuments Service open data licence (CC-BY 4.0)"
    licence_url = "https://www.archaeology.ie/"
    attribution = "© National Monuments Service, Government of Ireland"
    coverage = "ROI"

    async def fetch_bbox_features(self, bbox_itm: BBox) -> list[dict]:
        """Returns SMR features (with WGS84 geometry) intersecting the bbox.

        bbox is in ITM but our fixture is in WGS84, so we reproject the bbox to
        WGS84 for the intersection test. With the real dump in ITM you'd skip the
        reprojection step."""
        from shapely.geometry import box

        itm_box = box(*bbox_itm.as_tuple())
        wgs_box = project_geom(itm_box, ITM, WGS84)

        out: list[dict] = []
        for f in _load_features():
            geom = shape(f["geometry"])
            if wgs_box.intersects(geom):
                out.append(f)
        return out

    async def find_nearest(self, lng: float, lat: float, max_distance_m: float) -> dict | None:
        """Used by the finding ↔ SMR cross-check. Returns the nearest feature within
        `max_distance_m` of (lng,lat), or None."""
        target_itm = project_geom(Point(lng, lat), WGS84, ITM)
        best: tuple[float, dict] | None = None
        for f in _load_features():
            g_itm = project_geom(shape(f["geometry"]), WGS84, ITM)
            d = target_itm.distance(g_itm)
            if d <= max_distance_m and (best is None or d < best[0]):
                best = (d, f)
        if best is None:
            return None
        dist_m, feat = best
        return {
            "classid": feat["properties"].get("classid"),
            "classification": feat["properties"].get("classification"),
            "townland": feat["properties"].get("townland"),
            "county": feat["properties"].get("county"),
            "distance_m": round(dist_m, 1),
        }
