"""GSI National LiDAR DTM and derivatives.

Geological Survey Ireland publishes LiDAR under CC BY 4.0 in two open forms, both
used here (verified live 1 Nov 2026, no token needed):

1. **Raw DTM tiles.** Coverage FeatureServers under
   `gsi.geodata.gov.ie/server/rest/services/Lidar/` index the survey tiles; each
   tile row's `DATA_URL` is a zip holding an ESRI ASCII grid DTM (float metres,
   EPSG:2157, typically 2 km x 2 km at 1 m). We download each tile once, keep a
   compressed float GeoTIFF under `data/cache/gsi_lidar_tiles/`, mosaic/resample
   the tiles to the requested bbox and compute the derivatives locally.
2. **Pre-rendered hillshade ImageServers** under `.../imagehost/rest/services/Lidar/`
   (`*_DTM_HS_*`, U8 hillshade, not elevations). Used as a hillshade fallback where
   there's no downloadable raw tile (e.g. GSI Phase 2, whose coverage index needs a
   token while its hillshade service is open).

Products (one per instance; the pipeline instantiates one per layer):
- `dtm` — stretched greyscale elevation (rarely useful directly)
- `hillshade` — multi-azimuth hillshade, the most useful layer for earthworks
- `lrm` — Local Relief Model (DTM minus Gaussian low-pass), best for subtle features

When nothing real is available (offline, disabled, outside coverage, server
error) the source logs a warning and returns the watermarked STUB image, so the
pipeline keeps running.
"""

from __future__ import annotations

import asyncio
import logging
import math
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

import httpx
import numpy as np
import rasterio
from rasterio.crs import CRS
from rasterio.errors import RasterioError
from rasterio.transform import from_bounds
from rasterio.warp import Resampling, reproject

from anomaly.datasources import _http, terrain
from anomaly.datasources._stub_image import make_stub_image
from anomaly.datasources.base import BaseRasterSource, SourceUnavailable
from anomaly.geo import BBox
from anomaly.settings import settings

log = logging.getLogger(__name__)

Product = Literal["dtm", "hillshade", "lrm"]

_ITM = CRS.from_epsg(2157)
_COVERAGE_GRID_M = 2000.0  # GSI tiles are 2 km; snap coverage queries to this grid
_DTM_SUFFIXES = (".asc", ".tif", ".tiff", ".img")


@dataclass(frozen=True)
class DTMTile:
    name: str
    url: str
    resolution_m: float
    bounds: tuple[float, float, float, float]  # ITM minx, miny, maxx, maxy
    rank: int  # index of the coverage layer it came from (lower = preferred)


# In-process memo of coverage lookups and per-tile download locks.
_coverage_memo: dict[tuple[str, tuple[float, float, float, float]], list[DTMTile]] = {}
_tile_locks: dict[str, asyncio.Lock] = {}
_failed_tiles: dict[str, str] = {}  # tile name -> reason; don't re-download in this process


def tiles_dir() -> Path:
    return settings.cache_dir / "gsi_lidar_tiles"


