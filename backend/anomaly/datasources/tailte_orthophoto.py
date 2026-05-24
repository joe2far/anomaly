"""Tailte Éireann national orthophotography.

Real endpoint: Tailte Éireann publishes a WMTS/WMS service for the national colour
ortho mosaic. Documented at https://www.tailte.ie/ — the actual service URL needs
to be filled in from their data portal once a developer account is registered.
Until that's done, this source returns a watermarked stub image so the rest of
the pipeline can run end-to-end.

When the real endpoint is wired up, replace `_fetch_real` and remove `_fetch_stub`.
The contract (path to a PNG/JPEG covering the requested ITM bbox at the requested
pixel size) must not change — callers must not need to be updated.
"""

from __future__ import annotations

from pathlib import Path

from anomaly.datasources._stub_image import make_stub_image
from anomaly.datasources.base import BaseRasterSource
from anomaly.geo import BBox


class TailteOrthophoto(BaseRasterSource):
    name = "tailte_orthophoto"
    licence = "Tailte Éireann open data licence"
    licence_url = "https://www.tailte.ie/surveying/products/aerial-photography/"
    attribution = "© Tailte Éireann (Ordnance Survey Ireland)"
    coverage = "ROI"
    data_type = "orthophoto"

    async def fetch_bbox_image(self, bbox_itm: BBox, target_px: int) -> Path:
        return await self._fetch_stub(bbox_itm, target_px)

    async def _fetch_stub(self, bbox: BBox, target_px: int) -> Path:
        return make_stub_image(self.name, bbox, target_px, palette="rgb")

    # async def _fetch_real(self, bbox: BBox, target_px: int) -> Path:
    #     # TODO: implement against Tailte WMTS GetMap once endpoint configured.
    #     # Project bbox to the service CRS (often EPSG:2157 native, sometimes 3857),
    #     # call httpx.AsyncClient().get(...), write the response body to data/cache.
    #     ...
