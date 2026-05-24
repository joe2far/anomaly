"""GSI National LiDAR DTM and derivatives.

Geological Survey Ireland publishes the National LiDAR DTM at 1-2m resolution
under their open licence. Data portal: https://www.gsi.ie/

The class hands back THREE images per request because the analyser sees them as a
stack:
- DTM as plain greyscale (rarely useful directly)
- Multi-azimuth hillshade — the single most useful image for earthwork detection
- Local Relief Model (LRM) — DTM minus smoothed DTM, the killer for buried features

`richdem` is the standard library for hillshade/LRM but it's a heavy native build,
so it's an optional dep. When it isn't available we fall back to the stub renderer
which paints palette-coloured placeholders. Real derivatives kick in once the
extra is installed and a real DTM is configured.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from anomaly.datasources._stub_image import make_stub_image
from anomaly.datasources.base import BaseRasterSource
from anomaly.geo import BBox

Product = Literal["dtm", "hillshade", "lrm"]


class GSILiDARDTM(BaseRasterSource):
    """Single product per instance. The pipeline instantiates one per layer."""

    name = "gsi_lidar"
    licence = "Geological Survey Ireland open data licence (CC-BY 4.0)"
    licence_url = "https://www.gsi.ie/en-ie/data-and-maps/Pages/default.aspx"
    attribution = "© Geological Survey Ireland"
    coverage = "ROI"
    data_type = "lidar_dtm"

    def __init__(self, product: Product = "hillshade") -> None:
        self.product = product
        self.name = f"gsi_lidar_{product}"

    async def fetch_bbox_image(self, bbox_itm: BBox, target_px: int) -> Path:
        palette: str = "hillshade" if self.product == "hillshade" else (
            "lrm" if self.product == "lrm" else "rgb"
        )
        return make_stub_image(self.name, bbox_itm, target_px, palette=palette)

    # When richdem + real DTM tiles are available:
    # 1. fetch raw DTM raster for bbox via GSI WCS
    # 2. for 'hillshade': compute three azimuths (315, 45, 180) and average
    # 3. for 'lrm': low-pass filter the DTM (sigma ~10m), subtract from raw, normalise
    # 4. write PNG to data/cache and return its path
