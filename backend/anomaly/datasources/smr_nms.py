"""National Monuments Service — Sites & Monuments Record (SMR).

The NMS publishes the Archaeological Survey of Ireland SMR (~151k records) as
open data under CC BY 4.0 (data.gov.ie "National Monuments Service -
Archaeological Survey of Ireland"), served from an ArcGIS FeatureServer
(`settings.smr_feature_url`). `anomaly fetch-smr` (see `download_smr` below)
pages through it and writes `data/sources/smr.geojson`.

This source is the heart of two flows:
- **Validation:** rediscovery rate of hidden SMR sites is the killer metric.
- **Novelty boost:** findings *not* matching any SMR record are ranked higher.

We load `data/sources/smr.geojson` when present, otherwise a small built-in
fixture so tests still exercise the matching logic. Both the real NMS schema
(SMRS, MONUMENT_CLASS, TOWNLAND, COUNTY, ITM_E, ITM_N, ...) and the fixture
schema (classid, classification, townland, county) are accepted; real records
are normalised so they also carry the fixture keys. Points are indexed in ITM
so bbox and nearest-neighbour lookups stay fast over the full dataset.
"""

from __future__ import annotations

import json
import logging
import os
from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import httpx
import numpy as np
from shapely.geometry import shape

from anomaly.datasources import _http
from anomaly.datasources.base import BaseVectorSource
from anomaly.geo import BBox, wgs84_to_itm
from anomaly.geo.crs import ITM, WGS84, _transformer
from anomaly.settings import settings

log = logging.getLogger(__name__)

# Fields dropped by default by `download_smr`: free-text notes and references are
# most of the payload and the pipeline never reads them.
_BULKY_FIELDS = {"WEB_NOTES", "REFERENCES_"}
SMR_FIELDS = [
    "ENTITY_ID", "SMRS", "CLASS_CODE", "MONUMENT_CLASS", "COUNTY", "TOWNLAND",
    "ITM_E", "ITM_N", "LONGITUDE", "LATITUDE", "FIRST_EDITION", "LATEST_EDITION",
    "WEBSITE_LINK", "WEB_NOTES", "REFERENCES_",
]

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


def normalise_properties(props: dict) -> dict:
    """Return props with the fixture keys (classid, classification, townland,
    county) filled from the real NMS schema when needed. Originals are kept."""
    out = dict(props)
    if not out.get("classid") and out.get("SMRS"):
        out["classid"] = str(out["SMRS"]).rstrip("-")
    if not out.get("classification") and out.get("MONUMENT_CLASS"):
        out["classification"] = out["MONUMENT_CLASS"]
    if not out.get("townland") and out.get("TOWNLAND"):
        out["townland"] = out["TOWNLAND"]
    if not out.get("county") and out.get("COUNTY"):
        out["county"] = str(out["COUNTY"]).title()
    if not out.get("website") and out.get("WEBSITE_LINK"):
        out["website"] = out["WEBSITE_LINK"]
    return out


@dataclass(frozen=True)
class _Index:
    features: list[dict]   # normalised, WGS84 geometry
    x: np.ndarray          # ITM easting per feature
    y: np.ndarray          # ITM northing per feature


def _build_index(raw: list[dict]) -> _Index:
    feats: list[dict] = []
    xs: list[float] = []
    ys: list[float] = []
    lngs: list[float] = []
    lats: list[float] = []
    need_proj: list[int] = []
    for f in raw:
        geom = f.get("geometry")
        if not geom:
            continue
        props = normalise_properties(f.get("properties") or {})
        e, n = props.get("ITM_E"), props.get("ITM_N")
        if e is not None and n is not None:
            # NMS uses ITM 0,0 for records with no known location; skip them.
            if not e or not n:
                continue
            xs.append(float(e))
            ys.append(float(n))
        else:
            pt = shape(geom).representative_point()
            lngs.append(pt.x)
            lats.append(pt.y)
            xs.append(0.0)
            ys.append(0.0)
            need_proj.append(len(feats))
        feats.append({**f, "properties": props})
    x, y = np.asarray(xs, dtype=np.float64), np.asarray(ys, dtype=np.float64)
    if need_proj:
        px, py = _transformer(WGS84, ITM).transform(np.asarray(lngs), np.asarray(lats))
        x[need_proj], y[need_proj] = px, py
    return _Index(feats, x, y)


@lru_cache(maxsize=2)
def _load_index_cached(path: str, mtime: float) -> _Index:
    try:
        data = json.loads(Path(path).read_text())
        feats = list(data.get("features", []))
        log.info("loaded %d SMR records from %s", len(feats), path)
        return _build_index(feats)
    except Exception as exc:
        # Bad file: fall back to the fixture rather than crash the pipeline.
        log.warning("could not read %s (%s); using the 5-site SMR fixture", path, exc)
        return _fixture_index()


