"""Historic Environment Record (HER) Northern Ireland.

NI equivalent of the NMS SMR. Like SMRMonuments, this defaults to a small built-in
fixture for tests and demos; populate `data/sources/her_ni.geojson` with the real
dump for production runs.
"""

from __future__ import annotations

import json
from functools import lru_cache

from shapely.geometry import Point, shape

from anomaly.datasources.base import BaseVectorSource
from anomaly.geo import BBox, project_geom
from anomaly.geo.crs import ITM, WGS84
from anomaly.settings import settings

_FIXTURE_FEATURES = [
    {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [-6.4036, 54.4889]},
        "properties": {
            "her_id": "HER001234",
            "classification": "Rath",
            "townland": "Navan",
            "county": "Armagh",
        },
    },
    {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [-6.7800, 54.6480]},
        "properties": {
            "her_id": "HER002345",
            "classification": "Cairn",
            "townland": "Slieve Gallion",
            "county": "Tyrone",
        },
    },
]


@lru_cache(maxsize=1)
def _load_features() -> list[dict]:
    candidate = settings.sources_dir / "her_ni.geojson"
    if candidate.exists():
        try:
            data = json.loads(candidate.read_text())
            return list(data.get("features", []))
        except Exception:
            return list(_FIXTURE_FEATURES)
    return list(_FIXTURE_FEATURES)


class HERNorthernIreland(BaseVectorSource):
    name = "her_ni"
    licence = "Historic Environment Record (NI) open data"
    licence_url = "https://www.communities-ni.gov.uk/topics/historic-environment"
    attribution = "© Crown copyright, Historic Environment Division, DfC"
    coverage = "NI"

    async def fetch_bbox_features(self, bbox_itm: BBox) -> list[dict]:
        from shapely.geometry import box

        itm_box = box(*bbox_itm.as_tuple())
        wgs_box = project_geom(itm_box, ITM, WGS84)
        return [f for f in _load_features() if wgs_box.intersects(shape(f["geometry"]))]

    async def find_nearest(self, lng: float, lat: float, max_distance_m: float) -> dict | None:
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
            "classid": feat["properties"].get("her_id"),
            "classification": feat["properties"].get("classification"),
            "townland": feat["properties"].get("townland"),
            "county": feat["properties"].get("county"),
            "distance_m": round(dist_m, 1),
        }