class GSILiDARDTM(BaseRasterSource):
    """Single product per instance. The pipeline instantiates one per layer."""

    name = "gsi_lidar"
    licence = "Geological Survey Ireland open data (CC BY 4.0)"
    licence_url = "https://www.gsi.ie/en-ie/data-and-maps/Pages/default.aspx"
    attribution = (
        "Contains Irish Public Sector Data (Geological Survey Ireland) licensed under "
        "CC BY 4.0"
    )
    coverage = "ROI"
    data_type = "lidar_dtm"

    def __init__(self, product: Product = "hillshade") -> None:
        self.product = product
        self.name = f"gsi_lidar_{product}"

    async def fetch_bbox_image(self, bbox_itm: BBox, target_px: int) -> Path:
        out = _http.image_cache_path(self.name, bbox_itm, target_px)
        if out.exists():
            return out
        if settings.offline or not settings.gsi_lidar_enabled:
            return self._stub(bbox_itm, target_px, "disabled or offline")

        methods = [self._from_dtm]
        if self.product == "hillshade":
            methods.append(self._from_hillshade_service)
            if settings.gsi_lidar_hillshade_from == "service":
                methods.reverse()

        reasons: list[str] = []
        for method in methods:
            try:
                return await method(bbox_itm, target_px, out)
            except (SourceUnavailable, httpx.HTTPError, OSError, ValueError,
                    zipfile.BadZipFile, RasterioError) as exc:
                reasons.append(f"{method.__name__}: {exc}")
        return self._stub(bbox_itm, target_px, "; ".join(reasons))

    def _stub(self, bbox: BBox, target_px: int, reason: str) -> Path:
        log.warning("%s: no real data for bbox %s (%s); using STUB image",
                    self.name, bbox.as_tuple(), reason)
        palette = {"hillshade": "hillshade", "lrm": "lrm"}.get(self.product, "rgb")
        return make_stub_image(self.name, bbox, target_px, palette=palette)

    # --- raw DTM path -------------------------------------------------------

    async def _from_dtm(self, bbox: BBox, target_px: int, out: Path) -> Path:
        w, h = _http.output_size(bbox, target_px)
        cell_x = (bbox.maxx - bbox.minx) / w
        cell_y = (bbox.maxy - bbox.miny) / h
        # Pad so the LRM low-pass and the gradient have context past the edges.
        reach = 3 * settings.lrm_sigma_m if self.product == "lrm" else 0.0
        px = math.ceil(reach / cell_x) if reach else 2
        py = math.ceil(reach / cell_y) if reach else 2
        padded = BBox(minx=bbox.minx - px * cell_x, miny=bbox.miny - py * cell_y,
                      maxx=bbox.maxx + px * cell_x, maxy=bbox.maxy + py * cell_y, crs=bbox.crs)
        core = (slice(py, py + h), slice(px, px + w))
        dtm = await dtm_grid(padded, w + 2 * px, h + 2 * py, core=core)

        cover = float(np.isfinite(dtm[core]).mean())
        if cover < settings.gsi_lidar_min_coverage:
            raise SourceUnavailable(f"DTM covers {cover:.0%} of bbox")

        cell = (cell_y, cell_x)
        if self.product == "hillshade":
            rgb = terrain.multi_azimuth_hillshade(dtm, cell)
        elif self.product == "lrm":
            rgb = terrain.render_lrm(terrain.local_relief(dtm, cell, settings.lrm_sigma_m))
        else:
            rgb = terrain.render_dtm(dtm)
        return _http.save_png(rgb[core], out)

    # --- pre-rendered hillshade service path --------------------------------

    async def _from_hillshade_service(self, bbox: BBox, target_px: int, out: Path) -> Path:
        w, h = _http.request_size(bbox, min(target_px, 4000))
        params = {
            "bbox": f"{bbox.minx},{bbox.miny},{bbox.maxx},{bbox.maxy}",
            "bboxSR": 2157, "imageSR": 2157, "size": f"{w},{h}",
            "format": "png32", "interpolation": "RSP_BilinearInterpolation", "f": "image",
        }
        tried: list[str] = []
        async with _http.http_client() as client:
            for svc in settings.gsi_lidar_hillshade_services:
                r = await client.get(f"{svc.rstrip('/')}/exportImage", params=params)
                if r.status_code != 200 or not r.headers.get("content-type", "").startswith("image/"):
                    tried.append(f"{_short(svc)}: HTTP {r.status_code}")
                    continue
                img = np.array(_http.decode_image(r.content).convert("LA")
                               .resize(_http.output_size(bbox, target_px)))
                valid = img[..., 1] > 0
                if valid.mean() < settings.gsi_lidar_min_coverage:
                    tried.append(f"{_short(svc)}: {valid.mean():.0%} coverage")
                    continue
                grey = img[..., 0].copy()
                grey[~valid] = terrain.NODATA_GREY
                return _http.save_png(np.stack([grey] * 3, axis=-1), out)
        raise SourceUnavailable("no hillshade service covers bbox (" + ", ".join(tried) + ")")


def _short(url: str) -> str:
    parts = [p for p in url.split("/") if p]
    return parts[-2] if len(parts) >= 2 else url


# --- DTM mosaic ------------------------------------------------------------------


