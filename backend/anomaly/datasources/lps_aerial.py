"""OpenDataNI / LPS aerial photography for Northern Ireland.

NI equivalent of Tailte Éireann orthos. https://www.opendatani.gov.uk/
"""

from __future__ import annotations

from pathlib import Path

from anomaly.datasources._stub_image import make_stub_image
from anomaly.datasources.base import BaseRasterSource
from anomaly.geo import BBox


class LPSAerialNorthernIreland(BaseRasterSource):
    name = "lps_aerial_ni"
    licence = "OpenDataNI licence (OGL-NI v1.0)"
    licence_url = "https://www.opendatani.gov.uk/"
    attribution = "© Crown copyright, Land & Property Services NI"
    coverage = "NI"
    data_type = "orthophoto"

    async def fetch_bbox_image(self, bbox_itm: BBox, target_px: int) -> Path:
        return make_stub_image(self.name, bbox_itm, target_px, palette="rgb")
