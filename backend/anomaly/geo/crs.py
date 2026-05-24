"""CRS conversions.

We pre-build pyproj Transformers at import time because they're expensive to
construct and we use them in tight tile loops. `always_xy=True` keeps everything
in (longitude, latitude) / (easting, northing) order.
"""

from __future__ import annotations

from functools import lru_cache

from pyproj import Transformer
from shapely.geometry.base import BaseGeometry
from shapely.ops import transform as shapely_transform

from anomaly.geo.types import BBox

WGS84 = "EPSG:4326"
WEB_MERCATOR = "EPSG:3857"
ITM = "EPSG:2157"


@lru_cache(maxsize=32)
def _transformer(src: str, dst: str) -> Transformer:
    return Transformer.from_crs(src, dst, always_xy=True)


def wgs84_to_itm(lng: float, lat: float) -> tuple[float, float]:
    return _transformer(WGS84, ITM).transform(lng, lat)


def itm_to_wgs84(x: float, y: float) -> tuple[float, float]:
    """Returns (lng, lat). Order is consistent with always_xy=True."""
    return _transformer(ITM, WGS84).transform(x, y)


def project_geom(geom: BaseGeometry, src: str, dst: str) -> BaseGeometry:
    if src == dst:
        return geom
    t = _transformer(src, dst)
    return shapely_transform(t.transform, geom)


def project_bbox(bbox: BBox, dst: str) -> BBox:
    """Reprojects bbox corners. For axis-aligned bboxes this is approximate when
    crossing projections at oblique angles, but fine for the small AOIs we use."""
    if bbox.crs == dst:
        return bbox
    t = _transformer(bbox.crs, dst)
    minx, miny = t.transform(bbox.minx, bbox.miny)
    maxx, maxy = t.transform(bbox.maxx, bbox.maxy)
    # Some reprojections can flip ordering at extreme latitudes; clamp.
    return BBox(
        minx=min(minx, maxx),
        miny=min(miny, maxy),
        maxx=max(minx, maxx),
        maxy=max(miny, maxy),
        crs=dst,
    )


def bbox_area_km2(bbox: BBox) -> float:
    """Area of a bbox in km². If the bbox is in ITM (metres) the calc is direct;
    otherwise we reproject to ITM first so we get true ground area in Ireland."""
    itm = project_bbox(bbox, ITM) if bbox.crs != ITM else bbox
    return (itm.width * itm.height) / 1_000_000.0