async def dtm_grid(bbox: BBox, width: int, height: int,
                   core: tuple[slice, slice] | None = None) -> np.ndarray:
    """Float32 elevation grid (NaN = nodata) for the bbox at width x height px,
    mosaicked from the best available GSI DTM tiles.

    Tiles are added until the `core` window (default: everything) is filled, so
    a few metres of edge padding never triggers a neighbouring tile download."""
    core = core or (slice(None), slice(None))
    cell = min((bbox.maxx - bbox.minx) / width, (bbox.maxy - bbox.miny) / height)
    tiles = await find_dtm_tiles(bbox)
    if not tiles:
        raise SourceUnavailable("no GSI DTM tiles intersect bbox")
    # Prefer the tile resolution closest to the output cell size, then layer order.
    tiles.sort(key=lambda t: (abs(math.log(max(t.resolution_m, 0.01) / cell)), t.rank))

    dst = np.full((height, width), np.nan, dtype=np.float32)
    dst_transform = from_bounds(bbox.minx, bbox.miny, bbox.maxx, bbox.maxy, width, height)
    for tile in tiles:
        if not np.isnan(dst[core]).any():
            break
        if not _intersects(tile.bounds, _window_bounds(dst_transform, core, width, height)):
            continue
        path = await ensure_tile(tile)
        layer = np.full_like(dst, np.nan)
        with rasterio.open(path) as src:
            reproject(
                source=rasterio.band(src, 1), destination=layer,
                src_crs=src.crs or _ITM, dst_transform=dst_transform, dst_crs=_ITM,
                dst_nodata=np.nan,
                resampling=Resampling.average if src.res[0] < cell else Resampling.bilinear,
            )
        fill = np.isnan(dst) & np.isfinite(layer)
        dst[fill] = layer[fill]
    return dst


async def find_dtm_tiles(bbox: BBox) -> list[DTMTile]:
    """Query each configured coverage layer for tiles intersecting bbox.

    The query envelope is snapped to the 2 km tile grid and memoised, so the
    many pipeline tiles inside one survey tile cost one request per layer."""
    g = _COVERAGE_GRID_M
    snapped = (math.floor(bbox.minx / g) * g, math.floor(bbox.miny / g) * g,
               math.ceil(bbox.maxx / g) * g, math.ceil(bbox.maxy / g) * g)
    found: dict[str, DTMTile] = {}
    async with _http.http_client() as client:
        for rank, layer in enumerate(settings.gsi_lidar_coverage_layers):
            key = (layer, snapped)
            if key not in _coverage_memo:
                try:
                    _coverage_memo[key] = await _query_coverage(client, layer, snapped, rank)
                except (httpx.HTTPError, ValueError, KeyError) as exc:
                    log.warning("GSI coverage query failed for %s: %s", _short(layer), exc)
                    continue
            for t in _coverage_memo[key]:
                if _intersects(t.bounds, bbox.as_tuple()):
                    found.setdefault(t.name, t)
    return list(found.values())


async def _query_coverage(client: httpx.AsyncClient, layer: str,
                          env: tuple[float, float, float, float], rank: int) -> list[DTMTile]:
    r = await client.get(f"{layer.rstrip('/')}/query", params={
        "where": "1=1", "geometry": ",".join(f"{v:.0f}" for v in env),
        "geometryType": "esriGeometryEnvelope", "inSR": 2157, "outSR": 2157,
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": "DATA_URL,DATA_NAME,RESOLUTION", "returnGeometry": "true", "f": "json",
    })
    r.raise_for_status()
    data = r.json()
    if "error" in data:
        raise ValueError(data["error"].get("message", "ArcGIS error"))
    tiles = []
    for feat in data.get("features", []):
        attrs = feat.get("attributes", {})
        url, name = attrs.get("DATA_URL"), attrs.get("DATA_NAME")
        rings = (feat.get("geometry") or {}).get("rings") or []
        if not url or not name or not rings:
            continue
        xs = [p[0] for ring in rings for p in ring]
        ys = [p[1] for ring in rings for p in ring]
        tiles.append(DTMTile(
            name=re.sub(r"[^A-Za-z0-9_.-]", "_", str(name)),
            url=str(url), resolution_m=float(attrs.get("RESOLUTION") or 1.0),
            bounds=(min(xs), min(ys), max(xs), max(ys)), rank=rank,
        ))
    return tiles


