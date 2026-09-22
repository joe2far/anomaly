"""OSi historic 6-inch and 25-inch maps (1830s–1900s).

OSi publishes historic map series as raster tiles via the OSi tile services.
Particularly useful for the detail panel: features visible on historic maps but
not on modern OS often indicate levelled archaeology.
"""

from __future__ import annotations

from pathlib import Path

from anomaly.datasources._stub_image import make_stub_image
from anomaly.datasources.base import BaseRasterSource
from anomaly.geo import BBox


class OSiHistoric6Inch(BaseRasterSource):
    name = "osi_historic_6inch"
    licence = "OSi open data — historic series"
    licence_url = "https://www.osi.ie/"
    attribution = "© Ordnance Survey Ireland (historic series)"
    coverage = "ROI"
    data_type = "historic_map"

    async def fetch_bbox_image(self, bbox_itm: BBox, target_px: int) -> Path:
        # TODO: wire OSi historic WMTS / tile service GetMap. Until then, palette
        # 'rgb' gives a vaguely sepia-noise placeholder via the stub renderer.
        return make_stub_image(self.name, bbox_itm, target_px, palette="rgb")
