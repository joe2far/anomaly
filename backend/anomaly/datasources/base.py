"""IrishDataSource abstraction.

Every imagery, elevation, or vector source in Anomaly conforms to this Protocol so
the pipeline can iterate sources without knowing their plumbing. Sources self-
declare licence and attribution text so the UI can render it correctly without
hard-coding strings elsewhere.

Two flavours of fetch:
- raster sources (`fetch_bbox_image`) — return a PNG/JPEG path for a bbox in ITM
- vector sources (`fetch_bbox_features`) — return GeoJSON features in WGS84

A given source implements one or the other, never both, so the pipeline picks
which fetch to call from `data_type`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Literal, Protocol, runtime_checkable

from anomaly.geo import BBox

DataType = Literal["orthophoto", "lidar_dtm", "lidar_dsm", "vector", "historic_map"]
Jurisdiction = Literal["ROI", "NI", "all_ireland"]


class SourceUnavailable(Exception):
    """Raised when a source can't serve a request (network down, AOI outside coverage,
    licence not accepted). The pipeline catches these and continues with what it has."""


@runtime_checkable
class IrishDataSource(Protocol):
    name: str
    licence: str
    licence_url: str
    attribution: str
    coverage: Jurisdiction
    data_type: DataType

    async def fetch_bbox_image(self, bbox_itm: BBox, target_px: int) -> Path:
        """Return a path to an image covering the bbox. Raster sources only."""
        ...

    async def fetch_bbox_features(self, bbox_itm: BBox) -> list[dict]:
        """Return GeoJSON features intersecting the bbox. Vector sources only."""
        ...


class BaseRasterSource(ABC):
    """Convenience parent for raster sources. Implements vector fetch as 'not supported'."""

    name: str
    licence: str
    licence_url: str
    attribution: str
    coverage: Jurisdiction
    data_type: DataType

    async def fetch_bbox_features(self, bbox_itm: BBox) -> list[dict]:
        raise NotImplementedError(f"{self.name} is a raster source")

    @abstractmethod
    async def fetch_bbox_image(self, bbox_itm: BBox, target_px: int) -> Path: ...


class BaseVectorSource(ABC):
    """Convenience parent for vector sources."""

    name: str
    licence: str
    licence_url: str
    attribution: str
    coverage: Jurisdiction
    data_type: DataType = "vector"

    async def fetch_bbox_image(self, bbox_itm: BBox, target_px: int) -> Path:
        raise NotImplementedError(f"{self.name} is a vector source")

    @abstractmethod
    async def fetch_bbox_features(self, bbox_itm: BBox) -> list[dict]: ...
