"""Tailte Éireann national orthophotography.

Tailte Éireann orthophotography is LICENSED, not open data. As of 1 Nov 2026 there
is no open endpoint we can use: the GeoHive INSPIRE ortho view service is
"public access limited" (and its TLS handshake fails), MapGenie WMS/WMTS/ArcGIS
REST needs credentials, and the GSI-hosted Tailte/Imagery folders answer
"Token Required". So this source is OFF by default and returns the watermarked
STUB image until Joe configures a licensed endpoint via env:

    ANOMALY_TAILTE_ORTHO_URL        WMS endpoint, or ArcGIS MapServer/ImageServer URL
    ANOMALY_TAILTE_ORTHO_PROTOCOL   wms (default) | arcgis
    ANOMALY_TAILTE_ORTHO_LAYER      WMS layer name / MapServer layer id (optional for arcgis)
    ANOMALY_TAILTE_ORTHO_CRS        EPSG:2157 (default) or EPSG:3857
    ANOMALY_TAILTE_ORTHO_FORMAT     image/png (default) or image/jpeg
    ANOMALY_TAILTE_ORTHO_USERNAME / _PASSWORD   HTTP basic auth, if the service uses it
    ANOMALY_TAILTE_ORTHO_TOKEN      ArcGIS/MapGenie token, if the service uses one

The contract is unchanged: a PNG path covering the requested ITM bbox at the
requested pixel size. Any failure (unconfigured, offline, auth error, service
exception) logs a warning and falls back to the stub so the pipeline keeps going.
"""

from __future__ import annotations

import logging
from pathlib import Path

import httpx
import numpy as np

from anomaly.datasources import _http
from anomaly.datasources._stub_image import make_stub_image
from anomaly.datasources.base import BaseRasterSource, SourceUnavailable
from anomaly.geo import BBox
from anomaly.geo.crs import project_bbox
from anomaly.settings import settings

log = logging.getLogger(__name__)

# "Not configured" is the normal state until Joe has a licence: warn once per
# process, not once per tile.
_warned_unconfigured = False


class TailteOrthophoto(BaseRasterSource):
    name = "tailte_orthophoto"
    licence = "Tailte Éireann licensed data (not open; requires a Tailte/MapGenie licence)"
    licence_url = "https://www.tailte.ie/surveying/products/aerial-photography/"
    attribution = "© Tailte Éireann (Ordnance Survey Ireland)"
    coverage = "ROI"
    data_type = "orthophoto"

    async def fetch_bbox_image(self, bbox_itm: BBox, target_px: int) -> Path:
        if settings.offline or not settings.tailte_ortho_url:
            global _warned_unconfigured
            if not _warned_unconfigured:
                _warned_unconfigured = True
                log.warning("%s: not configured (ANOMALY_TAILTE_ORTHO_URL unset) or offline; "
                            "RGB layer will be STUB images", self.name)
            return make_stub_image(self.name, bbox_itm, target_px, palette="rgb")
        out = _http.image_cache_path(self.name, bbox_itm, target_px)
        if out.exists():
            return out
        try:
            return await self._fetch_real(bbox_itm, target_px, out)
        except httpx.HTTPStatusError as exc:
            # Don't log str(exc): it contains the request URL, which may carry a token.
            return self._fetch_stub(bbox_itm, target_px, f"HTTP {exc.response.status_code}")
        except httpx.HTTPError as exc:
            return self._fetch_stub(bbox_itm, target_px, type(exc).__name__)
        except (SourceUnavailable, OSError, ValueError) as exc:
            return self._fetch_stub(bbox_itm, target_px, str(exc))

    def _fetch_stub(self, bbox: BBox, target_px: int, reason: str) -> Path:
        log.warning("%s: %s; using STUB image", self.name, reason)
        return make_stub_image(self.name, bbox, target_px, palette="rgb")

    async def _fetch_real(self, bbox_itm: BBox, target_px: int, out: Path) -> Path:
        url = str(settings.tailte_ortho_url)
        w, h = _http.request_size(bbox_itm, target_px)
        bbox = project_bbox(bbox_itm, settings.tailte_ortho_crs)
        epsg = settings.tailte_ortho_crs.split(":")[-1]
        token = settings.tailte_ortho_token.get_secret_value() if settings.tailte_ortho_token else None

        if settings.tailte_ortho_protocol == "wms":
            params: dict[str, str | int] = {
                "SERVICE": "WMS", "VERSION": "1.3.0", "REQUEST": "GetMap",
                "LAYERS": settings.tailte_ortho_layer or "", "STYLES": "",
                "CRS": settings.tailte_ortho_crs,
                # EPSG:2157 and 3857 are easting/northing order under WMS 1.3.0.
                "BBOX": f"{bbox.minx},{bbox.miny},{bbox.maxx},{bbox.maxy}",
                "WIDTH": w, "HEIGHT": h, "FORMAT": settings.tailte_ortho_format,
                "TRANSPARENT": "FALSE",
            }
            endpoint = url
        else:
            is_image_server = url.rstrip("/").lower().endswith("imageserver")
            params = {
                "bbox": f"{bbox.minx},{bbox.miny},{bbox.maxx},{bbox.maxy}",
                "bboxSR": epsg, "imageSR": epsg, "size": f"{w},{h}",
                "format": "jpgpng" if "jpeg" in settings.tailte_ortho_format else "png",
                "f": "image",
            }
            if settings.tailte_ortho_layer and not is_image_server:
                params["layers"] = f"show:{settings.tailte_ortho_layer}"
            endpoint = url.rstrip("/") + ("/exportImage" if is_image_server else "/export")
        if token:
            params["token"] = token

        auth = None
        if settings.tailte_ortho_username and settings.tailte_ortho_password:
            auth = httpx.BasicAuth(settings.tailte_ortho_username,
                                   settings.tailte_ortho_password.get_secret_value())

        async with _http.http_client(auth=auth) as client:
            r = await client.get(endpoint, params=params)
        r.raise_for_status()
        ctype = r.headers.get("content-type", "")
        if not ctype.startswith("image/"):
            # WMS ServiceException XML or ArcGIS JSON error, both with HTTP 200.
            raise SourceUnavailable(f"service returned {ctype or 'no content-type'}: "
                                    f"{r.text[:200]!r}")
        img = _http.decode_image(r.content).convert("RGB")
        size = _http.output_size(bbox_itm, target_px)
        if img.size != size:
            img = img.resize(size)
        return _http.save_png(np.asarray(img), out)