@lru_cache(maxsize=1)
def _fixture_index() -> _Index:
    return _build_index(_FIXTURE_FEATURES)


def _load_index() -> _Index:
    """The configured SMR dump if present (re-read when it changes), else the fixture."""
    candidate = settings.sources_dir / "smr.geojson"
    if candidate.exists():
        return _load_index_cached(str(candidate), candidate.stat().st_mtime)
    return _fixture_index()


def _load_features() -> list[dict]:
    return _load_index().features


class SMRMonuments(BaseVectorSource):
    name = "smr_nms"
    licence = "National Monuments Service open data (CC BY 4.0)"
    licence_url = "https://data.gov.ie/dataset/national-monuments-service-archaeological-survey-of-ireland"
    attribution = "© National Monuments Service, Government of Ireland (CC BY 4.0)"
    coverage = "ROI"

    async def fetch_bbox_features(self, bbox_itm: BBox) -> list[dict]:
        """Returns SMR features (WGS84 geometry, normalised properties) whose
        ITM location falls inside the bbox."""
        idx = _load_index()
        mask = ((idx.x >= bbox_itm.minx) & (idx.x <= bbox_itm.maxx)
                & (idx.y >= bbox_itm.miny) & (idx.y <= bbox_itm.maxy))
        return [idx.features[i] for i in np.flatnonzero(mask)]

    async def find_nearest(self, lng: float, lat: float, max_distance_m: float) -> dict | None:
        """Used by the finding ↔ SMR cross-check. Returns the nearest feature within
        `max_distance_m` of (lng,lat), or None."""
        idx = _load_index()
        if not idx.features:
            return None
        tx, ty = wgs84_to_itm(lng, lat)
        d = np.hypot(idx.x - tx, idx.y - ty)
        i = int(np.argmin(d))
        if d[i] > max_distance_m:
            return None
        props = idx.features[i]["properties"]
        return {
            "classid": props.get("classid"),
            "classification": props.get("classification"),
            "townland": props.get("townland"),
            "county": props.get("county"),
            "distance_m": round(float(d[i]), 1),
        }


# --- Download ----------------------------------------------------------------------


def _where_clause(county: str | None) -> str:
    if not county:
        return "1=1"
    return "COUNTY='" + county.strip().upper().replace("'", "''") + "'"


async def download_smr(
    out: Path,
    *,
    bbox_itm: BBox | None = None,
    county: str | None = None,
    keep_notes: bool = False,
    page_size: int = 2000,
    progress: Callable[[int], None] | None = None,
) -> int:
    """Page through the NMS SMR FeatureServer and write a GeoJSON FeatureCollection
    (WGS84) to `out`. Returns the number of features written. Records without a
    location (ITM 0,0) are dropped."""
    fields = [f for f in SMR_FIELDS if keep_notes or f not in _BULKY_FIELDS]
    params: dict[str, str | int] = {
        "where": _where_clause(county),
        "outFields": ",".join(fields),
        "outSR": 4326,
        "orderByFields": "OBJECTID",
        "resultRecordCount": page_size,
        "f": "geojson",
    }
    if bbox_itm is not None:
        params.update({
            "geometry": f"{bbox_itm.minx},{bbox_itm.miny},{bbox_itm.maxx},{bbox_itm.maxy}",
            "geometryType": "esriGeometryEnvelope", "inSR": 2157,
            "spatialRel": "esriSpatialRelIntersects",
        })

    features: list[dict] = []
    offset = 0
    url = settings.smr_feature_url.rstrip("/") + "/query"
    async with _http.http_client() as client:
        while True:
            r = await client.get(url, params={**params, "resultOffset": offset})
            r.raise_for_status()
            data = r.json()
            if "error" in data:
                raise httpx.HTTPError(f"NMS service error: {data['error']}")
            page = data.get("features", [])
            for f in page:
                p = f.get("properties") or {}
                if f.get("geometry") and p.get("ITM_E") and p.get("ITM_N"):
                    features.append({"type": "Feature", "geometry": f["geometry"],
                                     "properties": p})
            offset += len(page)
            if progress:
                progress(offset)
            exceeded = data.get("exceededTransferLimit") or (
                data.get("properties") or {}).get("exceededTransferLimit")
            if not page or (not exceeded and len(page) < page_size):
                break

    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(f".tmp{os.getpid()}")
    tmp.write_text(json.dumps({
        "type": "FeatureCollection",
        "name": "NMS SMR (Archaeological Survey of Ireland)",
        "attribution": SMRMonuments.attribution,
        "source": settings.smr_feature_url,
        "features": features,
    }, separators=(",", ":")))
    tmp.replace(out)
    return len(features)