def _window_bounds(transform, core: tuple[slice, slice], width: int,
                   height: int) -> tuple[float, float, float, float]:
    rows = range(height)[core[0]]
    cols = range(width)[core[1]]
    x0, y0 = transform * (cols.start, rows.start)
    x1, y1 = transform * (cols.stop, rows.stop)
    eps = 1e-3  # a tile that merely touches the window edge doesn't cover it
    return min(x0, x1) + eps, min(y0, y1) + eps, max(x0, x1) - eps, max(y0, y1) - eps


def _intersects(a: tuple[float, ...], b: tuple[float, ...]) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


async def ensure_tile(tile: DTMTile) -> Path:
    """Download + convert a DTM tile once; returns the cached GeoTIFF path."""
    out = tiles_dir() / f"{tile.name}_dtm.tif"
    if out.exists():
        return out
    lock = _tile_locks.setdefault(tile.name, asyncio.Lock())
    async with lock:
        if out.exists():
            return out
        if tile.name in _failed_tiles:
            raise SourceUnavailable(_failed_tiles[tile.name])
        host = urlparse(tile.url).hostname or ""
        if urlparse(tile.url).scheme != "https" or host not in settings.gsi_lidar_download_hosts:
            raise SourceUnavailable(f"refusing download from untrusted host {host!r}")

        dl_dir = tiles_dir() / "_download"
        dl_dir.mkdir(parents=True, exist_ok=True)
        zip_path = dl_dir / f"{tile.name}.zip"
        limit = settings.gsi_lidar_max_tile_mb * 1024 * 1024
        log.info("downloading GSI LiDAR tile %s from %s", tile.name, tile.url)
        try:
            async with _http.http_client() as client, client.stream("GET", tile.url) as r:
                r.raise_for_status()
                size = 0
                with zip_path.open("wb") as fh:
                    async for chunk in r.aiter_bytes():
                        size += len(chunk)
                        if size > limit:
                            raise SourceUnavailable(
                                f"tile {tile.name} exceeds {settings.gsi_lidar_max_tile_mb} MB")
                        fh.write(chunk)
            await asyncio.to_thread(_convert_zip_to_geotiff, zip_path, out)
        except (SourceUnavailable, zipfile.BadZipFile, RasterioError) as exc:
            _failed_tiles[tile.name] = f"tile {tile.name}: {exc}"
            raise
        finally:
            zip_path.unlink(missing_ok=True)
        return out


def _convert_zip_to_geotiff(zip_path: Path, out: Path) -> None:
    """Extract the DTM grid (never the DSM) from a GSI zip and store it as a
    deflate-compressed float32 GeoTIFF in ITM."""
    with zipfile.ZipFile(zip_path) as zf:
        grids = [m for m in zf.namelist()
                 if m.lower().endswith(_DTM_SUFFIXES) and "dsm" not in m.lower()]
        # GSI/OPW zips name the DTM explicitly (P_x_dtm.asc, OPW_n_dtm.tif); TII
        # zips hold one unlabelled DTM GeoTIFF (TII_n.tif).
        members = [m for m in grids if "dtm" in m.lower()] or (grids if len(grids) == 1 else [])
        if not members:
            raise SourceUnavailable(f"no DTM grid in {zip_path.name}")
        member = sorted(members)[0]
        raw = zip_path.with_suffix(Path(member).suffix.lower())
        # Write under our own name (never the archive's path) to avoid traversal.
        raw.write_bytes(zf.read(member))
    try:
        with rasterio.open(raw) as src:
            data = src.read(1).astype(np.float32)
            if src.nodata is not None:
                data[data == np.float32(src.nodata)] = np.nan
            profile = {
                "driver": "GTiff", "dtype": "float32", "count": 1, "nodata": np.nan,
                "width": src.width, "height": src.height, "crs": src.crs or _ITM,
                "transform": src.transform, "compress": "deflate", "predictor": 3,
            }
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(".tmp.tif")
        with rasterio.open(tmp, "w", **profile) as dst:
            dst.write(data, 1)
        tmp.replace(out)
    finally:
        raw.unlink(missing_ok=True)
